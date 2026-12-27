"""破甲（负 shield）/ 治疗管线 / 吸血 / 濒死与气绝前 1 测试（A3/A4/A5）。

对应 docs/rules.md 第五章（伤害流程批次 4 破甲计算、批次 10① 吸血）、
第六章（护甲/破甲变化事件流程）、第七章（气绝前/消灭前 1）。
0 号位（100101）为测试主体式神；破甲以 shield 负值表示。
"""
import pytest

from core import targets
from core.engine import _DamageEvent
from core.model import Ref
from tests import factories as F
from tests.factories import give, move, pass_turns, play

T = F.T
SID = 100101
IDX = 0


def _game(make_game):
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0  # 清掉后手补偿护甲，便于观察数值
    return g, pa, pb


def _shield_spell(db, cid, amount, kind="shield", pool="self_player"):
    """一张改变自身（或目标池）护甲/破甲的法术。"""
    target = T(kind="self") if pool == "self" else T(kind="all", pool=pool)
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="gain_shield", amount=amount, kind=kind, target=target)])
    return cid


def _dying(g, pi=0, si=IDX):
    """通过延时气绝的伤害队列让目标进入自然濒死窗口（生命 ≤0、气绝事件未结算）。"""
    deferred = []
    g._run_damage_queue([_DamageEvent(source=None, victim=Ref(player=pi, shikigami=si),
                                      amount=99)], defer_defeats=deferred)
    return deferred


# ---------- 破甲：变化四组合与反向抵消（rules.md ch6） ----------

def test_shield_gain_loss_clamped(db, make_game):
    """获得/失去护甲：失去只能扣已有的同向值（不能减到反向、不持有则终止）。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    g._change_shield(Ref(player=0, shikigami=IDX), 3, "test")
    assert s.shield == 3
    g._change_shield(Ref(player=0, shikigami=IDX), -2, "test")
    assert s.shield == 1
    g._change_shield(Ref(player=0, shikigami=IDX), -5, "test")
    assert s.shield == 0            # 扣至 0 为止，不变负
    g._change_shield(Ref(player=0, shikigami=IDX), -1, "test")
    assert s.shield == 0            # 不持有护甲：终止结算


def test_fragile_gain_loss_clamped(db, make_game):
    """获得/失去破甲：破甲为负值；失去破甲只能扣已有的破甲。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    ref = Ref(player=0, shikigami=IDX)
    g._change_shield(ref, 3, "test", kind="fragile")
    assert s.shield == -3
    g._change_shield(ref, -1, "test", kind="fragile")
    assert s.shield == -2
    g._change_shield(ref, -5, "test", kind="fragile")
    assert s.shield == 0            # 扣至 0 为止，不变正
    g._change_shield(ref, -1, "test", kind="fragile")
    assert s.shield == 0            # 不持有破甲：终止结算


def test_gain_cancels_opposite(db, make_game):
    """获得先抵消反向值再盈余同向：3 破甲获得 5 护甲 → 2 护甲（反之亦然）。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    ref = Ref(player=0, shikigami=IDX)
    s.shield = -3
    g._change_shield(ref, 5, "test")
    assert s.shield == 2            # -3 + 5
    s.shield = 3
    g._change_shield(ref, 5, "test", kind="fragile")
    assert s.shield == -2           # 3 - 5


def test_shield_changed_event_carries_kind(db, make_game):
    """on_shield_changed payload 带 kind 区分方向（获得护甲/获得破甲属不同事件）。"""
    g, pa, pb = _game(make_game)
    events = []
    orig = g.emit

    def spy(name, **kw):
        if name == "on_shield_changed":
            events.append(kw)
        orig(name, **kw)
    g.emit = spy
    g._change_shield(Ref(player=0, shikigami=IDX), 2, "test")
    g._change_shield(Ref(player=0, shikigami=IDX), 2, "test", kind="fragile")
    assert [e["kind"] for e in events] == ["shield", "fragile"]


# ---------- 破甲：伤害流程（rules.md ch5 批次 4 / 贯通 / 穿刺 / 回合开始） ----------

def test_fragile_boosts_damage_then_zeroed(db, make_game):
    """伤害批次 4：受伤者持有破甲 → 伤害 += 破甲值，破甲归零。"""
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]              # 4 血
    b.health = 20                    # 避免气绝流程把生命归零，便于观察伤害值
    b.shield = -3
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 4, None)
    assert b.health == 13            # 4 + 3 = 7 伤害
    assert b.shield == 0             # 破甲被移除


def test_piercing_skips_fragile(db, make_game):
    """贯通修正跳过破甲计算（只吸收正护甲）：破甲不消耗、伤害不增加。"""
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    b.shield = -3
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=IDX),
                        piercing=True)
    assert b.health == 2             # 破甲不生效
    assert b.shield == -3            # 破甲保留


def test_pierce_removes_armor_only(db, make_game):
    """穿刺（造成伤害前）：只移除正护甲/屏障，不动破甲；破甲仍加成后续伤害。"""
    g, pa, pb = _game(make_game)
    src = pa.shikigami[IDX]
    src.keywords.append("pierce")
    b = pb.shikigami[0]
    b.health = 20                    # 避免气绝流程把生命归零，便于观察伤害值
    b.shield = -3
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=IDX))
    assert b.health == 15            # 2 + 3（破甲加成）
    assert b.shield == 0             # 破甲于批次 4 消耗（非穿刺移除）
    b2 = pb.shikigami[1]             # 6 血
    b2.shield = 5
    g.deal_to_shikigami(Ref(player=1, shikigami=1), 3, Ref(player=0, shikigami=IDX))
    assert b2.shield == 0            # 正护甲被穿刺移除
    assert b2.health == 3            # 全额 3 伤害


def test_turn_start_clears_both_directions(db, make_game):
    """回合开始双向清除护甲/破甲；keep_shield 仅保留正值部分。"""
    g, pa, pb = _game(make_game)
    s0, s1 = pa.shikigami[0], pa.shikigami[1]
    s0.shield = -3                   # 破甲：清除
    s1.shield = 4
    s1.keep_shield = True            # 正护甲：保留
    pa.shikigami[2].shield = -2
    pa.shikigami[2].keep_shield = True  # 破甲不受 keep_shield 保护
    pa.shield = -5
    pass_turns(g, 2)                 # A 第 2 回合开始
    assert s0.shield == 0
    assert s1.shield == 4
    assert pa.shikigami[2].shield == 0
    assert pa.shield == 0


def test_fragile_to_damage_anchor(db, make_game):
    """碧羽散华锚点（全卡盘点(9)+维护者修正）：获得破甲事件的来源是**结附了
    fragile_to_damage 形态（碧羽散华）的式神**时——变化量变为 0，改为受到等量伤害
    （伤害来源=该形态持有者）；其他来源的破甲照常获得、不转化。"""
    from core.model import CardInstance
    cid = 10010155
    db.cards[cid] = F.card(cid, shikigami=100102, card_type="form", level=1, token=True,
                           form_power=0, form_health=2, tags=["fragile_to_damage"])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    pb.shikigami[1].level = 1                            # 0 级不在场，升级后在场
    pb.shikigami[2].level = 1
    pb.shikigami[1].form = CardInstance(uid=9001, id=cid)   # B 方 1 号位结附该形态
    g._change_shield(Ref(player=0, shikigami=IDX), 3, "test", kind="fragile",
                     source=Ref(player=1, shikigami=1))
    assert s.shield == 0             # 未获得破甲
    assert s.health == 1             # 4 - 3 等量伤害
    g._change_shield(Ref(player=0, shikigami=IDX), 2, "test", kind="fragile",
                     source=Ref(player=1, shikigami=2))
    assert s.shield == -2 and s.health == 1   # 来源未结附该形态：正常获得破甲


# ---------- 治疗管线（治疗事件流程） ----------

def test_heal_capped_by_lost_health(db, make_game):
    """治疗量 = min(治疗量, 已损失生命）。"""
    cid = 10010155
    db.cards[cid] = F.card(cid, shikigami=SID, level=1, token=True,
                           steps=[F.Step(op="heal", amount=10, target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    s.health = 1                     # 已损失 3
    play(g, 0, cid)
    assert s.health == 4             # 只回 3，不超过上限


def test_heal_zero_fires_on_heal_not_after(db, make_game):
    """满血治疗（实际恢复 0）：治疗前照常发出，治疗时 on_heal 仍触发，治疗后 on_after_heal 不触发。"""
    cid = 10010155
    db.cards[cid] = F.card(cid, shikigami=SID, level=1, token=True,
                           steps=[F.Step(op="heal", amount=5, target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    play(g, 0, cid)
    assert s.health == 4
    assert "on_before_heal" in g.history
    assert "on_heal" in g.history            # 治疗时：0 量也触发
    assert "on_after_heal" not in g.history  # 治疗后：仅实际恢复 > 0
    # 结算明细：0 量治疗也明示一行（过量转化类配合可读）
    assert any("【治疗】" in l and "恢复 0 点生命" in l for l in g.state.settle_log)


def test_heal_event_order(db, make_game):
    """治疗事件顺序：on_before_heal（即时）→ on_heal → on_after_heal（均延时）。"""
    from core.events import EVENT_TIMING
    assert EVENT_TIMING["on_before_heal"] == "insert"
    assert "on_heal" not in EVENT_TIMING       # 缺省 = 延时（queue）
    assert "on_after_heal" not in EVENT_TIMING
    cid = 10010155
    db.cards[cid] = F.card(cid, shikigami=SID, level=1, token=True,
                           steps=[F.Step(op="heal", amount=2, target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    pa.shikigami[IDX].health = 1
    play(g, 0, cid)
    seq = [g.history.index(e) for e in ("on_before_heal", "on_heal", "on_after_heal")]
    assert seq == sorted(seq)


def test_defeated_and_dying_no_heal(db, make_game):
    """气绝/濒死者不受治疗（管线早退，不产生事件）。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 99, None)
    g._drain_queue()
    assert s.defeated
    n = len(g.history)
    g.heal(Ref(player=0, shikigami=IDX), 5, None)
    assert s.health == 0
    assert len(g.history) == n       # 无任何治疗事件
    # 濒死者同样不受治疗
    pa.shikigami[1].level = 1
    s2 = pa.shikigami[1]
    _dying(g, 0, 1)
    assert s2.dying and not s2.defeated
    n = len(g.history)
    g.heal(Ref(player=0, shikigami=1), 5, None)
    assert s2.health <= 0
    assert len(g.history) == n


# ---------- 吸血（rules.md ch5 批次 10①） ----------

def test_lifesteal_heals_player_after_damage(db, make_game):
    """吸血：来源式神造成伤害后（延时、优先级 1 锚点）为控制者牌手恢复等量生命。"""
    g, pa, pb = _game(make_game)
    src = pa.shikigami[IDX]          # 3 力量
    src.keywords.append("lifesteal")
    pa.health = 20
    g.apply({"op": "assault", "index": IDX})   # 直击 B 牌手 3 点
    assert pb.health == 27
    assert pa.health == 23           # 吸血恢复 3（走 heal 管线）
    assert "on_heal" in g.history
    # 效果伤害同样触发吸血
    cid = 10010156
    db.cards[cid] = F.card(cid, shikigami=SID, level=1, token=True,
                           steps=[F.Step(op="damage", amount=2,
                                         target=T(kind="all", pool="enemy_player"))])
    play(g, 0, cid)
    assert pb.health == 25
    assert pa.health == 25           # 再恢复 2


def test_lifesteal_ability_damage(db, make_game):
    """吸血传导（灵视形态 [吸血]）：能力伤害（on_card_played → damage 敌方牌手）
    经统一伤害队列结算，伤害来源式神持 lifesteal 时治疗其牌手（伤害后延时）。"""
    db.shikigami[100101].keywords = ["lifesteal"]  # 形态授予同通道（进场入永久类别）
    db.shikigami[100101].ability = F.EffectBlock(
        when="on_card_played", condition={"player": "opponent"},
        steps=[F.dmg(2, T(kind="all", pool="enemy_player"))])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pa.health = 25
    pb.orb = 9
    pass_turns(g, 1)                             # 换 B 行动
    play(g, 1, 10010201)                         # 触发 A0 能力伤害 2 → 吸血治疗 2
    assert pb.health == 28
    assert pa.health == 27


# ---------- 濒死（濒死定义）与气绝前 1 ----------

def test_dying_marked_before_defeat_event(db, make_game):
    """伤害扣减生命至 ≤0 → 先标 dying，气绝事件延时；check_defeated 清除 dying。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    deferred = _dying(g)
    assert s.dying and not s.defeated
    assert s.in_play                 # 濒死仍在场：能力照常
    for ref, source, reason in deferred:
        g.check_defeated(ref, source=source, reason=reason)
    assert s.defeated and not s.dying


def test_dying_no_damage_not_targetable_not_destroyed(db, make_game):
    """濒死者：不受伤害、不进随机/选择目标池、不能再次被消灭。"""
    g, pa, pb = _game(make_game)
    pa.shikigami[1].level = 1        # 对照组：另一名在场式神
    s = pa.shikigami[IDX]
    _dying(g)
    assert s.health <= 0
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, None)
    assert s.health <= 0 and not s.defeated          # 伤害早退
    pool = targets.pool_refs(g, "enemy_shikigami", 1)
    assert Ref(player=0, shikigami=IDX) not in pool  # 不进目标池
    assert Ref(player=0, shikigami=1) in pool        # 其他在场式神照常
    # 不能再次被消灭（destroy 早退；debug 出牌绕过目标池合法性直指濒死者）
    cid = 10010157
    db.cards[cid] = F.card(cid, shikigami=100101, level=1, token=True,
                           target=T(kind="choose", pool="enemy_shikigami"),
                           steps=[F.Step(op="destroy")])
    c = give(g, 1, cid)
    g.apply({"op": "debug_play_card", "args": {
        "player": 1, "uid": c.uid, "target": {"player": 0, "shikigami": IDX}}})
    assert not s.defeated            # 未被再次消灭


def test_dying_can_assault(db, make_game):
    """濒死者可以攻击（气绝事件延时的窗口内仍可发起战斗）。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    _dying(g)
    assert s.dying and s.in_play
    g.apply({"op": "assault", "index": IDX})  # 不报错：直击 B 牌手
    assert pb.health == 27


def test_on_before_defeat_insert(db, make_game):
    """气绝前/消灭前 1：即时时机，先于形态消灭与气绝后事件。"""
    from core.events import EVENT_TIMING
    assert EVENT_TIMING["on_before_defeat"] == "insert"
    db.shikigami[100102].ability = F.EffectBlock(
        when="on_before_defeat", condition={"victim_side": "friendly"},
        steps=[F.Step(op="draw", count=1)])
    g, pa, pb = _game(make_game)
    pa.shikigami[1].level = 1        # 能力持有者须在场
    g._register_ability_countdown(0, 1)
    n0 = len(pa.hand)
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 99, None)
    g._drain_queue()
    assert pa.shikigami[IDX].defeated
    assert len(pa.hand) == n0 + 1    # 即时时机：气绝事件结算中已插入执行
    assert g.history.index("on_before_defeat") < g.history.index("on_shikigami_defeated")


def test_on_before_defeat_fires_for_destroy(db, make_game):
    """直接消灭（非伤害）同样经过气绝前 1。"""
    cid = 10010158
    db.cards[cid] = F.card(cid, shikigami=SID, level=1, token=True,
                           steps=[F.Step(op="destroy", target=T(kind="all", pool="enemy_shikigami"))])
    g, pa, pb = _game(make_game)
    pb.shikigami[0].level = 1
    play(g, 0, cid)
    assert pb.shikigami[0].defeated
    assert "on_before_defeat" in g.history


# ---------- 已气绝状态的增益限制（已气绝定义） ----------

def test_defeated_only_perm_buffs_apply(db, make_game):
    """已气绝式神：非永久 buff 不生效，perm 照常（perm 生命不上调当前生命）。"""
    cid = 10010159
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True, playable_when_defeated=True,
        steps=[
            F.Step(op="buff_power", amount=2, target=T(kind="self")),
            F.Step(op="buff_power", amount=3, perm=True, target=T(kind="self")),
            F.Step(op="buff_health", amount=2, target=T(kind="self")),
            F.Step(op="buff_health", amount=3, perm=True, target=T(kind="self")),
        ])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 99, None)
    g._drain_queue()
    assert s.defeated
    play(g, 0, cid)                  # 气绝时可用：仅 perm 部分生效
    assert s.perm_power == 3
    assert s.perm_health == 3
    assert s.temp_power == 0
    assert s.temp_health == 0
    assert s.health == 0             # perm 生命不上调气绝者当前生命
    # 复活后按新上限回满
    s.revive_countdown = 1
    pass_turns(g, 2)
    assert not s.defeated
    assert s.health == 7             # 4 + 3 perm
    assert s.eff_power == 6          # 3 + 3 perm


# ==========================================================================
# boost_damage（伤害时点增幅）/ victim_player（受伤者牌手派生，引燃底层）
# ==========================================================================

def _boost_ability(db, amount=1, sid=SID):
    """测试能力：on_damage_start 时来源=自身的非战斗伤害 +amount（焚羽型：
    kind_not=combat——三类化后法术/其他均命中）。"""
    db.shikigami[sid].ability = F.EffectBlock(
        when="on_damage_start", condition={"source_shikigami": "self", "kind_not": "combat"},
        steps=[F.Step(op="boost_damage", amount=amount)])


def _dmg_spell(db, cid, sid=SID, amount=3):
    db.cards[cid] = F.card(cid, shikigami=sid, token=True,
                           steps=[F.dmg(amount)], target=CHOOSE_ENEMY_DMG)
    return cid


CHOOSE_ENEMY_DMG = T(kind="choose", pool="enemy_shikigami")


def test_boost_damage_ability(db, make_game):
    """boost_damage：伤害开始时点改写事件中伤害 +1（只增）。"""
    _boost_ability(db)
    _dmg_spell(db, 10010155)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010155, target=Ref(player=1, shikigami=0))
    assert pb.shikigami[0].health == 0    # 3 + 1 = 4


def test_boost_damage_source_mismatch_noop(db, make_game):
    """负面对照：来源不是持有者（source_shikigami:self 不满足）不增幅。"""
    _boost_ability(db)
    _dmg_spell(db, 10010255, sid=100102)
    g, pa, pb = _game(make_game)
    pa.shikigami[1].level = 1
    play(g, 0, 10010255, target=Ref(player=1, shikigami=0))
    assert pb.shikigami[0].health == 1    # 无增幅：4 - 3


def test_boost_damage_kind_filter(db, make_game):
    """负面对照：战斗伤害（kind=combat，含反击）不匹配条件，不增幅。"""
    _boost_ability(db)
    g, pa, pb = _game(make_game)
    move(g, 1, 0)
    pa.orb = 1
    g.apply({"op": "assault", "index": 0})
    assert pb.shikigami[0].health == 1    # 4 - 3（战斗伤害不增幅）
    assert pa.shikigami[0].health == 1    # 反击同样不增幅


def test_boost_damage_zero_noop(db, make_game):
    """boost_damage amount=0：空操作（伤害值不变）。"""
    _boost_ability(db, amount=0)
    _dmg_spell(db, 10010155)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010155, target=Ref(player=1, shikigami=0))
    assert pb.shikigami[0].health == 1    # 4 - 3


def _ignite_card(db, cid=10010156):
    """引燃式：登记一次性延迟能力——消灭（来源=自身）时对受伤者的牌手造成 2 伤。"""
    db.cards[cid] = F.card(cid, shikigami=SID, token=True, steps=[F.Step(
        op="delay_grant", when="on_shikigami_defeated",
        condition={"source_shikigami": "self"},
        steps=[F.Step(op="damage", amount=2,
                      target=T(kind="context", key="victim_player"))])])
    return cid


def test_victim_player_enemy(db, make_game):
    """victim_player：消灭敌方式神后对其牌手造成 2 伤。"""
    _ignite_card(db)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010156)
    move(g, 1, 0)
    pb.shikigami[0].health = 1
    pa.orb = 1
    g.apply({"op": "assault", "index": 0})
    assert pb.shikigami[0].defeated
    assert pb.health == 28                # 受伤者（敌方式神）的牌手受 2 伤


def test_victim_player_friendly(db, make_game):
    """victim_player：消灭己方式神则对己方牌手造成伤害。"""
    _ignite_card(db)
    db.cards[10010157] = F.card(10010157, shikigami=SID, token=True,
                                steps=[F.dmg(99)],
                                target=T(kind="choose", pool="any_shikigami"))
    g, pa, pb = _game(make_game)
    pa.shikigami[1].level = 1
    play(g, 0, 10010156)
    play(g, 0, 10010157, target=Ref(player=0, shikigami=1))
    assert pa.shikigami[1].defeated
    assert pa.health == 28                # 受伤者（己方式神）的牌手 = 己方牌手


# ==========================================================================
# 免疫敌方非战斗伤害（grant_immunity kind=effect from_side=enemy，觉醒山童底层）
# ==========================================================================

def _effect_immunity_spell(db, cid=10010158):
    """授予来源式神"免疫敌方非战斗伤害"（perm）的法术。"""
    db.cards[cid] = F.card(cid, shikigami=SID, token=True, steps=[F.Step(
        op="grant_immunity", scope="perm", kind="effect", from_side="enemy",
        target=T(kind="self"))])
    return cid


def test_effect_immunity_enemy_source(db, make_game):
    """免疫敌方非战斗伤害：敌方来源的 effect 伤害被免疫。"""
    _effect_immunity_spell(db)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010158)
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, Ref(player=1, shikigami=0))
    assert pa.shikigami[IDX].health == 4     # 免疫


def test_effect_immunity_friendly_or_none_source_not(db, make_game):
    """from=enemy 限定：己方来源与无来源的 effect 伤害不免疫。"""
    _effect_immunity_spell(db)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010158)
    ref = Ref(player=0, shikigami=IDX)
    g.deal_to_shikigami(ref, 3, Ref(player=0, shikigami=1))
    assert pa.shikigami[IDX].health == 1     # 己方来源：不免疫
    g.deal_to_shikigami(ref, 1, None)
    assert pa.shikigami[IDX].health == 0     # 无来源：不免疫


def test_effect_immunity_not_combat(db, make_game):
    """非战斗伤害免疫（kind=effect 条目）不覆盖战斗伤害（combat 含反击，
    属 combat_damage 免疫）。"""
    _effect_immunity_spell(db)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010158)
    ref = Ref(player=0, shikigami=IDX)
    g.deal_to_shikigami(ref, 2, Ref(player=1, shikigami=0), kind="combat")
    assert pa.shikigami[IDX].health == 2     # 战斗伤害照常


def test_effect_immunity_covers_spell_damage(db, make_game):
    """非战斗伤害免疫覆盖法术伤害（三类化口径：法术属非战斗伤害——觉醒·山童
    "免疫敌方非战斗伤害"对法术牌效果伤害 kind=spell 同样生效）。"""
    _effect_immunity_spell(db)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010158)
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, Ref(player=1, shikigami=0),
                        spell=True)
    assert pa.shikigami[IDX].health == 4     # 法术伤害同样免疫


# ---------- 免疫次序（修正定案"免疫只看最终受伤者"，挂点=护甲计算后优先级 3） ----------

def test_immunity_after_armor_and_barrier(db, make_game):
    """屏障/护甲计算先于免疫：免疫目标的屏障照常抵消（消耗）、护甲照常吸收，
    余量才被免疫拦截（旧挂点"伤害开始时"下这些不消耗）。"""
    _effect_immunity_spell(db)
    g, pa, pb = _game(make_game)
    play(g, 0, 10010158)
    s = pa.shikigami[IDX]
    s.shield = 2
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, Ref(player=1, shikigami=0))
    assert s.shield == 0                 # 护甲先吸收 2（免疫在后判定）
    assert s.health == 4                 # 余量 3 被免疫拦截
    s.one_shot_keywords.append("barrier")
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, Ref(player=1, shikigami=0))
    assert "barrier" not in s.one_shot_keywords  # 屏障先抵消（消耗）
    assert s.health == 4


# ---------- 必杀 ----------

def test_lethal_delayed_defeat(db, make_game):
    """必杀：造成伤害后受伤者延时结算气绝（不提前标濒死——剩余生命 >0 也气绝）；
    与伤害本身导致的气绝并行结算（幂等，气绝事件只结算一次）。"""
    g = make_game()
    pa, pb = g.state.players
    a, b = pa.shikigami[0], pb.shikigami[0]
    move(g, 1, 0)
    a.keywords.append("lethal")
    a.temp_power = -1  # 2 攻：伤害本身不致死（4 血 → 剩 2）
    g.apply({"op": "assault", "index": 0})
    assert b.defeated and b.health == 0  # 必杀延时气绝（伤害未致死仍气绝）
    assert g.history.count("on_shikigami_defeated") == 1
    # 伤害致死与必杀并行结算：气绝事件仍只结算一次
    g2 = make_game()
    a2, b2 = g2.state.players[0].shikigami[0], g2.state.players[1].shikigami[0]
    move(g2, 1, 0)
    a2.keywords.append("lethal")
    a2.temp_power = 1  # 4 攻：伤害本身击杀 4 血
    g2.apply({"op": "assault", "index": 0})
    assert b2.defeated
    assert g2.history.count("on_shikigami_defeated") == 1


def test_lethal_not_damage_property(db, make_game):
    """必杀不是伤害属性：伤害被免疫（未造成）则不触发；与伤害免疫/屏障等无关。"""
    g = make_game()
    pa, pb = g.state.players
    a, b = pa.shikigami[0], pb.shikigami[0]
    move(g, 1, 0)
    a.keywords.append("lethal")
    b.immunities.append({"kind": "combat_damage", "turn": g.state.turn})
    g.apply({"op": "assault", "index": 0})
    assert b.health == 4 and not b.defeated  # 未造成伤害：必杀不触发


# ==========================================================================
# 治疗管线扩展（过量治疗转化 / 反转 / 恢复触发 / 伤害合计 memo / 治疗目标池）
# ==========================================================================

def test_overheal_converts_on_friendly_heal(db, make_game):
    """过量治疗转化（海坊主）：on_heal payload 带 overheal = 治疗量-实际治疗量；
    己方目标获得等量护甲（觉醒另加等量力量）。满血治疗（实际恢复 0）on_heal 仍触发，
    overheal = 全额 → 全额转护甲。"""
    overheal_block = lambda extra: F.block(   # noqa: E731
        F.Step(op="gain_shield", amount={"event": "overheal"},
               target=T(kind="context", key="target")),
        *extra,
        when="on_heal",
        condition={"source_shikigami": "self", "target_side": "friendly",
                   "overheal_ge": 1})
    heal_spell = lambda: F.card(   # noqa: E731
        10010155, shikigami=SID, level=1, token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="heal", amount=5)])
    # 基础：过量部分转护甲
    db.shikigami[SID].ability = overheal_block([])
    db.cards[10010155] = heal_spell()
    g, pa, pb = _game(make_game)
    s2 = pa.shikigami[1]
    s2.level = 1
    s2.health = 4                    # 已损失 2
    play(g, 0, 10010155, target=Ref(player=0, shikigami=1))
    assert s2.health == 6            # 实际恢复 2
    assert s2.shield == 3            # 过量 3 转护甲
    # 满血治疗：on_heal 0 量仍触发，overheal=5 全额转护甲
    play(g, 0, 10010155, target=Ref(player=0, shikigami=1))
    assert s2.health == 6
    assert s2.shield == 8
    # 觉醒：过量部分转护甲 + 力量
    db.shikigami[SID].ability = overheal_block(
        [F.Step(op="buff_power", amount={"event": "overheal"},
                target=T(kind="context", key="target"))])
    db.cards[10010156] = heal_spell()
    g2, pa2, _ = _game(make_game)
    t2 = pa2.shikigami[1]
    t2.level = 1
    t2.health = 4
    play(g2, 0, 10010156, target=Ref(player=0, shikigami=1))
    assert t2.shield == 3 and t2.eff_power == t2.base_power + 3


def test_heal_reversal_to_enemy(db, make_game):
    """治疗反转（法界唯心，裁决(10)）：来源己方、执行者敌方的治疗事件"治疗前"
    （on_before_heal 即时）治疗量改 0 + 延时生成同来源等量伤害——on_heal 以 0 量
    照常触发（on_after_heal 不触发），伤害事件在延时队列后结算；对己方的恢复不受影响。"""
    db.cards[10010157] = F.card(
        10010157, shikigami=SID, card_type="form", level=1,
        form_power=5, form_health=6, token=True,
        abilities=[F.block(
            F.Step(op="convert_heal_to_damage"),
            when="on_before_heal",
            condition={"source_side": "friendly", "target_side": "enemy"})])
    db.cards[10010158] = F.card(
        10010158, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=4, target=T(kind="all", pool="enemy_player"))])
    db.cards[10010159] = F.card(
        10010159, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=4, target=T(kind="all", pool="self_player"))])
    g, pa, pb = _game(make_game)
    play(g, 0, 10010157)             # 结附反转形态
    pa.health = 25
    n = len(g.history)
    play(g, 0, 10010158)             # 对敌方牌手的"恢复"→ 0 量治疗 + 延时等量伤害
    assert pb.health == 30 - 4
    assert "on_heal" in g.history[n:]          # 治疗事件照常发出（治疗量 0）
    assert "on_after_heal" not in g.history[n:]
    assert "on_player_damaged" in g.history[n:]
    play(g, 0, 10010159)             # 对己方的恢复不受影响
    assert pa.health == 29


def test_heal_trigger_abilities_once_per_turn(db, make_game):
    """恢复触发型能力（青坊主/禅心）：挂治疗后 on_after_heal——己方任意角色实际恢复
    即触发（含式神与牌手），0 量治疗（on_heal 触发但 after 不触发）不触发；
    turn_mark 门控每回合合计一次、任一回合开始清除；觉醒版无门控每次触发；
    恢复抽牌分支（禅心 draw）同受门控、每回合一次抽 1。"""
    db.shikigami[100102].ability = F.block(
        F.Step(op="turn_mark", key="qfz"),
        F.Step(op="random_damage", amount=1, pool="enemy_character", count=2),
        when="on_after_heal",
        condition={"target_side": "friendly", "turn_mark_not": "qfz"})
    db.cards[10010155] = F.card(
        10010155, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=2, target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    pa.shikigami[IDX].health = 1
    pa.shikigami[1].level = 1        # 青坊主位在场
    pb.shikigami[0].level = 1        # 敌方角色池 = 式神0 + 牌手
    g._register_ability_countdown(0, 1)
    g._register_ability_countdown(1, 0)
    play(g, 0, 10010155)
    hurt = (30 - pb.health) + sum(s.max_health - s.health for s in pb.shikigami)
    assert hurt == 2                 # 随机两个敌方角色各 1
    play(g, 0, 10010155)             # 本回合第二次恢复：不再触发
    hurt2 = (30 - pb.health) + sum(s.max_health - s.health for s in pb.shikigami)
    assert hurt2 == 2
    pass_turns(g, 2)                 # 任一回合开始清除标记 → 下轮可再触发
    pa.shikigami[IDX].health = 1
    play(g, 0, 10010155)
    hurt3 = (30 - pb.health) + sum(s.max_health - s.health for s in pb.shikigami)
    assert hurt3 == 4
    # 0 量治疗（满血）：on_heal 触发但 on_after_heal 不触发 → 不触发
    pass_turns(g, 2)
    pa.shikigami[IDX].health = pa.shikigami[IDX].max_health
    n = len(g.history)
    play(g, 0, 10010155)             # 满血目标：实际恢复 0
    assert "on_heal" in g.history[n:]
    assert "on_after_heal" not in g.history[n:]
    hurt4 = (30 - pb.health) + sum(s.max_health - s.health for s in pb.shikigami)
    assert hurt4 == 4
    # 觉醒版（无 turn_mark 门控）：每次恢复都对所有敌人造成 1 伤
    db.shikigami[100102].ability = F.block(
        F.Step(op="damage", amount=1, target=T(kind="all", pool="enemy_character")),
        when="on_after_heal", condition={"target_side": "friendly"})
    g2, pa2, pb2 = _game(make_game)
    pa2.shikigami[IDX].health = 1
    pa2.shikigami[1].level = 1
    pb2.shikigami[0].level = 1
    g2._register_ability_countdown(0, 1)
    play(g2, 0, 10010155)
    play(g2, 0, 10010155)
    assert pb2.health == 30 - 2      # 两次恢复各 1
    assert pb2.shikigami[0].health == pb2.shikigami[0].max_health - 2
    # 恢复抽牌分支（禅心 draw 型）：同样受 turn_mark 门控，每回合一次抽 1
    db.shikigami[100102].ability = F.block(
        F.Step(op="turn_mark", key="zx"),
        F.Step(op="draw", count=1),
        when="on_after_heal",
        condition={"target_side": "friendly", "turn_mark_not": "zx"})
    g3, pa3, _ = _game(make_game)
    pa3.shikigami[IDX].health = 1
    pa3.shikigami[1].level = 1
    g3._register_ability_countdown(0, 1)
    n0 = len(pa3.hand)
    play(g3, 0, 10010155)
    assert len(pa3.hand) == n0 + 1    # 抽 1
    play(g3, 0, 10010155)
    assert len(pa3.hand) == n0 + 1    # 本回合不再触发


def test_damage_total_memo_heal(db, make_game):
    """伤害合计 memo（巨浪）：damage 记录 last_damage_total（扣减生命口径，护甲吸收
    部分不计），后续 step 以 {memo: ...} 动态数值引用恢复来源式神。"""
    db.cards[10010155] = F.card(
        10010155, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="damage", amount=2, target=T(kind="all", pool="enemy_shikigami")),
               F.Step(op="heal", amount={"memo": "last_damage_total"},
                      target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    s.health = 1                     # 已损失 3
    pb.shikigami[0].level = 1
    pb.shikigami[1].level = 1
    pb.shikigami[0].shield = 1       # 吸收 1：实际造成 1 + 2 = 3
    play(g, 0, 10010155)
    assert pb.shikigami[0].health == pb.shikigami[0].max_health - 1
    assert pb.shikigami[1].health == pb.shikigami[1].max_health - 2
    assert s.health == 4             # 按实际总点数恢复 3
    # 破甲增加实际伤害（裁决(3)：护甲/破甲会减/增总量）——破甲 2 使 2 伤变 4
    g2, pa2, pb2 = _game(make_game)
    s2 = pa2.shikigami[IDX]
    s2.temp_health = 6               # 上限抬到 10，避免恢复被已损失量封顶
    s2.health = 1
    pb2.shikigami[0].level = 1
    pb2.shikigami[1].level = 1
    pb2.shikigami[0].shield = -2     # 破甲 2：实际造成 4（另一名不受破甲影响为 2）
    play(g2, 0, 10010155)
    assert pb2.shikigami[0].health == pb2.shikigami[0].max_health - 4
    assert pb2.shikigami[0].shield == 0
    assert s2.health == 7            # 按实际总点数恢复 6（1 + 6）


def test_parallel_damage_and_immune_share_visual_group(db, make_game):
    g = make_game()
    pa, pb = F.battle_setup(g)
    g._battle_stack.append(0)
    pa.shikigami[0].immunities.append({"kind": "combat_damage", "turn": g.state.turn})
    g._run_damage_queue([
        _DamageEvent(source=None, victim=Ref(player=0, shikigami=0), amount=1, kind="combat"),
        _DamageEvent(source=None, victim=Ref(player=1, shikigami=0), amount=1, kind="combat"),
    ])
    visuals = [e for e in g.state.timeline if e.get("v") in ("immune", "damage")]
    assert [e["v"] for e in visuals] == ["immune", "damage"]
    assert visuals[0]["g"] == visuals[1]["g"] is not None


@pytest.mark.parametrize("branch", ["effect", "fragile_source", "player"])
def test_parallel_damage_and_other_immune_share_visual_group(db, make_game, branch):
    g = make_game()
    pa, pb = F.battle_setup(g)
    source = None
    victim = Ref(player=0, shikigami=0)
    kind = "combat"
    if branch == "effect":
        pa.shikigami[0].immunities.append({"kind": "effect"})
        kind = "effect"
    elif branch == "fragile_source":
        pa.shikigami[0].immunities.append({"kind": "fragile_source"})
        pb.shikigami[0].shield = -1
        source = Ref(player=1, shikigami=0)
    else:
        pa.immunities.append({"kind": "all", "turn": g.state.turn})
        victim = Ref(player=0, shikigami=None)
    g._run_damage_queue([
        _DamageEvent(source=source, victim=victim, amount=1, kind=kind),
        _DamageEvent(source=None, victim=Ref(player=1, shikigami=0), amount=1, kind=kind),
    ])
    visuals = [e for e in g.state.timeline if e.get("v") in ("immune", "damage")]
    assert [e["v"] for e in visuals] == ["immune", "damage"]
    assert visuals[0]["g"] == visuals[1]["g"] is not None


def test_sequential_single_damage_queues_use_distinct_visual_groups(db, make_game, monkeypatch):
    real_id = id
    monkeypatch.setattr("core.engine.id",
                        lambda obj: 1 if isinstance(obj, list) else real_id(obj), raising=False)
    g = make_game()
    g.state.timeline.clear()

    g.deal_to_player(0, 1, None)
    g.deal_to_player(0, 1, None)

    damages = [e for e in g.state.timeline if e.get("v") == "damage"]
    assert len(damages) == 2
    assert damages[0]["g"] is not None and damages[1]["g"] is not None
    assert damages[0]["g"] != damages[1]["g"]


def test_piercing_overflow_shares_visual_group_and_stat_wave(db, make_game):
    g = make_game()
    pa, pb = F.battle_setup(g)
    pb.shikigami[0].health = 2
    g.state.timeline.clear()

    dealt = g.deal_to_shikigami(
        Ref(player=1, shikigami=0), 5, Ref(player=0, shikigami=0), piercing=True)

    assert dealt == 5
    assert pb.shikigami[0].health == 0 and pb.health == 27
    damages = [e for e in g.state.timeline if e.get("v") == "damage"]
    stats = [e for e in g.state.timeline if e.get("v") == "stat"]
    assert [(e["p"], e["s"], e["amount"]) for e in damages] == [(1, 0, 2), (1, None, 3)]
    assert damages[0]["g"] == damages[1]["g"] is not None
    assert len(stats) == 2
    assert stats[0]["g"] == stats[1]["g"] == f"{damages[0]['g']}:stat"


def test_damage_parallel_queue(db, make_game):
    """并行伤害通道（群鸦乱舞）：parallel=true 的 damage 把全部目标的伤害事件放进
    同一队列结算——气绝统一在队列清空后生成（顺序通道则是逐目标各起队列、先结算的
    目标先气绝）；恢复量 = 实际总伤害（含伤害转移后计入、来源原因不变）。"""
    db.cards[10010155] = F.card(
        10010155, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="damage", amount=1, parallel=True,
                      target=T(kind="all", pool="enemy_shikigami")),
               F.Step(op="heal", amount={"memo": "last_damage_total"},
                      target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    s.health = 1
    for i in range(2):
        pb.shikigami[i].level = 1
        pb.shikigami[i].health = 1     # 各 1 点即气绝
    play(g, 0, 10010155)
    assert pb.shikigami[0].defeated and pb.shikigami[1].defeated
    assert s.health == 3               # 恢复 = 实际总伤害 2
    hist = g.history
    last_dmg = max(i for i, h in enumerate(hist) if h == "on_damage")
    first_defeat = hist.index("on_shikigami_defeated")
    assert last_dmg < first_defeat     # 两段伤害扣减生命均先于任一气绝事件
    # 伤害转移：转移后的伤害计入恢复量（血蝠之盾挂账改转移给牌手）
    g2, pa2, pb2 = _game(make_game)
    s2 = pa2.shikigami[IDX]
    s2.health = 1
    for i in range(2):
        pb2.shikigami[i].level = 1
    pb2.shikigami[0].ext["damage_redirects"] = [{"to": "player"}]
    play(g2, 0, 10010155)
    assert pb2.health == 29                                # 转移的 1 点打到牌手
    assert pb2.shikigami[1].health == pb2.shikigami[1].max_health - 1
    assert s2.health == 3                                  # 转移后仍计入总量 2


def test_side_of_last_heal_pool(db, make_game):
    """side_of_last_heal 池（佛光）：为上一步治疗目标所属方的所有角色恢复。"""
    db.cards[10010155] = F.card(
        10010155, shikigami=SID, level=1, token=True,
        target=T(kind="choose", pool="any_character"),
        steps=[F.Step(op="heal", amount=4),
               F.Step(op="heal", amount=3, target=T(kind="all", pool="side_of_last_heal"))])
    g, pa, pb = _game(make_game)
    pb.health = 24
    pb.shikigami[0].level = 1
    pb.shikigami[0].health = 1
    play(g, 0, 10010155, target=Ref(player=1))   # 目标 = 敌方牌手
    assert pb.health == 30                       # 24 +4 +3（满 30 封顶）
    assert pb.shikigami[0].health == 4           # 其操控者所有角色：1 +3
    assert pa.health == 30                       # 己方不受影响


def test_heal_player_triggers_self_heal(db, make_game):
    """灵能（裁决(1)）：挂治疗后 on_after_heal——来源式神为所属牌手实际恢复生命时，
    自身延时恢复等量（按实际治疗量，可触发过量转护甲）；为敌方牌手恢复不触发。"""
    db.shikigami[SID].ability = F.block(
        F.Step(op="heal", amount={"event": "amount"}, target=T(kind="self")),
        when="on_after_heal",
        condition={"source_shikigami": "self", "target_kind": "player",
                   "target_side": "friendly"})
    db.cards[10010155] = F.card(
        10010155, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=4, target=T(kind="all", pool="self_player"))])
    db.cards[10010156] = F.card(
        10010156, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=4, target=T(kind="all", pool="enemy_player"))])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    s.health = 1                     # 已损失 3
    pa.health = 25
    play(g, 0, 10010155)
    assert pa.health == 29           # 牌手实际恢复 4
    assert s.health == 4             # 灵能恢复等量 3（ capped by 已损失）
    pb.health = 25
    play(g, 0, 10010156)             # 为敌方牌手恢复：不触发灵能
    assert pb.health == 29
    assert s.health == 4


# ---------- 清姬伤害转化 / 庇佑 / 生命钳制 / 破甲保留 ----------

def test_damage_to_fragile_conversion(db, make_game):
    """清姬型伤害转化（伪关键字 damage_to_fragile）：来源持标记且受伤者无破甲 →
    伤害事件生成点全额转化为等量破甲（无扣减/无 on_damage）；受伤者已有破甲
    或来源无标记则正常结算；牌手同样适用（获得破甲先抵消已有护甲）。"""
    g, pa, pb = _game(make_game)
    src = pa.shikigami[IDX]
    src.keywords.append("damage_to_fragile")
    sref = Ref(player=0, shikigami=IDX)
    b0 = pb.shikigami[0]
    bref = Ref(player=1, shikigami=0)
    g.deal_to_shikigami(bref, 3, sref)
    assert b0.shield == -3 and b0.health == 4        # 转化：不产生伤害
    assert "on_damage" not in g.history
    b0.health = 20
    g.deal_to_shikigami(bref, 2, sref)             # 已有破甲：正常伤害并消耗破甲
    assert b0.health == 15 and b0.shield == 0        # 20 - (2+3)
    pb.shield = 5
    g.deal_to_player(1, 4, sref)                     # 牌手无破甲：转化（先抵消护甲）
    assert pb.shield == 1 and pb.health == 30
    # 其他来源的伤害不转化
    g.deal_to_shikigami(bref, 2, Ref(player=0, shikigami=1))
    assert b0.health == 13


def test_blessing_negates_enemy_spell_damage(db, make_game):
    """庇佑（消耗型关键字）：抵消一次敌方造成的法术伤害（法术牌效果伤害，kind=spell）
    并失去；战斗伤害、式神能力伤害（非法术的非战斗伤害——答复(7)）、己方来源伤害
    不触发；被护甲完全吸收的伤害不消耗。"""
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    b.health = 20
    bref = Ref(player=1, shikigami=0)
    enemy = Ref(player=0, shikigami=IDX)
    b.one_shot_keywords.append("blessing")
    g.deal_to_shikigami(bref, 3, enemy, spell=True)
    assert b.health == 20 and "blessing" not in b.one_shot_keywords  # 法术伤害：抵消并失去
    b.one_shot_keywords.append("blessing")
    g.deal_to_shikigami(bref, 2, enemy, kind="combat")             # 战斗伤害不触发
    assert b.health == 18 and "blessing" in b.one_shot_keywords
    g.deal_to_shikigami(bref, 1, enemy)                            # 能力伤害（非法术）不触发
    assert b.health == 17 and "blessing" in b.one_shot_keywords
    g.deal_to_shikigami(bref, 1, Ref(player=1, shikigami=1), spell=True)  # 己方法术不触发
    assert b.health == 16 and "blessing" in b.one_shot_keywords
    b.shield = 5
    g.deal_to_shikigami(bref, 2, enemy, spell=True)                # 护甲全吸收不消耗
    assert b.health == 16 and b.shield == 3 and "blessing" in b.one_shot_keywords
    g.deal_to_shikigami(bref, 4, enemy, spell=True)                # 穿透护甲部分被抵消
    assert b.health == 16 and b.shield == 0
    assert "blessing" not in b.one_shot_keywords


# ---------- 暴击属性与伤害类型解耦（2026-08 裁决：[暴击]是伤害事件本身的属性） ----------

def test_crit_attribute_effect_damage_doubles(db, make_game):
    """来源式神的 critical 关键字仍使普通效果伤害翻倍，与破魔标记新门控无关。"""
    g, pa, pb = _game(make_game)
    pa.shikigami[IDX].keywords.append("critical")
    b = pb.shikigami[0]
    b.health = 10
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=IDX))
    assert b.health == 4            # 3 ×2 = 6
    b2 = pb.shikigami[1]
    b2.health = 10
    g.deal_to_shikigami(Ref(player=1, shikigami=1), 3, Ref(player=0, shikigami=IDX))
    assert b2.health == 4           # 同源 critical：另一目标同样翻倍


def test_crit_pierce_mark_effect_damage_not_double(db, make_game):
    """破魔标记只增强来源式神的非反击攻击，普通效果伤害不再获得暴击。"""
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    b.health = 10
    b.ext["crit_pierce_mark"] = 1
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=IDX))
    assert b.health == 7


def test_counter_damage_doubled_by_crit(db, make_game):
    """反击携带暴击属性同样翻倍（2026-08 裁决：[暴击]是伤害事件本身的属性，反击
    不豁免——为[暴击]形态铺路）：反击方持 critical，反击伤害 ×2。"""
    g, pa, pb = _game(make_game)
    move(g, 1, 0)                   # B0（3/4，持 critical）驻守战斗区
    pb.shikigami[0].keywords.append("critical")
    a = pa.shikigami[0]
    a.health = 7                    # 吃翻倍反击 6 不死，便于断言
    g.apply({"op": "assault", "index": 0})
    assert a.health == 1            # 7 - 3×2（反击暴击翻倍）
    assert pb.shikigami[0].health == 1  # 攻击 3（来源无 critical）


def test_buff_health_negative_clamps_current(db, make_game):
    """墨笔夺魂型"降低生命"：上限下调同步钳当前生命；上限降至不大于 0 目标气绝。"""
    cid = 10010155
    db.cards[cid] = F.card(cid, steps=[
        F.Step(op="buff_health", amount=-1),
        F.Step(op="buff_power", amount=-2)], target=CHOOSE_ENEMY_DMG, token=True)
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]                              # 3/4
    b.level = 1
    tgt = Ref(player=1, shikigami=0)
    play(g, 0, cid, target=tgt)
    assert b.max_health == 3 and b.health == 3 and b.eff_power == 1
    play(g, 0, cid, target=tgt)
    play(g, 0, cid, target=tgt)
    assert b.max_health == 1 and b.health == 1
    play(g, 0, cid, target=tgt)                      # 上限 1 → 0
    assert b.defeated


def test_fragile_kept_by_enemy_awaken(db, make_game):
    """觉醒·清姬型破甲保留（keep_enemy_fragile 标记觉醒牌在场）：己方回合开始时
    破甲不被清除；护甲照常清除。"""
    awaken_cid = 10010160
    db.cards[awaken_cid] = F.card(awaken_cid, subtype="awaken",
                                  tags=["keep_enemy_fragile"], token=True)
    g, pa, pb = _game(make_game)
    pa.shikigami[IDX].awakened = awaken_cid          # A 侧已觉醒（B 的"对方"）
    b0, b1 = pb.shikigami[0], pb.shikigami[1]
    b0.shield = -3
    b1.shield = 4
    pb.shield = -2
    g.apply({"op": "end_turn"})                      # → B 回合开始：破甲保留、护甲清除
    assert b0.shield == -3 and pb.shield == -2
    assert b1.shield == 0


# ----------破甲转移 / 破甲保留 / 破甲量战力 / 光环伤害加成 / 伤害来源条件 ----------

def test_transfer_fragile(db, make_game):
    """腐坏直拳型破甲转移：来源破甲等量转移给每个目标（多名各获全量、非分配）后
    来源清零；来源无破甲为空操作。"""
    single = 10010161
    db.cards[single] = F.card(single, token=True, target=CHOOSE_ENEMY_DMG, steps=[
        F.Step(op="transfer_fragile", target=CHOOSE_ENEMY_DMG)])
    aoe = 10010162
    db.cards[aoe] = F.card(aoe, token=True, steps=[
        F.Step(op="transfer_fragile", target=T(kind="all", pool="enemy_shikigami"))])
    g, pa, pb = _game(make_game)
    me = Ref(player=0, shikigami=IDX)
    # 单体：-5 转移给敌 1 号位，来源清零
    pb.shikigami[1].level = 1
    g._change_shield(me, 5, "test", kind="fragile")
    play(g, 0, single, target=Ref(player=1, shikigami=1))
    assert pa.shikigami[IDX].shield == 0
    assert pb.shikigami[1].shield == -5
    # 全体：每名敌方各获全量 -3（1 号位在已有 -5 上叠加）
    g._change_shield(me, 3, "test", kind="fragile")
    play(g, 0, aoe)
    assert pa.shikigami[IDX].shield == 0
    assert pb.shikigami[0].shield == -3
    assert pb.shikigami[1].shield == -8
    # 无破甲：空操作
    play(g, 0, aoe)
    assert pb.shikigami[0].shield == -3 and pb.shikigami[1].shield == -8


def test_keep_fragile_form_scoped(db, make_game):
    """肿胀体质型破甲保留（keep_fragile）：形态在场时破甲不随己方回合开始清除；
    形态离场即解除，之后恢复清除。"""
    cid = 10010163
    db.cards[cid] = F.card(cid, card_type="form", form_power=1, form_health=5,
                           token=True, steps=[
        F.Step(op="keep_fragile", target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    play(g, 0, cid)
    assert s.keep_fragile
    g._change_shield(Ref(player=0, shikigami=IDX), 4, "test", kind="fragile")
    assert s.shield == -4
    pass_turns(g, 2)                         # 己方回合开始：破甲保留
    assert s.shield == -4
    g._destroy_form(pa, IDX, reason="test")
    assert not s.keep_fragile                # 形态离场即解除（"形态在场时"语义）
    pass_turns(g, 2)
    assert s.shield == 0                     # 恢复回合开始清除


def test_fragile_of_as_combat_power(db, make_game):
    """僵硬扑击型：战斗牌获得等同于自身破甲量的战力（amount {"fragile_of": "self"}，
    战斗牌战力提取读取点同源）。"""
    cid = 10010164
    db.cards[cid] = F.card(cid, card_type="combat", token=True, steps=[
        F.Step(op="buff_power", amount={"fragile_of": "self"}, target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    b.health = 20
    b.base_power = 0                         # 免反击干扰
    move(g, 1, 0)
    g._change_shield(Ref(player=0, shikigami=IDX), 3, "test", kind="fragile")
    play(g, 0, cid)                          # 战力 = 3 基础 + 3 破甲量
    assert b.health == 14
    assert pa.shikigami[IDX].shield == -3    # 破甲本身保留


def test_card_aura_damage_boost(db, make_game):
    """寒冬之心型卡牌光环伤害加成（tag 通道 + damage_boost + scope="game"）：
    命中标记的牌效果伤害 +1，可叠加。"""
    snow = 10010165
    db.cards[snow] = F.card(snow, tags=["snowball"], token=True,
                            target=CHOOSE_ENEMY_DMG, steps=[F.dmg(1, CHOOSE_ENEMY_DMG)])
    aura = 10010166
    db.cards[aura] = F.card(aura, token=True, steps=[
        F.Step(op="card_aura", tag="snowball", damage_boost=1, scope="game",
               target=T(kind="self"))])
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    b.health = 20
    tgt = Ref(player=1, shikigami=0)
    play(g, 0, snow, target=tgt)
    assert b.health == 19                    # 无光环：1
    play(g, 0, aura)
    play(g, 0, snow, target=tgt)
    assert b.health == 17                    # 一层光环：2
    play(g, 0, aura)
    play(g, 0, snow, target=tgt)
    assert b.health == 14                    # 两层叠加：3


def test_on_damage_source_condition_any_kind(db, make_game):
    """原初能力型：on_damage 以来源匹配（{source_shikigami: self}），不分伤害种类——
    效果伤害与战斗伤害都触发。"""
    db.shikigami[SID] = F.shiki(SID, ability=F.block(
        F.Step(op="stun", target=T(kind="context", key="victim")),
        when="on_damage", condition={"source_shikigami": "self"}))
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    b.health = 20
    src = Ref(player=0, shikigami=IDX)
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, src)   # 效果伤害触发
    g._drain_queue()
    assert b.is_stunned
    b.stuns.clear()
    move(g, 1, 0)
    g.apply({"op": "assault", "index": IDX})                  # 战斗伤害同样触发
    assert b.is_stunned



def test_cap_damage_fixed_value(db, make_game):
    """雪融之时型受伤上限：cap_damage to=<int> 将本次伤害面板值封顶定值——
    超过封顶才截断、低于封顶不变、封顶后再走护甲吸收。"""
    cid = 10010167
    db.cards[cid] = F.card(
        cid, shikigami=SID, card_type="form", level=1,
        form_power=5, form_health=7, token=True,
        abilities=[F.block(F.Step(op="cap_damage", to=3), when="on_damage_start",
                           condition={"victim_shikigami": "self"})])
    g, pa, pb = _game(make_game)
    play(g, 0, cid)
    s = pa.shikigami[IDX]
    assert s.health == 7
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, None)
    assert s.health == 4             # 5 封顶为 3
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 2, None)
    assert s.health == 2             # 2 低于封顶：不变
    s.shield = 2
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, None)
    assert s.shield == 0             # 封顶 3 后护甲吸收 2
    assert s.health == 1


def test_cap_damage_after_armor_at_before_health(gdb):
    """雪融之时（全卡盘点(13)）：伤害上限挂"扣减生命前"——护甲先吸收、余量再封 3
    （与旧挂"伤害开始时"口径区分：5 甲吃 8 伤 → 护甲吸 5、余 3 封 3、生命 -3）。"""
    g = F.mk_game(gdb.at_date(20191212), team=[100122, 100112, 100116, 100115])
    pa, pb = F.battle_setup(g, {0: 3})
    play(g, 0, 10012207)             # 雪融之时（形态 5/7）
    s = pa.shikigami[0]
    assert s.health == 7
    s.shield = 5
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 8, None)
    assert s.shield == 0 and s.health == 4   # 护甲先吸收 5，余量 3 被封顶，生命 -3


def test_fragile_on_damage_gated_by_dying(gdb):
    """跳跳弟弟基础/觉醒能力（全卡盘点(2)）："若跳跳弟弟生命>0"门控——致死伤害
    使自身濒死（生命≤0）时能力不发，觉醒版不再错误地永久 +1 生命。"""
    team = [100120, 100101, 100123, 100116]
    g = F.mk_game(gdb.at_date(20191212), team=team)
    pa, pb = F.battle_setup(g, {0: 2})
    s = pa.shikigami[0]
    play(g, 0, 10012005)                       # 觉醒·跳跳弟弟（+1/+1 永久）
    assert s.perm_health == 1
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 3, None)
    g._drain_queue()                             # on_damage 为延时时机：排空后断言
    assert s.shield == -3 and s.perm_health == 2   # 非致死：破甲 + 永久 1 生命照常
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    g._drain_queue()
    assert s.defeated and s.perm_health == 2       # 致死（濒死）：能力未再发


# ---------- 治疗后牌手条件 / 0 治疗不触发（吸血姬批次：on_after_heal 条件键组合） ----------

def test_on_after_heal_player_side_condition(db, make_game):
    """on_after_heal（治疗后，延时时机）牌手条件组合 {target_kind: player,
    target_side: friendly|enemy}：治疗目标是己方/敌方牌手（基础能力=+1力量+1护甲；
    力量为一次性持续性增益非永久，护甲回合开始正常移除——均走既有通道）。"""
    db.shikigami[SID].ability = F.block(
        F.Step(op="buff_power", amount=1, target=T(kind="self")),
        F.Step(op="gain_shield", amount=1, target=T(kind="self")),
        when="on_after_heal", condition={"target_kind": "player", "target_side": "friendly"})
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    pa.health = 20
    g.heal(Ref(player=0, shikigami=IDX), 2, None)   # 治疗己方式神：不触发
    g._drain_queue()
    assert s.temp_power == 0 and s.shield == 0
    pb.health = 20
    g.heal(Ref(player=1), 2, None)                  # 治疗敌方牌手：不触发
    g._drain_queue()
    assert s.temp_power == 0 and s.shield == 0
    g.heal(Ref(player=0), 3, None)                  # 治疗己方牌手：+1 力量 +1 护甲
    g._drain_queue()
    assert pa.health == 23
    assert s.temp_power == 1 and s.shield == 1


def test_on_after_heal_zero_amount_not_triggers(db, make_game):
    """恢复量为 0 不触发"治疗后"（on_after_heal——维护者答复(1) 定案：0 治疗不触发）；
    觉醒型等量增益 {event: amount, cap: 5} 按实际治疗量取、上限 5。"""
    db.shikigami[SID].ability = F.block(
        F.Step(op="buff_power", amount={"event": "amount", "cap": 5},
               target=T(kind="self")),
        F.Step(op="gain_shield", amount={"event": "amount", "cap": 5},
               target=T(kind="self")),
        when="on_after_heal", condition={"target_kind": "player", "target_side": "friendly"})
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    pa.health = 22
    g.heal(Ref(player=0), 8, None)                  # 实际恢复 8：cap 5 → +5/+5
    g._drain_queue()
    assert pa.health == 30
    assert s.temp_power == 5 and s.shield == 5
    n = g.history.count("on_after_heal")
    g.heal(Ref(player=0), 3, None)                  # 满血：恢复量为 0 → 不触发
    g._drain_queue()
    assert s.temp_power == 5 and s.shield == 5      # 增益不变
    assert g.history.count("on_after_heal") == n    # 无新的"治疗后"事件


# ---------- 连击 / 贯通与即时吸血 ----------


def test_lifesteal_between_combo_strikes_and_piercing_parallel_damage(db, make_game):
    """先攻吸血早于交战；贯通对式神与牌手各治疗一次，并先于第二段攻击。"""
    game = make_game()
    pa, pb = F.battle_setup(game)
    attacker = pa.shikigami[0]
    attacker.keywords.extend(["lifesteal", "combo", "piercing"])
    pa.health = 20
    pb.combat_index = 0
    pb.shikigami[0].health = 2
    pb.shikigami[0].base_power = 0
    pb.shikigami[0].ext["min_health_turn"] = True
    events = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name in ("on_damage", "on_player_damaged", "on_after_heal"):
            events.append(name)
        return original_emit(name, **payload)

    game.emit = record_emit
    game.apply({"op": "assault", "index": 0})

    assert events == [
        "on_damage", "on_after_heal",
        "on_player_damaged", "on_after_heal",
        "on_damage", "on_after_heal",
        "on_player_damaged", "on_after_heal",
    ]
    assert pa.health == 26  # 两次攻击各产生 2 点式神治疗 + 1 点溢出治疗


# ---------- 延迟吸血授予（初拥型：可叠加、与[吸血]关键字叠加） ----------

def test_delayed_lifesteal_grant_stacks(db, make_game):
    """初拥型"本回合获得造成战斗伤害时为其牌手恢复等量生命"（delay_grant bind=chosen
    scope=turn）：多次授予各触发一次、与[吸血]关键字叠加；[吸血]自身不叠加——
    两张授予 + 吸血，3 点战斗伤害依次 3 次恢复 3（维护者定案）。
    授予挂 on_damage（式神受伤）与 on_player_damaged（牌手受伤）两个事件各一层；
    kind: combat 限战斗伤害类别（维护者答复(9) 定案；三类化合并后反击同 kind）——
    效果伤害不触发授予（仅[吸血]关键字通道照常恢复）。"""
    cid = 10010168
    grant_steps = [{"op": "heal", "amount": {"event": "amount"},
                    "target": {"kind": "all", "pool": "self_player"}}]
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="delay_grant", bind="chosen", when="on_damage",
                      condition={"source_shikigami": "self", "kind": "combat"},
                      scope="turn", uses=99,
                      steps=grant_steps),
               F.Step(op="delay_grant", bind="chosen", when="on_player_damaged",
                      condition={"source_shikigami": "self", "kind": "combat"},
                      scope="turn", uses=99,
                      steps=grant_steps)])
    g, pa, pb = _game(make_game)
    pa.shikigami[1].level = 1
    a = pa.shikigami[1]                              # 1/6（100102）
    a.keywords.append("lifesteal")
    a.keywords.append("lifesteal")                   # [吸血]自身不叠加（多重集也只恢复一次）
    tgt = Ref(player=0, shikigami=1)
    play(g, 0, cid, target=tgt)                      # 初拥 ×1
    play(g, 0, cid, target=tgt)                      # 初拥 ×2
    pa.health = 10
    g.apply({"op": "assault", "index": 1})           # 直击 B 牌手 1 点战斗伤害
    assert pb.health == 29
    assert pa.health == 13                           # 吸血 1 次 + 初拥 2 次 = 3 次恢复 1
    # 式神受伤分支（on_damage）：效果伤害不触发授予（kind 限战斗伤害），仅吸血通道恢复
    cid2 = 10010251
    db.cards[cid2] = F.card(cid2, shikigami=100102, level=1, token=True,
                            steps=[F.Step(op="damage", amount=2,
                                          target=T(kind="all", pool="enemy_shikigami"))])
    pb.shikigami[0].level = 1
    play(g, 0, cid2)
    assert pa.health == 15                           # 仅吸血恢复 2（初拥 2 层不触发）
    pass_turns(g, 2)
    pa.health = 10
    g.apply({"op": "assault", "index": 1})           # 次回合：授予已过期，只剩吸血 1 次
    assert pa.health == 11


def test_delayed_lifesteal_grant_combat_only(db, make_game):
    """初拥型延迟吸血限战斗伤害类别（kind: combat，维护者答复(9) 定案；三类化合并后
    反击同 kind）：反击（is_counter，该式神造成的战斗伤害）触发；效果伤害不触发。"""
    cid = 10010171
    grant_steps = [{"op": "heal", "amount": {"event": "amount"},
                    "target": {"kind": "all", "pool": "self_player"}}]
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="delay_grant", bind="chosen", when="on_damage",
                      condition={"source_shikigami": "self", "kind": "combat"},
                      scope="turn", uses=99,
                      steps=grant_steps),
               F.Step(op="delay_grant", bind="chosen", when="on_player_damaged",
                      condition={"source_shikigami": "self", "kind": "combat"},
                      scope="turn", uses=99,
                      steps=grant_steps)])
    g, pa, pb = _game(make_game)
    pa.shikigami[1].level = 1
    pb.shikigami[0].level = 1
    play(g, 0, cid, target=Ref(player=0, shikigami=1))
    # 效果伤害不触发（授予者造成的非战斗伤害）
    cid2 = 10010252
    db.cards[cid2] = F.card(cid2, shikigami=100102, level=1, token=True,
                            steps=[F.Step(op="damage", amount=2,
                                          target=T(kind="all", pool="enemy_shikigami"))])
    pa.health = 10
    play(g, 0, cid2)
    assert pa.health == 10                           # 效果伤害：不恢复
    # 反击触发（kind=combat + is_counter）：授予者驻战斗区，敌方出击吃反击
    move(g, 0, 1)
    pass_turns(g, 1)
    pb.orb = 9
    g.apply({"op": "assault", "index": 0})           # B 出击：授予者反击 1 点
    assert pa.health == 11                           # 反击 1 → 恢复 1


# ---------- 法术牌吸血光环（猩红之月型：吸血判定读来源卡牌实例关键字） ----------

def test_card_aura_lifesteal_on_spell_damage(db, make_game):
    """猩红之月型"你的法术牌获得[吸血]"：card_aura(keywords=["lifesteal"],
    card_type="spell") 后，法术牌效果伤害触发吸血（来源式神无 lifesteal 也生效，
    吸血判定扩展读来源卡牌实例关键字）；两处命中只恢复一次（[吸血]不叠加）。"""
    g, pa, pb = _game(make_game)
    src = pa.shikigami[IDX]                          # 3 力量，无 lifesteal
    cid = 10010169
    db.cards[cid] = F.card(cid, shikigami=SID, level=1, token=True,
                           steps=[F.Step(op="damage", amount=2,
                                         target=T(kind="all", pool="enemy_player"))])
    pa.health = 20
    play(g, 0, cid)                                  # 无光环：不恢复
    assert pb.health == 28
    assert pa.health == 20
    pa.card_auras.append({"shikigami": None, "card_type": "spell", "card_id": None,
                          "tag": None, "keywords": ["lifesteal"], "cost_zero": False,
                          "power": 0, "shield": 0, "turn": None, "scope": "game"})
    play(g, 0, cid)                                  # 法术牌获得[吸血]：恢复 2
    assert pb.health == 26
    assert pa.health == 22
    src.keywords.append("lifesteal")                 # 式神关键字 + 卡牌光环双命中：仍只恢复一次
    play(g, 0, cid)
    assert pb.health == 24
    assert pa.health == 24


# ---------- 伤害转移（血蝠之盾型：下一次伤害改由牌手承受） ----------

def test_damage_redirect_to_player(db, make_game):
    """血蝠之盾型伤害转移（grant_redirect）：下一次将受到的伤害以其牌手为受伤者重新
    结算——牌手护甲照常吸收；一次性消耗；式神自身屏障不随转移消耗；伤害类别不限。
    新事件从"护甲计算前0"开始（定案"转移链"）：穿刺/贯通修正不再判定；免疫判定
    后移至护甲计算后优先级 3，对最终受伤者照常判定（修正定案）。"""
    cid = 10010170
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="grant_redirect")])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    s.one_shot_keywords.append("barrier")
    pa.shield = 2
    play(g, 0, cid, target=Ref(player=0, shikigami=IDX))
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, Ref(player=1, shikigami=0),
                        kind="combat")
    assert pa.shield == 0                            # 牌手护甲吸收 2
    assert pa.health == 27                           # 牌手承受剩余 3
    assert s.health == 4                             # 式神无伤
    assert "barrier" in s.one_shot_keywords          # 屏障不随转移消耗
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 2, Ref(player=1, shikigami=0))
    assert "barrier" not in s.one_shot_keywords      # 一次性：第二次正常结算（屏障抵消）
    assert pa.health == 27 and s.health == 4
    # 免疫只看最终受伤者（修正定案）：转移后的伤害走到护甲计算后优先级 3 的免疫
    # 判定——最终受伤者（牌手）持免疫则拦截
    play(g, 0, cid, target=Ref(player=0, shikigami=IDX))
    pa.immunities.append({"kind": "all", "turn": g.state.turn})
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, Ref(player=1, shikigami=0))
    assert pa.health == 27 and s.health == 4         # 转移后被牌手免疫
    assert not s.ext.get("damage_redirects")         # 挂账已消耗


def test_damage_redirect_after_armor(db, make_game):
    """伤害转移挂点 = 护甲计算后批次优先级 2（rules.md 第五章步骤6②，维护者答复(5) 定案）：
    原受伤者的护甲先参与计算、余量转移给牌手；贯通修正先于转移（护甲先在贯通修正
    批次被吸收，再按封顶余量转移）。"""
    cid = 10010172
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True,
        target=T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="grant_redirect")])
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    play(g, 0, cid, target=Ref(player=0, shikigami=IDX))
    s.shield = 3
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, Ref(player=1, shikigami=0))
    assert s.shield == 0                             # 原受伤者护甲先吸收 3
    assert s.health == 4                             # 式神无伤
    assert pa.health == 28                           # 余量 2 转移给牌手
    assert not s.ext.get("damage_redirects")         # 挂账已消耗
    # 贯通修正先于转移：护甲在贯通修正批次吸收，封顶余量转移
    play(g, 0, cid, target=Ref(player=0, shikigami=IDX))
    s.shield = 3
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, Ref(player=1, shikigami=0),
                        piercing=True)
    assert s.shield == 0                             # 贯通修正吸收 3
    assert s.health == 4
    assert pa.health == 26                           # 余量 2 转移给牌手


def test_grant_redirect_after_piercing_does_not_double_critical_twice(db, make_game):
    """挂账转移与能力转移共用批次完成状态：贯通暴击不得在给牌手时再翻倍。"""
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    s.health = 6
    s.ext["damage_redirects"] = [{"to": "player"}]
    pa.shield = 0
    pb.shikigami[0].keywords.append("critical")
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, Ref(player=1, shikigami=0),
                        piercing=True)
    assert s.health == 6
    assert pa.health == 24  # 30 - 3×2，而非 30 - 3×2×2


# ---------- 作用域战斗伤害免疫的嵌套战斗覆盖（答复(10)：nested 语义） ----------

def test_combat_immunity_nested_scope(db, make_game):
    """作用域战斗伤害免疫的嵌套覆盖（维护者答复(10) 定案）：nested=True 的免疫条目
    在所绑定战斗内的嵌套战斗中同样生效；nested=False 仅本战斗（进入嵌套战斗即失效，
    回到本战斗恢复）。"""
    g, pa, pb = _game(make_game)
    b = pb.shikigami[0]
    src = Ref(player=0, shikigami=0)
    g._battle_stack.append(1)                        # 外层战斗
    b.immunities.append({"kind": "combat_damage", "battle": 1, "nested": True})
    g._battle_stack.append(2)                        # 嵌套战斗
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, src, kind="combat")
    assert b.health == 4                             # nested=True：嵌套战斗内仍免疫
    b.immunities[:] = [{"kind": "combat_damage", "battle": 1, "nested": False}]
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, src, kind="combat")
    assert b.health == 1                             # nested=False：嵌套战斗内不免疫
    g._battle_stack.pop()                            # 回到外层战斗
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, src, kind="combat")
    assert b.health == 1                             # 本战斗（battle=1）：nested=False 仍免疫


# ---------- 伤害事件终止（cancel_damage，同生共死"护甲计算后"重做） ----------

TSD_FORM = 10010185  # 假同生共死形态


def _tsd_form(db):
    """假同生共死：镰鼬受伤的伤害事件"护甲计算后"（priority 2，早于批次最晚的免疫
    判定），护甲后伤害值 >= 当前生命且可支付 3 能量（免单名额在时不检测）→
    消耗 3 能量 + 终止伤害事件 + 移回准备区。"""
    db.cards[TSD_FORM] = F.card(
        TSD_FORM, shikigami=SID, card_type="form", level=1, token=True,
        form_power=4, form_health=5,
        abilities=[F.block(
            F.Step(op="spend_energy", amount=3, gate=True),
            F.Step(op="cancel_damage"),
            F.Step(op="retreat", target=T(kind="self")),
            when="on_after_shield", priority=2,
            condition={"victim_shikigami": "self", "damage_lethal": True,
                       "any_of": [{"energy_ge": 3},
                                  {"energy_free_available": True}]})])


def test_cancel_damage_after_shield_lethal_gate(db, make_game):
    """同生共死重做（全卡盘点(17)）：致死判定按护甲计算后伤害值（damage_lethal 读
    damage 现值）——护甲吸收后不达标不白耗能量、破甲增伤后达标不漏触发；触发 =
    消耗 3 能量 + 终止伤害事件（cancel_damage 归零，无一次性免疫残留）+ 移回准备区；
    能量不足且无免单名额时不触发。"""
    _tsd_form(db)
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    play(g, 0, TSD_FORM)
    s.energy = 5
    s.shield = 2
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 5, None)
    g._drain_queue()
    assert s.energy == 5                     # 护甲后 3 < 5：不触发，不白耗
    assert s.health == 2                     # 伤害照常结算（形态 5 生命 - 3）
    s.health = 4
    s.shield = -2
    move(g, 0, IDX)                          # 入战斗区以验证移回
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 3, None)
    g._drain_queue()
    assert s.energy == 2                     # 破甲后 5 >= 4：触发，耗 3 能量
    assert s.health == 4 and not s.defeated  # 伤害事件终止
    assert not s.immunities                  # 终止语义：无一次性免疫残留
    assert pa.combat_index != IDX            # 移回准备区
    # 能量不足且无免单名额：不触发，致死伤害照常
    s.energy = 2
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 4, None)
    g._drain_queue()
    assert s.energy == 2 and s.defeated


def test_cancel_damage_triggers_even_when_immune(db, make_game):
    """同生共死（全卡盘点(17)）：免疫类效果固定在"护甲计算后"批次最晚（优先级 3）
    触发——镰鼬即便免疫伤害，形态仍触发并执行（消耗能量、终止事件、移回准备区）。"""
    _tsd_form(db)
    g, pa, pb = _game(make_game)
    s = pa.shikigami[IDX]
    play(g, 0, TSD_FORM)
    move(g, 0, IDX)
    s.energy = 5
    s.immunities.append({"kind": "all"})     # 持续免疫所有伤害
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 6, None)
    g._drain_queue()
    assert s.energy == 2                     # 免疫中仍触发并耗能
    assert s.health == 5 and not s.defeated
    assert pa.combat_index != IDX


def test_cancel_damage_energy_free_bypass(db, make_game):
    """同生共死免单豁免（全卡盘点(17)）：本回合觉醒·日和坊免单名额未用时不检测
    能量——能量不足 3 也触发；支付经 _spend_energy 免单（名额消耗、能量不扣）。"""
    db.shikigami[100205] = F.shiki(100205, name="日和坊")
    for n in range(1, 9):
        db.cards[100205 * 100 + n] = F.card(100205 * 100 + n, shikigami=100205,
                                            level=(n - 1) % 3 + 1)
    db.cards[10020551] = F.card(10020551, shikigami=100205, subtype="awaken",
                                tags=["awaken"], token=True)
    _tsd_form(db)
    g = make_game(team=[SID, 100205, 100103, 100104])
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    rf = pa.shikigami[1]
    rf.level = 1
    rf.awakened = 10020551
    assert pa.ext["energy_free_turn"] is True
    s = pa.shikigami[IDX]
    play(g, 0, TSD_FORM)
    s.energy = 1                             # 不足 3，但免单名额在
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 6, None)  # >= 形态 5 生命：致死
    g._drain_queue()
    assert s.health == 5 and not s.defeated  # 触发并终止伤害（形态 5 生命）
    assert s.energy == 1                     # 免单：能量不扣
    assert pa.ext["energy_free_turn"] is False  # 名额消耗


# ---------- 并行事件泛化与转移互动（裁决 2(1)：羽刃暴风/佛光/淬毒） ----------

PARALLEL_AOE = 10010191        # 假羽刃暴风：parallel 全体敌方式神 3 伤
PARALLEL_HEAL = 10010192       # 假佛光二段：parallel 全体角色治疗 3
REVERSAL_FORM = 10010193       # 假法界唯心：来源己方的对敌治疗反转


def _redirect_self_block(exclude_sid):
    """"每当其他己方式神受伤时改由我承受"转移能力块（同 test_mechanics 转移链测试）。"""
    return F.block(
        F.Step(op="redirect_damage_to_self"),
        when="on_after_shield", priority=2,
        condition={"victim_side": "friendly", "victim_kind": "shikigami",
                   "victim_not_shikigami": exclude_sid})


def test_damage_redirect_preserves_pending_critical_once(db, make_game):
    """非贯通暴击尚未到扣减生命前批次就转移：新承伤者只承受一次翻倍。"""
    db.shikigami[100102].ability = _redirect_self_block(100102)
    g, pa, pb = _game(make_game)
    F.set_level(g, 1, 0)
    F.set_level(g, 1, 1)
    pa.shikigami[0].keywords.append("critical")
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=0))
    assert pb.shikigami[0].health == 4  # 原目标无伤
    assert pb.shikigami[1].health == 2  # 6 - 2×2，而非只受 2 点


def test_damage_redirect_after_piercing_does_not_double_critical_twice(db, make_game):
    """贯通已在分配前执行暴击：转移后保留事件属性，但不重复翻倍。"""
    db.shikigami[100102].ability = _redirect_self_block(100102)
    g, pa, pb = _game(make_game)
    F.set_level(g, 1, 0)
    F.set_level(g, 1, 1)
    pa.shikigami[0].keywords.extend(["critical", "piercing"])
    pb.shikigami[0].health = 6
    pb.shikigami[1].health = 12
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=0))
    assert pb.shikigami[0].health == 6
    assert pb.shikigami[1].health == 6  # 12 - 3×2，而非再翻倍至 0


def test_piercing_overflow_finishes_before_shikigami_defeat(db, make_game, monkeypatch):
    """贯通溢出与式神段同队并行：牌手受伤完成后才生成式神气绝。"""
    g, pa, pb = _game(make_game)
    pa.shikigami[0].keywords.append("piercing")
    pb.shikigami[0].health = 1
    observed = []
    original = g.check_defeated

    def record(ref, **kwargs):
        observed.append(pb.health)
        return original(ref, **kwargs)

    monkeypatch.setattr(g, "check_defeated", record)
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 5, Ref(player=0, shikigami=0),
                        piercing=True)
    assert observed[0] == 26  # 30 - 溢出 4
    assert pb.shikigami[0].defeated


def test_damage_parallel_redirect_dying_taker(db, make_game):
    """并行×转移互动（裁决 2(1)，羽刃暴风式并行 AOE）：被转移到的实际承伤者在
    本波并行结算中已濒死时，剩余原受伤者的伤害仍被转移（原受伤者不受伤），
    转移生成的新伤害事件因承伤者濒死在管线入口拦截终止（不再造成伤害）。"""
    db.cards[PARALLEL_AOE] = F.card(
        PARALLEL_AOE, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="damage", amount=3, parallel=True,
                      target=T(kind="all", pool="enemy_shikigami"))])
    db.shikigami[100102].ability = _redirect_self_block(100102)  # 敌方 1 号位转移能力
    g, pa, pb = _game(make_game)
    for i in range(3):
        pb.shikigami[i].level = 1
        g._register_ability_countdown(1, i)
    taker = pb.shikigami[1]
    taker.health = 6                               # 转移 3 + 自身 3 → 濒死
    play(g, 0, PARALLEL_AOE)
    assert pb.shikigami[0].health == pb.shikigami[0].max_health  # 原受伤者不受伤（已转移）
    assert pb.shikigami[2].health == pb.shikigami[2].max_health  # 承伤者濒死仍转移、新事件拦截
    assert taker.defeated                          # 转移 3 + 自身伤害 3 → 气绝


def test_damage_parallel_deparallelize_on_fragile_conversion(db, make_game):
    """并行中途转队列（裁决 2(1)，清姬-淬毒）：来源持伤害转化能力
    （damage_to_fragile——伤害事件变为获得破甲事件）时 parallel 伤害不进并行
    通道，回退逐目标依次队列结算（先致死目标的气绝事件先于后续目标的破甲
    转化）；无该能力时为正常并行伤害（气绝统一在队列清空后生成）。"""
    db.cards[PARALLEL_AOE] = F.card(
        PARALLEL_AOE, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="damage", amount=2, parallel=True,
                      target=T(kind="all", pool="enemy_shikigami"))])
    # 有清姬能力：依次队列结算——座 0（有破甲，吃真伤致死）的气绝先于座 1 转破甲
    g, pa, pb = _game(make_game)
    pa.shikigami[IDX].keywords.append("damage_to_fragile")
    pb.shikigami[0].level = 1
    pb.shikigami[1].level = 1
    pb.shikigami[0].shield = -1                    # 已持破甲：不转化，2+1=3 致死
    pb.shikigami[0].health = 3
    n = len(g.history)
    play(g, 0, PARALLEL_AOE)
    assert pb.shikigami[0].defeated
    assert pb.shikigami[1].shield == -2 and pb.shikigami[1].health == 6  # 转 2 破甲
    seg = g.history[n:]
    assert seg.index("on_shikigami_defeated") < max(
        i for i, h in enumerate(seg) if h == "on_shield_changed")
    # 无清姬能力：正常并行——两段伤害扣减生命均先于任一气绝事件
    g2, pa2, pb2 = _game(make_game)
    pb2.shikigami[0].level = 1
    pb2.shikigami[1].level = 1
    pb2.shikigami[0].health = 2
    pb2.shikigami[1].health = 2
    n2 = len(g2.history)
    play(g2, 0, PARALLEL_AOE)
    assert pb2.shikigami[0].defeated and pb2.shikigami[1].defeated
    seg2 = g2.history[n2:]
    assert max(i for i, h in enumerate(seg2) if h == "on_damage") \
        < seg2.index("on_shikigami_defeated")


def test_player_heals_are_parallel(real_game):
    """佛印对双方牌手同批恢复，两个治疗前时点均先于任何治疗时。"""
    game = real_game([100111, 100107, 100118, 100112])
    game.state.players[0].health = 25
    game.state.players[1].health = 25
    before = len(game.state.timeline)
    history = len(game.history)
    F.play(game, 0, 10011101)

    heals = [entry for entry in game.state.timeline[before:]
             if entry.get("v") == "heal"]
    assert len(heals) == 2
    assert heals[0]["g"] is not None and heals[0]["g"] == heals[1]["g"]
    segment = game.history[history:]
    assert max(index for index, name in enumerate(segment)
               if name == "on_before_heal") < segment.index("on_heal")


def test_card_heal_triggers_after_whole_effect(real_game):
    """佛光全部治疗完成后，青坊主再按己方牌手实际恢复次数逐个触发。"""
    game = real_game([100111, 100107, 100118, 100112])
    game.current.shikigami[0].level = 2
    game.current.health = 25
    before = len(game.state.timeline)
    F.play(game, 0, 10011103, target=Ref(player=0))

    kinds = [entry["v"] for entry in game.state.timeline[before:]
             if entry.get("v") in ("heal", "damage")]
    assert kinds == ["heal", "heal", "damage", "damage", "damage", "damage"]


def test_heal_parallel_queue(db, make_game):
    """并行治疗通道（裁决 2(1)，佛光第二段"为其操控者的所有角色"）：parallel
    治疗全部目标同批结算——治疗前批次（on_before_heal）全部发出后才统一应用
    治疗（全部 on_before_heal 先于任一 on_heal）。"""
    db.cards[PARALLEL_HEAL] = F.card(
        PARALLEL_HEAL, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=3, parallel=True,
                      target=T(kind="all", pool="friendly_character"))])
    g, pa, pb = _game(make_game)
    pa.health = 25
    pa.shikigami[IDX].health = 1
    pa.shikigami[1].level = 1
    pa.shikigami[1].health = 2
    n = len(g.history)
    play(g, 0, PARALLEL_HEAL)
    assert pa.shikigami[IDX].health == 4 and pa.shikigami[1].health == 5
    assert pa.health == 28
    seg = g.history[n:]
    assert max(i for i, h in enumerate(seg) if h == "on_before_heal") \
        < seg.index("on_heal")


def test_heal_parallel_converted_to_sequential_damage(db, make_game):
    """法界唯心下的并行治疗（裁决 2(1)，佛光）：并行治疗在"治疗前"被转化
    （治疗量置 0 + 入队延时伤害）后不再是并行——衍生伤害事件经延时队列依次
    结算（致死气绝事件穿插于各伤害之间，而非统一到全部伤害之后）。"""
    db.cards[REVERSAL_FORM] = F.card(
        REVERSAL_FORM, shikigami=SID, card_type="form", level=1,
        form_power=5, form_health=6, token=True,
        abilities=[F.block(
            F.Step(op="convert_heal_to_damage"),
            when="on_before_heal",
            condition={"source_side": "friendly", "target_side": "enemy"})])
    db.cards[PARALLEL_HEAL] = F.card(
        PARALLEL_HEAL, shikigami=SID, level=1, token=True,
        steps=[F.Step(op="heal", amount=3, parallel=True,
                      target=T(kind="all", pool="enemy_character"))])
    g, pa, pb = _game(make_game)
    play(g, 0, REVERSAL_FORM)                      # 结附反转形态
    pb.shikigami[0].level = 1
    pb.shikigami[1].level = 1
    pb.shikigami[0].health = 3                     # 转 3 伤致死
    pb.shikigami[1].health = 3                     # 转 3 伤致死
    pb.health = 25
    n = len(g.history)
    play(g, 0, PARALLEL_HEAL)                      # 并行治疗 → 全部转延时伤害
    assert pb.shikigami[0].defeated and pb.shikigami[1].defeated
    assert pb.health == 22                         # 牌手亦转 3 伤
    seg = g.history[n:]
    assert seg.index("on_shikigami_defeated") < max(
        i for i, h in enumerate(seg) if h == "on_damage")  # 依次队列结算


@pytest.mark.parametrize("reason", ["shield", "barrier", "reduction", "override", "cap"])
def test_zero_damage_visual_from_positive_damage(db, make_game, reason):
    """正伤害被防护/减伤/覆写/封顶归零：只发一个 -0，不进入实际伤害规则。"""
    if reason in ("reduction", "override", "cap"):
        step = {
            "reduction": F.Step(op="reduce_damage", amount=3),
            "override": F.Step(op="override_damage", to=0),
            "cap": F.Step(op="cap_damage", to=0),
        }[reason]
        db.shikigami[SID].ability = F.block(
            step, when="on_damage_start", condition={"victim_shikigami": "self"})
    g, pa, pb = _game(make_game)
    source = pa.shikigami[IDX]
    source.keywords.extend(["lifesteal", "lethal"])
    pa.health = 20
    target = pb.shikigami[0]
    if reason == "shield":
        target.shield = 3
    elif reason == "barrier":
        target.one_shot_keywords.append("barrier")
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=IDX))
    g._drain_queue()
    zero = [e for e in g.state.timeline
            if e.get("v") == "damage" and e.get("amount") == 0]
    assert len(zero) == 1
    assert zero[0]["p"] == 1 and zero[0]["s"] == 0
    assert target.health == 4 and not target.defeated
    assert pa.health == 20
    assert "on_damage" not in g.history
    assert "on_heal" not in g.history
    assert "on_shikigami_defeated" not in g.history


@pytest.mark.parametrize("reason", ["original", "immune", "cancel", "redirect", "conversion"])
def test_zero_damage_visual_excludes_non_damage_terminations(db, make_game, reason):
    """原始 0、免疫、终止、转移与转化均不补发 -0。"""
    if reason == "cancel":
        db.shikigami[SID].ability = F.block(
            F.Step(op="cancel_damage"), when="on_after_shield", priority=2,
            condition={"victim_shikigami": "self"})
    elif reason == "redirect":
        db.shikigami[100102].ability = _redirect_self_block(100102)
    g, pa, pb = _game(make_game)
    target = pb.shikigami[0]
    source = pa.shikigami[IDX]
    if reason == "immune":
        target.immunities.append({"kind": "all"})
    elif reason == "redirect":
        pb.shikigami[1].level = 1
    elif reason == "conversion":
        source.keywords.append("damage_to_fragile")
    g.deal_to_shikigami(Ref(player=1, shikigami=0),
                        0 if reason == "original" else 3, Ref(player=0, shikigami=IDX))
    assert not [e for e in g.state.timeline
                if e.get("v") == "damage" and e.get("amount") == 0]


@pytest.mark.parametrize("with_shield", [False, True])
def test_zero_damage_visual_emitted_once_per_event(db, make_game, with_shield):
    """减 3→增 3→减 3，及护甲归零后的后续修正，同一事件都只发一个 -0。"""
    if with_shield:
        db.shikigami[SID].ability = F.block(
            F.Step(op="boost_damage", amount=3),
            F.Step(op="reduce_damage", amount=3),
            when="on_after_shield", condition={"victim_shikigami": "self"})
    else:
        db.shikigami[SID].ability = F.block(
            F.Step(op="reduce_damage", amount=3),
            F.Step(op="boost_damage", amount=3),
            F.Step(op="reduce_damage", amount=3),
            when="on_damage_start", condition={"victim_shikigami": "self"})
    g, pa, pb = _game(make_game)
    if with_shield:
        pb.shikigami[0].shield = 3
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=IDX))
    zero = [e for e in g.state.timeline
            if e.get("v") == "damage" and e.get("amount") == 0]
    assert len(zero) == 1
    assert zero[0]["p"] == 1 and zero[0]["s"] == 0


def test_pre_shield_0_and_before_health_3_event_order(db, make_game):
    """同派系 4 伤先由守护减为 3，再由觉醒面灵气型能力减半向上取整为 2。"""
    db.shikigami[SID].abilities = [
        F.block(F.Step(op="reduce_damage", amount=1), when="on_before_health",
                condition={"victim_shikigami": "self"}),
        F.block(F.Step(op="scale_damage", divisor=2), when="on_before_health_3",
                condition={"victim_shikigami": "self",
                           "faction_relation": {"left": "source", "right": "victim",
                                                "relation": "same"}}),
    ]
    g, pa, pb = _game(make_game)
    target = pa.shikigami[IDX]
    target.base_health = target.health = 20
    events = []
    original_emit = g.emit

    def record_emit(name, **payload):
        if name in {"on_pre_shield_0", "on_pre_shield_1", "on_before_health_3"}:
            events.append(name)
        return original_emit(name, **payload)

    g.emit = record_emit
    g.deal_to_shikigami(Ref(player=0, shikigami=IDX), 4, Ref(player=1, shikigami=0))

    assert target.health == 18
    assert events == ["on_pre_shield_0", "on_pre_shield_1", "on_before_health_3"]


@pytest.mark.parametrize("piercing", [False, True])
def test_before_health_3_after_critical_for_normal_and_piercing(db, make_game, piercing):
    """普通与贯通路径均为 3 暴击至 6、基础减伤至 5、最终减半向上取整至 3。"""
    db.shikigami[SID].abilities = [
        F.block(F.Step(op="reduce_damage", amount=1), when="on_before_health",
                condition={"victim_shikigami": "self"}),
        F.block(F.Step(op="scale_damage", divisor=2), when="on_before_health_3",
                condition={"victim_shikigami": "self"}),
    ]
    g, pa, pb = _game(make_game)
    pa.shikigami[IDX].keywords.append("critical")
    target = pb.shikigami[0]
    target.base_health = target.health = 20

    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=IDX),
                        piercing=piercing)

    assert target.health == 17


def test_pre_shield_0_double_precedes_combat_fragile_conversion(db, make_game):
    """不同派系反击在护甲计算前 0 翻倍，随后仍由毒蚀转化为等量破甲。"""
    db.shikigami[SID].abilities = [F.block(
        F.Step(op="scale_damage", multiplier=2), when="on_pre_shield_0",
        condition={"source_shikigami": "self",
                   "faction_relation": {"left": "source", "right": "victim",
                                        "relation": "different"}},
    )]
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, card_type="combat", token=True,
        steps=[F.Step(op="convert_damage")],
    )
    g, pa, pb = _game(make_game)
    defender = pa.shikigami[IDX]
    attacker = pb.shikigami[1]
    defender.base_health = defender.health = 20
    attacker.base_power = 3
    attacker.base_health = attacker.health = 20
    attacker.level = 1
    attacker.faction = "青岚"
    pb.orb = 9
    pa.combat_index = IDX
    g.state.active = 1

    play(g, 1, 10010251)

    assert (defender.health, defender.shield) == (20, -3)
    assert (attacker.health, attacker.shield) == (20, -6)


@pytest.mark.parametrize("reason", ["piercing_shield", "segmented_protection"])
def test_zero_damage_visual_piercing_and_segmented_protection(db, make_game, reason):
    """贯通护甲归零与森罗之阵分段保护归零均只向原受伤者发一个 -0。"""
    if reason == "segmented_protection":
        db.shikigami[SID].ability = F.block(
            F.Step(op="cap_damage", to="zero_pre_shield"),
            when="on_damage_start", condition={"victim_shikigami": "self"})
    g, pa, pb = _game(make_game)
    target = pb.shikigami[0]
    target.shield = 3
    g.deal_to_shikigami(Ref(player=1, shikigami=0),
                        5 if reason == "segmented_protection" else 3,
                        Ref(player=0, shikigami=IDX), piercing=True)
    zero = [e for e in g.state.timeline
            if e.get("v") == "damage" and e.get("amount") == 0]
    assert len(zero) == 1
    assert zero[0]["p"] == 1 and zero[0]["s"] == 0
    assert target.health == 4 and target.shield == 0


@pytest.mark.parametrize("awakened,relation,outgoing,incoming", [
    (False, "same", 3, 2),
    (False, "different", 4, 3),
    (True, "same", 3, 2),
    (True, "different", 6, 3),
])
def test_real_faction_damage_base_and_awakened_replacement(
        real_game, awakened, relation, outgoing, incoming):
    """正式面灵气基础/觉醒按当前派系增减或缩放伤害，觉醒替换而非叠加基础能力。"""
    game = real_game([100607, 100101, 100103, 100115], check_deck=False)
    pa, pb = F.battle_setup(game, levels={0: 3})
    other = pb.shikigami[1]
    other.faction = "青岚" if relation == "same" else "红莲"
    other.base_health = other.health = 20
    mask = pa.shikigami[0]
    if awakened:
        card = give(game, 0, 10060707)
        game.apply({"op": "play_card", "uid": card.uid, "play_method": "ql"})
    mask.base_health = mask.health = 20

    game.deal_to_shikigami(Ref(player=1, shikigami=1), 3, Ref(player=0, shikigami=0))
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, Ref(player=1, shikigami=1))

    assert other.health == 20 - outgoing
    assert mask.health == 20 - incoming


def test_real_awakened_faction_half_after_guard_and_rounds_up(real_game):
    """觉醒面灵气同派系受伤：4 先由鸮之守护减至 3，再最终减半向上取整为 2。"""
    game = real_game([100607, 100101, 100103, 100115], check_deck=False)
    pa, pb = F.battle_setup(game, levels={0: 3})
    mask = pa.shikigami[0]
    card = give(game, 0, 10060707)
    game.apply({"op": "play_card", "uid": card.uid, "play_method": "ql"})
    mask.base_health = mask.health = 20
    game.attach_invocation("鸮之守护", player=0, target=Ref(player=0, shikigami=0))
    pb.shikigami[1].faction = "青岚"

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 4, Ref(player=1, shikigami=1))

    assert mask.health == 18


def test_real_awakened_faction_double_precedes_combat_fragile(real_game):
    """不同派系攻击在护甲计算前 0 翻倍，再被响应毒蚀转化为等量破甲。"""
    game = real_game([100607, 100128, 100101, 100103], check_deck=False)
    pa, pb = F.battle_setup(game)
    attacker = pb.shikigami[0]
    attacker.level = 3
    pb.orb = 9
    pb.assaults_left = 1
    game.state.active = 1
    card = give(game, 1, 10060707)
    game.apply({"op": "play_card", "uid": card.uid, "play_method": "ql"})
    defender = pa.shikigami[1]
    defender.level = 2
    defender.faction = "红莲"
    defender.base_health = defender.health = 20
    give(game, 0, 10012804)
    move(game, 0, 1)

    game.apply({"op": "assault", "index": 0})

    assert any(item.id == 10012804 for item in pa.graveyard)
    assert (defender.health, defender.shield) == (20, -8)  # 觉醒 4 力量先翻倍至 8
    assert attacker.health == attacker.max_health
    assert attacker.shield == -6  # 鸩基础 2 + 毒蚀响应 4，反击同样转化为破甲


def test_revive_countdown_memo_and_repeat_base_addition(db, make_game):
    """revive 在复活清倒计时前写 memo；repeat 的 memo 次数可与基础一次相加。"""
    cid = 10010173
    db.cards[cid] = F.card(
        cid, shikigami=SID, level=1, token=True, playable_when_defeated=True,
        steps=[
            F.Step(op="revive", memo="revive_before", target=T(kind="self")),
            F.Step(op="repeat", count={"base": 1, "memo": "revive_before"}, steps=[
                F.Step(op="damage", amount=2, target=T(kind="all", pool="self_player")),
            ]),
        ])
    g, pa, _pb = _game(make_game)
    shiki = pa.shikigami[IDX]
    shiki.health = 0
    g.check_defeated(Ref(player=0, shikigami=IDX))
    g._drain_queue()
    shiki.revive_countdown = 2

    play(g, 0, cid)

    assert shiki.in_play
    assert pa.health == 24


def test_recursive_projectile_cycle_is_capped(gdb, monkeypatch):
    """初版鬼使白在双方锁血时互相投射，递归事件必须在统一入口截断。"""
    from core.engine import MAX_EVENT_CHAIN  # noqa: F401  # 由实现引入

    game = F.mk_game(gdb.at_date(20210207),
                     team=[100509, 100101, 100102, 100103], check_deck=False)
    pa, pb = F.battle_setup(game)
    for player in (pa, pb):
        player.orb = 9
        for shiki in player.shikigami:
            shiki.level = 3
    from core import actions
    from core.model import ExecContext

    for pi in (0, 1):
        game.state.active = pi
        ref = Ref(player=pi, shikigami=0)
        actions.ACTIONS["switch_shikigami"](
            game, ExecContext(controller=pi, source=ref),
            targets=[ref], into=10050999, reason="effect")
        game._drain_queue()
        play(game, pi, 10050951)
    for player in (pa, pb):
        player.shikigami[0].ext["min_health_turn"] = True
    monkeypatch.setattr(game.rng, "choice",
                        lambda pool: next(ref for ref in pool if ref.shikigami == 0))
    monkeypatch.setattr("core.engine.MAX_EVENT_CHAIN", 4)

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 1, Ref(player=1, shikigami=0))
    game._drain_queue()

    assert pa.shikigami[0].health >= 1 and pb.shikigami[0].health >= 1
    assert game.history.count("on_card_played") >= 3  # 已进入魂狩递归
    assert game.history.count("on_damage") <= 4
    assert not game.queue
