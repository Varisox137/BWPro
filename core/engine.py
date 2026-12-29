"""规则引擎：一切状态变更的唯一入口。

结算模型（对应 CLAUDE.md「已确认设计规则」）：
- 效果块（EffectBlock）按 steps 顺序执行；
  mode="interleaved"：每个 step 之后清空一次触发队列（步骤之间允许其它效果结算）；
  mode="atomic"：     整块执行完才清队列（步骤之间不允许其它效果结算，保证无"同时"平局）。
- 触发效果声明 timing="insert"（立即插入当前结算）或 "queue"（进入队列延迟结算）。
- 响应牌（keyword 含 trigger）：响应仅赋予"敌方回合满足条件则必定使用"，其余要求
  与 cost 照常；是否要求式神未气绝取决于该牌是否有"气绝时可用"（与响应无关）。
  非回合方不存在任何带选择的操作。
- 0 级式神未在场：能力不触发、不能行动、不可被指定（除特殊说明）。
- 基础设定来自 state.config + 玩家级覆盖（PlayerState.config），见 cfg()。

指令（cmd dict）一览：
  play_card {uid, play_from?=hand, play_method?=<使用方式id>, target?}  使用卡牌
  assault {index}  出击：耗 1 鬼火 + 每回合唯一出击次数（+ 出击增减益，Phase 5）
  upgrade {index}  升级式神
  end_turn {}      结束回合
  调度阶段：mulligan {player, uid} / ready {player}
  调试指令：op 以 debug_ 开头，见 core/debug.py
"""
from __future__ import annotations

import json
import logging
import random
from collections import deque
from dataclasses import dataclass
from typing import Any

from core import actions, debug, targets
from core.events import CORE_EVENTS, EVENT_TIMING
from core.registry import (
    CLEAR_ANY_TURN_START,
    CLEAR_FORM_LEAVE,
    CLEAR_ON_DEFEAT,
    CLEAR_OWN_TURN_START,
    EXT_KEYS,
)
from core.model import (
    CardInstance,
    ExecContext,
    GameState,
    FieldState,
    PlayerState,
    Ref,
    ShikigamiState,
    TempGrant,
)
from core.trigger_queue import TriggerEntry, TriggerRegistry
from db.schema import ABILITY_PSEUDO_KEYWORDS, CardDef, EffectBlock, PlayMethod, Step, TargetSpec


class IllegalAction(Exception):
    """指令不合法（费用/等级/目标/时机等）。"""


# 选择目标报错用的目标池中文描述（_choose_target_error）；未登记的池回退为原始池名
_POOL_DESC = {
    "enemy_shikigami": "一名敌方式神",
    "friendly_shikigami": "一名己方式神",
    "any_shikigami": "一名式神",
    "enemy_player": "敌方牌手",
    "any_player": "一名牌手",
    "self_player": "己方牌手",
    "projectile": "敌方战斗区式神（空则敌方牌手）",
    "enemy_combat": "敌方战斗区式神",
    "enemy_bench": "一名敌方准备区式神",
    "enemy_character": "一名敌方角色",
    "friendly_others": "一名其他己方式神",
    "friendly_character": "一名己方角色",
    "friendly_others_character": "一名其他己方角色",
    "any_character": "一名角色",
    "friendly_lowest_level": "己方等级最低的式神",
    "friendly_combat": "己方战斗区式神",
    "side_of_last_heal": "上一步治疗目标所属方的角色",
    "friendly_injured": "一名受伤的己方角色",
    "friendly_defeated": "一名已气绝的己方式神",
    "active_character": "当前回合方的一名角色",
    "enemy_fragile_or_combat": "敌方有破甲的式神或敌方战斗区式神",
}


MAX_QUEUE_ITERATIONS = 1000  # 效果队列死循环保护（DIY 安全网）
MAX_EVENT_CHAIN = 64  # 递归事件结算保护；队列循环另由 MAX_QUEUE_ITERATIONS 兜底
MAX_STAT_AURA_PASSES = 128  # 允许长非循环前缀；另由状态集合检出实际循环
_TRACE_MESSAGE_CHARS = 4096
_CMD_TRACE_FIELDS = {
    "play_card": ("op", "player", "uid", "play_from", "play_method", "choice",
                  "target", "target2"),
    "assault": ("op", "player", "target", "index"),
    "upgrade": ("op", "player", "index"),
    "end_turn": ("op", "player"),
    "mulligan": ("op", "player", "uid"),
    "ready": ("op", "player"),
    "choose": ("op", "player", "uid", "choice"),
}

# 天然类别为"一次性"的关键字（触发后移除）；其余战斗关键字默认持续性（触发后不移除）。
# "永久"是授予方式而非关键字属性，由授予方显式指定 cls="perm"。
ONE_SHOT_KEYWORDS = frozenset({"haste", "unyielding", "barrier", "blessing"})

# 卡牌级关键字（瞬发/响应/弹回）：只描述卡牌本身的使用方式，不授予式神
CARD_LEVEL_KEYWORDS = ("fast", "trigger", "rebound")

# 法术回响（spell_echo）触发时结算的内部块：登记于来源式神 ext["spell_echo"]，
# 收集门在 Game._pending_spell_echo（持有者以外的式神从手牌使用法术牌时）
_SPELL_ECHO_BLOCK = EffectBlock(when="on_card_played", steps=[Step(op="spell_echo_recast")])

# 抽牌事件挂起的"牌库顶 1 张移至手牌"延时移动事件内部块（draw_cards 尾递归结构）：
# 抽牌事件生成时绑定牌（ctx.card）入队，当前单元结算完后才递归下一张。
_DRAW_MOVE_BLOCK = EffectBlock(steps=[Step(op="draw_move")])

# 法界唯心治疗反转的延时伤害内部块（裁决(10)）：on_before_heal 处 convert_heal_to_damage
# 把治疗量改 0 并按原量入队此块——延时生成同来源伤害事件（目标=事件 target，伤害值=
# 事件 payload amount）。同 _DRAW_MOVE_BLOCK 先例：合成块 + ExecContext(event=...) 入队
_HEAL_REVERSAL_BLOCK = EffectBlock(steps=[Step(
    op="damage", amount={"event": "amount"}, target=TargetSpec(kind="context", key="target"))])

# 运势批次引擎直读的式神 id（契约 .tokensave/opmap_luck_batch.md"引擎读"语义）：
# 青蛙瓷器——运势翻倍标记（判定者方有未气绝觉醒青蛙瓷器）与判定成功回合 +2 力量光环；
# 妖狐——伤害流程按来源 = 妖狐时计数牌手 ext yaohu_damage_count
_QINGWA_SHIKIGAMI = 100113
_YAOHU_SHIKIGAMI = 100130
# 不夜之火批次引擎直读的式神 id：日和坊——能量免单（在场已觉醒）与生命代偿（在场基础能力）
_RIHEFANG_SHIKIGAMI = 100205


def _kill_snap_key(spec: dict) -> str:
    """击杀账本查询 spec 的快照键（card.mods["_kill"] 的存储键，_step_amount/_materialize 共用）。"""
    return repr(sorted(spec.items()))


@dataclass
class _DamageEvent:
    """伤害事件要素（docs/rules.md 第五章）：来源、受伤者、伤害值、原因、是否贯通。

    kind: 伤害分类三类（维护者裁决，rules.md 第五章/terminology.md「伤害分类」）——
        "combat"（战斗伤害：攻击与反击，反击另以 is_counter 区分）/
        "spell"（法术伤害：法术牌效果伤害，答复(7)——式神能力伤害不算）/
        "effect"（其他伤害：式神能力/灵咒/幻境等；战斗牌效果伤害暂定此类，待确认）。
        "受到/造成战斗伤害"对攻击、反击均可触发（"攻击时"类由独立事件时机表达）。
    spell: 构造便捷标记（deal_to_* 与动作层 _spell_damage 链路传入）——置 True 时
        __post_init__ 把 kind 归为 "spell"；结算读取一律用 kind，不再读 spell。
    is_counter: 反击伤害标记（反击事件 kind=combat 与本字段一并置位）——供确需
        区分反击的机制读取（贯通修正批次门控；[暴击]/义道翻倍已不豁免反击——
        2026-08 裁决：反击携带暴击属性同样翻倍）。
    start: 流程起点枚举（规则评审⑪泛化——"流程可从指定位置开始结算"的统一表达，
        rules.md 第一章/第五章）："full"=完整流程（默认，从批次 0 伤害前开始）；
        "pre_shield_2"=从"护甲计算前2"（贯通修正批次）开始——贯通溢出产生的新事件
        （rules.md 第五章步骤3③），跳过批次 0/1（穿刺/on_damage_start）；
        "pre_shield_0"=从"护甲计算前0"（on_pre_shield_0 批次）开始——伤害目标转移
        产生的新事件：穿刺/on_damage_start/贯通修正与卡牌翻倍修饰不判定；暴击等
        扣减生命前批次由 before_health_done 决定是否尚未执行
        （"无[贯通]"即贯通修正批次不执行；免疫判定已后移至护甲计算后
        优先级 3，新事件对最终受伤者照常判定；事件生成点的转化与气绝保护仍先行，
        定案"转移链"）。
    redirect_chain: 转移链——本事件已经历的伤害转移能力身份集合（能力实例身份见
        ExecContext.ability_uid）；每个转移能力在同一链上只执行一次，新事件继承并延长链。
    时点批次监听者可通过事件 payload 中的 damage 引用直接修改 amount（扣减生命前锁定）。
    """

    source: Ref | None
    victim: Ref  # shikigami 字段为 None 表示牌手
    amount: int
    kind: str = "effect"
    spell: bool = False  # 构造便捷标记：置 True 时 kind 归为 "spell"（见 docstring）
    is_counter: bool = False  # 反击伤害标记（kind=combat 时有效，见 docstring）
    piercing: bool = False
    start: str = "full"  # 流程起点枚举："full" / "pre_shield_2" / "pre_shield_0"（见上）
    redirect_chain: frozenset = frozenset()
    before_health_done: bool = False  # 扣减生命前批次是否已执行；贯通提前执行后由
    # 溢出/转移事件继承，非贯通转移仍可执行尚未进行的暴击等修饰，且全链至多一次
    converted: bool = False  # 已经历过一次转化的伤害（碧羽散华破甲→伤害）：
    # 跳过毒蚀的伤害→破甲转化，防止两个转化类效果来回循环
    fragile: int = 0  # 护甲计算批次消耗的破甲数量（破甲受伤即消耗；on_damage payload
    # 携带，蚀刃毒羽"攻击后使其获得相同数量的破甲"读取）
    dealt: int = 0  # 实际造成伤害值（走到扣减生命批次即视为造成；巨浪"每造成 1 点伤害"统计）
    card: Any = None  # 来源卡牌实例（卡牌效果伤害；猩红之月"你的法术牌获得[吸血]"
    # ——吸血判定除来源式神关键字外也读来源卡牌实例关键字，见 _queue_lifesteal）
    crit_pierce: bool = False  # 破魔标记使来源式神的非反击战斗攻击获得[暴击][贯通]；
    # 在伤害开始时装配，贯通修正随后读取。普通效果伤害与反击不装配该属性。
    pre_shield_zero: bool = False  # 森罗之阵①贯通分段保护标记（cap_damage
    # to="zero_pre_shield" 在"造成/受到伤害开始时"置位）：本次伤害在"护甲计算前1"
    # 改为 0——贯通修正已预分配（护甲已扣、溢出已生成），仅保护式神本人
    pre_pierce_amount: int | None = None  # 贯通分配前的原始伤害值（翻倍后口径快照，
    # 光影"贯通场合按贯通分配前的原始伤害值计"，全卡盘点）：仅贯通分配（溢出截断）时
    # 记录；on_damage/on_player_damaged payload 恒带同名键（无贯通时回退 = amount）
    visual_group: int | None = None  # 同一伤害队列（含贯通溢出）的 GUI 动画分组
    zero_visual_emitted: bool = False  # 本伤害事件已补过 -0，后续再次归零不重复

    def __post_init__(self) -> None:
        if self.spell:
            self.kind = "spell"  # 法术牌效果伤害归法术类（构造便捷标记折叠）


@dataclass
class _Pending:
    block: EffectBlock
    ctx: ExecContext
    temp_grant: TempGrant | None = None  # 临时触发来源（收集扣 uses，归零立即注销）
    seq: int = 0  # 注册表物理序号（0=未登记内部项）
    horizon: int = 0  # 结算单元标记（on_countdown_reduced 延时项在 emit 时记录；
    # defer_steps 也复用该通道在当前单元完成后执行。0=无标记，倒计时归零块按单元 drain）


class Game:
    def __init__(self, state: GameState, db, seed: int = 0, trace_sink=None,
                 rng: random.Random | None = None) -> None:
        self.state = state
        self.triggers = TriggerRegistry(state)
        self.db = db
        self.rng = rng or random.Random(seed)
        self.trace_sink = trace_sink
        self._visual_group_seq = 0
        self.queue: deque[_Pending] = deque()
        self.history: list[str] = []  # 事件名序列（测试/回放用）
        # 响应名额（规则设计评审⑨落地——原版两条规则）：
        # 1. 每空闲点限一张：同一响应窗口（= 每名玩家一次行动的完整结算，apply 的
        #    玩家动作指令之间）内、同一时机（事件名）每名玩家至多成功结算一张响应牌；
        #    多张满足时按收集顺序（所属式神从左往右）结算第一张，其余本时机不再触发；
        #    复查失败不占名额。同一窗口内的不同时机（宣言时/受伤后……）是不同空闲点，
        #    可各响应一张。
        # 2. 并行事件同时机响应合并：并行事件（如并行伤害的多个受伤事件）是同名事件
        #    的多次 emit，共享（窗口, 事件名）名额——只触发一次，不逐事件重复。
        # _response_window：当前窗口序号（玩家动作指令开启新窗口）；
        # _response_used：玩家 → 已消耗响应名额的 (窗口序号, 事件名)。
        self._response_window: int = 0
        self._response_used: dict[int, tuple[int, str]] = {}
        self._suppress_responses = False  # on_turn_end 的响应推迟到回合结束效果结算后（答复3）；
        # 例外：on_invocation_trigger 宣告的响应窗即时打开（_collect 处豁免，裁决(2)）
        # 战斗上下文（最小版）：每次 _resolve_combat 压栈新 battle id，终止点弹栈并
        # 清理本战斗授予的关键字实例与免疫条目。为嵌套战斗/响应战斗牌（Phase 5+）打底。
        self._battle_seq: int = 0
        self._battle_stack: list[int] = []
        self._battle_grants: dict[int, list[tuple[Ref, str, str]]] = {}  # battle id → [(式神 Ref, 关键字, 类别)]
        # 战斗牌条件授予/免疫的延后登记（全卡盘点(4)(7) 鸩羽/致命诱惑）：带 Step.condition
        # 的条目不在战斗开始求值，挂账到"确定战斗目标后"（（被）攻击时响应结算完）按
        # 实际交战另一方判定；battle id → ([(kw, cond)], [(nested, cond, kind)])
        self._battle_cond_pending: dict[int, tuple[list, list]] = {}
        # battle id → [(式神 Ref, 临时力量增减)]：战斗牌力量与 buff_power scope="battle"
        # 的"直到本次战斗后"一次性增减，终止点核销
        self._battle_temp_power: dict[int, list[tuple[Ref, int]]] = {}
        self._battle_defeated: dict[int, list[Ref]] = {}  # battle id → 本战斗实际新气绝的 Ref（复活不撤销）
        self._op_param_cache: dict[str, frozenset] = {}  # op 函数签名缓存（Step.condition 分派用）
        # 出牌效果伤害记录栈：结算打出/响应/自动使用的效果块期间压栈一条记录，
        # 伤害管线把实际受伤的"敌方"式神记入栈顶（维护者答复(7)：只计敌方式神——
        # 牌手与己方式神不计；去重），弹出后随 on_card_played 的 affected_refs
        # 发出（暴风之主"对受影响的敌方式神各造成1点伤害"）
        self._affected_stack: list[dict] = []
        # 毒蚀：伤害→破甲转化登记 battle id → 鸨 Ref（参与者口径，全卡盘点(6)；
        # 战斗终止点随弹栈清除）
        self._battle_convert: dict[int, Ref] = {}
        # 反击贯通：反击伤害具有贯通的战斗 id 集合（counter_piercing 登记；终止点清除）
        self._battle_counter_piercing: set[int] = set()
        # 蚀刃毒羽：battle id → [(目标 Ref, 破甲量, 来源 Ref)]，"攻击时"登记、战斗结束后回赋
        self._battle_echo: dict[int, list[tuple[Ref, int, Ref | None]]] = {}
        # 交战目标改换登记：battle id -> [(改换者, 包含原目标, 即时, 已保存目标)]
        self._battle_retarget: dict[int, list[tuple[Ref, bool, bool, Ref | None]]] = {}
        # 战斗结束后的追加攻击/牌库顶自动战斗登记：终止点清理后依次结算，不继承原战斗增益
        self._battle_followups: dict[int, list] = {}
        # 伤害后交互未完的战斗：攻击后与战斗结束事件等待作答续跑
        self._battle_after_assault_pending: set[int] = set()
        self._battle_pre_after_assault: int | None = None
        # 多段攻击登记（二帚流"攻击5次"，multi_strike 动作）：battle id → 交战阶段
        # 攻击段数（缺省 1；反击仍只一段、与首段攻击并行；终止点清除）
        self._battle_strikes: dict[int, int] = {}
        # 结算中交互选择的挂起续点：(block, ctx, 下一步下标[, 块完收尾])；内存态不序列化
        self._suspended: tuple | None = None
        # 占卜知识：(观察者, 目标牌库方) → 已知实例 uid；仅内存态，联机按观察者分组下发
        self._deck_knowledge: dict[tuple[int, int], set[int]] = {}
        # 伤害插入帧栈（damage 动作 insert 参数，裁决(7)(9)：风神一扇伤害后插入移动/
        # 引燃伤害后插入牌手伤害）：帧在 damage 步结算期间压栈，伤害事件"造成/受到
        # 伤害后"挂点（扣减生命后、on_damage/on_player_damaged 发出前）逐事件判定
        # 帧条件并立即插入执行帧 steps；帧生效期间该伤害队列的气绝事件延后到下一次
        # 队列排水后统一生成（_deferred_defeats，"先因移动触发…战斗，然后气绝"定案）
        self._damage_insert_frames: list[dict] = []
        self._deferred_defeats: list[tuple[Ref, Ref | None, str]] = []
        # 运势延时复用栈（转运"生成延时的'转运'使用事件"，全卡盘点(6)）：
        # _run_luck_events 开头压入新一层，收尾弹出并深度优先 drain（本层逐条执行，
        # 执行期间新产生的延时复用进嵌套层、先于本层后续兄弟结算——复现裁决
        # "复用 1 全链先于复用 2"的次序）；auto_use(delayed=True) 写入栈顶
        self._deferred_luck_stack: list[list[dict]] = []
        # 排水深度（_drain_queue 可重入——块步骤之间/战斗时点内嵌套排水）：延后气绝
        # 只在最外层排水（深度 1）统一生成，避免嵌套排水在插入帧触发的多步能力块
        # 执行中途（如鸦天狗移回→授予远程→额外攻击之间）抢先定死濒死者（裁决(7)）
        self._drain_depth: int = 0
        # 即时触发批次深度及外层队列屏障：批次内只允许结算新触发的延时项，
        # 避免把外层旧能力插到当前同步事件（如耐久变化前→实际变化→变化后）之间。
        self._insert_batch_depth: int = 0
        self._insert_batch_barriers: list[set[int]] = []
        # 原子重复深度：repeat(mode=atomic) 期间新旧延时项均禁止嵌套排水。
        self._repeat_atomic_depth: int = 0
        # 伤害转移类能力（redirect_damage_to_self）在伤害批次内生成的新事件挂起列表：
        # op 在 emit 上下文中执行（访问不到伤害队列），由 _run_damage_queue 统一入队
        self._redirect_spawned: list[_DamageEvent] = []
        # 伤害队列中的护甲/破甲刷新暂存：(本批事件列表, 并行组)。统一插到伤害数字前，
        # 避免多目标伤害被逐目标护甲刷新拆成顺序动画；嵌套伤害按栈隔离。
        self._damage_shield_visuals: list[tuple[list[dict], str | int | None]] = []
        # 结算单元栈（定案"延时界=引起该次减少的结算单元"）：每个 _resolve_block 压栈
        # 一个唯一 id；emit 的延时 pend 记栈顶 id（horizon），倒计时归零块完成后按
        # 单元 drain（_drain_horizon）；栈空=非块上下文（horizon=0，由外层统一结算）
        self._horizon_seq: int = 0
        self._horizon_stack: list[int] = []
        # stat 合并执行纪元：嵌套块与伤害步骤即使不产生视觉也会推进；仅内存账本。
        self._visual_stat_epoch: int = 0
        self._visual_stat_event_epochs: dict[int, int] = {}
        # 执行上下文栈（结算明细显示过滤用）：_resolve_block 压栈 (block, ctx)，
        # _log/_settle 读取栈顶判定"不在场式神卡牌触发器的行不打印"（改进①）
        self._ctx_stack: list[tuple[EffectBlock, ExecContext]] = []
        # 反制挂账（罗城门 counter_on_kill）：条目 {"attacker": Ref}——该攻击者击杀
        # 式神且存在进行中的出牌（_active_play_marker）时无效化该次使用并消耗条目；
        # 战斗终止点清除该攻击者的残留条目
        self._counter_watches: list[dict] = []
        # 进行中的出牌 nullified 标记（_cmd_play_card 的 on_before_card_play marker；
        # 反制钩子经此置位——同魔音扰心通道），非出牌结算期间为 None
        self._active_play_marker: dict | None = None

    # ---------- 关键字（多重集；一次性/持续/永久三类，见 docs/terminology.md） ----------

    @staticmethod
    def _has_keyword(s: ShikigamiState, keyword: str) -> bool:
        return (keyword in s.keywords or keyword in s.one_shot_keywords
                or keyword in s.perm_keywords)

    def _defeated_actionable(self, s: ShikigamiState) -> bool:
        return bool(s.defeated and not s.despawned and s.level >= 1
                    and getattr(self.db.shikigami[s.id], "defeated_actionable", False))

    @staticmethod
    def _has_haste(s: ShikigamiState) -> bool:
        return Game._has_keyword(s, "haste") or Game._has_keyword(s, "permanent_haste")

    @staticmethod
    def _can_revive(s: ShikigamiState) -> bool:
        return not Game._has_keyword(s, "no_revive")

    @staticmethod
    def _replace_action_invocation(s: ShikigamiState) -> str | None:
        """replace_action 伪关键字（`replace_action:<灵咒名>`，跳跳哥哥"出击或使用
        战斗牌时改为结附'迟钝'"）：返回要结附的灵咒名；未携带返回 None。

        出击/战斗牌的替换在动作分派处短路（不发起攻击/不进战斗流程），鬼火/瞬发/
        出击次数照常消耗。迟钝带眩晕：眩晕期间出击/战斗牌本就不可用，故替换只在
        无迟钝时实际发生（能力在场判定由读取处 in_play 门控）。"""
        for lst in (s.perm_keywords, s.keywords, s.one_shot_keywords):
            for k in lst:
                if k.startswith("replace_action:"):
                    return k.split(":", 1)[1]
        return None

    @staticmethod
    def _keyword_values(s: ShikigamiState, cls: str) -> list[str]:
        return {"one_shot": s.one_shot_keywords, "perm": s.perm_keywords}.get(cls, s.keywords)

    def _grant_keyword(self, s: ShikigamiState, keyword: str, cls: str | None = None) -> str:
        """授予一个关键字实例，返回实际入列的类别（one_shot/continuous/perm）。

        cls 缺省按关键字天然类别：ONE_SHOT_KEYWORDS 内为一次性，其余为持续性。
        """
        cls = cls or ("one_shot" if keyword in ONE_SHOT_KEYWORDS else "continuous")
        self._keyword_values(s, cls).append(keyword)
        return cls

    def _sync_keyword_removal(self, s: ShikigamiState, keyword: str,
                              cls: str, index: int) -> None:
        groups = [(s.ext, "faction_keyword_grants", None),
                  (s.ext, "inv_aura_kw", None)]
        for pi, p in enumerate(self.state.players):
            for si, candidate in enumerate(p.shikigami):
                if candidate is s:
                    groups.append((p.ext, "turn_keyword_grants", Ref(player=pi, shikigami=si)))
                    break
        for store, key, ref in groups:
            entries = store.get(key, [])
            matched = [e for e in entries if e.get("keyword") == keyword
                       and e.get("cls") == cls and (ref is None or e.get("ref") == ref)]
            grant = next((e for e in matched if e.get("index") == index), None)
            if grant is not None:
                entries.remove(grant)
            for entry in matched:
                if entry.get("index", 0) > index:
                    entry["index"] -= 1
            if not entries:
                store.pop(key, None)

    def _remove_keyword_at(self, s: ShikigamiState, keyword: str,
                           cls: str, index: int) -> bool:
        values = self._keyword_values(s, cls)
        positions = [i for i, value in enumerate(values) if value == keyword]
        if index < 0 or index >= len(positions):
            return False
        values.pop(positions[index])
        self._sync_keyword_removal(s, keyword, cls, index)
        return True

    def _remove_keyword(self, s: ShikigamiState, keyword: str, cls: str | None = None) -> None:
        """移除首个匹配实例，并同步该实例的作用域来源账本。"""
        classes = (cls,) if cls is not None else ("one_shot", "continuous", "perm")
        for actual_cls in classes:
            if keyword in self._keyword_values(s, actual_cls):
                self._remove_keyword_at(s, keyword, actual_cls, 0)
                return

    def _remove_keyword_all(self, s: ShikigamiState, keyword: str) -> None:
        for cls in ("one_shot", "continuous", "perm"):
            while keyword in self._keyword_values(s, cls):
                self._remove_keyword(s, keyword, cls)

    def _remove_faction_keyword_grants(self, s: ShikigamiState, uid: int) -> None:
        entries = list(s.ext.get("faction_keyword_grants", []))
        for entry in entries:
            if entry.get("uid") != uid:
                continue
            self._remove_keyword_at(s, entry["keyword"], entry["cls"], entry["index"])
            current = s.ext.get("faction_keyword_grants", [])
            if entry in current:
                current.remove(entry)
            if not current:
                s.ext.pop("faction_keyword_grants", None)

    def _consume_one_shot_keyword(self, s: ShikigamiState, keyword: str, *, all: bool = False) -> None:
        if all:
            while keyword in s.one_shot_keywords:
                self._remove_keyword(s, keyword, "one_shot")
        else:
            self._remove_keyword(s, keyword, "one_shot")

    def _ext_clear_faction_keyword_grants(self, s: ShikigamiState) -> None:
        if s.form is not None:
            self._remove_faction_keyword_grants(s, s.form.uid)

    @staticmethod
    def _record_max_power(s: ShikigamiState) -> None:
        """力量历史峰值记账：ext["max_power"] = 本局最高力量（基础+永久+临时，不含战力；
        只增不减，跨气绝保留不重置——断臂"本局最高力量-当前力量"用）。"""
        cur = s.base_power + s.perm_power + s.temp_power
        if cur > s.ext.get("max_power", 0):
            s.ext["max_power"] = cur

    # ---------- ext 半回合记账键的边界统一清除（core/registry.EXT_KEYS 登记表驱动） ----------

    def _clear_ext(self, holder, timing: str) -> None:
        """按 EXT_KEYS 登记表清除 holder.ext 中登记为该时机的键（键名→清除时机的
        唯一事实来源在 core/registry.py；此处不再散落手写 pop）。
        有副作用的键（扣减/级联/重置/过滤）按键名挂清除钩子 `_ext_clear_<key>`。"""
        holder_kind = "shikigami" if isinstance(holder, ShikigamiState) else "player"
        for key, (kind, t) in EXT_KEYS.items():
            if kind != holder_kind or t != timing:
                continue
            hook = getattr(self, f"_ext_clear_{key}", None)
            if hook is not None:
                hook(holder)
            else:
                holder.ext.pop(key, None)

    @staticmethod
    def _ext_clear_turn_power(s: ShikigamiState) -> None:
        """turn_power（"本回合额外力量"记账）：清除时从 temp_power 同步扣减。"""
        turn_power = s.ext.pop("turn_power", 0)
        if turn_power:
            s.temp_power -= turn_power
        s.stat_mods[:] = [entry for entry in s.stat_mods if entry.get("scope") != "turn"]

    @staticmethod
    def _ext_clear_turn_power_any(s: ShikigamiState) -> None:
        """turn_power_any（半回合临时力量）：任一下一回合开始同步扣减。"""
        turn_power = s.ext.pop("turn_power_any", 0)
        if turn_power:
            s.temp_power -= turn_power
        s.stat_mods[:] = [entry for entry in s.stat_mods if entry.get("scope") != "half_turn"]

    def _ext_clear_spell_echo(self, s: ShikigamiState) -> None:
        echo = s.ext.pop("spell_echo", None)
        if echo is not None:
            self._remove_payload_trigger(echo, kind="spell_echo")
        for pi, player in enumerate(self.state.players):
            for si, current in enumerate(player.shikigami):
                if current is s:
                    self._remove_holder_triggers(pi, si, ("spell_echo",))
                    return

    @staticmethod
    def _ext_clear_power_zero_turn(s: ShikigamiState) -> None:
        """power_zero_turn（半回合力量覆写标记）：清除时级联解除力量覆写。"""
        if s.ext.pop("power_zero_turn", None):
            s.ext.pop("power_zero", None)

    @staticmethod
    def _ext_clear_energy_free_turn(p: PlayerState) -> None:
        """energy_free_turn（觉醒·日和坊免单名额）：每半回合重置为 True（非删除）。"""
        p.ext["energy_free_turn"] = True

    def _ext_clear_cost_mods(self, p: PlayerState) -> None:
        """cost_mods（手牌费用修正条目）：按回合号过期清理；scope="form" 条目
        不按回合号过期（形态离场通道移除）。"""
        if p.ext.get("cost_mods") is not None:
            p.ext["cost_mods"] = [e for e in p.ext["cost_mods"]
                                  if e.get("scope") == "form"
                                  or e.get("turn", 0) >= self.state.turn]

    # ---------- 连续型动态身材光环（读取时求值的缓存通道） ----------

    def _refresh_stat_auras(self, _iteration=0, _seen=None, _origin=None) -> None:
        if getattr(self, "_refreshing_stat_auras", False):
            return
        self._refreshing_stat_auras = True
        try:
            self._refresh_stat_auras_impl(_iteration, _seen, _origin)
        finally:
            self._refreshing_stat_auras = False

    def _refresh_stat_auras_impl(self, _iteration=0, _seen=None, _origin=None,
                                 _power_eq_dependency_done=False) -> None:
        """刷新动态身材光环缓存（ext["dyn_power"]/["dyn_health"]；eff_power/max_health
        读取时叠加，见 model.ShikigamiState）。

        注册表 = PlayerState.ext["stat_auras"]（stat_aura 动作登记，元素
        {"kind", "scope", "holder": [pi, si]}；friendly_faction 以 source_id 定位来源，
        scope="form" 条目形态离场时移除，见 _destroy_form）。全量重算（先归零再逐项施加），
        在手牌数变化（move_card）、
        事件发出（emit）、战斗伤害快照前等读取点统一调用。动态上限增加时当前生命
        同步增加本轮净增量，降低时钳当前生命；上限不大于 0 时走气绝检查，并抑制
        检查期间的刷新重入。
        """
        _seen = set() if _seen is None else _seen
        holders = [s for pl in self.state.players for s in pl.shikigami]
        previous = {(pi, i): (int(s.ext.get("dyn_power", 0)), int(s.ext.get("dyn_health", 0)))
                    for pi, pl in enumerate(self.state.players)
                    for i, s in enumerate(pl.shikigami)}
        _origin = previous if _origin is None else _origin
        # 钳制与视觉都比较本次刷新的最初状态，不能用追加迭代前的中间值。
        old_dyn = {id(s): int(_origin[(pi, i)][1])
                   for pi, pl in enumerate(self.state.players)
                   for i, s in enumerate(pl.shikigami)}
        for s in holders:
            s.ext["dyn_power"] = 0
            s.ext["dyn_health"] = 0
        # 先计算护甲等覆写型力量，再求值依赖这些力量的条件光环；否则缓存清零后
        # friendly_other_count 等条件只会读到基础值，无法在同一次刷新中收敛。
        for pi, pl in enumerate(self.state.players):
            for s in pl.shikigami:
                if not s.in_play:
                    continue
                if pl.fields and self._has_keyword(s, "power_if_field"):
                    s.ext["dyn_power"] += 1
                if pl.fields and self._has_keyword(s, "power_per_field"):
                    s.ext["dyn_power"] += len(pl.fields)
                if s.shield > 0 and self._has_keyword(s, "power_if_shield"):
                    s.ext["dyn_power"] += 1
                if self._has_keyword(s, "power_equal_shield"):
                    s.ext["dyn_power"] += max(0, s.shield) - (
                        s.base_power + s.perm_power + s.temp_power)
                if self.state.active != pi:
                    for kw in s.keywords:
                        if kw.startswith("power_on_enemy_turn:"):
                            s.ext["dyn_power"] += int(kw.split(":", 1)[1])
        for pi, pl in enumerate(self.state.players):
            if pl.ext.get("luck_success_turn") == self.state.turn:
                for s in pl.shikigami:
                    if s.in_play and s.id == _QINGWA_SHIKIGAMI:
                        s.ext["dyn_power"] += 2
        from core.registry import STAT_AURAS
        for pi, pl in enumerate(self.state.players):
            for aura in pl.ext.get("stat_auras", []):
                kind = aura.get("kind")
                if kind in ("ids_power", "ids_energy_power"):
                    # 坐下/出击：按数据 id 匹配控制者在场的召唤物/变形物（番茄
                    # 10013199/10013198）+N 力量——本局永久光环、跨召唤保留、可叠加；
                    # 结附牌手而非式神，无 holder（scope="form" 条目记 holder 随形态离场移除）
                    for s in pl.shikigami:
                        if ((not s.in_play and not self._defeated_actionable(s))
                                or s.id not in aura.get("ids", ())):
                            continue  # 气绝可行动实体仍获得按 id 匹配的光环（幽魂形态）
                        if kind == "ids_energy_power":
                            # 烟雾缭绕：匹配实体每有 divisor 点能量 +power（读实体自身能量）
                            s.ext["dyn_power"] += (s.energy // int(aura.get("divisor", 1))) \
                                * int(aura.get("power", 1))
                        else:
                            s.ext["dyn_power"] += int(aura.get("power", 0))
                    continue
                if kind == "friendly_faction":
                    src = next((s for s in pl.shikigami if s.id == aura.get("source_id")), None)
                    if src is None or not src.in_play:
                        continue
                    for s in pl.shikigami:
                        if s is not src and s.in_play and s.faction == aura.get("faction"):
                            s.ext["dyn_power"] += int(aura.get("power", 0))
                            s.ext["dyn_health"] += int(aura.get("health", 0))
                    continue
                hp, hs = aura.get("holder", [None, None])
                if hp is None:
                    continue
                src = self.state.players[hp].shikigami[hs]
                if not src.in_play:
                    continue  # 持有者未在场：光环不生效
                if kind in STAT_AURAS:
                    STAT_AURAS[kind](self, aura, pi, src)
                    continue
                if kind == "self_hand_count":
                    # 闻世：每有一张其他手牌此牌便 +1/+1（形态在场上，手牌皆为"其他"）
                    n = len(self.state.players[hp].hand)
                    src.ext["dyn_power"] += n
                    src.ext["dyn_health"] += n
                elif kind == "enemy_fragile_power":
                    # 火吻之蛇：敌方有破甲的式神降低等于其破甲的力量
                    for s in self.state.players[1 - pi].shikigami:
                        if s.in_play and s.shield < 0:
                            s.ext["dyn_power"] += s.shield  # shield 为负值即减力
                elif kind == "enemy_stunned_exists":
                    # 雪国之子：场上有[眩晕]的敌方角色时持有者 +power/+health
                    # （活局面判定——眩晕全部解除即失去加成）
                    if self._enemy_stunned_count(pi):
                        src.ext["dyn_power"] += int(aura.get("power", 0))
                        src.ext["dyn_health"] += int(aura.get("health", 0))
                elif kind == "ext_power":
                    # 雪融之时[增强]：持有者 +力量 = 控制者 ext[ext] 计数 × power 倍率
                    # （本局累计计数类增强；计数由引擎/效果记账，光环读取时求值）
                    n = int(pl.ext.get(aura.get("ext", ""), 0))
                    src.ext["dyn_power"] += n * int(aura.get("power", 1))
                elif kind == "energy_power":
                    # 人多势众：持有者每有 divisor 点能量 +power 力量（读取时求值）
                    src.ext["dyn_power"] += (src.energy // int(aura.get("divisor", 1))) \
                        * int(aura.get("power", 1))
                elif kind == "field_count_stats":
                    # 星辰之境[增强]：控制者每有一个幻境，持有者 +power/+health（读取时求值）
                    n = len(pl.fields)
                    src.ext["dyn_power"] += n * int(aura.get("power", 1))
                    src.ext["dyn_health"] += n * int(aura.get("health", 1))
                elif kind == "enemy_deck_invocation":
                    # 支配者：敌方牌库中每有一张结附指定灵咒（aura["name"]）的牌，
                    # 持有者 +1/+1（读取时求值；牌离库移除灵咒后自动减）
                    n = sum(1 for c in self.state.players[1 - pi].deck
                            if any(e["name"] == aura.get("name") for e in c.invocations))
                    src.ext["dyn_power"] += n
                    src.ext["dyn_health"] += n
                elif kind == "friendly_other_count":
                    candidates = [x for x in pl.shikigami if x is not src and not x.despawned
                                  and x.level >= 1
                                  and (not aura.get("alive") or x.in_play)
                                  and (aura.get("faction") is None
                                       or x.faction == aura.get("faction"))
                                  and (aura.get("min_power") is None
                                       or x.eff_power >= int(aura["min_power"]))]
                    count = len(candidates)
                    if aura.get("cap") is not None:
                        count = min(count, int(aura["cap"]))
                    src.ext["dyn_power"] += count * int(aura.get("power", 0))
                    src.ext["dyn_health"] += count * int(aura.get("health", 0))
                elif kind == "friendly_invocation":
                    # 薰形态系列（鸮之利爪/警惕/庇佑）：己方在场且结附指定灵咒
                    # （aura["name"]，不限结附来源）的式神 +power/+health（读取时求值；
                    # 关键字部分见下方 reconcile 段）
                    for s in pl.shikigami:
                        if aura.get("holder_self") and s is not src:
                            continue
                        if s.in_play and any(e["name"] == aura.get("name")
                                             for e in s.invocations):
                            s.ext["dyn_power"] += int(aura.get("power", 0))
                            s.ext["dyn_health"] += int(aura.get("health", 0))
        # 力量=生命的优先级最低：在其他光环结算后，将力量最终覆写为当前生命，
        # 不再保留其他力量光环；power_zero 同时抑制该覆写，但保留其他光环增减。
        for pi, pl in enumerate(self.state.players):
            for si, s in enumerate(pl.shikigami):
                if (not s.in_play or s.ext.get("power_zero")
                        or not self._has_keyword(s, "power_eq_health")):
                    continue
                health = s.health
                health_delta = s.ext["dyn_health"] - _origin[(pi, si)][1]
                if health_delta > 0:
                    health = min(s.max_health, health + health_delta)
                elif health_delta < 0:
                    health = min(health, s.max_health)
                s.ext["dyn_power"] = max(0, health) - (
                    s.base_power + s.perm_power + s.temp_power)
        current = {(pi, i): (int(s.ext["dyn_power"]), int(s.ext["dyn_health"]))
                   for pi, pl in enumerate(self.state.players)
                   for i, s in enumerate(pl.shikigami)}
        state = tuple(current.values())
        changed_since_entry = current != previous
        repeated = state in _seen
        exhausted = _iteration + 1 >= MAX_STAT_AURA_PASSES
        # 力量=生命后置于其他光环后，依赖其力量的条件光环需要一轮依赖重读；
        # 即使缓存与入口相同也要补该轮，但不得把稳定状态误报为循环。
        power_eq_dependency = (
            not _power_eq_dependency_done
            and any(pl.ext.get("stat_auras") for pl in self.state.players)
            and any(s.in_play and self._has_keyword(s, "power_eq_health")
                    for pl in self.state.players for s in pl.shikigami))
        if (changed_since_entry or power_eq_dependency) and not repeated and not exhausted:
            # 下一轮计算从基础值重写 dyn，但条件读取经 overlay 看到本轮结果。
            # 普通局面不进入此分支；每次变化至多追加一轮，直至稳定或发现状态环。
            for pi, pl in enumerate(self.state.players):
                for i, s in enumerate(pl.shikigami):
                    power, health = current[(pi, i)]
                    s.ext["_aura_read_power"] = power
                    s.ext["_aura_read_health"] = health
            next_seen = _seen | {state} if changed_since_entry else _seen
            try:
                self._refresh_stat_auras_impl(
                    _iteration + 1, next_seen, _origin,
                    _power_eq_dependency_done or power_eq_dependency)
            finally:
                for s in holders:
                    s.ext.pop("_aura_read_power", None)
                    s.ext.pop("_aura_read_health", None)
            return
        if changed_since_entry and repeated:
            self._settle("检测到动态光环状态刷新循环，已保留当前确定状态")
        elif changed_since_entry and exhausted:
            # 未出现重复状态时不宣称已证明循环；仅按资源预算停止本次收敛。
            self._settle("动态光环状态刷新超过迭代上限，已保留当前确定状态")
        for s in holders:
            s.ext.pop("_aura_read_power", None)
            s.ext.pop("_aura_read_health", None)
        for pi, pl in enumerate(self.state.players):
            for si, s in enumerate(pl.shikigami):
                # 动态生命上限增加时，当前生命同步增加本次净增量（直改而非治疗）；
                # 减少时只钳到新区间。比较本轮最初状态，稳定刷新不会重复加血。
                delta = s.ext["dyn_health"] - old_dyn[id(s)]
                if delta > 0 and s.in_play:
                    s.health = min(s.max_health, s.health + delta)
                elif delta < 0:
                    s.health = min(s.health, s.max_health)
                if delta < 0 and s.max_health <= 0:
                    self.check_defeated(Ref(player=pi, shikigami=si), reason="动态生命上限")
        changed = []
        for pi, player in enumerate(self.state.players):
            for i, shiki in enumerate(player.shikigami):
                old_power, old_health = _origin[(pi, i)]
                if (shiki.ext["dyn_power"], shiki.ext["dyn_health"]) != (old_power, old_health):
                    changed.append(Ref(player=pi, shikigami=i))
        group = id(changed) if len(changed) > 1 else None
        for ref in changed:
            self._visual_stat(ref, group)
        self._reconcile_invocation_aura_keywords()

    def _reconcile_invocation_aura_keywords(self) -> None:
        """friendly_invocation 身材光环的关键字部分（薰 鸮之警惕[帷幕]/鸮之庇佑
        [不屈]）：读取时求值的持续授予——全量重算期望集合（光环持有者在场 + 目标
        为己方在场且结附指定灵咒的式神），与式神 ext["inv_aura_kw"] 已授记录比对
        多退少补，inv_aura_kw 按 {keyword, cls, index} 记录实际实例并统一走
        _remove_keyword_at。形态离场/灵咒移除/持有者气绝后条目在下一次刷新自动撤销
        （本方法挂 _refresh_stat_auras 尾部，refresh 挂在 emit/手牌数/能量变化/
        战斗快照等读取点）。以 continuous 类授予：不屈不被消耗移除（光环持续期间
        回血后可再次触发），与形态牌 keywords 授予类别一致。"""
        desired: dict[int, set[str]] = {}  # id(式神状态) -> 应持关键字集合
        for pi, pl in enumerate(self.state.players):
            for aura in pl.ext.get("stat_auras", []):
                if aura.get("kind") != "friendly_invocation" or not aura.get("keywords"):
                    continue
                hp, hs = aura.get("holder", [None, None])
                if hp is None:
                    continue
                src = self.state.players[hp].shikigami[hs]
                if not src.in_play:
                    continue  # 持有者未在场：光环不生效
                for s in pl.shikigami:
                    if aura.get("holder_self") and s is not src:
                        continue
                    if s.in_play and any(e["name"] == aura.get("name")
                                         for e in s.invocations):
                        desired.setdefault(id(s), set()).update(aura["keywords"])
        for pl in self.state.players:
            for s in pl.shikigami:
                cur: list[dict] = s.ext.get("inv_aura_kw", [])
                want = desired.get(id(s), set())
                for entry in [e for e in cur if e["keyword"] not in want]:
                    self._remove_keyword_at(
                        s, entry["keyword"], entry["cls"], entry["index"])
                current_keywords = {entry["keyword"] for entry in cur}
                for kw in sorted(want):
                    if kw not in current_keywords:
                        self._grant_keyword(s, kw, "continuous")
                        index = self._keyword_values(s, "continuous").count(kw) - 1
                        cur.append({"keyword": kw, "cls": "continuous", "index": index})
                if cur:
                    s.ext["inv_aura_kw"] = cur
                else:
                    s.ext.pop("inv_aura_kw", None)

    @property
    def current(self) -> PlayerState:
        return self.state.players[self.state.active]

    def _enemy_stunned_count(self, pi: int) -> int:
        """玩家 pi 的敌方当前眩晕角色数（在场眩晕式神 + 眩晕牌手）。

        "场上有[眩晕]的敌方角色"系列（霜舞 conditional_keywords / 雪国之子 stat_aura /
        霜天之织 _step_amount）的统一读取点：活局面量——眩晕解除/气绝即减，非计数器。
        """
        d = self.state.players[1 - pi]
        n = sum(1 for s in d.shikigami if s.in_play and s.is_stunned)
        return n + (1 if d.is_stunned else 0)

    def _note_target_removed(self, source: Ref | None, controller: int,
                             target_kind: str, target: Any, amount: int = 1) -> None:
        """实际移除统一入口：先累计来源式神的本局次数，再发延时事件。"""
        if amount <= 0:
            return
        if source is not None and source.shikigami is not None:
            source_id = self.state.players[source.player].shikigami[source.shikigami].id
            ledger = self.state.players[controller].ext.setdefault("removal_counts_game", {})
            ledger[source_id] = ledger.get(source_id, 0) + int(amount)
        self.emit("on_target_removed", player=controller, source=source,
                  target_kind=target_kind, target=target, amount=int(amount))

    def _kill_count(self, pi: int, spec: dict) -> int:
        """玩家 pi 的击杀账本计数（_step_amount {"kill_count": spec} 统一读取点）：

        {"scope": "player"} → 本局以己方角色为来源消灭的式神总数（夺命）；
        {"shikigami": id}（缺省口径）→ 该式神像（当前数据 id）为来源的消灭数（禁锢之刀）。
        """
        pl = self.state.players[pi]
        if spec.get("scope") == "player":
            return pl.kill_total
        return pl.kill_by.get(int(spec.get("shikigami", 0)), 0)

    def _quest_tick(self, pi: int, kind: str, n: int = 1, *, shareable: bool = True) -> None:
        """委托记账：牌手全局账本供日常委托/能力计数；紧急委托另按手牌实例累计。

        shareable=True（行为类：assault/draw/play/damage/effect_damage/attack/
        form_play/offdeck_play）：pi 的行为计入 pi 的账本；多事多忙在场（对方有在场
        式神结附 tags 含 quest_enemy 的形态）时，pi 的行为同时计入对方账本
        （"你的委托条件也可以由敌方完成"）。
        shareable=False（归属类：enemy_defeat 按气绝者归属对方记账、revive 按复活者
        归属记账、quest_used 限己方三目）天然与对方行为无关，不吃多事多忙扩域。
        """
        def bump(target_pi: int) -> None:
            p = self.state.players[target_pi]
            p.quest_counts[kind] = p.quest_counts.get(kind, 0) + n
            # 紧急委托按手牌实例计数；多张同名委托同步推进，入手前不追溯。
            for card in p.hand:
                if "urgent_quest" in self.db.cards[card.id].tags:
                    progress = card.mods.setdefault("quest_progress", {})
                    progress[kind] = progress.get(kind, 0) + n

        bump(pi)
        if shareable:
            other = 1 - pi
            if self._field_form_has_tag(other, "quest_enemy"):
                bump(other)

    def _account_quest_damage(self, ev: "_DamageEvent") -> None:
        """委托账本伤害记账：伤害实际造成（扣减生命批次锁定 dealt）时，来源归属方
        damage += 实际量；非战斗伤害（kind != combat，法术/其他均计入）另计
        effect_damage。无来源不计。"""
        if ev.source is None or ev.dealt <= 0:
            return
        self._quest_tick(ev.source.player, "damage", ev.dealt)
        if ev.kind != "combat":
            self._quest_tick(ev.source.player, "effect_damage", ev.dealt)

    @staticmethod
    def _card_belongs_to(cdef: CardDef, sid: int) -> bool:
        """卡牌归属判定（"已展示"机制统一口径）：专属牌按 shikigami 命中；协战牌
        未使用时视为同时属于两位所属式神（shikigami2 同判）。"""
        return cdef.shikigami == sid or (cdef.shikigami2 is not None
                                         and cdef.shikigami2 == sid)

    def _card_faction(self, p: PlayerState, cdef: CardDef) -> str | None:
        if cdef.shikigami is None:
            return None
        si = self._find_card_owner(p, cdef.shikigami, cdef.id)
        return p.shikigami[si].faction if si is not None else None

    @staticmethod
    def _card_owner_sid(s: "ShikigamiState") -> int:
        """"该式神的专属牌"归属判定的式神 id（裁决(4)：读心/万象之书/忘忧的旋律）——
        变形/替换/占位中的式神仍视为原式神（transform_owner 记原式神 id）。"""
        return s.transform_owner if s.transform_owner is not None else s.id

    def _enemy_revealed_count(self, pi: int, mode: str,
                              chosen: list[Ref] | None = None) -> int:
        """敌方手牌中已展示牌的计数（_step_amount {"enemy_revealed_count": mode}
        统一读取点；活局面量）：spell=法术牌；other=非法术牌；
        shikigami_of_chosen=属于被选择式神（含其参与的协战牌，无选择目标为 0）。"""
        revealed = [c for c in self.state.players[1 - pi].hand
                    if c.mods.get("revealed")]
        if mode == "spell":
            return sum(1 for c in revealed
                       if self.db.cards[c.id].card_type == "spell")
        if mode == "other":
            return sum(1 for c in revealed
                       if self.db.cards[c.id].card_type != "spell")
        if mode == "shikigami_of_chosen":
            if not chosen or chosen[0].shikigami is None:
                return 0
            sid = self._card_owner_sid(
                self.state.players[chosen[0].player].shikigami[chosen[0].shikigami])
            return sum(1 for c in revealed
                       if self._card_belongs_to(self.db.cards[c.id], sid))
        raise ValueError(f"未知 enemy_revealed_count 口径: {mode}")

    @property
    def config(self):
        return self.state.config

    def cfg(self, player_index: int, key: str) -> Any:
        """读取某项对局设定：玩家级覆盖优先，否则用对局级默认（GameConfig）。"""
        override = self.state.players[player_index].config.get(key)
        return override if override is not None else getattr(self.state.config, key)

    def _effective_cost(self, p: PlayerState, cdef: CardDef,
                        card: CardInstance | None = None,
                        method: PlayMethod | None = None) -> int:
        """计算一张卡牌的实际鬼火消耗。

        规则：基础费用可被使用方式覆盖/增减，再加上实例修饰（mods.cost_delta）。
        瞬发：每（半）回合各自第一张瞬发卡费用为 0，其余条件照常。
        命中 cost_zero 卡牌光环（觉醒·妖刀姬"不消耗鬼火"）费用为 0，且不占用瞬发名额。
        结果不小于 0。
        """
        base = method.cost if (method and method.cost is not None) else cdef.cost
        delta = (method.cost_delta if method else 0)
        if card is not None:
            delta += int(card.mods.get("cost_delta", 0))
        cost = max(0, base + delta)
        if self._cost_zero_aura(p, cdef, card):
            return 0
        cz = cdef.cost_zero_if
        if cz:
            if cz.get("ext") and p.ext.get(cz["ext"]):
                return 0  # 动态费用（金风流羽：本回合使用过黄金羽则不消耗鬼火）
            if cz.get("level_ge") is not None and cdef.shikigami:
                # 式神等级达到下限则不消耗鬼火（心身炼磨类）；未出战不满足
                si = self._find_shikigami(p, cdef.shikigami)
                if si is not None and p.shikigami[si].level >= int(cz["level_ge"]):
                    return 0
        if "fast" in self._card_keywords(p, cdef, card) and not p.fast_used:
            cost = 0
        if cost > 0:
            # 幸运兔兔类手牌费用修正（cost_delta_player 登记于 ext["cost_mods"]，回合号过期）；
            # [不消耗鬼火]与回合内首张[瞬发]已在上方归零，不受修正影响（全免沿跳跳妹妹定案）；
            # card_flag 条目（card_flag="revealed"：使用已展示的手牌额外耗火）仅命中
            # 带对应实例标志的牌
            cost += sum(int(e.get("amount", 0)) for e in p.ext.get("cost_mods", [])
                        if (e.get("turn") is None or e["turn"] == self.state.turn)
                        and (e.get("card_flag") is None
                             or (card is not None and card.mods.get(e["card_flag"]))))
            # 跳跳妹妹基础能力（先天伪关键字 extra_orb_cost）：其战斗牌额外消耗 1 点鬼火；
            # 气绝（能力不在场）/瞬发/不消耗鬼火（已归零）时全免——含额外的这 1 火（定案(11)）
            if cdef.card_type == "combat" and cdef.shikigami is not None:
                xi = self._find_shikigami(p, cdef.shikigami)
                if (xi is not None and p.shikigami[xi].in_play
                        and self._has_keyword(p.shikigami[xi], "extra_orb_cost")):
                    cost += 1
        return cost

    def _card_methods(self, p: PlayerState, cdef: CardDef) -> list[PlayMethod]:
        """一张卡当前可用的使用方式：定义 methods ∪ 命中光环授予的方式（card_aura
        grant_method——scope="ability" 随能力离场/觉醒换绑移除重注册）。读取时求值。

        合并语义：光环方式 id 命中卡牌自带方式时做**键级合并**——光环模板只覆盖
        其显式给出的键（text 例外：作为后缀追加到自带方式 text 后；觉醒·御馔津
        只向真实箭牌的爆能方式追加 battle_immunity + text 后缀）。无自带同 id
        方式时维持整段授予。多个光环依次应用，后者叠在前者合并结果上。"""
        methods = list(cdef.methods)
        for aura in self._match_auras(p, cdef):
            gm = aura.get("grant_method")
            if not gm:
                continue
            gm = dict(gm)
            existing = next((x for x in methods if x.id == gm.get("id")), None)
            if existing is not None:
                # 键级合并：卡牌自带方式为底，光环显式给出的键覆盖之；text 例外——
                # 光环 text 作为**后缀**追加到自带方式 text 后（觉醒·御馔津
                # "，本次战斗获得免疫战斗伤害"：身材数值沿用卡牌版本快照的展示）
                merged = existing.model_dump()
                if gm.get("text") and merged.get("text"):
                    gm = {**gm, "text": merged["text"] + gm["text"]}
                merged.update(gm)
                gm = merged
                methods = [x for x in methods if x.id != existing.id]
            gm.setdefault("target", None)
            if gm.get("target") is not None:
                gm["target"] = TargetSpec.model_validate(gm["target"])
            if gm.get("effects") is not None:
                gm["effects"] = EffectBlock.model_validate(gm["effects"])
            m = PlayMethod.model_validate(gm)
            methods = [x for x in methods if x.id != m.id]  # 同 id 覆盖（觉醒版优先）
            methods.append(m)
        return methods

    def card_target(self, p: PlayerState, cdef: CardDef,
                    method: PlayMethod | None = None) -> TargetSpec:
        target = method.target if method is not None and method.target is not None else cdef.target
        card_type = method.card_type if method is not None and method.card_type else cdef.card_type
        if target.kind == "none" and card_type == "combat" and cdef.shikigami is not None:
            si = self._find_card_owner(p, cdef.shikigami, cdef.id)
            if si is not None and "hunt" in self._card_keywords(p, cdef):
                return TargetSpec(kind="choose", pool="enemy_shikigami")
        return target

    def _base_method_replaced(self, p: PlayerState, si: int | None, cdef: CardDef) -> bool:
        """方式替换常规（全卡盘点(1) 黄金羽：觉醒能力在场时"使用时改为需要指定目标"）：
        任一带 replaces_base 标记的方式其门控（目前仅 requires_awaken）通过时，
        常规（无方式）使用不可用。"""
        for m in self._card_methods(p, cdef):
            extra = m.model_extra or {}
            if not extra.get("replaces_base"):
                continue
            if extra.get("requires_awaken"):
                gate = p.shikigami[si] if si is not None else None
                if gate is None or not gate.awakened or gate.defeated or gate.despawned:
                    continue
            return True
        return False

    def _match_auras(self, p: PlayerState, cdef: CardDef,
                     card: CardInstance | None = None) -> list[dict]:
        """命中该卡牌的卡牌光环（card_auras 注册表，读取时求值，覆盖已有与新生成的牌）。

        turn 通道（"self"/"opponent"）：限定回合方——仅己方/敌方回合时光环生效
        （伺机"敌方回合时此牌+2力量"）。
        card_id 通道：仅命中该数据 id 的牌（"此牌"类自指光环）。"""
        pi = next(i for i, q in enumerate(self.state.players) if q is p)
        out = []
        for a in p.card_auras:
            if a["shikigami"] is not None and cdef.shikigami != a["shikigami"]:
                continue  # shikigami=None 为通配（"己方式神的形态牌"——觉醒·萤草/爱意绵绵）
            if a.get("card_type") is not None and a["card_type"] != cdef.card_type:
                continue
            if a.get("subtype") is not None and a["subtype"] != cdef.subtype:
                continue  # 子类型限定：仅命中该子类型的牌（觉醒·三目的"委托牌"不耗火）
            if a.get("card_id") is not None and a["card_id"] != cdef.id:
                continue  # "此牌"限定：仅命中指定数据 id
            if a.get("card_uid") is not None and (
                    card is None or card.uid != a["card_uid"]):
                continue
            if a.get("tag") is not None and a["tag"] not in cdef.tags:
                continue  # 标记限定：仅命中 tags 含该标记的牌（寒冬之心的"雪球"）
            if a.get("turn_use_limit") is not None:
                use_key = f"tag:{a['tag']}" if a.get("tag") is not None else f"id:{cdef.id}"
                used = p.ext.get("card_use_turn", {}).get(use_key, 0)
                if used >= int(a["turn_use_limit"]):
                    continue
            if a.get("level") is not None and a["level"] != cdef.level:
                continue  # 使用等级限定：仅命中该等级的牌（火照之路"等级为1的牌"）
            fo = a.get("field_obj")
            if fo is not None and not any(fo is x for pl in self.state.players
                                          for x in pl.fields):
                continue  # scope="field"：来源幻境已离场，光环失效（火照之路类）
            turn = a.get("turn")
            if turn is not None and (turn == "self") != (self.state.active == pi):
                continue  # 回合方条件不满足：光环不生效
            if a.get("require_holder_form"):
                # "若萤草上有形态"（20200327 版萤草）：来源式神未结附形态时光环不生效
                holder = a.get("holder")
                if (holder is None
                        or self.state.players[holder[0]].shikigami[holder[1]].form is None):
                    continue
            out.append(a)
        return out

    def _cost_zero_aura(self, p: PlayerState, cdef: CardDef,
                        card: CardInstance | None = None) -> bool:
        """是否有命中光环使该牌不消耗鬼火。"""
        return any(a.get("cost_zero") for a in self._match_auras(p, cdef, card))

    def _fast_applies(self, p: PlayerState, cdef: CardDef,
                      card: CardInstance | None = None) -> bool:
        """该牌本次使用是否占用瞬发名额：具有瞬发（含光环/修饰授予）且未命中 cost_zero 光环
        （光环免费不占用瞬发名额，见 _effective_cost）。"""
        return "fast" in self._card_keywords(p, cdef, card) \
            and not self._cost_zero_aura(p, cdef, card)

    def _invocation_card_entries(self, p: PlayerState, cdef: CardDef):
        pi = self.state.players.index(p)
        overrides = p.ext.get("inv_override", {})
        for si, holder in enumerate(p.shikigami):
            for entry in list(holder.invocations):
                idef = self.db.invocations.get(entry["name"])
                if idef is None or not (idef.zero_orb_fast or idef.consume_on_play):
                    continue
                all_cards = overrides.get(entry["name"], {}).get("zero_orb_fast_all")
                if not all_cards and not self._card_belongs_to(cdef, holder.id):
                    continue
                yield Ref(player=pi, shikigami=si), entry, idef

    def _consume_card_invocations(self, p: PlayerState, cdef: CardDef, *,
                                  zero_orb: bool) -> None:
        for ref, entry, idef in list(self._invocation_card_entries(p, cdef)):
            if idef.zero_orb_fast and not zero_orb:
                continue  # 以支付前鬼火判定；正常付费后归 0 不追溯触发宵月
            if idef.consume_on_play and entry in p.shikigami[ref.shikigami].invocations:
                self._remove_invocation(p.shikigami[ref.shikigami], entry,
                                        reason="使用卡牌", ref=ref)

    def _card_keywords(self, p: PlayerState, cdef: CardDef,
                       card: CardInstance | None = None) -> set[str]:
        """一张卡当前实际具有的关键字：定义 ∪ 实例修饰 ∪ 命中光环 ∪ 条件关键字
        （瞬发判定等的统一读取点）。

        conditional_keywords（心身炼磨/桃华灼灼/闪烁）：按卡牌所属式神在座次中的状态
        判定（level_ge = 等级下限；if_alive = 在场；combat_nonempty = 己方战斗区有人；
        shikigami_has_form = 控制者指定式神结附着形态；enemy_stunned_nonempty =
        场上有[眩晕]的敌方角色——霜舞型条件瞬发，活局面判定；enemy_hand_all_revealed =
        敌方有手牌且全部已展示——读心型条件；enemy_fragile_ge2 = 敌方场上存在
        破甲 ≧2 的角色——铃鹿御前型条件瞬发；player_health_ge = 己方牌手当前生命
        下限——血香型条件[连击]；enemy_deck_le = 敌方牌库张数上限——意外之喜型
        条件[瞬发]）；invocation_on_field = 场上有己方式神结附指定灵咒的通用条件关键字；
        enemy_drew_invocation = 对方牌手本回合抽到过结附指定灵咒的牌——惊梦型条件[瞬发]）；
        drawn_turn = 卡牌实例于本回合经抽牌入手；player_ext = 控制者牌手 ext 真值
        （占卜回合条件瞬发）；式神未出战时条件不满足。"""
        kws = set(cdef.keywords)
        if card is not None:
            kws |= set(card.mods.get("keywords_add", []))
        for aura in self._match_auras(p, cdef, card):
            kws |= set(aura.get("keywords", []))
        if p.orb == 0:
            for _holder, _entry, idef in self._invocation_card_entries(p, cdef):
                if idef.zero_orb_fast:
                    kws.add("fast")
        for ck in cdef.conditional_keywords:
            si = self._find_card_owner(p, cdef.shikigami, cdef.id) if cdef.shikigami else None
            if si is None:
                continue
            st = p.shikigami[si]
            if ck.get("assault_boosts_nonzero") and not (
                    any(int(b.get("power", 0)) > 0 or int(b.get("shield", 0)) > 0
                        for b in p.assault_boosts) or p.ext.get("boost_keyword")):
                continue
            if ck.get("player_ext") is not None and not p.ext.get(ck["player_ext"]):
                continue
            if ck.get("level_ge") is not None and st.level < int(ck["level_ge"]):
                continue
            if ck.get("if_alive") and not st.in_play:
                continue
            if ck.get("if_defeated") and not st.defeated:
                continue
            if ck.get("drawn_turn") and (
                    card is None or card.mods.get("drawn_turn") != self.state.turn):
                continue
            if ck.get("combat_nonempty") and p.combat_index is None:
                continue  # 己方战斗区有人（闪烁型条件瞬发）
            if ck.get("enemy_stunned_nonempty") and not self._enemy_stunned_count(
                    self.state.players.index(p)):
                continue  # 场上有[眩晕]的敌方角色（霜舞型条件瞬发）
            if ck.get("enemy_hand_all_revealed"):
                # 敌方有手牌且全部已展示（空手牌不成立；读心型条件）
                eh = self.state.players[1 - self.state.players.index(p)].hand
                if not eh or not all(c.mods.get("revealed") for c in eh):
                    continue
            if ck.get("enemy_fragile_ge2"):
                # 敌方场上存在破甲 ≧2 的角色（牌手或在场式神；铃鹿御前型条件瞬发）
                ep2 = self.state.players[1 - self.state.players.index(p)]
                if not (ep2.shield <= -2
                        or any(x.shield <= -2 for x in ep2.shikigami)):
                    continue
            if ck.get("player_health_ge") is not None:
                # 己方牌手当前生命 ≥ n（血香型条件[连击]"若你生命值为30"）
                if p.health < int(ck["player_health_ge"]):
                    continue
            if ck.get("enemy_deck_le") is not None:
                # 敌方牌库张数 ≤ n（月夜幻响包条件[增强]/条件[瞬发]：意外之喜）
                ep = self.state.players[1 - self.state.players.index(p)]
                if len(ep.deck) > int(ck["enemy_deck_le"]):
                    continue
            if ck.get("invocation_on_field") is not None:
                # 场上有己方式神结附指定灵咒；与 targets.match_condition 同名算子同语义。
                if not any(s.in_play and any(e["name"] == ck["invocation_on_field"]
                                             for e in s.invocations)
                           for s in p.shikigami):
                    continue
            if ck.get("enemy_drew_invocation") is not None:
                # 对方牌手本回合抽到过结附指定灵咒的牌（惊梦型条件[瞬发]；
                # 读对方 ext["drew_invocation_turn"] 账本）
                ledger = self.state.players[
                    1 - self.state.players.index(p)].ext.get("drew_invocation_turn") or []
                if ck["enemy_drew_invocation"] not in ledger:
                    continue
            if ck.get("shikigami_has_form") is not None:
                # 控制者的式神（按数据 id）结附着形态（福寿双全条件瞬发；
                # 与 targets.match_condition 同名算子同语义）
                want = int(ck["shikigami_has_form"])
                ai = next((i for i, s in enumerate(p.shikigami) if s.id == want), None)
                if ai is None or p.shikigami[ai].form is None:
                    continue
            if ck.get("shikigami_in_combat") is not None and not self._match(
                    {"shikigami_in_combat": ck["shikigami_in_combat"]}, {},
                    self.state.players.index(p)):
                continue
            if ck.get("friendly_field") and not p.fields:
                continue  # 你有幻境（曜断型条件[瞬发]）
            if ck.get("deck_field_distinct_ge") is not None:
                # 牌库中本卡所属式神的不同名幻境牌数 ≥ n（五道难题型条件[瞬发]）
                distinct = {c.id for c in p.deck
                            if self.db.cards[c.id].card_type == "field"
                            and self.db.cards[c.id].shikigami == cdef.shikigami}
                if len(distinct) < int(ck["deck_field_distinct_ge"]):
                    continue
            kws.add(ck["keyword"])
        if cdef.alt_remove_keywords and self._is_transformed(p, cdef, card):
            kws -= set(cdef.alt_remove_keywords)  # "变为"后失去关键字（如瞬发）
        return kws

    @staticmethod
    def _apply_conditional_values(card: CardInstance, values: dict) -> None:
        for key, value in values.items():
            if key == "keywords_add":
                card.mods[key] = sorted(set(card.mods.get(key, [])) | set(value))
            elif isinstance(value, int) and not isinstance(value, bool):
                card.mods[key] = int(card.mods.get(key, 0)) + value
            else:
                card.mods[key] = value

    @staticmethod
    def _remove_conditional_values(card: CardInstance, values: dict) -> None:
        for key, value in values.items():
            if key == "keywords_add":
                remaining = list(card.mods.get(key, []))
                for keyword in value:
                    if keyword in remaining:
                        remaining.remove(keyword)
                card.mods[key] = remaining
            elif isinstance(value, int) and not isinstance(value, bool):
                card.mods[key] = int(card.mods.get(key, 0)) - value
            else:
                card.mods.pop(key, None)

    def _materialize(self, p: PlayerState, card: CardInstance, cdef: CardDef) -> CardDef:
        """持久修饰快照（docs/enhance-design.md 即时装配模型）：打出付费后/效果结算前，
        以及生成类卡牌置入手牌时（生成点统一处理——万象之书/虹彩/森佑灵引等置入手牌
        立即获得"本局游戏"类增强），把持久 store（card_mods）中的修饰合并进该实例
        mods 作为快照——快照后计数再变也不影响本次结算/该实例。装配产物只在实例上，
        定义块永不改写。本局同名卡转化（card_transforms）也在此统一生效，返回实际
        结算使用的 CardDef，保证后续自动生成的事件与效果按新卡执行。

        重复合并按实例去重（弹回后再次打出 / 生成快照后再打出）：计数型键以
        mods["_mat"] 记账上次合并值，只补差值；keywords_add/transformed 为集合/开关
        语义，天然幂等。条件实例修饰（conditional_mods，[增强]条件装配）在同一装配点
        按条目条件写入实例 mods，不走持久 store。击杀账本计数（_step_amount 的
        kill_count 动态数值）也在此按打出点快照入 card.mods["_kill"]。
        """
        transformed = p.ext.get("card_transforms", {}).get(card.id)
        if transformed is not None:
            card.id = int(transformed)
            cdef = self.db.cards[card.id]
        # 普通条件修饰仍只装配一次；exclusive_group 在每次装配点重选一档并替换旧值。
        pi = self.state.players.index(p)
        owner = self._find_card_owner(p, cdef.shikigami, cdef.id) \
            if cdef.shikigami is not None else None
        holder = Ref(player=pi, shikigami=owner) if owner is not None else None

        def matched(cm: dict) -> bool:
            cond = {k: v for k, v in cm.items() if k not in ("mods", "exclusive_group")}
            return not cond or targets.match_condition(self, cond, {}, pi, holder=holder)

        applied = card.mods.setdefault("_conditional_mat", [])
        exclusive: dict[str, list[tuple[int, dict]]] = {}
        for index, cm in enumerate(cdef.conditional_mods):
            group = cm.get("exclusive_group")
            if group is not None:
                exclusive.setdefault(str(group), []).append((index, cm))
            elif index not in applied and matched(cm):
                self._apply_conditional_values(card, cm.get("mods") or {})
                applied.append(index)
        groups = card.mods.setdefault("_conditional_exclusive", {})
        for group, entries in exclusive.items():
            selected = next(((index, cm) for index, cm in entries if matched(cm)), None)
            previous = groups.get(group)
            if previous is not None and selected is not None \
                    and previous.get("index") == selected[0]:
                continue
            if previous is not None:
                self._remove_conditional_values(card, previous.get("mods") or {})
                groups.pop(group, None)
            if selected is not None:
                values = selected[1].get("mods") or {}
                self._apply_conditional_values(card, values)
                groups[group] = {"index": selected[0], "mods": values}
        # 击杀账本快照（禁锢之刀"每消灭过一个…"）：打出装配点把当前账本计数写入实例，
        # 本次结算读快照（_step_amount 的 kill_count 分支）；先于持久 store 早退判定
        specs: list[str] = []  # 已快照的 spec 键（去重）
        blocks = ([cdef.effects, cdef.alt_effects, cdef.response]
                  + [m.effects for m in cdef.methods])
        for blk in blocks:
            for step in (blk.steps if blk is not None else []):
                extra = step.model_extra or {}
                for num_key in ("amount", "power"):
                    num = extra.get(num_key)
                    if isinstance(num, dict) and num.get("kill_count"):
                        skey = _kill_snap_key(num["kill_count"] or {})
                        if skey not in specs:
                            specs.append(skey)
                            card.mods.setdefault("_kill", {})[skey] = self._kill_count(
                                self.state.players.index(p), num["kill_count"] or {})
        store = p.card_mods.get(cdef.id)
        if not store:
            return cdef
        mat = card.mods.setdefault("_mat", {})
        for key in ("enhance", "form_power_delta", "form_health_delta", "damage_boost"):
            cur = int(store.get(key, 0))
            delta = cur - int(mat.get(key, 0))
            if delta:
                card.mods[key] = card.mods.get(key, 0) + delta
                mat[key] = cur
        if store.get("keywords_add"):
            merged = set(card.mods.get("keywords_add", [])) | set(store["keywords_add"])
            card.mods["keywords_add"] = sorted(merged)
        if store.get("transformed"):
            card.mods["transformed"] = True  # "变为"快照（本局该同名卡全部生效）
        return cdef

    @staticmethod
    def _step_amount(step: Step, card: CardInstance | None,
                     s: ShikigamiState | None = None,
                     event: dict | None = None, game=None,
                     memo: dict | None = None,
                     controller: int | None = None,
                     chosen: list[Ref] | None = None,
                     key: str = "amount",
                     field=None) -> int:
        """解析步骤的 amount 参数（docs/enhance-design.md 数值解析流水线）：

        - {"enhance": true, "base": n}：base + 实例已装配的 enhance 修饰；
        - {"shield_of": "self"|"source"}：来源式神当前护甲（尘刀快照/古尘之壁）；
        - {"fragile_of": "self"|"source"}：来源式神当前破甲量（负 shield 的绝对值，
          无破甲为 0；僵硬扑击"获得等同于自己破甲的力量"——战斗牌战力提取与
          结算两读取点同源）；
        - {"power_of": "self"|"source"}：来源式神 eff_power（援护）；
        - {"perm_power": "self"}：来源式神当前永久力量修正快照（崩山"使用时按永久力量
          值增伤"——按使用时快照而非计数器；怪力/怒吼的 perm buff 是既有 buff_power）；
        - {"removal_count": "self"}：来源式神 id 在控制者本局实际移除账本中的次数；
        - {"ext": key}：来源式神 ext 计数（鸩觉醒"每触发过一次…额外+1"的 x）；
        - {"event": key}：触发事件 payload 中的数值（寂寥心象"获得等量破甲"）；
          可叠加 "cap": n 上限截断（觉醒·铃鹿御前"至多获得3点破甲"）与 "half": true
          减半向下取整（光影"获得等同于一半伤害的生命"；cap 先截后减）；
        - {"half_health_of": key}：事件中的 Ref 所指角色当前生命的一半（向下取整，
          毒之华"等同于其一半生命的破甲"）；值为 "target" 时是**逐目标动态数值**
          （凋零之森）——_run_step 不做预解析，原样传字典由 op 逐目标求值。
        - {"health_of": "self"|"source"}：来源式神当前生命（灾厄之花"对自己造成
          等同于其生命的伤害"，经 delay_grant 绑定的延迟块内 self=持有者）；
          值为 "target" 时同为逐目标动态数值通道。
        - {"max_power_gap": "self"}：来源式神历史峰值力量（ext["max_power"]）与当前
          eff_power 之差（断臂"力量变为本局游戏曾有的最大值"的差值补偿形式，≥0）。
        - {"missing_health": "self"}：来源式神已损失生命（鹤唳回风"恢复所有生命"）。
        - {"half_shield_of": "self"|"source"}：来源式神当前护甲的一半（向下取整，
          治愈之水"海坊主每有 2 护甲则效果+1"）。
        - {"memo": key}：块内暂存 ctx.memo 的数值（巨浪"每造成 1 点伤害恢复 1 生命"
          读 damage 记录的 last_damage_total）。
        - {"burst_x": true}：爆能 X 支付的能量快照（出牌时写入 card.mods["burst_x"]；
          memo["burst_x"] 优先，供触发块转写）。
        - {"dice_distinct": true}：效果归属玩家骰子历史（ext dice_history）的
          去重数字种数（九莲宝灯"每投出过一个不重复数字 +1/+1"）。
        - {"card_use_count": {"tag": 标记} | {"card_id": id}}：本回合对应卡牌使用数。
        - {"card_use_game_count": {"tag": 标记} | {"card_id": id}}：本局全部使用事件
          计数；当前使用实例读取使用前的次数，手牌展示读取当前活账本。
        - {"energy_of": "self"|"source"}：来源式神当前能量。
        - {"faction_count": {"scope": "any"|"friendly"}}：双方/己方未气绝式神的
          当前派系种数（targets.faction_count 统一口径）。
        - {"faction_stats": spec}：派系统计；faction="self" 取来源式神当前派系，
          scope="any" 统计双方，其余口径沿用友好/其他友方式神统计。
        - {"enemy_stunned_count": true}：场上眩晕的敌方角色数（霜天之织[增强]
          "每有一个[眩晕]的敌方角色便+1力量"；活局面量，engine._enemy_stunned_count）。
        - {"hand_count_half": "controller"}：效果归属玩家当前手牌数的一半（向上取整，
          墨染"等同于你手牌数量一半的伤害"——全卡盘点(14) 裁决：除自身外手牌数
          一半向上取整，0-12 张对应 0-6；法术结算前已离手，天然不含自身）。
        - {"field_intensity": "self"}：触发来源幻境（ctx.field）当前耐久（星轨
          "造成等同于它耐久的伤害"——幻境能力块专用，读取时求值）。
        - {"field_count": "controller"}：控制者当前幻境数（鲸骨·开[增强]
          "你每有一个幻境，此牌便获得+1力量和+1护甲"——活局面量）。
        - {"enemy_revealed_count": "spell"|"other"|"shikigami_of_chosen"}：敌方手牌中
          已展示牌的计数——按法术牌/非法术牌/属于被选择式神（含其参与的协战牌，
          _card_belongs_to 口径）三口径（"已展示"机制，engine._enemy_revealed_count）。
        - {"countdown_holders": "friendly_others"}：控制者在场未气绝、当前持有倒计时
          能力的式神像数，排除来源式神（突[增强]"你每有一个山风以外的具有[倒计时]的
          未气绝式神，此效果+1"）。
        - {"max_shield_or_fragile": true}：场上最大护甲或破甲（遮雨"为你恢复等同于
          场上最大护甲或破甲的生命"）——双方所有角色（在场式神 + 牌手）|shield| 最大值。
        - {"kill_count": spec}：效果归属玩家的击杀账本计数（rules.md「击杀账本」）——
          spec 为 {"shikigami": id} 时读该式神为来源的消灭数（禁锢之刀）、
          {"scope": "player"} 时读玩家总消灭数；card 携带打出装配快照
          （card.mods["_kill"]，见 _materialize）时优先快照，否则读活账本。
        - {"victim_invocation_count": 灵咒名}：事件 victim_invocations 快照中该
          灵咒的条目数（食魂蛊"其上每有一个'蛊蚀'"——气绝移除前快照，配 per 倍率）。
        - {"deck_invocation_count": {"name": 灵咒名, "side": self|enemy}}：指定侧
          牌库中结附该灵咒的牌数（食梦貘"敌方牌库中每有一张'梦魇'"，缺省 enemy）。
        - "per": n：动态项总和的倍率，最终值 = base + 动态项总和 × per
          （禁锢之刀"每消灭过一个…便获得+2力量"、棒球炸弹"2+2×幻境数"）；
          缺省 1，静态 base 不受倍率影响。
        - "negate": true：与上述任意形式叠加，最终数值取负（觉醒·山风共享
          {event: original, negate: true}、突 {base: 2, countdown_holders, negate}）。
        key 参数：解析的数值键名（缺省 "amount"；attack_buff 的 power 动态数值经
        _run_step 以 key="power" 走同一流水线）。
        前三者在动作执行处另有 _run_step 的 ctx 解析路径（法术/能力步骤用）。
        """
        raw = (step.model_extra or {}).get(key, 0)
        if isinstance(raw, dict):
            base = int(raw.get("base", 0))  # 静态底数（不受 per 倍率影响）
            dyn = 0  # 动态项总和（"每有一个…"类，受 per 倍率放大）
            if raw.get("hand_count_half") and game is not None and controller is not None:
                dyn += -(-len(game.state.players[controller].hand) // 2)  # "一半"：向上取整
            if raw.get("field_intensity") and field is not None:
                dyn += int(field.intensity)  # 触发来源幻境当前耐久（星轨）
            if raw.get("field_count") and game is not None and controller is not None:
                dyn += len(game.state.players[controller].fields)  # 控制者幻境数（鲸骨·开）
            if raw.get("friendly_defeated_count") and game is not None and controller is not None:
                dyn += sum(1 for x in game.state.players[controller].shikigami
                           if x.defeated and not x.despawned and x.level >= 1)
            if raw.get("source_level") and s is not None:
                dyn += s.level
            if raw.get("enhance") and card is not None:
                dyn += int(card.mods.get("enhance", 0))
            if raw.get("shield_of") and s is not None:
                dyn += s.shield
            if raw.get("fragile_of") and s is not None:
                dyn += max(0, -s.shield)  # 破甲量（无破甲为 0；僵硬扑击）
            if raw.get("half_shield_of") and s is not None:
                dyn += max(0, s.shield) // 2  # "每有 2 护甲"：向下取整；破甲不计
            if raw.get("power_of") and s is not None:
                dyn += s.eff_power
            if raw.get("perm_power") and s is not None:
                dyn += s.perm_power
            if raw.get("removal_count") == "self" and s is not None \
                    and game is not None and controller is not None:
                dyn += int(game.state.players[controller].ext.get(
                    "removal_counts_game", {}).get(s.id, 0))
            if raw.get("ext") and s is not None:
                dyn += int(s.ext.get(raw["ext"], 0))
            if raw.get("event") and event is not None:
                val = int(event.get(raw["event"], 0))
                if raw.get("cap") is not None:
                    val = min(val, int(raw["cap"]))  # 事件引用值上限截断（觉醒·铃鹿御前"至多3点"）
                if raw.get("half"):
                    val //= 2  # 事件引用值减半（向下取整；光影"获得等同于一半伤害的生命"）
                dyn += val
            if raw.get("memo") and memo is not None:
                dyn += int(memo.get(raw["memo"], 0))  # 块内暂存（巨浪 last_damage_total）
            if raw.get("victim_invocation_count") and event is not None:
                # 事件 victim_invocations 快照（气绝移除前灵咒名列表）中指定灵咒的
                # 条目数（食魂蛊"其上每有一个'蛊蚀'，为你恢复2点生命"——配 per 倍率）
                dyn += (event.get("victim_invocations") or []).count(
                    raw["victim_invocation_count"])
            if raw.get("deck_invocation_count") and game is not None and controller is not None:
                # 指定侧牌库中结附指定灵咒的牌数（食梦貘"敌方牌库中每有一张'梦魇'"）
                spec = raw["deck_invocation_count"] or {}
                name = spec.get("name")
                side = spec.get("side", "enemy")
                pi = controller if side == "self" else 1 - controller
                dyn += sum(1 for c in game.state.players[pi].deck
                           if any(e["name"] == name for e in c.invocations))
            if raw.get("burst_x"):
                # 爆能 X 快照（不夜之火批次）：memo 优先，否则出牌时写入的 card.mods
                if memo is not None and memo.get("burst_x") is not None:
                    dyn += int(memo["burst_x"])
                elif card is not None:
                    dyn += int(card.mods.get("burst_x", 0))
            if raw.get("dice_distinct") and game is not None and controller is not None:
                # 骰子历史去重种数（九莲宝灯动态身材；ext dice_history 记最终有效骰点）
                dyn += len(set(game.state.players[controller].ext.get("dice_history", [])))
            if raw.get("card_use_count") and game is not None and controller is not None:
                spec = raw["card_use_count"] or {}
                use_key = (f"tag:{spec['tag']}" if spec.get("tag") is not None
                           else f"id:{int(spec.get('card_id', 0))}")
                dyn += int(game.state.players[controller].ext.get(
                    "card_use_turn", {}).get(use_key, 0))
            if raw.get("card_use_game_count") and game is not None and controller is not None:
                spec = raw["card_use_game_count"] or {}
                use_key = (f"tag:{spec['tag']}" if spec.get("tag") is not None
                           else f"id:{int(spec.get('card_id', 0))}")
                prior = (card.mods.get("_game_use_prior", {}) if card is not None else {})
                dyn += int(prior.get(use_key, game.state.players[controller].ext.get(
                    "card_use_game", {}).get(use_key, 0)))
            if raw.get("energy_of") in ("self", "source") and s is not None:
                dyn += s.energy
            if raw.get("faction_count") is not None and game is not None and controller is not None:
                spec = raw["faction_count"] or {}
                dyn += targets.faction_count(game, controller, spec.get("scope", "friendly"))
            if raw.get("faction_stats") and game is not None and controller is not None:
                spec = raw["faction_stats"] or {}
                faction = spec.get("faction")
                if faction == "self":
                    if s is None:
                        raise ValueError("faction_stats(faction=self) 需要来源式神")
                    faction = s.faction
                players = (game.state.players if spec.get("scope") == "any"
                           else [game.state.players[controller]])
                holders = [x for p_ in players for x in p_.shikigami
                           if not x.despawned and x.level >= 1
                           and x.faction == faction
                           and (spec.get("scope") != "friendly_others" or x is not s)]
                if spec.get("alive"):
                    holders = [x for x in holders if x.in_play]
                elif not spec.get("include_defeated"):
                    holders = [x for x in holders if not x.defeated]
                value = spec.get("value", "count")
                if value == "count":
                    dyn += len(holders)
                elif value == "power":
                    dyn += sum(x.eff_power for x in holders)
                elif value == "health":
                    dyn += sum(x.health for x in holders)
                else:
                    raise ValueError(f"未知 faction_stats.value: {value}")
            if raw.get("enemy_stunned_count") and game is not None and controller is not None:
                # 场上眩晕的敌方角色数（霜天之织[增强]"每有一个便+1力量"；活局面量，
                # 眩晕解除即减——统一读取点 engine._enemy_stunned_count）
                dyn += game._enemy_stunned_count(controller)
            if raw.get("enemy_revealed_count") and game is not None and controller is not None:
                # 敌方手牌中已展示牌计数（三口径，engine._enemy_revealed_count）
                dyn += game._enemy_revealed_count(controller,
                                                  raw["enemy_revealed_count"], chosen)
            if raw.get("kill_count") and game is not None and controller is not None:
                # 击杀账本计数（禁锢之刀/夺命）：打出装配快照优先，否则读活账本
                spec = raw["kill_count"] or {}
                snap = (card.mods.get("_kill", {}) if card is not None else None) or {}
                skey = _kill_snap_key(spec)
                dyn += (int(snap[skey]) if skey in snap
                        else game._kill_count(controller, spec))
            if raw.get("half_health_of") and event is not None and game is not None:
                ref = event.get(raw["half_health_of"])
                if isinstance(ref, Ref):
                    pl = game.state.players[ref.player]
                    hp = (pl.shikigami[ref.shikigami].health
                          if ref.shikigami is not None else pl.health)
                    dyn += hp // 2  # "一半生命"：向下取整
            if raw.get("health_of") in ("self", "source") and s is not None:
                dyn += s.health  # 来源式神当前生命（灾厄之花）
            if raw.get("orb") and game is not None and controller is not None:
                dyn += int(game.state.players[controller].orb)  # 控制者当前鬼火（汲取养分）
            if raw.get("max_power_gap") and s is not None:
                dyn += max(0, int(s.ext.get("max_power", 0)) - s.eff_power)
            if raw.get("missing_health") and s is not None:
                dyn += s.max_health - s.health  # "恢复所有生命"（鹤唳回风）
            if raw.get("countdown_holders") == "friendly_others" \
                    and game is not None and controller is not None:
                # 控制者在场未气绝、当前持有倒计时能力的式神像数（排除来源；突[增强]）
                holders = [x for x in game.state.players[controller].shikigami
                           if x.in_play and x.countdown_block is not None and x is not s]
                dyn += len(holders)
            if raw.get("max_shield_or_fragile") and game is not None:
                # 场上最大护甲或破甲（遮雨）：双方所有角色（在场式神 + 牌手）的
                # |shield| 最大值——shield 有符号，正值护甲与负值破甲同口径比较
                vals = []
                for pl in game.state.players:
                    vals.append(abs(pl.shield))
                    vals += [abs(x.shield) for x in pl.shikigami if x.in_play]
                dyn += max(vals, default=0)
            result = base + dyn * int(raw.get("per", 1))  # 动态项总和按倍率放大（禁锢之刀）
            if raw.get("negate"):
                result = -result  # 取负（倒计时减少量、共享效果的负向应用）
            return result
        return int(raw)

    # ==================== 对局初始化 ====================

    def shuffle_deck(self, player: PlayerState) -> None:
        """统一牌库洗牌入口；洗牌使所有观察者对该牌库的占卜知识失效。"""
        target = self.state.players.index(player)
        self.rng.shuffle(player.deck)
        for key in [key for key in self._deck_knowledge if key[1] == target]:
            del self._deck_knowledge[key]

    def deck_info(self, viewer: int, target: int) -> list[dict]:
        """按真实牌序合并观察者的已知实例与连续未知区间；未知区间不含卡牌身份。"""
        known = self._deck_knowledge.get((viewer, target), set())
        groups: list[dict] = []
        first_unknown = None
        for position, card in enumerate(self.state.players[target].deck, 1):
            if card.uid in known:
                if first_unknown is not None:
                    groups.append({"kind": "backs", "first": first_unknown,
                                   "last": position - 1})
                    first_unknown = None
                groups.append({"kind": "card", "card": card.model_dump(mode="json"),
                               "position": position})
            elif first_unknown is None:
                first_unknown = position
        if first_unknown is not None:
            groups.append({"kind": "backs", "first": first_unknown,
                           "last": len(self.state.players[target].deck)})
        return groups

    def start(self) -> None:
        """游戏开始阶段：发起始手牌 →（调度阶段）→ 式神已入场 → 最左升 1 级 → 先手抽 1。"""
        for pi, p in enumerate(self.state.players):
            self.shuffle_deck(p)
            for card in p.deck:
                self._sync_hand_triggers(p, card)
            for _ in range(min(self.cfg(pi, "starting_hand"), len(p.deck))):
                card = p.deck.pop(0)
                self._assign_hand_seq(p, card)
                p.hand.append(card)  # 起始手牌静默发放，不发事件
                self._sync_hand_triggers(p, card)
            p.mulligans_left = self.config.mulligan_count
        self._register_game_card_triggers()
        if self.state.phase == "mulligan":
            self._log("对局开始：调度阶段（双方确认后式神入场）")
            return
        self._begin_battle()

    def _register_game_card_triggers(self) -> None:
        for cdef in self.db.cards.values():
            for block in cdef.triggers:
                if block.trigger_scope != "game":
                    continue
                for pi in range(len(self.state.players)):
                    self.triggers.register(
                        controller=pi, kind="card_trigger", block=block,
                        card_id=cdef.id, scope="game")

    def _begin_battle(self) -> None:
        """调度完成（或跳过调度）后：式神依次入场 → 游戏开始能力 → 最左升级 → 先手抽 1。"""
        self.state.phase = "battle"
        self._log("对局开始")
        for pi, p in enumerate(self.state.players):
            for si in range(len(p.shikigami)):
                self._register_shikigami_triggers(pi, si)
        # 游戏开始阶段能力（如书翁额外抽 1）：式神已入场，即使 0 级能力也可触发
        self.emit("on_game_start")
        self._drain_queue()
        for pi, p in enumerate(self.state.players):
            if p.shikigami:
                p.shikigami[0].level = 1  # 最左侧式神自动升至 1 级，其余 0 级未在场
                self._register_ability_countdown(pi, 0)  # 能力进场：注册倒计时能力块
                self.state.timeline.append({"k": "v", "v": "upgrade", "p": pi, "s": 0})
                self.emit("on_upgrade", player=pi, shikigami=0, level=1,
                          target=Ref(player=pi, shikigami=0))
        self.state.players[1].shield += self.config.second_player_shield  # 后手补偿
        # 先手玩家抽 1（其后手首个回合由回合开始阶段补抽，见 _start_turn）
        self.draw_cards(self.state.active, 1)
        self._start_turn()

    # ==================== 指令入口 ====================

    def _trace(self, kind, message, *, owner=None, seq=None, summary=None):
        message = str(message)[:_TRACE_MESSAGE_CHARS]
        if self.trace_sink is None:
            logging.getLogger("bwpro.battle").info(
                "%s seq=%s owner=%s：%s", kind, seq, owner, message)
            return
        entry = {"kind": kind, "message": message, "owner": owner}
        if seq is not None:
            entry["seq"] = seq
        if summary is not None:
            entry["summary"] = summary
        self.trace_sink(entry)

    def apply(self, cmd: dict) -> None:
        """校验并执行一条指令，然后清空触发队列。本地 GUI 与联机客户端共用此入口。

        流程：指令分发 → 对应 handler 执行状态变更/发出事件 → _drain_queue 结算
        该指令触发的所有延时效果。对局已结束时拒绝任何操作。
        以 "debug_" 开头的 op 会路由到 core/debug.py 的调试指令注册表。
        """
        op = cmd.get("op", "")
        fields = _CMD_TRACE_FIELDS.get(
            op, ("op", "player", "args") if op.startswith("debug_") else ("op", "player"))
        traced_cmd = {key: cmd[key] for key in fields if key in cmd}
        self._trace("cmd", json.dumps(traced_cmd, ensure_ascii=False, default=str),
                    owner=cmd.get("player", self.state.active))
        if self.state.winner is not None or self.state.pending_end:
            raise IllegalAction("对局已结束")
        if op.startswith("debug_"):
            if not self.config.enable_debug_commands:
                raise IllegalAction("调试指令已禁用")
            self._cmd_debug(cmd)
            self._drain_queue()
            return
        handlers = {
            "play_card": self._cmd_play_card,
            "assault": self._cmd_assault,
            "upgrade": self._cmd_upgrade,
            "end_turn": self._cmd_end_turn,
            "mulligan": self._cmd_mulligan,
            "ready": self._cmd_ready,
            "choose": self._cmd_choose,
        }
        handler = handlers.get(op)
        if handler is None:
            raise IllegalAction(f"未知指令: {op}")
        if self.state.pending_choice is not None and op != "choose":
            raise IllegalAction("存在待处理的选择（请先完成检视选牌）")
        if self.state.phase == "mulligan" and op not in ("mulligan", "ready"):
            raise IllegalAction("调度阶段：请先完成调度（mulligan/ready）")
        if (self.state.phase == "upgrade" and op != "upgrade"
                and not (op == "choose" and self.state.pending_choice is not None)):
            raise IllegalAction("升级阶段：请先完成升级")
        if self.state.phase == "battle" and op == "upgrade":
            raise IllegalAction("当前不在升级阶段")
        if op in ("play_card", "assault", "upgrade", "end_turn"):
            # 玩家动作开启新响应窗口（choose 为结算中挂起的续答、debug 为测试脚手架，
            # 均不开新窗口——窗口 = 两次玩家行动之间的完整结算）
            self._response_window += 1
        handler(cmd)
        self._drain_queue()

    def _cmd_debug(self, cmd: dict) -> None:
        """执行调试指令。name 为 op 去掉 "debug_" 前缀后的部分。"""
        name = cmd["op"][6:]
        fn = debug.DEBUG_COMMANDS.get(name)
        if fn is None:
            raise IllegalAction(f"未知调试指令: {name}")
        ctx = ExecContext(controller=cmd.get("player", self.state.active))
        fn(self, ctx, **cmd.get("args", {}))

    # ---------- 结算中交互选择（青灯夜谈：检视牌库顶选牌） ----------

    def _cmd_choose(self, cmd: dict) -> None:
        """choose 指令：结算中交互选择的统一作答入口。

        - kind="deck_top_pick"（青灯夜谈/明心）：从 options 中选一张置入手牌，然后洗牌库。
          每次重复都重新检视（洗牌后）牌库顶 count 张；最后一次选择后按 pending 的
          clear_orb 清空鬼火，并续跑挂起块的剩余步骤（_suspended）。
        - kind="mulligan_pick"（云游击中调度）：uid 给出手牌 → 换该张；uid 缺省/次数
          用尽 → 结束并洗牌库，续跑挂起块。
        - kind="discard_pick"（意外之喜/余辉）：uid 给出候选手牌 → 弃置该张；
          次数用尽/无候选 → 结束，续跑挂起块。
        - kind="search_deck_pick"（五道难题）：uid 给出牌库候选 → 原实例入手，
          应用 intensity_boost、洗牌并续跑挂起块；仅一个候选也挂起。
        - kind="card_name"（忘忧的旋律，两级）：stage="shikigami" 时 choice 给出
          敌方式神数据 id → 转 stage="card"（该式神可构筑牌池）；stage="card" 时
          choice 给出卡牌数据 id → 对 target_player 手牌+牌库移除全部同名牌，
          续跑挂起块。
        - kind="field_summon_pick"（残阳无影"选择召唤"）：choice 给出幻境牌数据 id
          → 凭空直接召唤对应幻境（不经使用事件），续跑挂起块。
        - kind="pick_generate"（三目委托线索"选择一张置入手牌"）：choice 给出卡牌
          数据 id → 生成（generated=True）入手，续跑挂起块。
        - kind="quest_complete_pick"（委托整理"使一张紧急委托视为达成"）：uid 给出
          手牌 → 该实例 mods["quest_done"] 置位，续跑挂起块。
        - kind="invocation_pick"（鬼切"选择一张鬼斩结附"）：choice 给出灵咒名
          → 对 pending 目标结附，续跑挂起块。
        - kind="divine"：uid+zone(top/bottom) 逐张决定位置；或 placements 给出完整排列，
          confirm=false 仅镜像当前排列，confirm=true 一次性结算；选择次序即同侧顺序。
        - kind="effect_pick"：choice 给出尚未选过的效果 id，执行其参数化 steps。
        - kind="hand_deck_pick"：uid 给出手牌，按 pending.position 置于牌顶/底。
        """
        pending = self.state.pending_choice
        if pending is None:
            raise IllegalAction("当前没有待处理的选择")
        if pending.get("kind") == "mulligan_pick":
            self._cmd_battle_mulligan_choose(cmd, pending)
            return
        if pending.get("kind") == "discard_pick":
            self._cmd_discard_pick_choose(cmd, pending)
            return
        if pending.get("kind") == "search_deck_pick":
            self._cmd_search_deck_choose(cmd, pending)
            return
        if pending.get("kind") == "card_name":
            self._cmd_card_name_choose(cmd, pending)
            return
        if pending.get("kind") == "field_summon_pick":
            self._cmd_field_summon_choose(cmd, pending)
            return
        if pending.get("kind") == "pick_generate":
            self._cmd_pick_generate_choose(cmd, pending)
            return
        if pending.get("kind") == "invocation_pick":
            self._cmd_invocation_pick_choose(cmd, pending)
            return
        if pending.get("kind") == "quest_complete_pick":
            self._cmd_quest_complete_choose(cmd, pending)
            return
        if pending.get("kind") == "divine":
            self._cmd_divine_choose(cmd, pending)
            return
        if pending.get("kind") == "effect_pick":
            self._cmd_effect_pick_choose(cmd, pending)
            return
        if pending.get("kind") == "field_pick":
            self._cmd_field_pick_choose(cmd, pending)
            return
        if pending.get("kind") == "hand_deck_pick":
            self._cmd_hand_deck_pick_choose(cmd, pending)
            return
        if pending.get("kind") != "deck_top_pick":
            raise IllegalAction(f"未知选择类型: {pending.get('kind')}")
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        p = self.state.players[pi]
        uid = cmd.get("uid")
        if uid not in pending["options"]:
            raise IllegalAction("不在可检视的牌之列")
        card = next((c for c in p.deck if c.uid == uid), None)
        if card is None:
            raise IllegalAction("该牌已不在牌库中")
        self.move_card(p, card, "hand", reason="pick")
        self.shuffle_deck(p)  # 按原文"然后洗牌库"：每次选择后都洗牌
        self.state.pending_choice = None
        if not self._open_deck_top_pick(pi, pending["count"],
                                        pending["remaining"] - 1):
            # 重复结束（或牌库已空无可检视）：续跑挂起块
            self._resume_suspended()

    def _append_suspended_after(self, after) -> None:
        """把收尾/外层续跑接到当前挂起链，避免嵌套选择覆盖尚未完成的块。"""
        current = self._suspended
        assert current is not None
        previous = current[3] if len(current) > 3 else None
        if previous is None:
            chained = after
        else:
            def chained() -> None:
                previous()
                if self.state.pending_choice is None:
                    after()
                elif self._suspended is not None:
                    self._append_suspended_after(after)
        self._suspended = (*current[:3], chained)

    def _resume_suspended(self) -> None:
        """续跑交互选择挂起块；战斗牌可附带效果结算完毕后的统一收尾。"""
        if self._suspended is None:
            return
        suspended = self._suspended
        self._suspended = None
        block, ctx, start = suspended[:3]
        after = suspended[3] if len(suspended) > 3 else None
        self._resolve_block(block, ctx, start)
        if after is not None:
            if self.state.pending_choice is None:
                after()
            elif self._suspended is not None:
                self._append_suspended_after(after)

    def _open_deck_top_pick(self, pi: int, count: int, remaining: int) -> bool:
        """开启一次牌库顶挑选：设置 pending_choice 挂起等待 choose 指令；返回是否挂起。
        重复次数耗尽或牌库无可检视牌时不挂起（返回 False，由调用方走收尾）。"""
        p = self.state.players[pi]
        options = [c.uid for c in p.deck[:count]]
        if remaining <= 0 or not options:
            return False
        self.state.pending_choice = {
            "kind": "deck_top_pick", "player": pi, "count": count,
            "options": options, "remaining": remaining,
        }
        self._log(f"{p.name} 检视牌库顶 {len(options)} 张牌（选择一张置入手牌）")
        return True

    def _open_divine(self, ctx: ExecContext, target_player: int, count: int) -> bool:
        from_shikigami = ctx.source is not None and ctx.source.shikigami is not None
        bonus = sum(1 for s in self.state.players[ctx.controller].shikigami
                    if from_shikigami and s.in_play and s.form is not None
                    and "divine_bonus" in self.db.cards[s.form.id].tags)
        p = self.state.players[target_player]
        actual = min(len(p.deck), max(0, int(count) + bonus))
        if actual <= 0:
            self.emit("on_divine", player=target_player, source=ctx.source,
                      source_player=ctx.controller, count=0)
            return False
        cards = list(p.deck[:actual])
        self._deck_knowledge.setdefault((ctx.controller, target_player), set()).update(
            card.uid for card in cards)
        self.state.pending_choice = {
            "kind": "divine", "player": ctx.controller,
            "target_player": target_player, "source_player": ctx.controller,
            "source": ([ctx.source.player, ctx.source.shikigami]
                       if ctx.source is not None else None),
            "count": actual, "options": [c.uid for c in cards],
            "previews": [{"uid": c.uid, "card_id": c.id} for c in cards],
            "placements": [],
        }
        self._log(f"{self.state.players[ctx.controller].name} 为{p.name}占卜 {actual} 张牌")
        return True

    def _cmd_divine_choose(self, cmd: dict, pending: dict) -> None:
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待来源玩家作答）")
        placements = cmd.get("placements")
        if placements is not None:
            confirm = cmd.get("confirm", False)
            if type(confirm) is not bool or not isinstance(placements, list):
                raise IllegalAction("占卜排列格式非法")
            if any(not isinstance(item, dict) for item in placements):
                raise IllegalAction("占卜排列格式非法")
            uids = [item.get("uid") for item in placements]
            zones = [item.get("zone") for item in placements]
            if any(type(uid) is not int for uid in uids):
                raise IllegalAction("占卜排列格式非法")
            if any(zone not in ("top", "bottom") for zone in zones):
                raise IllegalAction("占卜须指定置于牌顶或牌底")
            if (len(placements) != len(pending["options"])
                    or len(set(uids)) != len(uids)
                    or set(uids) != set(pending["options"])):
                raise IllegalAction("每张待选牌恰好出现一次")
            placements = [{"uid": item["uid"], "zone": item["zone"]}
                          for item in placements]
            if not confirm:
                pending["placements"] = placements
                return
            p = self.state.players[pending["target_player"]]
            for item in placements:
                card = next(c for c in p.deck if c.uid == item["uid"])
                self._log(
                    f"【{self.db.cards[card.id].name}】置于牌"
                    f"{'顶' if item['zone'] == 'top' else '底'}", owner=pi)
            self._apply_divine_placements(pending, placements)
            return
        uid = cmd.get("uid")
        if uid not in pending["options"]:
            raise IllegalAction("不在本次占卜的牌之列")
        zone = cmd.get("zone")
        if zone not in ("top", "bottom"):
            raise IllegalAction("占卜须指定置于牌顶或牌底")
        pending["options"].remove(uid)
        pending["previews"] = [x for x in pending["previews"] if x["uid"] != uid]
        pending["placements"].append({"uid": uid, "zone": zone})
        p = self.state.players[pending["target_player"]]
        card = next(c for c in p.deck if c.uid == uid)
        self._log(f"【{self.db.cards[card.id].name}】置于牌{'顶' if zone == 'top' else '底'}",
                  owner=pi)
        if not pending["options"]:
            self._apply_divine_placements(pending, pending["placements"])

    def _apply_divine_placements(self, pending: dict, placements: list[dict]) -> None:
        """按完整排列一次性重排占卜牌，并续跑来源效果。"""
        top = [item["uid"] for item in placements if item["zone"] == "top"]
        bottom = [item["uid"] for item in placements if item["zone"] == "bottom"]
        p = self.state.players[pending["target_player"]]
        chosen_uids = set(top + bottom)
        selected = {c.uid: c for c in p.deck if c.uid in chosen_uids}
        rest = [c for c in p.deck if c.uid not in chosen_uids]
        p.deck[:] = ([selected[uid] for uid in top] + rest
                     + [selected[uid] for uid in bottom])
        src = pending.get("source")
        source = Ref(player=src[0], shikigami=src[1]) if src else None
        self.state.pending_choice = None
        self.emit("on_divine", player=pending["target_player"], source=source,
                  source_player=pending["source_player"], count=pending["count"])
        self._resume_suspended()

    def _log_mulligan(self, player: PlayerState, remaining: int) -> None:
        pi = self.state.players.index(player)
        self._log(f"{player.name} 调度了一张手牌（剩余 {remaining} 次）", owner=pi)
        self._log(f"{player.name} 进行了调度", owner=1 - pi)

    def _cmd_battle_mulligan_choose(self, cmd: dict, pending: dict) -> None:
        """战中调度（云游）作答：uid 给出 → 换该张手牌（_swap_hand_card 核心）；
        uid 缺省 / 次数用尽 / 无手牌可换 → 结束，按 pending 的 shuffle 洗牌库，
        并续跑挂起块的剩余步骤（_suspended）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        p = self.state.players[pi]
        uid = cmd.get("uid")
        card = next((c for c in p.hand if c.uid == uid), None) if uid else None
        if uid and card is None:
            raise IllegalAction("手牌中没有这张牌")
        if card is not None and p.deck:
            self._swap_hand_card(p, card)
            pending["remaining"] -= 1
            pending["swapped"] = pending.get("swapped", 0) + 1
            pending["options"] = [owned.uid for owned in p.hand]
            self._log_mulligan(p, pending["remaining"])
        else:
            card = None
        if card is None or pending["remaining"] <= 0 or not p.hand:
            self.state.pending_choice = None
            if pending.get("shuffle") and pending.get("swapped"):
                self.shuffle_deck(p)
                self._log(f"{p.name} 洗了牌库")
            self._resume_suspended()

    def _open_field_summon_pick(self, pi: int, options: list[int], *,
                                intensity: int | None = None,
                                source: Ref | None = None,
                                appearance_source: int | None = None) -> bool:
        """开启"选择召唤幻境"交互（残阳无影，kind="field_summon_pick"）：选项 = 可召唤
        幻境牌的数据 id 列表（>1 张才挂起，由 summon_field 保证）；作答键 choice
        （数据 id，同 card_name）。intensity 覆写/来源随 pending 传递（source 序列化
        为 [player, shikigami] 下标对）。"""
        p = self.state.players[pi]
        self.state.pending_choice = {
            "kind": "field_summon_pick", "player": pi, "options": list(options),
            "intensity": intensity, "appearance_source": appearance_source,
            "source": ([source.player, source.shikigami]
                       if source is not None else None),
        }
        self._log(f"{p.name} 选择要召唤的幻境")
        return True

    def _cmd_field_summon_choose(self, cmd: dict, pending: dict) -> None:
        """选择召唤幻境作答：choice 给出幻境牌数据 id → 凭空实例直接召唤（不经使用
        事件、不耗火、耐久=卡牌标注值或覆写值，走 _summon_field 完整流程），
        清 pending 并续跑挂起块（_suspended）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        choice = cmd.get("choice")
        if choice not in pending["options"]:
            raise IllegalAction("不在可召唤的幻境之列")
        cdef = self.db.cards[int(choice)]
        src = pending.get("source")
        source = Ref(player=src[0], shikigami=src[1]) if src else None
        self._summon_field(pi, None, cdef, source, reason="效果召唤",
                           intensity_override=pending.get("intensity"),
                           appearance_source=pending.get("appearance_source"))
        self.state.pending_choice = None
        self._resume_suspended()

    def _open_pick_generate(self, pi: int, options: list[int],
                            unique_ext: str | None = None,
                            appearance_source: int | None = None) -> bool:
        """开启"选择一张生成入手"交互（三目委托线索，kind="pick_generate"）：选项 =
        可生成卡牌的数据 id 列表（>1 张才挂起，由 pick_generate 动作保证）；作答键
        choice（数据 id，同 field_summon_pick）。unique_ext 随 pending 传递（觉醒·三目
        "不重复"账本题 quest_clues_seen 记账）。"""
        p = self.state.players[pi]
        self.state.pending_choice = {
            "kind": "pick_generate", "player": pi, "options": list(options),
            "unique_ext": unique_ext, "appearance_source": appearance_source,
        }
        self._log(f"{p.name} 选择一张牌置入手牌")
        return True

    def _cmd_pick_generate_choose(self, cmd: dict, pending: dict) -> None:
        """选择生成作答：choice 给出卡牌数据 id → 新建生成实例（generated=True）入手
        （走生成点统一快照），按 pending 的 unique_ext 记账（不重复抽取口径），
        清 pending 并续跑挂起块（_suspended）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        choice = cmd.get("choice")
        if choice not in pending["options"]:
            raise IllegalAction("不在可生成的牌之列")
        p = self.state.players[pi]
        cdef = self.db.cards[int(choice)]
        inst = CardInstance(
            uid=self.state.next_uid, id=cdef.id, generated=True,
            appearance_source=pending.get("appearance_source"))
        self.state.next_uid += 1
        self.move_card(p, inst, "hand", reason="generate")
        cdef = self._materialize(p, inst, cdef)  # 生成点统一快照（断罪 form_power_delta 等）
        if pending.get("unique_ext"):
            p.ext.setdefault(pending["unique_ext"], []).append(cdef.id)
        self.state.pending_choice = None
        self._resume_suspended()

    def _cmd_effect_pick_choose(self, cmd: dict, pending: dict) -> None:
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        choice = cmd.get("choice")
        if choice not in pending["options"]:
            raise IllegalAction("不在尚未生效过的效果之列")
        selected = next(c for c in pending["choices"] if c["id"] == choice)
        p = self.state.players[pi]
        p.ext.setdefault(pending["ledger"], []).append(choice)
        self.state.pending_choice = None
        block = EffectBlock(steps=[Step.model_validate(st) for st in selected.get("steps", [])])
        self._resolve_block(block, ExecContext(controller=pi))
        self._resume_suspended()

    def _open_field_pick(self, ctx: ExecContext, candidates: list, *, action: str,
                         amount: int = 0, keyword: str | None = None) -> None:
        self.state.pending_choice = {
            "kind": "field_pick", "player": ctx.controller,
            "options": [f"{pi}:{ph.card.uid}" for pi, _idx, ph in candidates],
            "previews": [{"choice": f"{pi}:{ph.card.uid}", "card_id": ph.card.id,
                          "player": pi, "intensity": ph.intensity}
                         for pi, _idx, ph in candidates],
            "action": action, "amount": int(amount), "keyword": keyword,
            "source": ([ctx.source.player, ctx.source.shikigami]
                       if ctx.source is not None else None),
        }

    def _cmd_field_pick_choose(self, cmd: dict, pending: dict) -> None:
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待来源玩家作答）")
        choice = cmd.get("choice")
        if choice not in pending["options"]:
            raise IllegalAction("不在当前幻境候选之列")
        owner, uid = choice.split(":", 1)
        ph = next((f for f in self.state.players[int(owner)].fields
                   if f.card.uid == int(uid)), None)
        if ph is None:
            raise IllegalAction("该幻境已离场")
        source = pending.get("source")
        ctx = ExecContext(controller=pi, source=Ref(player=source[0], shikigami=source[1])
                          if source is not None else None)
        actions.apply_field_operation(
            self, ctx, int(owner), ph, action=pending["action"],
            amount=pending.get("amount", 0), keyword=pending.get("keyword"))
        self.state.pending_choice = None
        self._resume_suspended()

    def _cmd_hand_deck_pick_choose(self, cmd: dict, pending: dict) -> None:
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        p = self.state.players[pi]
        uid = cmd.get("uid")
        if uid not in pending["options"]:
            raise IllegalAction("不在可选择的手牌之列")
        card = next((c for c in p.hand if c.uid == uid), None)
        if card is None:
            raise IllegalAction("手牌中没有这张牌")
        position = pending["position"]
        self.move_card(p, card, "deck")
        if position == "top":
            p.deck.insert(0, p.deck.pop())
        self._log(f"{p.name} 将一张手牌置于牌{'顶' if position == 'top' else '底'}",
                  owner=pi)
        self.state.pending_choice = None
        self._resume_suspended()

    def _open_invocation_pick(self, pi: int, options: list[str],
                              target: Ref | None, source: Ref | None) -> bool:
        """开启"选择灵咒结附"交互（鬼切"选择一张鬼斩结附"，kind="invocation_pick"）：
        选项 = 灵咒名列表（>1 个才挂起，由 choose_invocation 动作保证）；作答键
        choice（灵咒名，同 pick_generate）。结附目标/来源随 pending 传递（Ref 序列化
        为 [player, shikigami] 下标对）。"""
        p = self.state.players[pi]
        self.state.pending_choice = {
            "kind": "invocation_pick", "player": pi, "options": list(options),
            "target": ([target.player, target.shikigami]
                       if target is not None else None),
            "source": ([source.player, source.shikigami]
                       if source is not None else None),
        }
        self._log(f"{p.name} 选择一张灵咒牌结附")
        return True

    def _cmd_invocation_pick_choose(self, cmd: dict, pending: dict) -> None:
        """选择灵咒作答：choice 给出灵咒名 → 对 pending 的目标结附该灵咒（来源所属
        牌手 = 作答方；走 attach_invocation 完整流程——唯一性/事件照常），
        清 pending 并续跑挂起块（_suspended）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        choice = cmd.get("choice")
        if choice not in pending["options"]:
            raise IllegalAction("不在可选的灵咒之列")
        tref = pending.get("target")
        if tref is None:
            raise IllegalAction("灵咒结附缺少目标")
        sref = pending.get("source")
        self.attach_invocation(
            str(choice), player=pi,
            source=Ref(player=sref[0], shikigami=sref[1]) if sref else None,
            target=Ref(player=tref[0], shikigami=tref[1]))
        self.state.pending_choice = None
        self._resume_suspended()

    def _open_quest_complete_pick(self, pi: int, options: list[int]) -> bool:
        """开启"使一张紧急委托视为达成"交互（委托整理，kind="quest_complete_pick"）：
        选项 = 手牌中可标记卡牌的 uid 列表（>1 张才挂起，由 quest_complete 动作保证）；
        作答键 uid（同 discard_pick）。"""
        p = self.state.players[pi]
        self.state.pending_choice = {
            "kind": "quest_complete_pick", "player": pi, "options": list(options),
        }
        self._log(f"{p.name} 选择一张紧急委托使其视为达成")
        return True

    def _cmd_quest_complete_choose(self, cmd: dict, pending: dict) -> None:
        """委托整理作答：uid 给出手牌 → 该实例 mods["quest_done"] 置位（[条件]使用前提
        视为满足，_play_condition_met 读取），清 pending 并续跑挂起块（_suspended）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        uid = cmd.get("uid")
        if uid not in pending["options"]:
            raise IllegalAction("不在可选的手牌之列")
        p = self.state.players[pi]
        card = next((c for c in p.hand if c.uid == uid), None)
        if card is None:
            raise IllegalAction("该牌已不在手牌中")
        card.mods["quest_done"] = True
        self._log(f"{p.name} 的【{self.db.cards[card.id].name}】委托条件视为达成",
                  owner=pi)  # 手牌内部状态变化仅所属方可见（改进②）
        self.state.pending_choice = None
        self._resume_suspended()

    def _open_search_deck_pick(self, pi: int, options: list[int], *,
                               intensity_boost: int = 0) -> bool:
        """牌库选择检索（五道难题）：按 uid 列出候选；即使只有一张也挂起。"""
        if not options:
            return False
        self.state.pending_choice = {
            "kind": "search_deck_pick", "player": pi, "options": list(options),
            "intensity_boost": int(intensity_boost),
        }
        self._log(f"{self.state.players[pi].name} 从牌库选择一张牌置入手牌")
        return True

    def _cmd_search_deck_choose(self, cmd: dict, pending: dict) -> None:
        """牌库选择检索作答：所选原实例入手、应用耐久修饰、洗牌并续跑挂起块。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        uid = cmd.get("uid")
        if uid not in pending["options"]:
            raise IllegalAction("不在可选的牌库卡牌之列")
        p = self.state.players[pi]
        card = next((c for c in p.deck if c.uid == uid), None)
        if card is None:
            raise IllegalAction("该牌已不在牌库中")
        cdef = self.db.cards[card.id]
        self.move_card(p, card, "hand", reason="search")
        boost = int(pending.get("intensity_boost", 0))
        if boost:
            card.mods["intensity_boost"] = boost
        cdef = self._materialize(p, card, cdef)
        self.shuffle_deck(p)
        self._log(f"{p.name} 洗了牌库")
        self.state.pending_choice = None
        self._resume_suspended()

    def _open_discard_pick(self, pi: int, remaining: int,
                           card_type: str | None = None) -> bool:
        """开启一次交互弃牌：设置 pending_choice kind="discard_pick" 挂起等待
        choose 指令；card_type 限定候选主类型。无候选或次数耗尽时不挂起。"""
        p = self.state.players[pi]
        options = [c.uid for c in p.hand
                   if card_type is None or self.db.cards[c.id].card_type == card_type]
        if remaining <= 0 or not options:
            return False
        self.state.pending_choice = {
            "kind": "discard_pick", "player": pi, "remaining": remaining,
            "options": options,
        }
        if card_type is not None:
            self.state.pending_choice["card_type"] = card_type
        self._log(f"{p.name} 选择一张手牌弃置")
        return True

    def _cmd_discard_pick_choose(self, cmd: dict, pending: dict) -> None:
        """交互弃牌作答：uid 给出手牌 → 弃置该张（同 discard 的弃牌核心：日志 +
        移入墓地）；次数用尽/无候选 → 结束并续跑挂起块（_suspended）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        p = self.state.players[pi]
        uid = cmd.get("uid")
        if uid not in pending["options"]:
            raise IllegalAction("不在可选的手牌之列")
        card = next((c for c in p.hand if c.uid == uid), None)
        if card is None:
            raise IllegalAction("该牌已不在手牌中")
        self._log(f"{p.name} 弃掉了【{self.db.cards[card.id].name}】")
        self.move_card(p, card, "graveyard", reason="effect")
        self.state.pending_choice = None
        if not self._open_discard_pick(pi, pending["remaining"] - 1,
                                       pending.get("card_type")):
            self._resume_suspended()

    def _open_card_name_pick(self, pi: int) -> bool:
        """开启忘忧的旋律两级选择（kind="card_name"）：stage="shikigami" 列出敌方
        全部式神数据 id（含气绝，未离场；等级 ≥1 即已参战的出战队列成员；变形/替换/
        占位中的式神按裁决(4) 视为原式神——列原式神 id）。
        敌方无可选式神时不挂起（返回 False）。"""
        ep = self.state.players[1 - pi]
        options = list(dict.fromkeys(
            self._card_owner_sid(s) for s in ep.shikigami
            if not s.despawned and s.level >= 1))
        if not options:
            return False
        self.state.pending_choice = {
            "kind": "card_name", "player": pi, "stage": "shikigami",
            "options": options, "target_player": 1 - pi,
        }
        self._log(f"{self.state.players[pi].name} 选择敌方式神的一张牌名")
        return True

    def _cmd_card_name_choose(self, cmd: dict, pending: dict) -> None:
        """忘忧的旋律作答：stage="shikigami" → 按所选式神算可构筑牌池（非衍生、非未加入、
        本家卡 + 作为第二所属式神的协战牌，口径同 client.deckbuilder.buildable_cards）
        转 stage="card"；stage="card" → 对 target_player 手牌+牌库移除全部同名牌
        （purge_copies 核心；刚使用/在场的同名实体不在两区域，不受影响），
        清 pending 并续跑挂起块。作答键统一为 choice（数据 id，非 uid）。"""
        pi = cmd.get("player", self.state.active)
        if pi != pending["player"]:
            raise IllegalAction("不是你的选择（等待对应玩家作答）")
        choice = cmd.get("choice")
        if choice not in pending["options"]:
            raise IllegalAction("不在可选之列")
        if pending["stage"] == "shikigami":
            sid = int(choice)
            pool = sorted(c.id for c in self.db.cards.values()
                          if not c.token and not c.unreleased
                          and (c.shikigami == sid
                               or (c.card_type == "reinforce"
                                   and c.shikigami2 == sid)))
            if not pool:
                raise IllegalAction("该式神没有可选择的牌")
            pending["stage"] = "card"
            pending["options"] = pool
            self._log(f"选择了 {self.db.shikigami[sid].name}，选择其一张牌名")
            return
        # stage == "card"：移除目标方手牌+牌库中的全部同名牌
        cid = int(choice)
        tp = self.state.players[pending["target_player"]]
        copies = [c for c in tp.hand if c.id == cid] + [c for c in tp.deck if c.id == cid]
        for c in copies:
            self.move_card(tp, c, "exiled")
        self._log(f"{tp.name} 的 {len(copies)} 张【{self.db.cards[cid].name}】被移除")
        self.state.pending_choice = None
        self._resume_suspended()

    def _clear_orb(self, p: PlayerState, pi: int) -> None:
        """清空玩家鬼火（吸魂灯/青灯夜谈"清空你的鬼火"）；emit on_orb_changed。
        一次性变化（如 2→0 不经过 1，不触发"鬼火变为 1"类条件）。"""
        old = p.orb
        p.orb = 0
        if old != 0:
            self.emit("on_orb_changed", player=pi, old=old, new=0, reason="清空鬼火")

    def _pay_orb(self, p: PlayerState, pi: int, cost: int, reason: str) -> None:
        """支付鬼火（使用牌/出击/响应的消耗）：变化后 emit on_orb_changed（old→new）。
        即时时机——付费点先于效果结算，"鬼火变为 1"类响应可插入于效果之前。
        任一方场上有 clear_orb_on_spend 幻境时，实际付费后清空付费方鬼火。"""
        if cost <= 0:
            return
        old = p.orb
        p.orb = max(0, p.orb - cost)
        if p.orb != old:
            self.emit("on_orb_changed", player=pi, old=old, new=p.orb, reason=reason)
        if cost > 0 and any("clear_orb_on_spend" in self.db.cards[f.card.id].tags
                            for pl in self.state.players for f in pl.fields):
            self._clear_orb(p, pi)

    # ---------- 能量（不夜之火批次；上限 10、气绝保留） ----------

    def _gain_energy(self, p: PlayerState, i: int, n: int, *, emit_event: bool = True) -> int:
        """式神获得 n 点能量（上限 10），返回实际获得量。

        实际获得量 > 0 且 emit_event 时 emit on_energy_gained（延时时机；payload 含
        old/new/amount=实际获得量——按量监听用 old:0 类条件判首次获得）。emit_event=False
        供"获得能量时"类监听内部追加（烟烟罗觉醒改为两倍），防递归。"""
        s = p.shikigami[i]
        old = s.energy
        s.energy = min(10, s.energy + n)
        gained = s.energy - old
        # 满上限（实际获得 0）仍发"时"时机（维护者定案，对照满生命治疗）：amount=0、old==new；
        # 能量体系只有"时"（on_energy_gained）没有"后"（无 on_after_energy_gained，
        # 对照 on_heal/on_after_heal 双时机——此处注释注明差异）
        if emit_event and (gained > 0 or n > 0):
            pi0 = self.state.players.index(p)
            self.emit("on_energy_gained", player=pi0,
                      target=Ref(player=pi0, shikigami=i),
                      old=old, new=s.energy, amount=gained)
        if gained > 0:
            self._settle(f"【能量】{self.db.shikigami[s.id].name} 能量 {old}→{s.energy}")
            self._refresh_stat_auras()  # 能量变化点：动态能量光环缓存重算
            self._visual_stat(Ref(player=self.state.players.index(p), shikigami=i))
        return gained

    def _energy_free_available(self, pi: int) -> bool:
        """能量免单（觉醒·日和坊"每回合一次，消耗能量时改为不消耗"）：
        本回合名额未消耗（ext energy_free_turn）且有在场已觉醒日和坊。"""
        p = self.state.players[pi]
        if not p.ext.get("energy_free_turn"):
            return False
        return any(s.in_play and s.id == _RIHEFANG_SHIKIGAMI and s.awakened is not None
                   for s in p.shikigami)

    @staticmethod
    def _energy_life_substitute(s: ShikigamiState) -> bool:
        """生命代偿提供者谓词：在场日和坊（基础能力，引擎直读 id）或带
        energy_life_substitute ext 标记（扩展预留）。代偿仅当支付方即提供者本人
        时生效（全卡盘点(12)——_can_pay_energy/_spend_energy 对支付式神调用）。"""
        return s.in_play and (s.id == _RIHEFANG_SHIKIGAMI
                              or bool(s.ext.get("energy_life_substitute")))

    def _can_pay_energy(self, p: PlayerState, i: int, n: int) -> bool:
        """能量可支付判定（不变异；_spend_energy 的同谓词预检）：
        免单名额可用 / 能量足够 / 支付方即日和坊本人时以其生命代偿差额
        （代偿后生命不降到 0；全卡盘点(12)：代偿仅限日和坊自身耗能，
        其他己方式神耗能不再以日和坊生命代偿）。"""
        if n <= 0:
            return True
        if self._energy_free_available(self.state.players.index(p)):
            return True
        s = p.shikigami[i]
        if s.energy >= n:
            return True
        lack = n - s.energy
        return self._energy_life_substitute(s) and s.health - lack >= 1

    def _spend_energy(self, p: PlayerState, i: int, n: int) -> bool:
        """支付 n 点能量：免单名额（置 False 消耗）→ 能量足够直扣 → 支付方即日和坊
        本人时以生命代偿差额（直扣生命、非伤害、不降到 0）。支付失败返回 False
        （调用方应先 _can_pay_energy 预检，正常不会到此）。"""
        if n <= 0:
            return True
        pi = self.state.players.index(p)
        s = p.shikigami[i]
        if self._energy_free_available(pi):
            p.ext["energy_free_turn"] = False
            self._settle(f"【能量】{self.db.shikigami[s.id].name} 的 {n} 点能量消耗被免单"
                         f"（觉醒·日和坊）")
            return True
        if s.energy >= n:
            s.energy -= n
            self._settle(f"【能量】{self.db.shikigami[s.id].name} 消耗 {n} 点能量"
                         f"（剩余 {s.energy}）")
            self._refresh_stat_auras()  # 能量变化点：动态能量光环缓存重算
            self._visual_stat(Ref(player=pi, shikigami=i))
            return True
        lack = n - s.energy
        if self._energy_life_substitute(s) and s.health - lack >= 1:
            s.energy = 0
            s.health -= lack  # 生命代偿：直扣生命，非伤害（不走伤害管线，不触发伤害事件）
            self._settle(f"【能量】{self.db.shikigami[s.id].name} 以 {lack} 点生命代偿能量"
                         f"（剩余生命 {s.health}）")
            self._refresh_stat_auras()  # 能量变化点：动态能量光环缓存重算
            self._visual_stat(Ref(player=pi, shikigami=i))
            return True
        return False

    # ---------- 调度（游戏开始阶段） ----------

    def _cmd_mulligan(self, cmd: dict) -> None:
        """调度：先从牌库随机选择换出牌，再把换入牌放到其原位置。

        完整规则（docs/rules.md 调度事件流程）包含加护/蚀印移除、灵咒移除、洗牌后
        时机等，暂不处理；"已展示"状态传递已在 _swap_hand_card 落实（rules 528-533）。
        双方各自限次。
        """
        if self.state.phase != "mulligan":
            raise IllegalAction("当前不在调度阶段")
        p = self.state.players[self._mulligan_player(cmd)]
        if p.mulligan_done:
            raise IllegalAction(f"{p.name} 已完成调度")
        if p.mulligans_left < 1:
            raise IllegalAction("调度次数已用完")
        if not p.hand or not p.deck:
            p.mulligan_done = True
            if all(player.mulligan_done for player in self.state.players):
                self._begin_battle()
            return
        uid = cmd.get("uid")
        card = next((c for c in p.hand if c.uid == uid), None)
        if card is None:
            raise IllegalAction("手牌中没有这张牌")
        self._swap_hand_card(p, card)
        p.mulligans_left -= 1
        self._log_mulligan(p, p.mulligans_left)
        if p.mulligans_left == 0:
            self.shuffle_deck(p)
            self._log(f"{p.name} 洗了牌库")
            p.mulligan_done = True
        if all(p.mulligan_done for p in self.state.players):
            self._begin_battle()

    def _swap_hand_card(self, p: PlayerState, card: CardInstance) -> None:
        """调度换牌核心：先随机选择换出牌，再与换入牌交换各自原位置
        （换出牌继承换入牌的顺序编号，同 UID 不会立即回抽）。开局与战中调度共用。

        展示状态细则（docs/rules.md 第二十一章；以下按 rules 术语——
        "换入牌"=返回牌库的手牌，"换出牌"=牌库抽上的新牌）：
        换入牌具有"已展示"则失去（rules 528）；换入牌原本具有"已展示"则换出牌
        获得"已展示"（rules 530）。换出牌入手经统一钩子 _enter_hand 发点。"""
        idx = p.hand.index(card)
        old_seq = card.hand_seq
        had_revealed = bool(card.mods.pop("revealed", None))  # 换入牌失去已展示
        p.hand.pop(idx)
        self._sync_hand_triggers(p, card)
        # 先从原牌库选择换出牌，再把换入牌放到其原位置；同 UID 不会立即回抽。
        new_idx = self.rng.randint(0, len(p.deck) - 1)
        new_card = p.deck[new_idx]
        p.deck[new_idx] = card
        logging.getLogger("bwpro.battle").info(
            "调度换出：player=%s uid=%s id=%s name=%s hand->deck",
            self.state.players.index(p), card.uid, card.id, self.db.cards[card.id].name)
        self._log_card_move(p, card, "deck", "hand", None, had_revealed, False)
        self._sync_hand_triggers(p, card)
        logging.getLogger("bwpro.battle").info(
            "调度换入：player=%s uid=%s id=%s name=%s deck->hand",
            self.state.players.index(p), new_card.uid, new_card.id, self.db.cards[new_card.id].name)
        self._sync_hand_triggers(p, new_card)
        if new_card.invocations:
            # 换出牌结附的灵咒直接移除而不生效（rules.md 第二十一章；调度非抽牌）
            new_card.invocations = []
            self._log(f"【{self.db.cards[new_card.id].name}】上结附的灵咒移除（调度换出）",
                      owner=self.state.players.index(p))  # 换出哪张牌仅所属方可见（改进②）
        new_card.hand_seq = old_seq                                 # 换出牌继承换回牌的顺序编号
        p.hand.insert(idx, new_card)
        self._sync_hand_triggers(p, new_card)
        if had_revealed:
            new_card.mods["revealed"] = True  # 换入牌原本已展示 → 换出牌获得已展示
        self._log_card_move(p, new_card, "hand", "deck", None, had_revealed, False)
        self._enter_hand(p, new_card)

    def _cmd_ready(self, cmd: dict) -> None:
        """确认完成调度（可以不用满次数）。双方均确认后进入对战阶段。"""
        if self.state.phase != "mulligan":
            raise IllegalAction("当前不在调度阶段")
        p = self.state.players[self._mulligan_player(cmd)]
        if p.mulligan_done:
            return
        if self.config.mulligan_count > p.mulligans_left:
            self.shuffle_deck(p)
            self._log(f"{p.name} 洗了牌库")
        p.mulligan_done = True
        self._log(f"{p.name} 完成调度")
        if all(p.mulligan_done for p in self.state.players):
            self._begin_battle()

    def _mulligan_player(self, cmd: dict) -> int:
        pi = cmd.get("player")
        if pi not in (0, 1):
            raise IllegalAction("调度指令需要 player（0/1）")
        return pi

    def _ref_display(self, ref: Ref) -> str:
        """报错用的目标称呼（输入本身非法时回退"该目标"，报错路径不再抛错）。"""
        try:
            pl = self.state.players[ref.player]
            if ref.shikigami is None:
                return pl.name
            s = pl.shikigami[ref.shikigami]
            return self.db.shikigami[s.id].name
        except (IndexError, KeyError):
            return "该目标"

    def _choose_target_error(self, want: Ref, spec, second: bool = False) -> str:
        """选择目标不合法的具体原因：能进不过滤帷幕的池但被指定池排除 = 目标持[帷幕]；
        否则为不在目标池范围/不满足过滤条件（给出目标池描述）。"""
        which = "第二目标" if second else "目标"
        if want in targets.spec_pool_refs(self, spec, self.state.active):
            return f"{which}不合法：{self._ref_display(want)}拥有[帷幕]，不可被指定"
        return f"{which}不合法：须选择{_POOL_DESC.get(spec.pool, spec.pool)}"

    def _usage_target_error(self, p: PlayerState, cdef: CardDef,
                            method: PlayMethod | None) -> str | None:
        """与正式出牌同口径：主/第二目标池为空且无 optional 豁免时不可用。"""
        eff_target = self.card_target(p, cdef, method)
        for spec in (eff_target, cdef.target2):
            if spec is None or spec.kind != "choose":
                continue
            pool = targets.spec_pool_refs(self, spec, self.state.active, targeted=True)
            optional = bool((spec.model_extra or {}).get("optional"))
            if not pool and not optional:
                return "没有合法目标"
        return None

    def reinforce_sub_option_error(self, pi: int, cdef: CardDef,
                                   choice: int) -> str | None:
        """协战牌子选项合法性预检（裁决(16) GUI 多择引导：列出全部子选项<含不合法>，
        选不合法要求重选）：返回不合法原因文本，None = 可选。仅校验子选项本身
        （所属式神出战/气绝/等级、鬼火）；目标合法性在出牌时另行校验。"""
        options = list(cdef.options or [])
        if choice not in range(len(options)):
            return "无效的子选项序号"
        sub = self.db.cards[options[choice]]
        p = self.state.players[pi]
        if sub.shikigami is not None:
            si = self._find_shikigami(p, sub.shikigami)
            sname = self.db.shikigami[sub.shikigami].name
            if si is None:
                return f"所属式神{sname}未出战"
            s = p.shikigami[si]
            if s.defeated and not sub.playable_when_defeated:
                return f"{sname} 气绝中"
            if s.level < sub.level:
                return f"需要 {sname} 达到 {sub.level} 级（当前 {s.level} 级）"
        cost = self._effective_cost(p, sub)
        if p.orb < cost:
            return f"鬼火不足（需要 {cost}，现有 {p.orb}）"
        return self._usage_target_error(p, sub, None)

    def _usage_method_error(self, p: PlayerState, card: CardInstance, cdef: CardDef,
                            method: PlayMethod | None, play_from: str = "hand") -> str | None:
        """单个使用方式合法性预检：与正式出牌同口径，不变异任何状态。

        提示优先级：鬼火 → 能量 → 等级 → 眩晕 → 无合法目标 → 使用条件 → 其它限制。
        """
        eff_level = method.level if (method and method.level is not None) else cdef.level
        eff_type = method.card_type if (method and method.card_type) else cdef.card_type
        si = (self._find_card_owner(p, cdef.shikigami, cdef.id)
              if cdef.shikigami is not None else None)
        if method is not None and method.keywords:
            # 方式授予关键字影响费用：瞬时装配后还原
            old = card.mods.get("keywords_add")
            card.mods["keywords_add"] = list(old or []) + list(method.keywords)
            try:
                cost = self._effective_cost(p, cdef, card=card, method=method)
            finally:
                if old is None:
                    card.mods.pop("keywords_add", None)
                else:
                    card.mods["keywords_add"] = old
        else:
            cost = self._effective_cost(p, cdef, card=card, method=method)
        if play_from == "deck" and cdef.level == 1:
            cost = 0  # 彼岸归航：牌库顶等级为 1 的牌不消耗鬼火
        if p.orb < cost:
            return f"鬼火不足（需要 {cost}，现有 {p.orb}）"
        if method is not None and method.energy_cost is not None:
            if si is None:
                return "爆能方式需要所属式神在场"
            if method.energy_cost == "all":
                if p.shikigami[si].energy < 1:
                    return "爆能 X 需要至少 1 点能量"
            else:
                discount = sum(1 for f in p.fields if "burst_discount" in f.keywords)
                need = max(0, int(method.energy_cost) - discount)
                if not self._can_pay_energy(p, si, need):
                    return f"能量不足（爆能需要 {need}，现有 {p.shikigami[si].energy}）"
        if cdef.shikigami is not None:
            sdef = self.db.shikigami.get(cdef.shikigami)
            sname = sdef.name if sdef is not None else str(cdef.shikigami)
            if si is None:
                if any(st.transform_owner == cdef.shikigami for st in p.shikigami):
                    return f"{sname} 被变形中"
                return f"{sname} 未出战"
            s = p.shikigami[si]
            if s.level < eff_level:
                return f"需要 {sname} 达到 {eff_level} 级"
            if s.stuns:
                return f"{sname} 眩晕中"
        target_error = self._usage_target_error(p, cdef, method)
        if target_error is not None:
            return target_error
        if not self._play_condition_met(p, cdef, card):
            return "使用条件未满足"
        if method is not None and (method.model_extra or {}).get("requires_awaken"):
            gate = p.shikigami[si] if si is not None else None
            if gate is None or not gate.awakened or gate.defeated or gate.despawned:
                return "需要所属式神已觉醒且在场上"
        if method is None and self._base_method_replaced(p, si, cdef):
            return "觉醒能力在场：需以指定目标的使用方式出牌"
        if cdef.shikigami is not None:
            s = p.shikigami[si]
            sname = self.db.shikigami[cdef.shikigami].name
            if (s.defeated and not self._defeated_actionable(s)
                    and not self._playable_when_defeated(cdef, card)):
                fdp_cost = self._form_death_play_cost(p, si, cdef)
                if fdp_cost is None or not self._can_pay_energy(p, si, fdp_cost):
                    return f"{sname} 气绝中"
            if not s.defeated and cdef.only_when_defeated:
                return f"仅在{sname}气绝时可用"
        if (eff_type == "combat" and si is not None
                and p.combat_index != si
                and not self._has_keyword(p.shikigami[si], "remote")
                and self._combat_zone_locked(self.state.active)):
            return "尘缚之阵：准备区式神不能发起不具有远程的战斗"
        return None

    def _method_energy(self, p: PlayerState, method: PlayMethod | None) -> int | str:
        if method is None or method.energy_cost is None:
            return 0
        if method.energy_cost == "all":
            return "X"
        discount = sum(1 for f in p.fields if "burst_discount" in f.keywords)
        return max(0, int(method.energy_cost) - discount)

    @staticmethod
    def _required_method(methods: list[PlayMethod]) -> PlayMethod | None:
        return next((m for m in methods if m.required), None)

    def _options_expanded(self, p: PlayerState, cdef: CardDef) -> bool:
        if cdef.options_when is None:
            return True
        condition = dict(cdef.options_when)
        if "energy_ge" in condition:
            discount = sum(1 for f in p.fields if "burst_discount" in f.keywords)
            condition["energy_ge"] = max(0, int(condition["energy_ge"]) - discount)
        pi = self.state.players.index(p)
        si = self._find_card_owner(p, cdef.shikigami, cdef.id) if cdef.shikigami is not None else None
        holder = Ref(player=pi, shikigami=si) if si is not None else None
        return self._match(condition, {}, pi, holder=holder)

    def usage_options(self, pi: int, card: CardInstance, play_from: str = "hand") -> list[dict]:
        """枚举手牌/牌库顶牌的使用方式；真实子牌选项带有子牌预览与主牌归并元数据。"""
        p = self.state.players[pi]
        cdef = self.db.cards[card.id]

        def option_cost(definition, instance, method) -> int:
            cost = self._effective_cost(p, definition, card=instance, method=method)
            return 0 if play_from == "deck" and definition.level == 1 else cost

        out: list[dict] = []
        if cdef.card_type == "reinforce" or cdef.options:
            expanded = self._options_expanded(p, cdef)
            for i, cid in enumerate(cdef.options or []):
                if not expanded and i > 0:
                    continue
                sub = self.db.cards[cid]
                inst = CardInstance(uid=0, id=sub.id, origin_id=cdef.id,
                                   appearance_source=card.appearance_source or card.id)
                method = self._required_method(self._card_methods(p, sub))
                if cdef.card_type == "reinforce":
                    err = self.reinforce_sub_option_error(pi, cdef, i)
                else:
                    err = self._usage_method_error(p, inst, sub, method, play_from=play_from)
                out.append({"id": f"choice:{i}", "label": sub.name,
                            "cost": option_cost(sub, inst, method),
                            "energy": self._method_energy(p, method),
                            "ok": err is None, "reason": err,
                            "effect": (method.text if method is not None else "") or sub.text,
                            "card_id": sub.id, "is_burst": method is not None
                            and method.energy_cost is not None,
                            "origin_id": cdef.id})
            return out
        methods = self._card_methods(p, cdef)
        if self._required_method(methods) is None:
            err = self._usage_method_error(p, card, cdef, None, play_from=play_from)
            out.append({"id": None, "label": "常规",
                        "cost": option_cost(cdef, card, None),
                        "energy": 0, "ok": err is None, "reason": err, "effect": "",
                        "card_id": cdef.id, "is_burst": False,
                        "origin_id": card.origin_id})
        for m in methods:
            err = self._usage_method_error(p, card, cdef, m, play_from=play_from)
            out.append({"id": m.id, "label": m.text or m.id,
                        "cost": option_cost(cdef, card, m),
                        "energy": self._method_energy(p, m), "ok": err is None,
                        "reason": err, "effect": m.text or "",
                        "card_id": cdef.id, "is_burst": m.energy_cost is not None,
                        "origin_id": card.origin_id})
        return out

    def _cmd_play_reinforce(self, p: PlayerState, card: CardInstance,
                            cdef: CardDef, cmd: dict) -> None:
        """合法性预检后先放逐引导主牌，再生成真实子牌并视作从手牌使用。"""
        is_reinforce = cdef.card_type == "reinforce"
        if is_reinforce:
            owners = [sid for sid in (cdef.shikigami, cdef.shikigami2) if sid is not None]
            if not any(self._find_shikigami(p, sid) is not None for sid in owners):
                raise IllegalAction(f"【{cdef.name}】的所属式神（{cdef.shikigami} / "
                                    f"{cdef.shikigami2}）均未出战")
        options = list(cdef.options)
        if not options or (is_reinforce and len(options) != 2):
            raise IllegalAction(f"【{cdef.name}】缺少子选项数据")
        choice = cmd.get("choice")
        if choice is None and not is_reinforce and not self._options_expanded(p, cdef):
            choice = 0
        if choice not in range(len(options)):
            names = " / ".join(f"[{i}]【{self.db.cards[o].name}】"
                               for i, o in enumerate(options))
            raise IllegalAction(f"【{cdef.name}】需要选择子选项：{names}")
        sub = self.db.cards[options[choice]]
        preview = CardInstance(uid=0, id=sub.id, origin_id=cdef.id,
                                   appearance_source=card.appearance_source or card.id)
        method = self._required_method(self._card_methods(p, sub))
        if is_reinforce:
            err = self.reinforce_sub_option_error(self.state.active, cdef, choice)
        else:
            err = self._usage_method_error(p, preview, sub, method)
        if err is not None:
            raise IllegalAction(f"【{cdef.name}】的子选项当前不可选：{err}")
        si: int | None = (self._find_shikigami(p, sub.shikigami)
                          if sub.shikigami is not None else None)
        eff_target = method.target if method is not None and method.target is not None else sub.target
        eff_type = method.card_type if method is not None and method.card_type else sub.card_type
        if eff_target.kind == "choose":
            want = cmd.get("target")
            if want is None:
                raise IllegalAction(f"【{sub.name}】需要选择目标"
                                    f"（{_POOL_DESC.get(eff_target.pool, eff_target.pool)}）")
            want = want if isinstance(want, Ref) else Ref(**want)
            if want not in targets.spec_pool_refs(self, eff_target, self.state.active,
                                                  targeted=True):
                raise IllegalAction(f"【{sub.name}】{self._choose_target_error(want, eff_target)}")
        if (eff_type == "combat" and si is not None
                and p.combat_index != si
                and not self._has_keyword(p.shikigami[si], "remote")
                and self._combat_zone_locked(self.state.active)):
            raise IllegalAction("尘缚之阵：准备区式神不能发起不具有远程的战斗")
        self._remove_from_zone(p, card)
        p.zones["exiled"].append(card)
        inst = CardInstance(uid=self.state.next_uid, id=sub.id, origin_id=cdef.id,
                                  appearance_source=card.appearance_source or card.id)
        self.state.next_uid += 1
        self.move_card(p, inst, "hand", reason="generate")
        self._log(f"{p.name} 使用【{cdef.name}】：选择子选项【{sub.name}】")
        sub_cmd: dict = {"op": "play_card", "uid": inst.uid}
        if method is not None:
            sub_cmd["play_method"] = method.id
        if cmd.get("target") is not None:
            sub_cmd["target"] = cmd["target"]
        self._cmd_play_card(sub_cmd)

    def _apply_revive_haste(self, p: PlayerState, card: CardInstance) -> None:
        """使用实例修饰 revive_haste（鎏金幻羽"使用后以津真天和鸩气绝倒计时-1"）：
        按数据 id 对控制者已气绝式神气绝倒计时 -1，减到 ≤0 立即复活。"""
        sids = card.mods.get("revive_haste")
        if not sids:
            return
        pi = self.state.players.index(p)
        for sid in sids:
            si = self._find_shikigami(p, int(sid))
            if si is None:
                continue
            s = p.shikigami[si]
            if not s.defeated or s.despawned:
                continue
            s.revive_countdown -= 1
            self._visual_countdown(Ref(player=pi, shikigami=si),
                                   revive_pending=s.revive_countdown <= 0)
            self._log(f"{self.db.shikigami[s.id].name} 的气绝倒计时 -1（{s.revive_countdown}）")
            if s.revive_countdown <= 0:
                self._revive(p, pi, si)

    # ---------- 出牌 ----------

    def _cmd_play_card(self, cmd: dict) -> None:
        p = self.current
        uid = cmd.get("uid")
        play_from = cmd.get("play_from", "hand")  # 使用位置：默认手牌，保留扩展（牌库/墓地…）
        card = next((c for c in p.zones.get(play_from, []) if c.uid == uid), None)
        if card is None:
            raise IllegalAction(f"区域 {play_from} 中没有这张牌")
        if play_from == "deck":
            # 彼岸归航（幻境实体关键字 deck_top_play）：牌库顶的牌视同手牌使用——
            # 仅限牌库顶一张、须该幻境在场；合法性/目标/等级判定与手牌一致，
            # 等级 1 的牌不耗鬼火（费用求值处覆盖），使用时受 2 点伤害（结算后）
            if not p.deck or p.deck[0] is not card:
                raise IllegalAction("只能使用牌库顶的牌")
            if not any("deck_top_play" in f.keywords for f in p.fields):
                raise IllegalAction("需要【彼岸归航】在场才能使用牌库顶的牌")
        cdef = self.db.cards[card.id]
        # 协战与符咒引导牌共用真实子牌流程。
        if cdef.card_type == "reinforce" or cdef.options:
            self._cmd_play_reinforce(p, card, cdef, cmd)
            return
        # [条件] 使用前提（福满乾坤）：不满足则任何方式都不能使用（响应/自动使用同检）
        if not self._play_condition_met(p, cdef, card):
            raise IllegalAction(f"【{cdef.name}】的使用条件未满足")
        # 使用方式（多择子选项，仅保留核心方式、参数可变；按 id 匹配，param 为数据预留）
        method: PlayMethod | None = None
        methods = self._card_methods(p, cdef)
        method_id = cmd.get("play_method")
        if method_id is not None:
            method = next((m for m in methods if m.id == method_id), None)
            if method is None:
                raise IllegalAction(f"【{cdef.name}】没有使用方式「{method_id}」")
        # 生效的等级要求与目标（使用方式可覆盖）；生效类型 = 方式类型覆盖或卡牌主类型
        eff_level = method.level if (method and method.level is not None) else cdef.level
        eff_target = self.card_target(p, cdef, method)
        eff_type = method.card_type if (method and method.card_type) else cdef.card_type
        # 所属式神检查（中立牌无从属式神，跳过；气绝时可用看卡牌标记，与是否响应无关）
        si: int | None = None
        fdp_cost: int | None = None  # 气绝形态使用（form_death_play 旗标）的能量消耗
        if cdef.shikigami is not None:
            si = self._find_card_owner(p, cdef.shikigami, cdef.id)
            sdef = self.db.shikigami.get(cdef.shikigami)  # 外来式神的牌（记仇复制
            sname = sdef.name if sdef is not None else str(cdef.shikigami)  # 等）可能不在本局 db
            if si is None:
                if any(st.transform_owner == cdef.shikigami for st in p.shikigami):
                    # 变形物保留"所属式神"= 原式神 id：原式神被变形中，其牌不能使用
                    # （式神替换物不在此列——replace_owner 路径已在 _find_card_owner 放行）
                    raise IllegalAction(f"{sname} 被变形中，不能使用其卡牌")
                raise IllegalAction(f"{sname} 未出战")
            s = p.shikigami[si]
            if s.stuns:
                raise IllegalAction(f"{sname} 眩晕中，不能使用其卡牌")
            if (s.defeated and not self._defeated_actionable(s)
                    and not self._playable_when_defeated(cdef, card)):
                # 气绝形态使用（觉醒·小鹿男旗标）：形态牌 + 旗标持有者 + 能量可付则放行
                fdp_cost = self._form_death_play_cost(p, si, cdef)
                if fdp_cost is None or not self._can_pay_energy(p, si, fdp_cost):
                    raise IllegalAction(f"{sname} 气绝中，无法使用其卡牌")
            if not s.defeated and cdef.only_when_defeated:
                raise IllegalAction(f"【{cdef.name}】仅在{sname}气绝时可用")
            if s.level < eff_level:
                raise IllegalAction(f"【{cdef.name}】需要 {sname} 达到 {eff_level} 级（当前 {s.level} 级）")
        # 使用方式的觉醒门控（黄金羽觉醒后"以敌方角色为目标"方式：requires_awaken 数据标记）。
        # 维护者答复(11)：气绝时觉醒能力不在场——门控要求未气绝/未离场（觉醒标记本身
        # 跨气绝保留，但能力在场才生效）
        if method is not None and (method.model_extra or {}).get("requires_awaken"):
            gate = p.shikigami[si] if si is not None else None
            if gate is None or not gate.awakened or gate.defeated or gate.despawned:
                who = sname if si is not None else "所属式神"
                raise IllegalAction(f"「{method.text or method.id}」需要 {who} 已觉醒且在场上")
        if method is None and self._required_method(methods) is not None:
            raise IllegalAction(f"【{cdef.name}】必须选择指定使用方式")
        # 方式替换常规（全卡盘点(1)：觉醒能力在场时黄金羽"使用时改为需要指定目标"）
        if method is None and self._base_method_replaced(p, si, cdef):
            raise IllegalAction(f"【{cdef.name}】需以指定目标的使用方式出牌（觉醒能力在场）")
        # 方式授予关键字（PlayMethod.keywords，森之力"[爆能2]：获得[瞬发]"）：本次使用
        # 临时授予——装配在瞬发/费用判定（_effective_cost/_fast_applies）之前，结算后移除
        old_kw_add = card.mods.get("keywords_add")
        if method is not None and method.keywords:
            card.mods["keywords_add"] = list(old_kw_add or []) + list(method.keywords)
        # 尘缚之阵锁定：准备区式神不能发起不具有远程的战斗（战斗牌；出击见 _cmd_assault）
        if (eff_type == "combat" and si is not None
                and p.combat_index != si
                and not self._has_keyword(p.shikigami[si], "remote")
                and self._combat_zone_locked(self.state.active)):
            raise IllegalAction("尘缚之阵：准备区式神不能发起不具有远程的战斗")
        # 费用 = （方式覆盖或基础）+ 方式增减 + 实例修饰；瞬发仅免鬼火，其余条件照常
        cost = self._effective_cost(p, cdef, card=card, method=method)
        if play_from == "deck" and cdef.level == 1:
            cost = 0  # 彼岸归航："你牌库顶等级为1的牌不消耗鬼火"
        if p.orb < cost:
            raise IllegalAction(f"鬼火不足（需要 {cost}，现有 {p.orb}）")
        # 爆能（不夜之火批次）：使用方式带 energy_cost 时须额外支付能量；
        # "all" = 爆能 X（支付全部能量，至少 1 点）
        burst_all = method is not None and method.energy_cost == "all"
        energy_cost = 0
        if method is not None and method.energy_cost is not None:
            if si is None:
                raise IllegalAction(f"【{cdef.name}】的爆能方式需要所属式神在场")
            if burst_all:
                if p.shikigami[si].energy < 1:
                    raise IllegalAction(f"【{cdef.name}】的爆能 X 需要至少 1 点能量")
            else:
                energy_cost = int(method.energy_cost)
                # 狐狩界（幻境实体关键字 burst_discount）：你的所有[爆能]消耗 -1/个，
                # 可叠加（同名幻境各算一个）；至少 0
                discount = sum(1 for f in p.fields if "burst_discount" in f.keywords)
                energy_cost = max(0, energy_cost - discount)
                if not self._can_pay_energy(p, si, energy_cost):
                    raise IllegalAction(f"能量不足（爆能需要 {energy_cost}，"
                                        f"现有 {p.shikigami[si].energy}）")
        chosen: list[Ref] = []
        if eff_target.kind == "choose":
            want = cmd.get("target")
            if want is None:
                # optional 选择目标（天翔鹤斩类"有合法目标则必须选择、无则无目标结算"）：
                # 合法池为空时允许不带目标使用
                pool = targets.spec_pool_refs(self, eff_target, self.state.active,
                                              targeted=True)
                if not ((eff_target.model_extra or {}).get("optional") and not pool):
                    raise IllegalAction(f"【{cdef.name}】需要选择目标"
                                        f"（{_POOL_DESC.get(eff_target.pool, eff_target.pool)}）")
            else:
                want = want if isinstance(want, Ref) else Ref(**want)
                if want not in targets.spec_pool_refs(self, eff_target, self.state.active,
                                                      targeted=True):
                    raise IllegalAction(f"【{cdef.name}】"
                                        f"{self._choose_target_error(want, eff_target)}")
                chosen = [want]
        # 第二选择目标（CardDef.target2，麓鸣·灭型双 choose 卡）：校验后追加进
        # chosen（[主目标, 第二目标]，step 侧用 chosen_index 按序取）
        t2 = cdef.target2
        if t2 is not None and t2.kind == "choose":
            want2 = cmd.get("target2")
            if want2 is None:
                pool2 = targets.spec_pool_refs(self, t2, self.state.active,
                                               targeted=True)
                if not ((t2.model_extra or {}).get("optional") and not pool2):
                    raise IllegalAction(f"【{cdef.name}】需要选择第二目标"
                                        f"（{_POOL_DESC.get(t2.pool, t2.pool)}）")
            else:
                want2 = want2 if isinstance(want2, Ref) else Ref(**want2)
                if want2 not in targets.spec_pool_refs(self, t2, self.state.active,
                                                       targeted=True):
                    raise IllegalAction(f"【{cdef.name}】"
                                        f"{self._choose_target_error(want2, t2, second=True)}")
                chosen.append(want2)
        if self._fast_applies(p, cdef, card):
            p.fast_used = True
        zero_orb_before_payment = p.orb == 0
        self._pay_orb(p, self.state.active, cost, reason="使用卡牌")
        if cost > 0:
            self._visual_stat(Ref(player=self.state.active), reason="orb_spend")
        self._emit_card_animation(self.state.active, uid, cdef)
        self._consume_card_invocations(p, cdef, zero_orb=zero_orb_before_payment)
        if burst_all:
            # 爆能 X：快照当前能量为 X（{"burst_x": true} 读取点），随后全部支付
            energy_cost = p.shikigami[si].energy
            card.mods["burst_x"] = energy_cost
        if energy_cost:
            self._spend_energy(p, si, energy_cost)
        if fdp_cost:
            # 气绝形态使用：消耗能量（觉醒·日和坊免单/日和坊生命代偿同通道）
            self._spend_energy(p, si, fdp_cost)
        cdef = self._materialize(p, card, cdef)  # 打出装配：付费后、效果结算前快照持久修饰
        how = f"（{method.text or method.id}）" if method else ""
        self._log(f"{p.name} 使用了【{cdef.name}】{how}")
        # 使用手牌前（即时时机）：合法性检查与支付之后、效果结算之前。payload 的
        # nullified 为可变标记（参照伤害管线的可变 payload 模式）——监听者（魔音扰心/
        # 反制）置位后本次使用终止结算：跳过效果块，牌照常离手进墓地（费用/瞬发名额
        # 已付不退）。统一发点 _emit_before_card_play（定案(4)：任意方式使用同发）。
        marker = self._emit_before_card_play(self.state.active, card, cdef, eff_type)
        if marker["nullified"]:
            self.move_card(p, card, "graveyard")
            self._log(f"【{cdef.name}】的使用被无效化")
            return
        # 打出前来源式神已结附形态（形态牌先结附后发 on_card_played——"若萤草上有
        # 形态…使用时抽一张牌"类门控须按打出前状态判定，快照随事件 payload 携带）
        pre_play_form = si is not None and p.shikigami[si].form is not None
        self._affected_stack.append({"controller": self.state.active, "refs": []})
        try:
            if eff_type == "form":
                # 形态牌：从手牌/原区域移除并立即结附（响应插入使用同样走 _play_form_card）
                if si is None:
                    raise IllegalAction("形态牌必须有所属式神")
                if p.shikigami[si].defeated and fdp_cost is not None:
                    # 气绝形态使用（觉醒·小鹿男）：使用效果前先复活持有者，再正常结附
                    self._revive(p, self.state.active, si, reason="气绝形态使用")
                self._play_form_card(p, si, card, cdef, self.state.active, chosen,
                                     pre_play_form=pre_play_form, method=method)
            elif eff_type == "combat":
                # 战斗牌：以完整战斗事件流程结算（移入战斗区、战力/一次性护甲、
                # 战斗前/后时机、战斗伤害），结算完后进入墓地。
                # 方式提供 card_type="combat" 的类型转化同走本路径。
                if si is None:
                    raise IllegalAction("战斗牌必须有所属式神")
                self._resolve_combat_card(p, si, card, cdef, method, chosen)
            elif eff_type == "field":
                # 幻境牌（规范第一条）：先以所使用的牌"召唤幻境"（入队 +
                # on_summon_field），再执行幻境本身的进场效果（effects 块）。
                # 原牌由幻境实体持有，离场时才进入墓地。
                self._summon_field(
                    self.state.active, card, cdef,
                    Ref(player=self.state.active, shikigami=si) if si is not None else None)
                ctx = ExecContext(
                    controller=self.state.active,
                    source=Ref(player=self.state.active, shikigami=si) if si is not None else None,
                    card=card,
                    chosen=chosen,
                )
                self._resolve_block(self._played_block(p, cdef, card, method), ctx)
            else:
                self.move_card(p, card, "graveyard")
                ctx = ExecContext(
                    controller=self.state.active,
                    source=Ref(player=self.state.active, shikigami=si) if si is not None else None,
                    card=card,
                    chosen=chosen,
                )
                # 法术觉醒牌使用事件流程：移入墓地 → 觉醒前（即时）→
                # 替换式神能力 → 法术本身效果 → 觉醒后（延时）→ 永久身材增益
                awaken_si = si if (cdef.subtype == "awaken" and si is not None) else None
                if awaken_si is not None:
                    self._awaken_rebind(p, self.state.active, awaken_si, cdef, card, uid)
                block = self._played_block(p, cdef, card, method)
                self._resolve_block(block, ctx)
                if awaken_si is not None:
                    self.emit("on_awakened", player=self.state.active, shikigami=awaken_si,
                              uid=uid,
                              target=Ref(player=self.state.active, shikigami=awaken_si))
                    # 永久身材增益排在"觉醒后"延时监听者之后结算（同批入队）
                    self._queue_awaken_stats(self.state.active, awaken_si, cdef, card)
        finally:
            affected = self._affected_stack.pop()["refs"]
            card.mods.pop("burst_x", None)  # 爆能 X 快照仅本次结算有效（弹回回手不残留）
            # 只撤销使用方式临时追加的关键词实例；效果期间写入的新实例修饰须保留。
            remaining_kw_add = list(card.mods.get("keywords_add", []))
            for kw in (method.keywords if method is not None else []):
                if kw in remaining_kw_add:
                    remaining_kw_add.remove(kw)
            if remaining_kw_add:
                card.mods["keywords_add"] = remaining_kw_add
            else:
                card.mods.pop("keywords_add", None)
        if si is not None:
            self._clear_play_delayed(p.shikigami[si])  # "本次使用期间"延迟能力窗口结束
        if self.state.pending_end or self.state.winner is not None:
            return  # 临时修饰已清理；终局不再记账、发使用事件或弹回
        self._account_card_played(p, cdef, card)  # 出牌统一记账（黄金羽等按 tags 计数）
        self._apply_revive_haste(p, card)  # 实例修饰"使用后…气绝倒计时-1"（鎏金幻羽）
        self._emit_card_played(self.state.active, uid, cdef, affected,
                               play_from=play_from, play_method=method_id,
                               triggered="active", chosen=chosen,
                               pre_play_form=pre_play_form)
        if play_from == "hand":
            # 火照之路（card_aura self_damage_on_play）：命中的牌从手牌使用时
            # 其控制者受到 N 点伤害（使用效果结算完毕后）——来源为牌手自身
            # （己方伤害：彼岸花基础/觉醒"每当你受到己方伤害时"可触发）
            self_damage = sum(int(a.get("self_damage_on_play", 0))
                              for a in self._match_auras(p, cdef, card))
            if self_damage > 0:
                self.deal_to_player(self.state.active, self_damage,
                                    Ref(player=self.state.active))
        if play_from == "deck":
            # 彼岸归航："当你以此法使用牌时，你受到2点伤害"（来源为牌手自身，同上）
            self.deal_to_player(self.state.active, 2, Ref(player=self.state.active))
        self._rebound_check(p, card, cdef)  # 弹回：使用后回手而非入墓

    def _rebound_check(self, p: PlayerState, card: CardInstance, cdef: CardDef) -> None:
        """弹回（rebound 卡牌级关键字）：使用后回手而非入墓——效果/战斗结算完毕、
        卡牌在墓地时移回手牌（蛇行击）。回手后可再次打出：持久修饰快照按实例去重，
        不重复合并（见 _materialize）。
        全卡盘点(7) 裁决：弹回回手后该实例失去[弹回]（仍是原牌，保留灵咒/已展示
        等实例状态）——实例修饰 rebound_lost 置位，再次使用后正常入墓。"""
        if ("rebound" in cdef.keywords and card in p.graveyard
                and not card.mods.get("rebound_lost")):
            card.mods["rebound_lost"] = True  # 回手后该实例失去[弹回]（盘点(7)）
            self.move_card(p, card, "hand")
            self._log(f"【{cdef.name}】弹回手牌")

    @staticmethod
    def _playable_when_defeated(cdef: CardDef, card: CardInstance | None = None) -> bool:
        """气绝时可用判定：卡牌标记或实例修饰（鎏金幻羽给手牌黄金羽授予的 mods）。"""
        return bool(cdef.playable_when_defeated
                    or (card is not None and card.mods.get("playable_when_defeated")))

    def _form_death_play_cost(self, p: PlayerState, si: int, cdef: CardDef) -> int | None:
        """觉醒·小鹿男旗标（form_death_play 动作登记于 PlayerState.ext["form_death_play"]）：
        旗标持有者的形态牌在持有者气绝时可用——使用时消耗 energy 点能量并先复活持有者。
        返回该牌的气绝使用能量消耗；不适用返回 None。"""
        if cdef.card_type != "form":
            return None
        pi = self.state.players.index(p)
        fdp = p.ext.get("form_death_play")
        if fdp and fdp.get("holder") == [pi, si]:
            return int(fdp.get("energy", 3))
        return None

    def _is_transformed(self, p: PlayerState, cdef: CardDef,
                        card: CardInstance | None = None) -> bool:
        """该卡牌本局是否已"变为"（吾即正义）：持久 store 或实例修饰置位 transformed。

        持久 store（card_mods 按 cid）置位后本局该同名卡全部生效（含之后生成的）；
        实例修饰为打出装配快照（_materialize）。费用/关键字求值在装配前进行，须直读 store。
        """
        if card is not None and card.mods.get("transformed"):
            return True
        return bool(p.card_mods.get(cdef.id, {}).get("transformed"))

    def _play_condition_met(self, p: PlayerState, cdef: CardDef,
                            card: CardInstance | None = None) -> bool:
        """[条件] 使用前提（CardDef.play_condition，福满乾坤）：以条件迷你语言对控制者求值
        （事件载荷为空——dice_six_ge 等控制者 ext 算子；主动/响应/自动使用统一校验，
        GUI 可用性显示同读）。holder 键以卡牌所属式神当前座次为基准。card 给出实例时：
        mods["quest_done"] 已置位（委托整理
        "视为达成"）则条件视为满足。"""
        if card is not None and card.mods.get("quest_done"):
            return True
        if cdef.play_condition is None:
            return True
        condition = cdef.play_condition
        if card is not None and "urgent_quest" in cdef.tags \
                and "quest_count_ge" in condition:
            spec = condition["quest_count_ge"]
            have = card.mods.get("quest_progress", {}).get(spec["kind"], 0)
            if have < int(spec["count"]):
                return False
            condition = {key: value for key, value in condition.items()
                         if key != "quest_count_ge"}
        pi = self.state.players.index(p)
        si = (self._find_card_owner(p, cdef.shikigami, cdef.id)
              if cdef.shikigami is not None else None)
        holder = Ref(player=pi, shikigami=si) if si is not None else None
        return self._match(condition, {"card": card, "card_id": cdef.id},
                           pi, holder=holder)

    def _merge_damage_steps(self, card: CardInstance,
                            base_steps: list[Step], extra_steps: list[Step]) -> list[Step]:
        """爆能 X 合并为同一段伤害：只增加伤害值，不新增伤害事件。"""
        merged = list(base_steps)
        for step in extra_steps:
            if step.op != "damage":
                merged.append(step)
                continue
            index = next((i for i, base in enumerate(merged) if base.op == "damage"), None)
            if index is None:
                merged.append(step)
                continue
            base = merged[index]
            amount = (self._step_amount(base, card, game=self, controller=self.state.active)
                      + self._step_amount(step, card, game=self, controller=self.state.active))
            merged[index] = base.model_copy(update={"amount": amount})
        return merged

    def _played_block(self, p: PlayerState, cdef: CardDef, card: CardInstance,
                      method: PlayMethod | None) -> EffectBlock:
        """打出时实际结算的效果块：使用方式覆盖优先；"变为"置位后改用 alt_effects。"""
        if method is not None and method.card_type is not None:
            # 类型转化：方式 effects 整体替换基础 effects（缺省 None = 空块）。
            return method.effects if method.effects is not None else EffectBlock(
                when=cdef.effects.when, steps=[])
        if method is not None and method.effects is not None:
            if method.energy_cost is not None:
                steps = list(cdef.effects.steps) + list(method.effects.steps)
                if (method.model_extra or {}).get("merge_damage"):
                    steps = self._merge_damage_steps(card, steps[:len(cdef.effects.steps)],
                                                     steps[len(cdef.effects.steps):])
                # 爆能方式（不夜之火批次）：方式 effects 追加到基础 effects 之后，非覆盖
                return EffectBlock(when=cdef.effects.when, mode=cdef.effects.mode, steps=steps)
            return method.effects
        if cdef.alt_effects is not None and self._is_transformed(p, cdef, card):
            return cdef.alt_effects
        return cdef.effects

    def _account_card_played(self, p: PlayerState, cdef: CardDef,
                             card: CardInstance | None = None) -> None:
        """出牌统一记账（按 tags 计数）：tags 含 golden_feather 时累计本局/本回合使用数
        （黄金羽/金风流羽；turn 级键己方回合开始清除，game 级不清）；tags 含
        snowball 时累计本局使用数（流霰"本局每从手牌使用过一张'雪球'额外重复一次"——
        本记账点只覆盖手牌/响应使用，凭空自动使用不经此处，不计）。
        （lianmo 炼磨记账已前移至"使用前"小步骤 `_emit_before_card_play`——
        全卡盘点(8) 裁决：计数增加时机在卡牌使用事件的预使用小步骤。）
        card_use_turn 同时按卡牌 id 与全部 tags 记账，供每回合费用名额、动态数值和条件共用。"""
        if "golden_feather" in cdef.tags:
            p.ext["feather_used_game"] = p.ext.get("feather_used_game", 0) + 1
            p.ext["feather_used_turn"] = p.ext.get("feather_used_turn", 0) + 1
        if "snowball" in cdef.tags:
            p.ext["snowball_used_game"] = p.ext.get("snowball_used_game", 0) + 1
        ledger = p.ext.setdefault("card_use_turn", {})
        keys = [f"id:{cdef.id}"] + [f"tag:{tag}" for tag in cdef.tags]
        for key in keys:
            ledger[key] = int(ledger.get(key, 0)) + 1
        if cdef.subtype == "talisman":
            ledger_id = card.origin_id if card is not None and card.origin_id is not None else cdef.id
            ledger = p.ext.setdefault("talisman_ledger", [])
            if ledger_id not in ledger and len(ledger) < 3:
                ledger.append(ledger_id)
        for hand_card in p.hand:
            self._sync_hand_triggers(p, hand_card)

    def _emit_before_card_play(self, player: int, card: CardInstance,
                               cdef: CardDef, card_type: str,
                               *, play_from: str = "hand") -> dict:
        """"使用前"即时时机（on_before_card_play）统一发点（定案(4)：任意方式/任意
        位置的使用均发——主动/响应/自动使用同一事件）。调用时先把卡牌移出原区域，
        再发下列事件；来源暂记 `_play_source_zone`，由后续移动或使用完成清理。

        play_from="hand"（主动出牌/响应触发/流霰 from_hand 自动使用）时先发
        on_before_hand_play（使用手牌前，即时时机——魔音扰心响应挂点，全卡盘点(19)：
        比衍生能力的"使用前"早一个时机，仅手牌来源的使用发出），两事件共享同一
        nullified marker；on_before_card_play 的 payload 额外携带
        already_nullified（手牌前时机是否已无效化——衍生能力以此门控不再重复消耗）
        与 play_from。

        返回可变 marker（{"nullified": bool}）：监听者置位 = 本次使用被无效化
        （魔音扰心/反制），调用方跳过效果结算、牌照常离手入墓地、不发 on_card_played。
        marker 同步登记 _active_play_marker（反制钩子读取点，check_defeated）；
        嵌套使用（自动使用内再触发使用）保存/恢复外层 marker。

        炼磨记账（心技一体"本局每使用过一张'心身炼磨'"光环数值通道）：计数增加的
        时机在卡牌使用事件的"预使用"小步骤（全卡盘点(8) 裁决）——本函数 emit 之后、
        未被无效化时 +1（被魔音扰心无效化的使用不计，"使用→无效化 = 记 0"）。
        """
        marker = {"nullified": False}
        pl = self.state.players[player]
        # 任何使用事件均先离开原区域，再进入“使用手牌前/使用前”两个即时时机。
        played_from = self._remove_from_zone(pl, card)
        if played_from is not None:
            card.mods["_play_source_zone"] = played_from
            if played_from == "hand":
                for key in ("shelter", "etch"):
                    card.mods.pop(key, None)
            elif played_from == "deck" and card.invocations:
                card.invocations = []
                self._log(f"【{self.db.cards[card.id].name}】上结附的灵咒移除（离开牌库）",
                          owner=player)
            self._refresh_stat_auras()
        card_faction = self._card_faction(pl, cdef)
        faction_use_count = (int(pl.ext.get("faction_card_use_turn", {}).get(card_faction, 0)) + 1
                             if card_faction is not None else 0)
        prev = self._active_play_marker
        self._active_play_marker = marker
        self._emit_card_animation(player, card.uid, cdef)
        try:
            if play_from == "hand":
                self.emit("on_before_hand_play", player=player, uid=card.uid, card=card,
                          card_type=card_type, shikigami=cdef.shikigami,
                          nullified=marker)
            self.emit("on_before_card_play", player=player, uid=card.uid, card=card,
                      card_type=card_type, shikigami=cdef.shikigami,
                      card_faction=card_faction, faction_use_count=faction_use_count,
                      nullified=marker,
                      already_nullified=marker["nullified"], play_from=play_from)
        finally:
            self._active_play_marker = prev
        if not marker["nullified"]:
            if card_faction is not None:
                ledger = pl.ext.setdefault("faction_card_use_turn", {})
                ledger[card_faction] = faction_use_count
            keys = [f"id:{cdef.id}"] + [f"tag:{tag}" for tag in cdef.tags]
            ledger = pl.ext.setdefault("card_use_game", {})
            card.mods["_game_use_prior"] = {key: int(ledger.get(key, 0)) for key in keys}
            for key in keys:
                ledger[key] = int(ledger.get(key, 0)) + 1
            if "lianmo" in cdef.tags:
                pl.ext["lianmo_used_game"] = pl.ext.get("lianmo_used_game", 0) + 1
        return marker

    def _emit_card_animation(self, player: int, uid: int, cdef: CardDef,
                             triggered: str = "active") -> None:
        """用牌动画在预使用阶段发出；响应标记在后置统一发点补齐。"""
        for entry in reversed(self.state.timeline):
            if entry.get("k") == "a" and entry.get("u") == uid:
                if triggered == "response":
                    entry["r"] = True
                return
        animation = {"k": "a", "u": uid, "c": cdef.id, "p": player}
        if triggered == "response":
            animation["r"] = True
        self.state.timeline.append(animation)

    def _emit_card_played(self, player: int, uid: int, cdef: CardDef,
                          affected: list[Ref] | None = None, *,
                          play_from: str = "hand", play_method: str | None = None,
                          triggered: str = "active",
                          chosen: list[Ref] | None = None,
                          pre_play_form: bool = False,
                          extra: dict | None = None) -> None:
        """使用后1（延时时机 on_card_played）统一发点。

        payload 携带卡牌静态信息（card_type/subtype/shikigami/card_id——触发块条件匹配用，
        如"使用非觉醒法术后"；card_id 为数据 id，奈何桥头"同名牌"移除按此判定；golden_feather=该牌 tags 含黄金羽标记，流浪之羽/风之舞
        "每使用一张黄金羽"类触发以 {golden_feather: true} 判等）与 affected_refs：该次
        出牌效果实际伤害过的式神列表（暴风之主"对受影响的敌方式神各造成1点伤害"以
        context 目标读取）。
        使用位置/方式（rules.md 第二十六章）：play_from ∈ hand/deck/void（凭空生成）；
        play_method = 使用方式 id（无方式则为 None）；triggered ∈ active（主动）/
        response（响应）/ auto（凭空自动使用，如 recast_recorded/法术回响）。
        card_revealed：被使用的牌在使用点是否具有"已展示"（读实例 mods，本局保持、
        随实例）——条件 {card_revealed: true} 匹配"使用已展示的牌时"类触发。
        chosen：该次使用的选择目标（无目标/无选择信息为空列表）——条件
        {chosen_side: friendly} 匹配"对单个己方式神使用的法术"类触发（记仇）。
        """
        self._emit_card_animation(player, uid, cdef, triggered)
        played = self._card_by_uid(uid)
        if played is not None:
            played.mods.pop("_game_use_prior", None)
            played.mods.pop("_play_source_zone", None)
        # 委托账本（三目委托机制）：使用牌数（不限主动/响应/自动，定案(3)）/形态牌/
        # 阵容套牌以外/三目使用委托牌。阵容套牌以外口径（定案(5)）：同名牌不在本局
        # 卡组（PlayerState.deck_names，构筑替换后捕获）的使用才计——衍生牌/能力给与
        # 牌（如未携带明灯时青行灯给的明灯）/中立牌同计；多择子选项使用按原牌名检测
        # （实例即原牌）；凭空自动使用的生成卡同名不在卡组同样计。
        self._quest_tick(player, "play")
        if cdef.card_type == "form":
            self._quest_tick(player, "form_play")
        if cdef.name not in self.state.players[player].deck_names:
            self._quest_tick(player, "offdeck_play")
        if cdef.subtype == "quest":
            self._quest_tick(player, "quest_used", shareable=False)
        self.emit("on_card_played", player=player, uid=uid, card_type=cdef.card_type,
                  subtype=cdef.subtype, shikigami=cdef.shikigami, card_id=cdef.id,
                  card_faction=self._card_faction(self.state.players[player], cdef),
                  pre_play_form=pre_play_form,
                  golden_feather=("golden_feather" in cdef.tags),
                  play_from=play_from, play_method=play_method, triggered=triggered,
                  card_revealed=bool(played is not None and played.mods.get("revealed")),
                  affected_refs=list(affected or ()), chosen=list(chosen or ()),
                  **(extra or {}))

    def _awaken_rebind(self, p: PlayerState, pi: int, si: int, cdef: CardDef,
                       card: CardInstance, uid: int) -> None:
        """觉醒换绑（"觉醒前"即时时机 → 替换式神能力为觉醒能力）：法术觉醒主动使用
        与分身复制觉醒（mirror_spell，全卡盘点(10)）共用通道。
        气绝/复活保留觉醒状态；动态倒计时继承见 _register_ability_countdown(awaken=)。"""
        self.emit("on_before_awaken", player=pi, shikigami=si, uid=uid,
                  target=Ref(player=pi, shikigami=si))
        current = p.shikigami[si]
        transformed = current.transform_origin is not None
        if transformed:
            # 觉醒前被变形：觉醒效果属于原式神，不授予变形物。原式神的能力与光环已在
            # 变形时离场，变形物自身的能力/光环保持，待还原时再按快照注册觉醒能力。
            current.ext["awaken_rebound"] = cdef.id  # 还原时据实际换绑重绑倒计时
            st_aw = ShikigamiState.model_validate(current.transform_origin)
        else:
            self._clear_ability_card_auras(p, pi, si)  # 旧能力离场：其 ability 光环移除
            self._remove_shikigami_triggers(pi, si)
            st_aw = current
        st_aw.awakened = cdef.id
        if "deck_out_burn" in cdef.tags:
            # 觉醒·书翁（全卡盘点(16) 裁决）：牌手级永久能力——觉醒时获得、
            # 唯一；空库抽牌不判负，"抽牌前"对敌方牌手打 10 并终止该次抽牌
            # （书翁气绝/变形/替换后能力仍在；_draw_terminate 读取）
            p.ext["deck_out_burn"] = si
            self._register_ability_display(
                p, "deck_out_burn", ExecContext(controller=pi, card=card),
                stackable=False)
        # 能力伪关键字换绑（觉醒替换基础能力）：移除基础式神 def 携带的
        # 伪关键字（如 power_if_field）、授予觉醒牌 keywords 携带的（如
        # power_per_field）——永久类别，气绝/复活随觉醒状态保留；
        # 带冒号参数的伪关键字（replace_action:迟钝）按前缀归入本集合
        base_pseudo = {k for k in self.db.shikigami[st_aw.id].keywords
                       if k.split(":", 1)[0] in ABILITY_PSEUDO_KEYWORDS}
        if base_pseudo:
            st_aw.perm_keywords = [k for k in st_aw.perm_keywords
                                   if k not in base_pseudo]
        for kw in cdef.keywords:
            if (kw.split(":", 1)[0] in ABILITY_PSEUDO_KEYWORDS
                    and kw not in st_aw.perm_keywords):
                st_aw.perm_keywords.append(kw)
        if transformed:
            current.transform_origin = st_aw.model_dump(exclude={"transform_origin"})
        else:
            self._register_ability_countdown(pi, si, awaken=True, visual=True)
        self._log(f"{self.db.shikigami[st_aw.id].name} 觉醒")
        self._settle(f"【觉醒】{self.db.shikigami[st_aw.id].name} 觉醒"
                     f"（永久 {cdef.awaken_power:+d}/{cdef.awaken_health:+d}）")

    def _queue_awaken_stats(self, pi: int, si: int, cdef: CardDef, card: CardInstance) -> None:
        """觉醒牌的永久身材增益（awaken_power/awaken_health）：法术觉醒使用事件流程
        末尾，排在"觉醒后"（on_awakened，延时时机）监听者之后入队结算。"""
        steps: list[Step] = []
        if cdef.awaken_power:
            steps.append(Step(op="buff_power", amount=cdef.awaken_power, perm=True,
                              target=TargetSpec(kind="self")))
        if cdef.awaken_health:
            steps.append(Step(op="buff_health", amount=cdef.awaken_health, perm=True,
                              target=TargetSpec(kind="self")))
        if not steps:
            return
        self.queue.append(_Pending(EffectBlock(steps=steps, visual="awaken"), ExecContext(
            controller=pi,
            source=Ref(player=pi, shikigami=si), card=card,
            event={"awaken_target": cdef.id})))

    def _apply_switched_awaken_stats(self, pend: _Pending) -> bool:
        """觉醒结算中发生双向切换或变形时，永久身材仍归原式神快照；当前实体已承接则走常规步骤。"""
        awaken_id = int((pend.ctx.event or {}).get("awaken_target", 0))
        ref = pend.ctx.source
        if not awaken_id or ref is None or ref.shikigami is None:
            return False
        current = self.state.players[ref.player].shikigami[ref.shikigami]
        origin_key = ("switch_origin" if current.switch_origin is not None
                      else "transform_origin" if current.transform_origin is not None else None)
        origin = getattr(current, origin_key) if origin_key is not None else None
        if current.awakened == awaken_id or origin is None \
                or origin.get("awakened") != awaken_id:
            return False
        original = ShikigamiState.model_validate(origin)
        cdef = self.db.cards[awaken_id]
        if cdef.awaken_power:
            original.perm_power += cdef.awaken_power
            self._record_max_power(original)
            actions._record_stat_mod(  # 快照暂不在场，复用同一永久增益来源账本
                self, pend.ctx, original, power=cdef.awaken_power, perm=True)
        if cdef.awaken_health:
            original.perm_health += cdef.awaken_health
            if not original.defeated and original.health > 0 and cdef.awaken_health > 0:
                original.health += cdef.awaken_health
            actions._record_stat_mod(
                self, pend.ctx, original, health=cdef.awaken_health, perm=True)
        setattr(current, origin_key, original.model_dump(exclude={origin_key}))
        self._settle(f"【觉醒】{self.db.shikigami[original.id].name} "
                     f"永久 {cdef.awaken_power:+d}/{cdef.awaken_health:+d}（原式神快照）")
        return True

    def _clear_play_delayed(self, s: ShikigamiState) -> None:
        """清除 scope="play"（"本次使用期间"）的延迟能力：窗口随该次出牌结算结束
        （黑羽之刃的消灭抽牌——未消灭不遗留到后续出牌/战斗）。"""
        for entry in s.delayed:
            if entry.get("scope") == "play":
                self._remove_payload_trigger(entry, kind="delayed")
        s.delayed[:] = [e for e in s.delayed if e.get("scope") != "play"]

    def combat_card_stats(self, block: EffectBlock,
                          card: CardInstance | None = None,
                          s: ShikigamiState | None = None,
                          p: PlayerState | None = None,
                          method: PlayMethod | None = None) -> tuple[int, int]:
        """从战斗牌的效果块中提取战力与一次性护甲数值（仅统计目标为 self 的 buff_power / gain_shield）。

        公开方法：引擎内部结算与客户端展示（client/presentation.py 手牌数值段）共用。

        amount 支持 {"enhance": true, "base": n} 形式（禁锢之刀/冲撞）：base + 实例已装配的
        enhance 修饰（打出装配快照，见 _materialize）；以及 {"shield_of": "self"}（尘刀：
        按打出瞬间护甲快照战力，本次战斗中不变）；{"enemy_stunned_count": true}（霜天之织：
        场上眩晕的敌方角色数，活局面量——p 给出时与光环数值同通道求值）。
        p 给出时叠加命中该牌的卡牌光环数值通道（card_aura 的 power/shield，可叠加）。
        method 给出时叠加方式身材参数（PlayMethod.power/shield）。
        """
        power = 0
        shield = 0
        if method is not None:
            power += int(method.power)
            shield += int(method.shield)
        controller = (self.state.players.index(p) if p is not None else None)
        for step in block.steps:
            if step.target is not None and step.target.kind != "self":
                continue
            if step.condition:
                if p is None or s is None:
                    continue
                si = next(i for i, current in enumerate(p.shikigami) if current is s)
                if not self._match(step.condition, {}, controller,
                                   holder=Ref(player=controller, shikigami=si)):
                    continue  # 使用点不满足条件的战力不提取，也不进入普通效果步
            if step.op == "buff_power" and (step.model_extra or {}).get("perm"):
                continue  # 永久力量增益（怪力）是常规效果步，非本次战斗战力
            if (step.model_extra or {}).get("no_extract"):
                continue  # 标记不提取的步骤按常规效果步顺序结算（醉酒当歌"先自伤再获盾"）
            amount = self._step_amount(step, card, s, game=self, controller=controller)
            if step.op == "buff_power":
                power += amount
            elif step.op == "gain_shield":
                shield += amount
        if p is not None and card is not None:
            cdef = self.db.cards[card.id]
            for aura in self._match_auras(p, cdef, card):
                power += int(aura.get("power", 0))
                shield += int(aura.get("shield", 0))
                # ext 数值通道（心技一体"本局每使用过一张炼磨牌+1/+1"）：读取时从
                # PlayerState.ext 解析计数（出牌记账见 _account_card_played）
                if aura.get("power_ext"):
                    power += int(p.ext.get(aura["power_ext"], 0))
                if aura.get("shield_ext"):
                    shield += int(p.ext.get(aura["shield_ext"], 0))
        return power, shield

    def _apply_combat_stats(self, ref: Ref, s: ShikigamiState, power: int, shield: int,
                            *, battle_scoped: bool) -> None:
        """战斗牌临时力量/一次性护甲结算（主动使用与响应插入使用共用）。

        力量进入 temp_power，在本次战斗终止点经 _battle_temp_power 核销；不写入
        combat_power，因此小卡使用主力量大图标。护甲/破甲保留并照常发出变化事件。
        """
        if power:
            s.temp_power += power
            self._record_max_power(s)
            self._settle(f"【力量】{self.db.shikigami[s.id].name} 临时力量 {power:+d}"
                         f"（本次战斗，现 {s.eff_power}）")
            if battle_scoped and self._battle_stack:
                self._battle_temp_power.setdefault(
                    self._battle_stack[-1], []).append((ref, power))
        if shield:
            kind = "shield" if shield > 0 else "fragile"
            self._change_shield(ref, abs(shield), "combat_card", kind=kind, visual=False)

    def _combat_card_keywords(self, p: PlayerState, cdef: CardDef,
                              s: ShikigamiState, card: CardInstance | None = None) -> set[str]:
        keywords = self._card_keywords(p, cdef, card)
        for ck in cdef.conditional_remove_keywords:
            if ck.get("if_defeated") and not s.defeated:
                continue
            if ck.get("if_alive") and not s.in_play:
                continue
            keywords.discard(ck["keyword"])
        return keywords

    def _resolve_combat_card(self, p: PlayerState, si: int, card: CardInstance,
                             cdef: CardDef, method: PlayMethod | None,
                             chosen: list[Ref] | None = None,
                             from_response: bool = False,
                             from_reuse: bool = False) -> None:
        """战斗牌完整事件流程：获得战力/护甲、牌移至墓地、战斗（移入战斗区、战斗前、战斗伤害、战斗后）。

        战斗牌提供的力量（战力）在战斗后清除；提供的护甲/破甲会保留，并按即时时机
        发出 on_shield_changed 事件。追猎战斗牌以选择目标为战斗目标（有目标的非出击战斗；
        必须选择一名合法敌方式神——无合法目标时该牌不能使用）。
        from_response=True（响应方式使用，不夜之舞全卡盘点）：仅非响应方式使用战斗牌
        才消耗出击加成——响应使用跳过 _consume_assault_boosts。from_reuse=True 时按
        自动再次使用处理，不消耗出击加成，且不再提取 on_defeat 复用。
        """
        s = p.shikigami[si]
        defeated_entry = not s.in_play and not self._defeated_actionable(s)
        if defeated_entry and not (s.defeated and self._playable_when_defeated(cdef, card)):
            raise IllegalAction(f"{self.db.shikigami[s.id].name} 未在场，"
                                f"无法使用战斗牌【{cdef.name}】")
        # 统一发点已在两个“使用前”事件之前离区；未经过该发点的响应战斗在此兜底。
        played_from = card.mods.get("_play_source_zone")
        if played_from is None:
            played_from = self._remove_from_zone(p, card)
            if played_from is not None:
                self._refresh_stat_auras()
        # 气绝时可用的战斗牌（不玩了啦"气绝时可用，复活跳跳妹妹"，定案(14)）：
        # 气绝中不获得战力/护甲——先结算卡面效果，结算完未气绝则补齐战力/护甲并
        # 正常发起战斗；仍未气绝则牌入墓地、不发起战斗（不崩守卫）
        tgt = self.card_target(p, cdef, method)
        hunt_target: Ref | None = None
        combat_keywords = self._combat_card_keywords(p, cdef, s, card)
        removed_keywords = {
            ck["keyword"] for ck in cdef.conditional_remove_keywords
            if not (ck.get("if_defeated") and not s.defeated)
            and not (ck.get("if_alive") and not s.in_play)
        }
        if "hunt" in combat_keywords:
            if not chosen:
                raise IllegalAction("追猎战斗牌需要选择一名敌方式神为目标")
            hunt_target = chosen[0]
        elif chosen and (tgt.model_extra or {}).get("battle"):
            # 指定战斗目标的非追猎战斗牌（target/方式 target 扩展键 battle=true；
            # 天翔鹤斩与御馔津真实箭牌的指定目标战斗——同追猎管线，帷幕不可选）
            hunt_target = chosen[0]
        block = self._played_block(p, cdef, card, method)
        after_target_steps = tuple(
            st for st in block.steps if (st.model_extra or {}).get("after_target"))
        power, shield = self.combat_card_stats(block, card, s, p=p, method=method)
        atk_ref = Ref(player=self.state.players.index(p), shikigami=si)
        if not defeated_entry:
            self._apply_combat_stats(atk_ref, s, power, shield, battle_scoped=False)
            self._visual_stat(atk_ref)
        # 战斗牌授予的关键字（fast/trigger 为卡牌级，不授予）与作用域战斗伤害免疫，
        # 均绑定本次战斗上下文，终止点移除（rules.md 第十三章战斗牌分支"直到本次战斗结束后"）；
        # 效果块中的 grant_keyword step = 战斗作用域条件授予（致命诱惑/义道），
        # battle_immunity step 可带 Step.condition（鸩羽的条件免疫），convert_damage step =
        # 毒蚀伤害→破甲转化、counter_piercing step = 反击贯通——均在此提取，不再按普通 step 执行
        grants = tuple((k, None) for k in combat_keywords if k not in CARD_LEVEL_KEYWORDS)
        grants += tuple(((st.model_extra or {}).get("keyword"), st.condition)
                        for st in block.steps if st.op == "grant_keyword")
        imms = tuple((bool((st.model_extra or {}).get("nested", False)), st.condition,
                      (st.model_extra or {}).get("kind", "combat_damage"))
                     for st in block.steps if st.op == "battle_immunity")
        strikes = next((int((st.model_extra or {}).get("times", 2))
                        for st in block.steps if st.op == "multi_strike"), 1)
        convert = any(st.op == "convert_damage" for st in block.steps)
        counter_piercing = any(st.op == "counter_piercing" for st in block.steps)
        reuse_defeat = not from_reuse and any(
            st.op == "reuse_card" and (st.model_extra or {}).get("on_defeat")
            for st in block.steps)
        pre_attacks = [st for st in block.steps if st.op == "pre_battle_attack"]
        battle_grants = tuple(
            grant for grant in cdef.temp_grants
            if not (from_reuse and any(st.op == "reuse_card" for st in grant.steps)))
        def finish() -> None:
            # rules.md 第十三章战斗牌分支：战斗牌先移至墓地，再发起战斗（战斗中的墓地计数等效果可见此牌）
            self.move_card(p, card, "graveyard", from_zone=played_from)
            if self.state.pending_end or self.state.winner is not None:
                return  # 牌手气绝立即终止：战斗牌归位后不再发起战斗
            if defeated_entry:
                if not s.in_play:
                    # 不玩了啦守卫：卡面效果结算完仍未复活——不发起战斗，正常收场
                    self._log(f"【{cdef.name}】结算完毕，{self.db.shikigami[s.id].name}"
                              f"仍未复活，不发起战斗")
                    return
                # 复活后：战力/护甲按正常战斗牌补齐，随后正常发起战斗（定案(14)）
                self._apply_combat_stats(atk_ref, s, power, shield, battle_scoped=False)
                self._visual_stat(atk_ref)
            # 战斗牌消耗鼓舞（boost_on_combat_card 旗标，觉醒·不知火类）：正常战斗牌不消耗；
            # 响应方式使用不消耗（不夜之舞"非响应方式使用战斗牌时"口径，全卡盘点）
            if not from_response and not from_reuse and any(
                    f.get("kind") == "combat_card" for f in p.ext.get("boost_flags", [])):
                self._consume_assault_boosts(p, atk_ref, s)
            rep_inv = self._replace_action_invocation(s)
            if rep_inv is not None:
                # 跳跳哥哥"使用战斗牌时改为结附'迟钝'"：卡面战力/护甲与其余文本效果
                # （steps）照常结算（上方已完成），仅战斗本身替换为对自身结附灵咒
                self._log(f"{self.db.shikigami[s.id].name} 使用【{cdef.name}】改为"
                          f"结附灵咒【{rep_inv}】")
                self._settle(f"【替换】{self.db.shikigami[s.id].name} 的战斗牌改为结附"
                             f"灵咒【{rep_inv}】")
                self.attach_invocation(rep_inv, player=self.state.players.index(p),
                                       source=atk_ref, target=atk_ref)
                s.temp_power -= power
                s.combat_power = 0
                self._visual_stat(atk_ref)
                return
            survived_pre = True
            for pre in pre_attacks:
                extra = pre.model_extra or {}
                pre_target = chosen[0] if extra.get("at", "chosen") == "chosen" and chosen else None
                if pre_target is None:
                    continue
                # 前置攻击是独立普通攻击：临时卸下本牌战力与战斗牌关键字。
                if power:
                    s.temp_power -= power
                survived_pre = self._resolve_combat(
                    atk_ref, s, target=pre_target, origin="effect")
                if survived_pre and power:
                    s.temp_power += power
                    self._visual_stat(atk_ref)
                if extra.get("skip_if_target_defeated", True) and pre_target.shikigami is not None:
                    target_state = self.state.players[pre_target.player].shikigami[pre_target.shikigami]
                    if target_state.defeated or target_state.despawned:
                        if survived_pre and power:
                            s.temp_power -= power
                            self._visual_stat(atk_ref)
                        return
                if not survived_pre and not extra.get("continue_on_defeat", True):
                    return
            self._resolve_combat(atk_ref, s, grant_keywords=grants, immunities=imms,
                                 temp_grants=battle_grants, convert=convert,
                                 counter_piercing=counter_piercing,
                                 target=hunt_target, origin="card", strikes=strikes,
                                 card_power=power if survived_pre else 0,
                                 remove_keywords=tuple(removed_keywords),
                                 reuse_on_defeat=card if reuse_defeat else None,
                                 card=card, after_target_steps=after_target_steps)
            s.combat_power = 0

        # 其它效果步（千羽风之舞的"生成金风流羽"为首个）：战力/护甲与上述专用提取步
        # 跳过不重复执行；attack_buff（起弓/离）挂账时机另有一套，同样跳过以保持既有行为
        ctx = ExecContext(controller=self.state.players.index(p), source=atk_ref,
                          card=card, chosen=list(chosen or []))  # 效果步可读选择目标
        # （麓鸣·轰"选择一个己方式神，本次攻击后…"的 delay_grant bind=chosen 通道）
        effect_steps = []
        for st in block.steps:
            if (st.model_extra or {}).get("after_target"):
                continue  # 最终实际交战目标确定后由战斗流程执行
            if (st.op in ("buff_power", "gain_shield")
                    and (st.target is None or st.target.kind == "self")
                    and not (st.model_extra or {}).get("no_extract")
                    and not (st.op == "buff_power" and (st.model_extra or {}).get("perm"))):
                continue  # 战力/护甲已提取（永久力量增益与 no_extract 标记步属常规效果步，不提取）
            if st.op in ("grant_keyword", "battle_immunity", "convert_damage",
                         "counter_piercing", "attack_buff", "multi_strike", "pre_battle_attack"):
                continue  # 战斗流程专用步：已提取绑定战斗上下文 / 既有挂账路径
            if st.op == "reuse_card" and (st.model_extra or {}).get("on_defeat"):
                continue
            effect_steps.append(st)
        self._resolve_block(block.model_copy(update={"steps": effect_steps}), ctx)
        if self.state.pending_choice is not None:
            self._append_suspended_after(finish)
            return
        finish()

    def _apply_response_combat(self, p: PlayerState, si: int, card: CardInstance,
                               cdef: CardDef) -> None:
        """响应战斗牌的插入使用（rules.md 第二章响应备注）：在"（被）攻击时"触发时——

        - 不发起新战斗：所属式神改为移入战斗区（无论是否具有远程）；
        - 牌的临时力量/护甲/关键字/战斗伤害免疫/临时触发绑定当前（被插入的）战斗，
          力量与能力加成持续到该次战斗后（力量经 _battle_temp_power 终止点核销，
          关键字/免疫经 _battle_grants / immunities 的战斗作用域清理）；
        - 牌入墓地。调用方已支付费用并 emit on_trigger。
        """
        s = p.shikigami[si]
        pi = self.state.players.index(p)
        ref = Ref(player=pi, shikigami=si)
        block = cdef.effects
        power, shield = self.combat_card_stats(block, card, s, p=p)
        self._apply_combat_stats(ref, s, power, shield, battle_scoped=True)
        # 关键字（fast/trigger 为卡牌级除外）授予并登记到当前战斗（终止点按实例移除）
        if self._battle_stack:
            grants = self._battle_grants.setdefault(self._battle_stack[-1], [])
            for kw in cdef.keywords:
                if kw not in CARD_LEVEL_KEYWORDS:
                    cls = self._grant_keyword(s, kw)
                    grants.append((ref, kw, cls))
            # 战斗牌携带的临时触发登记到当前战斗（终止点清除）
            for blk in cdef.temp_grants:
                self._register_temp_grant(TempGrant(
                    block=blk, controller=pi, holder=ref, card=card,
                    battle=self._battle_stack[-1],
                    uses=blk.uses,  # 同 _resolve_combat；None=不限次数
                    seq=self.state.next_ability_seq()))
        # 其余 steps（battle_immunity 等）照常执行——登记到当前战斗上下文
        ctx = ExecContext(controller=pi, source=ref, card=card)
        for step in block.steps:
            if (step.op in ("buff_power", "gain_shield")
                    and (step.target is None or step.target.kind == "self")
                    and not (step.model_extra or {}).get("no_extract")
                    and not (step.op == "buff_power" and (step.model_extra or {}).get("perm"))):
                continue  # 战力/护甲已提取，不重复执行（永久力量增益与 no_extract 标记步照常执行）
            self._run_step(step, ctx)
        # 改为移入战斗区（无论该牌所属式神是否具有远程）
        if p.combat_index != si and s.in_play:
            self._enter_combat(p, si)
        self.move_card(p, card, "graveyard")

    def legal_targets(self, player_index: int, card: CardInstance) -> list[Ref]:
        """一张 choose 目标卡牌当前的合法目标列表（供客户端展示/校验；不含方式覆盖）。"""
        cdef = self.db.cards[card.id]
        if cdef.target.kind != "choose":
            return []
        return targets.spec_pool_refs(self, cdef.target, player_index, targeted=True)

    @staticmethod
    def _assign_hand_seq(p: PlayerState, card: CardInstance) -> None:
        """为加入手牌的卡牌分配一个连续的顺序编号（1..N）。"""
        card.hand_seq = 0
        max_seq = max((c.hand_seq for c in p.hand), default=0)
        card.hand_seq = max_seq + 1

    @staticmethod
    def _compact_hand_seq(p: PlayerState, removed_seq: int) -> None:
        """手牌中一张顺序编号为 removed_seq 的牌离开后，大于它的编号均 -1。"""
        for c in p.hand:
            if c.hand_seq > removed_seq:
                c.hand_seq -= 1

    def _remove_from_zone(self, p: PlayerState, card: CardInstance,
                          preserve_zone: str | None = None) -> str | None:
        """把卡牌从其所在区域移除（从手牌移除时压缩剩余编号）；返回原区域名，不在任何区域则 None。"""
        for zname, z in p.zones.items():
            if card in z:
                z.remove(card)
                if zname in ("hand", "deck") and zname != preserve_zone:
                    self._sync_hand_triggers(p, card)
                if zname == "hand":
                    self._compact_hand_seq(p, card.hand_seq)
                return zname
        return None

    def _log_card_move(self, p: PlayerState, card: CardInstance, to_zone: str,
                       src_zone: str | None, reason: str | None, public: bool,
                       shuffle: bool) -> None:
        """按双方信息口径记录效果牌移动；常规用牌与离场入墓不重复记录。"""
        if to_zone == "graveyard" and reason is None:
            return
        pi = self.state.players.index(p)
        name = self.db.cards[card.id].name
        if to_zone == "hand" and reason == "draw":
            detailed, generic = f"{p.name} 抽到了【{name}】", f"{p.name} 抽了一张牌"
        else:
            verbs = {"hand": "置入手牌", "deck": "洗入牌库" if shuffle else "置入牌库",
                     "graveyard": "置入墓地", "exiled": "移出游戏"}
            verb = verbs.get(to_zone, f"移至{to_zone}")
            detailed = f"{p.name} 将【{name}】{verb}"
            generic = f"{p.name} 将一张牌{verb}"
        is_public = bool(public or card.mods.get("revealed")
                         or "_game_use_prior" in card.mods
                         or src_zone in ("graveyard", "exiled"))
        if is_public:
            self._log(detailed)
        else:
            self._log(detailed, owner=pi)
            self._log(generic, owner=1 - pi)

    def move_card(self, p: PlayerState, card: CardInstance, to_zone: str,
                  *, from_zone: str | None = None, reason: str | None = None,
                  invocation_horizon: int = 0, public: bool = False,
                  shuffle: bool = False, log_move: bool = True) -> None:
        """把卡牌移动到指定区域；区域不存在则创建（区域系统保留扩展空间）。

        牌移动事件流程（docs/rules.md「牌移动事件流程」）：
        移出原区域 → 置入目标区域（入手分配 hand_seq）→ 非爆牌发 on_card_enter_hand
        → 动态身材光环刷新 → on_card_move（即时时机）→ on_card_moved（延时时机，
        灵咒挂点）→ 入手灵咒处理（_proc_invocations_on_move；灵咒触发位于移动事件
        内部的延时时机——invocation_horizon 非 0 时触发块记为该挂起单元、随单元
        drain 在移动完成后结算，多张抽牌按牌库顶向下逐单元执行）→ 手牌上限检查：
        超出则该牌转而置入墓地（爆牌——上限检查在"牌移动后"时机之后，定案；
        抽牌与生成置入手牌共用本条路径，爆牌不视为进入手牌）。
        from_zone 可显式指定原区域名（缺省取 _remove_from_zone 的实检结果；
        card 不在任何已知区域——如测试直接注入——则为 None）。
        reason 路径约定：draw（抽牌）/ generate（生成）/ search（检索）/
        pick（检视入手）/ hand_cap（爆牌转墓地）/ effect（需记录日志的效果入墓）；
        None = 其余（回手/弹回及常规用牌、形态/幻境离场等）。
        public 表示生成结果是否对敌方公开；timeline 另始终携带爆牌 burst 标记供渐隐。
        shuffle=True 时日志记为“洗入牌库”，否则为“置入牌库”；实际洗牌仍由调用方处理。
        """
        transformed = p.ext.get("card_transforms", {}).get(card.id)
        if transformed is not None:
            card.id = int(transformed)
        removed = self._remove_from_zone(p, card, preserve_zone=to_zone)
        play_source = card.mods.pop("_play_source_zone", None)
        src_zone = (from_zone if from_zone is not None else
                    removed if removed is not None else play_source)
        if src_zone == "hand" and to_zone != "hand":
            # 加护/蚀印仅在手牌中有效；离手即移除，之后回手也不恢复。
            for key in ("shelter", "etch"):
                card.mods.pop(key, None)
        if (src_zone == "deck" and to_zone not in ("deck", "hand")
                and card.invocations):
            # 牌级灵咒离库清除（梦魇）：移出牌库且非入手（入手走 _proc_invocations_on_move
            # 触发/移除通道）时静默移除——回库/洗牌保留
            card.invocations = []
            # 指名牌库中哪张牌为非公开信息，仅所属方可见（改进②）
            self._log(f"【{self.db.cards[card.id].name}】上结附的灵咒移除（离开牌库）",
                      owner=self.state.players.index(p))
        if to_zone == "hand":
            self._assign_hand_seq(p, card)
        p.zones.setdefault(to_zone, []).append(card)
        pi = self.state.players.index(p)
        burst = False
        if to_zone == "deck":
            self._sync_hand_triggers(p, card)
        if to_zone == "hand":
            cap = self.cfg(pi, "hand_cap")
            burst = cap is not None and len(p.zones["hand"]) > cap
            if reason == "draw" and not burst:
                draw_index = int(p.ext.get("draw_count_turn", 0)) + 1
                p.ext["draw_count_turn"] = draw_index
                card.mods["drawn_turn"] = self.state.turn
                card.mods["draw_index_turn"] = draw_index
            if not burst:
                self._sync_hand_triggers(p, card)
                self._enter_hand(p, card)  # 入手统一钩子（爆牌转墓地不视为进入手牌）
        self._refresh_stat_auras()  # 手牌数变化影响动态身材光环（闻世）
        if log_move and not burst:
            self._log_card_move(p, card, to_zone, src_zone, reason, public, shuffle)
        elif log_move:
            # 爆牌合并记录为“抽取/生成后因上限入墓”，不虚构一次有效入手。
            is_public = bool(public or card.mods.get("revealed")
                             or "_game_use_prior" in card.mods
                             or src_zone in ("graveyard", "exiled"))
            name = self.db.cards[card.id].name
            detailed = f"{p.name} 的手牌已达上限（{cap}），【{name}】置入墓地（爆牌）"
            generic = f"{p.name} 的手牌已达上限（{cap}），一张牌置入墓地（爆牌）"
            if is_public:
                self._log(detailed)
            else:
                self._log(detailed, owner=pi)
                self._log(generic, owner=1 - pi)
        payload = dict(player=pi, uid=card.uid, card=card,
                       from_zone=src_zone, to_zone=to_zone, reason=reason)
        if reason == "draw" and not burst:
            payload["draw_index"] = card.mods["draw_index_turn"]
        self.emit("on_card_move", **payload)    # 牌移动后（即时时机）
        self.emit("on_card_moved", **payload)   # 牌移动后（延时时机；灵咒挂点）
        hand_invocations = ([inv["name"] for inv in card.invocations]
                            if to_zone == "hand" else [])
        if to_zone == "hand":
            self._proc_invocations_on_move(p, card, reason, payload,
                                           horizon=invocation_horizon)
        if burst:
            self.move_card(p, card, "graveyard", reason="hand_cap", log_move=False)
        if to_zone == "hand" and self.state.phase != "mulligan":
            event = {"k": "v", "v": "hand", "p": pi, "u": card.uid,
                     "c": card.id, "from": src_zone, "reason": reason,
                     "pub": bool(public or card.mods.get("revealed")), "burst": burst}
            if hand_invocations:
                # 入手时快照供抽牌动画使用；实际结算仍在抽到触发前移除灵咒
                event["inv"] = hand_invocations
            self.state.timeline.append(event)
        elif to_zone == "deck" and src_zone != "deck" and self.state.phase != "mulligan":
            # 置库：公开区域原牌与公开生成正面展示；手牌/随机结果默认卡背。
            public_face = bool(public or card.mods.get("revealed")
                               or (reason != "generate" and src_zone != "hand"))
            event = {
                "k": "v", "v": "deck", "p": pi, "u": card.uid, "c": card.id,
                "from": src_zone, "reason": reason, "pub": public_face}
            if card.invocations:
                event["inv"] = [inv["name"] for inv in card.invocations]
            self.state.timeline.append(event)

    def _proc_invocations_on_move(self, p: PlayerState, card: CardInstance,
                                  reason: str | None, payload: dict,
                                  *, horizon: int = 0) -> None:
        """入手灵咒处理（灵咒框架，docs/rules.md「灵咒」）：结附在牌上的灵咒
        在该牌入手时移除——抽牌动作入手（reason="draw"，deck→hand）时其"抽到触发"
        块先入队再移除；检索/生成/回手等其余入手路径静默移除（不触发）。
        灵咒触发位于**牌移动事件内部的延时时机**（移动完成后执行）：horizon 非 0
        时触发块记为该挂起单元（多张抽牌按牌库顶向下逐单元结算），随单元
        drain 结算；否则入普通队列（控制者 = 灵咒来源所属
        牌手）。爆牌：先发 deck→hand（reason="draw"）移动事件故触发并移除，
        再经 hand_cap 递归转墓地。card_target 为所抽牌对应式神（含气绝者），供缘结
        恢复/复活目标使用；对应座次兼容变形、替换与气绝变形快照，无对应式神则为 None；
        牌手 ext bond_effect_times 使缘结效果在同一原子块内重复；抽到事件仍只发一次，
        监听者在全部重复效果结束后结算，避免治疗等延时能力穿插到两轮效果之间。"""
        if not card.invocations:
            return
        pi = self.state.players.index(p)
        invs, card.invocations = card.invocations, []
        if reason != "draw" or payload.get("from_zone") != "deck":
            # 指名入手的是哪张牌为非公开信息，仅所属方可见（改进②）
            self._log(f"【{self.db.cards[card.id].name}】上结附的灵咒移除（入手）",
                      owner=pi)
            return
        for inv in invs:
            idef = self.db.invocations.get(inv["name"])
            if idef is None or idef.draw_trigger is None:
                continue
            # 抽到的是哪张牌不公开（改进②）——伤害等触发效果行照常双方可见
            self._log(f"【{self.db.cards[card.id].name}】上结附的灵咒"
                      f"【{idef.name}】触发（抽到）", owner=pi)
            # 惊梦账本：抽牌者本回合抽到过结附该灵咒的牌（enemy_drew_invocation 读取）
            ledger = self.state.players[pi].ext.setdefault("drew_invocation_turn", [])
            ledger.append(inv["name"])
            cdef = self.db.cards[card.id]
            owner_id = cdef.shikigami
            card_target = next((Ref(player=pi, shikigami=si)
                                for si, s in enumerate(p.shikigami)
                                if owner_id is not None and not s.despawned
                                and owner_id in (s.id, s.transform_owner,
                                                 s.ext.get("replace_owner"),
                                                 (s.defeat_origin or {}).get("id"))), None)
            payload["card_target"] = card_target
            times = (max(1, int(p.ext.get("bond_effect_times", 1)))
                     if inv["name"] == "缘结" else 1)
            trigger = (idef.draw_trigger.model_copy(update={
                "steps": idef.draw_trigger.steps * times, "mode": "atomic"})
                       if times > 1 else idef.draw_trigger)
            self.queue.append(_Pending(trigger, ExecContext(
                controller=inv["player"], card=card, event=payload,
                is_ability=True, ability_uid=f"inv:{card.uid}:{inv['name']}"),
                horizon=horizon))
            listener_start = len(self.queue)
            self.emit("on_invocation_drawn", player=pi, card=card,
                      invocation=inv["name"], source_player=inv["player"],
                      card_target=card_target)
            if horizon:
                for pend in list(self.queue)[listener_start:]:
                    if pend.horizon == 0:
                        pend.horizon = horizon

    # ---------- 灵咒（灵咒框架，docs/rules.md「灵咒」；沧海刀鸣预备） ----------

    def attach_invocation(self, name: str, *, player: int, source: Ref | None = None,
                          target: Ref | None = None,
                          card: CardInstance | None = None,
                          grant_keywords: tuple = (), count: int = 1,
                          _no_override: bool = False) -> None:
        """结附灵咒：target 为式神结附 / card 为卡牌结附（二者恰一）。
        player = 来源所属牌手（同源判定键）。流程：结附（效果类身材增减益快照入
        条目 power/health——类光环层，由 eff_power/max_health 读取时合计；
        能力类记进场序号；keywords 授予持有者）→ 唯一性移除（新结附自身保留；
        同源同名旧条目的 bonus 由新条目继承）→ 倒计时块注册式神级倒计时 →
        inv_mod 修饰层重算 → emit on_invocation_attached（延时时机，uid=条目 uid）。

        grant_keywords：本次结附对该条目追加的关键字（无尽剑狱"并于结附期间使其
        持续[眩晕]"——stun 走灵咒眩晕条目通道：不参与回合批次过期、移除即解；
        数据侧经 attach_invocation op 的 grant_keywords 参数传入）。
        count：一次结附动作的条目数（增殖/魔蛊毒爆"结附两个/三个"）；逐条创建、
        逐条发结附事件。来源牌手 ext["inv_attach_bonus"] 条目（觉醒·巫蛊师
        "当结附'蛊蚀'时，数量额外+1"——仅'结附'动作触发，裁决13）对每次结附
        动作整体追加（结附 2 → +1 = 3）。
        结附后致死检查（裁决12）：持有者生命上限（含 inv_mod 修饰层）不大于 0
        即气绝，上限降低同步钳当前生命——见 _invocation_lethality。
        覆写通道（持有方牌手 ext["inv_override"][灵咒名]，祈愿之翼）：
        attach_all_friendly=true 时改为己方全体在场式神结附（递归结附不再读覆写）。
        """
        idef = self.db.invocations.get(name)
        if idef is None:
            raise ValueError(f"未定义的灵咒: {name}（db.invocations 注册）")
        if target is not None and not _no_override:
            ov = self.state.players[target.player].ext.get(
                "inv_override", {}).get(name) or {}
            if ov.get("attach_all_friendly"):
                for si, fs in enumerate(self.state.players[target.player].shikigami):
                    if fs.in_play:
                        self.attach_invocation(
                            name, player=player, source=source,
                            target=Ref(player=target.player, shikigami=si),
                            _no_override=True)
                return
        count = max(1, int(count))
        bonus = sum(int(b.get("add", 0))
                    for b in self.state.players[player].ext.get("inv_attach_bonus") or []
                    if b.get("name") == name)
        if bonus:
            # 觉醒·巫蛊师型增幅：按来源牌手判定（巫蛊师方的结附才+1）
            self._log(f"灵咒【{name}】结附数量 +{bonus}（结附增幅）")
            count += bonus
        for _ in range(count):
            entry: dict = {"name": name, "player": player, "source": source,
                           "uid": self.state.next_uid, "bonus": 0,
                           "power": idef.power, "health": idef.health}
            self.state.next_uid += 1
            if target is not None:
                s = self.state.players[target.player].shikigami[target.shikigami]
                entry["ability_seq"] = self.state.next_ability_seq()  # 能力类进场序号=结附时刻
                s.invocations.append(entry)
                holder = f"{self.db.shikigami[s.id].name}"
                # keywords：结附期间授予持有者（移除时按实例撤销）；"stun" 特判为眩晕条目
                # （kind="invocation"，不参与回合批次过期清理——_stun_expired 特判）
                granted: list[tuple[str, str]] = []
                for kw in tuple(idef.keywords) + tuple(grant_keywords):
                    if kw == "stun":
                        s.stuns.append({"kind": "invocation", "inv": name})
                        self._log(f"{holder} 被眩晕（灵咒【{name}】）")
                    else:
                        granted.append((kw, self._grant_keyword(s, kw)))
                if granted:
                    entry["keywords"] = granted
            else:
                assert card is not None
                card.invocations.append(entry)
                holder = f"【{self.db.cards[card.id].name}】"
                # 结附对象=某张牌（牌库灵咒，如梦魇）时仅该牌所在区域所属方可见
                card_owner = next(
                    (i for i, pl in enumerate(self.state.players)
                     if any(c is card for z in pl.zones.values() for c in z)),
                    None)
            self._log(f"灵咒【{name}】结附于{holder}",
                      owner=card_owner if target is None else None)
            self._apply_invocation_uniqueness(idef, entry, player, target)
            if target is not None:
                self._register_invocation_triggers(target, entry)
                # 唯一性先撤旧条目，再注册新倒计时，避免旧条目的清理误删新倒计时。
                cd = next((b for b in idef.abilities if b.countdown is not None), None)
                if cd is not None:
                    self._register_countdown(s, initial=cd.countdown, block=cd,
                                             once=cd.once, source=None, ref=target)
                    entry["cd_block"] = cd
                self._refresh_invocation_mods(target.player)
            self.emit("on_invocation_attached", player=player, target=target,
                      uid=entry["uid"],
                      invocation=name, source=source)
        if target is not None:
            self._invocation_lethality(target)

    def _invocation_lethality(self, target: Ref) -> None:
        """灵咒致死检查（裁决12，蛊蚀"每当结附蛊蚀时都会检查被结附式神是否生命上限
        不大于 0 并气绝"）：上限降低先钳当前生命（同 _remove_invocation 口径，
        不触发事件），上限（含 inv_mod 修饰层）不大于 0 即气绝。"""
        s = self.state.players[target.player].shikigami[target.shikigami]
        if s.defeated or s.despawned or not s.in_play:
            return
        if s.health > s.max_health:
            s.health = s.max_health  # 上限降低：钳当前生命
        if s.max_health <= 0:
            self._log(f"{self.db.shikigami[s.id].name} 生命上限不大于 0，气绝（灵咒）")
            self.check_defeated(target, reason="灵咒")

    def _apply_invocation_uniqueness(self, idef, new_entry: dict, player: int,
                                     target: Ref | None) -> None:
        """唯一性移除（结附之后；新结附自身按对象身份排除）：
        [唯一]（unique）= 双方全场（全部式神 + 双方手牌/牌库中的卡牌）同源同名移除；
        [式神唯一]（shikigami_unique）= 仅该式神上同源同名移除。同源 = 来源所属牌手相同。
        持有方牌手 ext["inv_override"][灵咒名]["unique"] 可覆写唯一性级别（祈愿之翼
        "失去[唯一]但效果不能叠加"）；移除旧条目前新条目继承其 bonus（取较大者，
        "效果+1"数值增强不因再结附丢失；气绝/离场移除才重置）。"""
        unique = idef.unique
        if target is not None:
            ov = self.state.players[target.player].ext.get(
                "inv_override", {}).get(idef.name) or {}
            unique = ov.get("unique", unique)
        if unique == "none":
            return

        def _hit(e: dict) -> bool:
            if e is new_entry or e["name"] != idef.name or e["player"] != player:
                return False
            # 同源同名旧条目的数值增强由新条目继承
            new_entry["bonus"] = max(int(new_entry.get("bonus", 0)),
                                     int(e.get("bonus", 0)))
            return True

        if unique == "shikigami_unique":
            if target is None:
                return  # 卡牌结附无"该式神"可言（式神唯一只对式神结附生效）
            s = self.state.players[target.player].shikigami[target.shikigami]
            for e in list(s.invocations):
                if _hit(e):
                    self._remove_invocation(s, e, reason="式神唯一", ref=target)
            return
        for pi, pl in enumerate(self.state.players):
            for si, s in enumerate(pl.shikigami):
                for e in list(s.invocations):
                    if _hit(e):
                        self._remove_invocation(s, e, reason="唯一",
                                                ref=Ref(player=pi, shikigami=si))
            for zname in ("hand", "deck"):
                for c in pl.zones.get(zname, []):
                    for e in list(c.invocations):
                        if _hit(e):
                            c.invocations.remove(e)
                            self._log(f"【{self.db.cards[c.id].name}】上结附的灵咒"
                                      f"【{idef.name}】移除（唯一）")

    def _invocation_removal_allowed(self, s: ShikigamiState, entry: dict,
                                    ctx: ExecContext | None) -> bool:
        idef = self.db.invocations.get(entry["name"])
        if idef is None or idef.removal_protection != "owner_cards":
            return True
        if ctx is None or ctx.card is None:
            return False
        owner = self._card_owner_sid(s)
        return self._card_belongs_to(self.db.cards[ctx.card.id], owner)

    def _remove_invocation(self, s: ShikigamiState, entry: dict, *, reason: str,
                           ref: Ref | None = None, ctx: ExecContext | None = None) -> None:
        """移除式神身上的灵咒条目：身材增减益为类光环层（条目移除即失效，
        无双重扣减）；上限降低时钳当前生命（同 buff_health/dyn 通道口径，
        不触发事件）。能力类随条目移除失效；结附授予的关键字按实例撤销、
        灵咒眩晕条目（kind="invocation"）随之解除；灵咒倒计时块仍注册在式神上时
        一并清除。"""
        if reason in ("效果移除", "数量减少") \
                and not self._invocation_removal_allowed(s, entry, ctx):
            self._log(f"{self.db.shikigami[s.id].name} 的灵咒【{entry['name']}】不能被该效果移除")
            return
        s.invocations.remove(entry)
        self._remove_payload_trigger(entry, kind="invocation")
        for kw, cls in entry.get("keywords") or []:
            self._remove_keyword(s, kw, cls)
        kept = [e for e in s.stuns
                if not (e.get("kind") == "invocation" and e.get("inv") == entry["name"])]
        if len(kept) != len(s.stuns):
            s.stuns[:] = kept
            self._log(f"{self.db.shikigami[s.id].name} 的眩晕解除（灵咒移除）")
        if entry.get("cd_block") is not None and s.countdown_block is entry["cd_block"]:
            self._clear_countdown(s, ref=ref)
        if s.health > s.max_health:
            s.health = s.max_health  # 灵咒生命上限增益随移除失效：钳当前生命
        self._log(f"{self.db.shikigami[s.id].name} 的灵咒【{entry['name']}】移除（{reason}）")

    def _refresh_invocation_mods(self, pi: int) -> None:
        """重算 pi 方全部式神灵咒条目的 inv_mod 修饰层（mod_power/mod_health）。

        数据源 = 该方牌手 ext["inv_mod"] 条目列表：{"name": 灵咒名,
        "shikigami": 持有者式神数据 id（可省 = 不限持有者）, "add": int, "mult": int}；
        命中多条时 mult 连乘、add 连加，eff = base*mult + add，条目存
        mod = eff - base（base = 快照 power/health + bonus）。只看持有者方、不限灵咒
        来源敌我（八尺琼曲玉"结附的式神获得1力量"经持有方修饰——大岳丸能力用）。
        调用时机：灵咒结附后（attach_invocation 末）；能力进场/离场/觉醒换绑等
        inv_mod 维护点由数据批次接线后调用本方法。
        """
        mods = self.state.players[pi].ext.get("inv_mod") or []
        for s in self.state.players[pi].shikigami:
            for e in s.invocations:
                add, mult = 0, 1
                for m in mods:
                    if m.get("name") != e["name"]:
                        continue
                    if m.get("shikigami") is not None and m["shikigami"] != s.id:
                        continue
                    add += int(m.get("add", 0))
                    mult *= int(m.get("mult", 1))
                for stat, mod_key in (("power", "mod_power"), ("health", "mod_health")):
                    base = int(e.get(stat, 0)) + int(e.get("bonus", 0))
                    e[mod_key] = base * mult + add - base

    def _detach_invocations(self, s: ShikigamiState, *, reason: str) -> None:
        """离场时移除全部灵咒；气绝时保留定义了 retain_on_defeat 的条目。"""
        for e in list(s.invocations):
            idef = self.db.invocations.get(e["name"])
            if reason == "气绝" and idef is not None and idef.retain_on_defeat:
                continue
            self._remove_invocation(s, e, reason=reason)

    def _enter_hand(self, p: PlayerState, card: CardInstance) -> None:
        """牌进入手牌的统一钩子（"已展示"机制）：抽牌（draw_cards）/生成
        （generate）/检索（search_deck）/检视入手（deck_top_pick）/调度换入
        （_swap_hand_card）等一切入手路径经此单点发点（延时时机，不分回合），
        供觉醒·觉"每当一张牌进入敌方手牌时将其展示"类被动挂载（含生成牌）。"""
        self.emit("on_card_enter_hand", player=self.state.players.index(p),
                  uid=card.uid, card=card)

    def _register_ability_display(self, player: PlayerState, key: str,
                                  ctx: ExecContext, *, stackable: bool) -> None:
        """登记牌手永久能力的展示项；不改变能力本身的规则状态。"""
        existing = next((entry for entry in player.ability_displays
                         if entry["key"] == key), None)
        if existing is not None:
            if stackable:
                existing["count"] += 1
            return
        origin = ctx.card.id if ctx.card is not None else ctx.card_id
        cdef = self.db.cards.get(origin) if origin is not None else None
        player.ability_displays.append({
            "key": key,
            "origin": origin,
            "source_name": cdef.name if cdef is not None else None,
            "text": cdef.text if cdef is not None else None,
            "stackable": bool(stackable),
            "count": 1,
            "seq": self.state.next_ability_seq(),
        })

    def _appearance_source_id(self, ctx: ExecContext, *,
                              source: CardInstance | None = None) -> int | None:
        """新生成牌继承来源根；只记录数据 id，具体外观仍由各客户端本机解析。"""
        source = source or ctx.card or (ctx.field.card if ctx.field is not None else None)
        if source is not None:
            return source.appearance_source or source.origin_id or source.id
        if ctx.source is not None and ctx.source.shikigami is not None:
            shiki = self.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
            if shiki.form is not None:
                return shiki.form.appearance_source or shiki.form.origin_id or shiki.form.id
            return shiki.awakened or shiki.id
        return None

    def _card_by_uid(self, uid: int) -> CardInstance | None:
        """按 uid 找局内卡牌实例（双方全区域 + 结附形态 + 场上幻境原牌）。"""
        for pl in self.state.players:
            for z in pl.zones.values():
                for c in z:
                    if c.uid == uid:
                        return c
            for field in pl.fields:
                if field.card.uid == uid:
                    return field.card
            for s in pl.shikigami:
                if s.form is not None and s.form.uid == uid:
                    return s.form
        return None

    def _stat_event(self, ref: Ref, group=None) -> dict:
        """生成带结算时点快照的数值重绘事件，避免动画读取后续结算的最终状态。"""
        p = self.state.players[ref.player]
        if ref.shikigami is None:
            snapshot = {"health": p.health, "max_health": p.max_health,
                        "shield": p.shield, "orb": p.orb,
                        "orb_display_count": min(4, max(2, p.orb)),
                        "assaults_left": p.assaults_left,
                        "inspire_power": sum(b.get("power", 0) for b in p.assault_boosts),
                        "inspire_shield": sum(b.get("shield", 0) for b in p.assault_boosts),
                        "assault_keyword": p.ext.get("boost_keyword")}
        else:
            s = p.shikigami[ref.shikigami]
            definition = self.db.shikigami[s.id]
            form = self.db.cards[s.form.id] if s.form is not None else None
            base_power = (form.form_power if form is not None and form.form_power is not None
                          else definition.power) + s.perm_power
            base_health = (form.form_health if form is not None and form.form_health is not None
                           else definition.health) + s.perm_health
            snapshot = {
                "power": (max(0, base_power) if s.defeated else
                          s.eff_power if s.ext.get("power_zero")
                          else s.eff_power - s.combat_power),
                "health": max(0, base_health) if s.defeated else s.health,
                "max_health": base_health if s.defeated else s.max_health,
                "shield": s.shield, "combat_power": 0 if s.defeated else s.combat_power,
                "base_power": base_power, "base_health": base_health,
                "form": s.form.id if s.form is not None else None,
                "appearance_source": ((s.form.appearance_source or s.form.origin_id)
                                      if s.form is not None else None),
                "defeated": s.defeated, "revive_countdown": s.revive_countdown,
                "countdown": s.countdown, "revive_pending": False,
                "energy": s.energy,
                "keywords": list(s.keywords + s.one_shot_keywords + s.perm_keywords),
            }
        return {"k": "v", "v": "stat", "p": ref.player, "s": ref.shikigami,
                "g": group, "r": snapshot}

    def _visual_stat(self, ref: Ref, group=None, reason: str | None = None) -> None:
        """同效果单元内同目标刷新合并；不同目标共用效果单元动画组。

        允许隔着其他目标的同组刷新合并，因此 AoE 力量、生命两步只产生一轮小卡刷新；
        伤害/嵌套效果会推进 epoch，不会跨结算边界合并。reason 仅作展示区分。
        """
        self._refresh_stat_auras()  # 快照先采用最新动态光环，再生成小卡刷新帧
        horizon = self._horizon_stack[-1] if self._horizon_stack else None
        epoch = self._visual_stat_epoch
        if group is None and horizon is not None:
            group = horizon
        event = self._stat_event(ref, group)
        if reason is not None:
            event["r"]["reason"] = reason
        if self._ctx_stack:
            block, ctx = self._ctx_stack[-1]
            if block.model_extra.get("visual") == "awaken" and ctx.card is not None:
                event["awaken"] = ctx.card.uid
        previous = None
        for entry in reversed(self.state.timeline):
            if entry.get("k") != "v":
                continue
            if entry.get("v") != "stat" or entry.get("g") != horizon:
                break  # 移动/伤害/气绝及其他动画组均是合并边界
            if self._visual_stat_event_epochs.get(id(entry)) != epoch:
                break
            if entry.get("p") == ref.player and entry.get("s") == ref.shikigami:
                previous = entry
                break
            # 同组其他目标的刷新不阻断 AoE 合并
        if horizon is not None and previous is not None:
            previous["r"] = event["r"]
            return
        self.state.timeline.append(event)
        self._visual_stat_event_epochs[id(event)] = epoch

    def _visual_damage_zero(self, ev: _DamageEvent) -> None:
        """每个伤害事件至多补一次 -0，不进入扣血与伤害时机。"""
        if ev.zero_visual_emitted:
            return
        ev.zero_visual_emitted = True
        self.state.timeline.append({"k": "v", "v": "damage", "p": ev.victim.player,
                                    "s": ev.victim.shikigami, "amount": 0,
                                    "g": ev.visual_group})

    def _visual_countdown(self, ref: Ref, *, revive_pending: bool = False, group=None) -> None:
        event = self._stat_event(ref, group)
        event["v"] = "countdown"
        event["r"]["revive_pending"] = revive_pending
        self.state.timeline.append(event)

    def _change_shield(self, ref: Ref, delta: int, reason: str, kind: str = "shield",
                       source: Ref | None = None, visual: bool = True) -> None:
        """目标（式神或牌手）护甲/破甲变化（docs/rules.md 第六章），并发出 on_shield_changed。

        shield 为有符号字段（>0 护甲 / <0 破甲）；delta 以 kind 方向的正数计量
        （kind="shield" 护甲 / kind="fragile" 破甲，± = 获得/失去，四组合）。
        - 变化量为 0：终止结算（流程 1）；
        - 减少（delta < 0）：只能扣已有的同向值，不能减到反向（流程 4）；
        - 获得（delta > 0）：先抵消反向值再盈余同向（流程 5；
          获得 5 护甲且持有 3 破甲 → 2 护甲）。
        事件 payload 带 kind 区分方向（"获得护甲"与"失去破甲"属不同事件）。
        获得量受欢愉之音型光环增益（shield_gain_boost 形态标记：己方获得护甲 +1 /
        敌方获得破甲 +1，见流程 5 内注释）。
        source = 造成本次变化的来源角色（"获得破甲事件的来源/执行者"，全卡盘点(6)(9)——
        碧羽散华锚点按来源过滤并以其为转化伤害来源；缺省 None = 无来源）。
        """
        if delta == 0:
            return  # 流程 1：变化量为 0 终止
        p = self.state.players[ref.player]
        holder = p.shikigami[ref.shikigami] if ref.shikigami is not None else p
        old = holder.shield
        if delta < 0:
            # 流程 4：减少（失去护甲/破甲）——只能减少已有的同向值（不持有该方向则终止；
            # 扣至 0 为止，不能减到反向）
            if kind == "shield" and old <= 0:
                return
            if kind == "fragile" and old >= 0:
                return
            new = max(0, old + delta) if kind == "shield" else min(0, old - delta)
        else:
            # 流程 5：获得——先抵消反向值再盈余同向（获得 5 护甲且持有 3 破甲 → 2 护甲）
            if kind == "fragile":
                # 碧羽散华锚点（"获得护甲/破甲前"即时时机，全卡盘点(9)+维护者修正）：
                # 获得破甲事件的来源是**当前结附了'碧羽散华'形态的鸩**（在场形态 tags
                # 甄别，与欢愉之音 shield_gain_boost 同型）时——变化量变为 0（本函数
                # 直接返回、不发变化事件），立即插入结算"该鸩对其造成等量伤害"
                # （converted=True 防与毒蚀的伤害→破甲转化来回循环）。
                # tags=fragile_to_damage_if（20191212 版）仅当受害者本已持有破甲才转化。
                zhen_src = None
                if source is not None and source.shikigami is not None:
                    st = self.state.players[source.player].shikigami[source.shikigami]
                    if st.in_play and st.form is not None:
                        ftags = self.db.cards[st.form.id].tags
                        if "fragile_to_damage" in ftags or (
                                "fragile_to_damage_if" in ftags and old < 0):
                            zhen_src = source
                if zhen_src is not None:
                    name = (self.db.shikigami[holder.id].name
                            if ref.shikigami is not None else p.name)
                    self._log(f"{name} 的破甲转化为 {delta} 点伤害（来源鸩）")
                    if ref.shikigami is not None:
                        self.deal_to_shikigami(ref, delta, zhen_src, converted=True)
                    else:
                        self.deal_to_player(ref.player, delta, zhen_src, converted=True)
                    return
            # 欢愉之音型光环（"获得护甲/破甲前2"，维护者定案）：在场形态 tags 含
            # shield_gain_boost 时——其控制者方角色获得护甲 +1；其敌方角色获得破甲 +1
            # （获得量增益，先于"抵消反向值"计算；回合开始清除不走本函数，不受影响）
            if kind == "shield":
                if self._field_form_has_tag(ref.player, "shield_gain_boost"):
                    delta += 1
            elif self._field_form_has_tag(1 - ref.player, "shield_gain_boost"):
                delta += 1
            new = old + delta if kind == "shield" else old - delta
        holder.shield = new
        label = "护甲" if kind == "shield" else "破甲"
        verb = "获得" if delta > 0 else "失去"
        name = (self.db.shikigami[holder.id].name if ref.shikigami is not None
                else p.name)
        self._settle(f"【{label}】{name} {verb} {abs(delta)} 点{label}"
                     f"（{old}→{new}，{reason}）")
        self.emit("on_shield_changed", target=ref, old=old, new=new, reason=reason, kind=kind,
                  amount=delta, gained=delta > 0)
        if visual:
            if self._damage_shield_visuals:
                visuals, group = self._damage_shield_visuals[-1]
                visuals.append(self._stat_event(
                    ref, f"{group}:shield" if group is not None else None))
            else:
                self._visual_stat(ref)

    # ---------- 出击 / 移动 ----------

    def _resolve_combat(self, atk_ref: Ref, attacker: ShikigamiState, *,
                        move: bool = True,
                        grant_keywords: tuple = (),
                        immunities: tuple = (),
                        temp_grants: tuple[EffectBlock, ...] = (),
                        convert: bool = False,
                        counter_piercing: bool = False,
                        target: Ref | None = None,
                        origin: str = "effect",
                        strikes: int = 1,
                        ignore_veil: bool = False,
                        card_power: int = 0,
                        remove_keywords: tuple[str, ...] = (),
                        reuse_on_defeat: CardInstance | None = None,
                        card: CardInstance | None = None,
                        after_target_steps: tuple[Step, ...] = ()) -> bool:
        """通用战斗流程（docs/rules.md 第四章）。复用于出击指令与战斗牌。

        战斗上下文：压栈新 battle id。grant_keywords 为战斗牌等授予攻击者的关键字实例
        （终止点按实例移除，不误删式神原有同名关键字），元素为 (keyword, condition)——
        condition 以 {"attacker": 攻击者, "defender": 被攻击者} 在战斗步骤"确定战斗目标后"
        求值（响应与最终改换目标结算后按实际交战另一方判定，全卡盘点(4)(7) 鸩羽/致命诱惑；无条件
        条目在战斗开始时即授）；immunities 为作用域战斗伤害免疫，元素为 (nested,
        condition, kind)——kind 缺省 "combat_damage"（鸩羽的条件免疫），"all" 为免疫
        所有伤害（二帚流）；nested = 是否覆盖本战斗内的嵌套战斗）；temp_grants 为战斗牌
        携带的临时触发（绑定本战斗 id 注册，终止点清除，如不祥之刃的
        击杀抽牌）；convert = 毒蚀：本战斗中鸩参与（来源或受伤者）的战斗伤害转化为
        等量破甲（"护甲计算前1"锚点读取，终止点清除登记）；
        counter_piercing = 反击贯通：本战斗中被攻击方的反击伤害具有贯通（终止点清除标记）。
        target = 有目标的战斗的战斗目标（追猎；None = 无目标战斗，被攻击者按敌方战斗区/直击
        决定）；origin = 发起方式（"assault" 出击 / "card" 战斗牌 / "effect" 效果发起）——
        帷幕再校验时出击取消战斗、其余改为无目标战斗（帷幕定义见 docs/rules.md）；
        "assault"/"card" 两种攻击发起记入薰攻击账本（player ext["last_attacker"]，
        效果发起的攻击不算）。
        ignore_veil = 目标帷幕再校验放行（定案(4)：灵咒效果发起的战斗不受帷幕限制，
        友切"对使用法术牌的敌方式神发起战斗"——帷幕只挡出击/卡牌的指定）。
        strikes = 多段攻击次数（multi_strike 提取步，二帚流）：交战阶段后追加 strikes-1
        段攻击（反击只一段、与首段并行；2-N 段依次单独结算，终止点清除登记）。
        after_target_steps = 战斗牌标记 after_target 的效果步，在最终交战目标确定后执行。
        """
        if origin in ("assault", "card"):
            # 薰攻击账本：攻击（出击/战斗牌）发起时记账，己方回合结束由能力读取
            self.state.players[atk_ref.player].ext["last_attacker"] = atk_ref.shikigami
        self._battle_seq += 1
        bid = self._battle_seq
        self._battle_stack.append(bid)
        self._settle(f"—— 战斗开始：{self.db.shikigami[attacker.id].name} ——")
        grants: list[tuple[Ref, str, str]] = []
        self._battle_grants[bid] = grants
        if card_power:
            self._battle_temp_power.setdefault(bid, []).append((atk_ref, card_power))
        self._battle_followups[bid] = []  # 战斗结束后的追加攻击登记（战斗结束后结算）
        if strikes > 1:
            self._battle_strikes[bid] = strikes  # 多段攻击登记（交战阶段后追加段数读取）
        # 倒计时能力等"本次战斗"类战斗外授予（grant_keyword/grant_immunity scope="next_battle"）：
        # 挂账在攻击者 ext，下一次作为攻击者的战斗开始时消费——关键字走终止点核销通道、
        # 免疫条目绑定本战斗 id（斩"本次攻击获得[必杀]"/觉醒·山风"本次战斗免疫战斗伤害"）。
        # 两者范围一致（维护者改判）：持续到该次战斗事件结束后，含期间插入的嵌套战斗
        # （关键字实例在外层战斗终止点核销；免疫 nested 缺省 True，挂账可显式
        # nested: false 收窄为仅本战斗）。
        for e in attacker.ext.pop("next_battle_keywords", []):
            cls = self._grant_keyword(attacker, e["keyword"])
            grants.append((atk_ref, e["keyword"], cls))
        for e in attacker.ext.pop("next_battle_immunities", []):
            attacker.immunities.append({"kind": e.get("kind", "combat_damage"),
                                        "battle": bid, "nested": bool(e.get("nested", True))})
        # 条件授予/免疫（鸩羽/致命诱惑"若攻击有破甲的角色"，Step.condition 以
        # {"attacker": 攻击者, "defender": 被攻击者} 求值）：不在战斗开始求值——
        # 全卡盘点(4)(7) 定案为战斗步骤"确定战斗目标后"（响应结算、被攻击者重读与最终
        # 改换目标后）判定，挂账延后（_battle_flow 读取；响应获护甲失去破甲/换人按
        # 响应后状态判定）。无条件条目（cond=None）照常即授。
        pend_kw: list[tuple[str, dict]] = []
        pend_im: list[tuple[bool, dict, str]] = []
        for kw, cond in grant_keywords:
            if cond is not None:
                pend_kw.append((kw, cond))
                continue
            cls = self._grant_keyword(attacker, kw)
            grants.append((atk_ref, kw, cls))
        for nested, cond, kind in immunities:
            if cond is not None:
                pend_im.append((nested, cond, kind))
                continue
            attacker.immunities.append({"kind": kind, "battle": bid, "nested": nested})
        if pend_kw or pend_im:
            self._battle_cond_pending[bid] = (pend_kw, pend_im)
        if convert:
            self._battle_convert[bid] = atk_ref  # 毒蚀：伤害→破甲转化（伤害管线读取，参与者=鸩）
        if counter_piercing:
            self._battle_counter_piercing.add(bid)  # 反击贯通（反击事件生成/贯通修正读取）
        for block in temp_grants:
            self._register_temp_grant(TempGrant(
                block=block, controller=atk_ref.player, holder=atk_ref, card=card,
                battle=bid,
                # 缺省 1=一次；None=不限次数，仍随战斗终止清除
                uses=block.uses,
                seq=self.state.next_ability_seq()))
        refresh_attacker = bool(card_power or attacker.combat_power or attacker.attack_buffs)
        try:
            completed = self._battle_flow(atk_ref, attacker, move=move, target=target,
                                          origin=origin, ignore_veil=ignore_veil,
                                          remove_keywords=remove_keywords, card=card,
                                          after_target_steps=after_target_steps)
        finally:
            # 终止点（rules.md 第四章战斗步骤）：移除本战斗授予的关键字实例与免疫条目
            for ref, kw, cls in grants:
                st = self.state.players[ref.player].shikigami[ref.shikigami]
                self._remove_keyword(st, kw, cls)
            self._battle_grants.pop(bid, None)
            self._battle_cond_pending.pop(bid, None)  # 条件授予/免疫延后挂账随战斗终止清理
            # 战斗牌与 buff_power scope="battle" 的临时力量增减核销（直到本次战斗后）
            for ref, pw in self._battle_temp_power.pop(bid, []):
                st = self.state.players[ref.player].shikigami[ref.shikigami]
                st.temp_power -= pw
            for pl in self.state.players:
                for st in pl.shikigami:
                    st.stat_mods[:] = [entry for entry in st.stat_mods
                                       if entry.get("scope") != "battle"]
                    st.immunities[:] = [e for e in st.immunities if e.get("battle") != bid]
            # 移除本战斗绑定的临时触发（已触发完的已随 uses 归零移除）
            for grant in self.state.temp_grants:
                if grant.battle == bid:
                    self._remove_payload_trigger(grant, kind="temp")
            self.state.temp_grants[:] = [g for g in self.state.temp_grants if g.battle != bid]
            self._battle_convert.pop(bid, None)  # 毒蚀转化标记随战斗结束清除
            self._battle_counter_piercing.discard(bid)  # 反击贯通标记随战斗结束清除
            self._battle_strikes.pop(bid, None)  # 多段攻击登记随战斗结束清除
            self._battle_echo.pop(bid, None)  # 战斗终止时未回赋的蚀刃毒羽登记一并丢弃
            self._battle_retarget.pop(bid, None)  # 交战目标改换登记随战斗终止清理
            # 反制挂账随战斗终止清除该攻击者的残留条目（罗城门：未击杀即过期）
            self._counter_watches[:] = [w for w in self._counter_watches
                                        if w["attacker"] != atk_ref]
            defeated_during = atk_ref in self._battle_defeated.get(bid, [])
            self._battle_defeated.pop(bid, None)
            self._battle_stack.pop()
            self._settle("—— 战斗结束 ——")
            # 攻击者"直到攻击后"的临时强化在此结束；keep_attack_buffs（残心）跳过核销
            if attacker.attack_buffs and not self._has_keyword(attacker, "keep_attack_buffs"):
                for entry in attacker.attack_buffs:
                    attacker.temp_power -= entry.get("power", 0)
                    for kw, cls in entry.get("keywords", []):
                        self._remove_keyword(attacker, kw, cls)
                attacker.attack_buffs.clear()
        # 战斗结束后：先结算战斗中积累的延时能力（气绝后等——追加攻击登记在其中），
        # 再依次结算本战斗登记的追加攻击（战斗绑定的力量/关键字/临时触发已在上方
        # 终止点核销，追加战斗不享受原战斗牌加成——答复(7)）
        attacker.combat_power = 0  # 本次战斗战力于战斗结束时清除（追加攻击不继承）
        ended = self.state.pending_end or self.state.winner is not None
        if refresh_attacker and not ended:
            self._visual_stat(atk_ref)
        if completed and not ended and bid not in self._battle_after_assault_pending:
            # 战斗结束后（裁决(10)，麓鸣·轰/影杀延时打击层）：战斗被取消或过早终止
            # （攻击者气绝/鸦羽疾走/攻击替换）则 _battle_flow 返回 falsy，不发事件；
            # 事件入延时队列，随即被下方 _drain_queue 冲刷（此时 attack_buffs 已核销，
            # 延时发起的打击不继承本次攻击增益——裁决(2) 影杀次序）
            self.emit("on_battle_end", attacker=atk_ref, battle=bid)
        self._drain_queue()
        if (not self.state.pending_end and self.state.winner is None
                and reuse_on_defeat is not None and defeated_during):
            actions.ACTIONS["reuse_card"](
                self, ExecContext(controller=atk_ref.player, source=atk_ref,
                                  card=reuse_on_defeat), targets=[])
        # scope="battle" 延迟能力过期（麓鸣·轰"本次攻击后"，裁决(10)）：本次战斗
        # 结束（含被取消/过早终止——completed 为假、未发 on_battle_end）即清除该
        # 攻击者名下的残留条目，不带到其后的战斗
        for pl in self.state.players:
            for st_ in pl.shikigami:
                for entry in st_.delayed:
                    if (entry.get("scope") == "battle"
                            and entry.get("watch") == [atk_ref.player, atk_ref.shikigami]):
                        self._remove_payload_trigger(entry, kind="delayed")
                st_.delayed[:] = [e for e in st_.delayed
                                  if not (e.get("scope") == "battle"
                                          and e.get("watch") == [atk_ref.player,
                                                                 atk_ref.shikigami])]
        if bid not in self._battle_after_assault_pending:
            self._resolve_followup_attacks(bid)
        return not defeated_during

    def _resolve_followup_attacks(self, bid: int) -> None:
        """战斗结束后的追加攻击（地狱之手类）：对生命最低的敌方式神（平手随机）发起
        有目标的战斗；无合法目标（含全持帷幕）时改为无目标战斗。"""
        for entry in self._battle_followups.pop(bid, []):
            if self.state.winner is not None or self.state.pending_end:
                return
            if not isinstance(entry, Ref):
                if entry[0] == "pending":
                    self._resolve_pending(entry[1])
                    self._drain_queue()
                    continue
                _, pi, card_id, card = entry
                actions.ACTIONS["auto_use_deck_top"](
                    self, ExecContext(controller=pi, card=card,
                                      event={"name": "battle_followup"}),
                    targets=[], card_id=card_id)
                self._drain_queue()
                continue
            ref = entry
            st = self.state.players[ref.player].shikigami[ref.shikigami]
            if not st.in_play:
                continue
            def_pi = 1 - ref.player
            d = self.state.players[def_pi]
            pool = [Ref(player=def_pi, shikigami=i)
                    for i, s in enumerate(d.shikigami)
                    if s.in_play and not s.dying
                    and not targets.is_veiled(self, Ref(player=def_pi, shikigami=i), ref.player)]
            target = None
            if pool:
                lo = min(d.shikigami[r.shikigami].health for r in pool)
                target = self.rng.choice(
                    [r for r in pool if d.shikigami[r.shikigami].health == lo])
                self._log(f"追加攻击以 {self.db.shikigami[d.shikigami[target.shikigami].id].name} 为目标")
            self._log(f"{self.db.shikigami[st.id].name} 发起了战斗结束后的追加攻击")
            self._resolve_combat(ref, st, target=target, origin="effect")

    def _battle_flow(self, atk_ref: Ref, attacker: ShikigamiState, *, move: bool,
                     target: Ref | None = None, origin: str = "effect",
                     ignore_veil: bool = False,
                     remove_keywords: tuple[str, ...] = (),
                     card: CardInstance | None = None,
                     after_target_steps: tuple[Step, ...] = ()) -> bool:
        """战斗步骤：战斗准备前 → 战斗准备（移动/确定目标）→（被）攻击时 → 先攻阶段 → 交战阶段 → 战斗后。

        返回值：完整走完"战斗后"时机且攻击未被替换（烬染不夜）则 True——裁决(10)
        "战斗结束后"（on_battle_end，麓鸣·轰层）仅在战斗正常完成时发出；中途取消/
        过早终止（攻击者气绝/鸦羽疾走/先攻阶段终止等）返回 None（ falsy ），不发事件。

        target = 有目标的战斗的战斗目标（追猎）；origin 区分发起方式——目标在发起战斗前
        获得帷幕（或已不可指定）时：有目标的出击不发起战斗，其余改为无目标战斗
        （帷幕定义见 docs/rules.md）；ignore_veil=True（灵咒效果发起的战斗，定案(4)）
        跳过帷幕再校验（气绝/离场校验照常）。确定目标（战斗准备步骤）：有目标用目标；无目标且
        攻击者持直击（确定目标前1）则被攻击者改为敌方牌手；否则敌方战斗区式神。
        先攻阶段击杀被攻击者（定案(6)）：攻击者有贯通则被攻击者改为对方牌手，否则
        终止本次战斗流程（后续时机不结算）——连击无贯通同样终止；被攻击者在求值点
        已复活则战斗继续（连击第二段打回原目标）。
        锚点（未实现）：战斗结界中的嵌套战斗。
        """
        p = self.state.players[atk_ref.player]
        def_pi = 1 - atk_ref.player
        d = self.state.players[def_pi]
        vic_idx = None
        defender = None
        attack_victim = None
        attack_target = None

        def _set_defender() -> None:
            nonlocal defender
            defender = d.shikigami[vic_idx] if vic_idx is not None else None

        def _set_attack_target() -> None:
            nonlocal attack_target
            attack_target = (self.state.players[attack_victim.player].shikigami[
                attack_victim.shikigami]
                if attack_victim is not None and attack_victim.shikigami is not None else None)

        def _participants_intact() -> bool:
            """变形后新实体不继承交战方；显式改换目标时先刷新 defender 快照。"""
            if p.shikigami[atk_ref.shikigami] is not attacker:
                self._log("攻击方在战斗中变形，战斗中止")
                return False
            if vic_idx is not None and d.shikigami[vic_idx] is not defender:
                self._log("被攻击方在战斗中变形，战斗中止")
                return False
            if attack_target is not None and self.state.players[
                    attack_victim.player].shikigami[attack_victim.shikigami] is not attack_target:
                self._log("最终攻击目标在战斗中变形，战斗中止")
                return False
            return True

        # ---- 发起战斗前：有目标的战斗目标再校验（帷幕/气绝/离场）----
        if target is not None:
            # 飘零之舞（assault_any_target）：出击目标可为任意一方的角色（含己方式神/
            # 牌手）——目标按其实际所属侧查座次，防守方随之改为目标所属侧。
            # 气绝目标（樱花妖门控选出，定案(2)）放行：defeated 未离场即合法，
            # 交战伤害/治疗走气绝转化通道
            tp = self.state.players[target.player]
            ts = (tp.shikigami[target.shikigami]
                  if target.shikigami is not None
                  and 0 <= target.shikigami < len(tp.shikigami) else None)
            defeated_ok = (ts is not None and ts.defeated and not ts.despawned
                           and self._has_keyword(attacker, "assault_any_target"))
            if target.shikigami is not None and (
                    ts is None or ts.dying
                    or (not ts.in_play and not defeated_ok)
                    or (not ignore_veil
                        and targets.is_veiled(self, target, atk_ref.player))):
                if origin == "assault":
                    self._log("战斗目标已不能成为攻击目标，不发起本次战斗")
                    return
                self._log("战斗目标已不能成为攻击目标，本次战斗改为无目标战斗")
                target = None
            else:
                def_pi = target.player  # 有目标战斗的防守方 = 目标所属侧
                d = tp
        remote = self._has_keyword(attacker, "remote")
        piercing = self._has_keyword(attacker, "piercing")
        combo = self._has_keyword(attacker, "combo")
        initiative = self._has_keyword(attacker, "initiative")
        # ---- 战斗准备前（穿刺已移至伤害事件"造成伤害前"批次）----
        self._drain_queue()
        # ---- 战斗准备前（英雄无畏持续眩晕解除挂点：攻击者作为事件主体）----
        self.emit("on_before_battle_prep", attacker=atk_ref, origin=origin,
                  battle=self._battle_stack[-1])
        self._drain_queue()
        if not _participants_intact():
            return
        if attacker.despawned or (attacker.defeated and not self._defeated_actionable(attacker)):
            self._log("攻击方在战斗准备前气绝/离场，战斗中止")
            return
        # ---- 战斗准备：移动攻击者（具有远程则不移动）；攻击者气绝则终止 ----
        if move and not remote and p.combat_index != atk_ref.shikigami:
            self._enter_combat(p, atk_ref.shikigami)
        if not _participants_intact():
            return
        if attacker.despawned or (attacker.defeated and not self._defeated_actionable(attacker)):
            self._log("攻击方在战斗准备阶段气绝/离场，战斗中止")
            return
        # ---- 确定被攻击者：战斗目标 / 直击改牌手（确定目标前1）/ 敌方战斗区式神 ----
        if target is not None:
            vic_idx = target.shikigami
        elif self._has_keyword(attacker, "direct") and "direct" not in remove_keywords:
            vic_idx = None  # 直击：无目标的战斗被攻击者改为敌方牌手（追猎已选目标则覆盖直击）
            self._log(f"{self.db.shikigami[attacker.id].name} 的【直击】生效，被攻击者改为对方牌手")
        else:
            vic_idx = d.combat_index
            if vic_idx is not None and getattr(
                    self.db.shikigami[d.shikigami[vic_idx].id], "cannot_block", False):
                vic_idx = None
        _set_defender()
        # ---- （被）攻击时（即时时机）----
        cancel_marker = {"cancelled": False}  # 取消本次攻击旗标（cancel_attack 响应置位）
        replace_marker = {"active": False}    # 攻击替换旗标（attack_replace 能力置位）
        victim_override = {"ref": None}       # 被攻击目标改写（通用扩展标记）
        self.emit("on_before_assault", attacker=atk_ref,
                  victim=Ref(player=def_pi, shikigami=vic_idx), origin=origin,
                  battle=self._battle_stack[-1], cancel=cancel_marker,
                  attack_replace=replace_marker, victim_override=victim_override)
        self._drain_queue()
        if not _participants_intact():
            return
        override = victim_override["ref"]
        if isinstance(override, Ref):
            target = override
            def_pi = override.player
            d = self.state.players[def_pi]
            vic_idx = override.shikigami
            _set_defender()
            self._log("本次战斗的被攻击目标已改写")
        if attacker.despawned or (attacker.defeated and not self._defeated_actionable(attacker)):
            self._log("攻击方在伤害结算前气绝/离场，战斗中止")
            return
        if cancel_marker["cancelled"]:
            return  # 攻击被取消（鸦羽疾走）：战斗终止，已付出击次数/鬼火不退
        # （被）攻击时结算后敌方战斗区可能已变：无目标的战斗被攻击者随之变更
        # （rules.md「被攻击者随敌方战斗区式神改变而变更」）；有目标/直击者不变
        if (target is None
                and (not self._has_keyword(attacker, "direct") or "direct" in remove_keywords)):
            vic_idx = d.combat_index
            if vic_idx is not None and getattr(
                    self.db.shikigami[d.shikigami[vic_idx].id], "cannot_block", False):
                vic_idx = None
            _set_defender()
        # 交战目标改换：默认排除原交战目标；乱流可选择让原目标留在随机池。
        # 攻击者的最终目标只解析一次，既供延迟条件求值，也供全部攻击段复用。
        retargets = self._battle_retarget.get(self._battle_stack[-1], [])

        def _retarget(src_ref: Ref, original: Ref) -> Ref | None:
            victim = original
            for ref, include, immediate, saved in retargets:
                if ref != src_ref:
                    continue
                if immediate:
                    victim = saved
                    continue
                pool = [r for r in targets.pool_refs(self, "enemy_character", src_ref.player)
                        if include or r != original]
                victim = self.rng.choice(pool) if pool else None
            return victim

        attack_retargeted = any(r == atk_ref for r, _include, _immediate, _saved in retargets)
        attack_victim = Ref(player=def_pi, shikigami=vic_idx)
        if attack_retargeted:
            attack_victim = _retarget(atk_ref, attack_victim)
        _set_attack_target()
        # 战斗牌条件授予/免疫在最终改换目标确定后求值；条件事件提供 attacker/defender。
        bid0 = self._battle_stack[-1]
        pend = self._battle_cond_pending.get(bid0)
        if pend:
            def_event = {"attacker": atk_ref, "defender": attack_victim}
            for kw, cond in pend[0]:
                if self._match(cond, def_event, atk_ref.player, holder=atk_ref):
                    cls = self._grant_keyword(attacker, kw)
                    self._battle_grants[bid0].append((atk_ref, kw, cls))
            for nested, cond, kind in pend[1]:
                if self._match(cond, def_event, atk_ref.player, holder=atk_ref):
                    attacker.immunities.append({"kind": kind, "battle": bid0,
                                                "nested": nested})
            self._battle_cond_pending.pop(bid0, None)
        if after_target_steps:
            after_ctx = ExecContext(
                controller=atk_ref.player, source=atk_ref, card=card,
                chosen=[attack_victim] if attack_victim is not None else [],
                chosen_ignore_veil=True, memo={},
                event={"attacker": atk_ref, "defender": attack_victim})
            for step in after_target_steps:
                self._run_step(step, after_ctx)
        if not _participants_intact():
            return
        # 重读攻击方战斗关键字快照与动态身材缓存（使用点读取）："攻击时获得[先攻]"类
        # （火吻之蛇，on_before_assault 监听授予）才能赶上本场战斗的先攻判定
        piercing = self._has_keyword(attacker, "piercing")
        combo = self._has_keyword(attacker, "combo")
        initiative = self._has_keyword(attacker, "initiative")
        self._refresh_stat_auras()

        def attack_event() -> _DamageEvent | None:
            victim = (attack_victim if attack_retargeted
                      else Ref(player=def_pi, shikigami=vic_idx))
            if victim is None:
                self._log("交战目标改换：无另一个敌方角色，攻击落空")
                return None
            self._quest_tick(atk_ref.player, "attack")  # 委托账本：攻击次数（每段计 1）
            amount = (attacker.health
                      if self._has_keyword(attacker, "combat_base_health")
                      else max(0, attacker.eff_power))  # 神木庇佑：以自身生命造成战斗伤害
            if (victim.player == atk_ref.player
                    and self._has_keyword(attacker, "friendly_combat_heal")):
                # 飘零之舞：攻击己方角色改为使其恢复等量于伤害的生命（不造成战斗伤害；
                # 攻击己方角色无反击——下方反击生成处按防守侧排除）
                vs0 = (self.state.players[victim.player].shikigami[victim.shikigami]
                       if victim.shikigami is not None else None)
                if vs0 is not None and vs0.defeated:
                    # 气绝己方目标（樱花妖门控选出）：heal_defeated_countdown 在场
                    # （攻击者即樱花妖）→ 恢复转化为气绝倒计时 -1（≤0 立即复活）；
                    # 无授权（结算时能力离场，答复(3)）则落空
                    if (not vs0.despawned and vs0.level >= 1
                            and self._has_keyword(attacker, "heal_defeated_countdown")):
                        vs0.revive_countdown -= 1
                        self._visual_countdown(victim, revive_pending=vs0.revive_countdown <= 0)
                        self._settle(f"【倒计时】{self.db.shikigami[vs0.id].name} "
                                     f"气绝倒计时 -1（现 {vs0.revive_countdown}，恢复转化）")
                        if vs0.revive_countdown <= 0:
                            self._revive(self.state.players[victim.player],
                                         victim.player, victim.shikigami,
                                         source=atk_ref, reason="effect")
                    return None
                self.heal(victim, amount, atk_ref, reason="攻击己方转化")
                return None
            return _DamageEvent(source=atk_ref, victim=victim,
                                amount=amount, kind="combat", piercing=piercing)

        def _advance_retargeted_victim() -> None:
            nonlocal attack_victim, attack_target
            if not (attack_retargeted and piercing) or attack_victim is None \
                    or attack_victim.shikigami is None:
                return
            victim_state = self.state.players[attack_victim.player].shikigami[
                attack_victim.shikigami]
            if victim_state.defeated:
                attack_victim = Ref(player=attack_victim.player)
                attack_target = None  # 贯通已改打牌手，不再检查旧式神目标

        def counter_event() -> _DamageEvent | None:
            vs = d.shikigami[vic_idx]
            if vs.defeated:
                return None  # 气绝的被攻击者不反击（飘零之舞攻击气绝目标，定案(2)）
            # 反击贯通例外（rules.md 第五章步骤3）：本战斗登记了 counter_piercing 时反击伤害具有贯通
            cp = any(b in self._battle_counter_piercing for b in self._battle_stack)
            src_ref = Ref(player=def_pi, shikigami=vic_idx)
            victim = atk_ref
            if any(r == src_ref for r, _include, _immediate, _saved in retargets):
                victim = _retarget(src_ref, atk_ref)
                if victim is None:
                    self._log("交战目标改换：无另一个敌方角色，攻击落空")
                    return None
            amount = (vs.health
                      if self._has_keyword(vs, "combat_base_health")
                      else max(0, vs.eff_power))  # 神木庇佑：反击同为战斗伤害
            return _DamageEvent(source=src_ref, victim=victim,
                                amount=amount, kind="combat", is_counter=True,
                                piercing=cp)

        if replace_marker["active"]:
            # 攻击替换（烬染不夜）：改为对两个随机敌方角色造成等同于自身当前攻击的
            # 效果伤害（无先攻/交战阶段、不受反击；on_after_assault 照常发出）
            x = max(0, attacker.eff_power)
            pool = targets.pool_refs(self, "enemy_character", atk_ref.player)
            for r in self.rng.sample(pool, min(2, len(pool))):
                if r.shikigami is None:
                    self.deal_to_player(r.player, x, atk_ref)
                else:
                    self.deal_to_shikigami(r, x, atk_ref)
        else:
            # ---- 先攻阶段：拥有连击/先攻的角色对对方造成战斗伤害，按（反击，攻击）并行 ----
            atk_first = combo or initiative
            def_first = vic_idx is not None and def_pi != atk_ref.player and (
                self._has_keyword(d.shikigami[vic_idx], "combo")
                or self._has_keyword(d.shikigami[vic_idx], "initiative"))
            if atk_first or def_first:
                events: list[_DamageEvent] = []
                if def_first and not remote:
                    ev = counter_event()
                    if ev is not None:
                        events.append(ev)
                if atk_first:
                    ev = attack_event()
                    if ev is not None:
                        events.append(ev)
                self._run_damage_queue(events)
                if self.state.pending_end:
                    return
                if not _participants_intact():
                    return
                # 显式改换的最终目标气绝：贯通同步推进为其牌手，不重新随机。
                _advance_retargeted_victim()
                # 被攻击者气绝：贯通改为对方牌手；先攻（非连击）无贯通终止。
                # 连击仍执行第二段并以原角色为目标，气绝拦截/倒计时转化照常。
                if vic_idx is not None and d.shikigami[vic_idx].defeated:
                    if piercing:
                        vic_idx = None
                    elif not combo:
                        self._log("被攻击方气绝，战斗终止")
                        self._clear_enraged_after_attack(attacker)
                        return
                if attacker.despawned or (attacker.defeated and not self._defeated_actionable(attacker)):
                    self._log("攻击方在先攻阶段气绝/离场，战斗终止")
                    return
            # ---- 交战阶段：具有先攻（非连击）的角色不再造成战斗伤害；远程不受反击 ----
            events = []
            if (vic_idx is not None and not remote
                    and def_pi != atk_ref.player):  # 攻击己方角色（飘零之舞）：无反击
                vs = d.shikigami[vic_idx]
                def_init_only = (self._has_keyword(vs, "initiative")
                                 and not self._has_keyword(vs, "combo"))
                if not def_init_only:
                    ev = counter_event()
                    if ev is not None:
                        events.append(ev)
            if not (initiative and not combo):
                ev = attack_event()
                if ev is not None:
                    events.append(ev)
            if events:
                self._run_damage_queue(events)
            if self.state.pending_end or self.state.winner is not None:
                return
            if not _participants_intact():
                return
            # 多段攻击（二帚流 multi_strike）：交战阶段后追加 strikes-1 段攻击——反击
            # 只一段（与首段攻击并行），后续段依次单独结算；被攻击者气绝按贯通规则
            # 改为对方牌手，无贯通/攻击者气绝则后续段终止
            strike_n = self._battle_strikes.get(self._battle_stack[-1], 1)
            for _ in range(strike_n - 1):
                if self.state.pending_end:
                    return
                if attacker.despawned or (attacker.defeated and not self._defeated_actionable(attacker)):
                    break
                _advance_retargeted_victim()
                if vic_idx is not None and d.shikigami[vic_idx].defeated:
                    if piercing:
                        vic_idx = None
                    else:
                        break
                ev = attack_event()
                if ev is None:
                    break
                self._run_damage_queue([ev])
                if not _participants_intact():
                    return
        # ---- 战斗后：先结算伤害等积累的延时能力；交互未完成时攻击后/战斗结束等待续跑 ----
        bid = self._battle_stack[-1]
        completed = not replace_marker["active"]
        self._battle_pre_after_assault = bid
        try:
            self._drain_queue()
        finally:
            self._battle_pre_after_assault = None
        if self.state.pending_end or self.state.winner is not None:
            return completed
        if self.state.pending_choice is not None:
            self._battle_after_assault_pending.add(bid)
            self._append_suspended_after(
                lambda: self._finish_interrupted_assault(atk_ref, bid, completed))
            return completed
        self.emit("on_after_assault", attacker=atk_ref, battle=bid)
        self._clear_enraged_after_attack(attacker)  # 激怒在攻击后清除全部实例
        # ---- 战斗结束后：蚀刃毒羽"攻击时"登记的一次性破甲回赋（维护者答复(2)）----
        for echo_ref, echo_amount, echo_src in self._battle_echo.pop(self._battle_stack[-1], []):
            self._change_shield(echo_ref, echo_amount, "蚀刃毒羽", kind="fragile",
                                source=echo_src)
        # 攻击替换（烬染不夜）视为本次攻击未正常完成：不发 on_battle_end（裁决(10)）
        return completed

    def _clear_enraged_after_attack(self, attacker: ShikigamiState) -> None:
        self._remove_keyword_all(attacker, "enraged")

    def _finish_interrupted_assault(self, atk_ref: Ref, bid: int, completed: bool) -> None:
        """伤害后交互作答完成：按序补发攻击后与战斗结束，再结算追加战斗。"""
        if self.state.pending_end or self.state.winner is not None:
            return
        attacker = self.state.players[atk_ref.player].shikigami[atk_ref.shikigami]
        self.emit("on_after_assault", attacker=atk_ref, battle=bid)
        self._clear_enraged_after_attack(attacker)  # 激怒在攻击后清除全部实例
        self._battle_after_assault_pending.discard(bid)
        if completed:
            self.emit("on_battle_end", attacker=atk_ref, battle=bid)
        self._drain_queue()
        self._resolve_followup_attacks(bid)

    def _invocation_assault_entry(self, pi: int) -> tuple[str, Ref, dict] | None:
        p = self.state.players[pi]
        if p.assaults_left > 0:
            return None
        for si, holder in enumerate(p.shikigami):
            if not holder.in_play or holder.form is None:
                continue
            for tag in self.db.cards[holder.form.id].tags:
                if not tag.startswith("assault_invocation:"):
                    continue
                name = tag.split(":", 1)[1]
                entry = next((e for e in holder.invocations if e["name"] == name), None)
                if entry is not None:
                    return name, Ref(player=pi, shikigami=si), entry
        return None

    def invocation_assault_option(self, pi: int) -> str | None:
        found = self._invocation_assault_entry(pi)
        return found[0] if found is not None else None

    def _enraged_can_assault(self, pi: int, index: int) -> bool:
        p = self.state.players[pi]
        s = p.shikigami[index]
        if not s.in_play or s.stuns or p.is_stunned \
                or getattr(self.db.shikigami[s.id], "no_attack", False):
            return False
        if p.combat_index != index and not self._has_keyword(s, "remote") \
                and self._combat_zone_locked(pi):
            return False
        if self._invocation_assault_entry(pi) is not None:
            return True
        ea = p.ext.get("energy_assault")
        if p.assaults_left < 1 and not (
                ea and ea.get("holder") == [pi, index]
                and self._can_pay_energy(p, index, int(ea.get("cost", 3)))):
            return False
        if self._has_haste(s):
            return True
        return p.orb >= (2 if self._has_keyword(s, "extra_orb_cost") else 1)

    def assault_error(self, pi: int, index: int, *, check_orb: bool = True,
                      use_invocation: str | None = None) -> str | None:
        """返回出击合法性错误；不检查阶段与目标，不变更状态。"""
        p = self.state.players[pi]
        if not 0 <= index < len(p.shikigami):
            return "式神序号无效"
        s = p.shikigami[index]
        if s.despawned or (s.defeated and not self._defeated_actionable(s)):
            return f"{self.db.shikigami[s.id].name} 无法行动（气绝/已离场）"
        if not s.in_play and not self._defeated_actionable(s):
            return f"{self.db.shikigami[s.id].name} 未在场（0 级），不能出击"
        if getattr(self.db.shikigami[s.id], "no_attack", False):
            return f"{self.db.shikigami[s.id].name} 不能发动攻击"
        if p.is_stunned:
            return "牌手眩晕中，己方所有式神不能出击"
        if s.stuns:
            return f"{self.db.shikigami[s.id].name} 眩晕中，不能出击"
        invocation_assault = self._invocation_assault_entry(pi)
        if use_invocation is not None and (
                invocation_assault is None or invocation_assault[0] != use_invocation):
            return "没有可用于额外出击的对应灵咒"
        # 能量出击（energy_assault 旗标，不知火类）：无出击次数且无鬼火时可耗能量出击
        ea = p.ext.get("energy_assault")
        energy_assault = bool(
            ea and p.assaults_left < 1 and p.orb < 1 and invocation_assault is None
            and ea.get("holder") == [pi, index]
            and self._can_pay_energy(p, index, int(ea.get("cost", 3))))
        if p.assaults_left < 1 and not energy_assault and invocation_assault is None:
            return "本回合已没有出击次数"
        # 激怒：仅当另一激怒者当前确实能常规出击时才限制其他式神。
        if not self._has_keyword(s, "enraged") and any(
                self._has_keyword(o, "enraged") and self._enraged_can_assault(pi, j)
                for j, o in enumerate(p.shikigami) if j != index):
            return "激怒：被激怒的式神可以出击时，其他式神不能出击"
        # 尘缚之阵锁定：准备区式神不能发起不具有远程的战斗
        if (p.combat_index != index and not self._has_keyword(s, "remote")
                and self._combat_zone_locked(pi)):
            return "尘缚之阵：准备区式神不能发起不具有远程的战斗"
        if (check_orb and not energy_assault and invocation_assault is None
                and not self._has_haste(s)):
            need = 2 if self._has_keyword(s, "extra_orb_cost") else 1
            if p.orb < need:
                return f"出击需要 {need} 点鬼火（现有 {p.orb}）"
        return None

    def _cmd_assault(self, cmd: dict) -> None:
        """出击指令：耗 1 鬼火 + 消耗出击次数，将攻击者移入战斗区并发起战斗。

        流程：合法性检查 → 支付费用 → 移入战斗区 → 发出 on_before_assault（即时时机）
        → 结算该时机触发的 insert 效果 → 若攻击者仍存活则造成战斗伤害。
        战斗伤害按（反击，攻击）顺序生成事件：先处理攻击者受到的反击伤害，
        再处理被攻击者受到的攻击伤害；气绝判定与伤害事件同序。
        """
        p = self.current
        i = cmd.get("index")
        s = self._own_shikigami(p, i)
        requested_invocation = cmd.get("use_invocation")
        error = self.assault_error(self.state.active, i, check_orb=False,
                                   use_invocation=requested_invocation)
        if error is not None:
            raise IllegalAction(error)
        invocation_assault = self._invocation_assault_entry(self.state.active)
        if requested_invocation is not None and invocation_assault is None:
            raise IllegalAction("没有可用于额外出击的对应灵咒")
        ea = p.ext.get("energy_assault")
        energy_assault = bool(
            ea and p.assaults_left < 1 and p.orb < 1 and invocation_assault is None
            and ea.get("holder") == [self.state.active, i]
            and self._can_pay_energy(p, i, int(ea.get("cost", 3))))
        # 追猎：持追猎的式神主动出击可任选一名合法敌方式神为战斗目标（不选 = 无目标战斗，
        # 被攻击者按敌方战斗区/直击决定；无追猎不能选择出击目标）
        target: Ref | None = None
        want = cmd.get("target")
        if want is None and self._has_keyword(s, "assault_any_target"):
            raise IllegalAction("攻击任一其他角色为强制效果，必须选择出击目标")
        if want is not None:
            want = want if isinstance(want, Ref) else Ref(**want)
            if self._has_keyword(s, "assault_any_target"):
                # 飘零之舞"出击时可以指定攻击任何其他角色"：任意一方的在场式神或
                # 牌手，仅排除攻击者本人；兼具追猎时另排除敌方牌手。
                # 帷幕对敌方式神照常（targeted=True）；气绝式神入池按樱花妖门控（定案(2)：己方气绝需 heal_defeated_countdown
                # 在场、敌方气绝需 damage_defeated_countdown 在场）
                pool = targets.pool_refs(self, "any_character", self.state.active,
                                         targeted=True)
                pool += targets.gated_defeated_refs(self, "any_character",
                                                    self.state.active)
                if self._has_keyword(s, "hunt"):
                    pool = [r for r in pool if r.player == self.state.active
                            or r.shikigami is not None]
                if (want == Ref(player=self.state.active, shikigami=i)
                        or want not in pool):
                    raise IllegalAction("出击目标须为攻击者以外的任一角色")
            elif not self._has_keyword(s, "hunt"):
                raise IllegalAction("没有追猎的式神出击不能选择目标")
            elif (want.player != 1 - self.state.active or want.shikigami is None
                    or want not in targets.pool_refs(
                        self, "enemy_shikigami", self.state.active, targeted=True)):
                raise IllegalAction("追猎出击须以一名合法敌方式神为目标")
            target = want
        if invocation_assault is not None:
            inv_name, holder_ref, entry = invocation_assault
            holder = self.state.players[holder_ref.player].shikigami[holder_ref.shikigami]
            self._remove_invocation(holder, entry, reason="额外出击", ref=holder_ref)
            self._log(f"{self.db.shikigami[s.id].name} 移除【{inv_name}】进行额外出击")
        elif energy_assault:
            self._spend_energy(p, i, int(ea.get("cost", 3)))
            self._log(f"{self.db.shikigami[s.id].name} 消耗 {int(ea.get('cost', 3))} 点能量出击")
        # 迅捷：出击事件的鬼火消耗处不消耗鬼火，随后失去一个一次性迅捷（永久迅捷不移除）
        elif self._has_haste(s):
            if "haste" in s.one_shot_keywords:
                self._consume_one_shot_keyword(s, "haste")
            self._log(f"{self.db.shikigami[s.id].name} 的【迅捷】生效，本次出击不消耗鬼火")
        else:
            # 跳跳妹妹基础能力（先天伪关键字 extra_orb_cost）：出击额外消耗 1 点鬼火；
            # [迅捷]出击完全不耗（含额外的 1 火，定案(11)）
            need = 2 if self._has_keyword(s, "extra_orb_cost") else 1
            if p.orb < need:
                raise IllegalAction(f"出击需要 {need} 点鬼火（现有 {p.orb}）")
            self._pay_orb(p, self.state.active, need, reason="出击")
        if not energy_assault and invocation_assault is None:
            p.assaults_left -= 1
        atk_ref = Ref(player=self.state.active, shikigami=i)
        self._quest_tick(self.state.active, "assault")  # 委托账本：出击两次类
        self._consume_assault_boosts(p, atk_ref, s)
        rep_inv = self._replace_action_invocation(s)
        if rep_inv is not None:
            # 跳跳哥哥"出击时改为结附'迟钝'"：完全替换动作——不发起攻击/不进战斗
            # 流程（鬼火/瞬发/出击次数照常消耗，上方已结算），改为对自身结附灵咒
            self._log(f"{self.db.shikigami[s.id].name} 的出击改为结附灵咒【{rep_inv}】")
            self._settle(f"【替换】{self.db.shikigami[s.id].name} 出击改为结附"
                         f"灵咒【{rep_inv}】")
            self.attach_invocation(rep_inv, player=self.state.active,
                                   source=atk_ref, target=atk_ref)
            return
        self._log(f"{p.name} 令 {self.db.shikigami[s.id].name} 出击")
        self.state.timeline.append({"k": "v", "v": "assault",
                                    "p": self.state.active, "s": i})
        self._resolve_combat(atk_ref, s, target=target, origin="assault")

    def _consume_assault_boosts(self, p: PlayerState, atk_ref: Ref, s: ShikigamiState) -> None:
        """出击时消耗全部出击加成/鼓舞（rules.md 出击流程 4.2-4.3）：
        力量直到本次出击的战斗后（attack_buffs 挂账核销）、护甲获得后保留；战斗牌不消耗。"""
        if not p.assault_boosts:
            # 普通出击即使没有加成，也须在消耗出击次数后立即刷新牌手组件。
            self._visual_stat(Ref(player=atk_ref.player))
            return
        power = sum(b.get("power", 0) for b in p.assault_boosts)
        shield = sum(b.get("shield", 0) for b in p.assault_boosts)
        # 鼓舞随机关键字（惊鸿之舞 basic_boost keyword_random）：玩家级槽位
        # ext["boost_keyword"]——本次攻击临时授予攻击者，经 attack_buffs 随该次战斗
        # 结束移除；加成不被消耗时（离殇之舞 no_consume）槽位同样保留、下次出击再授予
        bkw = p.ext.get("boost_keyword")
        if power or bkw:
            source_names = list(dict.fromkeys(
                b["source_name"] for b in p.assault_boosts if b.get("source_name")))
            source_texts = list(dict.fromkeys(
                b["text"] for b in p.assault_boosts if b.get("text")))
            entry: dict = {"power": power, "keywords": [],
                           "source_name": "、".join(source_names) or "出击加成",
                           "text": "\n".join(source_texts) or "（无来源文本）"}
            if power:
                s.temp_power += power
                self._record_max_power(s)
            if bkw:
                cls = self._grant_keyword(s, bkw)
                entry["keywords"].append((bkw, cls))
            s.attack_buffs.append(entry)
        if shield:
            self._change_shield(atk_ref, shield, "basic_boost")
        elif power:
            self._visual_stat(atk_ref)
        suffix = f"，关键字 {bkw}" if bkw else ""
        self._log(f"{self.db.shikigami[s.id].name} 获得出击加成（+{power}力量/+{shield}护甲{suffix}）")
        # 不消耗鼓舞（boost_no_consume 旗标，觉醒·不知火类）：出击加成保留，下次出击仍生效
        if not any(f.get("kind") == "no_consume" for f in p.ext.get("boost_flags", [])):
            p.assault_boosts.clear()
            p.ext.pop("boost_keyword", None)
        # 战斗牌经 boost_on_combat_card 共用此点；消耗结果先于后续战斗动画呈现。
        self._visual_stat(Ref(player=atk_ref.player))

    def _combat_zone_locked(self, pi: int) -> bool:
        """尘缚之阵锁定：敌方战斗区有"结附带 combat_lock 标记形态"的式神，且己方战斗区有式神。

        锁定效果（对己方，不看效果发起者）：会使己方战斗区式神被替换的效果无效且不能进行——
        召唤召唤物的效果无效；准备区式神不能发起不具有远程的战斗（出击/战斗牌）；
        响应战斗牌的插入移入不可用（响应复查处拦截）；enter_combat 效果无效。
        己方战斗区式神退回准备区不受限。效果发起的战斗暂无来源，见 rules.md 锚点。
        """
        p = self.state.players[pi]
        ep = self.state.players[1 - pi]
        if p.combat_index is None or ep.combat_index is None:
            return False
        s = ep.shikigami[ep.combat_index]
        if s.form is None or not s.in_play:
            return False
        return "combat_lock" in self.db.cards[s.form.id].tags

    def _direct_destroy_immune(self, pi: int, si: int) -> bool:
        """尘缚之阵：结附带 destroy_immune 标记形态的式神在战斗区时，免疫直接消灭效果。"""
        p = self.state.players[pi]
        if p.combat_index != si:
            return False
        s = p.shikigami[si]
        if s.form is None or not s.in_play:
            return False
        return "destroy_immune" in self.db.cards[s.form.id].tags

    def _enter_combat(self, p: PlayerState, i: int, *, count_move: bool = True) -> None:
        """进入战斗区；若已有其它式神驻留，则其退回准备区。
        emit on_enter_combat（延时时机；被换下的驻留者经 _retreat 发 on_leave_combat）。
        移动计数（ext move_count_turn，不夜之火批次"移动"机制）：count_move=False 供召唤物
        直接进场——召唤进场不算移动（spec 以移动 op 的显式位移为准）。"""
        if p.combat_index is not None and p.combat_index != i:
            self._retreat(p, p.combat_index)
        p.combat_index = i
        self.state.timeline.append({"k": "v", "v": "move", "p": self.state.players.index(p),
                                    "s": i, "zone": "combat"})
        if count_move:
            s = p.shikigami[i]
            s.ext["move_count_turn"] = s.ext.get("move_count_turn", 0) + 1
        self.emit("on_enter_combat", player=self.state.players.index(p),
                  shikigami=Ref(player=self.state.players.index(p), shikigami=i))

    def _retreat(self, p: PlayerState, i: int) -> None:
        """战斗区式神退回准备区；召唤物无准备区可归（home_slot=None），退回即离场（非气绝）。
        确实离开战斗区时 emit on_leave_combat（延时时机；气绝移动不经此路径，不发）。"""
        s = p.shikigami[i]
        was_in_combat = p.combat_index == i
        if was_in_combat:
            p.combat_index = None
        if s.defeated or s.despawned:
            return
        if s.home_slot is None:
            self._despawn(p, i)
        else:
            self._log(f"{self.db.shikigami[s.id].name} 退回准备区")
        if was_in_combat:
            self.state.timeline.append({"k": "v", "v": "move",
                                        "p": self.state.players.index(p), "s": i, "zone": "ready"})
            s.ext["move_count_turn"] = s.ext.get("move_count_turn", 0) + 1  # 移动计数
            self.emit("on_leave_combat", player=self.state.players.index(p),
                      shikigami=Ref(player=self.state.players.index(p), shikigami=i))

    def _despawn(self, p: PlayerState, i: int) -> None:
        """召唤物离场：不进复活流程（保留坑位稳定下标）；同名再召是新实体，不继承永久增减益。"""
        s = p.shikigami[i]
        d = self.db.shikigami[s.id]
        pi = self.state.players.index(p)
        self._remove_holder_triggers(pi, i, ("ability", "form", "invocation", "delayed"))
        self._clear_ability_card_auras(p, pi, i)  # 能力离场：ability 光环移除
        self._detach_invocations(s, reason="离场")  # 灵咒随离场移除
        if p.combat_index == i:
            p.combat_index = None
        s.despawned = True
        self._log(f"{d.name} 离场")

    # ---------- 变形（transform；契约 §2） ----------

    def _switch_shikigami(self, p: PlayerState, pi: int, i: int, into: int,
                          reason: str) -> ShikigamiState:
        """鬼使黑/白切换。倒计时切回恢复黑完整快照；其余双向切换只继承目标形态
        已有的永久效果。眩晕、灵咒、等级与能量始终跟随当前实体。"""
        if reason not in ("energy_defeat", "countdown", "effect", "defeated"):
            raise ValueError(f"未知切换原因: {reason}")
        s = p.shikigami[i]
        if s.id == into:
            return s
        if {s.id, into} != {100509, 10050999}:
            raise ValueError("switch_shikigami 仅支持鬼使黑/鬼使白双向切换")
        previous = s.countdown
        counterpart = s.model_dump(exclude={"switch_origin"})
        origin = s.switch_origin
        d = self.db.shikigami[into]
        restore = into == 100509 and reason in ("countdown", "defeated")
        if restore:
            if origin is None:
                raise ValueError("鬼使白缺少鬼使黑切换快照")
            b = ShikigamiState.model_validate(origin)
            if reason == "countdown":
                if b.health <= 0:
                    b.health = b.max_health
                b.dying = False
                b.defeated = False
        else:
            if into == 100509 and reason == "effect":
                # 效果切黑丢弃原黑形态快照，不经过 _destroy_form；同步结束该座次的
                # 形态监听，倒计时/气绝恢复路径不受影响。
                for aura in p.auras:
                    if aura.get("scope") == "form" and aura.get("holder") == [pi, i]:
                        self._remove_player_aura_trigger(aura)
                p.auras[:] = [a for a in p.auras
                              if not (a.get("scope") == "form"
                                      and a.get("holder") == [pi, i])]
            b = ShikigamiState(
                id=into, kind=d.kind, faction=d.faction, perm_faction=d.faction,
                level=s.level, home_slot=s.home_slot,
                entry_order=max(x.entry_order for x in p.shikigami) + 1,
                base_power=d.power, base_health=d.health, health=d.health,
                ext={"max_power": d.power}, perm_keywords=list(d.keywords))
            if origin is not None:
                for key in ("perm_power", "perm_health", "awakened", "keep_shield"):
                    setattr(b, key, origin.get(key))
                b.perm_keywords = list(origin.get("perm_keywords", []))
                b.ext["max_power"] = int(origin.get("ext", {}).get("max_power", d.power))
                b.health = b.max_health
        b.switch_origin = counterpart
        b.level = s.level
        b.energy = s.energy
        b.stuns = s.stuns
        b.invocations = s.invocations
        if not restore:
            # 保留灵咒参与目标形态的生命上限；回满必须在这些灵咒挂载后计算。
            b.health = b.max_health
        b.entry_order = max(x.entry_order for x in p.shikigami) + 1
        if into == 10050999:
            b.transform_owner = 100509
        if reason == "defeated":
            b.health = 0
            b.dying = False
            b.defeated = False
        self._remove_holder_triggers(pi, i, ("ability", "form", "delayed"))
        self._clear_ability_card_auras(p, pi, i)
        p.shikigami[i] = b
        self._log(f"{self.db.shikigami[s.id].name} 切换为 {d.name}")
        self._settle(f"【切换】{self.db.shikigami[s.id].name} 切换为 {d.name}"
                     f"（身材 {b.base_power}/{b.max_health}）")
        for entry in b.delayed:
            if isinstance(entry.get("block"), dict):
                entry["block"] = EffectBlock.model_validate(entry["block"])
            if isinstance(entry.get("chosen"), dict):
                entry["chosen"] = Ref.model_validate(entry["chosen"])
        if reason == "defeated":
            self._register_shikigami_triggers(pi, i)
        else:
            self._register_ability_countdown(pi, i)
        if b.form is not None:
            b.ability_entry["form"] = self.state.next_ability_seq()
            self._register_form_triggers(pi, i)
        holder = Ref(player=pi, shikigami=i)
        for entry in b.delayed:
            entry["seq"] = self.state.next_ability_seq()
            self._register_delayed_trigger(pi, holder, entry, source=holder)
        if reason == "countdown":
            p.ext["switch_back_count"] = int(p.ext.get("switch_back_count", 0)) + 1
        if previous != b.countdown:
            self._visual_countdown(Ref(player=pi, shikigami=i))
        return b

    def _transform_shikigami(self, p: PlayerState, i: int, into: int,
                             source: Ref | None = None) -> None:
        """把座次 i 的式神变为变形物 into：A 离场（能力先离场）→ B 继承座位进场
        （能力后进场）。B 不继承 A 的增减益；A 的完整状态快照存入 B.transform_origin，
        解除变形时原样还原（连续变形继承最初的快照）；B 保留"所属式神"= 原式神 id
        （transform_owner，变形物无法使用原式神的任何牌）。
        B 的进场派系 = 变形效果来源式神（source）的永久派系，无来源时回退 into def faction。
        进场顺序：变形物为再进场者，entry_order 取本队当前最大值 +1（排到本队最后——
        维护者定案：再进场改变进场顺序为新近者，回合开始倒计时批次按进场顺序处理）。"""
        d = self.db.shikigami[into]
        if d.kind != "transform":
            raise ValueError(f"transform 的目标 {into} 不是变形物（kind=transform）")
        s = p.shikigami[i]
        previous = s.countdown
        origin = (s.transform_origin if s.transform_origin is not None
                  else s.model_dump(exclude={"transform_origin"}))
        owner_id = s.transform_owner if s.transform_owner is not None else s.id
        faction = d.faction
        if source is not None and source.shikigami is not None:
            faction = self.state.players[source.player].shikigami[source.shikigami].perm_faction
        pi = self.state.players.index(p)
        b = ShikigamiState(
            id=into, kind="transform", faction=faction, perm_faction=faction,
            level=s.level, home_slot=s.home_slot,
            entry_order=max(x.entry_order for x in p.shikigami) + 1,
            base_power=d.power, base_health=d.health, health=d.health,
            transform_owner=owner_id, transform_origin=origin,
            ext={"max_power": d.power},  # 力量历史峰值初值（断臂记账）
            perm_keywords=list(d.keywords))  # 先天关键字按永久类别入列
        if "awaken_rebound" in s.ext:
            # 连续变形不继承普通增减益，但须保留原式神在变形期间已觉醒的元数据。
            b.ext["awaken_rebound"] = s.ext["awaken_rebound"]
        self._remove_holder_triggers(pi, i, ("ability", "form", "invocation", "delayed"))
        p.shikigami[i] = b
        self._clear_ability_card_auras(p, pi, i)  # 原式神能力先离场：其 ability 光环移除
        self._log(f"{self.db.shikigami[s.id].name} 变形为 {d.name}")
        self._settle(f"【变形】{self.db.shikigami[s.id].name} 变形为 {d.name}"
                     f"（身材 {b.base_power}/{b.max_health}）")
        self._register_ability_countdown(pi, i)  # 能力后进场：注册变形物的倒计时能力块
        if previous != b.countdown:
            self._visual_countdown(Ref(player=pi, shikigami=i))

    def _replace_shikigami(self, p: PlayerState, i: int, into: int) -> None:
        """式神替换（觉醒·番茄；非变形）：座次 i 的式神 A 被替换物 B 实体取代——
        B 继承座次与 A 的当前等级；无快照/不还原（不设 transform_origin，气绝前2
        还原路径天然跳过，B 气绝复活仍为 B）；ext["replace_owner"] 记原式神 id，
        出牌/响应校验据此放行原式神的全部卡牌（无变形"不能使用原式神卡牌"限制）。
        B 的派系 = B def 自身的 faction。替换视作新进场：entry_order 取本队当前
        最大值 +1（排本队最后——答复(3)）。"""
        d = self.db.shikigami[into]
        if d.kind != "replace":
            raise ValueError(f"replace 的目标 {into} 不是替换物定义（kind=replace）")
        s = p.shikigami[i]
        previous = s.countdown
        owner_id = s.ext.get("replace_owner", s.id)  # 连续替换仍指向最初的原式神
        pi = self.state.players.index(p)
        b = ShikigamiState(
            id=into, kind="replace", faction=d.faction, perm_faction=d.faction,
            level=s.level, home_slot=s.home_slot,
            entry_order=max(x.entry_order for x in p.shikigami) + 1,
            base_power=d.power, base_health=d.health, health=d.health,
            ext={"max_power": d.power,  # 力量历史峰值初值（断臂记账）
                 "replace_owner": owner_id},
            perm_keywords=list(d.keywords))  # 先天关键字按永久类别入列
        self._remove_holder_triggers(pi, i, ("ability", "form", "invocation", "delayed"))
        p.shikigami[i] = b
        self._clear_ability_card_auras(p, pi, i)  # 原式神能力离场：其 ability 光环移除
        self._log(f"{self.db.shikigami[s.id].name} 替换为 {d.name}")
        self._settle(f"【替换】{self.db.shikigami[s.id].name} 替换为 {d.name}"
                     f"（身材 {b.base_power}/{b.max_health}）")
        self._register_ability_countdown(pi, i)  # 能力后进场（替换物无能力块时为空操作）
        if previous != b.countdown:
            self._visual_countdown(Ref(player=pi, shikigami=i))

    def _defeat_transform(self, p: PlayerState, pi: int, i: int, into: int) -> None:
        """气绝后变形：保留气绝状态与复活倒计时，归零时还原快照并复活。"""
        d = self.db.shikigami[into]
        if d.kind != "transform":
            raise ValueError(f"气绝变形实体 {into} 须为 kind=transform")
        s = p.shikigami[i]
        snapshot = s.model_dump(exclude={"transform_origin", "coffin_origin", "defeat_origin"})
        b = ShikigamiState(
            id=into, kind="transform", faction=d.faction, perm_faction=d.faction,
            level=s.level, home_slot=s.home_slot,
            entry_order=max(x.entry_order for x in p.shikigami) + 1,
            base_power=d.power, base_health=d.health, health=0,
            defeated=True, revive_countdown=s.revive_countdown,
            awakened=s.awakened, defeat_origin=snapshot,
            ext={"max_power": d.power},
            perm_keywords=list(dict.fromkeys([*d.keywords, *s.perm_keywords])))
        self._remove_holder_triggers(pi, i, ("ability", "form", "invocation", "delayed"))
        p.shikigami[i] = b
        self._log(f"气绝的{self.db.shikigami[s.id].name} 变为 {d.name}")
        self._settle(f"【变形】气绝的{self.db.shikigami[s.id].name} 变为 {d.name}"
                     f"（保留复活倒计时 {b.revive_countdown}）")
        self._register_ability_countdown(pi, i)
        self._visual_countdown(Ref(player=pi, shikigami=i))

    def _to_coffin(self, p: PlayerState, pi: int, i: int, into: int,
                   *, keep_combat: bool = False) -> None:
        """把座次 i 已气绝的非召唤物式神替换为棺材占位实体（04 沧海刀鸣，跳跳哥哥
        家族；to_coffin 动作与 check_defeated 的 coffin_on_defeat 旗标共用）。

        语义 = 占位 + 普通复活，非快照还原（与 transform 框架隔离：不设
        transform_origin，气绝前2/解除变形路径天然不触及）：
        - 原式神的"气绝结算完成后"状态快照存入棺材 coffin_origin（等级/永久修正
        保留，形态/临时修正/灵咒已在气绝流程清除——即正常复活baseline）；
        - 棺材留原座次、属原牌手；keep_combat 且原式神气绝时在战斗区
        （ext["defeated_in_combat"] 记账，消费即取）则棺材进其战斗区，
        否则落准备区（战斗区在气绝流程已让出）；
        - transform_owner = 原式神 id：替换期间原式神的牌不可使用
        （出牌校验按 transform_owner 拒绝，同变形物口径）；
        - 倒计时归零复活见 coffin_revive 动作；棺材被击杀见 check_defeated 拦截。
        """
        d = self.db.shikigami[into]
        if d.kind != "transform":
            raise ValueError(f"棺材实体 {into} 须登记为 kind=transform（占位实体）")
        s = p.shikigami[i]
        if not self._can_revive(s):
            return
        if not s.defeated or s.despawned or s.level < 1 or s.kind == "summon":
            raise ValueError("to_coffin 的目标须为已气绝的非召唤物式神")
        owner_id = s.ext.get("replace_owner", s.id)  # 连续替换仍指向最初的原式神
        was_in_combat = bool(s.ext.pop("defeated_in_combat", False))
        snapshot = s.model_dump(exclude={"transform_origin", "coffin_origin"})
        snapshot["ext"].pop("coffin_on_defeat", None)  # 棺材通道旗标不带入快照
        snapshot["ext"].pop("defeated_in_combat", None)
        b = ShikigamiState(
            id=into, kind="transform", faction=d.faction, perm_faction=d.faction,
            level=s.level, home_slot=s.home_slot,
            entry_order=max(x.entry_order for x in p.shikigami) + 1,  # 再进场排本队最后
            base_power=d.power, base_health=d.health, health=d.health,
            transform_owner=owner_id, coffin_origin=snapshot,
            ext={"max_power": d.power},  # 力量历史峰值初值（断臂记账）
            perm_keywords=list(d.keywords))  # 先天关键字按永久类别入列
        self._remove_holder_triggers(pi, i, ("ability", "form", "invocation", "delayed"))
        p.shikigami[i] = b
        if keep_combat and was_in_combat and p.combat_index is None:
            p.combat_index = i  # 棺封对战斗区式神：棺材进其战斗区
        self._log(f"气绝的{self.db.shikigami[owner_id].name} 替换为 {d.name}")
        self._settle(f"【替换】气绝的{self.db.shikigami[owner_id].name} 替换为 "
                     f"{d.name}（身材 {b.base_power}/{b.max_health}，倒计时 1）")
        self._register_ability_countdown(pi, i)  # 能力后进场：注册棺材的倒计时能力块
        if b.countdown is not None:
            self._visual_countdown(Ref(player=pi, shikigami=i))

    def _untransform(self, pi: int, i: int) -> None:
        """解除座次 i 变形物的变形：按 transform_origin 快照还原原式神当时状态
        （身材/增减益/能力；变形物在场期间的改动不保留）。**例外（2026-08 定案）：
        等级继承解除变形时变形物的当前等级**（变形期间升过的级带回原式神，覆盖
        快照等级；已结算的"升至 1 级能力进场"等效果不回滚）。无快照（非变形物；
        式神替换物 replace 不设快照，天然不还原）为空操作。"""
        p = self.state.players[pi]
        s = p.shikigami[i]
        if s.transform_origin is None:
            return
        previous = s.countdown
        restored = ShikigamiState.model_validate(s.transform_origin)
        restored.level = s.level  # 等级继承变形物当前值（覆盖快照；定案见 docstring）
        # 还原进场 = 再进场：entry_order 覆盖快照旧值，取本队当前最大值 +1
        # （排到本队最后——维护者定案同变形进场）
        restored.entry_order = max(x.entry_order for x in p.shikigami) + 1
        self._remove_holder_triggers(pi, i, ("ability", "form", "invocation", "delayed"))
        self._clear_ability_card_auras(p, pi, i)  # 变形物能力离场：其 ability 光环移除（原式神光环还原后由能力进场重新注册）
        p.shikigami[i] = restored
        self._log(f"{self.db.shikigami[s.id].name} 变回 {self.db.shikigami[restored.id].name}")
        self._settle(f"【变形】{self.db.shikigami[s.id].name} 解除变形，"
                     f"还原为 {self.db.shikigami[restored.id].name}")
        if restored.in_play:
            # 式神先进场（entry_order 已在上文更新），其各能力再依次进场（答复(6)：
            # 基础/觉醒能力 → 形态能力 → 灵咒能力（预留）→ 卡牌赋予的延迟能力），
            # 各自记录新能力进场序号（on_ability_enter 随基础/觉醒进场发出）。
            # 快照已携带倒计时（变形时剩余值）时以其覆盖重新注册结果——还原按剩余
            # 倒计时继续（维护者定案："还原为倒计时1的山风"）
            snap_cd = (restored.countdown, restored.countdown_initial,
                       restored.countdown_block, restored.countdown_once,
                       restored.countdown_source)
            for entry in restored.delayed:
                # 快照经 model_dump/model_validate 往返：block/chosen 还原为模型对象
                # （须在能力进场事件发出前完成——收集器会读 delayed）
                if isinstance(entry.get("block"), dict):
                    entry["block"] = EffectBlock.model_validate(entry["block"])
                if isinstance(entry.get("chosen"), dict):
                    entry["chosen"] = Ref.model_validate(entry["chosen"])
            # 只有变形期间实际觉醒换绑才按新能力登记倒计时；普通已觉醒还原仍恢复快照。
            awaken_changed = s.ext.pop("awaken_rebound", None) is not None
            self._register_ability_countdown(pi, i, awaken=awaken_changed)  # 基础/觉醒能力进场
            if snap_cd[0] is not None and not awaken_changed:
                (restored.countdown, restored.countdown_initial,
                 restored.countdown_block, restored.countdown_once,
                 restored.countdown_source) = snap_cd
            if restored.form is not None:
                restored.ability_entry["form"] = self.state.next_ability_seq()  # 形态能力进场
                self._register_form_triggers(pi, i)
            for invocation in restored.invocations:
                invocation["ability_seq"] = self.state.next_ability_seq()
                self._register_invocation_triggers(Ref(player=pi, shikigami=i), invocation)
            for entry in restored.delayed:  # 卡牌赋予的延迟能力进场
                entry["seq"] = self.state.next_ability_seq()
                self._register_delayed_trigger(pi, Ref(player=pi, shikigami=i), entry,
                                               source=Ref(player=pi, shikigami=i))
        if previous != restored.countdown:
            self._visual_countdown(Ref(player=pi, shikigami=i))

    def _attach_form(self, p: PlayerState, i: int, card: CardInstance, cdef: CardDef) -> None:
        """为式神结附形态牌：先消灭旧形态，再用形态身材覆盖基础身材。

        Phase 1 简化版：省略"形态被消灭前/后"、"形态进场前/时/后"等子时机，
        统一 emit on_form_destroyed / on_form_attached（均延时时机）。
        """
        s = p.shikigami[i]
        old_form_id = s.form.id if s.form is not None else None
        if s.form is not None:
            self._destroy_form(p, i, reason="replace")
        if s.defeated:
            # 形态替换致气绝：旧形态离场已使式神气绝时不再结附新形态，新形态牌置入墓地
            # （裁决②——气绝中使用形态由 revive_on_play 先行复活，此处仅拦截替换致气绝路径）
            self._log(f"{self.db.shikigami[s.id].name} 已气绝，形态【{cdef.name}】置入墓地")
            self.move_card(p, card, "graveyard")
            return
        s.form = card
        for hand_card in p.hand:
            self._sync_hand_triggers(p, hand_card)
        s.ability_entry["form"] = self.state.next_ability_seq()  # 形态能力进场序号（答复(4)）
        self._register_form_triggers(self.state.players.index(p), i)
        # 形态牌具有倒计时时，式神获得该倒计时能力（替换当前倒计时；rules.md ch10 结附流程）
        if cdef.countdown is not None:
            self._register_countdown(
                s, initial=cdef.countdown, block=cdef.countdown_effects, source=card.id,
                ref=Ref(player=self.state.players.index(p), shikigami=i))
        if cdef.form_power is not None:
            s.base_power = cdef.form_power + int(card.mods.get("form_power_delta", 0))
            self._record_max_power(s)  # 形态基础力量变更后同步峰值记账
        if cdef.form_health is not None:
            s.base_health = cdef.form_health + int(card.mods.get("form_health_delta", 0))
        s.health = s.max_health
        # 定义、实例修饰与条件关键字均在结附点装配；额外授予按实例记录，离场时撤销。
        for kw in self._card_keywords(p, cdef, card):
            if kw in CARD_LEVEL_KEYWORDS:
                continue
            cls = self._grant_keyword(s, kw)
            if kw not in cdef.keywords:
                card.mods.setdefault("granted_keywords", []).append([kw, cls])
        # 结附期间临时改派系（诅咒之木"被变为此形态的式神会临时变为紫岩"，
        # 形态 tags faction_override:<派系>；只动 faction 不动 perm_faction，
        # 形态离场经 _destroy_form 还原）
        for tag in cdef.tags:
            if tag.startswith("faction_override:"):
                s.faction = tag.split(":", 1)[1]
        self._log(f"{self.db.shikigami[s.id].name} 结附形态【{cdef.name}】")
        self._settle(f"【形态】{self.db.shikigami[s.id].name} 结附【{cdef.name}】"
                     f"（身材 {s.base_power}/{s.max_health}，生命回满）")
        pi = self.state.players.index(p)
        self._visual_stat(Ref(player=pi, shikigami=i))  # 小卡先换形态，再播进场能力/效果
        self._visual_stat_epoch += 1  # 后续关键字/效果刷新不得合并进形态进场帧
        # form_changed：无当前形态或新旧形态不同（萤草"使用与当前形态不同的形态牌时"）
        self.emit("on_form_attached", player=pi, shikigami=i, uid=card.uid,
                  target=Ref(player=pi, shikigami=i), card=card, card_id=card.id,
                  form_changed=(old_form_id != card.id))

    def _play_form_card(self, p: PlayerState, si: int, card: CardInstance,
                        cdef: CardDef, controller: int, chosen: list[Ref],
                        pre_play_form: bool = False, method: PlayMethod | None = None) -> None:
        """形态牌结附（主动使用与响应插入使用共用）：从手牌/原区域移除（不进入任何区域），
        以该卡牌数据给式神结附形态；形态离场时变为卡牌并置入墓地。此过程不是“卡牌移动事件”。
        随后结算实际使用方式的进场效果（可用打出时的选择目标，如尘缚之阵授予激怒）。
        pre_play_form = 打出前来源式神已结附形态（主动使用路径快照；全卡盘点(11)
        福寿双全[增强]"座敷童子结附形态牌时…使用时抽一张牌"按使用时状态判定——
        形态牌先结附后结算效果，执行时已结附本形态恒真）——经 ctx.event 供
        Step.condition 的 pre_play_form 键读取；效果外生成/响应插入使用为 False。
        实例修饰 revive_on_play：气绝中使用该形态时先复活来源式神（罗生门强化项）。
        """
        s = p.shikigami[si]
        if card.mods.get("revive_on_play") and s.defeated:
            self._revive(p, self.state.players.index(p), si)
        self._remove_from_zone(p, card)
        ctx = ExecContext(
            controller=controller, source=Ref(player=controller, shikigami=si),
            card=card, chosen=chosen, event={"pre_play_form": pre_play_form})
        block = self._played_block(p, cdef, card, method)
        for step in block.steps:
            if step.op == "snapshot_form":
                self._run_step(step, ctx)
        self._attach_form(p, si, card, cdef)
        if block.steps and block.when == "on_play":
            remaining = [step for step in block.steps if step.op != "snapshot_form"]
            self._resolve_block(block.model_copy(update={"steps": remaining}), ctx)

    def _destroy_form(self, p: PlayerState, i: int, reason: str) -> None:
        """消灭式神当前结附的形态牌：形态牌进入墓地，基础身材恢复为式神原本身材。

        当前生命会被调整为新的生命上限；若上限不大于 0 会触发延时的气绝事件
        （rules.md：形态的消灭与结附事件流程）。
        """
        s = p.shikigami[i]
        old = s.form
        if old is None:
            return
        cdef = self.db.cards[old.id]
        pi = self.state.players.index(p)
        # 形态离场事件在状态变更前发出（延时时机：先触发后执行）——离场形态自身的
        # 形态能力此时仍可收集（碧羽散华的离场清除标记）；结算时形态已离场
        self.emit("on_form_destroyed", player=pi, shikigami=i,
                  uid=old.uid, reason=reason, card_id=old.id,
                  target=Ref(player=pi, shikigami=i), card=old)
        self._remove_form_triggers(pi, i)
        self._clear_ext(s, CLEAR_FORM_LEAVE)
        s.form = None
        s.ability_entry.pop("form", None)  # 形态能力离场（进场序号一并失效）
        # 形态离场仅清除该形态授予的倒计时（rules.md ch10 消灭流程）；
        # 已被 set_countdown/能力注册替换的倒计时不受影响
        if s.countdown_source == old.id:
            self._clear_countdown(
                s, ref=None if reason == "defeat" else Ref(player=pi, shikigami=i))
        # 移除形态授予的关键字实例（气绝已清空时跳过）
        for kw in cdef.keywords:
            if kw not in CARD_LEVEL_KEYWORDS:
                self._remove_keyword(s, kw)
        for kw, cls in old.mods.get("granted_keywords", []):
            self._remove_keyword(s, kw, cls)
        old.mods.pop("granted_keywords", None)
        s.ext.pop("power_zero", None)  # 力量覆写随形态离场清除（power_override）
        s.faction = s.perm_faction  # 结附期临时派系覆写（faction_override tag）随形态离场还原
        s.keep_fragile = False  # 破甲保留（肿胀体质）随形态离场解除——"形态在场时"语义
        if p.ext.get("dice_force_six_holder") == [pi, i]:
            # 萌即正义离场：其授予的判定者级必 6 修饰随形态离场通道解除
            p.ext.pop("dice_force_six", None)
            p.ext.pop("dice_force_six_holder", None)
        # 移除绑定该形态持有者的 scope="form" 卡牌光环（心技一体"形态离场时光环结束"；
        # 气绝经 _destroy_form 同路径一并移除）
        p.card_auras[:] = [a for a in p.card_auras
                           if not (a.get("scope") == "form" and a.get("holder") == [pi, i])]
        for card in p.hand:
            self._sync_hand_triggers(p, card)
        # 同路径移除绑定该形态持有者的动态身材光环（stat_aura scope="form"，闻世/火吻之蛇）
        p.ext["stat_auras"] = [a for a in p.ext.get("stat_auras", [])
                               if not (a.get("scope") == "form" and a.get("holder") == [pi, i])]
        # 同路径移除绑定该形态持有者的鼓舞旗标（boost_flags scope="form"，不夜之火批次；
        # 无 holder 的牌手级条目不受影响）
        p.ext["boost_flags"] = [e for e in p.ext.get("boost_flags", [])
                                if e.get("holder") != [pi, i]]
        # 牌手级形态监听随形态最终离场；黑白切换不走本通道，保留原 holder 座次。
        for aura in p.auras:
            if aura.get("scope") == "form" and aura.get("holder") == [pi, i]:
                self._remove_player_aura_trigger(aura)
        p.auras[:] = [a for a in p.auras
                      if not (a.get("scope") == "form" and a.get("holder") == [pi, i])]
        # 同路径移除该式神持有的形态作用域免疫条目（grant_immunity scope="form"，霸主）
        s.immunities[:] = [e for e in s.immunities if not e.get("form")]
        # 同路径移除绑定该形态的手牌费用修正（cost_delta_player scope="form"，心灵迷宫；
        # side="opponent" 时条目登记在敌方牌手 ext，故双方扫描）
        for pl in self.state.players:
            if pl.ext.get("cost_mods") is not None:
                pl.ext["cost_mods"] = [
                    e for e in pl.ext["cost_mods"]
                    if not (e.get("scope") == "form" and e.get("holder") == [pi, i])]
        if not any(old in player.zones.get("exiled", []) for player in self.state.players):
            self.move_card(p, old, "graveyard")
        d = self.db.shikigami[s.id]
        s.base_power = d.power
        s.base_health = d.health
        s.health = s.max_health
        self._log(f"{d.name} 的形态【{cdef.name}】被消灭（原因：{reason}）")
        self._settle(f"【形态】{d.name} 的形态【{cdef.name}】离场"
                     f"（身材回退 {s.base_power}/{s.max_health}，生命回满）")
        if s.in_play and s.max_health <= 0:
            # 形态离场后生命上限不大于 0：触发气绝（全卡盘点(20) 定案——离场瞬间
            # 上限 ≤0 即气绝检查；in_play 守卫：气绝流程自身的形态销毁不重复触发）
            self._log(f"{d.name} 生命上限不大于 0，气绝（形态离场）")
            self.check_defeated(Ref(player=pi, shikigami=i), reason="形态离场")

    # ---------- 升级 / 结束回合 ----------

    def _cmd_upgrade(self, cmd: dict) -> None:
        """升级指令：仅在升级阶段可用。消耗 1 次升级机会，升级完成后若机会用尽则进入主要阶段。"""
        if self.state.phase != "upgrade":
            raise IllegalAction("当前不在升级阶段")
        p = self.current
        i = cmd.get("index")
        if p.upgrades < 1:
            raise IllegalAction("本回合已没有升级机会")
        if not (0 <= i < len(p.shikigami)):
            raise IllegalAction("式神序号无效")
        s = p.shikigami[i]
        if s.kind == "summon":
            raise IllegalAction("召唤物不能升级")
        if s.level >= self.config.max_level:
            raise IllegalAction("已达最高等级")
        # 升级规则（lowest：只能升等级最低的未满级式神；free：无限制）与
        # legal_upgrade_indices 同一套判定，此处不重复展开
        if i not in self.legal_upgrade_indices(self.state.active):
            raise IllegalAction("只能升级当前等级最低的式神")
        s.level += 1
        p.upgrades -= 1
        if s.level == 1:
            self._register_ability_countdown(self.state.active, i, visual=True)  # 能力进场：0 级升至 1 级
        name = self.db.shikigami[s.id].name
        self._log(f"{p.name} 将 {name} 升至 {s.level} 级")
        self._settle(f"【升级】{p.name} 的{name}升至 {s.level} 级")
        self.state.timeline.append({"k": "v", "v": "upgrade", "p": self.state.active, "s": i})
        self.emit("on_upgrade", player=self.state.active, shikigami=i, level=s.level,
                  target=Ref(player=self.state.active, shikigami=i))
        if p.upgrades == 0 or not self._has_upgrade_target(p):
            self.state.phase = "battle"

    def legal_upgrade_indices(self, pi: int) -> list[int]:
        """玩家 pi 当前可合法升级的式神下标（与 _cmd_upgrade 同一套规则）。

        供服务端回合超时随机升级等托管操作使用；不检查 phase/upgrades 机会数。
        """
        p = self.state.players[pi]
        # 变形物/替换物（kind="transform"）与正式式神一视同仁可升级（2026-08 定案）；
        # 召唤物（kind="summon"）仍不可升级
        candidates = [
            i for i, x in enumerate(p.shikigami)
            if x.kind != "summon" and not x.despawned
            and x.level < self.config.max_level
        ]
        if self.config.upgrade_rule == "lowest" and candidates:
            lowest = min(p.shikigami[i].level for i in candidates)
            candidates = [i for i in candidates if p.shikigami[i].level == lowest]
        return candidates

    def _cmd_end_turn(self, cmd: dict) -> None:
        """结束回合：触发 on_turn_end，结算完后切换回合方并进入对方回合开始阶段。

        响应排序（偷袭答复3）：当前回合方的回合结束效果（即时与延时）全部结算完后，
        才检查对方手牌响应——on_turn_end 发出时抑制响应收集，_drain_queue 之后以
        同一事件手动收集并结算（响应复查此时条件，如"（敌方）战斗区没有式神"）。
        """
        if self.state.winner is not None:
            return
        p = self.current
        self._settle(f"—— 回合结束阶段（{p.name}）——")
        self._suppress_responses = True
        try:
            self.emit("on_turn_end", player=self.state.active)
        finally:
            self._suppress_responses = False
        self._drain_queue()  # 回合结束的队列效果结算完再换手
        if self.state.pending_choice is not None:
            self._append_suspended_after(lambda: self._finish_end_turn(p))
            return
        self._finish_end_turn(p)

    def _finish_end_turn(self, p: PlayerState) -> None:
        """回合结束交互作答后的续段；行动方在整段完成后才切换。"""
        if self.state.winner is not None:
            return
        self._remove_expired_stuns(p)  # 己方回合结束批次：解除非本回合施加的眩晕
        self._remove_turn_keyword_grants()  # scope="turn" 关键字授予随本回合结束移除（惊鸿之舞）
        # "本回合"类卡牌光环（scope="turn"）在所属回合结束失效；其余 scope 条目不受影响
        p.card_auras[:] = [a for a in p.card_auras if a.get("scope") != "turn"]
        for card in p.hand:
            self._sync_hand_triggers(p, card)
        ev = {"name": "on_turn_end", "_emit": self.state.next_emit_seq(),
              "player": self.state.active}
        for pend in self._collect_deferred_responses(ev, 1 - self.state.active):
            self._resolve_pending(pend)
        self._drain_queue()  # 响应插入使用（偷袭的战斗）结算完再换手
        if self.state.winner is not None:
            return
        self.state.active = 1 - self.state.active
        for player in self.state.players:
            for card in player.hand:
                self._sync_hand_triggers(player, card)
        self._start_turn()

    def _remove_turn_keyword_grants(self) -> None:
        """移除本回合授予的 scope="turn" 关键字（惊鸿之舞"所有己方式神本回合获得
        [帷幕]和[不屈]"）：触发发生在哪方回合就在那方回合结束点移除（双方扫描、
        按授予时回合号与实例序号比对；已被消耗/气绝清除的条目只核销账本）。"""
        for pl in self.state.players:
            entries = pl.ext.get("turn_keyword_grants")
            if not entries:
                continue
            for e in list(entries):
                if e["turn"] == self.state.turn:
                    s = pl.shikigami[e["ref"].shikigami]
                    self._remove_keyword_at(s, e["keyword"], e["cls"], e["index"])
                    if e in entries:
                        entries.remove(e)  # 实例已先行消耗/清除时仅核销陈旧账本
            if not entries:
                pl.ext.pop("turn_keyword_grants", None)

    def _remove_expired_stuns(self, p: PlayerState) -> None:
        """己方回合结束批次（契约 §1）：移除"非本回合施加"的普通眩晕（turn != 当前
        控制者回合号）；持续眩晕（预留）按 until 回合号移除。式神圣条与牌手 ext 同构。
        实际解除发 on_stun_released（即时时机）——烟烟罗的分身同步眩晕解除挂点。"""
        pi = self.state.players.index(p)
        released: list[Ref] = []
        for i, s in enumerate(p.shikigami):
            kept = [e for e in s.stuns if not self._stun_expired(e, p)]
            if len(kept) != len(s.stuns):
                s.stuns[:] = kept
                self._log(f"{self.db.shikigami[s.id].name} 的眩晕解除")
                released.append(Ref(player=pi, shikigami=i))
        stuns = p.ext.get("stuns")
        if stuns:
            kept = [e for e in stuns if not self._stun_expired(e, p)]
            if len(kept) != len(stuns):
                p.ext["stuns"] = kept
                self._log(f"{p.name} 的眩晕解除")
                released.append(Ref(player=pi))
        for ref in released:
            self.emit("on_stun_released", target=ref)

    @staticmethod
    def _stun_expired(e: dict, p: PlayerState) -> bool:
        if e.get("kind") == "invocation":
            return False  # 灵咒眩晕（迟钝）：不参与回合批次过期，随灵咒移除解除
        if e.get("kind") == "lasting":
            until = e.get("until")  # 持续眩晕（预留）：until 回合号到达即解除
            return until is not None and p.turn_count >= int(until)
        return e.get("turn") != p.turn_count  # 普通眩晕：非本回合施加的解除

    def _record_turn_start_defeated(self) -> None:
        snapshot = {f"{pi}:{si}": s.defeated
                    for pi, pl in enumerate(self.state.players)
                    for si, s in enumerate(pl.shikigami)}
        for pl in self.state.players:
            pl.ext["prev_turn_start_defeated"] = pl.ext.get("turn_start_defeated")
            pl.ext["turn_start_defeated"] = dict(snapshot)

    def _start_turn(self) -> None:
        """回合开始阶段（对应 docs/rules.md「单个回合流程」）。

        流程：
        1. 当前玩家回合计数 +1，总回合计数 +1；检查长对局平局。
        2. 移除己方角色护甲/破甲（Phase 1 仅清护甲）。
        3. 已气绝己方式神倒计时 -1，归零复活。
        4-5. 鬼火重置为 0 再获得；emit on_orb_changed。
        6. 登记战斗区非召唤物式神延时移回。
        7. 触发 on_turn_start（延时时机）。
        8-9. 非灵咒倒计时 -1（锚点版已实现：形态倒计时，归零重置并触发）；灵咒倒计时随灵咒机制引入。
        10. 重置出击次数与瞬发名额；emit on_assaults_changed（若有能力监听）。
        11-12. （Phase 5+ 预留）直到回合结束时效果 / 敌方回合外效果。
        13. 执行延时战斗区移回与回合开始时效果（_drain_queue）。
        14. 抽 1：后手玩家第 1 回合抽 1；先手玩家从第 2 回合开始抽 1。
        15. 进入式神升级阶段。
        """
        if self.state.winner is not None:
            return
        p = self.current
        self.state.timeline.append({"k": "v", "v": "turn_start", "p": self.state.active})
        self._settle(f"—— 回合开始阶段（{p.name} 的第 {p.turn_count + 1} 回合）——")
        pi = self.state.active
        cfg = self.config
        # 1. 回合计数 +1；长对局平局检查
        first = self.state.turn == 1
        p.turn_count += 1
        self.state.turn += 1
        if self.state.turn >= 256:
            self._log("对局超过 255 个半回合，按长对局平局结算")
            self._set_pending_end(loser=-1)
            return
        self._quest_tick(pi, "round")  # 委托账本：回合开始计数（今日委托·柒"还需 N
        # 回合可用"= 己方回合开始 +1，定案(5)；多事多忙在场时敌方回合开始经 shareable
        # 扩域同计）
        # 2-15. 按步骤执行回合开始阶段
        self._turn_start_clear_shield(p)
        # "本回合"类牌手级监听（scope="turn"，天邪鬼黄·鼓舞类）同步失效
        for aura in p.auras:
            if aura.get("scope") == "turn":
                self._remove_player_aura_trigger(aura)
        p.auras[:] = [a for a in p.auras if a.get("scope") != "turn"]
        # "本回合"类延迟能力（scope="turn"，魔音扰心类）在己方回合开始清除（未消耗时）；
        # 牌手级条目（bind="player"）同口径清除；
        # ext 半回合记账键按 core/registry.EXT_KEYS 登记表统一清除（不再散落手写 pop）：
        # 己方回合开始清除（own_turn_start：法术回响 spell_echo、"本回合额外力量"
        # turn_power 扣减、黄金羽 feather_used_turn——game 级键不清）
        for s in p.shikigami:
            for entry in s.delayed:
                if entry.get("scope") == "turn":
                    self._remove_payload_trigger(entry, kind="delayed")
            s.delayed[:] = [e for e in s.delayed if e.get("scope") != "turn"]
            self._clear_ext(s, CLEAR_OWN_TURN_START)
        for entry in p.delayed:
            if entry.get("scope") == "turn":
                self._remove_payload_trigger(entry, kind="delayed")
        p.delayed[:] = [e for e in p.delayed if e.get("scope") != "turn"]
        self._clear_ext(p, CLEAR_OWN_TURN_START)
        # "每回合合计一次"标记（寂寥心象类 turn_marks）：任一回合开始双方均清除
        # （回合 = 半回合）；狂啸"本回合生命不降到1以下"（min_health_turn）、百鬼夜行 X
        # 计数（damage_taken_turn）、本回合移动次数（move_count_turn）、记仇过滤键
        # （dealt_damage_turn）、闪烁半回合力量覆写（power_zero_turn 级联 power_zero）、
        # 能量免单名额（energy_free_turn 重置）同为半回合作用域，双方清除；
        # scope="turn" 免疫条目（immunities {"turn": n}，不可饶恕/舍生类）按回合号比对
        # 过期——此处同步清理过期条目，避免状态残留与显示残留
        for pl in self.state.players:
            self._clear_ext(pl, CLEAR_ANY_TURN_START)
            pl.immunities[:] = [e for e in pl.immunities
                                if "turn" not in e or e["turn"] == self.state.turn]
            for s in pl.shikigami:
                self._clear_ext(s, CLEAR_ANY_TURN_START)
                s.immunities[:] = [e for e in s.immunities
                                   if "turn" not in e or e["turn"] == self.state.turn]
        for pl in self.state.players:
            for card in pl.hand:
                self._sync_hand_triggers(pl, card)
        self._record_turn_start_defeated()
        self._turn_start_revive(p, pi)
        self._turn_start_gain_orb(p, first, pi)
        pending_retreat = self._turn_start_schedule_retreat(p)
        self.emit("on_turn_start", player=pi)
        self._turn_start_countdown(p, pi)
        self._turn_start_charge(p, pi)  # 充能（不夜之火批次）：先倒计时后能量
        self._turn_start_reset_assaults(p, pi)
        if pending_retreat is not None:
            self._retreat(p, pending_retreat)
        self._finish_turn_start(p, pi)

    def _finish_turn_start(self, p: PlayerState, pi: int) -> None:
        """回合开始交互会阻塞后续能力与通常抽牌，作答后从原阶段续跑。"""
        self._drain_queue()
        if self.state.pending_choice is not None:
            self._append_suspended_after(lambda: self._finish_turn_start(p, pi))
            return
        self._turn_start_draw(p, pi)
        self._drain_queue()  # 抽牌挂起的移动事件（draw_move 待结算项）结算完再进升级阶段
        if self.state.pending_choice is not None:
            self._append_suspended_after(lambda: self._finish_turn_start_upgrade(p))
            return
        self._finish_turn_start_upgrade(p)

    def _finish_turn_start_upgrade(self, p: PlayerState) -> None:
        self._upgrade_phase(p)
        self.state.phase = "battle" if p.upgrades == 0 else "upgrade"
        self._log(f"—— {p.name} 的第 {p.turn_count} 回合（鬼火 {p.orb}）——")

    def _turn_start_clear_shield(self, p: PlayerState) -> None:
        """回合开始阶段 step 2：移除己方所有角色护甲/破甲（双向清零；keep_shield 仅保留正值部分）。
        觉醒·清姬（对方在场已觉醒且觉醒牌 tags 含 keep_enemy_fragile）：己方角色的破甲
        不被清除（护甲照常）；式神级 keep_fragile（肿胀体质，形态在场时）同样保留破甲。

        每个实际被移除护甲/破甲的角色发出一次 on_shield_changed（reason="turn_start_clear"，
        gained=False，kind 按被移除方向）——妖怪屋·灵力[增强]"每当己方角色的护甲或敌方
        角色的破甲因回合开始移除时，此牌效果+1"以卡牌触发器（card_in_hand 门控）+
        add_mod to=hand shield_boost 纯数据挂接；保留（keep_shield/keep_fragile）未移除
        的角色不发。"""
        pi = self.state.players.index(p)

        def _emit_cleared(ref: Ref, old: int) -> None:
            if old == 0:
                return
            kind = "shield" if old > 0 else "fragile"
            name = (self.db.shikigami[p.shikigami[ref.shikigami].id].name
                    if ref.shikigami is not None else p.name)
            self._settle(f"【{'护甲' if old > 0 else '破甲'}】{name} 的"
                         f"{'护甲' if old > 0 else '破甲'}因回合开始被移除"
                         f"（{old}→0）")
            self.emit("on_shield_changed", target=ref, old=old, new=0,
                      reason="turn_start_clear", kind=kind,
                      amount=-abs(old), gained=False)

        keep_fragile = self._fragile_kept_by_enemy(self.state.players.index(p))
        old_player = p.shield
        p.shield = min(0, p.shield) if keep_fragile else 0
        if p.shield != old_player:
            _emit_cleared(Ref(player=pi), old_player)
        for i, s in enumerate(p.shikigami):
            keep_neg = keep_fragile or s.keep_fragile  # 式神级破甲保留（肿胀体质）
            old = s.shield
            if s.keep_shield:
                # 护甲保留（觉醒·兵俑）；破甲照常清除（对方有觉醒·清姬时连同保留）
                s.shield = s.shield if keep_neg else max(0, s.shield)
            else:
                s.shield = min(0, s.shield) if keep_neg else 0
            if s.shield != old:
                _emit_cleared(Ref(player=pi, shikigami=i), old)

    def _fragile_kept_by_enemy(self, pi: int) -> bool:
        """玩家 pi 的对方是否有已觉醒且带 keep_enemy_fragile 标记觉醒牌的式神在场
        （觉醒·清姬"敌方角色的破甲不会在回合开始时清除"；扫描模式同 _orb_stored）。"""
        for s in self.state.players[1 - pi].shikigami:
            if s.in_play and s.awakened is not None \
                    and "keep_enemy_fragile" in self.db.cards[s.awakened].tags:
                return True
        return False

    @staticmethod
    def _is_invocation_countdown(s: ShikigamiState) -> bool:
        """当前倒计时是否为灵咒倒计时块（attach_invocation 注册，条目 cd_block
        指向同一 EffectBlock）——回合开始批次双车道分流用（维护者定案(6)）。"""
        return s.countdown_block is not None and any(
            e.get("cd_block") is s.countdown_block for e in s.invocations)

    def _turn_start_countdown(self, p: PlayerState, pi: int) -> None:
        """回合开始阶段 step 8-9：己方式神倒计时 -1（rules.md ch12），**双车道**——
        先扣非灵咒倒计时（step 8，妖琴师/山风类），再扣灵咒倒计时（step 9
        "式神灵咒倒计时"批次，维护者定案(6)：灵咒倒计时晚于非灵咒倒计时扣减）。

        归零流程（原版先重置并刷新、再执行效果；一次型在效果后移除）见 _countdown_zero，与 countdown_delta
        动作共用。每次减少发出 on_countdown_reduced
        （original=actual=1，非卡牌来源；势类"倒计时减少时"监听挂此事件）；批次减少
        属**自然减少**（natural=True）——非"减少倒计时效果"，觉醒·山风复制不共享
        （2026-08 定案：仅卡牌/能力等效果来源共享）。
        处理顺序 = 进场顺序（entry_order 升序）且**动态取序**（答复(5)：批次非快照——
        每步重新取剩余未处理者中 entry_order 最小者；批次内进场顺序变化立即生效，
        批次内新进场者（如归零效果中的还原/结附迟钝）排在后面当轮也处理。已处理按
        （座次, 实体 id）记账：归零重置/循环型不被二次处理，同座次新实体可处理）。
        """
        processed: set[tuple[int, int]] = set()
        for inv_lane in (False, True):  # 先非灵咒车道、后灵咒车道
            while True:
                rest = [i for i in range(len(p.shikigami))
                        if (i, p.shikigami[i].id) not in processed
                        and p.shikigami[i].countdown is not None
                        and p.shikigami[i].in_play
                        and self._is_invocation_countdown(p.shikigami[i]) == inv_lane]
                if not rest:
                    break
                i = min(rest, key=lambda j: p.shikigami[j].entry_order)
                s = p.shikigami[i]
                processed.add((i, s.id))
                s.countdown -= 1
                self._visual_countdown(Ref(player=pi, shikigami=i))
                self.emit("on_countdown_reduced",
                          shikigami=Ref(player=pi, shikigami=i),
                          original=1, actual=1, by_card=False, natural=True)  # 自然减少不共享
                if s.countdown <= 0:
                    self._countdown_zero(pi, i)

    def _turn_start_charge(self, p: PlayerState, pi: int) -> None:
        """回合开始阶段：[充能]式神获得 1 点能量（不夜之火批次）。

        气绝式神能量保留且继续充能（等级 >= 1 即充，不看 in_play——in_play 含未气绝；
        召唤物离场 despawned 不充）。"""
        for i, s in enumerate(p.shikigami):
            # 气绝式神能量保留但不充能（维护者定案：气绝无能力）；复活批次先于本批次，
            # 刚复活的式神当回合立即 +1；召唤物离场 despawned 不充
            if (s.level >= 1 and not s.defeated and not s.despawned
                    and self._has_keyword(s, "charge")):
                self._gain_energy(p, i, 1)

    # ---------- 式神级倒计时框架（一名式神至多 1 个倒计时能力，新注册替换旧的） ----------

    def _clear_countdown(self, s: ShikigamiState, *, ref: Ref | None = None) -> None:
        """清除式神当前倒计时能力（被替换/形态离场/气绝/一次型生效后）。"""
        previous = s.countdown
        s.countdown = None
        s.countdown_initial = None
        s.countdown_block = None
        s.countdown_once = False
        s.countdown_source = None
        if ref is not None and previous is not None:
            self._visual_countdown(ref)

    def _register_countdown(self, s: ShikigamiState, *, initial: int,
                            block: EffectBlock | None, once: bool = False,
                            source: int | None = None, ref: Ref | None = None) -> None:
        """注册倒计时能力三要素（初值/归零效果块/是否一次型），替换当前倒计时能力。"""
        previous = s.countdown
        s.countdown = initial
        s.countdown_initial = initial
        s.countdown_block = block if block is not None else EffectBlock()
        s.countdown_once = once
        s.countdown_source = source
        if ref is not None and previous != initial:
            self._visual_countdown(ref)

    def _remove_holder_triggers(self, pi: int, si: int, kinds: tuple[str, ...]) -> None:
        holder = Ref(player=pi, shikigami=si)
        for entry in self.triggers.entries(pi):
            if entry.kind in kinds and entry.holder == holder:
                self.triggers.unregister(entry)

    def _remove_shikigami_triggers(self, pi: int, si: int) -> None:
        self._remove_holder_triggers(pi, si, ("ability",))

    def _remove_form_triggers(self, pi: int, si: int) -> None:
        self._remove_holder_triggers(pi, si, ("form",))

    def _remove_payload_trigger(self, payload, *, kind: str) -> None:
        for pi in range(len(self.state.players)):
            for entry in self.triggers.entries(pi):
                if entry.kind == kind and entry.payload is payload:
                    self.triggers.unregister(entry)

    def _register_shikigami_triggers(self, pi: int, si: int) -> None:
        self._remove_shikigami_triggers(pi, si)
        s = self.state.players[pi].shikigami[si]
        if s.awakened is not None:
            blocks = self.db.cards[s.awakened].abilities
            card_id = s.awakened
        else:
            blocks = self.db.shikigami[s.id].all_abilities
            card_id = None
        if s.despawned:
            return
        holder = Ref(player=pi, shikigami=si)
        for block in blocks:
            if block.countdown is not None:
                continue
            if s.defeated and not block.trigger_when_defeated:
                continue
            if not s.defeated and s.level < 1 and not block.trigger_when_not_in_play:
                continue
            self.triggers.register(controller=pi, kind="ability", block=block,
                                   holder=holder, source=holder, card_id=card_id)

    def _register_form_triggers(self, pi: int, si: int) -> None:
        self._remove_form_triggers(pi, si)
        s = self.state.players[pi].shikigami[si]
        if s.form is None:
            return
        holder = Ref(player=pi, shikigami=si)
        for block in self.db.cards[s.form.id].abilities:
            if block.countdown is None:
                self.triggers.register(controller=pi, kind="form", block=block,
                                       holder=holder, source=holder,
                                       card_id=s.form.id, card_uid=s.form.uid)

    def _register_invocation_triggers(self, target: Ref, invocation: dict) -> None:
        self._remove_payload_trigger(invocation, kind="invocation")
        idef = self.db.invocations.get(invocation["name"])
        if idef is None:
            return
        for block in idef.abilities:
            if block.countdown is None:
                self.triggers.register(
                    controller=target.player, kind="invocation", block=block,
                    holder=target, source=invocation.get("source"),
                    scope=invocation["name"], payload=invocation)

    def _register_delayed_trigger(self, controller: int, holder: Ref | None,
                                  delayed: dict, source: Ref | None = None,
                                  card: CardInstance | None = None) -> None:
        self.triggers.register(
            controller=controller, kind="delayed", block=delayed["block"], holder=holder,
            source=source if holder is not None else None,
            card_id=delayed.get("origin"),
            card_uid=card.uid if card is not None else None,
            scope=delayed.get("scope"), payload=delayed)

    def _register_temp_grant(self, grant: TempGrant) -> TempGrant:
        self.state.temp_grants.append(grant)
        self.triggers.register(
            controller=grant.controller, kind="temp", block=grant.block,
            holder=grant.holder, source=grant.holder,
            card_id=grant.card.id if grant.card is not None else None,
            card_uid=grant.card.uid if grant.card is not None else None,
            scope="battle" if grant.battle is not None else None, payload=grant)
        return grant

    def _register_spell_echo_trigger(self, holder: Ref, echo: dict) -> None:
        self._remove_holder_triggers(holder.player, holder.shikigami, ("spell_echo",))
        self.triggers.register(
            controller=holder.player, kind="spell_echo", block=_SPELL_ECHO_BLOCK,
            holder=holder, source=holder, payload=echo)

    def _remove_player_aura_trigger(self, aura: dict) -> None:
        self._remove_payload_trigger(aura, kind="player_aura")

    def _register_ability_countdown(self, pi: int, si: int, *, awaken: bool = False,
                                    visual: bool = False) -> None:
        """能力进场（对局开始/升至 1 级/复活）与觉醒替换：登记当前基础/觉醒能力，
        并注册其中的倒计时能力块（EffectBlock.countdown 非 None 者）。

        当前能力无倒计时块时清除原能力授予的倒计时（能力替换/离场语义）；
        形态授予的倒计时（来源 = 当前形态牌 id）不受影响。
        觉醒替换（awaken=True）且新能力无静态倒计时块时，继承原能力的动态倒计时
        （set_countdown 授予，来源 = 式神自身 id）：保留归零块与 recorded_card，
        剩余倒计时变为 1（维护者答复(10)："替换觉醒并变为倒计时1"，大天狗用）。
        """
        p = self.state.players[pi]
        s = p.shikigami[si]
        previous = s.countdown
        if s.awakened is not None:
            blocks = self.db.cards[s.awakened].abilities
            source = s.awakened
        else:
            d = self.db.shikigami[s.id]
            blocks = d.all_abilities
            source = d.id
        found = next((b for b in blocks if b.countdown is not None), None)
        if found is not None:
            if s.form is None or s.countdown_source != s.form.id:
                self._clear_countdown(s)
            self._register_countdown(s, initial=found.countdown, block=found,
                                     once=found.once, source=source)
        elif awaken and s.countdown_block is not None and s.countdown_source == s.id:
            # 继承动态倒计时并变为倒计时 1
            s.countdown = min(s.countdown, 1) if s.countdown is not None else 1
        elif s.form is None or s.countdown_source != s.form.id:
            self._clear_countdown(s)
        if visual and previous != s.countdown:
            self._visual_countdown(Ref(player=pi, shikigami=si))
        self._register_shikigami_triggers(pi, si)
        # 能力进场序号（答复(4)(6)：同事件触发按能力进场顺序排序；对局开始/升级/
        # 复活/觉醒替换/变形与还原均经本路径重新记录）
        s.ability_entry["ability"] = self.state.next_ability_seq()
        # 能力进场事件（对局开始/升至 1 级/复活/觉醒替换/变形与还原均经本路径）：
        # 供"能力进场时登记"类能力监听（萤草形态光环——scope="ability" 卡牌光环）
        self.emit("on_ability_enter", player=pi, shikigami=si,
                  target=Ref(player=pi, shikigami=si))

    def _clear_ability_card_auras(self, p: PlayerState, pi: int, si: int) -> None:
        """能力离场（气绝/变形/离场/觉醒替换旧能力）：移除该座次能力授予的
        scope="ability" 卡牌光环（萤草基础/觉醒的形态牌[瞬发]光环）与
        scope="ability" 灵咒修饰条目（inv_mod，大岳丸"八尺琼曲玉结附于大岳丸时
        效果+1/翻倍"——能力进场经 on_ability_enter 注册，本通道统一离场清除）。"""
        p.card_auras[:] = [a for a in p.card_auras
                           if not (a.get("scope") == "ability" and a.get("holder") == [pi, si])]
        for card in p.hand:
            self._sync_hand_triggers(p, card)
        mods = p.ext.get("inv_mod")
        if mods:
            kept = [m for m in mods
                    if not (m.get("scope") == "ability" and m.get("holder") == [pi, si])]
            if len(kept) != len(mods):
                p.ext["inv_mod"] = kept
                self._refresh_invocation_mods(pi)

    def _countdown_block_for(self, source: int) -> EffectBlock | None:
        """按倒计时来源 id 找回对应的倒计时能力块（countdown_history 重放用，大合奏）。

        基础=式神 id（式神定义的静态倒计时块）；觉醒=觉醒牌 id（觉醒能力块中的
        倒计时块）；形态=形态牌 id（countdown_effects）。找不回返回 None（跳过）。
        """
        d = self.db.shikigami.get(source)
        if d is not None:
            return next((b for b in d.all_abilities if b.countdown is not None), None)
        cdef = self.db.cards.get(source)
        if cdef is not None:
            block = next((b for b in cdef.abilities if b.countdown is not None), None)
            return block if block is not None else cdef.countdown_effects
        return None

    def _countdown_zero(self, pi: int, si: int) -> None:
        """归零入口的轻量递归计数；与事件/效果入口共用 MAX_EVENT_CHAIN。"""
        depth = getattr(self, "_countdown_depth", 0)
        if depth >= MAX_EVENT_CHAIN or getattr(self, "_event_loop_blocked", False):
            self._event_loop_blocked = True
            shiki = self.state.players[pi].shikigami[si]
            if shiki.countdown_initial is not None:
                shiki.countdown = shiki.countdown_initial
                self._visual_countdown(Ref(player=pi, shikigami=si))
            self._settle("倒计时归零的递归结算达到上限，已终止本次循环")
            return
        self._countdown_depth = depth + 1
        shiki = self.state.players[pi].shikigami[si]
        try:
            self._countdown_zero_inner(pi, si)
        finally:
            self._countdown_depth = depth
            if (shiki.countdown is not None and shiki.countdown <= 0
                    and shiki.countdown_initial is not None):
                shiki.countdown = shiki.countdown_initial
                self._visual_countdown(Ref(player=pi, shikigami=si))

    def _countdown_zero_inner(self, pi: int, si: int) -> None:
        """倒计时归零流程（rules.md ch12；回合开始批次与 countdown_delta 共用）。

        1. 倒计时 ≤ 0 且仍持有循环型能力 → 先重置为初值并立即刷新小卡，再执行归零块；
           一次型仍在归零块后移除。递归事件由 emit 的 MAX_EVENT_CHAIN 统一截断。
        2. **例外：灵咒一次型（once）倒计时在归零块之前先移除灵咒本体**（定案(1)：
           移除眩晕早于发起攻击；定案(9)：移除全部同名条目——移除经 _remove_invocation
           一并清除倒计时注册，故其归零块结算时倒计时已为 None；无 steps 的纯移除
           灵咒同样走此分支）。
        3. 生效后向 p.ext["countdown_history"] 追加来源 id（基础=式神 id /
           觉醒=觉醒牌 id / 形态=形态牌 id；大合奏、风韵雅乐用）。
        """
        if (getattr(self, "_event_loop_blocked", False)
                or getattr(self, "_event_chain_depth", 0) >= MAX_EVENT_CHAIN
                or getattr(self, "_settlement_depth", 0) >= MAX_EVENT_CHAIN):
            # emit 被截断后，调用方仍可能继续执行到归零入口；此处必须同步终止。
            self._settle("倒计时归零的递归结算达到上限，已终止本次循环")
            return
        p = self.state.players[pi]
        s = p.shikigami[si]
        block, once, initial, source = (s.countdown_block, s.countdown_once,
                                        s.countdown_initial, s.countdown_source)
        invocation_once = block is not None and once and any(
            e.get("cd_block") is block for e in s.invocations)
        if block is not None and (block.steps or invocation_once):
            if not once and s.countdown_block is block:
                # 原版顺序：循环型先重置并立即刷新小卡，再执行归零效果。
                s.countdown = initial
                self._visual_countdown(Ref(player=pi, shikigami=si))
            card = s.form if (s.form is not None and s.form.id == source) else None
            cname = f"（【{self.db.cards[card.id].name}】）" if card is not None else ""
            self._settle(f"【倒计时】{self.db.shikigami[s.id].name} 的倒计时归零，效果生效{cname}")
            proc = self._stat_event(Ref(player=pi, shikigami=si))
            proc["v"] = "countdown_proc"
            self.state.timeline.append(proc)
            # 倒计时能力生效时（即时时机）：先于归零块结算——烈/刚/斩类监听授予的
            # 增益/关键字赶上归零块发起的攻击（斩经 next_battle 通道绑定该次战斗）
            self.emit("on_countdown_proc",
                      shikigami=Ref(player=pi, shikigami=si), source=source, once=once)
            if once:
                # 灵咒一次型倒计时（迟钝"生效后移除"）：**先移除灵咒再结算归零块**
                # （维护者定案(1)："移除眩晕应早于发起攻击"——移除含解除灵咒眩晕、
                # 经 _remove_invocation 一并清除倒计时注册）；多条同名灵咒并存时
                # 移除该式神上全部同名条目（定案(9)："倒计时生效时会移除全部迟钝"）
                names = {e["name"] for e in s.invocations
                         if e.get("cd_block") is block}
                for e in list(s.invocations):
                    if e["name"] in names:
                        self._remove_invocation(s, e, reason="倒计时生效",
                                                ref=Ref(player=pi, shikigami=si))
            horizon = self._resolve_block(block, ExecContext(
                controller=pi, source=Ref(player=pi, shikigami=si), card=card,
                is_ability=True))  # 倒计时效果属式神能力（贯通继承判定）
            # 能力块延时界（2026-08 定案）：块内减少倒计时引起的觉醒·山风复制等
            # 延时效果在本能力块结算完成后执行（不冲刷外层卡牌级延时项）
            self._drain_horizon(horizon)
            if source is not None:
                p.ext.setdefault("countdown_history", []).append(source)
        if block is not None and once and s.countdown_block is block:
            # 一次型在归零块后移除；循环型已在归零块前重置并刷新。
            self._clear_countdown(s)
            self._visual_countdown(Ref(player=pi, shikigami=si))

    def _revive(self, p: PlayerState, pi: int, i: int, source: Optional[Ref] = None, reason: str = "倒计时") -> None:
        """复活一名己方式神（倒计时归零/复活类 op 共用）：先检查 no_revive，
        气绝变形实体按 defeat_origin 还原，再回满生命、重注册能力并发复活事件。"""
        s = p.shikigami[i]
        if not self._can_revive(s):
            return
        restore_invocations = s.defeat_origin is not None
        if s.defeat_origin is not None:
            original = ShikigamiState.model_validate(s.defeat_origin)
            original.entry_order = max(x.entry_order for x in p.shikigami) + 1
            p.shikigami[i] = original
            self._log(f"{self.db.shikigami[s.id].name} 还原为 "
                      f"{self.db.shikigami[original.id].name}")
            s = original
        s.defeated = False
        s.revive_countdown = 0
        s.health = s.max_health
        revive = self._stat_event(Ref(player=pi, shikigami=i))
        revive["v"] = "revive"
        self.state.timeline.append(revive)
        self._register_ability_countdown(pi, i, visual=True)  # 能力进场：复活重新注册倒计时能力
        if restore_invocations:
            for invocation in s.invocations:
                invocation["ability_seq"] = self.state.next_ability_seq()
                self._register_invocation_triggers(Ref(player=pi, shikigami=i), invocation)
        self._log(f"{self.db.shikigami[s.id].name} 复活")
        self._settle(f"【复活】{self.db.shikigami[s.id].name} 复活（生命回满 {s.max_health}）")
        # 委托账本：己方复活计数（一切复活含倒计时自然复活都计；shareable=False）
        self._quest_tick(pi, "revive", shareable=False)
        self.emit("on_shikigami_revived",
                  shikigami=Ref(player=pi, shikigami=i), source=source, reason=reason)

    def _turn_start_revive(self, p: PlayerState, pi: int) -> None:
        """回合开始阶段 step 3：已气绝己方式神倒计时 -1，归零复活。"""
        for i, s in enumerate(p.shikigami):
            if s.defeated and not s.despawned and s.level >= 1:
                if not self._can_revive(s):
                    if s.defeat_origin is not None:
                        s.revive_countdown = 0
                    continue
                s.revive_countdown -= 1
                self._visual_countdown(Ref(player=pi, shikigami=i),
                                       revive_pending=s.revive_countdown <= 0)
                if s.revive_countdown <= 0:
                    self._revive(p, pi, i)

    def _turn_start_gain_orb(self, p: PlayerState, first: bool, pi: int) -> None:
        """回合开始阶段 steps 4-5：鬼火重置为 0 再获得；emit on_orb_changed。

        觉醒·青行灯（觉醒牌 tags 含 orb_store）：鬼火不清除，储存累加、封顶 4 点
        （"你的鬼火不会自动清除，最大可储存 4 点"——超出 4 点的部分被清除）。
        """
        cfg = self.config
        gain = cfg.first_turn_orb if first else self.cfg(pi, "orb_per_turn")
        if cfg.orb_cap is not None:
            gain = min(gain, cfg.orb_cap)
        old_orb = p.orb
        if self._orb_stored(p):
            p.orb = min(4, p.orb + gain)
        else:
            p.orb = 0
            p.orb += gain
        if p.orb != old_orb:
            self.emit("on_orb_changed", player=pi, old=old_orb, new=p.orb, reason="回合开始")

    def _orb_stored(self, p: PlayerState) -> bool:
        """该玩家是否有已觉醒且带 orb_store 标记觉醒牌的式神在场（鬼火储存）。"""
        for s in p.shikigami:
            if s.in_play and s.awakened is not None \
                    and "orb_store" in self.db.cards[s.awakened].tags:
                return True
        return False

    def _turn_start_schedule_retreat(self, p: PlayerState) -> int | None:
        """回合开始阶段 step 6：登记战斗区非召唤物式神延时移回（召唤物留在战斗区）。

        扎根（结附形态的 tags 含 no_retreat）："己方回合开始时不会从战斗区移回
        准备区"——不登记移回，该式神留在战斗区。"""
        if p.combat_index is not None:
            s = p.shikigami[p.combat_index]
            if s.kind != "summon":
                if s.form is not None and "no_retreat" in self.db.cards[s.form.id].tags:
                    return None  # 扎根：本回合开始不移回
                return p.combat_index
        return None

    def _turn_start_reset_assaults(self, p: PlayerState, pi: int) -> None:
        """回合开始阶段 step 10：重置出击次数与瞬发名额；emit on_assaults_changed。"""
        old_assaults = p.assaults_left
        p.assaults_left = 1
        for q in self.state.players:
            q.fast_used = False
        if p.assaults_left != old_assaults:
            self.emit("on_assaults_changed", player=pi, old=old_assaults, new=p.assaults_left, reason="回合开始")

    def _turn_start_draw(self, p: PlayerState, pi: int) -> None:
        """回合开始阶段 step 14：抽 1（后手第 1 回合也抽；先手从第 2 回合开始抽）。

        reason="turn_start" 贯通抽牌事件——明心（一次性 draw_cancel_once 牌手能力，
        "回合开始的通常抽牌在'抽牌前'终止"，全卡盘点(13)）与觉醒·书翁（deck_out_burn
        牌手级永久能力）均为抽牌事件"抽牌前"挂点的触发+终止（答复(4)，见
        `_draw_terminate`）。"""
        if not (p.turn_count > 1 or self.state.active == 1):
            return
        self.draw_cards(pi, self.cfg(pi, "draw_per_turn"), reason="turn_start")

    def _has_upgrade_target(self, p: PlayerState) -> bool:
        """当前玩家是否还有可升级的式神（用于自动判断升级阶段是否可跳过）。

        气绝或眩晕不影响升级资格（仍可升级）。
        """
        return any(
            s.kind != "summon" and not s.despawned
            and s.level < self.config.max_level
            for s in p.shikigami
        )

    def _upgrade_phase(self, p: PlayerState) -> None:
        """式神升级阶段：按规则赋予本回合升级机会。

        后手第 3 回合 / 先手第 7 回合各 +1 次（当回合共 2 次）。
        升级阶段本身只赋予机会，不自动升级；玩家通过 upgrade 指令消耗机会。
        当配置 auto_skip_upgrade=True 时（测试便利），不赋予机会并直接进入主要阶段。
        若本回合虽然有机会但已没有可升级的目标，也自动进入主要阶段。
        """
        cfg = self.config
        if cfg.auto_skip_upgrade:
            p.upgrades = 0
            return
        p.upgrades = 1
        e_first, e_second = cfg.extra_upgrade_turns
        pi = self.state.active
        if (pi == 0 and p.turn_count == e_first) or (pi == 1 and p.turn_count == e_second):
            p.upgrades += 1
        if p.upgrades > 0 and not self._has_upgrade_target(p):
            p.upgrades = 0

    # ==================== 伤害 / 抽牌 / 气绝（动作层共用管线） ====================

    def _spell_damage(self, ctx: ExecContext) -> bool:
        """法术伤害判定（答复(7)）：伤害来自法术牌的效果（ctx.card 为法术牌且非能力
        来源）。法术伤害 ≠ 非战斗伤害——式神能力（基础/觉醒/形态/延迟）伤害不算。
        返回 True 时经 deal_to_* 的 spell 构造标记把伤害事件 kind 归为 "spell"
        （_DamageEvent.__post_init__ 折叠）。"""
        return (ctx.card is not None and not ctx.is_ability
                and self.db.cards[ctx.card.id].card_type == "spell")

    def _ability_piercing(self, ctx: ExecContext) -> bool:
        """能力伤害的贯通继承：仅当伤害来自式神能力（is_ability：基础/觉醒/形态/延迟能力）
        且来源式神具有贯通时成立；卡牌效果伤害不继承（terminology.md「贯通」）。
        幻境能力伤害另读触发来源幻境实体（ctx.field）的贯通关键字（星轨[贯通]——
        幻境实体关键字 channel，与来源式神是否持贯通无关）。"""
        if ctx.field is not None and "piercing" in ctx.field.keywords:
            return True
        if not ctx.is_ability or ctx.source is None or ctx.source.shikigami is None:
            return False
        s = self.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
        return self._has_keyword(s, "piercing")

    def deal_to_shikigami(self, ref: Ref, amount: int, source: Ref | None,
                          *, kind: str = "effect", piercing: bool = False,
                          spell: bool = False, converted: bool = False,
                          card: CardInstance | None = None) -> int:
        """对式神造成伤害（单事件伤害队列，走完整伤害事件流程）；返回实际造成伤害值。"""
        return self._run_damage_queue([_DamageEvent(source=source, victim=ref,
                                                    amount=amount, kind=kind, piercing=piercing,
                                                    spell=spell, converted=converted,
                                                    card=card)])

    def deal_to_player(self, player_index: int, amount: int, source: Ref | None,
                       *, kind: str = "effect", spell: bool = False,
                       converted: bool = False, card: CardInstance | None = None) -> int:
        """对牌手造成伤害（单事件伤害队列，走完整伤害事件流程）；返回实际造成伤害值。"""
        return self._run_damage_queue([_DamageEvent(source=source, victim=Ref(player=player_index),
                                                    amount=amount, kind=kind, spell=spell,
                                                    converted=converted, card=card)])

    def _run_damage_queue(self, events: list[_DamageEvent],
                          defer_defeats: list[tuple[Ref, Ref | None, str]] | None = None,
                          visual_group=None) -> int:
        """伤害事件队列：并行伤害、贯通溢出、伤害合并都在同一队列结算（rules.md 第五章）。
        返回本队列实际造成的伤害合计（扣减生命口径，巨浪"每造成 1 点伤害"统计用）。

        每个事件依次经过时点批次：造成伤害前（穿刺）→ 伤害开始时 → 贯通修正 → 护甲计算前0/1（屏障）→
        护甲计算 → 护甲计算后 → 扣减生命前/前3 → 合并 → 扣减生命（不屈）→ 伤害后。队列清空后按受伤顺序
        生成气绝事件（rules.md 第五章步骤11）；defer_defeats 给出时改为把受伤者追加到该列表、
        由调用方延后统一结算（随机分配伤害：气绝事件按延时时机在效果结束后结算）。
        """
        if visual_group is None:
            self._visual_group_seq += 1
            visual_group = self._visual_group_seq
        stat_group = f"{visual_group}:stat"
        visual_stats: list[dict] = []
        for event in events:
            event.visual_group = visual_group
        dq: deque[_DamageEvent] = deque(events)
        victims: list[tuple[Ref, Ref | None, str]] = []  # (受伤式神, 来源, 气绝原因) 按受伤顺序
        total_dealt = 0  # 本队列实际造成的伤害合计（巨浪"每造成 1 点伤害"统计口径）
        self._settle("—— 伤害结算开始 ——")
        visual_start = len(self.state.timeline)
        shield_stats: list[dict] = []
        self._damage_shield_visuals.append((shield_stats, visual_group))
        try:
            while dq:
                ev = dq.popleft()
                try:
                    self._damage_event_flow(ev, dq, victims, visual_stats)
                finally:
                    if ev.victim.shikigami is not None:
                        shiki = self.state.players[ev.victim.player].shikigami[ev.victim.shikigami]
                        shiki.immunities[:] = [
                            entry for entry in shiki.immunities
                            if entry.get("damage_event") != id(ev)]
                if self._redirect_spawned:
                    # 转移类能力（redirect_damage_to_self）在 on_after_shield 批次生成的
                    # 新事件：原事件已终止（amount 归零），新事件插入队列最前优先结算
                    for new_ev in reversed(self._redirect_spawned):
                        dq.appendleft(new_ev)
                    self._redirect_spawned.clear()
                total_dealt += ev.dealt
                if self.state.pending_end or self.state.winner is not None:
                    return total_dealt  # 牌手气绝：终止剩余伤害、数值刷新与气绝事件
        finally:
            self._damage_shield_visuals.pop()
            self.state.timeline[visual_start:visual_start] = shield_stats
        # 全部伤害数字结束后，再并行刷新本波各目标的小卡/牌手数值。
        self.state.timeline.extend(visual_stats)
        for ref, source, reason in victims:
            if defer_defeats is not None:
                defer_defeats.append((ref, source, reason))
            elif self._damage_insert_frames:
                # 伤害插入帧生效期间（风神一扇/引燃，裁决(7)(9)）：气绝事件延后到下一次
                # 队列排水后统一生成——插入效果（移动/牌手伤害）触发的延时能力先结算
                self._deferred_defeats.append((ref, source, reason))
            else:
                self.check_defeated(ref, source=source, reason=reason,
                                    visual_group=visual_group)
        self._settle("—— 伤害结算结束 ——")
        return total_dealt

    def _emit_damage_batch(self, name: str, ev: _DamageEvent) -> None:
        """伤害时点批次（即时时机）；payload 携带 damage 可变对象供监听者修改伤害值。
        battle 键供战斗绑定的临时触发（二帚流"伤害改为1"类 on_damage_start
        挂账）按本战斗过滤。"""
        self.emit(name, damage=ev, victim=ev.victim, source=ev.source,
                  amount=ev.amount, kind=ev.kind, piercing=ev.piercing,
                  battle=self._battle_stack[-1] if self._battle_stack else None)

    def _damage_double_modifiers(self, ev: _DamageEvent) -> None:
        """"扣减生命前2"伤害翻倍修饰（[暴击] 时机锚点，裁决(3)；terminology.md 登记）。

        [暴击]关键字本体（critical）的伤害类型不限、反击同享；破魔标记装配的
        ev.crit_pierce 只来自非反击攻击门控。多来源共存不叠加。

        贯通路径在贯通修正批次提前执行（贯通分配按翻倍后口径）。是否可执行由
        before_health_done 决定：非贯通转移后仍可执行尚未进行的暴击；贯通溢出或
        已提前执行的转移事件不得再次翻倍。
        """
        has_crit = ev.crit_pierce
        if not has_crit and ev.source is not None and ev.source.shikigami is not None:
            src_s = self.state.players[ev.source.player].shikigami[ev.source.shikigami]
            has_crit = self._has_keyword(src_s, "critical")
        if has_crit:
            ev.amount *= 2
            self._log(f"暴击：本次伤害翻倍至 {ev.amount} 点")

    def _damage_before_health_batches(self, ev: _DamageEvent) -> None:
        """翻倍、基础修正与最终修正；同一伤害链上至多执行一次。"""
        if ev.before_health_done:
            return
        self._damage_double_modifiers(ev)
        self._emit_damage_batch("on_before_health", ev)
        self._emit_damage_batch("on_before_health_3", ev)
        ev.before_health_done = True

    def _spawn_redirect(self, ev: _DamageEvent, new_victim: Ref, uid: str) -> None:
        """伤害目标转移（定案"转移链"；redirect_damage_to_self 动作调用）：生成等量、
        同来源、同原因、同属性（无[贯通]）的新伤害事件，从"护甲计算前0"开始结算，
        转移链延长 uid；新事件挂起到 _redirect_spawned，由 _run_damage_queue 统一
        插入队列最前。原伤害事件由调用方归零终止（每次只单个触发——归零断点使同
        批次其余优先级≥2 转移块不再处理）。新目标已标记气绝/濒死时新事件在管线
        入口被拦截、不造成实际伤害，但原事件照常终止（定案备注）。"""
        self._redirect_spawned.append(_DamageEvent(
            source=ev.source, victim=new_victim, amount=ev.amount, kind=ev.kind,
            is_counter=ev.is_counter, converted=ev.converted, start="pre_shield_0",
            redirect_chain=ev.redirect_chain | {uid}, card=ev.card,
            crit_pierce=ev.crit_pierce, before_health_done=ev.before_health_done))

    def _damage_event_flow(self, ev: _DamageEvent, dq: deque[_DamageEvent],
                           victims: list[tuple[Ref, Ref | None, str]],
                           visual_stats: list[dict]) -> None:
        p = self.state.players[ev.victim.player]
        s = p.shikigami[ev.victim.shikigami] if ev.victim.shikigami is not None else None
        if ev.amount <= 0:
            return  # 伤害值不大于 0：终止结算
        if s is not None and (s.defeated or s.despawned or s.dying):
            # 觉醒·樱花妖伪关键字 damage_defeated_countdown 的管线伤害通道（定案(2)
            # 飘零之舞攻击气绝敌方式神等直进管线的战斗伤害；damage 动作在动作层
            # 拦截气绝目标，不到此处）：来源在场持该能力时，对**敌方**气绝式神的
            # 伤害改为气绝倒计时 +1（不再视为伤害）；无授权则拦截空过
            if (s.defeated and not s.despawned and not s.dying and s.level >= 1
                    and ev.source is not None and ev.source.shikigami is not None
                    and ev.source.player != ev.victim.player):
                src0 = self.state.players[ev.source.player] \
                    .shikigami[ev.source.shikigami]
                if src0.in_play and self._has_keyword(src0, "damage_defeated_countdown"):
                    s.revive_countdown += 1
                    self._visual_countdown(ev.victim)
                    self._settle(f"【倒计时】{self.db.shikigami[s.id].name} 气绝倒计时 +1"
                                 f"（现 {s.revive_countdown}，伤害转化）")
            return  # 气绝/离场/濒死者不受伤害
        if s is None and p.defeated:
            return  # 气绝的牌手不再受到伤害
        # 干扰投掷禁伤（定案(7)：结附己方牌手的一回合效果——玩家 ext
        # ["no_damage_vs_inv"] 为 append 列表，条目 {"value": 灵咒名, "ref": [pi, 座次]}
        # 限定来源式神；该式神气绝/复活不丢失）：来源命中条目且受害者结附该灵咒时
        # 伤害无效——早期终止（一切伤害类型；"结附'鸮之守护'的式神"不限灵咒来源，
        # 维护者定案按字面）
        if ev.source is not None and ev.source.shikigami is not None and s is not None:
            for pl in self.state.players:
                for e in pl.ext.get("no_damage_vs_inv", []):
                    if e.get("ref") == [ev.source.player, ev.source.shikigami] and \
                            any(inv["name"] == e.get("value") for inv in s.invocations):
                        src0 = self.state.players[ev.source.player] \
                            .shikigami[ev.source.shikigami]
                        self._log(f"{self.db.shikigami[src0.id].name} 不能对结附"
                                  f"【{e['value']}】的式神造成伤害，本次伤害无效")
                        return
        # 毒蚀转化已移至"护甲计算前1"锚点（全卡盘点(6)，见下方批次）；此处仅余
        # 清姬伤害转化（基础/觉醒共用，伪关键字 damage_to_fragile 永久通道——先天关键字
        # 按永久类别入列，死亡不清）：来源式神持标记且受伤者无破甲 → 伤害事件生成点
        # 全额转化为等量破甲（不再视为伤害：无扣减/气绝/吸血/on_damage）
        if (not ev.converted and ev.source is not None and ev.source.shikigami is not None
                and self._has_keyword(
                    self.state.players[ev.source.player].shikigami[ev.source.shikigami],
                    "damage_to_fragile")):
            holder0 = s if s is not None else p
            if holder0.shield >= 0:
                self._change_shield(ev.victim, ev.amount, "清姬", kind="fragile",
                                    source=ev.source)
                self._log(f"伤害转化为 {ev.amount} 点破甲（清姬）")
                return
        # 批次 1：造成/受到伤害开始时（即时时机）；流程起点晚于本批次的事件
        # （start != "full"：贯通溢出/伤害目标转移的新事件）跳过批次 0/1
        if ev.start == "full":
            # 批次 0：造成伤害前（即时时机）——穿刺（来源关键字）在此生效：移除目标
            # 的所有护甲/屏障，与本次伤害是否最终生效（免疫/归零/屏障）无关；适用于
            # 任意来源的伤害，含非战斗伤害（terminology.md「穿刺」；贯通溢出事件跳过本批次）
            self._emit_damage_batch("on_before_damage", ev)
            if ev.source is not None and ev.source.shikigami is not None:
                src = self.state.players[ev.source.player].shikigami[ev.source.shikigami]
                if self._has_keyword(src, "pierce"):
                    holder = s if s is not None else p
                    if holder.shield > 0:
                        self._change_shield(ev.victim, -holder.shield, "穿刺")
                    if s is not None:
                        while self._has_keyword(s, "barrier"):
                            self._remove_keyword(s, "barrier")
                # 仅护甲穿刺（保留伪关键字变体）：同批次、同"与伤害是否生效无关"语义，
                # 只清正值护甲（破甲为负值本就不动），不移除屏障
                if self._has_keyword(src, "pierce_armor"):
                    holder = s if s is not None else p
                    if holder.shield > 0:
                        self._change_shield(ev.victim, -holder.shield, "穿刺（仅护甲）")
            self._emit_damage_batch("on_damage_start", ev)
            # 破魔标记：仅来源式神的非反击战斗攻击命中带标记者时获得[暴击][贯通]。
            if (s is not None and s.ext.get("crit_pierce_mark")
                    and ev.kind == "combat" and not ev.is_counter
                    and ev.source is not None and ev.source.shikigami is not None):
                ev.crit_pierce = True
                ev.piercing = True
            if ev.amount <= 0 or (s is not None and s.defeated):
                return
        skip_shield_calc = False
        skip_before_health = False
        # 批次 2：贯通修正（非反击伤害、伤害原因具有贯通、受伤者是式神；
        # 反击例外——本战斗登记 counter_piercing 的反击伤害同样走贯通修正，rules.md 第五章步骤3）；
        # 转移新事件（start="pre_shield_0"）跳过本批次——"无[贯通]"语义（贯通不随转移继承）。
        # 裁决(3) 次序：先额外一次护甲计算 → 提前执行"扣减生命前"系列时机（含扣减
        # 生命前2 的[暴击]/义道翻倍，后续不再重复）→ 贯通伤害分配（翻倍后口径）
        if ev.piercing and ev.start != "pre_shield_0" and s is not None and (
                not ev.is_counter or ev.crit_pierce
                or any(b in self._battle_counter_piercing for b in self._battle_stack)):
            skip_shield_calc = True
            if s.shield > 0:
                absorbed = min(s.shield, ev.amount)
                ev.amount -= absorbed
                self._change_shield(ev.victim, -absorbed, "贯通修正")
                if ev.amount == 0:
                    self._visual_damage_zero(ev)
            # 提前结算"扣减生命前"批次，后续不再结算该批次
            self._damage_before_health_batches(ev)
            skip_before_health = True
            if ev.amount <= 0:
                return
            if ev.amount > s.health:
                # 贯通分配（翻倍后口径）：伤害值改为当前生命，溢出量以同来源同原因
                # 新事件加入本队列（start="pre_shield_2"：从"护甲计算前2"开始——
                # 跳过伤害开始时/贯通修正/翻倍修饰，扣减生命前系列亦不重复执行，
                # 因此溢出伤害不会再次因[暴击]翻倍，裁决(3)）
                ev.pre_pierce_amount = ev.amount  # 贯通分配前原始伤害值快照（光影口径）
                overflow = ev.amount - s.health
                ev.amount = s.health
                dq.append(_DamageEvent(source=ev.source, victim=Ref(player=ev.victim.player),
                                       amount=overflow, kind=ev.kind,
                                       is_counter=ev.is_counter,
                                       start="pre_shield_2", card=ev.card,
                                       crit_pierce=ev.crit_pierce,
                                       before_health_done=ev.before_health_done,
                                       visual_group=ev.visual_group))
        # 护甲计算前0：面灵气基础/觉醒的派系增减伤锚点；转移新事件由此进入。
        self._emit_damage_batch("on_pre_shield_0", ev)
        if ev.amount <= 0:
            return
        # 护甲计算前1（汤盆冲撞[增强]"此牌伤害翻倍"时机锚点，terminology.md 登记）：
        # ①森罗之阵贯通分段保护归零（pre_shield_zero 标记，裁决(4)：贯通修正在前的
        # 额外护甲计算已扣护甲、翻倍后口径的贯通分配已生成溢出事件，此处将命中式神
        # 本人的伤害改为 0——仅保护式神不保护牌手）→ ②on_pre_shield_1 批次（森罗之阵②
        # "有护甲且伤害>护甲则改为护甲值"挂点；转移新事件 start="pre_shield_0" 从更晚的
        # 护甲计算前0 进入，跳过本锚点）→ ③来源卡牌实例带 double_damage 修饰
        # （conditional_mods 装配写入）时伤害值翻倍；③限原始事件（start="full"）——
        # 转移新事件从"护甲计算前0"开始、贯通溢出从"护甲计算前2"开始，均晚于本锚点
        # （裁决(3)），不再判定
        if ev.start != "pre_shield_0":
            if ev.pre_shield_zero and ev.amount > 0:
                ev.amount = 0
                self._log(f"{self.db.shikigami[s.id].name} 的森罗之阵挡下了本次伤害")
                self._visual_damage_zero(ev)
                return
            # 毒蚀转化（全卡盘点(6)）：鸩参与（作为来源或受伤者）的战斗伤害在
            # "护甲计算前1"转化为等量破甲——受伤者改为获得等量破甲、伤害值改为 0
            # （不再视为伤害：无扣减/气绝/吸血/on_damage）；转化后获得的破甲事件的
            # 来源/执行者 = 原伤害来源（鸩造成伤害时=鸩，鸩受伤时=对方式神）。
            # 早于"护甲计算后"的伤害量修正/伤害转移；converted=True 的事件
            # （碧羽散华破甲→伤害的嵌套事件）不再转化，防止转化类效果来回循环。
            conv = next((self._battle_convert[b] for b in reversed(self._battle_stack)
                         if b in self._battle_convert), None)
            if (conv is not None and not ev.converted and ev.kind == "combat"
                    and (ev.source == conv or ev.victim == conv)):
                self._change_shield(ev.victim, ev.amount, "毒蚀", kind="fragile",
                                    source=ev.source)
                self._log(f"伤害转化为 {ev.amount} 点破甲（毒蚀）")
                return
            self._emit_damage_batch("on_pre_shield_1", ev)
            if ev.amount <= 0:
                return  # 护甲计算前1 批次将伤害归零（森罗之阵②等）：终止结算
        if ev.start == "full" and ev.card is not None \
                and ev.card.mods.get("double_damage") and ev.amount > 0:
            ev.amount *= 2
            self._log(f"【{self.db.cards[ev.card.id].name}】的伤害翻倍至 {ev.amount} 点")
        # 批次 3：护甲计算前（批次 3 = 关键字"屏障"）；持伤害转移挂账（damage_redirects）
        # 时屏障不消耗——该伤害将在护甲计算后转移给牌手（答复(5) 批次 2 挂点）
        self._emit_damage_batch("on_before_shield", ev)
        if s is not None and ev.amount > 0 and "barrier" in s.one_shot_keywords \
                and not s.ext.get("damage_redirects"):
            ev.amount = 0
            self._consume_one_shot_keyword(s, "barrier")
            self._log(f"{self.db.shikigami[s.id].name} 的屏障抵消了伤害")
            self._visual_damage_zero(ev)
        if ev.amount <= 0:
            return
        # 批次 4：护甲计算——破甲（shield < 0）：移除并增加等量伤害；护甲（> 0）：吸收
        if not skip_shield_calc:
            holder = s if s is not None else p
            if holder.shield < 0:
                fragile = -holder.shield
                ev.amount += fragile
                ev.fragile = fragile  # 记账：破甲受伤即消耗，on_damage 时目标已无破甲
                self._change_shield(ev.victim, holder.shield, "破甲计算", kind="fragile")
                self._log(f"破甲使本次伤害增加 {fragile} 点")
            elif holder.shield > 0:
                absorbed = min(holder.shield, ev.amount)
                ev.amount -= absorbed
                self._change_shield(ev.victim, -absorbed, "护甲计算")
                if ev.amount == 0:
                    self._visual_damage_zero(ev)
            if ev.amount <= 0:
                return  # 护甲完全吸收：终止结算
        # 批次 5：护甲计算后（伤害转移/改为非伤害能力锚点；优先级分层见 EffectBlock.priority）
        self._emit_damage_batch("on_after_shield", ev)
        if ev.amount <= 0:
            return  # 改非伤害类效果（优先级 1）把余量归零：原伤害事件终止，转移不再处理
        # 伤害转移（血蝠之盾"下一次将受到的伤害改由其牌手承受"，ext["damage_redirects"]
        # 挂账）：挂点 = 护甲计算后批次优先级 2（rules.md 第五章步骤6②——①类监听者
        # （on_after_shield）先结算再转移）：消耗一层挂账，以受伤者的牌手为受伤者、
        # 护甲计算后余量为伤害值重新结算该伤害事件。新事件语义（定案"转移链"）：
        # 等量、同来源、同原因、同属性（无[贯通]），从"护甲计算前0"（on_pre_shield_0）
        # 开始结算——穿刺/贯通修正不再判定；扣减生命前批次按 before_health_done
        # 继承，避免贯通已提前执行的暴击重复翻倍（免疫判定后移至本批次优先级 3，
        # 新事件对最终受伤者照常判定）；转化与气绝保护仍先行。
        # 挂账消耗式（pop 一层）天然有界，不占用转移链身份（链照旧继承）；伤害类别不限；
        # 原受伤者的屏障不因持挂账而消耗，其护甲先参与计算
        if s is not None and s.ext.get("damage_redirects"):
            s.ext["damage_redirects"].pop(0)
            self._log(f"{self.db.shikigami[s.id].name} 将受到的伤害改由 {p.name} 承受")
            dq.appendleft(_DamageEvent(source=ev.source,
                                       victim=Ref(player=ev.victim.player),
                                       amount=ev.amount, kind=ev.kind,
                                       is_counter=ev.is_counter,
                                       converted=ev.converted,
                                       start="pre_shield_0",
                                       redirect_chain=ev.redirect_chain,
                                       crit_pierce=ev.crit_pierce,
                                       before_health_done=ev.before_health_done,
                                       card=ev.card))
            return
        # 免疫判定（定案"免疫只看最终受伤者"：挂点 = 护甲计算后批次**优先级 3**——
        # 改非伤害（优先级 1）/伤害转移（优先级 2，含挂账转移）全部结算完、伤害事件
        # 未被终止/归零之后，对**最终受伤者**判定其全部免疫条目；屏障/护甲计算/
        # 贯通修正均先于免疫参与计算。免疫则伤害归零终止。普通事件与转移新事件
        # （start="pre_shield_0"，从护甲计算前0 进入）均走到此点——转移后的伤害可被
        # 最终受伤者免疫拦截（血蝠之盾→牌手免疫场景适用）
        # 作用域战斗伤害免疫：仅免疫 combat（攻击与反击同 kind，裁决三类化），
        # 且须命中授予时指定的作用域
        if ev.kind == "combat" and s is not None and self._combat_immune(s):
            self._log(f"{self.db.shikigami[s.id].name} 免疫了本次战斗伤害")
            self.state.timeline.append({"k": "v", "v": "immune", "p": ev.victim.player,
                                        "s": ev.victim.shikigami, "g": ev.visual_group})
            return
        # 非战斗伤害免疫（觉醒·山童类；条目 {"kind": "effect", "from": "enemy"}）：
        # 法术伤害与其他伤害均属"非战斗伤害"（三类化口径），一并免疫
        if ev.kind != "combat" and s is not None and self._effect_immune(s, ev):
            self._log(f"{self.db.shikigami[s.id].name} 免疫了本次伤害")
            self.state.timeline.append({"k": "v", "v": "immune", "p": ev.victim.player,
                                        "s": ev.victim.shikigami, "g": ev.visual_group})
            return
        # 破甲来源免疫（霸主；条目 {"kind": "fragile_source"}）：伤害来源为当前持有
        # 破甲的敌方式神时免疫（伤害类别不限；来源须为式神，牌手来源/无来源不免）
        if s is not None and self._fragile_source_immune(s, ev):
            self._log(f"{self.db.shikigami[s.id].name} 免疫了破甲式神的伤害")
            self.state.timeline.append({"k": "v", "v": "immune", "p": ev.victim.player,
                                        "s": ev.victim.shikigami, "g": ev.visual_group})
            return
        # 牌手级伤害免疫（舍生"本回合你免疫所有伤害"；PlayerState.immunities 按回合号过期）
        if s is None and self._player_immune(p, ev):
            self._log(f"{p.name} 免疫了本次伤害")
            self.state.timeline.append({"k": "v", "v": "immune", "p": ev.victim.player,
                                        "s": ev.victim.shikigami, "g": ev.visual_group})
            return
        # 批次 6：扣减生命前（已被贯通修正提前结算则跳过）；此刻起视为造成/受到过伤害，伤害值锁定
        if not skip_before_health:
            self._damage_before_health_batches(ev)
        if ev.amount <= 0:
            return
        # 批次 7：合并——队列中 (来源, 受伤者, 伤害分类) 均相同的伤害事件合并进最前者
        for other in list(dq):
            if other.source == ev.source and other.victim == ev.victim \
                    and other.kind == ev.kind:
                ev.amount += other.amount
                dq.remove(other)
        # 批次 8：扣减生命
        if s is not None:
            # 庇佑（消耗型关键字）：抵消一次敌方来源的法术伤害（kind=spell——法术牌
            # 效果伤害；其他非战斗伤害 ≠ 法术伤害——白狼基础能力、觉醒·入阵歌等能力
            # 伤害不抵消，答复(7)），抵消后失去；灵咒抵消半侧随灵咒机制引入
            # （docs/rules.md 锚点）。置于扣减生命前——被护甲完全吸收/屏障归零的
            # 伤害不消耗庇佑
            if (ev.kind == "spell" and ev.source is not None
                    and ev.source.player != ev.victim.player
                    and "blessing" in s.one_shot_keywords):
                self._consume_one_shot_keyword(s, "blessing")
                self._log(f"{self.db.shikigami[s.id].name} 的【庇佑】抵消了本次伤害")
                return
            # 不屈：生命 > 1 且伤害 >= 当前生命 → 保留 1 点生命，消耗全部一次性不屈
            # （生命 = 1 时不触发；持续/永久不屈不移除，回血后可再次触发）
            health_loss = ev.amount
            if ev.amount >= s.health > 1 and self._has_keyword(s, "unyielding"):
                health_loss = min(ev.amount, s.health - 1)
                self._consume_one_shot_keyword(s, "unyielding", all=True)
                self._log(f"{self.db.shikigami[s.id].name} 的【不屈】生效，保留 1 点生命")
            s.health -= health_loss
            # 狂啸"本回合生命不会降到 1 以下"（ext["min_health_turn"]，半回合作用域；
            # 裁决(5)）：扣减生命步骤**后**若生命 <1 置为 1——伤害量不钳制（全额计入
            # 实际造成/吸血/记账），仅对伤害导致的扣减有效（墨笔夺魂/蛊蚀等生命上限
            # 削减不经伤害管线，仍可击杀锁血者）
            if s.ext.get("min_health_turn") and s.health < 1:
                s.health = 1
                self._log(f"{self.db.shikigami[s.id].name} 的生命保持 1（狂啸）")
            ev.dealt = ev.amount  # 实际造成：扣减生命批次锁定（巨浪统计口径）
            self._account_yaohu_damage(ev)  # 妖狐伤害计数（每次伤害事件计 1）
            self._mark_dealt_damage_turn(ev)  # 记仇过滤键记账（dealt_damage_turn）
            self._account_quest_damage(ev)  # 委托账本：造成伤害/非战斗伤害
            # 本回合所受伤害之和记账（百鬼夜行 X；半回合作用域，回合开始清除）
            s.ext["damage_taken_turn"] = s.ext.get("damage_taken_turn", 0) + ev.amount
            s.ext["damage_taken_game"] = s.ext.get("damage_taken_game", 0) + ev.amount
            self._settle(f"【伤害】{self.db.shikigami[s.id].name} 受到 {ev.amount} 点伤害"
                         f"（生命 {s.health + health_loss}→{s.health}）")
            self.state.timeline.append({"k": "v", "v": "damage", "p": ev.victim.player,
                                        "s": ev.victim.shikigami, "amount": ev.amount,
                                        "g": ev.visual_group,
                                        "u": ev.card.uid if ev.card is not None else None})
            visual_stats.append(self._stat_event(
                ev.victim, f"{ev.visual_group}:stat" if ev.visual_group is not None else None))
            # 不再写 _log 孪生行：数值明细归 settle 通道，避免联机端双通道重复打印
            if s.health <= 0:
                s.dying = True  # 先标记濒死，再按 victims 延时生成气绝事件（濒死定义见 docs/rules.md）
            victims.append((ev.victim, ev.source, "战斗" if ev.kind == "combat" else "伤害"))
            # 必杀：来源式神持 lethal（含斩型"本次攻击获得[必杀]"经 next_battle 统一
            # 通道授予的关键字实例——范围与免疫一致：该次战斗全程含嵌套战斗，外层战斗
            # 终止点核销；维护者改判），且本次伤害实际造成（走到扣减生命即已造成）——
            # 令受伤者在该次伤害事件后延时结算气绝事件，不提前标濒死；与伤害本身
            # 导致的气绝并行结算（同入 victims 队列，check_defeated 幂等去重）
            if ev.source is not None and ev.source.shikigami is not None:
                src0 = self.state.players[ev.source.player].shikigami[ev.source.shikigami]
                if self._has_keyword(src0, "lethal"):
                    victims.append((ev.victim, ev.source, "必杀"))
            # 驱魔符标记（ext["defeat_on_damage"]，半回合作用域"本回合受到伤害时使其
            # 气绝"）：伤害实际造成即延时结算气绝（同必杀通道——check_defeated 幂等）
            if s.ext.get("defeat_on_damage"):
                victims.append((ev.victim, ev.source, "驱魔符"))
            if (self._affected_stack
                    and ev.victim.player != self._affected_stack[-1]["controller"]
                    and ev.victim not in self._affected_stack[-1]["refs"]):
                # 出牌效果实际伤害过的敌方式神（答复(7)：己方式神/牌手不计，去重）
                self._affected_stack[-1]["refs"].append(ev.victim)
            self._run_damage_inserts(ev)  # 造成伤害后：伤害插入帧立即插入（先于延时批次）
            self.emit("on_damage", victim=ev.victim, amount=ev.amount, source=ev.source,
                      kind=ev.kind, fragile=ev.fragile,
                      pre_pierce_amount=(ev.pre_pierce_amount
                                         if ev.pre_pierce_amount is not None else ev.amount),
                      battle=self._battle_stack[-1] if self._battle_stack else None)
            self._queue_lifesteal(ev)  # 本次伤害事件完成后立即治疗，不进入延时批次
        else:
            # 铃鹿山的秘宝（幻境实体关键字 health_floor_one）：伤害量保持原样，
            # 仅钳制扣减生命的结果；后续幻境耐久、吸血与伤害记账仍读原始伤害量。
            old_health = p.health
            p.health -= ev.amount
            if any("health_floor_one" in f.keywords for f in p.fields) and p.health < 1:
                p.health = 1
            ev.dealt = ev.amount  # 实际造成：扣减生命批次锁定（巨浪统计口径）
            if ev.source is not None and ev.source.player == ev.victim.player:
                p.ext["self_damage_taken"] = True  # 本局受到过己方伤害记账
                p.ext["self_damage_taken_turn"] = True
                # （彼岸花基础/觉醒"每当你受到己方伤害时"的条件谓词见 source_side；
                # 死亡之花[增强]"本局游戏你受到过一次己方伤害"读此键）
            self._account_yaohu_damage(ev)  # 妖狐伤害计数（每次伤害事件计 1）
            self._mark_dealt_damage_turn(ev)  # 记仇过滤键记账（dealt_damage_turn）
            self._account_quest_damage(ev)  # 委托账本：造成伤害/非战斗伤害
            self._settle(f"【伤害】{p.name} 受到 {ev.amount} 点伤害"
                         f"（生命 {old_health}→{p.health}）")
            self.state.timeline.append({"k": "v", "v": "damage", "p": ev.victim.player,
                                        "s": None, "amount": ev.amount, "g": ev.visual_group,
                                        "u": ev.card.uid if ev.card is not None else None})
            visual_stats.append(self._stat_event(
                ev.victim, f"{ev.visual_group}:stat" if ev.visual_group is not None else None))
            if p.health <= 0:
                # 扣减生命即牌手气绝：不再执行本事件的幻境/吸血/插入/受伤后结算
                self._set_pending_end(loser=ev.victim.player, defeat=True)
                return
            # 幻境耐久扣减（规范第三条：扣减生命完成后立即，早于"受到伤害后"延时时机）
            self._field_intensity_loss(ev.victim.player, ev.amount, ev.source)
            self._run_damage_inserts(ev)  # 受到伤害后：伤害插入帧立即插入（先于延时批次）
            self.emit("on_player_damaged", player=ev.victim.player, amount=ev.amount,
                      source=ev.source, kind=ev.kind,
                      pre_pierce_amount=(ev.pre_pierce_amount
                                         if ev.pre_pierce_amount is not None else ev.amount),
                      battle=self._battle_stack[-1] if self._battle_stack else None)
            self._queue_lifesteal(ev)  # 牌手伤害事件完成后同样立即治疗

    def _run_damage_inserts(self, ev: "_DamageEvent") -> None:
        """伤害插入帧执行点（"造成/受到伤害后"，裁决(7)(9)：扣减生命后、
        on_damage/on_player_damaged 延时批次发出前立即插入）。

        逐活动帧判定帧条件（payload 含 victim/source/amount/kind/damage 可变对象，
        选择目标随帧存储供 victim_is_chosen 判定），命中即以帧上下文同步执行
        帧 steps（风神一扇"移动该受伤式神"/引燃"对目标式神所属牌手造成2点伤害"）。
        插入结算 queued 的延时事件（on_leave_combat/on_player_damaged 等）先于
        本事件的延时批次入队；帧生效期间的气绝事件经 _deferred_defeats 延后到
        下一次队列排水后统一生成（"先因移动触发…战斗，然后气绝"）。
        """
        if not self._damage_insert_frames:
            return
        payload = {"name": "on_damage", "victim": ev.victim, "source": ev.source,
                   "amount": ev.amount, "kind": ev.kind, "damage": ev,
                   "player": ev.victim.player}
        for frame in self._damage_insert_frames:
            cond = frame.get("condition")
            if cond and not self._match(cond, payload, frame["controller"],
                                        holder=frame["source"],
                                        chosen=frame["chosen"]):
                continue
            ctx = ExecContext(controller=frame["controller"], source=frame["source"],
                              card=frame["card"], chosen=list(frame["chosen"]),
                              event=payload, memo={})
            for st in frame["steps"]:
                self._run_step(st, ctx)

    def _account_yaohu_damage(self, ev: _DamageEvent) -> None:
        """妖狐伤害计数（契约 §3.6）：伤害事件来源 = 妖狐且实际造成（走到扣减生命批次）
        时，其控制者牌手 ext["yaohu_damage_count"] +1——每次伤害事件计 1（狂风刃卷增强读数）。"""
        if ev.source is None or ev.source.shikigami is None or ev.dealt <= 0:
            return
        src = self.state.players[ev.source.player].shikigami[ev.source.shikigami]
        if src.id != _YAOHU_SHIKIGAMI:
            return
        pl = self.state.players[ev.source.player]
        pl.ext["yaohu_damage_count"] = pl.ext.get("yaohu_damage_count", 0) + 1

    def _mark_dealt_damage_turn(self, ev: _DamageEvent) -> None:
        """记仇记账（TargetSpec 过滤键 dealt_damage_turn）：伤害实际造成（扣减生命批次
        锁定）时给来源式神打半回合标记——本回合造成过伤害（任意伤害类型/受伤者）；
        回合开始双方清除（damage_taken_turn 同通道）。"""
        if ev.source is None or ev.source.shikigami is None:
            return
        src = self.state.players[ev.source.player].shikigami[ev.source.shikigami]
        src.ext["dealt_damage_turn"] = True

    def _queue_lifesteal(self, ev: _DamageEvent) -> None:
        """关键字"吸血"（rules.md ch5 批次 10①）：
        来源式神具有 lifesteal 时，生成"以其控制者牌手为执行者、治疗量 = 该次伤害值"
        的恢复生命事件——在该伤害事件之后立即执行 Game.heal 管线，不排入延时批次。
        连击的先攻治疗因此早于交战；贯通的式神/牌手伤害分别生成一次治疗，且均早于下一段攻击。
        来源式神在结算前气绝不影响（先触发后执行）。

        吸血判定除来源式神关键字外也读来源卡牌实例关键字（猩红之月"你的法术牌获得
        [吸血]"——card_aura 授予的关键字经 _card_keywords 读取时求值，法术牌伤害
        结算时携带 lifesteal 生效）；两处命中只恢复一次（[吸血]自身不叠加）。
        """
        if ev.source is None or ev.source.shikigami is None or ev.amount <= 0:
            return
        src = self.state.players[ev.source.player].shikigami[ev.source.shikigami]
        has = self._has_keyword(src, "lifesteal")
        if not has and ev.card is not None:
            cdef = self.db.cards[ev.card.id]
            has = "lifesteal" in self._card_keywords(
                self.state.players[ev.source.player], cdef, ev.card)
        if not has:
            return
        self.heal(Ref(player=ev.source.player), ev.amount, ev.source, reason="吸血")

    def _player_immune(self, p: PlayerState, ev: _DamageEvent) -> bool:
        """牌手伤害免疫（舍生"本回合你免疫所有伤害"）：条目 {"kind": "all", "turn": 回合号}；
        scope=turn 按回合号比对过期（条目无需清理）。"""
        for e in p.immunities:
            if e.get("kind") == "all" and ("turn" not in e or e["turn"] == self.state.turn):
                return True
        return False

    def _combat_immune(self, s: ShikigamiState) -> bool:
        """式神在当前战斗上下文中是否免疫战斗伤害（作用域由授予效果指定）。

        战斗作用域按战斗实例比对；grant_immunity(scope="turn") 的"本回合"免疫
        按回合号比对（跨回合自然过期）。kind="all"（桃红簇簇）同样免疫战斗伤害；
        scope="once" 条目无过期键、命中任意一类伤害即免疫一次并消耗。"""
        if not self._battle_stack:
            return False
        current = self._battle_stack[-1]
        for e in list(s.immunities):
            if e.get("kind") not in ("combat_damage", "all"):
                continue
            if e.get("turn") == self.state.turn:
                return True
            if e.get("battle") == current or (e.get("nested") and e.get("battle") in self._battle_stack):
                return True
            if e.get("once"):
                s.immunities.remove(e)  # 消耗式免疫：命中即移除
                return True
        return False

    def _fragile_source_immune(self, s: ShikigamiState, ev: _DamageEvent) -> bool:
        """霸主：免疫当前持有破甲的敌方式神造成的伤害（条目 {"kind": "fragile_source"}）。

        来源须为敌方式神且其当前 shield < 0；无来源/牌手来源/己方来源不免疫。
        伤害类别不限（战斗（含反击）/法术/其他皆可免疫）。"""
        if not any(e.get("kind") == "fragile_source" for e in s.immunities):
            return False
        src = ev.source
        if src is None or src.shikigami is None or src.player == ev.victim.player:
            return False
        return self.state.players[src.player].shikigami[src.shikigami].shield < 0

    def _effect_immune(self, s: ShikigamiState, ev: _DamageEvent) -> bool:
        """式神是否免疫该次非战斗伤害（条目 {"kind": "effect", "from": "enemy"|None}；
        调用处已按 kind != "combat" 门控——法术伤害与其他伤害均属"非战斗伤害"）。

        from="enemy"：伤害来源属于敌方才免疫（无来源 ev.source=None 或己方来源不免疫）；
        scope="perm" 条目无过期键，随气绝清除（immunities 气绝清空）。
        kind="all"（桃红簇簇）同样免疫非战斗伤害；scope="once" 条目命中即消耗。
        """
        for e in list(s.immunities):
            if e.get("kind") not in ("effect", "all"):
                continue
            if "battle" in e:
                # 战斗作用域条目（battle_immunity kind="all"，二帚流）：仅本战斗内有效
                # （nested 覆盖本战斗内的嵌套战斗，仿 _combat_immune 的战斗比对）
                current = self._battle_stack[-1] if self._battle_stack else None
                if e["battle"] != current and not (
                        e.get("nested") and e["battle"] in self._battle_stack):
                    continue
            if e.get("from") == "enemy" and (
                    ev.source is None or ev.source.player == ev.victim.player):
                continue  # 来源缺失或属于己方：不免疫
            if e.get("once"):
                s.immunities.remove(e)  # 消耗式免疫：命中即移除
            return True
        return False

    def _record_battle_defeat(self, ref: Ref) -> None:
        """登记一次战斗气绝，并移除该 Ref 的战斗临时力量挂账，避免终止点
        把旧实体的力量修正倒扣到同座次新实体。"""
        if self._battle_stack:
            defeated = self._battle_defeated.setdefault(self._battle_stack[-1], [])
            if ref not in defeated:
                defeated.append(ref)
        for pending_power in self._battle_temp_power.values():
            pending_power[:] = [entry for entry in pending_power if entry[0] != ref]

    def _account_kill(self, source: Ref | None, ref: Ref, s: ShikigamiState) -> None:
        """击杀账本统一记账 + 委托 enemy_defeat 计数（check_defeated 正常流程与
        棺材被击破还原路径共用；s = 气绝者当前状态）。

        击杀账本（规则设计评审⑩，口径与原卡牌自计数触发器等价：仅统计有来源的
        消灭；按来源归属牌手分桶——镜像对局敌方同名式神击杀互不计入；伤害转移等
        消灭己方式神的场景按原版同样计入来源方）；牌手级"结附灵咒击杀加成"规则
        （觉醒·大岳丸使用时赋予，ext inv_bonus_on_kill 条目 {"inv": 灵咒名,
        "add": n}，可叠加、不随大岳丸气绝失效）：来源式神结附该灵咒且击杀敌方
        式神时，其身上该灵咒条目的 bonus += add（同源唯一性替换时 bonus 由新条目
        继承、气绝移除即重置——继承/重置语义在 attach/detach 通道自然成立）。
        委托账本：敌方式神气绝计数（非召唤物气绝即计，不限来源；召唤物离场不计；
        多事多忙不扩域——shareable=False）。"""
        if source is not None:
            sp = self.state.players[source.player]
            sp.kill_total += 1
            if source.shikigami is not None:
                sid = sp.shikigami[source.shikigami].id  # 来源实体的当前数据 id
                sp.kill_by[sid] = sp.kill_by.get(sid, 0) + 1
                rules = sp.ext.get("inv_bonus_on_kill")
                if rules and ref.player != source.player and s.kind != "summon":
                    killer = sp.shikigami[source.shikigami]
                    for e in killer.invocations:
                        for r in rules:
                            if e["name"] == r["inv"]:
                                e["bonus"] = int(e.get("bonus", 0)) + int(r["add"])
                                self._log(f"灵咒【{e['name']}】效果 +{int(r['add'])}"
                                          f"（击杀加成，现 bonus={e['bonus']}）")
                    self._refresh_invocation_mods(source.player)
        if s.kind != "summon":
            self._quest_tick(1 - ref.player, "enemy_defeat", shareable=False)

    def check_defeated(self, ref: Ref, source: Ref | None = None, reason: str | None = None,
                       visual_group=None) -> None:
        """生成并结算式神气绝事件（要素：来源、气绝者、原因）。

        时机分层（裁决(9)，docs/rules.md 第七章）：气绝前/消灭前1（即时
        on_before_defeat——大部分能力/响应挂此时机：射怪鸟事/破碎之音/不灭之火/
        不祥之刃/判官能力等）→ 气绝前/消灭前2（仅解除变形/鬼使白还原 + 替身[未引入]）→
        消灭形态牌 → 移除所有非永久 buff（临时修正/护甲）→ 非召唤物获得倒计时 3：
        复活并移动至准备区（召唤物直接离场）→ **计入击杀**（`_account_kill` 账本+
        灵咒击杀加成+委托计数——裁决(1)：位于气绝前1 与气绝后延时时机之间）→
        气绝后/消灭后（延时时机，不再细分优先级；跳跳哥哥"将气绝时变为棺材"的
        变形事件与棺击增益挂此时机）。
        击杀标记等时点批次待相应机制引入（见 docs/rules.md）。
        """
        if self.state.pending_end or self.state.winner is not None:
            return  # 牌手气绝后不再补生任何式神气绝事件
        s = self.state.players[ref.player].shikigami[ref.shikigami]
        if reason in ("必杀", "驱魔符") and not s.defeated and s.health > 0:
            # 必杀/驱魔符的延时气绝：伤害本身未致死（未标濒死）时令受伤者气绝
            s.health = 0
            self._log(f"{self.db.shikigami[s.id].name} 因【{reason}】而气绝")
        if s.defeated or s.health > 0:
            return
        if (source is not None and source.shikigami is not None
                and self._active_play_marker is not None
                and not self._active_play_marker.get("nullified")):
            # 反制钩子（罗城门"若击杀式神，则无效化其使用的牌"）：击杀者匹配挂账
            # watch 且有进行中的出牌 → 置 nullified（同魔音扰心通道），条目消耗
            for w in list(self._counter_watches):
                if w["attacker"] == source:
                    self._counter_watches.remove(w)
                    self._active_play_marker["nullified"] = True
                    self._log(f"反制触发：{self.db.shikigami[self.state.players[source.player].shikigami[source.shikigami].id].name}"
                              f" 击杀了 {self.db.shikigami[s.id].name}")
                    break
        # 气绝前/消灭前 1（rules.md 第七章 step 1，即时时机；射怪鸟事类响应挂此时机）
        self.emit("on_before_defeat", victim=ref, source=source, reason=reason,
                  battle=self._battle_stack[-1] if self._battle_stack else None)
        if self.state.players[ref.player].shikigami[ref.shikigami] is not s:
            return  # 能量气绝切换已结算新实体，并由切换 op 计入一次气绝/击杀
        if s.defeated:
            return  # 气绝前 1 的插入结算中已被其它事件标记气绝
        if s.coffin_origin is not None:
            # 棺材被击杀（04 沧海刀鸣，维护者定案(8)）：还原为气绝的原式神
            # （coffin_origin 快照本就是"气绝结算完成后"baseline——原式神变形前的
            # 临时数据不带回，现状口径保持），**会有气绝事件、计入击杀账本**；
            # 棺材移除本身不复活。"气绝时变成棺材"的入口路径（to_coffin）维持
            # 原口径——其气绝事件/账本已在入棺时按原式神结算过一次。
            owner0 = self.state.players[ref.player]
            was_in_combat = owner0.combat_index == ref.shikigami
            if was_in_combat:
                owner0.combat_index = None  # 棺材移除：战斗区让出
            original = ShikigamiState.model_validate(s.coffin_origin)
            original.revive_countdown = self.config.revive_countdown
            owner0.shikigami[ref.shikigami] = original
            self._register_shikigami_triggers(ref.player, ref.shikigami)
            self._visual_countdown(ref)
            self._settle(f"【气绝】{self.db.shikigami[s.id].name} 被击破（棺材）："
                         f"{self.db.shikigami[original.id].name} 保持气绝"
                         f"（复活倒计时 {original.revive_countdown}）")
            self._log(f"{self.db.shikigami[s.id].name} 被击破，"
                      f"{self.db.shikigami[original.id].name} 保持气绝")
            self._account_kill(source, ref, original)
            self.emit("on_shikigami_defeated", victim=ref, source=source,
                      reason=reason, in_combat=was_in_combat, summon=False,
                      from_coffin=True,
                      battle=self._battle_stack[-1] if self._battle_stack else None)
            return
        if s.id == 10050999 and s.switch_origin is not None:
            s = self._switch_shikigami(self.state.players[ref.player], ref.player,
                                       ref.shikigami, 100509, "defeated")
        transformed_defeat = s.transform_origin is not None
        if s.transform_origin is not None:
            # 变形物"气绝前2"（契约 §2）：解除变形、原式神以已气绝状态进场——快照还原
            # 到原座次后继续正常气绝流程（形态消灭/非永久修正清除/复活倒计时/气绝事件）；
            # 式神替换物（replace，无快照）天然跳过——替换物气绝即气绝，复活仍为替换物
            restored = ShikigamiState.model_validate(s.transform_origin)
            restored.health = 0
            restored.dying = False
            self._remove_holder_triggers(
                ref.player, ref.shikigami, ("ability", "form", "invocation", "delayed"))
            self.state.players[ref.player].shikigami[ref.shikigami] = restored
            self._register_shikigami_triggers(ref.player, ref.shikigami)
            if restored.form is not None:
                restored.ability_entry["form"] = self.state.next_ability_seq()
                self._register_form_triggers(ref.player, ref.shikigami)
            for invocation in restored.invocations:
                idef = self.db.invocations.get(invocation["name"])
                if idef is not None and idef.retain_on_defeat:
                    invocation["ability_seq"] = self.state.next_ability_seq()
                    self._register_invocation_triggers(ref, invocation)
            self._log(f"{self.db.shikigami[s.id].name} 的变形解除，"
                      f"{self.db.shikigami[restored.id].name} 以已气绝状态进场")
            s = restored
        owner = self.state.players[ref.player]
        in_combat = owner.combat_index == ref.shikigami  # 气绝时是否在战斗区（迁怒/罗生门条件）
        # 气绝流程 step 3（rules.md 第七章）：先消灭形态牌——此时能力尚未离场（step 6），
        # 一目连类"形态离场时触发"能力仍会收集（先触发后执行，结算时不再复查持有者状态）
        # 平和猫又屋（tags revive_on_defeat）：气绝结算完成后复活——旗标在形态消灭前捕获
        revive_flag = (s.form is not None
                       and "revive_on_defeat" in self.db.cards[s.form.id].tags)
        # 棺材替换旗标（04 沧海刀鸣）同样在形态消灭前捕获：
        # - ext["coffin_on_defeat"]（不弃"本回合气绝时替换为'棺材'"，值 = 棺材实体 id；
        #   响应"当跳跳哥哥将气绝时自动对其使用"在上方 on_before_defeat 即时批次写入）
        # - 形态 tags `coffin_on_defeat:<实体id>`（罡身阵"跳跳哥哥气绝时改为替换为'棺材'"）
        coffin_into = s.ext.get("coffin_on_defeat")
        if coffin_into is None and s.form is not None:
            for tag in self.db.cards[s.form.id].tags:
                if tag.startswith("coffin_on_defeat:"):
                    coffin_into = int(tag.split(":", 1)[1])
                    break
        # 不灭之火裁决①（全卡盘点(3)）：形态在本次气绝流程中被消灭、且其"被消灭时
        # 复活本式神"延时块已被收集（条件收集时求值——鬼火不足未收集则不拦截），
        # 本次气绝者不执行移动回准备区（留在战斗区，原地复活并重新结附）
        qmark = len(self.queue)
        if s.form is not None:
            self._destroy_form(owner, ref.shikigami, reason="defeat")
        defeat_revive_stay = any(
            (pd.ctx.event or {}).get("name") == "on_form_destroyed"
            and (pd.ctx.event or {}).get("target") == ref
            and any(st.op == "revive" for st in pd.block.steps)
            for pd in list(self.queue)[qmark:])
        s.defeated = True
        s.dying = False  # 濒死标记在气绝时清除
        for entry in self.triggers.entries(ref.player):
            if (entry.kind == "ability" and entry.holder == ref
                    and not entry.block.trigger_when_defeated):
                self.triggers.unregister(entry)
        self._record_battle_defeat(ref)
        self._clear_countdown(s)  # 气绝清除倒计时能力（大天狗记录的法术随之丢失，复活后不再具有）
        self._clear_ability_card_auras(owner, ref.player, ref.shikigami)  # 能力离场：其授予的 ability 光环移除
        # 气绝清除的 ext 键（EXT_KEYS 登记表 on_defeat 时机：recorded_card 大天狗记录、
        # power_zero 力量覆写、next_battle_keywords/immunities 本次战斗授予挂账、
        # damage_redirects 血蝠之盾类伤害转移挂账）
        self._clear_ext(s, CLEAR_ON_DEFEAT)
        s.shield = 0
        # 灵咒快照（气绝移除前）：on_shikigami_defeated payload 携带
        # victim_invocations（灵咒名列表，按条目重复——无尽蛊"结附'蛊蚀'的敌方式神
        # 气绝时"条件、食魂蛊"其上每有一个'蛊蚀'"计数读取点；魔蛊毒爆转移数量同源）
        inv_snapshot = [e["name"] for e in s.invocations]
        self._detach_invocations(s, reason="气绝")  # 灵咒随气绝移除（身材光环层随之失效）
        s.temp_power = 0  # 临时修正气绝时清除（复活只保留永久修正）
        # 本回合力量挂账同步清除，避免负增益在回合开始核销时反向变成复活后加成。
        s.ext.pop("turn_power", None)
        s.ext.pop("turn_power_any", None)
        s.temp_health = 0
        s.stat_mods[:] = [entry for entry in s.stat_mods if entry.get("perm")]
        # 持续/一次性关键字气绝时清除；逐实例移除以同步派系/回合来源账本，永久关键字保留。
        for cls in ("continuous", "one_shot"):
            values = self._keyword_values(s, cls)
            for keyword in set(values):
                while keyword in values:
                    self._remove_keyword(s, keyword, cls)
        self._remove_keyword_all(s, "enraged")  # 激怒在气绝时清除全部类别的全部实例
        s.immunities.clear()
        s.attack_buffs.clear()  # 攻击后到期强化挂账随临时修正一并清空（keep_shield/awakened 保留）
        for delayed in s.delayed:
            self._remove_payload_trigger(delayed, kind="delayed")
        s.delayed.clear()  # 绑定式神的一次性延迟能力气绝时消失（会；变形离场保留——快照随 transform_origin 还原）
        s.stuns.clear()  # 眩晕随气绝清除（复活后需重新施加）
        s.health = 0
        name = self.db.shikigami[s.id].name
        if s.kind == "summon":
            # 召唤物死亡即离场：不进气绝复活流程，但保留受伤/气绝表现后再移除图元。
            defeat_group = f"{visual_group}:defeat" if visual_group is not None else None
            snapshot = self._stat_event(ref, defeat_group)["r"]
            self.state.timeline.append(
                {"k": "v", "v": "defeated", "p": ref.player, "s": ref.shikigami,
                 "g": defeat_group, "r": snapshot})
            self._settle(f"【气绝】{name} 离场（召唤物）")
            self._despawn(owner, ref.shikigami)
        else:
            if owner.combat_index == ref.shikigami and not defeat_revive_stay:
                owner.combat_index = None  # 气绝者移动至准备区
            s.revive_countdown = self.config.revive_countdown
            s.ext["defeated_in_combat"] = in_combat  # 本次气绝位置记账
            # （to_coffin keep_combat 消费：棺封对战斗区式神 = 棺材进其战斗区；
            # 气绝替换路径不读——棺材落准备区）
            self._settle(f"【气绝】{name} 气绝（复活倒计时 {s.revive_countdown}）")
            defeat_group = f"{visual_group}:defeat" if visual_group is not None else None
            return_group = f"{visual_group}:return" if visual_group is not None else None
            snapshot = self._stat_event(ref, defeat_group)["r"]
            self.state.timeline.append(
                {"k": "v", "v": "defeated", "p": ref.player, "s": ref.shikigami,
                 "g": defeat_group, "r": snapshot})
            if in_combat and not defeat_revive_stay:
                self.state.timeline.append({"k": "v", "v": "move",
                                            "p": ref.player, "s": ref.shikigami, "zone": "ready",
                                            "g": return_group, "r": snapshot})
            # 不写 _log 孪生行（"X 气绝"）：归 settle 通道，避免双通道重复
        # 击杀账本与委托计数（含牌手级 inv_bonus_on_kill 结算；棺材被击破路径共用）
        self._account_kill(source, ref, s)
        self.emit("on_shikigami_defeated", victim=ref, source=source, reason=reason,
                  in_combat=in_combat, summon=(s.kind == "summon"),
                  transformed=transformed_defeat, victim_invocations=inv_snapshot,
                  battle=self._battle_stack[-1] if self._battle_stack else None)
        # 魔蛊毒爆转移（牌手级半回合登记 ext["inv_transfer_on_defeat"]，裁决13/14）：
        # 视作赋予登记目标（敌方式神）的一次性能力——其本回合气绝时触发（触发者=
        # 该敌方式神，来源侧取气绝者所属牌手：不吃登记方 inv_attach_bonus 增幅、
        # 严格等量），将移除前快照计数（不论结附来源敌我）的同名灵咒一次性结附于
        # 随机另一名合法敌方式神（非选择目标：随机取；帷幕可结附、气绝/未在场不可；
        # 无合法目标则不转移）
        for tpi, tpl in enumerate(self.state.players):
            tr = tpl.ext.get("inv_transfer_on_defeat")
            if not tr or tr.get("victim") != [ref.player, ref.shikigami]:
                continue
            tpl.ext.pop("inv_transfer_on_defeat")  # 一次性：触发即消费
            n = inv_snapshot.count(tr["inv"])
            if n <= 0:
                continue
            cands = [i for i, es in enumerate(
                self.state.players[ref.player].shikigami)
                if i != ref.shikigami and es.in_play]
            if not cands:
                continue
            dst = Ref(player=ref.player, shikigami=self.rng.choice(cands))
            dst_name = self.db.shikigami[
                self.state.players[dst.player].shikigami[dst.shikigami].id].name
            self._log(f"灵咒【{tr['inv']}】转移（{n} 个 → {dst_name}）")
            self.attach_invocation(tr["inv"], player=ref.player, source=ref,
                                   target=dst, count=n)
        # 平和猫又屋：气绝结算（含气绝后时机）完成后复活（形态已消灭、倒计时已重置，
        # 复活走 _revive 完整流程——回满生命/重注册倒计时能力/发 on_shikigami_revived）
        if revive_flag and s.defeated and not s.despawned:
            self._revive(owner, ref.player, ref.shikigami, reason="平和猫又屋")
        # 棺材替换（不弃 ext 旗标 / 罡身阵形态 tag）——裁决(9)：跳跳哥哥各"将气绝时
        # 变为棺材"效果 = 气绝前1 触发（旗标/形态 tag 在上方气绝结算前捕获），在该
        # 气绝事件的"气绝后/消灭后"延时时机生成变形事件——不入队内联替换，改为把
        # to_coffin 追加为本气绝事件队列的收尾待结算项（与棺葬 on_shikigami_defeated
        # 能力块同层；若其间被气绝后能力复活，to_coffin 对未气绝目标天然空操作）
        if coffin_into is not None and s.defeated and not s.despawned:
            from db.schema import EffectBlock as _EB, Step as _St
            blk = _EB(when="on_shikigami_defeated", steps=[_St.model_validate(
                {"op": "to_coffin", "into": int(coffin_into),
                 "target": {"kind": "context", "key": "victim"}})])
            self.queue.append(_Pending(blk, ExecContext(
                controller=ref.player, source=ref,
                event={"name": "on_shikigami_defeated", "victim": ref,
                       "player": ref.player})))
        defeat_into = getattr(self.db.shikigami[s.id], "defeat_into", None)
        if defeat_into is not None and s.defeated and not s.despawned:
            self._defeat_transform(owner, ref.player, ref.shikigami, int(defeat_into))

    # ==================== 幻境（card_type="field"）管线 ====================

    def _field_ability_blocks(self, ph: FieldState) -> list[tuple[int, EffectBlock]]:
        disabled = set(ph.card.mods.get("disabled_abilities", ()))
        own = [(ph.card.id, block)
               for i, block in enumerate(self.db.cards[ph.card.id].abilities)
               if i not in disabled]
        merged = list(ph.card.mods.get("merged_ability_ids", ()))
        if not merged:
            return [*own, *((ph.card.id, block) for block in ph.extra_abilities)]
        groups = {ph.card.id: own}
        for cid in merged:
            groups[cid] = [(cid, block) for block in self.db.cards[cid].abilities]
        return [item for cid in sorted(groups) for item in groups[cid]]

    def _register_field_triggers(self, pi: int, ph: FieldState) -> None:
        self._remove_payload_trigger(ph, kind="field")
        source = self._field_source(pi, ph)
        for card_id, block in self._field_ability_blocks(ph):
            if block.countdown is None:
                self.triggers.register(controller=pi, kind="field", block=block,
                                       holder=source, source=source, card_id=card_id,
                                       card_uid=ph.card.uid, payload=ph)

    def _summon_field(self, pi: int, card: CardInstance | None, cdef: CardDef,
                        source: Ref | None, reason: str = "使用",
                        intensity_override: int | None = None,
                        appearance_source: int | None = None) -> None:
        """"召唤幻境"事件（要素：来源、原因、要召唤的幻境——规范第二条）：来源的所属
        牌手将该幻境添加至自身幻境队列末尾（field_front 标记者置于队首），发
        "召唤幻境后"（延时 on_summon_field）。
        幻境实体耐久取值链（定案(15)）：intensity_override 指定值（觉醒·辉夜姬增强
        "耐久都为1"）> 幻境牌 intensity 标注值（正整数必填；使用事件/不指定耐久的
        效果召唤同取牌面默认）+ 召唤牌实例 mods.intensity_boost（五道难题"使其获得
        5耐久"）。card=None 为凭空直接召唤（summon_field 动作——残阳无影/竹取物语类，
        不经使用事件），此时创建 generated=True 的原牌实例。
        召唤一律新建实体：辉夜姬"同时只能存在一个"的叠加是她基础/觉醒能力的效果
        （"召唤幻境后"延时时机经 field_merge 合并，定案(6)），不在召唤事件内联处理。"""
        if cdef.intensity is None or cdef.intensity <= 0:
            raise ValueError(f"幻境牌【{cdef.name}】缺少正整数耐久（intensity）")
        p = self.state.players[pi]
        if card is None:
            card = CardInstance(uid=self.state.next_uid, id=cdef.id, generated=True,
                                  appearance_source=appearance_source)
            self.state.next_uid += 1
        from_zone = self._remove_from_zone(p, card)  # 原牌离场到幻境队列，不产生卡牌移动事件
        if from_zone == "deck" and card.invocations:
            # 与 move_card 的非入手离库口径一致：静默清除牌级灵咒，但不发牌移动事件
            card.invocations = []
            self._log(f"【{self.db.cards[card.id].name}】上结附的灵咒移除（离开牌库）",
                      owner=pi)
        boost = int(card.mods.get("intensity_boost", 0))
        intensity = (int(intensity_override) if intensity_override is not None
                     else cdef.intensity) + boost
        if cdef.id not in p.ext.setdefault("field_summon_ids", []):
            p.ext["field_summon_ids"].append(cdef.id)  # 本局召唤过的幻境牌 id 记账
            # （觉醒·辉夜姬增强"已召唤五个不同的辉夜姬幻境"读取；叠加召唤同记）
        ph = FieldState(card=card, intensity=intensity,
                        shikigami=cdef.shikigami,
                        keywords=list(cdef.field_keywords))
        if cdef.field_front:
            p.fields.insert(0, ph)
        else:
            p.fields.append(ph)
        idx = p.fields.index(ph)
        self._register_field_triggers(pi, ph)
        self._log(f"{p.name} 召唤了幻境【{cdef.name}】（耐久 {ph.intensity}）")
        self._settle(f"【幻境】{p.name} 召唤幻境【{cdef.name}】"
                     f"（耐久 {ph.intensity}，队列第 {idx + 1} 位）")
        self.emit("on_summon_field", player=pi, field=idx, card_id=cdef.id,
                  source=source, reason=reason)

    def _merge_same_shikigami_fields(self, pi: int, sid: int, *,
                                     merge_abilities: bool,
                                     source: Ref | None = None) -> None:
        """辉夜姬基础/觉醒能力的叠加合并（定案(6)，field_merge 动作经此执行）：
        其所属牌手幻境队列中存在多个她的幻境时——仅保留队列中**最后一个**，将其耐久
        **设置为**所有她的幻境的耐久总和（差量走 _change_field_intensity 管线，触发
        耐久变化事件）；merge_abilities（已觉醒）时把其他**不同名**幻境的能力块按幻境
        牌 id 去重添加到保留幻境 extra_abilities（每种同名幻境的能力不叠加；
        mods.merged_ability_ids 记账，此前合并携带的 id 随来源幻境传递）；合并后自身与
        额外能力统一按幻境牌 id 排序；然后**消灭**其他她的幻境（归零走完整消灭事件流，
        "被消灭时"能力照常结算）。"""
        p = self.state.players[pi]
        idxs = [i for i, ph in enumerate(p.fields) if ph.shikigami == sid]
        if len(idxs) < 2:
            return
        keep_idx = idxs[-1]
        kept = p.fields[keep_idx]
        total = sum(p.fields[i].intensity for i in idxs)
        if merge_abilities:
            have = {kept.card.id, *kept.card.mods.get("merged_ability_ids", ())}
            for i in idxs[:-1]:
                other = p.fields[i]
                have |= {other.card.id, *other.card.mods.get("merged_ability_ids", ())}
            merged = sorted(have - {kept.card.id})
            kept.card.mods["merged_ability_ids"] = merged
            kept.extra_abilities = [block for cid in merged
                                    for block in self.db.cards[cid].abilities]
            self._register_field_triggers(pi, kept)
        names = "、".join(f"【{self.db.cards[p.fields[i].card.id].name}】"
                          for i in idxs[:-1])
        self._log(f"{p.name} 的幻境【{self.db.cards[kept.card.id].name}】"
                  f"叠加了{names}（耐久设置为 {total}）")
        delta = total - kept.intensity
        if delta:
            self._change_field_intensity(pi, keep_idx, delta, source, "耐久叠加")
        for i in idxs[:-1]:
            ph = p.fields[i]
            self._change_field_intensity(pi, i, -ph.intensity, source, "叠加消灭")

    def _field_source(self, pi: int, ph: FieldState) -> Ref | None:
        """幻境能力/伤害的来源归属（规范"零"条）：该在场幻境有所属式神且该式神在场
        → 该式神；否则为无来源（None）。"""
        if ph.shikigami is None:
            return None
        p = self.state.players[pi]
        for si, s in enumerate(p.shikigami):
            if s.id == ph.shikigami and s.in_play:
                return Ref(player=pi, shikigami=si)
        return None

    def _change_field_intensity(self, pi: int, idx: int, amount: int,
                                   source: Ref | None, reason: str,
                                   removal_controller: int | None = None) -> None:
        """幻境耐久变化事件流程（规范第四条）：变化前（即时 on_before_field_
        intensity，监听者可改可变 change["amount"]）→ 变化量为负则修正为
        max(变化量, -剩余耐久) → 耐久 += 变化量（下限 0）→ 耐久 0 生成（延时的）
        幻境消灭事件 → 变化后（延时 on_field_intensity_changed）。变化量 0 终止。
        removal_controller 仅由显式移除操作传入并随待结算项传递；伤害降耐久为空。"""
        p = self.state.players[pi]
        ph = p.fields[idx]
        change = {"amount": amount}
        self.emit("on_before_field_intensity", player=pi, field=idx,
                  card_id=ph.card.id, change=change, old=ph.intensity,
                  source=source, reason=reason)
        amt = int(change["amount"])
        if amt < 0:
            amt = max(amt, -ph.intensity)  # 至多降为 0（规范"零"条）
        if amt == 0:
            return
        old = ph.intensity
        ph.intensity = max(0, ph.intensity + amt)
        self.state.timeline.append({
            "k": "v", "v": "field", "p": pi, "u": ph.card.uid,
            "old": old, "new": ph.intensity})
        self._settle(f"【幻境】{p.name} 的幻境【{self.db.cards[ph.card.id].name}】"
                     f"耐久 {old}→{ph.intensity}")
        if ph.intensity == 0:
            # 生成（延时的）幻境消灭事件："消灭前"监听器先入队（触发/执行时幻境仍在
            # 队列中），移除与"消灭后"由 field_destroy 待结算项执行
            self.emit("on_before_field_destroy", player=pi, field=idx,
                      card_id=ph.card.id, source=source, reason=reason)
            self.queue.append(_Pending(
                EffectBlock(steps=[Step(op="field_destroy")]),
                ExecContext(controller=pi,
                            event={"field_obj": ph, "source": source,
                                   "reason": reason,
                                   "removal_controller": removal_controller})))
        self.emit("on_field_intensity_changed", player=pi, field=idx,
                  card_id=ph.card.id, old=old, new=ph.intensity, amount=amt,
                  source=source, reason=reason)

    def _field_intensity_loss(self, pi: int, amount: int, source: Ref | None) -> None:
        """规范第三条：牌手因受伤减少生命后（伤害事件流程"扣减生命"完成后立即，
        早于"受到伤害后"延时时机），其幻境队列首个幻境减少等量耐久。"""
        p = self.state.players[pi]
        if amount > 0 and p.fields:
            self._change_field_intensity(pi, 0, -amount, source, "伤害")

    def _destroy_field(self, pi: int, ph: FieldState,
                         source: Ref | None, reason: str,
                         removal_controller: int | None = None) -> None:
        """幻境消灭事件流程后半段（规范第四条）：从所属牌手幻境队列移除（其能力
        同时从牌手移除——收集器按队列实况读取）→ 原牌入墓 → "幻境消灭后"（延时）。
        消灭前已回手的原牌不再次移动。"""
        p = self.state.players[pi]
        if not any(x is ph for x in p.fields):
            return  # 已被移除（同链重复生成/先行消灭）
        idx = next(i for i, x in enumerate(p.fields) if x is ph)
        p.fields.pop(idx)
        for card in p.hand:
            self._sync_hand_triggers(p, card)
        self._remove_payload_trigger(ph, kind="field")
        if not any(ph.card in zone for zone in p.zones.values()):
            self.move_card(p, ph.card, "graveyard")
        self._settle(f"【幻境】{p.name} 的幻境【{self.db.cards[ph.card.id].name}】被消灭")
        self.emit("on_field_destroyed", player=pi, card_id=ph.card.id,
                  source=source, reason=reason)
        if removal_controller is not None:
            self._note_target_removed(source, removal_controller, "field", ph)

    def _set_pending_end(self, loser: int | None = None, defeat: bool = False) -> None:
        """把游戏标记为"待结束"。

        loser=-1 表示长对局平局；loser>=0 表示该玩家判负；defeat=True 时额外标记牌手气绝。
        当前事件结算完成后由 `_drain_queue` 把 pending_end 正式转为 winner。
        """
        if self.state.winner is not None or self.state.pending_end:
            return
        if defeat and loser is not None and loser >= 0:
            self.state.players[loser].defeated = True  # 气绝的牌手不再受到伤害和治疗
        self.state.pending_end = True
        self.state.pending_loser = loser

    def heal(self, ref: Ref, amount: int, source: Ref | None = None, reason: str = "",
             *, overheal_power: int = 0, overheal_shield: int = 0) -> None:
        """治疗（恢复生命）事件流程（要素：来源、执行者、治疗量、原因）。

        治疗前（即时 on_before_heal，payload 带可变量 box heal——能力可改写治疗量，
        法界唯心"改为造成等量伤害"= 置 0 + 延时生成等量伤害事件，裁决(10)）→
        治疗量 = min(治疗量, 执行者已损失生命) →
        增加生命 → 治疗时 on_heal（延时，实际恢复为 0 也触发）→
        治疗后 on_after_heal（延时，仅实际恢复 > 0 才触发）。
        on_heal/on_after_heal 的 payload 带 overheal = max(0, 治疗量 - 实际治疗量)
        （海坊主"过量治疗转化"：满血治疗 overheal = 全额，照常转化）。
        "恢复生命时"类能力（青坊主/禅心）挂 on_after_heal——仅实际恢复触发。
        濒死/气绝（未在场）的式神与气绝的牌手不受治疗（早退，不产生任何事件）。
        """
        self._run_heal_queue([(ref, amount, source, reason)],
                             overheal_power=overheal_power, overheal_shield=overheal_shield)

    def _run_heal_queue(self, items: list[tuple[Ref, int, Ref | None, str]],
                        visual_group=None, *, overheal_power: int = 0,
                        overheal_shield: int = 0) -> None:
        """并行治疗队列（heal 动作 parallel=True——佛光"为其操控者的所有角色"，
        裁决 2(1)）：多目标治疗事件同批结算，两阶段——
        阶段 1 逐事件发"治疗前"批次（即时 on_before_heal，可变量 box 收集改写）；
        阶段 2 统一应用治疗量并发"治疗时/治疗后"延时批次。
        并行中途转化（法界唯心在治疗前把治疗量置 0 + 入队延时伤害）：被转化的
        事件不再产出治疗，其衍生伤害事件经延时队列**依次**结算（不再并行）。
        单目标 heal() 委托本通道（行为与逐项直调一致）。"""
        if visual_group is None and len(items) > 1:
            visual_group = id(items)
        stat_group = f"{visual_group}:stat" if visual_group is not None else None
        visual_stats: list[dict] = []
        pending: list[tuple[Ref, int, Ref | None, str]] = []
        for ref, amount, source, reason in items:
            p = self.state.players[ref.player]
            s = p.shikigami[ref.shikigami] if ref.shikigami is not None else None
            if s is not None and (not s.in_play or s.dying):
                continue  # 濒死/气绝（未在场）的式神不受治疗
            if s is None and p.defeated:
                continue  # 气绝的牌手不受治疗
            box = {"amount": int(amount)}
            self.emit("on_before_heal", target=ref, amount=amount, source=source,
                      reason=reason, heal=box)
            pending.append((ref, box["amount"], source, reason))
        for ref, amount, source, reason in pending:
            p = self.state.players[ref.player]
            s = p.shikigami[ref.shikigami] if ref.shikigami is not None else None
            if s is not None and (not s.in_play or s.dying):
                continue  # 治疗前批次的插入结算使其濒死/离场：不再受治疗
            holder = s if s is not None else p
            healed = min(amount, holder.max_health - holder.health)
            overheal = max(0, amount - healed)  # 过量治疗量（海坊主转化通道）
            if healed > 0:
                holder.health += healed
                self._settle(f"【治疗】{self.db.shikigami[s.id].name if s is not None else p.name} "
                             f"恢复 {healed} 点生命（生命 {holder.health - healed}→{holder.health}）")
                # 不写 _log 孪生行：归 settle 通道，避免双通道重复
                self.state.timeline.append({
                    "k": "v", "v": "heal", "p": ref.player, "s": ref.shikigami,
                    "amount": healed, "g": visual_group,
                })
                visual_stats.append(self._stat_event(ref, stat_group))
            if healed <= 0:
                # 实际恢复为 0 也明示一行（治疗时时机仍触发；海坊主过量治疗转化可读）
                self._settle(f"【治疗】{self.db.shikigami[s.id].name if s is not None else p.name} "
                             f"恢复 0 点生命（治疗量 {amount}，"
                             f"生命 {holder.health}/{holder.max_health}）")
                self.emit("on_heal", target=ref, amount=0, overheal=overheal,
                          source=source, reason=reason)
                self._convert_overheal(ref, overheal, source,
                                       power=overheal_power, shield=overheal_shield)
                continue  # 实际恢复为 0：治疗时仍触发，治疗后不触发
            self.emit("on_heal", target=ref, amount=healed, overheal=overheal,
                      source=source, reason=reason)
            self._convert_overheal(ref, overheal, source,
                                   power=overheal_power, shield=overheal_shield)
            self.emit("on_after_heal", target=ref, amount=healed, overheal=overheal,
                      source=source, reason=reason)
        # 与并行伤害一致：数字动画全部完成后，再并行刷新各目标数值。
        self.state.timeline.extend(visual_stats)

    def _convert_overheal(self, ref: Ref, amount: int, source: Ref | None, *,
                          power: int = 0, shield: int = 0) -> None:
        if amount <= 0:
            return
        ctx = ExecContext(controller=ref.player, source=source)
        if power and ref.shikigami is not None:
            actions.ACTIONS["buff_power"](self, ctx, targets=[ref], amount=amount * int(power))
        if shield:
            actions.ACTIONS["gain_shield"](self, ctx, targets=[ref], amount=amount * int(shield))

    def _queue_heal_reversal_damage(self, ref: Ref, amount: int, source: Ref | None) -> None:
        """法界唯心（裁决(10)）：on_before_heal 处治疗量被改 0 后，按原治疗量入队一个
        延时伤害事件（同来源、目标=原治疗目标，kind=effect——暴击仅战斗伤害生效，
        转化伤害不翻倍）。"""
        self.queue.append(_Pending(
            _HEAL_REVERSAL_BLOCK,
            ExecContext(controller=source.player if source is not None else ref.player,
                        source=source,
                        event={"name": "on_heal_reversal_damage",
                               "amount": int(amount), "target": ref})))

    def _field_form_has_tag(self, pi: int, tag: str) -> bool:
        """玩家 pi 在场式神结附的形态中是否有 tags 含 tag 者（护盾增益 boost 等；
        硬编码扫描的先例见 _combat_zone_locked 的 destroy_immune 标记形态）。"""
        for s in self.state.players[pi].shikigami:
            if s.in_play and s.form is not None and tag in self.db.cards[s.form.id].tags:
                return True
        return False

    def draw_cards(self, player_index: int, count: int, *, reason: str | None = None) -> None:
        """效果抽牌（抽牌事件流程，docs/rules.md 第十九章——尾递归 + 终止语义）。

        "抽X张牌"事件（`_draw_event` 递归体）：
        1. 发 on_before_draw（即时时机，count=X——"抽牌前"锚点，全卡盘点(13) 措辞统一）；
        2. **抽牌前触发的终止**（答复(4)，`_draw_terminate`）：满足条件则触发相应
           能力并**终止该抽牌事件**（不绑定移动、不再递归——无论剩余多少张没抽都
           只触发一次）——明心（reason="turn_start" 且持有 draw_cancel_once 一次性
           牌手能力：终止通常抽牌，全卡盘点(13)）/ 觉醒·书翁（牌库无牌：烧 10 终止，
           牌手级永久能力 deck_out_burn，盘点(16)）
           / 空库判负（终止整个抽牌事件链，递归立即回卷，on_draw 不再发）；
        3. 绑定牌库顶 1 张（即刻离库，移动结算前处悬置态），其"牌移动事件"
           （deck→hand, reason="draw"）按**延时通道**挂起到**本抽牌事件单元**
           （内部 op draw_move 待结算项，horizon=单元 id——山风 horizon 机制同族）；
        4. 结算本单元的移动事件及灵咒等"抽到触发"，再尾递归"抽X-1张牌"。
        全局次序：每张均按 on_before_draw → 移动事件 → 抽到触发依次结算，前一张
        完成后才处理后一张；交互选择暂停后续递归，作答后继续。整次抽牌未被终止时
        最后发 on_draw（延时，整次一张）。
        """
        # atomic 契约保护（test_interleaved_vs_atomic 回归）：抽牌前已挂起的外层
        # 无标记延时项（如 atomic 块前序步骤产生的 on_damage 等）暂存移出队列——
        # 抽牌事件全程（递归 + 各单元 drain 中的嵌套排水）不冲刷它们，抽牌结束后
        # 按原次序放回队首由外层统一结算；抽牌中新产生的无标记项仍照常内联结算。
        stash = [p for p in self.queue if p.horizon == 0]
        if stash:
            self.queue = deque(p for p in self.queue if p.horizon != 0)
        try:
            self._draw_event(player_index, count, reason)
        finally:
            if stash:
                self.queue.extendleft(reversed(stash))

    def _draw_event(self, player_index: int, count: int, reason: str | None,
                    total: int | None = None) -> bool:
        """结算当前一张及其抽到触发，再尾递归剩余抽牌；交互后从递归点续跑。"""
        if total is None:
            total = count
        p = self.state.players[player_index]
        self.emit("on_before_draw", player=player_index, count=count, reason=reason)
        if self._draw_terminate(player_index, reason):
            return False
        self._horizon_seq += 1
        unit = self._horizon_seq  # 本抽牌事件的挂起单元（移动事件延时到单元完成时结算）
        card = p.deck.pop(0)  # 绑定牌库顶牌（本张结算完后才取下一张）
        self._sync_hand_triggers(p, card)
        self._quest_tick(player_index, "draw")  # 委托账本：抽牌张数（绑定即计一张）
        self.queue.append(_Pending(
            _DRAW_MOVE_BLOCK,
            ExecContext(controller=player_index, card=card,
                        event={"name": "on_draw_move", "draw_unit": unit}),
            horizon=unit))
        self._drain_horizon(unit)
        if self.state.pending_choice is not None:
            def resume() -> None:
                if count > 1:
                    self._draw_event(player_index, count - 1, reason, total)
                else:
                    self.emit("on_draw", player=player_index, count=total)
            self._append_suspended_after(resume)
            return True
        if count > 1:
            return self._draw_event(player_index, count - 1, reason, total)
        self.emit("on_draw", player=player_index, count=total)
        return True

    def _draw_terminate(self, player_index: int, reason: str | None) -> bool:
        """抽牌事件的"抽牌前"触发+终止（答复(4)；判定点在绑定步骤之前——此时牌库
        已被外层事件绑定取走相应张数，计数正确）。返回 True = 终止该抽牌事件。
        - 明心一次性能力（player ext draw_cancel_once，全卡盘点(13)）：回合开始时
          若牌库有牌触发授予（数据侧 on_turn_start 能力块）；在"抽牌前"若抽牌原因
          为回合开始的通常抽牌（reason="turn_start"）则移除此能力（pop 消费）并立即
          终止该次抽牌结算——授予后即使抽牌点牌库已空也照常终止（不落入空库判定）。
        - 觉醒·书翁牌手级永久能力（player ext deck_out_burn，全卡盘点(16)）：
          条件=牌库无牌 → 对敌方牌手造成 10 点伤害并终止（不因空库抽牌落败；
          多抽递归只触发至多一次——终止即整链回卷）。伤害来源 = 己方书翁仅当在场
          （只看式神是否在场，无论能力是否在场），否则无来源（气绝/变形/替换后
          能力仍在）。
        - 无书翁且牌库无牌 → 判负并终止。"""
        p = self.state.players[player_index]
        if reason == "turn_start" and p.ext.pop("draw_cancel_once", None):
            self._log(f"{p.name} 的通常抽牌被终止（明心）")
            return True
        if not p.deck:
            burn = p.ext.get("deck_out_burn")
            if burn is not None:
                s = p.shikigami[burn]
                # 伤害来源=己方书翁仅当在场（无论能力是否在场）；不在场=无来源
                source = Ref(player=player_index, shikigami=burn) if s.in_play else None
                self._log(f"{p.name} 牌库已空，抽牌改为对敌方牌手造成 10 点伤害（觉醒·书翁）")
                self.deal_to_player(1 - player_index, 10, source)
            else:
                # 牌库为空时执行抽牌立即落败（可能有效果改变此判定；判负非气绝）
                if self.state.winner is None:
                    self._log(f"{p.name} 牌库抽空，判负")
                self._set_pending_end(loser=player_index)
            return True
        return False

    # ==================== 事件与触发 ====================

    def emit(self, name: str, **payload: Any) -> None:
        """统一限制递归事件深度；队列中的循环仍由 MAX_QUEUE_ITERATIONS 兜底。"""
        depth = getattr(self, "_event_chain_depth", 0)
        if depth >= MAX_EVENT_CHAIN:
            self._event_loop_blocked = True  # 让 emit 返回后的直接递归入口也能感知
            self._settle(f"事件 {name} 的递归结算达到上限，已终止本次循环")
            return
        self._event_chain_depth = depth + 1
        try:
            self._emit_inner(name, **payload)
        finally:
            self._event_chain_depth = depth
            if depth == 0:
                self._event_loop_blocked = False

    def _emit_inner(self, name: str, **payload: Any) -> None:
        """发出事件并收集触发效果。

        结算时机：EffectBlock.timing 覆盖优先，否则跟随 core.events.EVENT_TIMING。
        即时时机（insert）会形成临时队列：同一事件触发的全部能力先被收集，
        收集完成后再依次执行；延时时机（queue）则加入当前效果队列，由外层 _drain_queue
        在合适时机统一结算。
        对局已进入"待结束"（pending_end，含 winner 已定）后，非系统操作不再触发
        （事件仍记入 history；已入队能力由 _drain_queue 清空）。
        """
        if name not in CORE_EVENTS and name not in self.db.custom_events:
            raise ValueError(f"未声明的事件名: {name}（核心事件见 core/events.py，自定义事件见 db/events.yaml）")
        self._refresh_stat_auras()  # 事件发出前刷新动态身材光环缓存（条件/伤害读取最新值）
        self.history.append(name)
        if name == "on_divine" and int(payload.get("count", 0)) > 0:
            source_player = payload.get("source_player")
            if source_player in (0, 1):
                ext = self.state.players[source_player].ext
                ext["divine_count_turn"] = int(ext.get("divine_count_turn", 0)) + 1
        owner = payload.get("player")
        source = payload.get("source")
        if owner is None and isinstance(source, Ref):
            owner = source.player
        message = json.dumps({"name": name, "payload": payload},
                             ensure_ascii=False, default=str)
        if self.state.winner is not None or self.state.pending_end:
            self._trace("event", message, owner=owner, summary=name)
            return
        seq = self.state.next_emit_seq()
        self._trace("event", message, owner=owner, seq=seq, summary=name)
        event = {"name": name, "_emit": seq, **payload}
        self._release_lasting_stuns(name, payload, seq)
        insert_queue: list[_Pending] = []
        for pend in self._collect(event):
            timing = pend.block.timing or EVENT_TIMING.get(name, "queue")
            if timing == "insert":
                insert_queue.append(pend)
            else:
                # 延时界标记（定案"复制延时界=引起该次减少的结算单元"）：仅倒计时减少
                # 事件的延时 pend（觉醒·山风复制等）记当前最内层单元 id；单元未完成时
                # 不被普通 drain 冲刷（见 _drain_queue），由 _drain_horizon 按单元结算
                pend.horizon = (self._horizon_stack[-1]
                                if name == "on_countdown_reduced" and self._horizon_stack
                                else 0)
                self.queue.append(pend)
        insert_queue.sort(key=lambda pend: pend.block.priority)  # 稳定：同优先级保持收集序
        damage = event.get("damage")
        self._insert_batch_depth += 1
        self._insert_batch_barriers.append({id(pend) for pend in self.queue})
        try:
            while insert_queue:
                pend = insert_queue.pop(0)
                if (damage is not None and getattr(damage, "amount", 1) <= 0
                        and pend.block.priority >= 2):
                    # 定案(7)：「伤害改为非伤害」（优先级 1）结算后原伤害事件终止——同时机
                    # 已触发的「伤害目标转移」（优先级 2）失去当前伤害事件上下文，不再处理
                    continue
                self._resolve_pending(pend)
        finally:
            self._insert_batch_depth -= 1
            self._insert_batch_barriers.pop()
        # 结算次序不变式（旋钮②）：insert 批次是同步临时队列——emit 返回前必须
        # 全部执行完（含被定案(7)跳过的项，跳过亦已出队），无任何残留入队。
        assert not insert_queue, f"{name} 的 insert 批次未在 emit 返回前全部执行"

    def _release_lasting_stuns(self, name: str, payload: dict, seq: int) -> None:
        """持续眩晕 until_event 解除（英雄无畏"直到鸦天狗用牌/攻击/气绝"类）：
        事件名命中条目的 until_event 列表且事件涉及被看护式神（watch）时移除该眩晕。
        seq ≤ 条目 apply_seq（施加当时，含施加牌自身的使用事件）不解除。
        实际解除后补发 on_stun_released（收集完再发，避免解除连锁在遍历中改列表）。"""
        released: list[Ref] = []
        for pi, p in enumerate(self.state.players):
            for si, s in enumerate(p.shikigami):
                if not s.stuns:
                    continue
                kept = []
                for e in s.stuns:
                    events = e.get("until_event")
                    if not events or name not in events:
                        kept.append(e)
                    elif seq <= int(e.get("apply_seq", 0)):
                        kept.append(e)  # 施加当时的事件不解除（apply_seq 见 stun 动作）
                    elif self._stun_watch_hit(e, name, payload):
                        self._log(f"{self.db.shikigami[s.id].name} 的持续眩晕解除（{name}）")
                        released.append(Ref(player=pi, shikigami=si))
                    else:
                        kept.append(e)
                s.stuns[:] = kept
        for ref in released:
            self.emit("on_stun_released", target=ref)

    @staticmethod
    def _stun_watch_hit(e: dict, name: str, payload: dict) -> bool:
        """事件 payload 是否涉及持续眩晕的被看护式神：attacker/victim/target/shikigami/
        source 键中的 Ref 命中 watch=[pi, si]；或 payload.player==watch[0] 且这些键中的
        int 命中 watch 座次/数据 id（on_card_played 的 shikigami 为数据 id，on_form_destroyed
        的 shikigami 为座次——两种 int 约定都接受）。
        条目可带 watch_keys={事件名: [payload 键]}（英雄无畏全卡盘点）：限定该事件
        参与匹配的键——解除只看看护者作为事件主体（用牌者/攻击者/气绝者），其作为
        被攻击者（victim）等角色不解除；未列事件沿用默认全键。"""
        watch = e.get("watch")
        if watch is None:
            return False
        if e.get("apply_uid") is not None and payload.get("uid") == e.get("apply_uid"):
            return False  # 施加牌自身的使用事件不解除（"直到来源用牌"指其后的使用）
        watch_id = e.get("watch_id")
        keys = (e.get("watch_keys") or {}).get(
            name, ("attacker", "victim", "target", "shikigami", "source"))
        for key in keys:
            v = payload.get(key)
            if isinstance(v, Ref) and [v.player, v.shikigami] == list(watch):
                return True
            if isinstance(v, int) and payload.get("player") == watch[0] \
                    and (v == watch[1] or (watch_id is not None and v == watch_id)):
                return True
        return False

    def _collect(self, event: dict) -> list[_Pending]:
        """按当前回合方、敌方及各自注册表物理顺序收集触发快照。

        普通候选结算时不复查原条件或持有者状态；响应仍由使用流程复查。
        响应候选之间保留所属式神座次冒泡，但不改变其它来源的登记次序。
        """
        out: list[_Pending] = []
        for pi in (self.state.active, 1 - self.state.active):
            p = self.state.players[pi]
            for entry in self.triggers.entries(pi):
                if entry.kind != "card_trigger" or entry.scope == "game":
                    continue
                card = entry.payload
                zone = next((name for name in ("hand", "deck")
                             if any(candidate is card for candidate in p.zones[name])), None)
                if zone != entry.scope or card.id != entry.card_id:
                    self._sync_hand_triggers(p, card)
            collected: list[_Pending] = []
            for entry in self.triggers.entries(pi):
                pend = self._pending_from_trigger(entry, event)
                if pend is not None:
                    collected.append(pend)
                    if entry.kind == "invocation" and entry.holder is not None:
                        holder = p.shikigami[entry.holder.shikigami]
                        if self._has_keyword(holder, "inv_trigger_echo"):
                            echo = self._pending_from_trigger(entry, event)
                            if echo is not None:
                                collected.append(echo)
            out.extend(self._bubble_responses(collected, p))
        return out

    def _bubble_responses(self, collected: list[_Pending], p: PlayerState) -> list[_Pending]:
        """仅在响应候选内部按所属式神座次冒泡，保持其它候选的物理位置。"""
        positions = [i for i, pend in enumerate(collected) if pend.ctx.triggered]
        responses = sorted(
            (collected[i] for i in positions),
            key=lambda pend: (pend.ctx.source.shikigami
                              if pend.ctx.source is not None else len(p.shikigami)))
        for i, pend in zip(positions, responses):
            collected[i] = pend
        return collected

    def _collect_deferred_responses(self, event: dict, pi: int) -> list[_Pending]:
        """回合结束效果结算后，以原事件仅补收响应牌。"""
        p = self.state.players[pi]
        collected = []
        for entry in self.triggers.entries(pi):
            if entry.kind != "response":
                continue
            pend = self._pending_from_trigger(entry, event)
            if pend is not None:
                collected.append(pend)
        return self._bubble_responses(collected, p)

    def _pending_from_trigger(self, entry: TriggerEntry, event: dict) -> _Pending | None:
        """把一条注册项转换为待结算快照；一次性能力在成功收集时消耗。"""
        block = entry.block
        if block.when != event["name"]:
            return None
        pi = entry.controller
        p = self.state.players[pi]
        kind = entry.kind
        if kind in ("ability", "form", "invocation"):
            holder = entry.holder
            if holder is None:
                return None
            s = p.shikigami[holder.shikigami]
            if not s.in_play and not self._defeated_actionable(s):
                if s.despawned:
                    return None
                if s.defeated:
                    if not block.trigger_when_defeated:
                        return None
                elif not block.trigger_when_not_in_play:
                    return None
            card = None
            if kind == "form":
                if s.form is None or s.form.uid != entry.card_uid:
                    return None
                card = s.form
            if not self._match(block.condition, event, pi, holder=holder):
                return None
            return _Pending(block, ExecContext(
                controller=pi, source=holder, event=event, card=card,
                is_ability=True, ability_uid=f"shk:{pi}:{holder.shikigami}:{id(block)}"),
                seq=entry.seq)
        if kind == "field":
            ph = entry.payload
            ph_idx = next((i for i, current in enumerate(p.fields) if current is ph), None)
            if ph_idx is None:
                return None
            cond = block.condition
            if cond and "field_self" in cond:
                if event.get("player") != pi or event.get("field") != ph_idx:
                    return None
                cond = {k: v for k, v in cond.items() if k != "field_self"} or None
            if cond and "field_intensity_ge" in cond:
                if ph.intensity < int(cond["field_intensity_ge"]):
                    return None
                cond = {k: v for k, v in cond.items()
                        if k != "field_intensity_ge"} or None
            holder = self._field_source(pi, ph)
            if not self._match(cond, event, pi, holder=holder):
                return None
            return _Pending(block, ExecContext(
                controller=pi, source=holder, event=event, is_ability=True, field=ph,
                ability_uid=f"field:{pi}:{ph_idx}:{id(block)}"), seq=entry.seq)
        if kind == "player_aura":
            if not self._match(block.condition, event, pi):
                return None
            return _Pending(block, ExecContext(
                controller=pi, source=entry.source, event=event, is_ability=True),
                seq=entry.seq)
        if kind == "delayed":
            delayed = entry.payload
            holder = entry.holder
            if holder is not None and not p.shikigami[holder.shikigami].in_play:
                return None
            if not self._match(block.condition, event, pi, holder=holder):
                return None
            chosen = ([delayed["chosen"]] if delayed.get("chosen") is not None else [])
            pend = _Pending(block, ExecContext(
                controller=pi, source=holder, event=event, chosen=chosen,
                is_ability=True), seq=entry.seq)
            delayed["uses"] -= 1
            if delayed["uses"] <= 0:
                self.triggers.unregister(entry)
                entries = (p.shikigami[holder.shikigami].delayed
                           if holder is not None else p.delayed)
                entries[:] = [current for current in entries if current is not delayed]
            return pend
        if kind == "temp":
            grant = entry.payload
            if grant.uses is not None and grant.uses <= 0:
                return None
            if grant.battle is not None and event.get("battle") != grant.battle:
                return None
            if not self._match(block.condition, event, grant.controller, holder=grant.holder):
                return None
            pend = _Pending(block, ExecContext(
                controller=grant.controller, source=grant.holder, card=grant.card,
                event=event, ability_uid=f"grant:{grant.seq}"),
                temp_grant=grant, seq=entry.seq)
            if grant.uses is not None:
                grant.uses -= 1
                if grant.uses <= 0:
                    self.triggers.unregister(entry)
                    self.state.temp_grants[:] = [
                        current for current in self.state.temp_grants if current is not grant]
            return pend
        if kind == "card_trigger":
            cond = block.condition
            if cond and cond.get("card_in_hand"):
                if not any(c.id == entry.card_id for c in p.hand):
                    return None
                cond = {k: v for k, v in cond.items() if k != "card_in_hand"} or None
            if cond and cond.get("card_position"):
                if cond["card_position"] != "top" or not p.deck \
                        or p.deck[0].uid != entry.card_uid:
                    return None
                cond = {k: v for k, v in cond.items() if k != "card_position"} or None
            if not self._match(cond, event, pi):
                return None
            card = entry.payload if entry.scope in ("hand", "deck") else None
            return _Pending(block, ExecContext(
                controller=pi, event=event, card=card, card_id=entry.card_id),
                seq=entry.seq)
        if kind == "spell_echo":
            return self._pending_spell_echo(entry, event)
        if kind == "response":
            return self._pending_from_response(entry, event)
        return None

    def _pending_spell_echo(self, entry: TriggerEntry, event: dict) -> _Pending | None:
        """法术回响以来源式神的登记位置进入同一物理序列。"""
        holder = entry.holder
        if holder is None or event["name"] != "on_card_played":
            return None
        s = self.state.players[entry.controller].shikigami[holder.shikigami]
        echo = s.ext.get("spell_echo")
        if echo is None or not s.in_play:
            return None
        esid = event.get("shikigami")
        if event.get("card_type") != "spell" or event.get("play_from") != "hand" \
                or esid is None or esid == s.id or esid in echo["triggered"] \
                or echo["cursor"] >= len(echo["sequence"]):
            return None
        return _Pending(entry.block, ExecContext(
            controller=entry.controller, source=holder, event=event, is_ability=True),
            seq=entry.seq)

    def _resolve_pending(self, pend: _Pending) -> None:
        """限制效果结算的递归深度；与 emit 共用同一上限。"""
        depth = getattr(self, "_settlement_depth", 0)
        if depth >= MAX_EVENT_CHAIN:
            self._event_loop_blocked = True
            self._settle("效果结算的递归深度达到上限，已终止本次循环")
            return
        self._settlement_depth = depth + 1
        try:
            self._resolve_pending_inner(pend)
        finally:
            self._settlement_depth = depth

    def _resolve_pending_inner(self, pend: _Pending) -> None:
        """结算一个已收集的触发快照，不统一复查其收集条件或持有者状态。"""
        bid = self._battle_pre_after_assault
        if bid is not None and any(step.op == "launch_attack" for step in pend.block.steps):
            self._battle_followups.setdefault(bid, []).append(("pending", pend))
            return
        pend.ctx.block = pend.block  # 触发块自指（field_rebound"失去此能力"定位用）
        if (pend.ctx.event or {}).get("awaken_target") \
                and self._apply_switched_awaken_stats(pend):
            return
        self._resolve_block(pend.block, pend.ctx)
        if pend.ctx.card is not None and str(pend.ctx.ability_uid or "").startswith("inv:"):
            # 抽牌灵咒的效果块已结束；即使满血没有治疗动画，也按序移除卡面标记。
            self.state.timeline.append({
                "k": "v", "v": "invocation_clear", "u": pend.ctx.card.uid})
        grant = pend.temp_grant
        if grant is not None and grant.uses is not None and grant.uses <= 0:
            self.state.temp_grants[:] = [
                current for current in self.state.temp_grants if current is not grant]
            self._remove_payload_trigger(grant, kind="temp")

    @staticmethod
    def _response_block(cdef: CardDef) -> EffectBlock:
        """响应牌实际结算的效果块：response 覆盖优先（魔音扰心主动/响应结构不同），缺省 effects。"""
        return cdef.response if cdef.response is not None else cdef.effects

    def _dynamic_response_block(self, p: PlayerState, cdef: CardDef,
                                card: CardInstance) -> EffectBlock | None:
        """卡牌光环授予的响应块（有鼠如宝）；读取时求值，来源离场即消失。"""
        for aura in self._match_auras(p, cdef, card):
            if aura.get("response") is not None:
                return EffectBlock.model_validate(aura["response"])
        return None

    def _card_response_block(self, p: PlayerState, cdef: CardDef,
                             card: CardInstance) -> tuple[EffectBlock, bool]:
        dynamic = self._dynamic_response_block(p, cdef, card)
        return (dynamic, True) if dynamic is not None else (self._response_block(cdef), False)

    def _sync_card_triggers(self, player: PlayerState, card: CardInstance) -> None:
        pi = self.state.players.index(player)
        existing = [entry for entry in self.triggers.entries(pi)
                    if entry.kind == "card_trigger" and entry.payload is card]
        zone = next((name for name in ("hand", "deck")
                     if any(candidate is card for candidate in player.zones[name])), None)
        blocks = ([] if zone is None else [
            block for block in self.db.cards[card.id].triggers
            if block.trigger_scope == zone])
        if len(existing) == len(blocks) and all(
                entry.card_id == card.id and entry.scope == zone and entry.block is block
                for entry, block in zip(existing, blocks)):
            return
        for entry in existing:
            self.triggers.unregister(entry)
        for block in blocks:
            self.triggers.register(
                controller=pi, kind="card_trigger", block=block,
                card_id=card.id, card_uid=card.uid, scope=zone, payload=card)

    def _sync_hand_triggers(self, player: PlayerState, card: CardInstance) -> None:
        """按实际卡牌实例同步响应与 hand/deck 触发登记，未变时保留队列位置。"""
        self._sync_card_triggers(player, card)
        pi = self.state.players.index(player)
        existing = [entry for entry in self.triggers.entries(pi)
                    if entry.kind == "response" and entry.payload is card]
        block = None
        if any(candidate is card for candidate in player.hand):
            cdef = self.db.cards[card.id]
            candidate, dynamic = self._card_response_block(player, cdef, card)
            if dynamic or "trigger" in cdef.keywords:
                block = candidate
        if (block is not None and len(existing) == 1
                and existing[0].card_id == card.id and existing[0].block == block):
            return
        for entry in existing:
            self.triggers.unregister(entry)
        if block is not None:
            self.triggers.register(
                controller=pi, kind="response", block=block,
                card_id=card.id, card_uid=card.uid, payload=card)

    def _pending_from_response(self, entry: TriggerEntry, event: dict) -> _Pending | None:
        """响应只由非回合方在可用窗口收集，使用合法性留到结算时复查。"""
        pi = entry.controller
        if pi == self.state.active:
            return None
        # 灵咒能力宣告豁免回合结束响应抑制，其余事件沿用原窗口规则。
        if (self._suppress_responses and event["name"] != "on_invocation_trigger") \
                or self._response_used.get(pi) == (self._response_window, event["name"]):
            return None
        p = self.state.players[pi]
        card = entry.payload
        if not any(candidate is card for candidate in p.hand):
            self._sync_hand_triggers(p, card)
            return None
        cdef = self.db.cards[card.id]
        block, dynamic = self._card_response_block(p, cdef, card)
        if (not dynamic and "trigger" not in cdef.keywords) or block != entry.block:
            self._sync_hand_triggers(p, card)
            return None
        si = (self._find_card_owner(p, cdef.shikigami, cdef.id)
              if cdef.shikigami is not None else None)
        holder = Ref(player=pi, shikigami=si) if si is not None else None
        if block.when != event["name"] \
                or not self._match(block.condition, event, pi, holder=holder):
            return None
        return _Pending(block, ExecContext(
            controller=pi, source=holder, card=card, event=event, triggered=True),
            seq=entry.seq)

    def _match(self, condition: dict | None, event: dict, controller: int,
               holder: Ref | None = None, chosen: list[Ref] | None = None) -> bool:
        """条件迷你语言判定（实现见 targets.match_condition）。"""
        return targets.match_condition(self, condition, event, controller, holder, chosen)

    # ==================== 效果块结算 ====================

    def _settle_response_card(self, p: PlayerState, cdef: CardDef, ctx: ExecContext) -> bool:
        """响应牌（ctx.triggered=True）的额外开销与限制：复查、支付、插入使用分派。

        - 同一响应窗口内同一时机（_response_window + 事件名）每名玩家至多成功结算一张；
        - 从收集到结算之间局面可能已变化，必须复查手牌、条件、等级、鬼火；
        - 复查失败返回 True（短路），不占用本时机的响应名额；
        - 成功结算后支付费用、占用名额、emit on_trigger，然后按卡牌类型分派：
          战斗牌/形态牌走插入使用（_apply_response_combat / _play_form_card）后
          返回 True（短路），其余移入手牌到墓地后返回 False（调用方按 steps 结算）。
        """
        if self._response_used.get(ctx.controller) == (
                self._response_window, (ctx.event or {}).get("name")):
            return True  # 每空闲点（窗口内同一时机）每名玩家至多一张（复查失败不占名额）
        # [条件] 使用前提（福满乾坤）：不满足则任何方式都不能使用（复查失败不占名额）
        if not self._play_condition_met(p, cdef, ctx.card):
            return True
        # 收集到结算之间局面可能已变化：响应牌结算时必须复查条件、鬼火、消耗、使用者
        if ctx.card not in p.hand:
            return True
        # 持有者基准（裁决 2(4)：响应牌条件的 holder 键——energy_ge 等——以所属式神
        # 为基准求值，与收集时口径一致）：先解析所属式神座次再复查条件
        si: int | None = None
        if cdef.shikigami is not None:
            si = self._find_card_owner(p, cdef.shikigami, cdef.id)
            if si is None:
                return True
        resp_blk, dynamic = self._card_response_block(p, cdef, ctx.card)
        if not dynamic and "trigger" not in cdef.keywords:
            return True  # 光环来源在收集后离场：授予的响应同步失效
        if ctx.event is not None and resp_blk.exec_condition is None and not self._match(
                resp_blk.condition, ctx.event, ctx.controller,
                holder=Ref(player=ctx.controller, shikigami=si)
                if si is not None else None):
            return True
        # 响应的事件目标同样须属于卡牌 choose 目标池，不能以 context 引用绕过合法性。
        # 气绝前响应的受害者已进入濒死状态，仅在此时机允许其留在目标池。
        allow_dying = (ctx.event or {}).get("name") == "on_before_defeat"
        if cdef.target.kind == "choose" and ctx.event is not None:
            for step in resp_blk.steps:
                spec = step.target
                if spec is None or spec.kind != "context" or spec.key not in ("target", "victim"):
                    continue
                ref = ctx.event.get(spec.key)
                if ref is not None and ref not in targets.spec_pool_refs(
                        self, cdef.target, ctx.controller, targeted=True,
                        allow_dying=allow_dying):
                    return True
        # 裁决(7)：声明 exec_condition 的响应牌（生死无常），触发条件只在响应时机
        # （收集时）判定；结算时不复查触发条件，改为支付后、执行前检查 exec_condition
        if cdef.shikigami is not None:
            s = p.shikigami[si]
            if s.stuns:
                return True  # 眩晕式神不能响应使用其卡牌
            if s.dying and (ctx.event or {}).get("victim") != Ref(
                    player=ctx.controller, shikigami=si):
                return True  # 濒死式神不能响应；受伤者即自身的自身气绝时机链除外
            if (s.defeated and not self._defeated_actionable(s)
                    and not self._playable_when_defeated(cdef, ctx.card)
                    and not cdef.response_when_defeated):
                return True
            if not s.defeated and cdef.only_when_defeated:
                return True  # "仅在气绝时可用"：复查时存活不可用（心即归处）
            if s.level < cdef.level:
                return True
        # 尘缚之阵：响应战斗牌插入使用会把所属式神移入战斗区；若这会替换被锁定的
        # 战斗区式神，则该响应不可用（复查失败不占名额）——响应牌能否响应取决于
        # 其效果本身是否导致战斗区换人（terminology.md「战斗区锁定」）
        if (cdef.card_type == "combat" and si is not None
                and p.combat_index is not None and p.combat_index != si
                and self._combat_zone_locked(ctx.controller)):
            self._log(f"{p.name} 的响应牌【{cdef.name}】受尘缚之阵锁定，未能触发")
            return True
        cost = self._effective_cost(p, cdef, card=ctx.card)
        if p.orb < cost:
            self._log(f"{p.name} 鬼火不足，响应牌【{cdef.name}】未能触发",
                      owner=ctx.controller)
            return True
        zero_orb_before_payment = p.orb == 0
        self._pay_orb(p, ctx.controller, cost, reason="响应使用")
        if cost > 0:
            self._visual_stat(Ref(player=ctx.controller), reason="orb_spend")
        self._emit_card_animation(ctx.controller, ctx.card.uid, cdef, triggered="response")
        self._consume_card_invocations(p, cdef, zero_orb=zero_orb_before_payment)
        if self._fast_applies(p, cdef, ctx.card):
            p.fast_used = True
        if cdef.options and cdef.card_type != "reinforce":
            main = ctx.card
            sub = self.db.cards[cdef.options[0]]
            self._remove_from_zone(p, main)
            p.zones["exiled"].append(main)
            inst = CardInstance(uid=self.state.next_uid, id=sub.id, origin_id=cdef.id,
                                      appearance_source=main.appearance_source or main.id)
            self.state.next_uid += 1
            self.move_card(p, inst, "hand", reason="generate")
            ctx.card = inst
            cdef = sub
            resp_blk = self._response_block(cdef)
        # choose 目标的响应牌：自动选择事件中的被攻击者（rules.md 第二章"执行效果时选择目标"；
        # 不在合法池则无目标——自动使用而没有效果，如古尘之盾"对其自动使用"）
        if cdef.target.kind == "choose" and ctx.event is not None:
            v = ctx.event.get("victim")
            if isinstance(v, Ref) and v in targets.pool_refs(
                    self, cdef.target.pool, ctx.controller, allow_dying=allow_dying):
                ctx.chosen = [v]
        self._response_used[ctx.controller] = (
            self._response_window, (ctx.event or {}).get("name"))  # 成功结算才占用本时机名额
        self._log(f"{p.name} 的响应牌【{cdef.name}】触发")
        self.emit("on_trigger", player=ctx.controller, uid=ctx.card.uid)
        exec_cond = resp_blk.exec_condition
        if exec_cond is not None and not self._match(
                exec_cond, ctx.event or {}, ctx.controller):
            # 使用后、执行前再检查（裁决(7) 生死无常：己方战斗区须有式神——可与触发
            # 响应的被攻击式神不同）：不满足则牌已使用但效果不结算
            self._log(f"【{cdef.name}】执行前检查未通过，效果不结算")
            self.move_card(p, ctx.card, "graveyard")
            return True
        if cdef.card_type == "spell":
            # 响应使用的法术牌同发"使用前"即时时机（定案(4)：任意方式任意位置的
            # 使用均触发——友切类监听）；被无效化（反制等）：跳过效果、照常离手入
            # 墓地、不发 on_card_played（同主动使用无效化口径）
            marker = self._emit_before_card_play(ctx.controller, ctx.card, cdef, "spell")
            if marker["nullified"]:
                self.move_card(p, ctx.card, "graveyard")
                self._log(f"【{cdef.name}】的使用被无效化")
                return True
        if cdef.response is not None and (cdef.card_type != "combat" or cdef.response.steps):
            # 非空 response 覆盖块：按覆盖块效果结算（落墓地走 steps），不走战斗/形态
            # 分派——鬼斩响应战斗牌的攻击由块内 attack_buff/launch_attack 显式表达。
            # 惊梦的响应块为空，仅声明触发时机，继续走正常战斗牌分派并发起新战斗。
            # 使用后事件/弹回由调用方（_resolve_block_inner 尾部）统一处理。
            self.move_card(p, ctx.card, "graveyard")
            return False
        if cdef.card_type == "combat" and si is not None:
            # 与主动使用同一装配点：条件增强/打出时快照先于战斗数值提取（惊梦+3护甲）
            cdef = self._materialize(p, ctx.card, cdef)
            # 仅"（被）攻击时"时机触发的响应战斗牌插入当前战斗（rules.md 第二章响应备注）；
            # 其余时机（偷袭"敌方战斗区式神气绝时"等）即使战斗中触发，也不插入——
            # 按完整战斗事件流程发起一次新战斗（嵌套战斗，正常反击）
            if self._battle_stack and (ctx.event or {}).get("name") == "on_before_assault":
                # 响应战斗牌插入使用（rules.md 第二章响应备注）：不发起新战斗，加成绑定被插入的战斗
                self._apply_response_combat(p, si, ctx.card, cdef)
            else:
                # 无当前战斗/非攻击时机的响应战斗牌：不能插入，发起一次新战斗
                #（响应方式使用：不消耗出击加成，不夜之舞全卡盘点）
                self._resolve_combat_card(p, si, ctx.card, cdef, None, ctx.chosen,
                                          from_response=True)
            self._account_card_played(p, cdef, ctx.card)
            self._emit_card_played(ctx.controller, ctx.card.uid, cdef,
                                   triggered="response", chosen=ctx.chosen)
            return True
        if cdef.card_type == "form" and si is not None:
            # 响应形态牌插入使用：立即结附（风符·瞬）；牌不进墓地，形态离场才进
            # 形态牌的进场时效果镜像主动使用的形态分支（响应形态同样结算）
            self._play_form_card(p, si, ctx.card, cdef, ctx.controller, ctx.chosen)
            self._account_card_played(p, cdef, ctx.card)
            self._emit_card_played(ctx.controller, ctx.card.uid, cdef,
                                   triggered="response", chosen=ctx.chosen)
            return True
        self.move_card(p, ctx.card, "graveyard")
        return False

    def _resolve_block(self, block: EffectBlock, ctx: ExecContext, start: int = 0) -> int:
        """结算单元入口（定案"延时界=引起该次减少的结算单元"）：压栈一个唯一单元 id，
        结算期间 emit 的延时 pend 记为该单元（horizon）；返回单元 id 供调用方按单元
        drain（_drain_horizon，倒计时归零块用）。实际结算见 _resolve_block_inner。"""
        self._visual_stat_epoch += 1
        self._horizon_seq += 1
        horizon = self._horizon_seq
        self._horizon_stack.append(horizon)
        try:
            self._resolve_block_inner(block, ctx, start)
        finally:
            self._horizon_stack.pop()
        return horizon

    def _resolve_block_inner(self, block: EffectBlock, ctx: ExecContext, start: int = 0) -> None:
        """结算一个效果块：先处理响应牌的额外开销与限制（_settle_response_card），再依次执行 steps。

        按 block.steps 顺序执行动作。mode="interleaved" 时每步后清空队列，
        允许其它效果插入；mode="atomic" 时步骤连发，队列留到块外统一结算。
        步骤产生结算中交互选择（pending_choice，青灯夜谈）时挂起：续点存入
        self._suspended（内存态），由 choose 指令续跑剩余步骤（start 为续跑起点）。
        block.luck 非 None 时走运势门控（契约 §3.1）：先做运势判定，按结果决定是否
        结算 steps（choose 续跑 start > 0 时不再重复判定）。
        """
        if ctx.memo is None:
            ctx.memo = {}  # 块内步骤间暂存（damage 记录 last_damage_victims 等）
        self._ctx_stack.append((block, ctx))  # 显示过滤上下文（_log/_settle 读取栈顶）
        try:
            affected: list[Ref] | None = None
            if ctx.triggered and ctx.card is not None:
                p = self.state.players[ctx.controller]
                cdef = self.db.cards[ctx.card.id]
                if self._settle_response_card(p, cdef, ctx):
                    return
                cdef = self.db.cards[ctx.card.id]
                block = self._card_response_block(p, cdef, ctx.card)[0]
                self._ctx_stack[-1] = (block, ctx)
                self._affected_stack.append({"controller": ctx.controller, "refs": []})  # 响应法术：记录该次使用伤害过的敌方式神
            try:
                if block.luck is not None and start == 0:
                    self._run_luck_events([self._luck_event_for_block(block, ctx)])
                else:
                    self._run_block_steps(block, ctx, start)
            finally:
                if ctx.triggered and ctx.card is not None:
                    affected = self._affected_stack.pop()["refs"]
            if self.state.pending_end or self.state.winner is not None:
                return  # 牌手气绝后不再补发使用事件或执行弹回等收尾
            # mode == "atomic"：步骤连发，队列留到块外统一结算
            if ctx.triggered and ctx.card is not None:
                # 响应使用与主动使用生成同样的"卡牌的使用事件"（使用后1，延时时机）
                self._account_card_played(p, cdef, ctx.card)
                self._emit_card_played(ctx.controller, ctx.card.uid, cdef, affected,
                                       triggered="response", chosen=ctx.chosen)
                self._rebound_check(p, ctx.card, cdef)  # 弹回：响应使用同样回手
        finally:
            self._ctx_stack.pop()

    def _run_block_steps(self, block: EffectBlock, ctx: ExecContext, start: int = 0) -> None:
        """依次执行效果块的 steps（_resolve_block 与运势门控续段共用）。
        actions.AbortBlock（spend_energy gate 支付失败）：中止块剩余步骤，不算错误。"""
        for idx in range(start, len(block.steps)):
            step = block.steps[idx]
            if step.op in ("damage", "random_damage", "distribute_damage",
                           "repeat_random_damage"):
                self._visual_stat_epoch += 1
            try:
                self._run_step(step, ctx)
            except actions.AbortBlock:
                return
            if self.state.pending_end or self.state.winner is not None:
                return  # 牌手气绝后立即终止本块剩余步骤
            if block.mode == "interleaved":
                self._drain_queue()  # 步骤之间允许其它效果结算
            if self.state.pending_choice is not None and not ctx.triggered:
                # 交互选择挂起（响应牌无此类步骤，triggered 块不挂起）；
                # 内层能力先挂起时，把外层剩余步骤接到其续跑链之后。
                if self._suspended is None:
                    self._suspended = (block, ctx, idx + 1)
                else:
                    self._append_suspended_after(
                        lambda: self._resolve_block(block, ctx, idx + 1))
                return

    # ==================== 运势管线（契约 §3） ====================

    def _luck_doublers(self, judge: int) -> list[int]:
        """判定者方的运势翻倍提供者（契约"引擎读：判定者方有未气绝觉醒青蛙瓷器"）：
        在场未气绝、已觉醒的青蛙瓷器座次下标。"""
        return [i for i, s in enumerate(self.state.players[judge].shikigami)
                if s.id == _QINGWA_SHIKIGAMI and s.in_play and s.awakened is not None]

    def _luck_event_for_block(self, block: EffectBlock, ctx: ExecContext) -> dict:
        """EffectBlock.luck 门控 → 运势事件要素：luck: 4 = 成功才结算 steps；
        luck: {"x": 4, "on": "fail"} = 判定失败才结算。判定者默认控制者。"""
        spec = block.luck
        on_fail = isinstance(spec, dict) and spec.get("on") == "fail"
        x = int(spec.get("x", 1)) if isinstance(spec, dict) else int(spec)
        return {"judge": ctx.controller, "x": x, "source": ctx.source, "card": ctx.card,
                "ctx": ctx, "block": block, "on_fail": on_fail}

    def _run_luck_events(self, events: list[dict]) -> None:
        """并行运势事件同步推进：同一触发点产生的运势事件先全部入队，各时机依次推进
        （当前回合玩家先，再非回合玩家——事件顺序由调用方排定）。

        时机：投掷骰子（必 6 修饰：萌即正义判定者级 / 这把算我赢来源级首投并消耗）→
        判定时（on_luck_judge 即时时机，座敷童子重投改写骰点）→ 确定结果（应用本回合
        加减修正并封顶 6；dice_history 只记最终有效骰点、dice_six_count 同步维护）→ 判定后
        （on_luck_success 默认延时、可由块级 timing: insert 插入）→ 执行成功/失败效果
        （成功效果在翻倍标记下执行两次，不重新掷骰；失败效果不翻倍）→ 生效后
        （on_luck_effect_after 延时，预留）。
        """
        if not events:
            return
        for ev in events:
            ev["g"] = id(events) if len(events) > 1 else None
        self._deferred_luck_stack.append([])  # 本批运势事件的延时复用层（转运）
        try:
            self._run_luck_events_inner(events)
        finally:
            deferred = self._deferred_luck_stack.pop()
        # 深度优先 drain 延时复用（转运）：逐条凭空自动使用；执行期间新产生的
        # 延时复用进入嵌套 _run_luck_events 的新层并先 drain 完，故每条复用的
        # 整条递归链先于本层后续兄弟（裁决(6)"复用 1 全链先于复用 2"）
        for entry in deferred:
            if self.state.pending_end or self.state.winner is not None:
                return
            ctx = ExecContext(controller=entry["controller"], source=entry["source"],
                              chosen=entry["chosen"])
            actions.ACTIONS["auto_use"](self, ctx, targets=[], card_id=entry["card_id"],
                                        inherit_target=bool(entry["chosen"]))

    def _run_luck_events_inner(self, events: list[dict]) -> None:
        # 1. 投掷骰子（修饰：必 6）
        for ev in events:
            dice = self.rng.randint(1, 6)
            src = ev.get("source")
            s = (self.state.players[src.player].shikigami[src.shikigami]
                 if src is not None and src.shikigami is not None else None)
            if s is not None and s.ext.pop("dice_force_six_once", False):
                dice = 6  # 这把算我赢：下次以其为来源的判定首投必 6（消耗）
                ev["forced"] = True
            elif self.state.players[ev["judge"]].ext.get("dice_force_six"):
                dice = 6  # 萌即正义：判定者级光环必 6
                ev["forced"] = True
            ev["dice"] = dice
            ev["first_dice"] = dice  # 重投检测用（判定时 on_luck_judge 可改写骰点）
        # 2. 判定时（即时时机；重投改写 ev["dice"]，强制 6 不豁免本时机）。
        # 视觉事件按每次判定连续记录：首骰 → 重投 → 第二骰，再到下一项原始判定；
        # 结算仍保持同批事件全部判定后才统一确定结果。
        for ev in events:
            source = ev.get("source")
            visual_shiki = (None if ev.get("player_visual") or source is None
                            else source.shikigami)
            self.state.timeline.append({
                "k": "v", "v": "luck_dice", "p": ev["judge"], "s": visual_shiki,
                "dice": ev["dice"], "g": ev.get("g"),
            })
            self.emit("on_luck_judge", luck=ev, judge=ev["judge"],
                      source=source, x=ev["x"], dice=ev["dice"])
            if ev.get("rerolled"):
                self.state.timeline.append({
                    "k": "v", "v": "luck_dice", "p": ev["judge"], "s": visual_shiki,
                    "dice": ev["dice"], "g": ev.get("g"),
                })
        # 3. 确定结果 + 掷骰记账（只记最终有效骰点；被重投覆盖的首投不计入）
        for ev in events:
            jp = self.state.players[ev["judge"]]
            judged_dice = ev["dice"]
            bonus = int(jp.ext.get("dice_bonus_turn", 0))
            if bonus:
                ev["dice"] = min(6, max(1, ev["dice"] + bonus))
            ev["success"] = ev["dice"] >= ev["x"]
            jp.ext.setdefault("dice_history", []).append(ev["dice"])
            if ev["dice"] == 6:
                jp.ext["dice_six_count"] = jp.ext.get("dice_six_count", 0) + 1
            # 结算明细：运势判定全程可见（重投/必 6 修饰一并标注）
            cast = f"掷出 {judged_dice} 点"
            if judged_dice != ev["first_dice"]:
                cast = f"掷出 {ev['first_dice']} 点，重投为 {judged_dice} 点"
            if bonus:
                cast += f"，修正为 {ev['dice']} 点"
            mods = ["必 6"] if ev.get("forced") else []
            mods.append(f"需 ≥{ev['x']}")
            self._settle(f"【运势】{jp.name} {cast}（{'；'.join(mods)}）："
                         f"{'成功' if ev['success'] else '失败'}")
            source = ev.get("source")
            visual_shiki = (None if ev.get("player_visual") or source is None
                            else source.shikigami)
            self.state.timeline.append({
                "k": "v", "v": "luck_result", "p": ev["judge"], "s": visual_shiki,
                "dice": ev["dice"], "success": ev["success"],
                "on_fail": ev.get("on_fail", False), "g": ev.get("g"),
            })
        # 4-6. 判定后（延时）→ 执行成功/失败效果 → 生效后（延时，预留）
        for ev in events:
            if self.state.pending_end or self.state.winner is not None:
                return
            judge = ev["judge"]
            success = ev["success"]
            ctx = ev["ctx"]
            if ctx.memo is None:
                ctx.memo = {}
            ctx.memo["luck_dice"] = ev["dice"]  # 效果上下文变量：amount_ctx 读取点
            if success:
                jp = self.state.players[judge]
                jp.ext["luck_success_game"] = jp.ext.get("luck_success_game", 0) + 1
                jp.ext["luck_success_turn"] = self.state.turn  # 最近一次成功的回合号（青蛙光环读）
                self._emit_luck_success(ev)
            if success != ev.get("on_fail", False):
                # 翻倍（觉醒青蛙瓷器）：成功效果执行两次；失败效果（on: fail）不翻倍
                times = 2 if (success and self._luck_doublers(judge)) else 1
                if times == 2:
                    self._settle(f"【运势】{self.state.players[judge].name} "
                                 "的成功效果翻倍（觉醒青蛙瓷器）")
                for _ in range(times):
                    self._run_luck_continuation(ev)
                self.emit("on_luck_effect_after", luck=ev, judge=judge,
                          source=ev.get("source"), x=ev["x"], dice=ev["dice"])

    def _run_luck_continuation(self, ev: dict) -> None:
        """执行运势事件的成功/失败效果：步骤级 then 子步骤 / 块级门控的块 steps。"""
        if self.state.pending_end or self.state.winner is not None:
            return
        ctx = ev["ctx"]
        if ev.get("block") is not None:
            self._run_block_steps(ev["block"], ctx)
            return
        for st in ev.get("then") or ():
            self._run_step(st, ctx)
            self._drain_queue()  # 与 interleaved 块一致：步骤之间允许其它效果结算
            if self.state.pending_end or self.state.winner is not None:
                return

    def _emit_luck_success(self, ev: dict) -> None:
        """判定后（延时时机 on_luck_success）：正常发出；判定者方翻倍标记生效时，
        各延时 handler 追加执行一次（岭上开花/觉醒妖狐同样翻倍；翻倍提供者自身的能力、
        响应牌与临时触发不翻倍）。"""
        judge = ev["judge"]
        self.emit("on_luck_success", luck=ev, judge=judge,
                  source=ev.get("source"), x=ev["x"], dice=ev["dice"])
        doublers = self._luck_doublers(judge)
        if not doublers:
            return
        event = {"name": "on_luck_success", "_emit": self.state.next_emit_seq(),
                 "luck": ev, "judge": judge, "source": ev.get("source"),
                 "x": ev["x"], "dice": ev["dice"]}
        for pend in self._collect(event):
            if pend.temp_grant is not None or pend.ctx.triggered:
                continue  # 响应标记/临时触发不参与翻倍；形态 ctx.card 不属于响应
            src = pend.ctx.source
            if src is not None and src.player == judge and src.shikigami in doublers \
                    and pend.ctx.card is None:
                continue  # 觉醒提供者自身的能力不翻倍；其形态能力有独立 ctx.card
            self.queue.append(pend)

    def _run_step(self, step: Step, ctx: ExecContext) -> None:
        if self.state.pending_end or self.state.winner is not None:
            return  # 终局统一防线：任何原子效果步均不得继续执行
        fn = actions.ACTIONS.get(step.op)
        if fn is None:
            raise IllegalAction(f"未知动作: {step.op}")  # 加载时已校验，此处双保险
        params = dict(step.model_extra or {})
        params.pop("after_target", None)  # 战斗流程调度标记，不下发给原子 op
        if step.condition is not None:
            if "condition" in self._op_params(step.op, fn):
                # op 自身声明 condition 参数（delay_grant 的延迟块触发条件）：作为参数传递
                params["condition"] = step.condition
            else:
                cond = step.condition
                if "field_intensity_ge" in cond:
                    # 步级专用键（月坠"然后若耐久>=30"，定案(13)——仅在同一块的
                    # 获得耐久结算串内判定）：触发来源幻境（ctx.field）当前耐久 ≥ n，
                    # 不满足跳过该步；由执行器消费，不进条件迷你语言。
                    # 同一块内多次判定共享**首次判定的快照**（ctx.memo 块级暂存）——
                    # "若…则自毁并造成伤害"类：自毁归零后后续步仍按判定时的耐久通过
                    if ctx.memo is None:
                        ctx.memo = {}
                    snap = ctx.memo.get("field_intensity_ge_snap")
                    if snap is None:
                        snap = (ctx.field.intensity if ctx.field is not None else 0)
                        ctx.memo["field_intensity_ge_snap"] = snap
                    if snap < int(cond["field_intensity_ge"]):
                        return
                    cond = {k: v for k, v in cond.items()
                            if k != "field_intensity_ge"} or None
                if cond is not None and "memo_ge" in cond:
                    # 步级专用键（百闻一得"若弃了牌才升级/抽牌"，全卡盘点(2)——执行器
                    # 消费，不进条件迷你语言）：{"key": k, "ge": n} = 块内暂存
                    # ctx.memo[k] ≥ n 才执行该步
                    spec = cond["memo_ge"]
                    got = int((ctx.memo or {}).get(spec["key"], 0))
                    if got < int(spec["ge"]):
                        return
                    cond = {k: v for k, v in cond.items()
                            if k != "memo_ge"} or None
                if cond is not None and "memo_card_type" in cond:
                    # 最近一次 remove_deck 的实际牌实例主类型；空库写入 None。
                    if (ctx.memo or {}).get("removed_card_type") != cond["memo_card_type"]:
                        return
                    cond = {k: v for k, v in cond.items()
                            if k != "memo_card_type"} or None
                if cond is not None and "memo_card_type_not" in cond:
                    got = (ctx.memo or {}).get("removed_card_type")
                    if got is None or got in cond["memo_card_type_not"]:
                        return
                    cond = {k: v for k, v in cond.items()
                            if k != "memo_card_type_not"} or None
                if cond is not None and not self._match(
                        cond, ctx.event or {}, ctx.controller,
                        holder=ctx.source, chosen=ctx.chosen):
                    return  # Step 级条件不满足：跳过该步（条件迷你语言，见 targets.match_condition）
        refs = targets.resolve(self, step.target, ctx)
        for num_key in ("amount", "power", "health", "shield"):
            if isinstance(params.get(num_key), dict):
                raw_num = params[num_key]
                if any(raw_num.get(k) == "target"
                       for k in ("health_of", "half_health_of", "power_of")):
                    # 逐目标动态数值（凋零之森"对他所有角色造成等同于他自身一半生命
                    # 的伤害"、和气满满"减少等同此时力量的力量"）：不以来源/事件
                    # 预解析，原样传字典由 op 逐目标求值
                    continue
                # 动态数值（enhance 快照 / shield_of / power_of / ext / 事件引用等）：
                # 以 ctx 来源式神与触发事件求值（援护/古尘之壁/鸩觉醒/毒之华）；
                # power 键供 attack_buff 类"直到攻击后"力量走同一流水线（势）
                src = (self.state.players[ctx.source.player].shikigami[ctx.source.shikigami]
                       if ctx.source is not None and ctx.source.shikigami is not None else None)
                params[num_key] = self._step_amount(step, ctx.card, src,
                                                    event=ctx.event, game=self,
                                                    memo=ctx.memo,
                                                    controller=ctx.controller,
                                                    chosen=ctx.chosen,
                                                    key=num_key,
                                                    field=ctx.field)
        message = json.dumps({
            "op": step.op,
            "params": params,
            "refs": refs,
            "controller": ctx.controller,
            "source": ctx.source,
            "card_uid": ctx.card.uid if ctx.card is not None else None,
            "event": ctx.event,
        }, ensure_ascii=False, default=str)
        self._trace("op", message, owner=ctx.controller)
        fn(self, ctx, targets=refs, **params)

    def _op_params(self, op: str, fn) -> frozenset:
        """op 函数的参数名集合（缓存；用于区分 Step 级 condition 与 op 的 condition 参数）。"""
        cached = self._op_param_cache.get(op)
        if cached is None:
            import inspect
            cached = frozenset(inspect.signature(fn).parameters)
            self._op_param_cache[op] = cached
        return cached

    def _drain_horizon(self, horizon: int) -> None:
        """按结算单元 drain 效果队列（定案"复制延时界=引起该次减少的结算单元"）：只
        结算标记为该单元的倒计时减少延时 pend（按入队顺序），其余留队由外层统一
        结算——中途插入结算的能力块完成时不冲刷卡牌级延时项。结算中产生的新标记
        延时项属于新单元（被结算块自身压栈），不混入本批。"""
        # 结算次序不变式（旋钮⑤）：按单元冲刷延时项时该单元必须已完成——倒计时
        # 单元经 _resolve_block 的 finally 出栈后才走到这里；抽牌/灵咒挂起单元
        # 不压栈（_draw_event 手工分配 id），此检查对其恒过。
        if horizon in self._horizon_stack:
            raise RuntimeError(
                f"结算次序不变式违反：结算单元 {horizon} 尚未完成（仍在单元栈"
                f" {list(self._horizon_stack)} 中），不应按单元冲刷其延时项")
        guard = 0
        while not self.state.pending_end and self.state.pending_choice is None:
            pend = next((p for p in self.queue if p.horizon == horizon), None)
            if pend is None:
                return
            guard += 1
            if guard > MAX_QUEUE_ITERATIONS:
                self.queue.clear()
                raise RuntimeError("效果队列疑似死循环，已强制清空")
            self.queue.remove(pend)
            self._resolve_pending(pend)

    def _drain_queue(self) -> None:
        """循环结算效果队列，带死循环保护。

        若游戏已进入"待结束"状态，不再执行已入队的触发式能力；队列处理完成后，
        把 pending_end 正式转为 winner，进入游戏结束阶段。

        延时界跳项（定案"复制延时界=引起该次减少的结算单元"）：带结算单元标记
        （horizon 非 0）的倒计时减少延时 pend 只在两种时机结算——引起它的单元
        完成时由 _drain_horizon 按单元结算；或最外层排水（_horizon_stack 为空，
        指令/回合级）统一清尾。结算中途（能力块/战斗等嵌套排水）只排无标记项，
        不冲刷任何单元的复制延时项（含外层卡牌级与本单元尚未完成的）。
        即时触发批次只结算本批新产生的延时项，外层旧队列留到同步事件完成后；
        原子重复期间则禁止一切嵌套排水。
        """
        if self._repeat_atomic_depth:
            return
        self._drain_depth += 1
        try:
            self._drain_queue_inner()
        finally:
            self._drain_depth -= 1

    def _drain_queue_inner(self) -> None:
        guard = 0
        barrier = self._insert_batch_barriers[-1] if self._insert_batch_barriers else set()
        while True:
            if self.state.pending_choice is not None:
                break  # 所有交互均保留后续队列，续答后按原顺序结算
            if not self._horizon_stack:
                pend = next((p for p in self.queue if id(p) not in barrier), None)
            else:
                pend = next((p for p in self.queue
                             if p.horizon == 0 and id(p) not in barrier), None)
            if pend is None:
                if (self._deferred_defeats and not self.state.pending_end
                        and self._drain_depth == 1):
                    # 伤害插入帧期间延后的气绝事件（裁决(7)(9)）：队列冲刷完毕
                    # （插入效果触发的延时能力——移动/牌手伤害的监听——已结算）
                    # 后统一生成，其延时批次继续入队由本循环结算；仅最外层排水处理
                    # （嵌套排水可能处于插入帧触发的多步能力块步骤之间——此时定死
                    # 濒死者会截断该块剩余步骤，如觉醒·鸦天狗移回后的额外攻击）
                    deferred, self._deferred_defeats = self._deferred_defeats, []
                    for ref, source, reason in deferred:
                        self.check_defeated(ref, source=source, reason=reason)
                    continue
                break
            if self.state.pending_end:
                self.queue.clear()
                self._deferred_defeats.clear()  # 待结束：延后的气绝事件一并丢弃
                break
            guard += 1
            if guard > MAX_QUEUE_ITERATIONS:
                self.queue.clear()
                raise RuntimeError("效果队列疑似死循环，已强制清空")
            self.queue.remove(pend)
            self._resolve_pending(pend)
        # 结算次序不变式（旋钮⑤/⑥）：正常排水结束后，残留项只能是带单元标记
        # （horizon != 0）的延时项——属尚未完成的结算单元，留待 _drain_horizon
        # 或最外层清尾；最外层排水（无进行中单元）必须完全清空。pending_end
        # 分支已整队清空，不在此列。即时批次的外层屏障项允许留到批次后结算。
        remaining = [p for p in self.queue if id(p) not in barrier]
        if self.state.pending_choice is None and (
                any(p.horizon == 0 for p in remaining)
                or (remaining and not self._horizon_stack)):
            raise RuntimeError(
                "结算次序不变式违反：排水结束后队列残留不该剩余的延时项 "
                f"{[f'{p.block.when}(horizon={p.horizon})' for p in remaining]}"
                f"（单元栈={list(self._horizon_stack)}）")
        # 待结束状态 → 正式结束
        if self.state.pending_end and self.state.winner is None:
            if self.state.pending_loser == -1:
                self.state.winner = -1
                self._log("对局超过最大回合数，平局结束")
            else:
                self.state.winner = 1 - self.state.pending_loser
                self._log(f"{self.state.players[self.state.winner].name} 获胜！")
            self.state.pending_end = False

    # ==================== 内部工具 ====================

    def _find_shikigami(self, p: PlayerState, defn_id: int) -> int | None:
        for i, s in enumerate(p.shikigami):
            if s.id == defn_id:
                return i
        return None

    def _find_card_owner(self, p: PlayerState, defn_id: int,
                         card_id: int | None = None) -> int | None:
        """卡牌所属式神的座次：按数据 id 直查；查不到时查式神替换标记
        （ext["replace_owner"]，觉醒·番茄——替换物承继原式神的全部卡牌使用权，
        以替换物座次为来源）；气绝变形实体经 defeat_origin 找回原式神。普通变形物
        （transform_owner）不在此列；鬼使白仅放行兄弟之忆与冥界领路人。"""
        if defn_id == 100509 and card_id in (10050902, 10050951):
            return next((j for j, st in enumerate(p.shikigami)
                         if st.id == 10050999 and st.transform_owner == defn_id
                         and st.switch_origin is not None), None)
        si = self._find_shikigami(p, defn_id)
        if si is not None:
            return si
        replaced = next((j for j, st in enumerate(p.shikigami)
                         if st.ext.get("replace_owner") == defn_id), None)
        if replaced is not None:
            return replaced
        return next((j for j, st in enumerate(p.shikigami)
                     if st.defeat_origin is not None
                     and st.defeat_origin.get("id") == defn_id), None)

    def _own_shikigami(self, p: PlayerState, i: int) -> ShikigamiState:
        if not 0 <= i < len(p.shikigami):
            raise IllegalAction("式神序号无效")
        s = p.shikigami[i]
        if s.despawned or (s.defeated and not self._defeated_actionable(s)):
            raise IllegalAction(f"{self.db.shikigami[s.id].name} 无法行动（气绝/已离场）")
        return s

    def _display_suppressed(self) -> bool:
        """结算明细显示过滤（2026-08 维护者改进①）：持有式神不在场（气绝/离场/
        未进场）的**卡牌触发器**（CardDef.triggers 游离触发块，ctx.card_id 通道——
        姑获鸟'伞剑'类）结算期间不产生任何日志/明细行（效果本身照常结算）。
        豁免：块带 trigger_when_defeated / trigger_when_not_in_play（设计为离场/
        气绝/未进场后生效）；式神能力（收集处已按在场门控，"先触发后执行"触发后
        气绝的合法执行不在此列）、牌手级 player_aura、幻境能力、响应牌使用均不过滤。"""
        if not self._ctx_stack:
            return False
        block, ctx = self._ctx_stack[-1]
        if ctx.card_id is None or ctx.triggered or ctx.is_ability or ctx.field is not None:
            return False
        cdef = self.db.cards[ctx.card_id]
        if block is None or not any(block is trigger for trigger in cdef.triggers):
            return False
        if block.trigger_when_defeated or block.trigger_when_not_in_play:
            return False
        sid = cdef.shikigami
        if sid is None:
            return False  # 中立牌无持有式神
        p = self.state.players[ctx.controller]
        si = self._find_shikigami(p, sid)
        return si is None or not p.shikigami[si].in_play

    def _log(self, msg: str, *, owner: int | None = None) -> None:
        if self._display_suppressed():
            return
        self.state.log.append(msg)
        self.state.log_vis.append(owner)
        entry: dict[str, Any] = {"k": "l", "m": msg}
        if owner is not None:
            entry["o"] = owner  # 非公开信息：仅所属方可见（联机按 viewer 过滤）
        self.state.timeline.append(entry)

    def _settle(self, msg: str, *, owner: int | None = None) -> None:
        """结算明细记录（GameState.settle_log）：等级/力量/战力/生命/护甲/破甲变化与
        各事件开始结束。纯记录不打印——GUI 在空闲点取增量逐条展示（client/presentation.py）。
        数值类事件只记本通道、不再写 _log 孪生行（避免联机端双通道同屏重复）。
        两通道同步记入 timeline 合流（结算播放按真实发生顺序）。
        owner：非公开信息行的所属方下标（仅该方可见，见 _log）。"""
        if self._display_suppressed():
            return
        self.state.settle_log.append(msg)
        self.state.settle_vis.append(owner)
        entry: dict[str, Any] = {"k": "s", "m": msg}
        if owner is not None:
            entry["o"] = owner
        self.state.timeline.append(entry)
