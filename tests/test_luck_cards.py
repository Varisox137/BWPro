"""运势批次（青蛙瓷器/山兔/座敷童子/妖狐）真实数据卡牌级端到端测试。

真实 db YAML 端到端（gdb fixture，风格同 test_data.py）。
- 骰点控制：运势判定掷 1d6 走 game.rng（契约 §0），`_force_dice` 用 monkeypatch
  把 game.rng 的 (1, 6) randint 替换为固定序列；序列耗尽回退真实 rng（过回合时
  其他随机消费不依赖其值）。
- 敌方默认 VS_TEAM（无运势能力的填充队伍），避免镜像队伍里敌方山兔/座敷的
  判定消费强制骰点序列。

注意：用例依赖引擎侧运势管线与新 op（契约 §3.5），引擎落地前预期失败。
"""
from __future__ import annotations

import pytest

from core.engine import IllegalAction
from core.model import CardInstance, GameConfig, Ref
from core.setup import new_game
from tests import factories as F
from tests.factories import give, move, pass_turns, play

IDX = 0

# 无运势能力的填充队伍（敌方默认）：大天狗/白狼/兵俑/妖刀姬
VS_TEAM = [100104, 100101, 100102, 100123]


def _force_dice(monkeypatch, g, values):
    """把 game.rng 的 1d6 替换为固定骰点序列；耗尽后回退真实 rng。"""
    real = g.rng
    pending = list(values)

    class _Rng:
        def __getattr__(self, name):
            return getattr(real, name)

        def randint(self, a, b):
            if (a, b) == (1, 6) and pending:
                return pending.pop(0)
            return real.randint(a, b)

    monkeypatch.setattr(g, "rng", _Rng())


def _game(gdb, team, enemy=VS_TEAM, levels=None, seed=1):
    """非镜像真实库对局 + 常用状态（同 test_data._game 的 battle_setup）。"""
    g = new_game(gdb, ("A", list(team), F.deck_of(*team)),
                 ("B", list(enemy), F.deck_of(*enemy)),
                 seed=seed, first=0, shuffle_team=False, mulligan=False,
                 config=GameConfig(auto_skip_upgrade=True))
    pa, pb = F.battle_setup(g, levels)
    return g, pa, pb


def _enemy_total(pb) -> int:
    return pb.health + sum(max(s.health, 0) for s in pb.shikigami)


# ==========================================================================
# 青蛙瓷器（100113）
# ==========================================================================

QWQC = 100113
CHUQIAN = 10011301      # 出千
LINGSHANG = 10011302    # 岭上开花
JIULIAN = 10011303      # 九莲宝灯
LIZHI = 10011304        # 立直
MENQIAN = 10011306      # 门前清
TOUZI_ZHADAN = 10011305  # 骰子炸弹
ZHUANYUN = 10011307     # 转运
QWQC_AWAKEN = 10011308  # 觉醒·青蛙瓷器

QWQC_TEAM = [100113, 100101, 100102, 100123]


def test_luck_roll_success_then_steps(gdb, monkeypatch):
    """出千（步骤级 luck_roll）：骰点 >= 4 判定成功——将一张'出千'置入手牌；
    骰子历史记最终有效骰点。"""
    g, pa, pb = _game(gdb, QWQC_TEAM)
    _force_dice(monkeypatch, g, [4])
    before = sum(1 for c in pa.hand if c.id == CHUQIAN)
    play(g, 0, CHUQIAN)
    assert sum(1 for c in pa.hand if c.id == CHUQIAN) == before + 1  # 生成 1（give+打出抵消）
    assert pa.ext["dice_history"] == [4]
    # 结算明细：运势判定可见（骰点/门槛/结果）
    assert any("【运势】" in l and "掷出 4 点" in l and "成功" in l
               for l in g.state.settle_log)


def test_luck_roll_failure_no_steps(gdb, monkeypatch):
    """出千：骰点 < 4 判定失败——无生成、无失败效果（失败无效果，规则要点）。"""
    g, pa, pb = _game(gdb, QWQC_TEAM)
    _force_dice(monkeypatch, g, [3])
    before = sum(1 for c in pa.hand if c.id == CHUQIAN)
    play(g, 0, CHUQIAN)
    assert sum(1 for c in pa.hand if c.id == CHUQIAN) == before  # 无生成（开局手牌可能含出千）


def test_luck_success_aura_power_same_turn(gdb, monkeypatch):
    """青蛙瓷器光环（stat_aura luck_success_power）：判定成功过的回合 +2 力量，
    不叠加；跨回合消失（luck_success_turn 记账）。"""
    g, pa, pb = _game(gdb, QWQC_TEAM)
    s = pa.shikigami[IDX]
    base = s.eff_power
    _force_dice(monkeypatch, g, [6, 5])
    g.state.timeline.clear()
    play(g, 0, CHUQIAN)                        # 成功 1 次
    assert pa.ext["luck_success_turn"] == g.state.turn
    assert s.eff_power == base + 2
    visual = [entry for entry in g.state.timeline if entry.get("k") == "v"]
    kinds = [entry["v"] for entry in visual]
    aura_stat = next((entry for entry in visual
                      if entry["v"] == "stat" and entry.get("s") == IDX
                      and entry["r"]["power"] == base + 2), None)
    assert aura_stat is not None
    assert kinds.index("luck_result") < visual.index(aura_stat) \
        < kinds.index("move") < kinds.index("damage")
    second_start = len(g.state.timeline)
    play(g, 0, CHUQIAN)                        # 同回合再成功：不叠加
    assert s.eff_power == base + 2
    second_visual = [entry for entry in g.state.timeline[second_start:]
                     if entry.get("k") == "v"]
    second_result = max(i for i, entry in enumerate(second_visual)
                        if entry["v"] == "luck_result")
    assert [entry for entry in second_visual[second_result + 1:]
            if entry["v"] == "stat" and entry.get("p") == 0
            and entry.get("s") == IDX] == []
    pass_turns(g, 2)                           # 下个己方回合：光环消失
    assert s.eff_power == base


def test_luck_success_trigger_buff(gdb, monkeypatch):
    """岭上开花（on_luck_success 延时挂点）：判定者=己方的判定成功后青蛙瓷器 +1 力量。"""
    g, pa, pb = _game(gdb, QWQC_TEAM)
    s = pa.shikigami[IDX]
    play(g, 0, LINGSHANG)                      # 形态 2/7
    _force_dice(monkeypatch, g, [4])
    play(g, 0, CHUQIAN)
    assert s.temp_power == 1


def test_luck_distinct_form_stats(gdb):
    """九莲宝灯（amount dice_distinct）：进场时按本局骰子历史去重数字种数 +N/+N
    （一次性 buff 叠加在基础 3/3 上；重复骰点不重复计）。"""
    g, pa, pb = _game(gdb, QWQC_TEAM)
    pa.ext["dice_history"] = [1, 1, 3, 6, 6, 6]  # 去重 3 种（1/3/6）
    play(g, 0, JIULIAN)                          # 形态 3/3 + 3/+3
    s = pa.shikigami[IDX]
    assert s.form is not None and s.form.id == JIULIAN
    assert s.eff_power == 6
    assert (s.health, s.max_health) == (6, 6)


def test_force_x1_if_form_guarantees_success(gdb, monkeypatch):
    """立直（force_x1_if）：青蛙瓷器有形态时阈值视为 1——骰点 1（照投照计）也成功。"""
    g, pa, pb = _game(gdb, QWQC_TEAM)
    s = pa.shikigami[IDX]
    play(g, 0, LINGSHANG)                      # 先结附形态
    _force_dice(monkeypatch, g, [1])
    play(g, 0, LIZHI)                          # 战斗 +0/+0
    assert pa.ext["dice_history"][-1] == 1     # 骰子照投照计
    assert any(e.get("kind") == "combat_damage" for e in s.immunities)


def test_luck_block_gates_form_ability(gdb, monkeypatch):
    """门前清（EffectBlock.luck 触发式门控）：被攻击时运势4 成功获得 2 护甲，失败不得。"""
    g, pa, pb = _game(gdb, QWQC_TEAM, levels={IDX: 2})
    play(g, 0, MENQIAN)                        # 形态 2/9
    s = pa.shikigami[IDX]
    move(g, 0, IDX)                            # 青蛙瓷器驻战斗区
    pass_turns(g, 1)                           # B 回合
    _force_dice(monkeypatch, g, [4])
    g.apply({"op": "assault", "index": 1})     # B 白狼（3 攻）出击
    assert s.shield == 0 and s.health == 8     # 2 护甲挡下部分攻击，扣 1
    g2, pa2, pb2 = _game(gdb, QWQC_TEAM, levels={IDX: 2})
    play(g2, 0, MENQIAN)
    s2 = pa2.shikigami[IDX]
    move(g2, 0, IDX)
    pass_turns(g2, 1)
    _force_dice(monkeypatch, g2, [1])
    g2.apply({"op": "assault", "index": 1})
    assert s2.shield == 0 and s2.health == 6   # 失败：无护甲，吃满攻击 3


def test_assault_trigger_excludes_battle_card(gdb, monkeypatch):
    """门前清 20200423 的“出击时”不含战斗牌发起战斗；被攻击时分支不受影响。"""
    g, pa, _pb = _game(gdb, QWQC_TEAM, levels={IDX: 2})
    play(g, 0, MENQIAN)
    _force_dice(monkeypatch, g, [1])
    play(g, 0, LIZHI)                          # 仅立直自身运势，不触发门前清
    assert pa.ext["dice_history"] == [1]
    assert pa.shikigami[IDX].shield == 0

    g2, pa2, _pb2 = _game(gdb, QWQC_TEAM, levels={IDX: 2})
    play(g2, 0, MENQIAN)
    _force_dice(monkeypatch, g2, [4])
    g2.apply({"op": "assault", "index": IDX})
    assert pa2.ext["dice_history"] == [4]
    assert pa2.shikigami[IDX].shield == 2


def test_luck_dice_ctx_amount(gdb, monkeypatch):
    """骰子炸弹（amount_ctx: luck_dice）：运势1 必定成功，造成等同于骰子点数的伤害。"""
    g, pa, pb = _game(gdb, QWQC_TEAM, levels={IDX: 2})
    move(g, 1, 1)                              # B 白狼（3/4）入战斗区
    _force_dice(monkeypatch, g, [3])
    play(g, 0, TOUZI_ZHADAN, target=Ref(player=1, shikigami=1))
    assert pb.shikigami[1].health == 1         # 4 - 3（骰点）
    assert pa.ext["dice_history"] == [3]


def test_battle_end_reuse_chain_doubled(gdb, monkeypatch):
    """转运（全卡盘点(6) 裁决链）：挂点=该战斗的"战斗后"（on_battle_end +
    scope=battle）；外层手牌>=2 才判定运势；每次生效各自判定手牌>=2 → 随机弃 2 +
    延时生成凭空新'转运'使用事件（不继承已展示/灵咒）；延时复用深度优先——
    复用 1 的整条递归链先于复用 2；觉醒青蛙瓷器翻倍时两次生效分别判定手牌。"""
    g, pa, pb = _game(gdb, QWQC_TEAM, levels={IDX: 3})
    play(g, 0, QWQC_AWAKEN)                     # 觉醒青蛙瓷器（成功效果翻倍）
    pa.hand.clear()                             # 清空初始手牌（避开手牌上限与计数干扰）
    for _ in range(5):
        give(g, 0, CHUQIAN)                     # 填充手牌：转运 + 5 = 6 张
    _force_dice(monkeypatch, g, [6, 6])
    g.history.clear()
    play(g, 0, ZHUANYUN)                        # 战斗牌：青蛙瓷器发起战斗
    # 战斗后手牌 5 ≥2 → 判定成功并翻倍：生效1 延时复用1 + 弃2（余3）；
    # 生效2 弃前 3 ≥2 → 延时复用2 + 弃2（余1）；深度优先：复用1 战斗后手牌 1 <2
    # 不触发，复用2 同 → 共 3 次战斗
    assert pa.ext["dice_history"] == [6]        # 翻倍不重新掷骰：全程仅 1 次判定
    assert len(pa.hand) == 1                    # 两次生效各弃 2
    assert g.history.count("on_battle_end") == 3  # 本体 + 复用1 + 复用2
    assert sum(1 for c in pa.graveyard if c.id == ZHUANYUN) == 3  # 凭空新实例用后入墓


def test_battle_end_reuse_chain_hand_gate(gdb, monkeypatch):
    """转运（未觉醒）：每次生效弃 2 + 延时复用，递归直至手牌不足；战斗后手牌<2
    不判定运势（不弃牌、不复用）。"""
    g, pa, pb = _game(gdb, QWQC_TEAM, levels={IDX: 3})
    pa.hand.clear()                             # 清空初始手牌（避开手牌上限与计数干扰）
    for _ in range(6):
        give(g, 0, CHUQIAN)                     # 转运 + 6 = 7 张
    _force_dice(monkeypatch, g, [6, 6, 6])
    g.history.clear()
    play(g, 0, ZHUANYUN)
    # 战斗后手牌 6 → 成功：弃2（余4）+复用1；复用1 后 4≥2 → 弃2（余2）+复用2；
    # 复用2 后 2≥2 → 弃2（余0）+复用3；复用3 后 0<2 → 不判定
    assert pa.ext["dice_history"] == [6, 6, 6]
    assert len(pa.hand) == 0
    assert g.history.count("on_battle_end") == 4  # 本体 + 复用1~3
    # 战斗后手牌不足 2：不判定、不弃牌、不复用
    g2, pa2, pb2 = _game(gdb, QWQC_TEAM, levels={IDX: 3})
    _force_dice(monkeypatch, g2, [6])
    pa2.hand.clear()                            # 手牌仅转运 → 打出后 0 张
    g2.history.clear()
    play(g2, 0, ZHUANYUN)
    assert not pa2.ext.get("dice_history")
    assert g2.history.count("on_battle_end") == 1


# ==========================================================================
# 山兔（100117）
# ==========================================================================

ST = 100117
SHUIHAI = 10011701      # 谁还不听话
SONGZHUFU = 10011702    # 送祝福
KUILAI = 10011703       # 快来保护我
ST_AWAKEN = 10011704    # 觉醒·山兔
XIEXUE = 10011705       # 戏谑套索
LAIDA = 10011706        # 来打我呀
MENGJI = 10011707       # 萌即正义
ZBSWY = 10011708        # 这把算我赢
FUXING = 10011721       # 福星高照（协战）
XINGYUN = 10011751      # 幸运兔兔
ZHIREN = 10011799       # 纸人
XIAOZHIREN = 10011798   # 小纸人

ST_TEAM = [100117, 100129, 100102, 100123]   # 座敷童子同队（幸运兔兔羁绊）


def test_countdown_power_boost_atomic_revive_visual(gdb, monkeypatch):
    """山兔基础能力（countdown_power_boost 原子语义）：运势6 成功——其他己方式神
    倒计时 -1 并 +1 力量；气绝者只减复活倒计时，被本次 -1 归零复活者不追加力量。"""
    g, pa, pb = _game(gdb, ST_TEAM)
    zuofu = pa.shikigami[1]
    zuofu.level = 1
    zuofu.countdown = 2                        # 手动注入倒计时数值（仅测 -1）
    dead = pa.shikigami[2]
    dead.level = 1
    g.deal_to_shikigami(Ref(player=0, shikigami=2), 99, None)
    g._drain_queue()
    dead.revive_countdown = 2                  # A 回合开始自然 -1 余 1，由山兔本次 -1 归零
    _force_dice(monkeypatch, g, [6])
    zuofu_power = zuofu.eff_power
    g.state.timeline.clear()
    pass_turns(g, 2)                           # A 下回合开始：运势6 成功
    assert zuofu.countdown == 1                # 2 - 1
    assert zuofu.eff_power == zuofu_power + 1  # 存活者 +1 力量
    assert not dead.defeated                   # 被本次 -1 归零复活
    assert dead.temp_power == 0 and dead.perm_power == 0  # 归零复活者不追加力量
    visual = [entry for entry in g.state.timeline
              if entry.get("v") in ("countdown", "revive")
              and entry.get("p") == 0 and entry.get("s") == 2]
    assert [entry["v"] for entry in visual] == ["countdown", "countdown", "revive"]
    assert [entry["r"]["revive_countdown"] for entry in visual] == [1, 0, 0]
    assert [entry["r"]["revive_pending"] for entry in visual] == [False, True, False]
    assert visual[1]["r"]["defeated"] is True
    assert visual[2]["r"]["defeated"] is False


def test_awaken_double_independent_luck(gdb, monkeypatch):
    """觉醒·山兔：己方回合开始两次独立 [运势6] 判定（两个独立 block）——各成各败。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 2})
    s = pa.shikigami[IDX]
    play(g, 0, ST_AWAKEN)
    assert s.awakened == ST_AWAKEN
    assert s.perm_power == 1 and s.perm_health == 1
    observer = pa.shikigami[2]                 # 兵俑（无能力，不干扰判定）
    observer.level = 1
    base_power = observer.eff_power
    _force_dice(monkeypatch, g, [6, 1])        # 第一次成功、第二次失败
    pass_turns(g, 2)                           # A 下回合开始
    assert observer.eff_power == base_power + 2  # 仅第一次 +2
    assert len(pa.ext["dice_history"]) >= 2    # 两次独立判定各记一骰


def test_luck_success_insert_effects_precede_next_independent_roll(gdb, monkeypatch):
    """觉醒山兔两次独立判定之间：妖狐伤害插入结算，青蛙光环实时刷新。"""
    team = [100117, 100130, 100113, 100102]
    g, pa, pb = _game(gdb, team, levels={0: 2, 1: 3, 2: 1})
    play(g, 0, YH_AWAKEN)
    play(g, 0, ST_AWAKEN)
    _force_dice(monkeypatch, g, [6, 1])
    g.state.timeline.clear()
    pass_turns(g, 2)
    visuals = [entry for entry in g.state.timeline if entry.get("k") == "v"]
    first_result = next(i for i, entry in enumerate(visuals)
                        if entry.get("v") == "luck_result" and entry.get("success"))
    second_roll = next(i for i, entry in enumerate(visuals)
                       if entry.get("v") == "luck_dice" and entry.get("dice") == 1)
    fox_damage = next(i for i, entry in enumerate(visuals) if entry.get("v") == "damage")
    frog_stat = next(i for i, entry in enumerate(visuals)
                     if entry.get("v") == "stat" and entry.get("p") == 0
                     and entry.get("s") == 2 and entry["r"]["power"] == 4)
    assert first_result < fox_damage < second_roll
    assert first_result < frog_stat < second_roll


def test_dice_six_ge_enhance_merges_buff(gdb):
    """送祝福 20210330 增强：一次性 +3/+3 并获[迅捷]；不足为 +1/+1，均不抽牌。"""
    g, pa, pb = _game(gdb, ST_TEAM)
    pa.ext["dice_six_count"] = 3
    s = pa.shikigami[IDX]
    hand_before = len(pa.hand)
    play(g, 0, SONGZHUFU, target=Ref(player=0, shikigami=IDX))
    assert s.temp_power == 3 and s.temp_health == 3
    assert "haste" in s.one_shot_keywords
    assert len(pa.hand) == hand_before         # give+打出抵消，无额外抽牌
    g2, pa2, pb2 = _game(gdb, ST_TEAM)
    s2 = pa2.shikigami[IDX]
    hand_before = len(pa2.hand)
    play(g2, 0, SONGZHUFU, target=Ref(player=0, shikigami=IDX))
    assert s2.temp_power == 1 and s2.temp_health == 1
    assert len(pa2.hand) == hand_before


def test_transform_enemy_combat_and_enhance(gdb):
    """戏谑套索：敌方战斗区式神变形为'纸人'；增强（三次6）改为'小纸人'
    （连续变形，transform_origin 还原到最初原式神），原文无抽牌。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 2})
    move(g, 1, 1)                              # B 白狼入战斗区
    hand_before = len(pa.hand)
    play(g, 0, XIEXUE)
    doll = pb.shikigami[1]
    assert doll.id == ZHIREN                   # 变成纸人 3/3
    assert doll.transform_origin is not None
    assert len(pa.hand) == hand_before         # give+打出抵消，无额外抽牌
    g2, pa2, pb2 = _game(gdb, ST_TEAM, levels={IDX: 2})
    pa2.ext["dice_six_count"] = 3
    move(g2, 1, 1)
    play(g2, 0, XIEXUE)
    assert pb2.shikigami[1].id == XIAOZHIREN   # 增强：小纸人 0/1


def test_untransform_on_controller_turn_end(gdb):
    """纸人（kind=transform 变形物）：控制者己方回合结束时变回原式神。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 2})
    move(g, 1, 1)                              # B 白狼入战斗区
    play(g, 0, XIEXUE)
    assert pb.shikigami[1].id == ZHIREN
    pass_turns(g, 2)                           # B 回合结束批次：解除变形
    assert pb.shikigami[1].id == 100101        # 还原为白狼
    assert pb.shikigami[1].in_play


def test_dice_force_six_aura(gdb):
    """萌即正义（set_dice_modifier mode=six）：结附期间投骰子总是 6
    （牌手 ext dice_force_six）；形态被替换离场后解除。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 3})
    play(g, 0, MENGJI)                         # 形态 6/6
    assert pa.ext.get("dice_force_six")
    pass_turns(g, 2)                           # A 下回合开始：山兔判定必 6
    assert pa.ext["dice_history"][-1] == 6
    assert pa.ext["dice_six_count"] >= 1
    pa.orb = 9
    play(g, 0, KUILAI)                         # 替换形态：必6 光环离场解除
    assert not pa.ext.get("dice_force_six")


def test_forced_six_does_not_make_win_card_free(gdb):
    """萌即正义只强制骰点，不把两张这把算我赢的常规费用变为 0。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 3})
    play(g, 0, MENGJI)
    cards = [give(g, 0, ZBSWY), give(g, 0, ZBSWY)]
    options = [g.usage_options(0, card) for card in cards]
    assert [[option["cost"] for option in card_options if option["id"] is None]
            for card_options in options] == [[1], [1]]


def test_alt_win_game_after_ten_six(gdb, monkeypatch):
    """这把算我赢增强（十次 6）：变为"获得本局游戏胜利"
    （alt_effects + win_game，吾即正义先例）。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 3})
    pa.ext["dice_six_count"] = 9
    _force_dice(monkeypatch, g, [6])
    pass_turns(g, 2)                           # A 下回合开始：山兔基础能力投出第 10 个 6
    assert pa.ext["dice_six_count"] >= 10
    assert pa.card_mods[ZBSWY].get("transformed")
    pa.orb = 9
    play(g, 0, ZBSWY)
    assert g.state.winner == 0                 # win_game：控制者胜


def test_cost_delta_player_next_turn(gdb):
    """幸运兔兔增强（三次6，cost_delta_player scope=next_turn）：敌方下回合从手牌
    使用的卡牌鬼火消耗 +1；回合内首张[瞬发]仍免费；修正随回合号过期。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={IDX: 3})
    pa.ext["dice_six_count"] = 3
    play(g, 0, XINGYUN)                        # token 直接 give 打出（瞬发免费）
    pass_turns(g, 1)                           # B 回合
    pb.orb = 9
    play(g, 1, 10010101)                       # B 起弓[瞬发]：回合内首张瞬发仍 0 费
    assert pb.orb == 9
    play(g, 1, 10010402)                       # B 风神一扇（1 火 → 修正后 2 火；无鬼火增减效果）
    assert pb.orb == 7
    pass_turns(g, 2)                           # 再回到 B 回合：修正已随回合号过期
    pb.orb = 9
    pb.shikigami[0].level = 2                  # 暴风之主 2 级要求
    play(g, 1, 10010404)                       # B 暴风之主（无瞬发的 1 火牌）
    assert pb.orb == 8


# ==========================================================================
# 座敷童子（100129）
# ==========================================================================

ZFTZ = 100129
JINYUN = 10012901       # 金运大吉
WUGU = 10012902         # 五谷丰壤
FUSHOU = 10012903       # 福寿双全
JIANEI = 10012906       # 家内安全
FUYUN = 10012905        # 福运昌隆
ZFTZ_AWAKEN = 10012908  # 觉醒·座敷童子
HEQI = 10012907         # 和气满满
FUMAN = 10012904        # 福满乾坤
HONGYUN = 10012951      # 鸿运当头

ZFTZ_TEAM = [100129, 100117, 100102, 100123]  # 山兔同队（鸿运当头羁绊）


def test_luck_reroll_on_dice_one(gdb, monkeypatch):
    """座敷童子基础能力（on_luck_judge 即时挂点 + luck_reroll）：判定者=己方投出 1
    时重投一次；骰子历史只记最终有效骰点。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 2})
    _force_dice(monkeypatch, g, [1, 5])        # 首投 1 → 重投 5
    play(g, 0, FUYUN)                          # 福运昌隆：抽 1；运势4 → +2 鬼火
    assert pa.ext["dice_history"] == [5]       # 被重投覆盖的首投不计入
    assert pa.orb == 4                         # 判定成功：获得 2 鬼火，统一封顶 4
    visuals = [entry for entry in g.state.timeline
               if entry.get("k") == "v" and entry.get("v", "").startswith("luck_")]
    assert [(entry["v"], entry.get("dice")) for entry in visuals] == [
        ("luck_dice", 1), ("luck_reroll", 5),
        ("luck_dice", 5), ("luck_result", 5),
    ]
    assert visuals[1]["previous_dice"] == 1
    assert g.state.log.count("运势重置（原骰点 1）") == 1
    assert sum("运势重置" in entry.get("m", "") for entry in g.state.timeline) == 1
    assert not any("新骰点" in message for message in g.state.log)


def test_luck_reroll_same_value_emits_second_dice(gdb, monkeypatch):
    """重投后点数不变仍依次呈现重投标记、第二骰与最终结果。"""
    g, pa, _pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 2})
    _force_dice(monkeypatch, g, [1, 1])
    play(g, 0, FUYUN)
    visuals = [entry for entry in g.state.timeline
               if entry.get("k") == "v" and entry.get("v", "").startswith("luck_")]
    assert [(entry["v"], entry.get("dice")) for entry in visuals] == [
        ("luck_dice", 1), ("luck_reroll", 1),
        ("luck_dice", 1), ("luck_result", 1),
    ]


def test_awaken_reroll_on_would_fail(gdb, monkeypatch):
    """觉醒·座敷童子：判定将失败时重投一次（不限于骰点 1）。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 3})
    s = pa.shikigami[IDX]
    play(g, 0, ZFTZ_AWAKEN)
    assert s.awakened == ZFTZ_AWAKEN
    assert s.perm_power == 1 and s.perm_health == 3
    _force_dice(monkeypatch, g, [2, 6])        # 运势4 首投 2（将失败）→ 重投 6
    play(g, 0, FUYUN)
    assert pa.ext["dice_history"][-1] == 6
    assert pa.orb == 4                         # 觉醒/福运付费后 +2，统一封顶 4


def test_judge_both_each_draw(gdb, monkeypatch):
    """金运大吉（luck_roll judge=both）：己方回合开始时双方牌手各做运势4 判定，
    判定者各自抽 1；单边失败则该方不抽（当前回合玩家先）。20191212 版去掉进场触发。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM)
    play(g, 0, JINYUN)                         # 形态 3/6 进场（不触发判定）
    _force_dice(monkeypatch, g, [4, 4])
    ha, hb = len(pa.hand), len(pb.hand)
    pass_turns(g, 2)                           # B 回合开始补抽 → A 回合开始：补抽+双方判定
    assert len(pa.hand) == ha + 2              # 回合开始补抽 1 + 判定成功抽 1
    assert len(pb.hand) == hb + 2              # B 回合补抽 1 + 判定成功抽 1
    luck_visuals = [entry for entry in g.state.timeline
                    if entry.get("k") == "v" and entry.get("v", "").startswith("luck_")]
    assert [(entry["v"], entry["p"], entry["s"]) for entry in luck_visuals] == [
        ("luck_dice", 0, None), ("luck_dice", 1, None),
        ("luck_result", 0, None), ("luck_result", 1, None),
    ]
    assert luck_visuals[0]["g"] == luck_visuals[1]["g"] is not None
    g2, pa2, pb2 = _game(gdb, ZFTZ_TEAM)
    play(g2, 0, JINYUN)
    _force_dice(monkeypatch, g2, [4, 2])       # 当前回合玩家先：A 成功、B 失败
    ha2, hb2 = len(pa2.hand), len(pb2.hand)
    pass_turns(g2, 2)
    assert len(pa2.hand) == ha2 + 2
    assert len(pb2.hand) == hb2 + 1            # 单边失败不抽：仅 B 回合补抽 1
    assert pa2.ext["dice_history"] == [4] and pb2.ext["dice_history"] == [2]


def test_luck_reroll_visual_precedes_next_original_roll(gdb, monkeypatch):
    """同批双方判定中，一方的重投与第二骰连续呈现，再记录另一方的原始骰动画。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM)
    play(g, 0, JINYUN)
    _force_dice(monkeypatch, g, [1, 4, 5])
    g.state.timeline.clear()
    pass_turns(g, 2)
    visuals = [entry for entry in g.state.timeline
               if entry.get("k") == "v" and entry.get("v", "").startswith("luck_")]
    assert [(entry["v"], entry["p"], entry.get("dice")) for entry in visuals] == [
        ("luck_dice", 0, 1), ("luck_reroll", 0, 5), ("luck_dice", 0, 5),
        ("luck_dice", 1, 4), ("luck_result", 0, 5), ("luck_result", 1, 4),
    ]


@pytest.mark.parametrize("zuofu_awakened", [False, True], ids=["base", "awakened"])
def test_reroll_does_not_drain_unrelated_turn_start_triggers(
        gdb, monkeypatch, zuofu_awakened):
    """基础/觉醒座敷重投都不得提前结算另一批山兔回合开始能力。"""
    g, pa, pb = _game(gdb, ST_TEAM, levels={0: 2, 1: 3 if zuofu_awakened else 1})
    F.set_level(g, 0, 1, 3 if zuofu_awakened else 1)
    play(g, 0, JINYUN)
    play(g, 0, ST_AWAKEN)
    if zuofu_awakened:
        play(g, 0, ZFTZ_AWAKEN)
    _force_dice(monkeypatch, g, [1, 4, 5, 6, 1])
    g.state.timeline.clear()
    pass_turns(g, 2)
    visuals = [entry for entry in g.state.timeline
               if entry.get("k") == "v" and entry.get("v", "").startswith("luck_")]
    assert [(entry["v"], entry["p"], entry["s"], entry.get("dice"))
            for entry in visuals[:6]] == [
        ("luck_dice", 0, None, 1), ("luck_reroll", 0, None, 5),
        ("luck_dice", 0, None, 5), ("luck_dice", 1, None, 4),
        ("luck_result", 0, None, 5), ("luck_result", 1, None, 4),
    ]
    assert visuals[6]["v"] == "luck_dice" and visuals[6]["s"] == 0


def test_stat_snapshot_records_form_id():
    """数值动画快照固定形态身份，不能由后续结算的实时形态改写。"""
    form = F.card(10010101, card_type="form", form_power=2, form_health=5)
    db = F.db_of([F.shiki()], [form])
    g = new_game(db, ("A", [100101], []), ("B", [100101], []),
                 check_deck=False, mulligan=False, shuffle_team=False)
    shiki = g.state.players[0].shikigami[0]
    shiki.form = CardInstance(uid=999, id=form.id)
    assert g._stat_event(Ref(player=0, shikigami=0))["r"]["form"] == form.id
    shiki.form = None
    assert g._stat_event(Ref(player=0, shikigami=0))["r"]["form"] is None


def test_luck_fail_branch_stuns_attacker(gdb, monkeypatch):
    """家内安全（luck {x:4, on:fail}）：式神攻击后判定失败则攻击者被[眩晕]（stun）。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 2})
    play(g, 0, JIANEI)                         # 形态 3/7
    pass_turns(g, 1)                           # B 回合
    _force_dice(monkeypatch, g, [1, 2])        # 首投 1 → 座敷基础能力重投 2（仍失败）
    g.apply({"op": "assault", "index": 0})     # B 大天狗出击
    assert pb.shikigami[0].stuns               # 普通眩晕条目
    result = next(entry for entry in reversed(g.state.timeline)
                  if entry.get("v") == "luck_result")
    assert result["on_fail"] is True and result["success"] is False


def test_luck_fail_branch_power_debuff(gdb, monkeypatch):
    """和气满满（luck on:fail + buff_power scope=battle 逐目标 {power_of: target}，
    全卡盘点(12)）：式神攻击时判定失败——攻击者一次性减少等同此时力量的力量
    （一次性减益），直到本次战斗后（终止点核销）。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 3})
    play(g, 0, HEQI)                           # 形态 0/7
    move(g, 0, IDX)                            # A 座敷驻战斗区
    pass_turns(g, 1)                           # B 回合
    _force_dice(monkeypatch, g, [2])           # 运势4 失败
    g.apply({"op": "assault", "index": 1})     # B 白狼（3 攻）出击
    assert pa.shikigami[IDX].health == 7       # 攻击力量 3-3=0：无战斗伤害
    assert pb.shikigami[1].temp_power == 0     # 减益随本次战斗结束核销
    pass_turns(g, 2)                           # 回到 B 下回合再出击：力量已恢复
    move(g, 0, IDX)                            # 座敷重新驻战斗区（否则打在牌手脸上）
    _force_dice(monkeypatch, g, [6])           # 运势4 成功：不减
    g.apply({"op": "assault", "index": 1})
    assert pa.shikigami[IDX].health == 4       # 正常 3 伤


def test_form_enter_leave_orb_any_reason(gdb):
    """福寿双全（全卡盘点(11)）：进场双方各 +1 鬼火；离场再各 +1——触发条件类似
    觉醒·一目连（任意原因消灭均触发：替换与气绝消灭同）；[增强]只在使用时检查
    形态（无形态时不瞬发不抽牌）。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM)
    pa.orb = 4
    pb.orb = 0
    hand0 = len(pa.hand)
    play(g, 0, FUSHOU)                         # 无形态使用：1 火（无瞬发），不抽牌
    assert pa.orb == 4 and pb.orb == 1         # 进场（延时）双方 +1，统一封顶 4
    assert len(pa.hand) == hand0               # 打出前无形态 → 不抽
    play(g, 0, JINYUN)                         # 有形态使用：替换，离场双方再 +1
    assert pa.orb == 4 and pb.orb == 2
    # 气绝消灭同样触发离场鬼火（触发条件类似觉醒·一目连）
    g, pa, pb = _game(gdb, ZFTZ_TEAM)
    play(g, 0, FUSHOU)
    pa.orb, pb.orb = 3, 3
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 99, None)
    g._drain_queue()
    assert pa.shikigami[IDX].defeated and pa.shikigami[IDX].form is None
    assert pa.orb == 4 and pb.orb == 4         # 气绝消灭离场：双方各 +1，统一封顶 4


def test_play_condition_luck_total_gate(gdb):
    """福满乾坤[增强]（20191212 版：等级 1、无 play_condition，各 step 以
    luck_success_total_ge:15 门控）：条件不满足时可使用但无效果；满足（双方合计
    15 次）后依次双方生命变 30、抽手牌至 10 张、各 +3 鬼火。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 1})
    pa.health = 10
    play(g, 0, FUMAN)                          # 合计 0 次：可用但全部步骤跳过
    assert pa.health == 10 and pb.health == 30
    pa.ext["luck_success_game"] = 8
    pb.ext["luck_success_game"] = 6            # 合计 14 次：仍不够
    play(g, 0, FUMAN)
    assert pa.health == 10 and pb.health == 30
    pb.ext["luck_success_game"] = 7            # 合计 15 → 生效
    pb.orb = 0
    play(g, 0, FUMAN)
    assert pa.health == 30 and pb.health == 30
    assert len(pa.hand) == 10 and len(pb.hand) == 10
    assert pa.orb == 4                         # 三次付费后 +3，统一封顶 4
    assert pb.orb == 3


def test_bond_search_deck_by_card_id(gdb):
    """鸿运当头[羁绊]：山兔在场未气绝时从牌库检索'这把算我赢'置手
    （search_deck card_id 精确过滤）。"""
    g, pa, pb = _game(gdb, ZFTZ_TEAM, levels={IDX: 3})
    pa.shikigami[1].level = 1                  # 山兔在场未气绝
    inst = CardInstance(uid=g.state.next_uid, id=ZBSWY)  # 注入牌库供检索
    g.state.next_uid += 1
    pa.deck.append(inst)
    play(g, 0, HONGYUN)                        # token 直接 give 打出
    assert any(c.id == ZBSWY for c in pa.hand)


# ==========================================================================
# 妖狐（100130）
# ==========================================================================

YH = 100130
FENGREN = 10013001      # 风刃
JUQI = 10013002         # 聚气
AIYI = 10013008         # 爱意绵绵
MINGYUN = 10013003      # 命运之人
WUJI = 10013004         # 无羁风弹
DIEFENG = 10013005      # 叠风斩
KUANGFENG = 10013006    # 狂风刃卷
YH_AWAKEN = 10013007    # 觉醒·妖狐

YH_TEAM = [100130, 100101, 100102, 100123]


def test_spell_play_luck_random_damage(gdb, monkeypatch):
    """妖狐基础能力：妖狐使用法术牌时运势4——成功随机对一敌方角色打 2；
    伤害计数 yaohu_damage_count 每次伤害事件 +1。"""
    g, pa, pb = _game(gdb, YH_TEAM)
    _force_dice(monkeypatch, g, [4])
    before = _enemy_total(pb)
    play(g, 0, FENGREN, target=Ref(player=1, shikigami=1))
    assert before - _enemy_total(pb) == 4      # 风刃 2 + 能力 2
    assert pa.ext["yaohu_damage_count"] == 2   # 两次伤害事件（来源=妖狐）


def test_bump_ext_perm_bonus_via_shikigami_ext(gdb, monkeypatch):
    """聚气（bump_ext yaohu_dmg_bonus，式神 ext 通道）：基础能力伤害永久 +1，
    跨气绝保留、可累计。"""
    g, pa, pb = _game(gdb, YH_TEAM)
    s = pa.shikigami[IDX]
    play(g, 0, JUQI)                           # 瞬发：+1 并抽 1
    assert s.ext["yaohu_dmg_bonus"] == 1
    _force_dice(monkeypatch, g, [4])
    before = _enemy_total(pb)
    play(g, 0, FENGREN, target=Ref(player=1, shikigami=1))
    assert before - _enemy_total(pb) == 5      # 风刃 2 + 能力 (2+1)


def test_repeat_random_damage_stop_on_defeat(gdb, monkeypatch):
    """无羁风弹（repeat_random_damage）：双方其他未气绝式神逐次随机打 2（插入结算），
    任一式神气绝即停；无人气绝打满 10 次（合计 20 伤、池不含施放者妖狐自身，
    敌方妖狐不豁免——维护者修正）。"""
    g, pa, pb = _game(gdb, YH_TEAM, levels={IDX: 2})
    for p in (pa, pb):
        for s in p.shikigami:
            s.level = max(s.level, 1)
            s.base_health = s.health = 50      # 撑住保证打满 10 次
    _force_dice(monkeypatch, g, [1])           # 妖狐基础能力判定失败（不干扰计数）
    yaohu_hp = pa.shikigami[IDX].health
    total_before = sum(s.health for p in (pa, pb) for s in p.shikigami)
    play(g, 0, WUJI)
    total_after = sum(max(s.health, 0) for p in (pa, pb) for s in p.shikigami)
    assert total_before - total_after == 20    # 10 次 × 2
    assert pa.shikigami[IDX].health == yaohu_hp


def test_repeat_random_damage_exempts_only_caster(gdb, monkeypatch):
    """无羁风弹目标池仅豁免使用此牌的妖狐自身——敌方妖狐在池可被选中（维护者修正）。"""
    g, pa, pb = _game(gdb, YH_TEAM, levels={IDX: 2})   # 镜像队：敌方也有妖狐
    for p in (pa, pb):
        for s in p.shikigami:
            s.base_health = s.health = 50
    _force_dice(monkeypatch, g, [1])
    pools = []
    real_choice = g.rng.choice
    monkeypatch.setattr(g.rng, "choice",
                        lambda seq: (pools.append(list(seq)), real_choice(seq))[1])
    play(g, 0, WUJI)
    assert pools
    caster = Ref(player=0, shikigami=IDX)
    enemy_yaohu = Ref(player=1, shikigami=IDX)
    assert all(caster not in pool for pool in pools)        # 施放者始终豁免
    assert any(enemy_yaohu in pool for pool in pools)       # 敌方妖狐在池


def test_reuse_card_counts_as_second_play(gdb, monkeypatch):
    """叠风斩（reuse_card，全卡盘点(15)）：两段 2 伤是一段效果但视为两次使用——
    妖狐基础能力随两次使用各判定一次，于整牌结算完后连续两次执行。"""
    g, pa, pb = _game(gdb, YH_TEAM, levels={IDX: 2})
    hp = pb.shikigami[1].health
    _force_dice(monkeypatch, g, [4, 4])        # 两次使用各一次运势4：均成功
    before = _enemy_total(pb)
    play(g, 0, DIEFENG, target=Ref(player=1, shikigami=1))
    assert pb.shikigami[1].health <= hp - 4    # 两段 2 伤（能力随机落点可能叠加）
    assert before - _enemy_total(pb) == 8      # 两段 4 + 能力两次各 2
    assert pa.ext["yaohu_damage_count"] == 4   # 两段 + 能力两次伤害事件


@pytest.mark.parametrize("enhanced,hits", [(False, 5), (True, 10)])
def test_random_damage_repeat_base_and_enhanced_groups(gdb, monkeypatch, enhanced, hits):
    """狂风刃卷基础段 5 次；增强在整卡结算前满足条件时追加独立 5 次。"""
    g, pa, pb = _game(gdb, YH_TEAM, levels={IDX: 3})
    for shiki in pb.shikigami:
        shiki.level = 1
        shiki.base_health = shiki.health = 50
    if enhanced:
        pa.ext["yaohu_damage_count"] = 25
    _force_dice(monkeypatch, g, [1])
    before = _enemy_total(pb)
    start = len(g.history)

    play(g, 0, KUANGFENG)

    assert before - _enemy_total(pb) == hits * 2
    damage_events = sum(g.history[start:].count(name)
                        for name in ("on_damage", "on_player_damaged"))
    assert damage_events == hits
    assert pa.ext["yaohu_damage_count"] == (25 if enhanced else 0) + hits


def test_awaken_triggers_on_spell_and_luck_success(gdb, monkeypatch):
    """觉醒·妖狐：你使用法术牌或运势判定成功时随机打一敌方角色 2
    （使用法术牌分支不依赖判定结果）。"""
    g, pa, pb = _game(gdb, YH_TEAM, levels={IDX: 3})
    s = pa.shikigami[IDX]
    play(g, 0, YH_AWAKEN)
    assert s.awakened == YH_AWAKEN
    assert s.perm_power == 2 and s.perm_health == 2
    _force_dice(monkeypatch, g, [1])           # 无判定消费（觉醒两段均无运势门控）
    before = _enemy_total(pb)
    play(g, 0, FENGREN, target=Ref(player=1, shikigami=1))
    assert before - _enemy_total(pb) == 4      # 风刃 2 + 觉醒能力 2


def test_awakened_double_applies_to_form_luck_success(gdb, monkeypatch):
    """觉醒翻倍 + 岭上开花形态 + 出千成功：形态能力也翻倍，临时力量 +2。"""
    game, player, _enemy = _game(gdb, QWQC_TEAM, levels={IDX: 3})
    play(game, 0, QWQC_AWAKEN)
    play(game, 0, LINGSHANG)
    _force_dice(monkeypatch, game, [4])

    play(game, 0, CHUQIAN)

    assert player.shikigami[IDX].temp_power == 2
