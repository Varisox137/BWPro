# 统一能力触发队列 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 将所有触发式能力纳入每方有序的内部登记队列，并按当前回合方优先、触发快照执行、响应使用时复查的口径结算。

**Architecture:** 新增轻量 `TriggerRegistry` 保存队列与条目身份；现有状态对象仍负责真实区域和能力数据，`Game` 在各生命周期点登记/注销。各来源先迁移到注册条目，最后由统一收集器生成现有 `_Pending`，保留 `emit`、延时队列和效果块结算。

**Tech Stack:** Python 3.14、Pydantic、pytest、现有 YAML 卡牌数据库；无新增依赖。

## Global Constraints

- 设计依据：`docs/superpowers/specs/2026-12-21-trigger-queue-design.md`。
- 测试命令：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q`；GUI 测试另加 `QT_QPA_PLATFORM=offscreen`。
- 数据校验：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`。
- 不修改 `card_data_raw.md`，不改卡牌原文；schema 只新增字段；条件键先登记 `core/registry.py`。
- 内部队列不得加入联机公开 `GameState`，不得泄露未知卡牌 id/uid 或响应资格。
- 保留现有 `timing`、`priority`、响应窗口/冒泡、`horizon`、交互挂起和 `pending_end` 语义。
- 保留工作区现有未提交改动，不执行 `git commit`、`git push` 或其它 git 变更操作。
- 每个行为修改先写失败测试并确认失败，再写最小实现；任务内先跑相关测试，最终由主上下文跑全量测试和 `db.validate`。

---

### Task 1: 内部触发登记结构

**Files:**
- Create: `core/trigger_queue.py`
- Modify: `core/engine.py:202-210`（仅持有注册表）
- Test: `tests/test_trigger_queue.py`

**Interfaces:**
- Produces: `TriggerEntry`、`TriggerRegistry.register(...) -> TriggerEntry`、`unregister(entry)`、`entries(player) -> tuple[TriggerEntry, ...]`。
- `TriggerEntry` 字段：`seq/kind/block/controller/holder/source/card_id/card_uid/scope/payload`；`payload` 仅保存现有运行时条目的引用，不进入公开状态。

- [x] **Step 1: 写注册顺序、精确注销和快照隔离测试**

```python
def test_trigger_registry_order_remove_and_snapshot(make_game):
    game = make_game()
    block = F.block(when="on_draw")
    first = game.triggers.register(controller=0, kind="test", block=block)
    second = game.triggers.register(controller=0, kind="test", block=block)
    other = game.triggers.register(controller=1, kind="test", block=block)
    assert second.seq > first.seq
    assert game.triggers.entries(0) == (first, second)
    snapshot = game.triggers.entries(0)
    game.triggers.unregister(first)
    assert snapshot == (first, second)
    assert game.triggers.entries(0) == (second,)
    assert game.triggers.entries(1) == (other,)
    game.triggers.unregister(first)  # 重复注销幂等
```

- [x] **Step 2: 运行并确认因注册表尚不存在而失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py::test_trigger_registry_order_remove_and_snapshot`

- [x] **Step 3: 实现最小注册表**

```python
@dataclass
class TriggerEntry:
    seq: int
    kind: str
    block: EffectBlock
    controller: int
    holder: Ref | None = None
    source: Ref | None = None
    card_id: int | None = None
    card_uid: int | None = None
    scope: str | None = None
    payload: Any = None
```

`TriggerRegistry` 内部保存 `list[list[TriggerEntry]]`；`register` 调用 `state.next_ability_seq()` 并追加，`entries` 返回 tuple，`unregister` 按对象身份移除且不存在时不报错。在 `Game.__init__` 增加 `self.triggers = TriggerRegistry(state)`。

- [x] **Step 4: 运行新测试并确认通过**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py`

### Task 2: 式神、形态、灵咒、幻境、牌手和临时能力生命周期

**Files:**
- Modify: `core/engine.py` 的 `_register_ability_countdown`、`_awaken_rebind`、`check_defeated`、`_revive`、变形/替换/还原、`_attach_form`、`_destroy_form`、`attach_invocation`、`_remove_invocation`、`_summon_field`、`_destroy_field`
- Modify: `core/actions.py` 的 `delay_grant`、`player_aura`、临时能力注册点
- Test: `tests/test_trigger_queue.py`、`tests/test_mechanics.py`（辉夜姬幻境合并顺序）

**Interfaces:**
- Consumes: Task 1 的 `game.triggers`。
- Produces: `Game._register_shikigami_triggers(pi, si)`、`_remove_shikigami_triggers(pi, si)`、`_register_form_triggers(...)` 及对应来源的精确注销辅助函数。
- 本任务只保证登记生命周期；旧收集器暂时保留，避免半迁移状态改变结算。

- [x] **Step 1: 写生命周期失败测试**

覆盖同一测试主题的多场景：基础能力升至 1 级登记、觉醒只替换基础条目、形态结附/离场、气绝注销普通条目、复活获得新序号、`trigger_when_defeated/not_in_play` 例外、灵咒 retain 例外、幻境 extra ability 合并与禁用、牌手 game/form 作用域、敌方 temp grant 仍保留其 controller。另在 `tests/test_mechanics.py` 用真实辉夜姬幻境写失败回归：最新幻境是龙首之玉时，合并后的同时机能力仍按燕子安贝、佛前石钵、龙首之玉执行；同名能力不重复，耐久为总和。

```python
def test_trigger_registry_form_leave_and_awaken_rebind(db, make_game):
    game = make_game()
    shiki = game.state.players[0].shikigami[0]
    shiki.level = 1
    game._register_ability_countdown(0, 0)
    base_entries = [e for e in game.triggers.entries(0) if e.kind == "ability"]
    assert base_entries
    # 使用工厂形态完成结附后，form 条目存在且 seq 晚于基础能力。
    # 觉醒换绑后 base 条目全部更新，form 条目对象保持不变。
    # _destroy_form 发出离场事件后注销 form，已生成的 _Pending 不在本任务取消。
```

测试必须使用真实 `_attach_form`、`_awaken_rebind`、`_destroy_form`，不只直接调用注册辅助函数。

- [x] **Step 2: 运行并确认缺少登记而失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py -k 'lifecycle or form_leave or awaken_rebind'`

- [x] **Step 3: 接入统一生命周期**

每个非倒计时 `EffectBlock` 注册一个条目；同一块多次触发仍是一条登记，只有 `inv_trigger_echo` 等显式双倍机制在收集时展开。形态离场保持在 `emit("on_form_destroyed")` 后注销。气绝保留显式例外，复活重登记当前基础/觉醒能力。`temp_grants` 条目带 `payload=grant`，不得按当前回合方改变 controller。辉夜姬合并时将保留幻境的自身与合并能力按 `10030301 → 10030304 → 10030305` 重建登记顺序；其它幻境保持原队列位置，同名 id 仍去重，耐久与完整消灭事件流不变。

- [x] **Step 4: 跑新测试及既有生命周期回归**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py tests/test_countdown.py tests/test_mechanics.py -k 'trigger_registry or ability_entry or untransform or replace_entry or form'`

### Task 3: 响应牌按手牌实例登记，使用合法性延后复查

**Files:**
- Modify: `core/engine.py` 的 `start`、`_swap_hand_card`、`_remove_from_zone`、`move_card`、`_collect_responses`、`_settle_response_card`、动态响应光环变更点
- Test: `tests/test_trigger_queue.py`、`tests/test_response.py`

**Interfaces:**
- Produces: `Game._sync_hand_triggers(player, card)`；响应条目 `kind="response"`、`card_uid=card.uid`、`payload=card`。
- `_collect_responses(event, pi)` 改为读取响应条目，只检查时机、响应资格和响应条件；`_settle_response_card` 统一检查使用合法性。

- [x] **Step 1: 写“收集时 0 火，执行前由较早能力补火”的失败测试**

构造非回合方一个先于响应入场的能力：同一响应时机给己方牌手 1 火；手牌响应收集时牌手 0 火。期望先执行补火，再成功使用响应并支付 1 火。

```python
def test_response_usage_cost_checked_after_earlier_trigger(db, make_game):
    # 非回合方基础能力：on_before_assault -> gain_orb(self, 1)
    # 响应牌：on_before_assault -> gain_shield(1)，cost=1。
    # 初始 orb=0；能力先于手牌响应登记。
    # 攻击后断言 orb=0、响应已入墓地、护盾已增加。
```

另写离场注销测试：使用、调度、移除后响应条目消失；回手产生新条目；起手和动态授予/撤销响应资格均正确登记。

- [x] **Step 2: 确认新测试因收集阶段过滤 0 火响应而失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py -k 'response'`

- [x] **Step 3: 实现登记与复查迁移**

起始手牌静默登记，不发入手事件。`_swap_hand_card` 直接 pop/insert 的路径同步换出注销、换入登记。动态响应资格变化调用 `_sync_hand_triggers`。将收集阶段的 orb/level/stun/defeated/dying 等检查移到 `_settle_response_card`；特别注意把当前只在收集处存在的 dying 检查及“受伤者即自身”例外一并迁移。响应条件仍在收集与执行两处检查，名额和冒泡逻辑不改。

- [x] **Step 4: 跑响应回归**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py tests/test_response.py`

### Task 4: 卡牌触发器的 game/hand/deck 作用域

**Files:**
- Modify: `db/schema.py` 的 `EffectBlock`
- Modify: `core/engine.py` 的初始化、卡牌区域同步、`_collect_card_triggers`
- Modify: `core/actions.py` 的 `auto_use_deck_top` 及必要的实例写入读取点
- Modify: `core/registry.py`
- Modify: 含 `triggers:` 的现有 `db/**/*.yaml`
- Test: `tests/test_trigger_queue.py`、`tests/test_enhance.py`

**Interfaces:**
- Produces: `EffectBlock.trigger_scope: Literal["game", "hand", "deck"] = "game"`。
- 卡牌条目统一 `kind="card_trigger"`；hand/deck 的 `payload` 是实际 `CardInstance`，game 只携带 `card_id`。
- 新条件键 `card_position="top"` 由卡牌收集器消费，按 `card_uid` 判断实际牌库顶。

- [x] **Step 1: 写同名实例与牌库顶失败测试**

```python
def test_hand_trigger_scope_is_per_instance(db, make_game):
    # 构造 trigger_scope="hand"：on_after_heal -> add_mod(to="instance", amount=1)
    # 两张同名牌先入手：一次事件后两张各 +1，而不是整批写入造成重复计数。
    # 第一张离手后再次事件：只有仍在手的第二张 +1。
    # 新抽到的同名第三张不从 hand 型增强追溯旧事件。
```

另测两个同名 game 块一次事件只让共享 persistent +1，后生成同名实例能读历史；两个 deck 同名实例只有 `p.deck[0]` 的 uid 被收集并自动使用。

- [x] **Step 2: 确认新测试因缺少作用域/实例身份而失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py -k 'scope or deck_top'`

- [x] **Step 3: 实现作用域与区域生命周期**

`game` 在首个游戏事件前对当前环境数据库每方每卡 id/块登记一次，保留生成前历史。hand/deck 在起手和每次真实区域变化时登记/注销，同区重排不换序号。`_collect_card_triggers` 不再扫描数据库，改读注册条目并生成带实际 `ctx.card` 的 `_Pending`。

- [x] **Step 4: 逐卡迁移正式数据**

- `game`：所有写 `to=persistent` 的本局共享计数块，包括风之舞、轮回、吾即正义、禁锢之刀、凤凰火投射增强、萤草持久增强等对应历史版本。
- `hand`：血怒、妖怪屋·灵力/灵力之泉、净琉璃御前手牌增强，以及茨木随机强化、兵俑/姑获鸟/山童/酒吞等手牌增强或手牌光环块。手牌自写改 `to="instance"`；每实例随机强化改 `selection="current_card"`。
- `deck`：般若鬼袭/恶戏所有历史版本，增加 `card_position: top`，`auto_use_deck_top` 使用 `ctx.card` 对应实例。

不得修改 `text`。每个版本快照都迁移，不能只改首版或 best。

- [x] **Step 5: 跑增强、牌库顶与数据校验**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py tests/test_enhance.py tests/test_pack05_final_data.py -k 'trigger or enhance or deck_top or divine'`

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`

### Task 5: 统一收集顺序与触发快照执行

**Files:**
- Modify: `core/engine.py` 的 `_collect` 及各 `_collect_*` 来源转换函数
- Test: `tests/test_trigger_queue.py`、`tests/test_combat.py`、`tests/test_damage.py`

**Interfaces:**
- Produces: `Game._pending_from_trigger(entry, event) -> _Pending | None`，各来源共享统一入口；一次性延迟/temp 的 uses 消耗仍发生在成功收集时。
- `_collect(event)` 只按 `(active, 1-active)` 和注册表物理顺序遍历，不再按来源类型拼接。

- [x] **Step 1: 写跨类型与敌我顺序失败测试**

依次登记：当前方牌手能力、当前方形态、当前方临时能力、敌方基础能力、敌方临时能力；同一事件全部匹配。断言收集顺序严格为上述登记次序。另测较早能力使后续普通能力持有者气绝，后续仍执行且不重查原条件；响应仍按 Task 3 例外复查。

```python
def test_trigger_collection_uses_registry_order_across_sources(db, make_game):
    # 所有块只向 ctx/测试账本追加自身 kind，不改变触发条件。
    # game.emit("on_draw", player=0, count=1)
    # 断言 [(p.ctx.controller, p.ctx.event["name"], p.seq) ...] 与注册表一致。
```

- [x] **Step 2: 确认旧收集器因来源拼接和 temp grant 敌我混排而失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py -k 'collection_uses_registry_order or defeated_after_collect'`

- [x] **Step 3: 实现统一分派**

按注册表顺序逐条匹配。保留响应通常仅非回合方、回合结束响应抑制和窗口名额；保留字段/灵咒/动态资格的专用条件。`_Pending.seq=entry.seq`，`ctx.card/source/holder/event` 与迁移前一致。`emit` 的 insert priority 稳定排序和 queue/horizon 分派不改。删除不再使用的旧全量扫描与重复排序代码。

- [x] **Step 4: 跑触发、响应、伤害和战斗回归**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_trigger_queue.py tests/test_response.py tests/test_combat.py tests/test_damage.py`

### Task 6: 文档同步、精简与最终验收

**Files:**
- Modify: `docs/rules.md` 第一章、响应牌及卡牌触发器相关段落
- Modify: `docs/terminology.md` 的能力进场顺序、卡牌触发器、`card_position` 等条目
- Modify: `AGENTS.md`（仅当机制清单/进度描述因本次落地需要更新）
- Review: `core/engine.py`、`core/actions.py`、`core/trigger_queue.py`、`tests/test_trigger_queue.py`

- [x] **Step 1: 更新文档并清除旧描述**

明确“登记队列”和“执行队列”的区别，删除“卡牌触发器每次全库扫描”“temp grant 只在当前方收集”等旧实现描述。所有新增字段/条件键登记术语表。

- [x] **Step 2: 精简复查**

删除已被统一分派取代的旧收集辅助函数和无用测试重复；合并同机制用例，不按式神社名单独建文件。不得顺手重构无关战斗、GUI 或数据代码。

- [x] **Step 3: 主上下文亲自运行全量验收**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q`

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`

Run: `git diff --check`

Expected: 全量测试无失败、数据校验通过、差异检查无输出。只有三项均通过才汇报完成；不擅自提交。
