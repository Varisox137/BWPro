"""卡牌机制测试：目标、等级门、爆能、瞬发、响应、结算模式、召唤、中立、区域、mods。

测试辅助卡使用衍生号段（51+，token=True）——正式卡序号 01-08 已被 base_db 占满。
"""
import pytest

from core import targets as targets_mod
from core.engine import IllegalAction
from core.model import CardInstance, FieldState, Ref, TempGrant
from tests import factories as F
from tests.factories import CHOOSE_ENEMY, give, move, pass_turns, play

T = F.T


def _add_damage_card(db, cid=10010151, amount=3, **kw):
    db.cards[cid] = F.card(cid, steps=[F.dmg(amount)], target=CHOOSE_ENEMY, token=True, **kw)
    return cid


def test_targeted_damage(db, make_game):
    cid = _add_damage_card(db)
    g = make_game()
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert g.state.players[1].shikigami[0].health == 1   # 4 - 3
    assert g.state.players[0].orb == 0
    assert c in g.state.players[0].graveyard


def test_level_gate(db, make_game):
    cid = _add_damage_card(db, level=2)
    g = make_game()
    a = g.state.players[0]
    a.orb = 2
    c = give(g, 0, cid)
    with pytest.raises(IllegalAction):                   # 100101 仅 1 级
        g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    a.shikigami[0].level = 2
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert g.state.players[1].shikigami[0].health == 1


def test_defeated_shikigami_cards_unusable(db, make_game):
    cid = _add_damage_card(db)
    g = make_game()
    a = g.state.players[0]
    a.shikigami[0].health = 0
    g.check_defeated(Ref(player=0, shikigami=0))
    a.orb = 2
    c = give(g, 0, cid)
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})


def test_playable_when_defeated(db, make_game):
    """气绝时可用：与是否响应牌无关，气绝式神的此类牌仍可使用。"""
    cid = _add_damage_card(db, playable_when_defeated=True)
    g = make_game()
    a = g.state.players[0]
    a.shikigami[0].health = 0
    g.check_defeated(Ref(player=0, shikigami=0))
    a.orb = 2
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert g.state.players[1].shikigami[0].health == 1


def test_play_card_orb_refresh_precedes_card_use_and_effect(db, make_game):
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="damage", amount=1, target={"kind": "all", "pool": "enemy_player"})])
    game = make_game()
    player = game.state.players[0]
    player.orb = 3
    card = F.give(game, 0, cid)
    before = len(game.state.timeline)

    game.apply({"op": "play_card", "uid": card.uid})

    entries = game.state.timeline[before:]
    orb_stat = next(entry for entry in entries if entry.get("v") == "stat")
    card_use = next(entry for entry in entries if entry.get("k") == "a")
    damage = next(entry for entry in entries if entry.get("v") == "damage")
    assert orb_stat["r"]["orb"] == 2
    assert entries.index(orb_stat) < entries.index(card_use) < entries.index(damage)


def test_energy_gain_and_spend_emit_timely_stat_snapshots(db, make_game):
    game = make_game()
    player = game.state.players[0]

    game._gain_energy(player, 0, 2)
    gain_stat = next(entry for entry in reversed(game.state.timeline)
                     if entry.get("v") == "stat")
    assert gain_stat["r"]["energy"] == 2
    game._spend_energy(player, 0, 1)
    spend_stat = next(entry for entry in reversed(game.state.timeline)
                      if entry.get("v") == "stat")
    assert spend_stat["r"]["energy"] == 1


def test_burst_method_and_level_override(db, make_game):
    """爆能{2}：加价换强化效果（核心方式 burst + 参数 2）；使用方式可覆盖等级要求。"""
    db.cards[10010151] = F.card(
        10010151, steps=[F.dmg(3)], target=CHOOSE_ENEMY, token=True,
        methods=[F.method("burst", param=2, cost_delta=2, level=2, text="爆能{2}：6 伤",
                          effects=F.block(F.dmg(6), when="on_play", mode="atomic"))])
    g = make_game()
    a = g.state.players[0]
    a.orb = 3
    c = give(g, 0, 10010151)
    with pytest.raises(IllegalAction):                   # 爆能要求 2 级，当前 1 级
        g.apply({"op": "play_card", "uid": c.uid, "play_method": "burst",
                 "target": Ref(player=1, shikigami=0)})
    a.shikigami[0].level = 2
    g.apply({"op": "play_card", "uid": c.uid, "play_method": "burst",
             "target": Ref(player=1, shikigami=0)})
    assert g.state.players[1].shikigami[0].defeated is True  # 4 - 6，气绝
    assert a.orb == 0                                        # 1 + 2（爆能）= 3 费


def test_fast_keyword(db, make_game):
    """瞬发：每（半）回合各自第一张免费，第二张起照常。"""
    cid = _add_damage_card(db, amount=1, keywords=["fast"])
    g = make_game()
    a = g.state.players[0]
    c1, c2 = give(g, 0, cid), give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c1.uid, "target": Ref(player=1, shikigami=0)})
    assert a.orb == 1                                      # 第一张免费
    g.apply({"op": "play_card", "uid": c2.uid, "target": Ref(player=1, shikigami=0)})
    assert a.orb == 0                                      # 第二张正常付费


def _add_guard(db, cid=10010251, **kw):
    """响应守护：被出击时 insert 给被击方 2 甲。"""
    defaults = dict(
        cost=1, keywords=["trigger"], token=True,
        when="on_before_assault",
        block_kw={"timing": "insert",
                  "condition": {"victim_side": "friendly", "victim_kind": "shikigami"},
                  "mode": "atomic"},
        steps=[F.Step(op="gain_shield", amount=2, target=T(kind="context", key="victim"))],
    )
    defaults.update(kw)
    db.cards[cid] = F.card(cid, shikigami=100102, **defaults)
    return cid


def test_trigger_fast_at_zero_orb(db, make_game):
    """响应 + 瞬发：敌方回合 0 鬼火仍可免费触发（第一张瞬发）。"""
    cid = _add_guard(db, keywords=["trigger", "fast"])
    g = make_game()
    for p in g.state.players:
        p.hand.clear()
    a = g.state.players[0]
    a.shikigami[1].level = 1                               # 响应也须满足等级要求
    g.apply({"op": "debug_move", "args": {"player": 0, "index": 0}})
    give(g, 0, cid)
    g.apply({"op": "end_turn"})
    a.orb = 0                                              # 0 火
    g.apply({"op": "assault", "index": 0})                 # B 3 攻撞 A 0 号（3/4）
    a0 = a.shikigami[0]
    assert a0.health == 3                                  # 3 - 2(守护甲) = 1 → 4 - 1 = 3
    assert a0.shield == 0
    assert a.orb == 0                                      # 瞬发响应免费
    assert a.fast_used is True
    i_atk = g.history.index("on_before_assault")
    assert g.history.index("on_trigger") < g.history.index("on_damage", i_atk)


def test_trigger_requires_shikigami_level(db, make_game):
    """响应其余要求照常：对应式神等级不足则不触发。"""
    cid = _add_guard(db, level=2)
    g = make_game()
    for p in g.state.players:
        p.hand.clear()
    a = g.state.players[0]
    a.shikigami[1].level = 1                               # 守护要求 2 级
    g.apply({"op": "debug_move", "args": {"player": 0, "index": 0}})
    give(g, 0, cid)
    g.apply({"op": "end_turn"})
    g.apply({"op": "assault", "index": 0})
    assert a.shikigami[0].health == 1                      # 守护未触发：4 - 3
    assert "on_trigger" not in g.history


def test_response_different_timings_each_one(db, make_game):
    """不同时机=不同空闲点（原版"每空闲点限一张"）：同一指令内的不同时机
    （出击宣言时 insert / 受伤后 queue）可各响应一张。"""
    _add_guard(db, cid=10010251)                           # 出击宣言时（insert）：+2 甲
    db.cards[10010252] = F.card(                           # 受伤后（queue）：+2 甲
        10010252, shikigami=100102, cost=1, keywords=["trigger"], token=True,
        when="on_damage",
        block_kw={"timing": "queue",
                  "condition": {"victim_side": "friendly", "victim_kind": "shikigami"},
                  "mode": "atomic"},
        steps=[F.Step(op="gain_shield", amount=2, target=T(kind="context", key="victim"))])
    g = make_game()
    for p in g.state.players:
        p.hand.clear()
    a = g.state.players[0]
    a.shikigami[1].level = 1
    g.apply({"op": "debug_move", "args": {"player": 0, "index": 0}})
    give(g, 0, 10010251)
    give(g, 0, 10010252)
    g.apply({"op": "end_turn"})
    a.orb = 2
    g.apply({"op": "assault", "index": 0})                 # B 3 攻撞 A 0 号（3/4）
    a0 = a.shikigami[0]
    assert a0.health == 3                                  # 宣言时 2 甲吸收 → 4 - 1 = 3
    assert a0.shield == 2                                  # 受伤后的第二张响应同样结算
    assert a.orb == 0                                      # 两张各付 1 火
    assert g.history.count("on_trigger") == 2
    assert g.history.count("on_card_played") == 2


def test_interleaved_vs_atomic(db, make_game):
    """多段效果：interleaved 允许步骤之间插入其它结算，atomic 不允许。"""
    # 两段卡：伤害 → 抽牌；防守方响应（queue）：受击后得甲
    db.cards[10010151] = F.card(
        10010151, cost=2, steps=[F.dmg(2), F.Step(op="draw", count=1)],
        target=CHOOSE_ENEMY, token=True, block_kw={"mode": "interleaved"})
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, keywords=["trigger"], token=True, when="on_damage",
        block_kw={"timing": "queue", "condition": {"victim_side": "friendly"}, "mode": "atomic"},
        steps=[F.Step(op="gain_shield", amount=2, target=T(kind="context", key="victim"))])

    def run(mode_kw):
        db.cards[10010151].effects.mode = mode_kw
        g = make_game()
        for p in g.state.players:
            p.hand.clear()
        a, b = g.state.players
        a.shikigami[0].level = 1
        b.shikigami[1].level = 1
        a.orb = 2
        b.orb = 1
        c = give(g, 0, 10010151)
        give(g, 1, 10010251)
        g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=1)})
        return g

    g = run("interleaved")
    i_dmg = g.history.index("on_damage")
    i_resp = g.history.index("on_trigger")
    i_draw = g.history.index("on_draw", i_dmg)
    assert i_dmg < i_resp < i_draw                          # 响应夹在两段之间

    g2 = run("atomic")
    i_dmg2 = g2.history.index("on_damage")
    i_resp2 = g2.history.index("on_trigger")
    i_draw2 = g2.history.index("on_draw", i_dmg2)
    assert i_dmg2 < i_draw2 < i_resp2                       # 响应推迟到整卡结算完


@pytest.mark.parametrize("mode,expected", [
    ("atomic", ["on_damage", "on_damage", "on_draw", "on_draw"]),
    ("interleaved", ["on_damage", "on_draw", "on_damage", "on_draw"]),
])
def test_repeat_mode_controls_inter_round_queue_drain(db, make_game, mode, expected):
    """repeat 默认整体重复；interleaved 则每轮子步骤组后排水，再进入下一轮。"""
    db.cards[10010151] = F.card(
        10010151, cost=0, target=CHOOSE_ENEMY, token=True, block_kw={"mode": "atomic"},
        steps=[F.Step(op="repeat", count=2, mode=mode, steps=[
            F.Step(op="damage", amount=1),
        ])])
    db.shikigami[100102].ability = F.block(
        F.Step(op="draw", count=1), when="on_damage", timing="queue")
    game = make_game()
    F.set_level(game, 1, 1)
    card = give(game, 0, 10010151)
    start = len(game.history)

    game.apply({"op": "play_card", "uid": card.uid,
                "target": Ref(player=1, shikigami=1)})

    observed = [name for name in game.history[start:]
                if name in {"on_damage", "on_draw"}]
    assert observed == expected


def _add_wall(db):
    """召唤物墙：0/3。"""
    db.shikigami[10010199] = F.shiki(10010199, kind="summon", power=0, health=3)
    db.cards[10010151] = F.card(10010151, token=True,
                                steps=[F.Step(op="summon", shikigami=10010199)])


def test_summon_enters_combat_zone(db, make_game):
    """召唤物：生成即视为移动进入战斗区（原驻留者退回准备区），进场 1 级。"""
    _add_wall(db)
    g = make_game()
    a = g.state.players[0]
    a.orb = 1
    g.apply({"op": "debug_move", "args": {"player": 0, "index": 0}})                    # 0 号先占战斗区
    g.apply({"op": "play_card", "uid": give(g, 0, 10010151).uid})
    wall = a.shikigami[4]
    assert wall.kind == "summon" and wall.in_play and wall.level == 1
    assert wall.home_slot is None                          # 召唤物无准备区编号
    assert a.combat_index == 4                             # 召唤物进入战斗区
    assert a.shikigami[0].defeated is False                # 原驻留者退回（未离场）
    with pytest.raises(IllegalAction):
        g.apply({"op": "upgrade", "index": 4})             # 召唤物不可升级


def test_combat_summon_stays_and_move_despawns(db, make_game):
    """战斗区召唤物在己方回合开始不退回（仅非召唤物移回）；被移动则直接离场（非气绝）。"""
    _add_wall(db)
    g = make_game()
    a = g.state.players[0]
    a.orb = 1
    g.apply({"op": "play_card", "uid": give(g, 0, 10010151).uid})
    wall = a.shikigami[4]
    assert a.combat_index == 4
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})                            # A 回合开始：召唤物不退回
    assert wall.despawned is False and a.combat_index == 4
    g.apply({"op": "debug_move", "args": {"player": 0, "index": 4}})                    # 移动战斗区召唤物 → 直接离场
    assert wall.despawned is True
    assert a.combat_index is None
    assert wall.revive_countdown == 0                      # 非气绝：不进复活流程


def test_summon_resummon_is_fresh_entity(db, make_game):
    """同名召唤物再召是新实体：不继承上次在场时获得的永久增减益（keep_buffs 说法
    不存在，维护者定案）；跨召唤的增益由 stat_aura ids_power scope=game 牌手光环
    承担（光环再召仍生效，见 test_stat_aura_ids_power）。本测试同场验证两点。"""
    _add_wall(db)
    db.cards[10010152] = F.card(
        10010152, token=True, steps=[F.Step(op="buff_power", amount=2, perm=True,
                                            target=T(kind="all", pool="friendly_shikigami"))])
    db.cards[10010155] = F.card(
        10010155, token=True, steps=[F.Step(op="stat_aura", kind="ids_power",
                                            ids=[10010199], power=1, scope="game",
                                            target=T(kind="self"))])
    _add_damage_card(db, cid=10010153, amount=3)
    g = make_game()
    a = g.state.players[0]
    a.orb = 3
    g.apply({"op": "play_card", "uid": give(g, 0, 10010151).uid})
    wall = a.shikigami[4]
    g.apply({"op": "play_card", "uid": give(g, 0, 10010152).uid})
    assert wall.perm_power == 2 and wall.eff_power == 2
    g.apply({"op": "play_card", "uid": give(g, 0, 10010155).uid})
    assert wall.eff_power == 3                           # 光环 +1 即时生效
    # 击杀：离场（不留下任何继承记账）
    g.apply({"op": "end_turn"})
    b = g.state.players[1]
    b.orb = 2
    g.apply({"op": "play_card", "uid": give(g, 1, 10010153).uid,
             "target": Ref(player=0, shikigami=4)})
    assert wall.despawned is True and wall.revive_countdown == 0
    # 再召：新实体——永久增益不继承，但牌手光环仍生效
    g.apply({"op": "end_turn"})
    a.orb = 2
    g.apply({"op": "play_card", "uid": give(g, 0, 10010151).uid})
    wall2 = a.shikigami[5]
    assert wall2.perm_power == 0
    assert wall2.eff_power == 1                          # 仅 stat_aura 光环 +1


def test_zero_damage_aborts_resolution(db, make_game):
    """伤害值 ≤0：终止结算——不扣血、不触发受伤后时机；护甲正常抵扣消耗。"""
    _add_damage_card(db, cid=10010154, amount=0)
    g = make_game()
    b = g.state.players[1]
    g.apply({"op": "play_card", "uid": give(g, 0, 10010154).uid,
             "target": Ref(player=1, shikigami=0)})
    assert b.shikigami[0].health == 4
    assert "on_damage" not in g.history                    # 0 伤害不产生伤害事件
    _add_damage_card(db, cid=10010155, amount=2)
    b.shikigami[0].shield = 3
    g.state.players[0].orb = 1
    g.apply({"op": "play_card", "uid": give(g, 0, 10010155).uid,
             "target": Ref(player=1, shikigami=0)})
    assert b.shikigami[0].shield == 1                      # 护甲正常抵扣 2 点
    assert b.shikigami[0].health == 4
    assert "on_damage" not in g.history                    # 完全吸收：不触发受伤后时机


def test_neutral_card(db, make_game):
    """中立牌：无从属式神、无等级，可正常使用。"""
    db.cards[19990001] = F.card(19990001, shikigami=None, steps=[F.Step(op="draw", count=1)])
    g = make_game()
    a = g.state.players[0]
    c = give(g, 0, 19990001)
    before = len(a.hand)
    g.apply({"op": "play_card", "uid": c.uid})
    assert len(a.hand) == before                           # 用 1 抽 1
    assert a.orb == 0


def test_cost_delta_mod(db, make_game):
    """实例修饰：同名卡可因 mods 而不同（此例降费）。"""
    cid = _add_damage_card(db, cost=2)
    g = make_game()
    a = g.state.players[0]
    a.orb = 1
    c = give(g, 0, cid)
    c.mods["cost_delta"] = -1
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert a.orb == 0


def test_temp_buff_cleared_on_defeat_not_turn_end(db, make_game):
    """临时/永久的区分 = 气绝后复活能否保留：临时修正回合结束不清除，气绝时清除。"""
    db.cards[10010151] = F.card(
        10010151, token=True, steps=[F.Step(op="buff_power", amount=2, perm=True, target=T(kind="self"))])
    db.cards[10010152] = F.card(
        10010152, token=True, steps=[F.Step(op="buff_power", amount=2, target=T(kind="self"))])
    g = make_game()
    a = g.state.players[0]
    a.orb = 2
    g.apply({"op": "play_card", "uid": give(g, 0, 10010151).uid})
    g.apply({"op": "play_card", "uid": give(g, 0, 10010152).uid})
    s = a.shikigami[0]
    assert s.eff_power == 7                                # 3 + 2永 + 2临
    g.apply({"op": "end_turn"})                            # 回合结束：临时修正保留
    assert s.eff_power == 7
    s.health = 0
    g.check_defeated(Ref(player=0, shikigami=0))           # 气绝：临时修正清除
    assert s.temp_power == 0 and s.perm_power == 2
    assert s.eff_power == 5                                # 复活后为 3 + 2永


def test_game_config_override(db, make_game):
    """玩家级 config 可覆盖对局级 GameConfig：此处测试 orb_per_turn 覆盖。"""
    g = make_game()
    a = g.state.players[0]
    a.config["orb_per_turn"] = 3
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})                            # A 第 2 回合开始
    assert a.orb == 3


def test_move_card_to_custom_zone(db, make_game):
    """move_card 支持任意区域：把牌从放逐区 exiled 打回战场。"""
    cid = _add_damage_card(db)
    g = make_game()
    a = g.state.players[0]
    c = give(g, 0, cid)
    g.move_card(a, c, "exiled")
    assert c not in a.hand
    g.apply({"op": "play_card", "uid": c.uid, "play_from": "exiled",
             "target": Ref(player=1, shikigami=0)})
    assert g.state.players[1].shikigami[0].health == 1


def test_form_changes_base_stats(db, make_game):
    """形态牌结附后替换式神基础身材，当前生命重置为新的生命上限；该牌离开手牌/区域。"""
    db.cards[10010151] = F.card(10010151, card_type="form", level=1,
                                form_power=5, form_health=7, token=True)
    g = make_game()
    a = g.state.players[0]
    s = a.shikigami[0]
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid})
    assert s.base_power == 5 and s.base_health == 7
    assert s.health == 7 and s.max_health == 7
    assert s.form is c
    assert c not in a.hand
    assert c not in a.graveyard


def test_form_replaces_old_form(db, make_game):
    """重复结附形态：先消灭旧形态（进墓地），再结附新形态并更新身材。"""
    db.cards[10010151] = F.card(10010151, card_type="form", level=1,
                                form_power=5, form_health=7, token=True)
    db.cards[10010152] = F.card(10010152, card_type="form", level=1,
                                form_power=1, form_health=10, token=True)
    g = make_game()
    a = g.state.players[0]
    s = a.shikigami[0]
    c1 = give(g, 0, 10010151)
    c2 = give(g, 0, 10010152)
    g.apply({"op": "play_card", "uid": c1.uid})
    a.orb = 1
    g.apply({"op": "play_card", "uid": c2.uid})
    assert s.base_power == 1 and s.base_health == 10
    assert s.form is c2
    assert c1 in a.graveyard  # 旧形态被消灭后进入墓地


def test_form_destroyed_on_defeat(db, make_game):
    """式神气绝时，当前结附的形态牌被消灭并恢复基础身材。"""
    db.cards[10010151] = F.card(10010151, card_type="form", level=1,
                                form_power=5, form_health=3, token=True)
    db.cards[10010152] = F.card(10010152, steps=[F.dmg(4)],
                                target=T(kind="choose", pool="friendly_shikigami"), token=True)
    g = make_game()
    a = g.state.players[0]
    s = a.shikigami[0]
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid})
    c2 = give(g, 0, 10010152)
    a.orb = 1
    g.apply({"op": "play_card", "uid": c2.uid, "target": Ref(player=0, shikigami=0)})
    assert s.defeated is True
    assert c in a.graveyard
    assert s.base_power == 3 and s.base_health == 4  # 恢复为式神原本身材


def test_form_level_requirement(db, make_game):
    """形态牌同样受所属式神等级限制。"""
    db.cards[10010151] = F.card(10010151, card_type="form", level=2,
                                form_power=5, form_health=7, token=True)
    g = make_game()
    a = g.state.players[0]
    c = give(g, 0, 10010151)
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": c.uid})
    a.shikigami[0].level = 2
    g.apply({"op": "play_card", "uid": c.uid})
    assert a.shikigami[0].base_power == 5


def test_zero_cost_card_playable_at_zero_orb(db, make_game):
    """不消耗鬼火：cost=0 的卡牌可在 0 鬼火时使用。"""
    db.cards[10010151] = F.card(10010151, cost=0, token=True)
    g = make_game()
    a = g.state.players[0]
    a.orb = 0
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid})
    assert a.orb == 0
    assert c in a.graveyard


def test_play_events_and_zones(db, make_game):
    """各类型卡牌打出后均发出 on_card_played，并进入正确区域/状态。"""
    db.cards[10010151] = F.card(10010151, token=True)                                    # 法术
    db.cards[10010152] = F.card(10010152, card_type="combat", steps=[], token=True)      # 战斗牌
    db.cards[10010153] = F.card(10010153, card_type="form", form_power=3, form_health=5,
                                token=True)                                              # 形态
    db.cards[10010154] = F.card(10010154, level=3, subtype="awaken", steps=[], token=True)  # 觉醒
    g = make_game()
    a = g.state.players[0]
    s = a.shikigami[0]
    s.level = 3                            # 满足觉醒牌等级
    a.orb = 10

    spell = give(g, 0, 10010151)
    combat = give(g, 0, 10010152)
    form = give(g, 0, 10010153)
    awaken = give(g, 0, 10010154)

    for card, in_graveyard, attached_form in (
        (spell, True, None),
        (combat, True, None),
        (form, False, form),
        (awaken, True, form),   # 觉醒是法术，不会替换已结附的形态
    ):
        before = len(g.history)
        g.apply({"op": "play_card", "uid": card.uid})
        assert "on_card_played" in g.history[before:]
        assert (card in a.graveyard) is in_graveyard
        assert s.form is attached_form


# ==========================================================================
# 凤凰火/山童底层：orb_ge 条件 / on_card_played 使用位置 payload /
# enemy_bench 池 / perm_power 快照 / power_override 力量覆写
# ==========================================================================

def test_orb_ge_condition(db, make_game):
    """{orb_ge: n}：控制者当前鬼火 ≥ n 才执行该步（step 级条件）。"""
    cid = 10010155
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="damage", amount=3, target=T(kind="all", pool="enemy_player"),
               condition={"orb_ge": 2})])
    g = make_game()                       # A 先手第 1 回合：鬼火 1，付费后 0
    g.state.players[1].shield = 0
    F.play(g, 0, cid)
    assert g.state.players[1].health == 30  # 条件不满足：空操作
    g = make_game()
    g.state.players[0].orb = 5
    g.state.players[1].shield = 0
    F.play(g, 0, cid)                     # 付费后 4 ≥ 2
    assert g.state.players[1].health == 27


def _played_payloads(g):
    """on_card_played 事件 payload 采集（spy 包装 emit）。"""
    seen = []
    orig = g.emit

    def spy(name, **kw):
        if name == "on_card_played":
            seen.append(kw)
        return orig(name, **kw)
    g.emit = spy
    return seen


def test_on_card_played_play_from_payload(db, make_game):
    """on_card_played 携带 play_from/play_method/triggered（主动使用：hand/active）。"""
    cid = _add_damage_card(db, 10010156)
    g = make_game()
    seen = _played_payloads(g)
    F.play(g, 0, cid, target=Ref(player=1, shikigami=0))
    assert seen[-1]["play_from"] == "hand"
    assert seen[-1]["play_method"] is None
    assert seen[-1]["triggered"] == "active"


def test_on_card_played_play_method_payload(db, make_game):
    """使用方式 id 随 on_card_played payload 发出。"""
    cid = 10010157
    db.cards[cid] = F.card(cid, steps=[F.dmg(3)], target=CHOOSE_ENEMY, token=True,
                           methods=[F.method("burst", param=2)])
    g = make_game()
    seen = _played_payloads(g)
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid, "play_method": "burst",
             "target": Ref(player=1, shikigami=0)})
    assert seen[-1]["play_method"] == "burst"
    assert seen[-1]["triggered"] == "active"


def test_on_card_played_response_payload(db, make_game):
    """响应使用：triggered=response（play_from 仍为 hand）。"""
    cid = 10010158
    db.cards[cid] = F.card(cid, keywords=["trigger"], token=True, cost=0,
                           when="on_before_assault",
                           steps=[F.dmg(1, T(kind="all", pool="enemy_player"))])
    g = make_game()
    seen = _played_payloads(g)
    give(g, 1, cid)
    g.state.players[0].orb = 1
    g.apply({"op": "assault", "index": 0})
    assert seen[-1]["triggered"] == "response"
    assert seen[-1]["play_from"] == "hand"
    animation = next(entry for entry in reversed(g.state.timeline) if entry.get("k") == "a")
    assert animation["r"] is True


def test_enemy_bench_pool(db, make_game):
    """enemy_bench：敌方在场且不在战斗区的式神（战斗区驻留者被排除）。"""
    g = make_game()
    for s in g.state.players[1].shikigami:
        s.level = 1
    refs = targets_mod.pool_refs(g, "enemy_bench", 0)
    assert [r.shikigami for r in refs] == [0, 1, 2, 3]   # 战斗区为空：全部在场式神
    move(g, 1, 0)
    refs = targets_mod.pool_refs(g, "enemy_bench", 0)
    assert [r.shikigami for r in refs] == [1, 2, 3]      # 战斗区驻留者除外


def test_perm_power_snapshot(db, make_game):
    """{perm_power: "self"}：按来源式神当前永久力量修正快照增伤（崩山两步各自加）。"""
    BUFF = 10010159
    db.cards[BUFF] = F.card(BUFF, token=True, steps=[
        F.Step(op="buff_power", amount=2, perm=True, target=T(kind="self"))])
    db.cards[10010160] = F.card(10010160, token=True, steps=[
        F.Step(op="damage", amount={"perm_power": "self", "base": 4},
               target=T(kind="all", pool="enemy_player")),
        F.Step(op="damage", amount={"perm_power": "self", "base": 1},
               target=T(kind="all", pool="enemy_player"))])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    F.play(g, 0, BUFF)                    # 永久力量 +2
    F.play(g, 0, 10010160)
    assert pb.health == 21                # (4+2) + (1+2) = 9
    g = make_game()                       # 负面对照：无永久力量修正仅基础值
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    F.play(g, 0, 10010160)
    assert pb.health == 25                # 4 + 1 = 5


def test_power_override_zeroes_attack(db, make_game):
    """power_override：力量视为 0（覆盖基础+永久+临时+战力层）；攻击造成 0 伤害。
    全卡盘点(3)：光环类增减益（dyn_power 动态光环/灵咒结附层）不被覆写。"""
    db.cards[10010161] = F.card(10010161, token=True, steps=[
        F.Step(op="power_override", target=T(kind="self"))])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    s = pa.shikigami[0]
    s.perm_power = 3
    F.play(g, 0, 10010161)
    assert s.eff_power == 0               # 永久 +3 也被覆写
    s.ext["dyn_power"] = 2                # 光环类力量（stat_aura 缓存通道）不被覆写
    assert s.eff_power == 2
    s.ext["dyn_power"] = 0
    move(g, 1, 0)
    pa.orb = 1
    g.apply({"op": "assault", "index": 0})
    assert pb.shikigami[0].health == 4    # 0 力量攻击无伤害
    assert s.health == 1                  # 反击照常（4-3）


def test_power_override_clear_conditions(db, make_game):
    """power_override 的清除条件：on=False 主动解除；气绝时自动清除；
    形态离场时随形态清除（基础身材恢复）。"""
    db.cards[10010161] = F.card(10010161, token=True, steps=[
        F.Step(op="power_override", target=T(kind="self"))])
    db.cards[10010162] = F.card(10010162, token=True, steps=[
        F.Step(op="power_override", on=False, target=T(kind="self"))])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    s = pa.shikigami[0]
    F.play(g, 0, 10010161)
    assert s.eff_power == 0
    F.play(g, 0, 10010162)
    assert s.eff_power == 3               # on=False 解除覆写
    F.play(g, 0, 10010161)
    s.health = 0
    g.check_defeated(Ref(player=0, shikigami=0), source=None, reason="伤害")
    assert s.defeated
    assert not s.ext.get("power_zero")    # 气绝时清除

    # 形态离场时覆写自动清除（基础身材恢复）
    db.cards[10010163] = F.card(10010163, card_type="form", form_power=5,
                                form_health=6, token=True)
    db.cards[10010164] = F.card(10010164, token=True, steps=[
        F.Step(op="destroy_form", target=T(kind="self"))])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    s = pa.shikigami[0]
    F.play(g, 0, 10010163)                # 结附形态：基础力量 5
    assert s.eff_power == 5
    F.play(g, 0, 10010161)
    assert s.eff_power == 0
    F.play(g, 0, 10010164)                # 消灭形态
    assert s.form is None
    assert s.eff_power == 3               # 覆写随形态离场清除


# ==========================================================================
# 力量历史峰值 / 牌手级持久监听
# ==========================================================================

def _power_cards(db):
    """合成力量增益卡：临时 +2 / 攻击后到期强化 +3 / 永久 +1。"""
    c1, c2, c3 = 10010171, 10010172, 10010173
    db.cards[c1] = F.card(c1, shikigami=100101, token=True,
                          steps=[F.Step(op="buff_power", amount=2, target=F.T(kind="self"))])
    db.cards[c2] = F.card(c2, shikigami=100101, token=True,
                          steps=[F.Step(op="attack_buff", power=3, target=F.T(kind="self"))])
    db.cards[c3] = F.card(c3, shikigami=100101, token=True,
                          steps=[F.Step(op="buff_power", amount=1, perm=True,
                                        target=F.T(kind="self"))])
    return c1, c2, c3


def test_max_power_peak_record(db, make_game):
    """力量历史峰值 ext["max_power"]：临时/永久力量增减与攻击强化施加处更新（只增），
    跨气绝保留不重置。"""
    buff_cid, atk_cid, perm_cid = _power_cards(db)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    a = pa.shikigami[0]
    assert a.ext["max_power"] == 3  # 初始 = 基础力量
    play(g, 0, buff_cid)  # 临时 +2
    assert a.ext["max_power"] == 5
    play(g, 0, atk_cid)  # 攻击后到期强化 +3
    assert a.ext["max_power"] == 8
    play(g, 0, perm_cid)  # 永久 +1
    assert a.ext["max_power"] == 9
    a.health = 0
    g.check_defeated(Ref(player=0, shikigami=0))  # 气绝清除临时修正
    assert a.eff_power == 4
    assert a.ext["max_power"] == 9  # 峰值跨气绝保留
    a.revive_countdown = 1
    pass_turns(g, 2)
    assert not a.defeated
    assert a.ext["max_power"] == 9  # 复活后仍保留


def _aura_cards(db):
    """合成牌手级监听登记卡（player_aura：用牌后 ext 计数 +1，once_key 防叠加）。"""
    cid = 10010174
    db.cards[cid] = F.card(cid, shikigami=100101, token=True, steps=[F.Step(
        op="player_aura", when="on_card_played", once_key="test_aura",
        steps=[{"op": "bump_ext", "key": "aura_proc",
                "target": {"kind": "all", "pool": "self_player"}}])])
    return cid, 10010201  # 空白卡（1 级，属 100102）


def test_player_aura_game_scope(db, make_game):
    """牌手级"本局游戏"持久监听（player_aura）：事件触发即结算、不限次数、
    once_key 防重复登记、跨气绝保留、回合开始不清除。"""
    aura_cid, blank_cid = _aura_cards(db)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    pa.shikigami[1].level = 1
    play(g, 0, aura_cid)  # 登记；本次使用的 on_card_played 也触发
    assert pa.ext.get("aura_proc") == 1
    play(g, 0, aura_cid)  # once_key：不重复登记，仍只触发一次
    assert pa.ext.get("aura_proc") == 2
    play(g, 0, blank_cid)
    assert pa.ext.get("aura_proc") == 3
    a0 = pa.shikigami[0]
    a0.health = 0
    g.check_defeated(Ref(player=0, shikigami=0))  # 来源式神气绝
    play(g, 0, blank_cid)  # 跨气绝保留：牌手级监听不受影响
    assert pa.ext.get("aura_proc") == 4
    pass_turns(g, 2)
    pa.orb = 9
    play(g, 0, blank_cid)  # 跨回合不清除
    assert pa.ext.get("aura_proc") == 5


def test_player_aura_and_delayed_source_metadata(db, make_game):
    """牌手能力携带来源卡 id、名称与原文，GUI 无需从效果 op 反推展示文本。"""
    aura_cid, _blank_cid = _aura_cards(db)
    db.cards[aura_cid].name = "测试光环来源"
    db.cards[aura_cid].text = "测试光环原文。"
    delayed_cid = 10010175
    db.cards[delayed_cid] = F.card(
        delayed_cid, name="测试延迟来源", text="测试延迟原文。", token=True,
        steps=[F.Step(op="delay_grant", when="on_draw", bind="player", secret=True,
                      steps=[{"op": "draw", "count": 1}])])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, aura_cid)
    play(g, 0, delayed_cid)
    aura = pa.auras[0]
    assert (aura["origin"], aura["source_name"], aura["text"]) == (
        aura_cid, "测试光环来源", "测试光环原文。")
    delayed = pa.delayed[0]
    assert (delayed["origin"], delayed["source_name"], delayed["text"]) == (
        delayed_cid, "测试延迟来源", "测试延迟原文。")
    assert delayed["secret"] is True


def test_player_ability_display_order_and_stack_count(db, make_game):
    """永久卡牌光环按来源聚合层数，并保留首次进场顺序。"""
    first, second = 10010191, 10010192
    db.cards[first] = F.card(first, token=True, steps=[
        F.Step(op="card_aura", tag="test", damage_boost=1, scope="game")])
    db.cards[second] = F.card(second, token=True, steps=[
        F.Step(op="player_aura", when="on_draw", once_key="display_unique",
               steps=[{"op": "draw", "count": 1}])])
    g = make_game()
    g.current.orb = 99
    F.play(g, 0, first)
    F.play(g, 0, second)
    F.play(g, 0, first)
    F.play(g, 0, second)  # 不可叠加监听重复登记不增加层数
    entries = g.current.ability_displays
    assert [(entry["origin"], entry["count"]) for entry in entries] == [
        (first, 2), (second, 1)]
    assert [entry["stackable"] for entry in entries] == [True, False]
    assert entries[0]["seq"] < entries[1]["seq"]


def test_player_ability_display_excludes_non_player_or_temporary(db, make_game):
    """回合/形态/能力绑定及四领主派系光环不进入牌手永久能力队列。"""
    turn, form, faction = 10010193, 10010194, 10010195
    db.cards[turn] = F.card(turn, token=True, steps=[
        F.Step(op="player_aura", when="on_draw", scope="turn", steps=[])])
    db.cards[form] = F.card(form, token=True, card_type="form", steps=[
        F.Step(op="card_aura", tag="test", damage_boost=1, scope="form")])
    db.cards[faction] = F.card(faction, token=True, steps=[
        F.Step(op="stat_aura", kind="friendly_faction", scope="game",
               faction="红莲", power=1, health=1)])
    g = make_game()
    g.current.orb = 99
    for cid in (turn, form, faction):
        F.play(g, 0, cid)
    assert g.current.ability_displays == []


def test_player_delayed_card_id_only_keeps_legacy_unique_origin(db, make_game):
    """card_id-only 上下文仅补展示来源，不把展示回退用于 unique 的规则 origin。"""
    from core.model import ExecContext

    first_cid, second_cid = 10010176, 10010177
    db.cards[first_cid] = F.card(first_cid, name="首个游离来源", text="首段原文。", token=True)
    db.cards[second_cid] = F.card(second_cid, name="后续游离来源", text="后续原文。", token=True)
    g = make_game()
    pa = g.state.players[0]
    step = F.Step(op="delay_grant", when="on_draw", bind="player", unique=True,
                  steps=[{"op": "draw", "count": 1}])
    g._run_step(step, ExecContext(controller=0, card_id=first_cid))
    g._run_step(step, ExecContext(controller=0, card_id=second_cid))
    assert len(pa.delayed) == 1
    delayed = pa.delayed[0]
    assert delayed["origin"] is None
    assert (delayed["source_name"], delayed["text"]) == ("后续游离来源", "后续原文。")


# ==========================================================================
# 真实数据：本回合通道（武士之笛/鼓舞）/ 峰值差值（断臂）/ 豪焰牌手光环
# 队伍派系均 ≤2；0 号位开局自动 1 级（茨木对局开始批次基础能力已 perm+1）。
# ==========================================================================

# 以下队伍含未加入式神（纸人武士/天邪鬼军团）作测试棋子，
# real_game 调用处均传 check_deck=False 跳过构筑校验。
ZR_TEAM = [100001, 100103, 100002, 100105]   # 纸人武士主力
CM_TEAM2 = [100103, 100001, 100002, 100105]  # 茨木童子主力
TX_TEAM = [100002, 100103, 100001, 100105]   # 天邪鬼军团主力


def test_turn_scoped_buff_expires(real_game):
    """武士之笛：己方全体本回合 +1 力量（scope=turn），己方回合开始时清除；
    历史峰值 max_power 只增不回落。"""
    g = real_game(ZR_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g)
    s = pa.shikigami[0]                        # 纸人武士 3/4
    play(g, 0, 10000102)                       # 武士之笛（瞬发，全队本回合 +1）
    assert s.temp_power == 1
    assert s.ext["max_power"] == 4
    pass_turns(g, 2)                           # 己方下回合开始：回合通道清除
    assert s.temp_power == 0
    assert s.ext["max_power"] == 4             # 峰值记账保留


def test_inspire_aura_boosts_effect_damage_this_turn(real_game):
    """鼓舞：牌手级监听（scope=turn 可叠加）使天邪鬼军团本回合非战斗伤害 +1。"""
    g = real_game(TX_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g)
    play(g, 0, 10000202)                       # 鼓舞（瞬发）
    assert len(pa.auras) == 1
    play(g, 0, 10000201)                       # 燃烧：敌方全体 1 + 1 = 2 伤
    assert [s.health for s in pb.shikigami] == [3, 2, 2, 2]
    pass_turns(g, 2)
    assert pa.auras == []                      # 回合开始清除
    play(g, 0, 10000201)                       # 无鼓舞：回到 1 伤
    assert [s.health for s in pb.shikigami] == [2, 1, 1, 1]


def test_max_power_gap_restores_peak(real_game):
    """断臂：力量变为本局游戏最大值 = 补峰值差值（max_power - eff_power）。"""
    g = real_game(CM_TEAM2, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2, 1: 1})   # 纸人 1 级（武士之笛使用条件）
    s = pa.shikigami[0]                        # 茨木 eff 4（perm 1）
    play(g, 0, 10000102)                       # 武士之笛 +1（turn 通道）
    play(g, 0, 10010302)                       # 豪拳 +3 → temp 4, eff 8, max 8
    assert s.eff_power == 8 and s.ext["max_power"] == 8
    pass_turns(g, 2)                           # perm+1（=2），turn 通道清除 → temp 3
    assert s.eff_power == 8                    # 3 + 2 + 3，与峰值持平
    s.temp_power = 0                           # 模拟临时增益流失（气绝清除等价路径）
    play(g, 0, 10010306)                       # 断臂：补差值 8 - 5 = 3
    assert s.temp_power == 3
    assert s.eff_power == 8
    assert s.ext["max_power"] == 8             # 峰值不突破


def test_on_kill_random_aura_fixed_once_key(real_game):
    """地狱豪焰：本次战斗击杀式神后登记固定项（haoyan_base，不可叠加）与
    一项随机豪焰监听；之后茨木使用战斗牌时固定项 +1 力量/+1 护甲。"""
    g = real_game(CM_TEAM2, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})         # 茨木 2 级（豪拳使用条件）
    play(g, 0, 10010302)                       # 豪拳 +3 → eff 7
    move(g, 1, 3)                              # B 凤凰火（4 命）驻守战斗区
    play(g, 0, 10010351)                       # 地狱豪焰：战斗击杀 → 触发
    assert pb.shikigami[3].defeated
    keys = {a.get("once_key") for a in pa.auras}
    assert "haoyan_base" in keys
    assert len(keys) == 2                      # 固定项 + 一项随机豪焰
    assert keys & {"haoyan_cd", "haoyan_pow", "haoyan_heal", "haoyan_burn"}
    pass_turns(g, 2)
    pb.shikigami[1].base_power = 0  # 隔离反击，避免旧版错误无条件羁绊护甲影响断言
    s = pa.shikigami[0]
    temp_before = s.temp_power
    play(g, 0, 10010301, target=Ref(player=1, shikigami=1))  # 鬼之手（战斗牌，选取目标）→ 固定项触发
    assert s.temp_power == temp_before + 1     # +1 力量
    assert s.shield >= 1                       # +1 护甲（战斗结算后保留）


def test_bond_self_damage_triggers_ally_ability(gdb):
    """地狱豪焰[羁绊]：酒吞童子在场时对自己造成 1 伤（触发其受伤能力 +1 力量），
    茨木获得 2 护甲。"""
    from core.model import GameConfig
    from core.setup import new_game
    team = [100103, 100109, 100001, 100002]
    deck = F.deck_of(100103, 100001, 100002, 100105)  # 酒吞无卡：借凤凰火卡位凑组
    g = new_game(gdb, ("A", list(team), list(deck)), ("B", list(team), list(deck)),
                 seed=1, first=0, shuffle_team=False, mulligan=False, check_deck=False,
                 config=GameConfig(auto_skip_upgrade=True))
    pa, pb = F.battle_setup(g)
    F.set_level(g, 0, 1)                       # 酒吞在场并登记受伤能力
    play(g, 0, 10010351)                       # 地狱豪焰（token 直接发牌打出）
    jt = pa.shikigami[1]
    assert jt.health == 4                      # 5 - 1 自伤
    assert jt.temp_power == 1                  # 酒吞能力：受伤 +1 力量
    assert pa.shikigami[0].shield == 2         # 茨木 +2 护甲


# ---- 真实数据：酒吞童子（百闻牌原型）----

# 队伍含未加入式神（纸人武士/天邪鬼军团）作测试棋子，real_game 调用处均传 check_deck=False。
JT_TEAM = [100109, 100103, 100001, 100002]  # 酒吞童子、茨木童子、纸人武士、天邪鬼军团（红莲×3+青岚）


def _set_health(g, player, index, value):
    g.apply({"op": "debug_set_stat",
             "args": {"target": {"player": player, "shikigami": index},
                      "key": "health", "value": value}})


def test_min_health_clamp_turn_scope(real_game):
    """狂啸（10010908，裁决(5)）主动使用：本回合酒吞童子生命不会降到 1 以下——
    伤害全额结算（受伤能力照常触发、全额记账），扣减生命后生命 <1 则置为 1；
    半回合作用域，回合开始清除。"""
    g = real_game(JT_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 3})
    jt = pa.shikigami[0]
    play(g, 0, 10010908)                       # 狂啸：min_health_turn 置位
    _set_health(g, 0, 0, 2)
    play(g, 0, 10010901)                       # 醉里乾坤：-1 → 1（触发能力 +1）
    assert jt.health == 1 and jt.temp_power == 1
    play(g, 0, 10010901)                       # 再醉里乾坤：1 伤全额造成（2→0→置 1）
    assert jt.health == 1 and jt.temp_power == 2   # 伤害有效：受伤能力再次触发
    assert jt.ext["damage_taken_turn"] == 2    # 全额记账（不钳制伤害量）
    pass_turns(g, 1)
    assert not jt.ext.get("min_health_turn")   # 回合开始清除（半回合作用域）


def test_min_health_clamp_response(real_game):
    """狂啸[响应]：酒吞童子将受到伤害时自动使用——4 伤全额结算后生命置 1，
    本回合后续伤害同样置 1。"""
    g = real_game(JT_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g)
    pb.shikigami[0].level = 3                  # 响应等级要求（狂啸 3 级）
    give(g, 1, 10010908)
    pb.orb = 1                                 # 响应需支付 1 鬼火
    _set_health(g, 1, 0, 3)
    jb = pb.shikigami[0]
    pa.shikigami[3].level = 2                  # 鸢击 2 级
    play(g, 0, 10000203, target=Ref(player=1, shikigami=0))  # 鸢击 4 → 3-4 置 1
    assert jb.health == 1
    assert any(c.id == 10010908 for c in pb.graveyard)
    play(g, 0, 10000203, target=Ref(player=1, shikigami=0))  # 第二次：同样置 1
    assert jb.health == 1


def test_fury_first_self_damage_aura(real_game):
    """无尽愤怒（10010904）：本回合酒吞受过己方伤害后此牌 +2 力量
    （卡牌光环数值通道）；对照组无自伤则只有牌面 +2 战力。"""
    g = real_game(JT_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    jt = pa.shikigami[0]
    fury = give(g, 0, 10010904)                # hand 光环只授予事件时已在手的实例
    play(g, 0, 10010901)                       # 醉里乾坤：自伤 1（能力 +1）
    g.apply({"op": "play_card", "uid": fury.uid})  # 2+1 攻 + 战力 2+2=4 → 7
    assert pb.health == 30 - 7
    assert jt.shield == 0                      # 光环只加力量，无护甲
    # 对照：无自伤 → 无光环
    g2 = real_game(JT_TEAM, check_deck=False)
    pa2, pb2 = F.battle_setup(g2, {0: 2})
    play(g2, 0, 10010904)                      # 2 攻 + 战力 2 → 4
    assert pb2.health == 30 - 4
    assert pa2.shikigami[0].shield == 0


def test_awaken_equal_power_per_point(real_game):
    """觉醒·酒吞童子（10010906）：+1/+3；受伤改为每受 1 点伤害获得 1 力量
    （鬼王进场自伤 4 → +4）。"""
    g = real_game(JT_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 3})
    jt = pa.shikigami[0]
    play(g, 0, 10010906)                       # 觉醒：+1/+3 → 3/8
    assert (jt.eff_power, jt.max_health) == (3, 8)
    play(g, 0, 10010903)                       # 鬼王（形态 5/10）：进场回满新上限后自伤 4
    assert jt.max_health == 13                 # 形态 10 + 觉醒永久 +3
    assert jt.health == 9                      # 13 - 4
    assert jt.temp_power == 4                  # 觉醒能力：获得等量力量（非 +1）


def test_ext_damage_taken_turn_aoe(real_game):
    """百鬼夜行（10010907）：X = 本回合酒吞所受伤害之和，对双方所有其他式神
    各造成 X（friendly_others + enemy_shikigami 两段，酒吞自身除外）。"""
    g = real_game(JT_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 3, 1: 1, 2: 1, 3: 1})  # A 全员在场才进 friendly_others 池
    jt = pa.shikigami[0]
    play(g, 0, 10010901)                       # 醉里乾坤：自伤 1 → X=1
    play(g, 0, 10010901)                       # 再自伤 1 → X=2
    play(g, 0, 10010907)                       # 百鬼夜行：全体其他 -2
    assert jt.health == 3                      # 5 - 1 - 1，百鬼不打自己
    assert [s.health for s in pa.shikigami[1:]] == [2, 2, 3]   # 茨木4/纸人4/天邪鬼5
    assert [s.health for s in pb.shikigami] == [3, 2, 2, 3]    # 全员 -2


def test_bond_generate_exact_level(real_game):
    """醉酒当歌（10010951，协战主牌）：自伤 3 + 等量护甲 3；[羁绊]获得一张茨木
    当前等级的战斗牌（茨木 1 级 → 1 级战斗牌鬼之手/黑焰之手之一）。"""
    g = real_game(JT_TEAM, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    jt = pa.shikigami[0]
    play(g, 0, 10010951)                       # 醉酒当歌（战斗牌，自伤 3 → 能力 +1）
    assert jt.health == 2
    assert jt.shield == 3
    assert jt.temp_power == 1                  # 基础能力：受伤 +1
    assert any(c.id in (10010301, 10010304) for c in pa.hand)   # 鬼之手/黑焰之手


# ---------- 弹回 / 本回合力量覆写 / 目标池过滤 ----------

def test_rebound_returns_to_hand(db, make_game):
    """弹回（蛇行击型）：使用后回手而非入墓；全卡盘点(7) 裁决：弹回回手后该实例
    失去[弹回]（仍是原牌，保留灵咒/已展示等实例状态），再次打出后正常入墓。
    持久修饰快照按实例去重（_materialize 只补差值，不重复合并）。"""
    cid = 10010156
    db.cards[cid] = F.card(
        cid, keywords=["rebound"], steps=[F.dmg(1)], target=CHOOSE_ENEMY, token=True,
        triggers=[F.EffectBlock(
            when="on_shikigami_defeated",
            condition={"victim_kind": "shikigami", "source_side": "friendly"},
            steps=[F.Step(op="add_mod", to="persistent", key="enhance", amount=2)],
        )])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 99,
                        Ref(player=0, shikigami=0), kind="combat")
    g._drain_queue()
    assert pa.card_mods[cid]["enhance"] == 2     # 本局击杀计数已入持久 store
    move(g, 1, 1)
    pb.shikigami[1].level = 1                    # 0 级不在场，须先入场才可被指定
    c = give(g, 0, cid)
    tgt = Ref(player=1, shikigami=1)
    g.apply({"op": "play_card", "uid": c.uid, "target": tgt})
    assert c in pa.hand                          # 回手而非入墓
    assert c.mods["enhance"] == 2                # 首次打出快照
    assert c.mods["rebound_lost"]                # 该实例已失去[弹回]（盘点(7)）
    g.apply({"op": "play_card", "uid": c.uid, "target": tgt})
    assert c in pa.graveyard                     # 再次打出：正常入墓、不再回手
    assert c.mods["enhance"] == 2                # 再次打出不重复合并


def test_conditional_bounce_and_fragile_bonus(db, make_game):
    """条件回手 + 条件加伤（蛇行击 2019 型：bounce_self + chosen_has_fragile Step 级
    条件）——目标有破甲：伤害+1 且此牌移回手牌（不入墓）；无破甲：1 伤进墓地。
    破甲受伤即消耗，读破甲的条件步须排在伤害步之前；瞬发免费照常。"""
    cid = 10010166
    db.cards[cid] = F.card(
        cid, keywords=["fast"], token=True,
        target=T(kind="choose", pool="any_shikigami"),
        steps=[F.Step(op="bounce_self", condition={"chosen_has_fragile": True}),
               F.Step(op="damage", amount=1, condition={"chosen_has_fragile": True}),
               F.dmg(1)])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    # 无破甲：1 伤、进墓地
    play(g, 0, cid, target=Ref(player=1, shikigami=0))
    assert pb.shikigami[0].health == 3           # 4-1
    assert pa.orb == 9                           # 瞬发免费
    assert not any(c.id == cid for c in pa.hand)
    assert sum(c.id == cid for c in pa.graveyard) == 1
    # 有破甲 2：回手 + 伤害 (1+2 破甲加成)+1 = 4，破甲消耗
    pb.shikigami[1].shield = -2
    play(g, 0, cid, target=Ref(player=1, shikigami=1))
    assert pb.shikigami[1].health == 2           # 6 - (1+2) - 1
    assert pb.shikigami[1].shield == 0           # 破甲受伤即消耗
    assert pa.orb == 8                           # 第二张非瞬发免费：照付 1 火
    assert sum(c.id == cid for c in pa.hand) == 1        # 条件回手：回手而非入墓
    assert sum(c.id == cid for c in pa.graveyard) == 1   # 墓地仍只有第一张


def test_power_override_turn_scope(db, make_game):
    """闪烁型"本回合力量变为 0"：scope=turn 的力量覆写在任一回合开始时解除
    （半回合作用域，min_health_turn 先例）。"""
    cid = 10010157
    db.cards[cid] = F.card(
        cid, steps=[F.Step(op="power_override", scope="turn",
                           target=T(kind="all", pool="enemy_combat"))], token=True)
    g = make_game()
    move(g, 1, 0)
    b = g.state.players[1].shikigami[0]
    play(g, 0, cid)
    assert b.eff_power == 0
    assert b.ext.get("power_zero_turn")
    pass_turns(g, 1)                             # → B 回合开始：覆写到期解除
    assert b.eff_power == 3
    assert not b.ext.get("power_zero")


def test_choose_pool_power_le_filter(db, make_game):
    """勾诀型目标过滤：choose 池 power_le —— 力量超标者不可被指定（合法性校验拒绝），
    达标者可指定并消灭。"""
    cid = 10010158
    db.cards[cid] = F.card(
        cid, target=T(kind="choose", pool="enemy_shikigami", power_le=2),
        steps=[F.Step(op="destroy")], token=True)
    g = make_game()
    pb = g.state.players[1]
    pb.shikigami[0].level = 1                    # 3 力量（超标）
    pb.shikigami[2].level = 1                    # 100103 2 力量（达标）
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": give(g, 0, cid).uid,
                 "target": Ref(player=1, shikigami=0)})
    g.apply({"op": "play_card", "uid": give(g, 0, cid).uid,
             "target": Ref(player=1, shikigami=2)})
    assert pb.shikigami[2].defeated


def test_all_pool_has_fragile_filter(db, make_game):
    """焚身之火型全体伤害：all 池 has_fragile 过滤 —— 仅命中持有破甲的角色
    （式神与牌手均按 shield<0 判定；破甲受伤即消耗）。"""
    cid = 10010159
    db.cards[cid] = F.card(
        cid, steps=[F.Step(op="damage", amount=3,
                           target=T(kind="all", pool="enemy_character",
                                    has_fragile=True))], token=True)
    g = make_game()
    pb = g.state.players[1]
    pb.shield = -1
    for s in pb.shikigami:
        s.level = 1
    pb.shikigami[1].shield = -2                  # 100102 6 血持 2 破甲
    play(g, 0, cid)
    assert pb.shikigami[1].health == 1           # 6 - (3+2)
    assert pb.health == 26                       # 30 - (3+1)
    assert pb.shikigami[0].health == 4           # 无破甲者不受伤害
    assert pb.shikigami[1].shield == 0           # 破甲受伤即消耗


# ----------no_attack / 额外鬼火 / 气绝可用战斗牌 / 计数条件回退 / ids 光环 ----------

SID = 100101


def test_summon_no_attack(db, make_game):
    """不能发动攻击（no_attack 召唤物）：出击指令拒绝；效果发起的攻击为空操作。"""
    tom = 10012199
    db.shikigami[tom] = F.shiki(tom, kind="summon", name="番茄", power=3, health=3,
                                no_attack=True)
    cid = 10010171
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="summon", shikigami=tom)])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    play(g, 0, cid)
    idx = len(pa.shikigami) - 1
    assert pa.shikigami[idx].id == tom and pa.combat_index == idx
    with pytest.raises(IllegalAction, match="不能发动攻击"):
        g.apply({"op": "assault", "index": idx})
    launcher = 10010172
    db.cards[launcher] = F.card(launcher, token=True, steps=[
        F.Step(op="launch_attack", shikigami=tom)])
    pb.shikigami[0].health = 20
    play(g, 0, launcher)
    assert pb.shikigami[0].health == 20 and pb.health == 30  # 效果发起同样不攻击


def test_extra_orb_cost(db, make_game):
    """跳跳妹妹型额外鬼火（extra_orb_cost 先天伪关键字）：出击 2 火、战斗牌 +1 火；
    [迅捷]出击/[瞬发]战斗牌全免（含额外的 1 火）。"""
    db.shikigami[SID] = F.shiki(SID, keywords=["extra_orb_cost"])
    combat = 10010173
    db.cards[combat] = F.card(combat, card_type="combat", token=True)
    fast_combat = 10010174
    db.cards[fast_combat] = F.card(fast_combat, card_type="combat",
                                   keywords=["fast"], token=True)
    # 出击需 2 火：先手首回合 1 火时拒绝
    g = make_game()
    pa = g.state.players[0]
    assert pa.orb == 1
    with pytest.raises(IllegalAction, match="2 点鬼火"):
        g.apply({"op": "assault", "index": 0})
    # 战斗牌 +1 火（1 费牌实收 2 火）
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 2
    play(g, 0, combat)
    assert pa.orb == 0
    # 瞬发战斗牌全免
    g = make_game()
    pa = g.state.players[0]
    play(g, 0, fast_combat)
    assert pa.orb == 1
    # 迅捷出击全免（消耗一次性迅捷）
    g = make_game()
    pa = g.state.players[0]
    pa.shikigami[0].one_shot_keywords.append("haste")
    g.apply({"op": "assault", "index": 0})
    assert pa.orb == 1 and "haste" not in pa.shikigami[0].one_shot_keywords


def test_defeated_playable_combat_revives_then_fights(db, make_game):
    """不玩了啦型：气绝可用的战斗牌——先结算卡面效果；结算完已复活则补齐战力/护甲
    并正常发起战斗，仍未复活则牌入墓地、不发起战斗（不崩守卫）。"""
    cid = 10010175
    db.cards[cid] = F.card(cid, card_type="combat", playable_when_defeated=True,
                           token=True, steps=[
        F.Step(op="buff_power", amount=2, target=T(kind="self")),
        F.Step(op="revive", target=T(kind="self"))])
    bare = 10010176
    db.cards[bare] = F.card(bare, card_type="combat", playable_when_defeated=True,
                            token=True)
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    b = pb.shikigami[0]
    b.health = 20
    b.base_power = 0                               # 免反击干扰
    move(g, 1, 0)
    s = pa.shikigami[0]
    s.defeated = True
    s.health = 0
    s.revive_countdown = 3
    play(g, 0, cid)
    assert not s.defeated and s.in_play            # 卡面复活效果先生效
    assert b.health == 15                          # 补齐战力 3+2=5 后发起战斗
    # 无复活效果：不发起战斗、不崩
    s.defeated = True
    s.health = 0
    play(g, 0, bare)
    assert s.defeated and b.health == 15
    assert any(c.id == bare for c in pa.graveyard)


def test_generic_count_ge_falls_back_to_ext(db, make_game):
    """通用 {字段_ge} 回退：事件无该数值字段时回退读控制者 PlayerState.ext
    （狂风刃卷 yaohu_damage_count_ge 型计数条件）。"""
    cid = 10010177
    db.cards[cid] = F.card(cid, token=True, target=CHOOSE_ENEMY, steps=[
        F.Step(op="damage", amount=2, target=CHOOSE_ENEMY,
               condition={"yaohu_damage_count_ge": 2})])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    b = pb.shikigami[0]
    tgt = Ref(player=1, shikigami=0)
    play(g, 0, cid, target=tgt)
    assert b.health == 4                           # ext 无计数：步骤跳过
    pa.ext["yaohu_damage_count"] = 2
    play(g, 0, cid, target=tgt)
    assert b.health == 2                           # 计数达标：生效


def test_stat_aura_ids_power(db, make_game):
    """坐下/出击·番茄型 ids_power 光环：按数据 id 给在场实体 +力量（本局游戏、可叠加、
    跨召唤保留，召唤物与变形体同享）。"""
    tom, tom2 = 10013199, 10013198
    db.shikigami[tom] = F.shiki(tom, kind="summon", name="番茄", power=3, health=3)
    db.shikigami[tom2] = F.shiki(tom2, kind="transform", name="番茄·觉醒",
                                 power=4, health=4)
    summon_card = 10010178
    db.cards[summon_card] = F.card(summon_card, token=True, steps=[
        F.Step(op="summon", shikigami=tom)])
    aura = 10010179
    db.cards[aura] = F.card(aura, token=True, steps=[
        F.Step(op="stat_aura", kind="ids_power", ids=[tom, tom2], power=1,
               scope="game", target=T(kind="self"))])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, summon_card)
    s = pa.shikigami[-1]
    assert s.eff_power == 3
    play(g, 0, aura)
    assert s.eff_power == 4
    play(g, 0, aura)
    assert s.eff_power == 5                        # 可叠加
    s.health = 0                                   # 离场后再召仍生效
    g.check_defeated(Ref(player=0, shikigami=len(pa.shikigami) - 1))
    assert s.despawned
    play(g, 0, summon_card)
    assert pa.shikigami[-1].eff_power == 5
    # 变形体（id ∈ ids）同享
    trans = 10010180
    db.cards[trans] = F.card(trans, token=True, steps=[
        F.Step(op="transform", into=tom2, target=T(kind="self"))])
    play(g, 0, trans)
    assert pa.shikigami[0].id == tom2
    assert pa.shikigami[0].eff_power == 6          # 4 基础 + 2 光环


def test_summon_orb_cost(db, make_game):
    """坐下 20200227 型 summon orb_cost：效果内嵌费用——剩余鬼火不足则召唤失败
    （其余步骤照常），足够则先付 1 火再召唤。"""
    tom = 10013199
    db.shikigami[tom] = F.shiki(tom, kind="summon", name="番茄", power=3, health=4)
    cid = 10010183
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="summon", shikigami=tom, orb_cost=1)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 1
    n = len(pa.shikigami)
    play(g, 0, cid)                                # 付牌费后 0 火：召唤失败
    assert len(pa.shikigami) == n
    pa.orb = 2
    play(g, 0, cid)                                # 付牌费后 1 火：先付再召
    assert pa.orb == 0
    assert pa.shikigami[-1].id == tom
    assert pa.shikigami[-1].in_play


def test_player_aura_random_other_enemy_character(db, make_game):
    """出击·番茄型牌手光环：番茄造成战斗伤害时对另一个随机敌方角色造成伤害
    （{source_shikigami: [ids]} 列表匹配 + random_damage exclude_victim；光环可叠加）。"""
    tom = 10013199
    db.shikigami[tom] = F.shiki(tom, kind="summon", name="番茄", power=3, health=3)
    summon_card = 10010181
    db.cards[summon_card] = F.card(summon_card, token=True, steps=[
        F.Step(op="summon", shikigami=tom)])
    aura = 10010182
    db.cards[aura] = F.card(aura, token=True, steps=[
        F.Step(op="player_aura", when="on_damage",
               condition={"kind": "combat", "source_shikigami": [tom]},
               steps=[{"op": "random_damage", "amount": 2, "pool": "enemy_character",
                       "exclude_victim": True}],
               target=T(kind="self"))])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0                                # 清掉后手补偿护甲，便于观察数值
    pb.shikigami[0].base_power = 0                 # 免反击干扰
    move(g, 1, 0)
    play(g, 0, summon_card)
    play(g, 0, aura)
    b = pb.shikigami[0]
    b.health = 20
    idx = len(pa.shikigami) - 1
    g.apply({"op": "assault", "index": idx})
    assert b.health == 17                          # 番茄 3 战斗伤害
    assert pb.health == 28                         # 另一个敌方角色（牌手）受 2
    # 光环叠加：第二份后额外各打 2（共 4）
    play(g, 0, aura)
    pa.assaults_left = 1
    g.apply({"op": "assault", "index": idx})
    assert b.health == 14
    assert pb.health == 24


def test_launch_attack_at_chosen(db, make_game):
    """冰封[羁绊]型：效果发起有目标的攻击（at="chosen"，战斗目标取卡牌选择目标，
    反击照常）。"""
    cid = 10010183
    db.cards[cid] = F.card(cid, token=True, target=CHOOSE_ENEMY, steps=[
        F.Step(op="launch_attack", shikigami="self", at="chosen",
               target=T(kind="self"))])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    b = pb.shikigami[1]                            # 100102：1/6
    b.level = 1
    play(g, 0, cid, target=Ref(player=1, shikigami=1))
    assert b.health == 3                           # 受 A0（3 力量）攻击
    assert pa.shikigami[0].health == 3             # 反击 1 照受


def test_target_spec_stunned_filter(db, make_game):
    """目标池 stunned 过滤键：全体目标只保留眩晕角色（式神与牌手均可判定）。"""
    cid = 10010184
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.dmg(2, T(kind="all", pool="enemy_shikigami", stunned=True))])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    for s in pb.shikigami:
        s.level = 1
        s.health = 10
    pb.shikigami[1].stuns.append({"kind": "normal", "turn": 0})
    play(g, 0, cid)
    assert pb.shikigami[1].health == 8
    assert pb.shikigami[0].health == 10 and pb.shikigami[2].health == 10


# ==========================================================================
# 不夜之火批次：[移动] / 持续眩晕 until_event / 杂项 op（reset_assaults /
# clear_boosts / reset_stats / energy_assault）
# ==========================================================================

MOVE_SPELL = 10010181        # 假追风：移动来源式神
SOFT_MOVE = 10010182         # 非强制移动（敌方目标静默跳过）
FORCE_MOVE = 10010183        # 假羽迹：将敌方目标移入战斗区
LOCK_FORM = 10010284         # 假尘缚形态（tags=combat_lock）
STUN_SPELL = 10010185        # 假英雄无畏：持续眩晕直到来源用牌/攻击/气绝
RESET_ASSAULTS_SPELL = 10010186   # 假真意之歌
CLEAR_BOOSTS_SPELL = 10010187     # 假日出有曜 B 选项
RESET_STATS_SPELL = 10010188      # 假日出有曜 A 选项
ENERGY_ASSAULT_SPELL = 10010189   # 假觉醒·镰鼬能量出击


def _mech_game(make_game):
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    pb.shield = 0
    return g, pa, pb


# ---------- [移动]（move op） ----------

def test_move_toggle_between_zones(db, make_game):
    """[移动]：准备区↔战斗区切换；进/出各计一次移动（ext move_count_turn）并发
    on_enter_combat/on_leave_combat；计数半回合作用域（回合开始清零）。"""
    db.cards[MOVE_SPELL] = F.card(
        MOVE_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="move", target=T(kind="self"))])
    g, pa, pb = _mech_game(make_game)
    s = pa.shikigami[0]
    n = len(g.history)
    play(g, 0, MOVE_SPELL)                   # 准备区 → 战斗区
    assert pa.combat_index == 0
    assert s.ext["move_count_turn"] == 1
    assert "on_enter_combat" in g.history[n:]
    n = len(g.history)
    play(g, 0, MOVE_SPELL)                   # 战斗区 → 准备区
    assert pa.combat_index is None
    assert s.ext["move_count_turn"] == 2
    assert "on_leave_combat" in g.history[n:]
    pass_turns(g, 2)                         # 半回合作用域：计数清零
    assert "move_count_turn" not in s.ext


def test_move_force_enemy_and_combat_lock(db, make_game):
    """羽迹（move force=True）：将敌方式神拉入其战斗区（非强制对敌方目标静默跳过）；
    己方战斗区有式神时，移入会替换被尘缚之阵锁定的战斗区式神的移动无效。"""
    db.cards[SOFT_MOVE] = F.card(
        SOFT_MOVE, shikigami=100101, level=1, token=True, target=CHOOSE_ENEMY,
        steps=[F.Step(op="move")])
    db.cards[FORCE_MOVE] = F.card(
        FORCE_MOVE, shikigami=100101, level=1, token=True, target=CHOOSE_ENEMY,
        steps=[F.Step(op="move", force=True)])
    db.cards[LOCK_FORM] = F.card(
        LOCK_FORM, shikigami=100102, card_type="form", level=1,
        form_power=3, form_health=5, tags=["combat_lock"], token=True)
    db.cards[MOVE_SPELL] = F.card(
        MOVE_SPELL, shikigami=100103, level=1, token=True,
        steps=[F.Step(op="move", target=T(kind="self"))])
    g, pa, pb = _mech_game(make_game)
    pb.shikigami[0].level = 1
    play(g, 0, SOFT_MOVE, target=Ref(player=1, shikigami=0))
    assert pb.combat_index is None           # 非强制：敌方目标跳过
    play(g, 0, FORCE_MOVE, target=Ref(player=1, shikigami=0))
    assert pb.combat_index == 0              # 强制：拉入敌方战斗区
    assert pb.shikigami[0].ext["move_count_turn"] == 1
    # 尘缚锁定：敌方战斗区式神结附 combat_lock 形态、己方战斗区有式神时移动无效
    inst = F.CardInstance(uid=g.state.next_uid, id=LOCK_FORM)
    g.state.next_uid += 1
    pb.shikigami[0].form = inst
    pa.combat_index = 0
    pa.shikigami[2].level = 1
    play(g, 0, MOVE_SPELL)                   # 100103 位试图进战斗区 → 无效
    assert pa.combat_index == 0
    assert "move_count_turn" not in pa.shikigami[2].ext


def test_move_into_combat_one_way(db, make_game):
    """羽迹（move into_combat=True，全卡盘点）：单向移入——目标已在战斗区则无操作
    （不做 toggle 移出），仅在准备区才移入战斗区。"""
    INTO_MOVE = 10010190
    db.cards[INTO_MOVE] = F.card(
        INTO_MOVE, shikigami=100101, level=1, token=True, target=CHOOSE_ENEMY,
        steps=[F.Step(op="move", force=True, into_combat=True)])
    g, pa, pb = _mech_game(make_game)
    pb.shikigami[0].level = 1
    pb.combat_index = 0                      # 目标已在战斗区
    play(g, 0, INTO_MOVE, target=Ref(player=1, shikigami=0))
    assert pb.combat_index == 0              # 无操作：不被移出
    assert "move_count_turn" not in pb.shikigami[0].ext
    g2, pa2, pb2 = _mech_game(make_game)
    pb2.shikigami[0].level = 1
    play(g2, 0, INTO_MOVE, target=Ref(player=1, shikigami=0))
    assert pb2.combat_index == 0             # 准备区 → 移入战斗区


# ---------- 持续眩晕 until_event（英雄无畏） ----------

def _stun_game(db, make_game):
    """0 号位对敌方 0 号位施加持续眩晕（直到来源用牌/攻击/气绝）的对局。"""
    db.cards[STUN_SPELL] = F.card(
        STUN_SPELL, shikigami=100101, level=1, token=True, target=CHOOSE_ENEMY,
        steps=[F.Step(op="stun", lasting=True,
                      until_event=["on_card_played", "on_before_assault",
                                   "on_shikigami_defeated"])])
    g, pa, pb = _mech_game(make_game)
    pb.shikigami[0].level = 1
    play(g, 0, STUN_SPELL, target=Ref(player=1, shikigami=0))
    b0 = pb.shikigami[0]
    assert b0.stuns and b0.stuns[0]["kind"] == "lasting"
    return g, pa, pb


def test_lasting_stun_blocks_and_releases_on_card_played(db, make_game):
    """英雄无畏：持续眩晕不随回合解除（被眩晕者不能出击）；来源式神用牌时解除。"""
    g, pa, pb = _stun_game(db, make_game)
    b0 = pb.shikigami[0]
    pass_turns(g, 1)                         # B 回合：持续眩晕不随回合解除
    assert b0.stuns
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 0})
    pass_turns(g, 1)                         # 回 A 回合
    assert b0.stuns
    play(g, 0, 10010101)                     # 来源式神用牌 → 解除
    assert b0.stuns == []


def test_lasting_stun_releases_on_assault_and_defeat(db, make_game):
    """英雄无畏：来源式神攻击（on_before_assault）或气绝（on_shikigami_defeated）
    同样解除；被眩晕者自身气绝走现有气绝清理。"""
    g, pa, pb = _stun_game(db, make_game)
    g.apply({"op": "assault", "index": 0})   # 来源攻击 → 解除
    assert pb.shikigami[0].stuns == []
    g2, pa2, pb2 = _stun_game(db, make_game)
    g2.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    g2._drain_queue()
    assert pa2.shikigami[0].defeated
    assert pb2.shikigami[0].stuns == []      # 来源气绝 → 解除
    g3, pa3, pb3 = _stun_game(db, make_game)
    g3.deal_to_shikigami(Ref(player=1, shikigami=0), 99, None)
    g3._drain_queue()
    assert pb3.shikigami[0].defeated
    assert pb3.shikigami[0].stuns == []      # 被眩晕者气绝：现有清理


# ---------- 杂项 op（reset_assaults / clear_boosts / reset_stats / energy_assault） ----------

def test_reset_assaults_grants_extra_assault(db, make_game):
    """真意之歌（reset_assaults）：出击次数恢复为 1，本回合可再次出击。"""
    db.cards[RESET_ASSAULTS_SPELL] = F.card(
        RESET_ASSAULTS_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="reset_assaults")])
    g, pa, pb = _mech_game(make_game)
    g.apply({"op": "assault", "index": 0})   # 3 攻打牌手
    assert pa.assaults_left == 0
    play(g, 0, RESET_ASSAULTS_SPELL)
    assert pa.assaults_left == 1
    g.apply({"op": "assault", "index": 0})   # 再次出击
    assert pb.health == 30 - 3 - 3


def test_clear_boosts_empties_assault_boosts(db, make_game):
    """日出有曜 B 选项（clear_boosts）：清除目标牌手全部出击加成；无牌手目标默认控制者。"""
    db.cards[CLEAR_BOOSTS_SPELL] = F.card(
        CLEAR_BOOSTS_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="clear_boosts")])
    db.cards[CLEAR_BOOSTS_SPELL + 1] = F.card(
        CLEAR_BOOSTS_SPELL + 1, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="clear_boosts", target=T(kind="all", pool="enemy_player"))])
    g, pa, pb = _mech_game(make_game)
    pa.assault_boosts = [{"power": 2, "shield": 2}]
    play(g, 0, CLEAR_BOOSTS_SPELL)
    assert pa.assault_boosts == []
    pb.assault_boosts = [{"power": 1, "shield": 0}]
    play(g, 0, CLEAR_BOOSTS_SPELL + 1)
    assert pb.assault_boosts == []


def test_reset_stats_restores_base_and_clears_shield(db, make_game):
    """日出有曜 A 选项（reset_stats）：力量/生命变回基础值、护甲与破甲清除——
    直改非事件（不触发伤害/治疗时机）。"""
    db.cards[RESET_STATS_SPELL] = F.card(
        RESET_STATS_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="reset_stats", target=T(kind="self"))])
    g, pa, pb = _mech_game(make_game)
    s = pa.shikigami[0]
    s.temp_power = 3
    s.shield = 2
    s.health = 1
    play(g, 0, RESET_STATS_SPELL)
    assert s.temp_power == 0 and s.eff_power == 3
    assert s.shield == 0
    assert s.health == s.max_health == 4


def test_reset_stats_clears_power_override(db, make_game):
    """日出有曜移除半光环覆写（裁决 2(5)，山童笨拙/萤草闪烁"力量变为0"类）：
    reset_stats 清除 ext["power_zero"]/power_zero_turn 覆写层；永久增减益不移除；
    灵咒结附层（读取时实时合计的光环层）覆写期间照常叠加、覆写移除后与
    基础+永久层一起正常生效。"""
    db.cards[RESET_STATS_SPELL] = F.card(
        RESET_STATS_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="reset_stats", target=T(kind="self"))])
    g, pa, pb = _mech_game(make_game)
    s = pa.shikigami[0]                       # 基础 3/4
    s.perm_power = 2                          # 永久增益：不移除
    s.temp_power = 1                          # 临时增益：清除
    # 灵咒结附层当光环探针：eff_power 实时合计、reset 不清、refresh 不动
    s.invocations.append({"name": "测试灵咒", "player": 0, "source": None,
                          "uid": 999, "power": 3})
    s.ext["power_zero"] = True                # 覆写层（power_override 授予）
    s.ext["power_zero_turn"] = True           # 半回合作用域标记（闪烁 scope=turn）
    assert s.eff_power == 3                   # 覆写中：仅灵咒层
    play(g, 0, RESET_STATS_SPELL)
    assert "power_zero" not in s.ext and "power_zero_turn" not in s.ext
    assert s.eff_power == 3 + 2 + 3           # 基础 + 永久 + 灵咒层正常生效


def test_energy_assault_pays_energy_when_no_orb(db, make_game):
    """觉醒·镰鼬（energy_assault）：鬼火与出击次数都为 0 时，旗标持有者可耗 3 能量
    出击（不耗出击次数）；非持有者或有鬼火时不可用。"""
    db.cards[ENERGY_ASSAULT_SPELL] = F.card(
        ENERGY_ASSAULT_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="energy_assault")])
    g, pa, pb = _mech_game(make_game)
    pa.shikigami[1].level = 1
    play(g, 0, ENERGY_ASSAULT_SPELL)         # 登记旗标（holder=0 号位）
    s = pa.shikigami[0]
    s.energy = 3
    pa.orb = 0
    pa.assaults_left = 0
    g.apply({"op": "assault", "index": 0})   # 耗 3 能量出击
    assert s.energy == 0
    assert pa.assaults_left == 0             # 不耗出击次数
    assert pb.health == 30 - 3
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 1})   # 非持有者：不可用
    s.energy = 3
    pa.orb = 1
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 0})   # 有鬼火：能量出击分支不生效


# ---------- 气绝形态使用（form_death_play，觉醒·小鹿男）与方式授予关键字（森之力） ----------

FAWN_FLAG = 10010190         # 假觉醒·小鹿男旗标牌
FAWN_FORM = 10010191         # 假小鹿男形态牌
BURST_KW_SPELL = 10010192    # 假森之力：爆能方式授予[瞬发]


def _fawn_cards(db):
    db.cards[FAWN_FLAG] = F.card(
        FAWN_FLAG, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="form_death_play")])
    db.cards[FAWN_FORM] = F.card(
        FAWN_FORM, shikigami=100101, card_type="form", level=1,
        form_power=4, form_health=6, token=True)


def test_awaken_revive_playable_when_defeated(real_game):
    """觉醒·小鹿男含复活效果，所属式神气绝且有鬼火时可主动使用并复活。"""
    g = real_game([100203, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 2})
    s = pa.shikigami[0]
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    g._drain_queue()
    assert s.defeated
    pa.orb = 1
    card = give(g, 0, 10020306)
    g.apply({"op": "play_card", "uid": card.uid})
    assert not s.defeated and s.in_play
    assert s.health == s.max_health
    assert pa.orb == 0
    assert card in pa.graveyard


def test_form_death_play_revives_then_attaches(db, make_game):
    """觉醒·小鹿男（form_death_play 旗标）：持有者气绝时其形态牌可用——消耗 3 能量
    （_spend_energy 统一入口，免单/代偿同通道），使用效果前先复活持有者再正常结附；
    能量不足不可用；无旗标不可用（既有行为）。"""
    _fawn_cards(db)
    g, pa, pb = _mech_game(make_game)
    s = pa.shikigami[0]
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    g._drain_queue()
    assert s.defeated
    s.energy = 3
    with pytest.raises(IllegalAction):     # 无旗标：气绝中不可用
        g.apply({"op": "play_card", "uid": give(g, 0, FAWN_FORM).uid})
    # 第二盘：先登记旗标再气绝
    g2, pa2, pb2 = _mech_game(make_game)
    s2 = pa2.shikigami[0]
    play(g2, 0, FAWN_FLAG)                 # 登记旗标（holder=0 号位）
    g2.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    g2._drain_queue()
    assert s2.defeated
    with pytest.raises(IllegalAction):     # 能量不足（0<3）：不可用
        g2.apply({"op": "play_card", "uid": give(g2, 0, FAWN_FORM).uid})
    assert s2.defeated
    s2.energy = 3
    g2.apply({"op": "play_card", "uid": give(g2, 0, FAWN_FORM).uid})
    assert s2.energy == 0                  # 消耗 3 能量
    assert not s2.defeated                 # 先复活
    assert s2.form is not None and s2.form.id == FAWN_FORM  # 再正常结附
    assert s2.health == s2.max_health      # 复活生命回满（形态上限 6）


def test_method_keywords_grant_fast_for_this_play(db, make_game):
    """森之力（PlayMethod.keywords）：爆能方式本次使用临时授予[瞬发]——装配在
    瞬发/费用判定之前（首张瞬发免费），结算后移除；不带方式使用不具瞬发。"""
    db.cards[BURST_KW_SPELL] = F.card(
        BURST_KW_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="damage", amount=1, target=T(kind="all", pool="projectile"))],
        methods=[F.method("burst", energy_cost=1, keywords=["fast"],
                          effects=F.block(F.Step(
                              op="damage", amount=1,
                              target=T(kind="all", pool="projectile"))))])
    g, pa, pb = _mech_game(make_game)
    pa.orb = 1
    s = pa.shikigami[0]
    s.energy = 1
    inst = give(g, 0, BURST_KW_SPELL)
    g.apply({"op": "play_card", "uid": inst.uid, "play_method": "burst"})
    assert pa.orb == 1                     # 方式授予[瞬发]：首张免费
    assert pa.fast_used                    # 占用瞬发名额
    assert s.energy == 0                   # 爆能 1 已付
    assert pb.health == 30 - (1 + 1)       # 基础 1 + 爆能追加 1
    assert "keywords_add" not in inst.mods  # 结算后移除（不残留实例）
    s.energy = 1
    pa.orb = 1
    g.apply({"op": "play_card", "uid": give(g, 0, BURST_KW_SPELL).uid})
    assert pa.orb == 0                     # 不带方式：不具瞬发，正常收 1 火
    assert s.energy == 1                   # 无爆能消耗


def test_charge_form_timing(real_game):
    """祈晴在己方回合结束抽牌；滋养在己方回合开始获得鬼火；
    晴雨在每个回合开始时消耗能量并治疗其他己方角色。"""
    team = [100205, 100101, 100102, 100125]

    g = real_game(team, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    s = pa.shikigami[0]
    s.energy = 4
    F.play(g, 0, 10020502)
    hand0 = len(pa.hand)
    F.pass_turns(g, 1)
    assert s.energy == 1 and len(pa.hand) == hand0 + 1

    g = real_game(team, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    s = pa.shikigami[0]
    s.energy = 8
    pa.orb = 1
    F.play(g, 0, 10020505)
    assert s.energy == 8 and pa.orb == 0  # 无进场效果，仅支付出牌1火
    F.pass_turns(g, 2)
    assert s.energy == 6  # 基础能力充能1，形态效果消耗3

    g = real_game(team, check_deck=False)
    pa, pb = F.battle_setup(g, {0: 3, 1: 1})
    s = pa.shikigami[0]
    s.energy = 3
    pa.health = 27
    pa.shikigami[1].health = 1
    enemy_health = pb.shikigami[1].health
    F.play(g, 0, 10020508)
    F.pass_turns(g, 1)  # 敌方回合开始也触发
    assert s.energy == 0
    assert pa.health == 30 and pa.shikigami[1].health == 4
    assert pb.shikigami[1].health == enemy_health


# ---------- TargetSpec keyword 过滤 / heal full / cancel_attack / attack_replace ----------

KW_BUFF = 10010193           # 假"使有[充能]的式神获得力量"
HEAL_FULL_SPELL = 10010194   # 假沐浴阳光（恢复所有生命）
CANCEL_SPELL = 10010195      # 假鸦羽疾走（响应取消本次攻击）


def test_target_spec_keyword_filter(db, make_game):
    """TargetSpec 额外过滤键 keyword（日和坊"有[充能]的式神"类）：三列表
    （keywords/one_shot/perm）任一含即保留，不具备者被滤除。"""
    db.cards[KW_BUFF] = F.card(KW_BUFF, token=True, steps=[
        F.Step(op="buff_power", amount=1, perm=True,
               target=T(kind="all", pool="friendly_shikigami", keyword="charge"))])
    db.shikigami[100102].keywords = ["charge"]             # 先天关键字入 perm 列表
    g, pa, pb = _mech_game(make_game)
    pa.shikigami[1].level = 1
    pa.shikigami[2].level = 1
    pa.shikigami[2].one_shot_keywords.append("charge")     # one_shot 列表
    play(g, 0, KW_BUFF)
    assert pa.shikigami[0].perm_power == 0
    assert pa.shikigami[1].perm_power == 1                 # perm 关键字命中
    assert pa.shikigami[2].perm_power == 1                 # one_shot 关键字命中
    assert pa.shikigami[3].perm_power == 0


def test_heal_full_restores_missing_health(db, make_game):
    """heal full（沐浴阳光"恢复所有生命"）：逐目标按其缺失生命恢复（式神与牌手同理），
    不带 amount（缺省 0）。"""
    db.cards[HEAL_FULL_SPELL] = F.card(HEAL_FULL_SPELL, token=True, steps=[
        F.Step(op="heal", full=True, target=T(kind="all", pool="friendly_shikigami")),
        F.Step(op="heal", full=True, target=T(kind="all", pool="self_player"))])
    g, pa, pb = _mech_game(make_game)
    pa.shikigami[1].level = 1
    pa.shikigami[0].health = 1
    pa.shikigami[1].health = 3
    pa.health = 20
    play(g, 0, HEAL_FULL_SPELL)
    assert pa.shikigami[0].health == pa.shikigami[0].max_health
    assert pa.shikigami[1].health == 6
    assert pa.health == 30


def test_cancel_attack_response_cancels_battle(db, make_game):
    """cancel_attack（鸦羽疾走"自动使用并取消本次攻击"）：响应 on_before_assault 置
    取消旗标，战斗终止——双方无伤害；已付的出击鬼火不退，响应牌正常进墓地。"""
    db.cards[CANCEL_SPELL] = F.card(
        CANCEL_SPELL, shikigami=SID, level=1, token=True, keywords=["trigger"],
        when="on_before_assault", block_kw={"condition": {"victim_shikigami": SID}},
        steps=[F.Step(op="cancel_attack")])
    g, pa, pb = _mech_game(make_game)
    pass_turns(g, 1)                           # → B 第 1 回合
    move(g, 1, 0)                              # B0 驻留战斗区到 A 回合
    pb.orb = 2
    give(g, 1, CANCEL_SPELL)
    pass_turns(g, 1)                           # → A 第 2 回合
    pa.orb = 9
    g.apply({"op": "assault", "index": 0})
    a, b = pa.shikigami[0], pb.shikigami[0]
    assert a.health == 4 and b.health == 4     # 双方无伤害：攻击被取消
    assert pa.orb == 8                         # 出击鬼火已扣不退
    assert pb.orb == 1                         # 响应付费
    assert pb.graveyard[-1].id == CANCEL_SPELL


def test_attack_replace_two_random_enemy_characters(db, make_game):
    """attack_replace（烬染不夜"攻击时改为对两个随机敌方角色造成等同于自身力量与战力
    之和的伤害"）：先攻/交战阶段被替换为对两个随机敌方角色的效果伤害——无交战、
    不受反击；替换伤害为非战斗伤害（维护者定案：能力造成，贯通/吸血等战斗伤害
    监听不生效）；on_after_assault 照常发出。"""
    db.shikigami[100102].ability = F.block(
        F.Step(op="attack_replace"),
        when="on_before_assault", condition={"attacker_shikigami": "self"})
    g, pa, pb = _mech_game(make_game)
    move(g, 1, 0)                              # B0（3 力量）驻战斗区：检验不受反击
    a = pa.shikigami[1]                        # 100102（1/6）
    F.set_level(g, 0, 1)
    a.keywords.append("lifesteal")
    a.health = 2                               # 吸血若生效会回到 3（战斗伤害才会）
    n = len(g.history)
    g.apply({"op": "assault", "index": 1})
    assert a.health == 2                       # 不受反击 + 非战斗伤害吸血不生效
    total = (sum(s.max_health - s.health for s in pb.shikigami)
             + (30 - pb.health))
    assert total == 2                          # X=1，两个随机敌方角色各 1
    assert "on_after_assault" in g.history[n:]


# ---------- 维护者定案批：generate 随机入库 / clear_boosts·reset_stats 显式目标 ----------

def test_generate_deck_random_position(db, make_game):
    """generate zone=deck position=random（同心协力 20200423 定案："置入牌库"= 随机
    插入不洗牌）：缺省 bottom 保持库底，random 按 randrange 落位。"""
    gen = 10010196
    db.cards[gen] = F.card(gen, token=True, steps=[
        F.Step(op="generate", card_id=10010101, zone="deck")])
    db.cards[gen + 1] = F.card(gen + 1, token=True, steps=[
        F.Step(op="generate", card_id=10010101, zone="deck", position="random")])
    g, pa, pb = _mech_game(make_game)
    play(g, 0, gen)
    assert pa.deck[-1].id == 10010101                  # 缺省：库底
    g.rng.randrange = lambda n: 0                      # 固定落位验证随机通道接线
    play(g, 0, gen + 1)
    assert pa.deck[0].id == 10010101                   # random：插入 randrange 指定位置


def test_clear_boosts_reset_stats_explicit_target_semantics(db, make_game):
    """日出有曜单目标双效果定案：clear_boosts 显式选择牌手目标→对其生效；显式选择
    式神目标→空操作（不回退控制者）；reset_stats 对牌手目标空操作。"""
    db.cards[CLEAR_BOOSTS_SPELL] = F.card(
        CLEAR_BOOSTS_SPELL, shikigami=100101, level=1, token=True, target=CHOOSE_ENEMY,
        steps=[F.Step(op="clear_boosts")])
    db.cards[10010198] = F.card(
        10010198, shikigami=100101, level=1, token=True,
        target=T(kind="choose", pool="enemy_player"),
        steps=[F.Step(op="clear_boosts")])
    db.cards[RESET_STATS_SPELL] = F.card(
        RESET_STATS_SPELL, shikigami=100101, level=1, token=True,
        steps=[F.Step(op="reset_stats", target=T(kind="all", pool="enemy_player"))])
    g, pa, pb = _mech_game(make_game)
    pb.shikigami[0].level = 1
    pa.assault_boosts = [{"power": 2, "shield": 2}]
    pb.assault_boosts = [{"power": 1, "shield": 0}]
    play(g, 0, CLEAR_BOOSTS_SPELL, target=Ref(player=1, shikigami=0))  # 显式式神目标
    assert pa.assault_boosts and pb.assault_boosts     # 空操作：双方加成都在
    play(g, 0, 10010198, target=Ref(player=1))         # 显式牌手目标
    assert pb.assault_boosts == []                     # 只对目标牌手生效
    assert pa.assault_boosts                           # 不回退控制者
    pb.shikigami[0].temp_power = 3
    play(g, 0, RESET_STATS_SPELL)                      # 牌手目标：空操作
    assert pb.shikigami[0].temp_power == 3


# ==========================================================================
# 铃鹿御前批次：霸主破甲来源免疫 / enemy_fragile_ge2 / enemy_fragile_or_combat /
# event amount cap
# ==========================================================================

def _fragile_source_immunity_spell(db, cid=10010184):
    """霸主型：授予来源式神"免疫破甲敌方式神的伤害"（grant_immunity
    kind=fragile_source / scope=form）。"""
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(
        op="grant_immunity", scope="form", kind="fragile_source",
        target=T(kind="self"))])
    return cid


def test_fragile_source_immunity(db, make_game):
    """破甲来源免疫：伤害来源为当前持有破甲的敌方式神时免疫（伤害类别不限）；
    来源破甲消失后不再免疫；己方来源（即使持破甲）不免疫。"""
    _fragile_source_immunity_spell(db)
    g, pa, pb = _mech_game(make_game)
    play(g, 0, 10010184)
    ref = Ref(player=0, shikigami=0)
    src = Ref(player=1, shikigami=0)
    pb.shikigami[0].shield = -2                    # 来源持破甲：免疫
    g.deal_to_shikigami(ref, 3, src)
    assert pa.shikigami[0].health == 4
    pb.shikigami[0].shield = 0                     # 破甲消失：不免疫
    g.deal_to_shikigami(ref, 3, src)
    assert pa.shikigami[0].health == 1
    pa.shikigami[1].level = 1
    pa.shikigami[1].shield = -1                    # 己方来源持破甲：不免疫
    g.deal_to_shikigami(ref, 1, Ref(player=0, shikigami=1))
    assert pa.shikigami[0].health == 0


def test_fragile_source_immunity_form_scope_cleanup(db, make_game):
    """scope=form：形态离场经 _destroy_form 清除形态作用域免疫条目（霸主为形态牌）。"""
    _fragile_source_immunity_spell(db)
    db.cards[10010185] = F.card(10010185, card_type="form", level=1, token=True)
    g, pa, pb = _mech_game(make_game)
    play(g, 0, 10010184)
    s = pa.shikigami[0]
    assert any(e.get("kind") == "fragile_source" for e in s.immunities)
    play(g, 0, 10010185)                           # 结附形态
    g._destroy_form(pa, 0, "test")
    assert not any(e.get("kind") == "fragile_source" for e in s.immunities)


def test_fragile_source_immune_vs_piercing_counter(db, make_game):
    """霸主（全卡盘点）：贯通攻击有破甲的敌方式神——并行战斗伤害中反击先结算，
    此时来源破甲仍在（破甲只在持有者受伤批次消耗）→ fragile_source 免疫该反击伤害；
    攻击段随后消耗破甲、正常结算。"""
    _fragile_source_immunity_spell(db)
    g, pa, pb = _mech_game(make_game)
    play(g, 0, 10010184)                           # 0 号位获得"免疫破甲敌方式神的伤害"
    move(g, 1, 0)                                  # B0 3/4 驻守战斗区
    b0 = pb.shikigami[0]
    b0.shield = -2                                 # B0 持破甲
    b0.health = 99
    a = pa.shikigami[0]
    a.keywords.append("piercing")
    a.health = 30
    g.apply({"op": "assault", "index": 0})
    assert a.health == 30                          # 反击 3 被免疫（结算时来源破甲仍在）
    assert b0.health == 99 - 3                     # 攻击段 3（贯通路径破甲不加伤/不消耗）
    assert b0.shield == -2                         # 破甲未被消耗


def test_enemy_fragile_ge2_keyword(db, make_game):
    """conditional_keywords 算子 enemy_fragile_ge2：敌方场上存在破甲 ≧2 的角色
    （在场式神或牌手）才授予关键字（铃鹿御前型条件瞬发）。"""
    cid = 10010186
    db.cards[cid] = F.card(cid, token=True, conditional_keywords=[
        {"keyword": "fast", "enemy_fragile_ge2": True}])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    inst = give(g, 0, cid)
    cdef = db.cards[cid]
    assert "fast" not in g._card_keywords(pa, cdef, inst)
    pb.shikigami[0].shield = -1                    # 破甲 1：不成立
    assert "fast" not in g._card_keywords(pa, cdef, inst)
    pb.shikigami[0].shield = -2                    # 式神气破甲 2：成立
    assert "fast" in g._card_keywords(pa, cdef, inst)
    pb.shikigami[0].shield = 0
    pb.shield = -2                                 # 牌手破甲 2：成立
    assert "fast" in g._card_keywords(pa, cdef, inst)


def test_pool_enemy_fragile_or_combat(db, make_game):
    """无往型目标池 enemy_fragile_or_combat：敌方有破甲的在场式神或敌方战斗区式神
    （或关系；含持破甲的敌方牌手）。"""
    cid = 10010197
    db.cards[cid] = F.card(cid, token=True, steps=[F.dmg(1)],
                           target=T(kind="choose", pool="enemy_fragile_or_combat"))
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    inst = give(g, 0, cid)
    assert g.legal_targets(0, inst) == []          # 无破甲且战斗区空：空池
    move(g, 1, 0)                                  # 战斗区式神入池（无破甲也算）
    pb.shikigami[1].level = 1
    pb.shikigami[1].shield = -1                    # 破甲准备区式神入池
    got = g.legal_targets(0, inst)
    assert sorted((r.player, r.shikigami) for r in got) == [(1, 0), (1, 1)]
    pb.shield = -2                                 # 牌手持破甲：牌手入池
    assert Ref(player=1) in g.legal_targets(0, inst)


def test_pool_enemy_fragile_or_combat_veiled(db, make_game):
    """无往帷幕过滤（全卡盘点）：敌方战斗区式神持[帷幕]且无破甲目标时无合法目标、
    此牌无法使用；持破甲但持[帷幕]的敌方式神同样不可选（牌手无帷幕不受影响）。"""
    cid = 10010198
    db.cards[cid] = F.card(cid, token=True, steps=[F.dmg(1)],
                           target=T(kind="choose", pool="enemy_fragile_or_combat"))
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    move(g, 1, 0)                                  # 战斗区式神持帷幕、无破甲
    pb.shikigami[0].keywords.append("veil")
    inst = give(g, 0, cid)
    assert g.legal_targets(0, inst) == []          # 无合法目标
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": inst.uid,
                 "target": Ref(player=1, shikigami=0)})   # 帷幕目标出牌报错
    with pytest.raises(IllegalAction):
        g.apply({"op": "play_card", "uid": inst.uid})    # 无目标亦不可用
    # 持破甲但持帷幕的敌方式神同样不可选
    g2 = make_game()
    pa2, pb2 = F.battle_setup(g2, {0: 1})
    pb2.shikigami[1].level = 1
    pb2.shikigami[1].shield = -1
    pb2.shikigami[1].keywords.append("veil")
    inst2 = give(g2, 0, cid)
    assert g2.legal_targets(0, inst2) == []
    # 破甲牌手不受帷幕影响（牌手无帷幕）仍可指定
    pb2.shield = -1
    assert g2.legal_targets(0, inst2) == [Ref(player=1)]


def test_event_amount_cap(db, make_game):
    """_step_amount {"event": key, "cap": n}：事件引用值经上限截断（觉醒·铃鹿御前
    "至多获得3点破甲"型）；不超过上限时取原值。"""
    cid = 10010183
    db.cards[cid] = F.card(
        cid, card_type="form", level=1, token=True,
        abilities=[F.EffectBlock(
            when="on_player_damaged", condition={"player": "self"},
            steps=[F.Step(op="gain_shield",
                          amount={"event": "amount", "cap": 3}, kind="fragile",
                          target=T(kind="context", key="damaged_player"))])])
    g, pa, pb = _mech_game(make_game)
    play(g, 0, cid)
    g.deal_to_player(0, 5, Ref(player=1, shikigami=0))
    g._drain_queue()
    assert pa.shield == -3                         # min(5, 3)：上限截断
    # 不破上限取原值（开新局：避免既有破甲加伤抬高事件值干扰读数）
    g2 = make_game()
    pa2, pb2 = g2.state.players
    pa2.orb = 9
    play(g2, 0, cid)
    g2.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    g2._drain_queue()
    assert pa2.shield == -2                        # min(2, 3) = 2


# ==========================================================================
# 惊鸿之舞批次：random_branch / 分支条件键 / 鼓舞随机关键字槽 /
# highest_power 过滤 / grant_keyword scope="turn"
# ==========================================================================

def test_random_branch_condition_filter(db, make_game):
    """random_branch：只从条件通过的分支中均等随机（不满足的分支永不入选）；
    无满足分支时空操作。"""
    cid = 10010160
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(
        op="random_branch",
        branches=[
            {"condition": {"player_health_le": 0},            # 永不满足
             "steps": [{"op": "draw", "count": 1}]},
            {"condition": {"player_missing_health_ge": 99},   # 永不满足
             "steps": [{"op": "gain_orb", "amount": 1}]},
            {"condition": None,                               # 恒真：唯一入选
             "steps": [{"op": "gain_shield", "amount": 5,
                        "target": {"kind": "all", "pool": "self_player"}}]},
        ])])
    cid2 = 10010161
    db.cards[cid2] = F.card(cid2, token=True, steps=[F.Step(
        op="random_branch",
        branches=[{"condition": {"player_health_le": 0},
                   "steps": [{"op": "draw", "count": 1}]}])])
    g, pa, pb = _mech_game(make_game)
    pa.orb = 2
    deck0 = len(pa.zones["deck"])
    play(g, 0, cid)
    assert pa.shield == 5                    # 唯一满足分支执行
    assert len(pa.zones["deck"]) == deck0    # draw 分支未执行
    assert pa.orb == 1                       # gain_orb 分支未执行
    play(g, 0, cid2)                         # 无满足分支：空操作不报错
    assert len(pa.zones["deck"]) == deck0


def test_kanko_enemy_gate_keys(db, make_game):
    """惊鸿之舞分支新条件键（全卡盘点）：enemy_alive_exists（敌方有未气绝式神）/
    enemy_power_ge（敌方有力量>=n 的未气绝式神，读 eff_power；气绝者不计）。"""
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})       # B 全员 1 级在场
    ev = {}
    assert g._match({"enemy_alive_exists": True}, ev, 0)
    assert not g._match({"enemy_power_ge": 6}, ev, 0)      # B 最高力量 3（白狼位）
    pb.shikigami[0].temp_power = 4                         # 3+4=7
    assert g._match({"enemy_power_ge": 6}, ev, 0)
    pb.shikigami[0].defeated = True                        # 气绝者不计入门槛
    assert not g._match({"enemy_power_ge": 6}, ev, 0)
    for s in pb.shikigami:
        s.defeated = True
    assert not g._match({"enemy_alive_exists": True}, ev, 0)


def test_prefer_alive_random_backfill(db, make_game):
    """惊鸿之舞"优先赋予未气绝的己方式神"（prefer_alive 取样键，全卡盘点）：随机选取
    先从未气绝子集取样，不足 n 再由气绝者补足。"""
    cid = 10010193
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(
        op="buff_power", amount=1, perm=True,
        target=T(kind="all", pool="friendly_shikigami",
                 include_defeated=True, random=2, prefer_alive=True))])
    # 未气绝 ≥ 2：只取未气绝（气绝者永不被取）
    g, pa, pb = _mech_game(make_game)
    for i in (1, 2, 3):
        pa.shikigami[i].level = 1
    pa.shikigami[3].defeated = True
    play(g, 0, cid)
    assert pa.shikigami[3].perm_power == 0                 # 气绝者未被取
    assert sum(s.perm_power for s in pa.shikigami) == 2    # 恰两名未气绝各 +1
    # 仅 1 名未气绝：取其 + 由气绝者补足第 2 名
    g2, pa2, pb2 = _mech_game(make_game)
    for i in (1, 2, 3):
        pa2.shikigami[i].level = 1
        pa2.shikigami[i].defeated = True
    play(g2, 0, cid)
    assert pa2.shikigami[0].perm_power == 1                # 未气绝者必被取
    assert sum(s.perm_power for s in pa2.shikigami) == 2   # 第 2 名由气绝者补足


def test_kanko_branch_condition_keys(db, make_game):
    """惊鸿分支条件键：friendly_defeated_exists / player_health_le /
    player_missing_health_ge / combat_occupied。"""
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    ev = {}
    assert not g._match({"friendly_defeated_exists": True}, ev, 0)
    assert not g._match({"combat_occupied": "friendly"}, ev, 0)
    assert g._match({"player_health_le": 30}, ev, 0)
    assert not g._match({"player_health_le": 29}, ev, 0)
    assert not g._match({"player_missing_health_ge": 6}, ev, 0)
    pa.health = 24
    assert g._match({"player_missing_health_ge": 6}, ev, 0)
    move(g, 0, 0)
    assert g._match({"combat_occupied": "friendly"}, ev, 0)
    s = pa.shikigami[1]
    s.level = 1
    s.defeated = True
    assert g._match({"friendly_defeated_exists": True}, ev, 0)


def test_basic_boost_keyword_random_slot(db, make_game):
    """鼓舞随机关键字（basic_boost keyword_random）：玩家级槽至多一个、后授予替换
    已有；消耗加成的攻击中临时授予攻击者、随加成消耗清除。"""
    ca, cb = 10010162, 10010163
    db.cards[ca] = F.card(ca, token=True, steps=[F.Step(
        op="basic_boost", power=2, shield=2, keyword_random=["combo"])])
    db.cards[cb] = F.card(cb, token=True, steps=[F.Step(
        op="basic_boost", power=2, shield=2, keyword_random=["remote"])])
    g, pa, pb = _mech_game(make_game)
    pb.shield = 0
    play(g, 0, ca)
    assert pa.ext.get("boost_keyword") == "combo"
    play(g, 0, cb)                           # 后授予替换已有
    assert pa.ext.get("boost_keyword") == "remote"
    hp0 = pb.health
    g.apply({"op": "assault", "index": 0})
    assert pb.health == hp0 - 7              # 一段 3 + 两笔战力叠加 4（remote——非 combo 两段）
    assert "boost_keyword" not in pa.ext     # 随加成消耗清除
    # 槽中关键字在攻击中临时授予：combo 两段各 5，战斗后经 attack_buffs 移除
    g2, pa2, pb2 = _mech_game(make_game)
    pb2.shield = 0
    play(g2, 0, ca)
    hp1 = pb2.health
    a2 = pa2.shikigami[0]
    g2.apply({"op": "assault", "index": 0})
    assert pb2.health == hp1 - 10            # combo：(3+2) × 2 段
    assert "combo" not in a2.keywords        # 战斗结束移除
    assert "boost_keyword" not in pa2.ext


def test_grant_keyword_scope_turn(db, make_game):
    """grant_keyword scope="turn"：当回合结束移除——敌方回合授予的也在该敌方回合
    结束移除；[不屈]被触发后正常消耗（不到回合结束）。"""
    sid = 10010164
    db.cards[sid] = F.card(sid, token=True, steps=[F.Step(
        op="grant_keyword", keyword="veil", scope="turn", target=T(kind="self"))])
    # 己方回合授予 → 己方回合结束移除
    g, pa, pb = _mech_game(make_game)
    play(g, 0, sid)
    s = pa.shikigami[0]
    assert "veil" in s.keywords
    pass_turns(g, 1)
    assert "veil" not in s.keywords
    # 敌方回合开始触发授予 → 该敌方回合结束移除
    fid = 10010166
    db.cards[fid] = F.card(
        fid, card_type="form", level=1, token=True,
        abilities=[F.EffectBlock(
            when="on_turn_start",
            steps=[F.Step(op="grant_keyword", keyword="veil", scope="turn",
                          target=T(kind="self"))])])
    g2, pa2, pb2 = _mech_game(make_game)
    play(g2, 0, fid)
    s2 = pa2.shikigami[0]
    assert "veil" not in s2.keywords         # 己方回合开始已过，未授予
    pass_turns(g2, 1)                        # B 回合开始：触发授予
    assert "veil" in s2.keywords
    g2._destroy_form(pa2, 0, "test")         # 防止下回合开始重复授予干扰断言
    pass_turns(g2, 1)                        # B 回合结束：移除
    assert "veil" not in s2.keywords
    # 不屈一次性消耗语义不变：触发保留 1 血后即移除，不到回合结束
    g3, pa3, pb3 = _mech_game(make_game)
    s3 = pa3.shikigami[0]
    s3.one_shot_keywords.append("unyielding")
    g3.deal_to_shikigami(Ref(player=0, shikigami=0), 99, Ref(player=1, shikigami=0))
    assert s3.health == 1
    assert "unyielding" not in s3.one_shot_keywords


def test_highest_power_filter(db, make_game):
    """TargetSpec highest_power：先按力量最高过滤（并列全保留），再经 random 键均等取
    （惊鸿之舞"力量最高"项；读 eff_power）。"""
    cid = 10010165
    db.cards[cid] = F.card(cid, token=True, steps=[F.dmg(
        1, target=T(kind="all", pool="enemy_shikigami",
                    highest_power=True, random=1))])
    g, pa, pb = _mech_game(make_game)
    pb.shikigami[1].level = 1
    pb.shikigami[2].level = 1
    pb.shikigami[1].temp_power = 2           # 5 力（并列最高）
    pb.shikigami[2].temp_power = 2           # 5 力（并列最高）
    play(g, 0, cid)
    hurt = [i for i, s in enumerate(pb.shikigami) if s.health < s.max_health]
    assert len(hurt) == 1
    assert hurt[0] in (1, 2)                 # 只打并列最高之一（3 力 0 号位不入选）


# ---------- TargetSpec 块内随机目标复用（memo 键）/ 含气绝过滤（include_defeated） ----------

def test_target_memo_random_reuse(db, make_game):
    """TargetSpec memo 键（须与 random 同用）：首次取样结果存入 ctx.memo[key]，同块
    后续同 key 的解析直接复用、不再重新取样/过滤（惊鸿之舞"同一随机目标获得2力量
    与[贯通]"——两步须落到同一式神）。"""
    cid = 10010166
    spec = T(kind="all", pool="friendly_shikigami", random=1, memo="dance_target")
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="buff_power", amount=2, target=spec),
        F.Step(op="grant_keyword", keyword="piercing", target=spec)])
    g, pa, pb = _mech_game(make_game)
    pa.shikigami[1].level = 1
    pa.shikigami[2].level = 1                        # 3 名在场，随机取 1
    play(g, 0, cid)
    buffed = [i for i, s in enumerate(pa.shikigami) if s.temp_power == 2]
    pierced = [i for i, s in enumerate(pa.shikigami) if "piercing" in s.keywords]
    assert len(buffed) == 1
    assert buffed == pierced                         # 两步复用同一随机目标


def test_include_defeated_random_perm_buff(db, make_game):
    """TargetSpec include_defeated：friendly_shikigami 池纳入未离场的气绝式神（口径同
    friendly_defeated 池：defeated 且未离场且等级 >=1）；气绝式神可获永久增益记账
    （当前生命不随上限上调；惊鸿之舞"随机两名己方式神（无论是否气绝）各永久+1/+1"）。
    同 memo 键使 +1 力量与 +1 生命落到同两名。"""
    cid = 10010167
    spec = T(kind="all", pool="friendly_shikigami", include_defeated=True,
             random=2, memo="dance_pair")
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="buff_power", amount=1, perm=True, target=spec),
        F.Step(op="buff_health", amount=1, perm=True, target=spec)])
    g, pa, pb = _mech_game(make_game)
    d = pa.shikigami[2]
    d.level = 2
    d.defeated = True                                # 气绝（未离场、等级 >=1）：纳入池
    d.health = 0
    play(g, 0, cid)                                  # 池 = 在场 0 号 + 气绝 2 号（恰 2 名）
    got_power = [i for i, s in enumerate(pa.shikigami) if s.perm_power == 1]
    got_health = [i for i, s in enumerate(pa.shikigami) if s.perm_health == 1]
    assert got_power == [0, 2] and got_health == [0, 2]   # 含气绝者；两步同目标
    assert d.defeated and d.health == 0              # 气绝时上限上调不同步当前生命


# ---------- 派系永久/当前分离（perm_faction）与衍生物派系继承 ----------

def test_summon_inherits_source_perm_faction(db, make_game):
    """召唤物进场派系 = 召唤效果来源式神的 perm_faction；无来源式神（中立牌）时回退
    召唤物 def faction。式神 perm_faction 组建时定死为 def faction。"""
    tom = 10010199
    db.shikigami[tom] = F.shiki(tom, kind="summon", name="番茄", power=0, health=3,
                                faction="紫岩")
    cid = 10010168
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(op="summon", shikigami=tom)])
    g, pa, pb = _mech_game(make_game)
    assert pa.shikigami[0].perm_faction == "红莲"    # 组建时定死（base_db 100101 红莲）
    play(g, 0, cid)                                  # 来源 = 100101（红莲）
    wall = pa.shikigami[-1]
    assert wall.faction == "红莲" and wall.perm_faction == "红莲"   # 非 def 的紫岩
    cid2 = 10010169
    db.cards[cid2] = F.card(cid2, shikigami=None, token=True,
                            steps=[F.Step(op="summon", shikigami=tom)])
    play(g, 0, cid2)                                 # 中立牌无来源式神：回退 def faction
    assert pa.shikigami[-1].faction == "紫岩"
    assert pa.shikigami[-1].perm_faction == "紫岩"


def test_transform_inherits_source_perm_faction(db, make_game):
    """变形物进场派系 = 变形效果来源式神的 perm_faction（无来源回退变形物 def faction）。"""
    tom = 10010198
    db.shikigami[tom] = F.shiki(tom, kind="transform", name="纸人", power=1, health=1,
                                faction="青岚")
    trans = 10010170
    db.cards[trans] = F.card(trans, token=True, steps=[
        F.Step(op="transform", into=tom, target=T(kind="self"))])
    g, pa, pb = _mech_game(make_game)
    play(g, 0, trans)                                # 来源 = 100101（红莲）
    s = pa.shikigami[0]
    assert s.id == tom
    assert s.faction == "红莲" and s.perm_faction == "红莲"


def test_transform_replace_upgrade_and_level_carryback(db, make_game):
    """变形物/替换物可在回合开始阶段正常升级（2026-08 定案）：lowest 规则把变形/替换
    实体纳入候选与最低等级比较（与正式式神一视同仁）；0 级替换物升至 1 级能力进场
    照常注册倒计时块；变形期间升过的级解除变形时带回原式神（覆盖快照等级，已结算
    效果不回滚）；召唤物（kind="summon"）仍不可升级（错误文案保留）。"""
    PAPER, TOM2, WALL = 100199, 100198, 100197
    db.shikigami[PAPER] = F.shiki(PAPER, kind="transform", name="纸人", power=1, health=1)
    db.shikigami[TOM2] = F.shiki(
        TOM2, kind="replace", name="番茄·觉醒", power=2, health=2,
        ability=F.EffectBlock(countdown=2, steps=[F.Step(op="draw", count=1)]))
    db.shikigami[WALL] = F.shiki(WALL, kind="summon", name="墙", power=0, health=2)
    db.cards[10010153] = F.card(10010153, token=True,
                                steps=[F.Step(op="summon", shikigami=WALL)])
    g = make_game()
    pa = g.state.players[0]
    pa.shikigami[1].level = pa.shikigami[2].level = 1   # 座 1/2 升 1；座 3 留 0
    g._transform_shikigami(pa, 0, PAPER)                # 变形物继承等级 1
    g._replace_shikigami(pa, 3, TOM2)                   # 替换物继承等级 0
    paper, tom = pa.shikigami[0], pa.shikigami[3]
    assert paper.kind == "transform" and paper.level == 1
    assert tom.kind == "replace" and tom.level == 0
    assert g.legal_upgrade_indices(0) == [3]            # lowest：替换实体纳入候选/比较
    g.state.phase, pa.upgrades = "upgrade", 1
    g.apply({"op": "upgrade", "index": 3})              # 替换物 0→1：能力进场注册倒计时
    assert tom.level == 1 and tom.countdown == 2 and tom.countdown_block is not None
    assert g.legal_upgrade_indices(0) == [0, 1, 2, 3]   # 全员 1 级：变形物同台可比
    g.state.phase, pa.upgrades = "upgrade", 1
    g.apply({"op": "upgrade", "index": 0})              # 变形物 1→2
    assert paper.level == 2
    g._untransform(0, 0)                                # 解除变形：等级带回原式神
    assert pa.shikigami[0].id == 100101 and pa.shikigami[0].level == 2
    pa.orb = 1
    g.apply({"op": "play_card", "uid": give(g, 0, 10010153).uid})   # 召唤物进场
    g.state.phase, pa.upgrades = "upgrade", 1
    with pytest.raises(IllegalAction, match="召唤物不能升级"):
        g.apply({"op": "upgrade", "index": 4})          # 召唤物仍拒绝


# ---------- 记仇复制 × 雪球（echo_event_card × generate / auto_use from_hand） ----------

def _jue_vs_xuenv(gdb):
    """觉方（无雪女）vs 雪女方的对局（记仇 2019/吹雪/流霰/雪球，at_date(20191212)）。"""
    from core.model import GameConfig
    from core.setup import new_game
    db2 = gdb.at_date(20191212)
    ta = [100108, 100112, 100116, 100115]            # 青岚+红莲（觉带队，无雪女）
    tb = [100121, 100112, 100116, 100115]            # 雪女带队，同派系组合
    return new_game(db2, ("A", ta, F.deck_of(*ta)), ("B", tb, F.deck_of(*tb)),
                    seed=1, first=0, shuffle_team=False, mulligan=False,
                    config=GameConfig(auto_skip_upgrade=True))


def test_echo_generate_enters_listener_hand(gdb):
    """记仇复制敌方吹雪（觉方队伍无雪女）："将一张'雪球'置入手牌"置入监听控制者
    （觉方）手牌，复制的伤害目标强制为施法者雪女；该雪球因雪女未出战而打不出。"""
    g = _jue_vs_xuenv(gdb)
    pa, pb = F.battle_setup(g, {0: 2, 2: 1})         # 觉 2 级（记仇 2 级牌）；B 全员 1 级
    play(g, 0, 10010806)                             # 记仇：注册一次性监听
    pass_turns(g)                                    # → B 回合
    pb.orb = 9
    hp_a = pa.shikigami[2].health
    hp_x = pb.shikigami[0].health                    # 雪女
    play(g, 1, 10012102, target=Ref(player=0, shikigami=2))   # B 吹雪 → A 己方式神
    assert pa.shikigami[2].health == hp_a - 3        # 原效果 3 伤
    assert pb.shikigami[0].health == hp_x - 3        # 复制：目标=施法者雪女
    assert any(c.id == 10012151 for c in pa.hand)    # 雪球置入觉方手牌
    snow = next(c for c in pa.hand if c.id == 10012151)
    pass_turns(g)                                    # → A 回合
    with pytest.raises(IllegalAction, match="未出战"):
        g.apply({"op": "play_card", "uid": snow.uid})  # 雪女未出战：雪球不可用


def test_echo_auto_use_from_hand_targets_caster(gdb):
    """记仇复制敌方流霰：自动使用监听方（觉方）手牌中的所有'雪球'，目标强制为施法者
    （敌方雪女）——from_hand 读取监听方手牌、目标继承复制的选择目标（施法者）、
    计入觉方的从手牌使用记账。"""
    g = _jue_vs_xuenv(gdb)
    pa, pb = F.battle_setup(g, {0: 2, 2: 1})
    pb.shikigami[0].level = 3                        # 雪女 3 级（流霰 3 级牌）
    give(g, 0, 10012151)                             # 觉方手牌先有一张雪球
    play(g, 0, 10010806)                             # 记仇：注册监听
    pass_turns(g)                                    # → B 回合
    pb.orb = 9
    hp_x = pb.shikigami[0].health
    play(g, 1, 10012107, target=Ref(player=0, shikigami=2))   # B 流霰 → A 己方式神
    assert not any(c.id == 10012151 for c in pa.hand)         # 觉方雪球已被自动使用
    assert pb.shikigami[0].health == hp_x - 1        # 雪球 1 伤强制打到施法者雪女
    assert pa.ext["snowball_used_game"] == 1         # 从手牌使用记账（觉方）


def test_awakened_xuenv_stun_shikigami_only(gdb):
    """觉醒·雪女（全卡盘点(7)）：[眩晕]受到雪女伤害的式神——受伤者是式神（无论敌我）；
    雪女伤害牌手不再把牌手眩晕。"""
    g = _jue_vs_xuenv(gdb)
    pa, pb = F.battle_setup(g, {0: 2})
    pb.shikigami[0].level = 3                        # 雪女 3 级（觉醒 3 级牌）
    pass_turns(g)                                    # → B 回合
    pb.orb = 9
    play(g, 1, 10012108)                             # 觉醒·雪女
    g.apply({"op": "assault", "index": 0})           # 雪女直接攻击 A 牌手
    assert pa.health == 26                           # 战斗伤害照常（觉醒 +2 力量 = 4 攻）
    assert not pa.ext.get("stuns")                   # 牌手不被眩晕
    play(g, 1, 10012102, target=Ref(player=0, shikigami=0))   # 吹雪打 A 式神
    assert pa.shikigami[0].is_stunned                # 式神照常被眩晕


# ---------- 手牌限定卡牌触发器（血怒型）/ 条件关键字 player_health_ge（血香型） ----------

def test_card_trigger_hand_only_damage_boost_stacks(db, make_game):
    """血怒型"每当敌方牌手获得生命时，此牌伤害+1"：CardDef.triggers 游离触发块 +
    card_in_hand 门控（仅手牌中触发）——on_heal {target_kind: player,
    target_side: enemy} 时手牌本卡实例 damage_boost 累加（可叠加入口，无 once_key）。"""
    cid = 10010187
    cdef = F.card(cid, shikigami=100101, level=1, token=True,
                  steps=[F.Step(op="damage", amount=1,
                                target=T(kind="all", pool="enemy_player"))])
    cdef.triggers = [F.block(
        F.Step(op="add_mod", to="hand", key="damage_boost", amount=1),
        when="on_heal",
        condition={"target_kind": "player", "target_side": "enemy",
                   "card_in_hand": True})]
    db.cards[cid] = cdef
    g, pa, pb = _mech_game(make_game)
    pb.health = 20
    g.heal(Ref(player=1), 3)             # 手牌无本卡实例：不触发（card_in_hand 门控）
    g._drain_queue()
    g.heal(Ref(player=0), 1)             # 己方牌手治疗：条件不满足，不触发
    g._drain_queue()
    inst = give(g, 0, cid)
    assert not inst.mods
    g.heal(Ref(player=1), 3)             # 敌方牌手获得生命：+1
    g._drain_queue()
    assert inst.mods.get("damage_boost") == 1
    g.heal(Ref(player=1), 3)             # 再次：可叠加 +1
    g._drain_queue()
    assert inst.mods.get("damage_boost") == 2
    pb.health = 30
    g.apply({"op": "play_card", "uid": inst.uid})
    assert pb.health == 27               # 伤害 1 + 增强 2


def test_conditional_keyword_player_health_ge(db, make_game):
    """conditional_keywords 算子 player_health_ge：己方牌手当前生命 ≥ n 时授予关键字
    （血香型条件[连击]"若你生命值为30"），低于阈值不授予。"""
    cid = 10010188
    db.cards[cid] = F.card(cid, token=True, card_type="combat", conditional_keywords=[
        {"keyword": "combo", "player_health_ge": 30}])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    inst = give(g, 0, cid)
    cdef = db.cards[cid]
    assert "combo" in g._card_keywords(pa, cdef, inst)      # 满生命 30：成立
    pa.health = 29
    assert "combo" not in g._card_keywords(pa, cdef, inst)  # 低于 30：不成立


# ==================== 月夜幻响包第二批（磨牌/移除/交互选择/护甲破甲扩展） ====================


def test_remove_deck(db, make_game):
    """磨牌 op（孟婆类）：牌库底/顶 N 张移入 exiled——不进墓地；默认磨敌方，
    有选择目标（"选择一个牌手"）时按目标牌手；position="top" 磨牌库顶。"""
    cid = 10010192
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(op="remove_deck", count=2)])
    cid2 = 10010193
    db.cards[cid2] = F.card(cid2, token=True,
                            target=T(kind="choose", pool="any_character"),
                            steps=[F.Step(op="remove_deck", count=3, position="top")])
    g = make_game()
    pa, pb = F.battle_setup(g)
    b_deck = len(pb.deck)
    play(g, 0, cid)
    assert len(pb.deck) == b_deck - 2               # 敌方牌库底 2 张移除
    assert len(pb.zones.get("exiled", [])) == 2     # 进 exiled
    assert len(pb.graveyard) == 0                   # 不进墓地
    top_ids = [c.id for c in pa.deck[:3]]
    play(g, 0, cid2, target=Ref(player=0))          # 选择自己：磨己方牌库顶 3 张
    assert [c.id for c in pa.zones["exiled"]] == top_ids


def test_conditional_keyword_enemy_deck_le(db, make_game):
    """conditional_keywords 算子 enemy_deck_le：敌方牌库张数 ≤ n 时授予关键字
    （意外之喜型条件[瞬发]），高于阈值不授予。"""
    cid = 10010189
    db.cards[cid] = F.card(cid, token=True, card_type="combat", conditional_keywords=[
        {"keyword": "fast", "enemy_deck_le": 16}])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    inst = give(g, 0, cid)
    cdef = db.cards[cid]
    assert len(pb.deck) > 16
    assert "fast" not in g._card_keywords(pa, cdef, inst)   # 敌方牌库 > 16：不授予
    del pb.deck[16:]
    assert "fast" in g._card_keywords(pa, cdef, inst)       # ≤ 16：授予


def test_conditional_mods_double_damage(db, make_game):
    """conditional_mods 装配 + double_damage：满足[增强]条件（敌方牌库 ≤ 16）打出时
    写入实例修饰，伤害在"护甲计算前1"翻倍（汤盆冲撞）；不满足不翻倍。"""
    cid = 10010190
    db.cards[cid] = F.card(cid, token=True, steps=[F.dmg(4)], target=CHOOSE_ENEMY,
                           conditional_mods=[
                               {"enemy_deck_le": 16, "mods": {"double_damage": True}}])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pb.shikigami[0].health = 6
    play(g, 0, cid, target=Ref(player=1, shikigami=0))
    assert pb.shikigami[0].health == 2              # 敌方牌库 > 16：不翻倍（6 - 4）
    g2 = make_game(2)
    pa2, pb2 = F.battle_setup(g2, {0: 1})
    del pb2.deck[16:]
    pb2.shikigami[0].health = 6
    play(g2, 0, cid, target=Ref(player=1, shikigami=0))
    assert pb2.shikigami[0].defeated                # ≤ 16：翻倍（6 - 8 → 气绝）


def test_conditional_mods_form_stats(db, make_game):
    """conditional_mods 形态身材：满足[增强]条件打出时 form_power_delta/form_health_delta
    写入实例，结附时生效（牙牙我们走"此牌获得3力量和3生命"）；不满足为原身材。"""
    cid = 10010191
    db.cards[cid] = F.card(cid, token=True, card_type="form",
                           form_power=5, form_health=7, keywords=["piercing"],
                           conditional_mods=[
                               {"enemy_deck_le": 16,
                                "mods": {"form_power_delta": 3, "form_health_delta": 3}}])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    play(g, 0, cid)
    s = pa.shikigami[0]
    assert (s.base_power, s.max_health) == (5, 7)   # 敌方牌库 > 16：原身材
    g2 = make_game(2)
    pa2, pb2 = F.battle_setup(g2, {0: 1})
    del pb2.deck[16:]
    play(g2, 0, cid)
    s2 = pa2.shikigami[0]
    assert (s2.base_power, s2.max_health) == (8, 10)  # ≤ 16：+3/+3


def test_purge_copies_on_card_played(db, make_game):
    """奈何桥头：形态能力挂 on_card_played（双方用牌均触发），按事件 card_id 移除
    用牌方手牌与牌库中的全部同名牌（进 exiled）；刚使用的那张已离手不受影响，
    未用牌方的同名牌不受影响。"""
    form = 10010162
    db.cards[form] = F.card(form, token=True, card_type="form",
                            form_power=4, form_health=6,
                            abilities=[F.block(F.Step(op="purge_copies"),
                                               when="on_card_played")])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    play(g, 0, form)                                # 结附形态（token 牌：牌库无同名）
    victim = 10010351                               # 自定义非衍生卡（1 级，属 100103）
    db.cards[victim] = F.card(victim, shikigami=100103, level=1)
    deck_copy = F.CardInstance(uid=g.state.next_uid, id=victim)
    g.state.next_uid += 1
    pb.deck.append(deck_copy)                       # B 牌库 1 张同名牌
    give(g, 1, victim)                              # B 手牌 1 张同名牌（另一张由 play 发）
    give(g, 0, victim)                              # A 手牌 1 张同名牌：不受影响
    pass_turns(g, 1)                                # 换 B 回合
    play(g, 1, victim)                              # B 使用同名牌 → 移除 B 手牌+牌库同名
    assert not any(c.id == victim for c in pb.hand)
    assert not any(c.id == victim for c in pb.deck)
    assert sum(1 for c in pb.zones.get("exiled", []) if c.id == victim) == 2
    assert any(c.id == victim for c in pb.graveyard)    # 刚使用的那张在墓地（非移除）
    assert any(c.id == victim for c in pa.hand)         # 未用牌方的同名牌保留


def test_discard_pick_choice(db, make_game):
    """交互弃牌（意外之喜）：discard_pick 挂起 pending_choice（kind="discard_pick"），
    挂起期间只接受 choose；非作答方/非法 uid 报错；作答后弃置并入墓地、续跑剩余步骤。"""
    cid = 10010194
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.Step(op="discard_pick"), F.Step(op="draw", count=1)])
    g = make_game()
    pa, pb = F.battle_setup(g)
    other = give(g, 0, 10010101)
    play(g, 0, cid)
    pend = g.state.pending_choice
    assert pend is not None and pend["kind"] == "discard_pick"
    assert other.uid in pend["options"]
    with pytest.raises(IllegalAction):              # 挂起期间非 choose 指令被拒
        g.apply({"op": "end_turn"})
    with pytest.raises(IllegalAction):              # 非作答方
        g.apply({"op": "choose", "uid": other.uid, "player": 1})
    with pytest.raises(IllegalAction):              # 不在可选之列
        g.apply({"op": "choose", "uid": 999999, "player": 0})
    hand_before = len(pa.hand)
    g.apply({"op": "choose", "uid": other.uid, "player": 0})
    assert other in pa.graveyard                    # 弃置入墓地
    assert g.state.pending_choice is None
    assert len(pa.hand) == hand_before              # 续块执行 draw：-1 弃 +1 抽


def test_card_name_two_stage_purge(db, make_game):
    """忘忧的旋律两级选择（kind="card_name"）：stage="shikigami" 选敌方式神（含气绝，
    token/衍生牌不入池）→ stage="card" 选其可构筑牌名 → 移除其手牌与牌库全部同名牌。"""
    cid = 10010195
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(op="purge_named_card")])
    db.cards[10010251] = F.card(10010251, shikigami=100102, token=True)  # 衍生牌不入池
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pb.shikigami[1].defeated = True                 # 气绝式神仍可选
    give(g, 1, 10010203)
    play(g, 0, cid)
    pend = g.state.pending_choice
    assert pend["kind"] == "card_name" and pend["stage"] == "shikigami"
    assert 100102 in pend["options"]                # 含气绝式神
    g.apply({"op": "choose", "choice": 100102, "player": 0})
    pend = g.state.pending_choice
    assert pend["stage"] == "card"
    assert 10010201 in pend["options"]              # 可构筑本家卡入池
    assert 10010251 not in pend["options"]          # token 不入池
    with pytest.raises(IllegalAction):
        g.apply({"op": "choose", "choice": 10010301, "player": 0})  # 非该式神的牌
    g.apply({"op": "choose", "choice": 10010203, "player": 0})
    assert g.state.pending_choice is None
    assert not any(c.id == 10010203 for c in pb.hand)
    assert not any(c.id == 10010203 for c in pb.deck)
    assert any(c.id == 10010203 for c in pb.zones.get("exiled", []))
    assert any(c.id == 10010203 for c in pa.deck)   # 使用方（A）的同名牌不受影响


def test_hand_lacks_generate_gate(db, make_game):
    """hand_lacks 条件键（天井下基础能力型）：己方回合结束且手牌无指定 id 时生成该牌；
    已有同名手牌时不生成；非己方回合不触发。"""
    token = 10010151
    db.cards[token] = F.card(token, token=True)
    db.shikigami[100101].ability = F.block(
        F.Step(op="generate", card_id=token),
        when="on_turn_end", condition={"hand_lacks": token, "active": "self"})
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pass_turns(g, 1)                                # A 回合结束：手牌无 token → 生成
    assert sum(1 for c in pa.hand if c.id == token) == 1
    pass_turns(g, 2)                                # B 结束（非己方）→ A 结束（已有 token）
    assert sum(1 for c in pa.hand if c.id == token) == 1


def _add_lingli(db, cid=10010151):
    """妖怪屋·灵力型 token：获得 1 点护甲的法术 + [增强]计次触发器（回合开始移除
    己方护甲/敌方破甲时 shield_boost +1，card_in_hand 门控）。"""
    db.cards[cid] = F.card(
        cid, token=True,
        steps=[F.Step(op="gain_shield", amount=1, target=T(kind="self"))],
        triggers=[
            F.block(F.Step(op="add_mod", to="hand", key="shield_boost"),
                    when="on_shield_changed",
                    condition={"reason": "turn_start_clear", "kind": "shield",
                               "target_side": "friendly", "gained": False,
                               "card_in_hand": True}),
            F.block(F.Step(op="add_mod", to="hand", key="shield_boost"),
                    when="on_shield_changed",
                    condition={"reason": "turn_start_clear", "kind": "fragile",
                               "target_side": "enemy", "gained": False,
                               "card_in_hand": True}),
        ])
    return cid


def test_shield_boost_charge_on_turn_start_clear(db, make_game):
    """灵力[增强]计次（回合开始移除挂点）：每个被回合开始移除护甲的己方角色 /
    被移除破甲的敌方角色各 +1（实例级叠加，card_in_hand 门控）；打出时 shield_boost
    累加进获得量。保留的（keep）与未移除的角色不计。"""
    token = _add_lingli(db)
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    inst = give(g, 0, token)
    pa.shikigami[0].shield = 3                      # 己方护甲 ×2（式神 + 牌手）
    pa.shield = 2
    pb.shikigami[0].shield = -2                     # 敌方破甲 ×1
    pass_turns(g, 1)                                # B 回合开始：敌方破甲移除 +1
    assert inst.mods.get("shield_boost") == 1
    pass_turns(g, 1)                                # A 回合开始：己方护甲 ×2 移除 +2
    assert inst.mods.get("shield_boost") == 3
    inst2 = give(g, 0, token)                       # 后入手的同名实例：独立计数
    assert not inst2.mods
    pa.orb = 9
    g.apply({"op": "play_card", "uid": inst.uid})
    assert pa.shikigami[0].shield == 4              # 获得 1 + shield_boost 3


def test_strip_shield_memo_and_filter(db, make_game):
    """骚声：strip_shield 整值移除目标护甲/破甲（各发 on_shield_changed）并记
    memo["stripped_shield"]，后续 add_mod（card_id 覆盖写入其他牌）按移除量增强；
    shield_nonzero 过滤键使无护甲/破甲的角色不是合法目标。"""
    lingli = 10010151
    db.cards[lingli] = F.card(lingli, token=True)
    cid = 10010196
    db.cards[cid] = F.card(
        cid, token=True,
        target=T(kind="choose", pool="any_character", shield_nonzero=True),
        steps=[F.Step(op="strip_shield"),
               F.Step(op="add_mod", to="hand", key="shield_boost", card_id=lingli,
                      amount={"memo": "stripped_shield"})])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    inst = give(g, 0, lingli)
    pb.shikigami[1].shield = -3
    with pytest.raises(IllegalAction):              # 无护甲/破甲的角色不可选
        play(g, 0, cid, target=Ref(player=1, shikigami=2))
    play(g, 0, cid, target=Ref(player=1, shikigami=1))
    assert pb.shikigami[1].shield == 0              # 破甲整值移除
    assert inst.mods.get("shield_boost") == 3       # 等量增强手牌灵力


def test_shield_gain_boost_form_aura(db, make_game):
    """欢愉之音（shield_gain_boost 形态标记）：其控制者方角色获得护甲 +1、敌方角色
    获得破甲 +1（获得量增益，"获得护甲/破甲前2"）；敌方获得护甲/己方获得破甲不受影响。"""
    form = 10010197
    db.cards[form] = F.card(form, token=True, card_type="form",
                            form_power=3, form_health=5, tags=["shield_gain_boost"])
    db.cards[10010198] = F.card(10010198, token=True, steps=[
        F.Step(op="gain_shield", amount=1, target=T(kind="all", pool="friendly_character"))])
    db.cards[10010199] = F.card(10010199, token=True, steps=[
        F.Step(op="gain_shield", amount=1, kind="fragile",
               target=T(kind="all", pool="enemy_character"))])
    db.cards[10010200] = F.card(10010200, token=True, steps=[
        F.Step(op="gain_shield", amount=1, target=T(kind="all", pool="enemy_player"))])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1, 1: 1})
    play(g, 0, form)
    play(g, 0, 10010198)
    assert pa.shikigami[1].shield == 2              # 己方角色获得护甲 1+1
    assert pa.shield == 2                           # 牌手同
    play(g, 0, 10010199)
    assert pb.shikigami[0].shield == -2             # 敌方角色获得破甲 1+1（牌手同 -2）
    play(g, 0, 10010200)
    assert pb.shield == -1                          # 敌方获得护甲不加：-2 + 1（未 +2）
    pb.orb = 9
    g.state.active = 1
    play(g, 1, form)                                # 双方同名光环不叠加成 +2
    g.state.active = 0
    pa.shikigami[1].shield = 0
    g._change_shield(Ref(player=0, shikigami=1), 1, "test")
    assert pa.shikigami[1].shield == 2


def test_max_shield_or_fragile_amount(db, make_game):
    """遮雨动态键 {"max_shield_or_fragile": true}：双方所有角色（在场式神 + 牌手）
    |shield| 最大值作为数值（正护甲与负破甲同口径）。"""
    cid = 10010461
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="heal", amount={"max_shield_or_fragile": True},
               target=T(kind="all", pool="self_player"))])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pa.health = 20
    pa.shikigami[0].shield = 2
    pa.shield = 3
    pb.shikigami[1].shield = -5                     # 场上最大：5 破甲
    play(g, 0, cid)
    assert pa.health == 25                          # 恢复 5


def test_summon_stats_memo(db, make_game):
    """妖怪屋的醒转：strip_shield 记 memo → summon stats_memo 覆写召唤物基础身材
    （基础值口径，非增益）；strippable 过滤键：己方目标须有护甲、敌方目标须有破甲。"""
    db.shikigami[900001] = F.shiki(900001, kind="summon", name="妖怪屋",
                                   power=1, health=1)
    cid = 10010462
    db.cards[cid] = F.card(
        cid, token=True,
        target=T(kind="choose", pool="any_character", strippable=True),
        steps=[F.Step(op="strip_shield"),
               F.Step(op="summon", shikigami=900001, stats_memo="stripped_shield")])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pa.shikigami[0].shield = 4
    pb.shikigami[0].shield = 3                      # 敌方护甲：不是合法目标
    with pytest.raises(IllegalAction):
        play(g, 0, cid, target=Ref(player=1, shikigami=0))
    play(g, 0, cid, target=Ref(player=0, shikigami=0))
    assert pa.shikigami[0].shield == 0
    s = pa.shikigami[-1]                            # 召唤物
    assert s.id == 900001
    assert (s.base_power, s.base_health, s.health) == (4, 4, 4)
    assert pa.combat_index == len(pa.shikigami) - 1  # 召唤即入战斗区


def test_consolidate_shields(db, make_game):
    """汇聚：目标以外双方所有角色（在场式神 + 牌手）的护甲/破甲整值清零，
    代数和（正护甲 + 负破甲）加算到目标式神（目标原值不经移除，获得流程自然抵消）。"""
    cid = 10010463
    db.cards[cid] = F.card(cid, token=True,
                           target=T(kind="choose", pool="any_shikigami"),
                           steps=[F.Step(op="consolidate_shields")])
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1, 1: 1, 2: 1})
    pa.shikigami[0].shield = 2
    pa.shikigami[1].shield = -3
    pa.shield = 1
    pb.shikigami[0].shield = 4
    pb.shield = -1                                  # 代数和 2-3+1+4-1 = 3
    play(g, 0, cid, target=Ref(player=0, shikigami=2))
    assert pa.shikigami[2].shield == 3              # 合计为获得护甲
    for holder in (pa.shikigami[0], pa.shikigami[1], pb.shikigami[0]):
        assert holder.shield == 0                   # 其余角色清零
    assert pa.shield == 0 and pb.shield == 0
    # 负向合计：目标原值保留，获得破甲先抵消目标护甲
    pa.shikigami[2].shield = 1
    pb.shikigami[1].shield = -3                     # 代数和 -3（目标护甲不计入）
    play(g, 0, cid, target=Ref(player=0, shikigami=2))
    assert pa.shikigami[2].shield == -2             # 1 护甲 + 3 破甲 → -2
    assert pb.shikigami[1].shield == 0


def test_transform_hand_card(db, make_game):
    """觉醒·天井下转化：手牌 from_id 实例移入 exiled（暂定去向），生成 into_id
    新实例入手并携带原实例修饰（shield_boost 随牌转移）；步骤级 hand_has 条件门控。"""
    lingli, zhiquan = 10010151, 10010152
    db.cards[lingli] = F.card(lingli, token=True)
    db.cards[zhiquan] = F.card(zhiquan, token=True)
    cid = 10010464
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="transform_hand_card", from_id=lingli, into_id=zhiquan,
               condition={"hand_has": lingli})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    inst1 = give(g, 0, lingli)
    inst1.mods["shield_boost"] = 3
    inst2 = give(g, 0, lingli)
    play(g, 0, cid)
    assert inst1 in pa.zones.get("exiled", [])      # 原牌移出（暂定 exiled，待确认）
    assert inst2 in pa.zones.get("exiled", [])
    new = [c for c in pa.hand if c.id == zhiquan]
    assert len(new) == 2
    assert all(next(entry for entry in reversed(g.state.timeline)
                    if entry.get("v") == "hand" and entry.get("u") == c.uid)["pub"]
               for c in new)
    assert sum(c.mods.get("shield_boost", 0) for c in new) == 3  # 增强随牌转移
    assert "_mat" not in new[0].mods
    play(g, 0, cid)                                 # 手牌无灵力：hand_has 门控空过
    assert not any(c.id == lingli for c in pa.zones.get("exiled", [])
                   if c.uid not in (inst1.uid, inst2.uid))


def test_before_defeat_fragile_kill(db, make_game):
    """破碎之音核查（纯数据）：形态能力挂 on_before_defeat + victim_has_fragile +
    source_side=friendly——伤害致死会先消耗破甲（天然不触发），仅直接消灭
    （气绝时仍持破甲）触发对牌手伤害。"""
    form = 10010465
    db.cards[form] = F.card(
        form, token=True, card_type="form", form_power=6, form_health=5,
        abilities=[F.block(
            F.Step(op="damage", amount=3, target=T(kind="context", key="victim_player")),
            when="on_before_defeat",
            condition={"victim_has_fragile": True, "source_side": "friendly"})])
    db.cards[10010466] = F.card(10010466, token=True, steps=[F.dmg(4)],
                                target=CHOOSE_ENEMY)
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    play(g, 0, form)
    pb.shikigami[1].shield = -2
    pb.shikigami[1].health = 4
    play(g, 0, 10010466, target=Ref(player=1, shikigami=1))
    assert pb.shikigami[1].defeated                 # 破甲增伤致死
    assert pb.health == 30                          # 破甲已被消耗：不触发
    pb.shikigami[2].shield = -2
    pb.shikigami[2].health = 0                      # 直接消灭（仍持破甲）
    g.check_defeated(Ref(player=1, shikigami=2),
                     source=Ref(player=0, shikigami=0), reason="消灭")
    g._drain_queue()
    assert pb.shikigami[2].defeated
    assert pb.health == 27                          # 触发：对牌手 3 伤


def test_friendly_armor_ge(db, make_game):
    """friendly_armor_ge 条件键（焕然之音型）：己方回合结束且有在场式神护甲 ≥ n
    时触发；不足 n / 非己方回合不触发。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="draw", count=1),
        when="on_turn_end", condition={"friendly_armor_ge": 5, "active": "self"})
    g = make_game()
    pa, pb = F.battle_setup(g, {0: 1})
    pa.shikigami[0].shield = 5
    hand_before = len(pa.hand)
    pass_turns(g, 1)                                # A 回合结束：护甲 5 → 抽 1
    assert len(pa.hand) == hand_before + 1
    pa.shikigami[0].shield = 4
    hand_before = len(pa.hand)
    pass_turns(g, 2)                                # B 结束（非己方）+ A 结束（护甲 4）
    assert len(pa.hand) == hand_before + 1          # 仅 A 回合开始的正常抽 1


# ==========================================================================
# 幻境（card_type="field"，框架）：使用召唤入队 / 进场效果 / 耐久变化与消灭 /
# 队列顺位 / 伤害来源归属 / "召唤幻境后"时机
# ==========================================================================

def _field(db, cid, *, intensity=3, sid=100101, abilities=None, steps=None,
           front=False):
    """登记一张幻境牌 dummy（card_type="field"，intensity 必填）。"""
    db.cards[cid] = F.card(
        cid, shikigami=sid, card_type="field", token=True, intensity=intensity,
        field_front=front, abilities=abilities or [], steps=steps or [])
    return cid


def _place_field(game, player, cid, intensity, *, keywords=None):
    """测试装配：以真实召唤流程放置指定耐久的幻境并登记能力。"""
    card = CardInstance(uid=cid, id=cid)
    game._summon_field(player, card, game.db.cards[cid], None,
                       intensity_override=intensity)
    field = game.state.players[player].fields[-1]
    if keywords is not None:
        field.keywords = list(keywords)
    return field


def test_field_play_summons_field(db, make_game):
    """规范第一条：幻境牌使用后原牌由场上幻境持有、不入墓地——缺省队尾、
    field_front 标记者队首。"""
    _field(db, 10010151, intensity=3)
    _field(db, 10010152, intensity=2)
    _field(db, 10010153, intensity=4, front=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, 10010151)
    assert [ph.card.id for ph in pa.fields] == [10010151]
    assert pa.fields[0].intensity == 3
    play(g, 0, 10010152)
    assert [ph.card.id for ph in pa.fields] == [10010151, 10010152]   # 队尾
    play(g, 0, 10010153)
    assert [ph.card.id for ph in pa.fields] == [10010153, 10010151, 10010152]  # 队首
    assert not pa.graveyard                                            # 原牌仍在场上


def test_field_enter_effects_after_summon(db, make_game):
    """规范第一条：进场效果在"召唤幻境"之后结算——对己方牌手的进场伤害
    命中刚入队的队首幻境（先召唤后效果则为 5-2=3，反之为 5）。"""
    _field(db, 10010151, intensity=5,
           steps=[F.Step(op="damage", amount=2, target=T(kind="all", pool="self_player"))])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, 10010151)
    assert pa.fields[0].intensity == 3


def test_field_intensity_loss_on_player_damage(db, make_game):
    """规范第三条：牌手因受伤减少生命后立即（早于"受到伤害后"延时时机）队首幻境
    减少等量耐久；变化量为负修正为 max(变化量, -剩余耐久)（归零消灭、不转负数）。"""
    _field(db, 10010151)
    _field(db, 10010152)
    g = make_game()
    pa = g.state.players[0]
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=5, shikigami=100101))
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    assert pa.fields[0].intensity == 1                # 3 - 2（只扣队首）
    assert pa.fields[1].intensity == 5
    assert g.history.index("on_field_intensity_changed") \
        < g.history.index("on_player_damaged")
    g.deal_to_player(0, 4, Ref(player=1, shikigami=0))   # 超过剩余耐久：修正为 -1
    g._drain_queue()
    assert [ph.card.id for ph in pa.fields] == [10010152]   # 归零消灭
    assert pa.fields[0].intensity == 5
    assert "on_field_destroyed" in g.history


def test_field_destroy_flow(db, make_game):
    """规范第四条：耐久归零 → "幻境消灭前"（延时，触发/执行时幻境仍在队）→
    从队列移除（能力随之失效）→ "幻境消灭后"（延时）。"""
    _field(db, 10010151, intensity=2, abilities=[F.block(when="on_draw")])
    g = make_game()
    pa = g.state.players[0]
    g._summon_field(0, CardInstance(uid=10010151, id=10010151),
                    db.cards[10010151], None)
    g._register_temp_grant(TempGrant(
        block=F.block(F.Step(op="gain_shield", amount=2,
                             target=T(kind="all", pool="self_player")),
                      when="on_before_field_destroy"),
        controller=0))
    g.emit("on_draw", player=0, count=1)
    assert len(g.queue) == 1                # 在场期间牌手拥有幻境能力
    g._drain_queue()
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    g._drain_queue()
    assert pa.fields == []
    assert pa.shield == 2                   # "消灭前"监听器已结算
    assert g.history.index("on_before_field_destroy") \
        < g.history.index("on_field_destroyed")
    g.emit("on_draw", player=0, count=1)
    assert not g.queue                      # 能力随移除失效


def test_field_queue_order_after_destroy(db, make_game):
    """幻境队列：队首幻境消灭后，后续牌手伤害由新队首承担。"""
    _field(db, 10010151)
    _field(db, 10010152)
    g = make_game()
    pa = g.state.players[0]
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=2, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=3, shikigami=100101))
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    g._drain_queue()
    assert [ph.card.id for ph in pa.fields] == [10010152]
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    assert pa.fields[0].intensity == 1   # 新队首承担（3 - 2）


def test_field_damage_source_attribution(db, make_game):
    """规范"零"条：幻境伤害来源归属 = 所属式神在场→该式神（吸血生效）；
    所属式神不在场→无来源伤害（吸血不生效）。"""
    _field(db, 10010151, abilities=[F.block(
        F.Step(op="damage", amount=2, target=T(kind="all", pool="enemy_player")),
        when="on_draw")])
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    s0 = pa.shikigami[0]
    s0.keywords.append("lifesteal")
    pa.health = 20
    _place_field(g, 0, 10010151, 3)
    g.emit("on_draw", player=0, count=1)
    g._drain_queue()
    assert pb.health == 28
    assert pa.health == 22                  # 来源 = 在场式神 → 吸血 +2
    s0.defeated = True
    g.emit("on_draw", player=0, count=1)
    g._drain_queue()
    assert pb.health == 26
    assert pa.health == 22                  # 式神不在场 → 无来源，吸血不生效


def test_on_summon_field_delayed(db, make_game):
    """"召唤幻境后"（on_summon_field）为延时时机：监听器在幻境入队后结算。"""
    _field(db, 10010151)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    g._register_temp_grant(TempGrant(
        block=F.block(F.Step(op="gain_shield", amount=3,
                             target=T(kind="all", pool="self_player")),
                      when="on_summon_field"),
        controller=0))
    play(g, 0, 10010151)
    g._drain_queue()
    assert "on_summon_field" in g.history
    assert len(pa.fields) == 1
    assert pa.shield == 3


# ==========================================================================
# 幻境能力（第二批）：能力块注册/叠加/定向操作/改降/自指条件/连续力量/
# 秘宝钳制/己方伤害/火照之路/牌库顶出牌
# ==========================================================================

def _kaguya(db, sid: int = 100101, awakened: bool = False) -> None:
    """辉夜姬型式神（定案(6)）：叠加合并能力——能力进场时（on_ability_enter 自指）
    与"召唤幻境后"延时时机（on_summon_field）双挂点，field_merge 合并。"""
    db.shikigami[sid] = F.shiki(sid, abilities=[
        F.block(F.Step(op="field_merge", merge_abilities=awakened),
                when="on_summon_field", condition={"player": "self"}),
        F.block(F.Step(op="field_merge", merge_abilities=awakened),
                when="on_ability_enter", condition={"target_shikigami": "self"}),
    ])


def test_field_merge_base_keeps_last(db, make_game):
    """辉夜姬基础能力（定案(6)）：她的多个幻境在"召唤幻境后"延时时机合并——召唤
    一律新建实体，合并保留队列**最后一个**、耐久**设置为**总和（走耐久变化事件
    流）、**消灭**其余（走完整消灭事件流，"被消灭时"能力照常）；未觉醒不合并
    能力块；召唤记账 field_summon_ids 照记。"""
    _kaguya(db)
    _field(db, 10010151, intensity=3, abilities=[F.block(
        F.Step(op="gain_shield", amount=2, target=T(kind="all", pool="self_player")),
        when="on_before_field_destroy")])
    _field(db, 10010152, intensity=2)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, 10010151)
    assert len(pa.fields) == 1                      # 仅一个：不合并
    play(g, 0, 10010152)                            # 第二个：新建实体后延时合并
    assert len(pa.fields) == 1
    assert pa.fields[0].card.id == 10010152         # 保留队列最后一个
    assert pa.fields[0].intensity == 5              # 耐久设置为总和（3 + 2）
    assert not pa.fields[0].extra_abilities         # 未觉醒：不合并能力块
    assert pa.ext["field_summon_ids"] == [10010151, 10010152]
    assert "on_field_destroyed" in g.history        # 其余走消灭事件流
    assert pa.shield == 2                           # "被消灭时"能力已结算


def test_field_intensity_boost_on_summon(db, make_game):
    """五道难题"使其获得5耐久"：召唤牌实例 mods.intensity_boost 在召唤时结算入耐久。"""
    _field(db, 10010151, intensity=3)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    inst = give(g, 0, 10010151)
    inst.mods["intensity_boost"] = 5
    g.apply({"op": "play_card", "uid": inst.uid})
    assert pa.fields[0].intensity == 8              # 3 + 5
    assert pa.fields[0].card.mods["intensity_boost"] == 5  # 原牌 mods 随场上实体


def test_field_op_intensity_all_friendly(db, make_game):
    """荒基础/残阳无影型：field_op(side=self, pick=all, action=intensity)
    己方全部幻境 +N 耐久（走耐久变化事件流）。"""
    _field(db, 10010151)
    _field(db, 10010152)
    g = make_game()
    pa = g.state.players[0]
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=2, shikigami=100101))
    cid = 10010153
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="field_op", side="self", pick="all", action="intensity", amount=3)])
    pa.orb = 9
    play(g, 0, cid)
    assert [ph.intensity for ph in pa.fields] == [6, 5]


def test_field_op_destroy_max_intensity_and_random(db, make_game):
    """月之奥义型（max_intensity 并列随机）与胧月无眠型（random）：消灭敌方耐久
    最大幻境 / 随机消灭己方一个幻境——均走完整消灭事件流。"""
    _field(db, 10010151)
    _field(db, 10010152)
    g = make_game()
    pa, pb = g.state.players
    pb.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pb.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=6, shikigami=100101))
    cid = 10010153
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="field_op", side="enemy", pick="max_intensity", action="destroy")])
    pa.orb = 9
    play(g, 0, cid)
    g._drain_queue()
    assert [ph.card.id for ph in pb.fields] == [10010151]   # 最大者（6）被消灭
    assert "on_field_destroyed" in g.history
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=1, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=1, shikigami=100101))
    cid2 = 10010154
    db.cards[cid2] = F.card(cid2, token=True, steps=[
        F.Step(op="field_op", side="self", pick="random", action="destroy")])
    play(g, 0, cid2)
    g._drain_queue()
    assert len(pa.fields) == 1                      # 随机消灭一个


def test_field_op_self_destroy_triggers_destroy_flow(db, make_game):
    """星轨/星陨/月坠"然后自毁"（pick=self_field）：经 ctx.field 定位触发来源
    幻境，归零走完整消灭事件流——"被消灭时"能力（on_before_field_destroy，
    触发时幻境仍在队）照常结算。"""
    _field(db, 10010151, intensity=4, abilities=[
        F.block(F.Step(op="field_op", pick="self_field", action="destroy"),
                when="on_turn_start"),
        F.block(F.Step(op="gain_shield", amount=3,
                       target=T(kind="all", pool="self_player")),
                when="on_before_field_destroy"),
    ])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, 10010151)
    g._drain_queue()
    g.emit("on_turn_start", player=0)
    g._drain_queue()
    assert pa.fields == []                          # 自毁出队
    assert pa.shield == 3                           # "被消灭时"能力已结算
    assert "on_field_destroyed" in g.history


def test_redirect_to_field(db, make_game):
    """泷夜叉姬新月之哀/日轮之城型（redirect_to_field 挂 on_after_shield）：受伤
    事件改为等量耐久降低事件——耐久不足时幻境消灭且式神不承受溢出；max_amount
    封顶（竹取物语"最多降低5耐久"）时仍只转移封顶内的伤害。"""
    _field(db, 10010151, intensity=10, abilities=[F.block(
        F.Step(op="redirect_to_field"), when="on_after_shield",
        condition={"victim_shikigami": "self"})])
    _field(db, 10010152, intensity=3, abilities=[F.block(
        F.Step(op="redirect_to_field"), when="on_after_shield",
        condition={"victim_shikigami": "self"})])
    _field(db, 10010153, intensity=20, abilities=[F.block(
        F.Step(op="redirect_to_field", max_amount=5), when="on_after_shield",
        condition={"victim_shikigami": "self"})])
    g = make_game()
    pa = g.state.players[0]
    s0 = pa.shikigami[0]                            # 3/4
    # 耐久足够：4 伤全改降
    _place_field(g, 0, 10010151, 10)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 4, Ref(player=1, shikigami=0))
    assert s0.health == 4 and pa.fields[0].intensity == 6
    # 耐久不足：幻境承受完整 5 伤并消灭，溢出 2 不再由式神承受
    pa.fields.clear()
    _place_field(g, 0, 10010152, 3)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 5, Ref(player=1, shikigami=0))
    g._drain_queue()
    assert pa.fields == [] and s0.health == 4
    # max_amount 封顶：8 伤只改降 5
    s0.health = 4
    _place_field(g, 0, 10010153, 20)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 8, Ref(player=1, shikigami=0))
    assert pa.fields[0].intensity == 15 and s0.health == 1  # 4 - 3


def test_field_redirect_uses_max_five_or_whole_damage(real_game):
    """竹取物语代受量=max(5,伤害值)，原伤害归零而非保留超出部分。"""
    game = real_game([100303, 100101, 100102, 100103], check_deck=False)
    player, _ = F.battle_setup(game, {0: 3})
    play(game, 0, 10030308)
    _place_field(game, 0, 10030301, 20)
    shiki = player.shikigami[0]

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 8, Ref(player=1, shikigami=0))
    assert shiki.health == 5
    assert player.fields[0].intensity == 12
    player.fields[0].intensity = 20  # 第二次伤害同样满足耐久不低于20的门控
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, Ref(player=1, shikigami=0))
    assert shiki.health == 5
    assert player.fields[0].intensity == 15


def test_field_redirect_within_parallel_aoe(real_game):
    """竹取物语在月坠全体伤害中代受完整 10 点并归零原伤害；幻境耐久与
    牌手伤害分别使用各自的并行动画组。"""
    g = real_game([100303, 100304, 100112, 100110])
    pa, pb = F.battle_setup(g, {0: 3})
    for shiki in pb.shikigami:
        shiki.level = 3
    play(g, 0, 10030308)
    _place_field(g, 0, 10030301, 20)
    _place_field(g, 1, 10030407, 30)
    g._drain_queue()
    g.state.active = 1
    timeline_start = len(g.state.timeline)
    g.emit("on_turn_start", player=1)
    g._drain_queue()
    assert any("代为承受 10 点伤害" in line for line in g.state.log)
    assert not pa.fields  # 20 - 代受 10 - 牌手受伤 10，幻境归零离场
    assert pa.shikigami[0].health == 5 and not pa.shikigami[0].defeated
    damage = [e for e in g.state.timeline[timeline_start:] if e.get("v") == "damage"]
    stats = [e for e in g.state.timeline[timeline_start:] if e.get("v") == "stat"]
    assert len({e.get("g") for e in damage}) == 1 and damage[0].get("g") is not None
    assert len(stats) == len(damage)
    assert len({e.get("g") for e in stats}) == 1 and stats[0].get("g") is not None
    assert damage[0]["g"] != stats[0]["g"]


def test_field_absorbs_counter_damage(real_game):
    """日轮之城（真实库回归）：战斗伤害口径含反击（kind: combat——三类化合并后反击
    同 kind）——泷夜叉姬出击吃反击时，反击战斗伤害同样改降幻境耐久。"""
    g = real_game([100302, 100101, 100102, 100123])
    pa, pb = F.battle_setup(g, {0: 1})
    pa.orb = 9
    play(g, 0, 10030203)                      # 日轮之城（耐久 1）
    move(g, 1, 0)                             # B 泷夜叉姬驻守（3 攻反击）
    g.apply({"op": "assault", "index": 0})   # A 泷夜叉姬出击：反击 3 全由幻境代受
    assert pa.shikigami[0].health == 4        # 幻境耐久不足也不承受溢出
    assert pa.fields == []                    # 耐久耗尽，幻境消灭


def test_boost_change_positive_only(db, make_game):
    """月坠"当此牌获得耐久时，效果+2"（boost_change 挂 on_before_field_intensity、
    field_self 自指）：自身正向变化 +2；负向变化（牌手受伤扣耐久）不修正、其他
    幻境的变化不触发。"""
    _field(db, 10010151, intensity=15, abilities=[F.block(
        F.Step(op="boost_change", amount=2), when="on_before_field_intensity",
        condition={"field_self": True})])
    _field(db, 10010152, intensity=5)
    g = make_game()
    pa = g.state.players[0]
    _place_field(g, 0, 10010151, 15)
    _place_field(g, 0, 10010152, 5)
    g._change_field_intensity(0, 0, 3, None, "效果")     # 自身获得 3 → +2 = 5
    assert pa.fields[0].intensity == 20
    g._change_field_intensity(0, 1, 3, None, "效果")     # 其他幻境获得：不触发
    assert pa.fields[1].intensity == 8
    assert pa.fields[0].intensity == 20
    g.deal_to_player(0, 4, Ref(player=1, shikigami=0))   # 负向变化：不 +2
    assert pa.fields[0].intensity == 16


def test_boost_change_ignores_other_player_same_slot(db, make_game):
    """双方同位月坠不叠加修饰：己方荒获得 1 耐久时仅自身 +2，合计 +3。"""
    _field(db, 10010151, intensity=1, abilities=[F.block(
        F.Step(op="boost_change", amount=2), when="on_before_field_intensity",
        condition={"field_self": True})])
    game = make_game()
    pa, pb = game.state.players
    _place_field(game, 0, 10010151, 1)
    _place_field(game, 1, 10010151, 1)

    game._change_field_intensity(0, 0, 1, None, "效果")
    game._drain_queue()

    assert pa.fields[0].intensity == 4  # 初始 1 + 原变化 1 + 自身修正 2
    assert pb.fields[0].intensity == 1


def test_field_rebound_loses_ability(db, make_game):
    """荒海"被消灭时，将此牌回手并失去此能力"（field_rebound 挂
    on_before_field_destroy）：场上原牌回手且实例登记 disabled_abilities——
    再次召唤后该能力不再注册（不再回手）。"""
    _field(db, 10010151, intensity=2, abilities=[
        F.block(F.Step(op="field_rebound"), when="on_before_field_destroy")])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    original = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": original.uid})
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))   # 归零消灭
    g._drain_queue()
    assert pa.fields == []
    back = next(c for c in pa.hand if c.id == 10010151)  # 场上原牌回手
    assert back is original
    assert back.mods["disabled_abilities"] == [0]
    assert not any(c.id == 10010151 for c in pa.graveyard)
    g.apply({"op": "play_card", "uid": back.uid})        # 再次使用召唤
    assert len(pa.fields) == 1
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))   # 再次归零
    g._drain_queue()
    assert pa.fields == []
    assert not any(c.id == 10010151 for c in pa.hand)    # 已失去回手能力
    assert sum(c.id == 10010151 for c in pa.graveyard) == 1
    assert pa.graveyard[-1] is original


def test_field_rebound_ignores_other_player_same_slot(db, make_game):
    """field_self 同时匹配所属玩家与队列位置：敌方同位幻境消灭时荒海不回手。"""
    _field(db, 10010151, intensity=2, abilities=[F.block(
        F.Step(op="field_rebound"), when="on_before_field_destroy",
        condition={"field_self": True})])
    _field(db, 10010152, intensity=2)
    game = make_game()
    pa, pb = game.state.players
    rebound = _place_field(game, 0, 10010151, 2)
    _place_field(game, 1, 10010152, 2)

    game._change_field_intensity(1, 0, -2, None, "test")
    game._drain_queue()

    assert pa.fields == [rebound]
    assert rebound.card not in pa.hand
    assert pb.fields == []


def test_draw_until_level_sum(db, make_game):
    """血华散"抽牌直至所抽牌等级总和>=5"（draw_until）：逐张抽、累计所抽牌
    使用等级，达到总和即停。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="draw_until", level_sum_ge=5)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    total, want = 0, 0
    for c in pa.deck:                           # 按当前牌库顶顺序预估应抽张数
        total += db.cards[c.id].level
        want += 1
        if total >= 5:
            break
    before = len(pa.hand)
    play(g, 0, cid)
    assert len(pa.hand) == before + want


def test_draw_until_empty_deck_still_enters_draw_pipeline(db, make_game):
    """等级和未达标且牌库已空时仍再抽一次，由空库规则判负而非静默停止。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="draw_until", level_sum_ge=5)])
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.deck.clear()

    play(game, 0, cid)

    assert game.state.winner == 1


def test_hand_count_half_damage_rounds_up(db, make_game):
    """墨染：奇数手牌的一半向上取整，三张手牌造成 2 点伤害。"""
    cid = 10010151
    db.cards[cid] = F.card(
        cid, token=True, target=F.T(kind="choose", pool="enemy_shikigami"),
        steps=[F.Step(op="damage", amount={"hand_count_half": "controller"})])
    game = make_game()
    player = game.state.players[0]
    player.hand[:] = player.hand[:3]
    card = F.give(game, 0, cid)
    assert len(player.hand) == 4
    target = game.state.players[1].shikigami[0]
    target.health = 4

    game.apply({"op": "play_card", "uid": card.uid, "target": Ref(player=1, shikigami=0)})

    assert target.health == 2


def test_draw_until_per_draw_effects(db, make_game):
    """20201126 版血华散（draw_until 新参数）：每抽一张牌对己方牌手造成1点伤害
    （damage_per_draw，紧随该次抽牌、来源=出牌式神——己方伤害口径）；抽牌对应
    的式神本回合获得[迅捷]（haste_per_draw，scope=turn 授予通道）。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="draw_until", level_sum_ge=5,
               damage_per_draw=1, haste_per_draw=True)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    total, want, drawn_ids = 0, 0, []
    for c in pa.deck:                           # 按当前牌库顶顺序预估应抽的牌
        total += db.cards[c.id].level
        want += 1
        drawn_ids.append(c.id)
        if total >= 5:
            break
    hp_before = pa.health
    play(g, 0, cid)
    assert pa.health == hp_before - want        # 每张 1 点自伤
    hit = set()                                 # 抽到牌对应的在场式神获得[迅捷]
    for cid2 in drawn_ids:
        sid = db.cards[cid2].shikigami
        if sid is None:
            continue
        idx = g._find_shikigami(pa, sid)
        if idx is not None:
            hit.add(idx)
    for idx in hit:
        # [迅捷]=一次性关键字（ONE_SHOT_KEYWORDS），入 one_shot_keywords 列表
        assert "haste" in pa.shikigami[idx].one_shot_keywords


def test_conditional_power_pseudo_keywords(db, make_game):
    """连续条件力量伪关键字（stat_aura 读取时求值）：power_if_field（有幻境+1）、
    power_per_field（每幻境+1）、power_if_shield（有护甲+1）、power_equal_shield
    （力量=当前护甲——泷夜叉姬基础/觉醒、久次良基础/觉醒）。"""
    g = make_game()
    pa = g.state.players[0]
    s0 = pa.shikigami[0]                        # 3/4
    s0.keywords.append("power_if_field")
    g._refresh_stat_auras()
    assert s0.eff_power == 3                    # 无幻境不加
    _field(db, 10010151)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=1, shikigami=100101))
    g._refresh_stat_auras()
    assert s0.eff_power == 4                    # 有幻境 +1
    s0.keywords.remove("power_if_field")
    s0.keywords.append("power_per_field")
    g._refresh_stat_auras()
    assert s0.eff_power == 5                    # 每幻境 +1（2 个）
    s0.keywords.remove("power_per_field")
    s0.keywords.append("power_if_shield")
    g._refresh_stat_auras()
    assert s0.eff_power == 3                    # 无护甲不加（动态加成不残留）
    s0.shield = 2
    g._refresh_stat_auras()
    assert s0.eff_power == 4                    # 有护甲 +1
    s0.keywords.remove("power_if_shield")
    s0.keywords.append("power_equal_shield")
    s0.shield = 5
    g._refresh_stat_auras()
    assert s0.eff_power == 5                    # 力量 = 当前护甲


def test_friendly_field_condition(db, make_game):
    """条件键 friendly_field（泷夜叉姬/久次良"若你有幻境"系列）：有幻境才触发。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="gain_shield", amount=2, target=T(kind="all", pool="self_player")),
        when="on_draw", condition={"friendly_field": True})
    g = make_game()
    pa = g.state.players[0]
    g.emit("on_draw", player=0, count=1)
    assert not g.queue                          # 无幻境不触发
    _field(db, 10010151)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    g.emit("on_draw", player=0, count=1)
    assert len(g.queue) == 1
    g._drain_queue()
    assert pa.shield == 2


def test_health_floor_one(db, make_game):
    """铃鹿山的秘宝（幻境实体关键字 health_floor_one）：伤害量保持原样，仅扣减
    生命后把牌手生命置回 1；队首幻境仍按原始伤害量降低耐久，生命已为 1 也如此。"""
    g = make_game()
    pa = g.state.players[0]
    _field(db, 10010151)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=20, shikigami=100101,
                                keywords=["health_floor_one"]))
    pa.health = 5
    g.deal_to_player(0, 10, Ref(player=1, shikigami=0))
    assert pa.health == 1
    assert pa.fields[0].intensity == 10         # 原始 10 伤，不是只扣生命的 4
    g.deal_to_player(0, 3, Ref(player=1, shikigami=0))
    assert pa.health == 1
    assert pa.fields[0].intensity == 7          # 已为 1：伤害事件仍完整结算
    assert g.state.winner is None


def test_self_damage_taken_bookkeeping(db, make_game):
    """彼岸花基础型"每当你受到己方伤害时"：on_player_damaged 条件
    {player: self, source_side: friendly}；引擎记账 ext.self_damage_taken
    （死亡之花[增强]读数）。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="damage", amount=1, target=T(kind="all", pool="enemy_player")),
        when="on_player_damaged",
        condition={"player": "self", "source_side": "friendly"})
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    g.deal_to_player(0, 2, Ref(player=1, shikigami=0))   # 敌方来源：不算己方伤害
    assert pb.health == 30
    assert not pa.ext.get("self_damage_taken")
    g.deal_to_player(0, 2, Ref(player=0, shikigami=0))   # 己方来源
    g._drain_queue()
    assert pa.ext["self_damage_taken"] is True
    assert pb.health == 29                      # 基础能力反打 1


def test_card_aura_level_self_damage_scope_field(db, make_game):
    """火照之路型（card_aura level 谓词 + self_damage_on_play + scope="field"）：
    手牌等级 1 的牌获得[瞬发]与"使用时你受到 1 点伤害"；来源幻境离场后光环失效。"""
    _field(db, 10010151, intensity=8, abilities=[F.block(
        F.Step(op="card_aura", shikigami="any", level=1, keywords=["fast"],
               self_damage_on_play=1, scope="field"),
        when="on_summon_field", condition={"field_self": True})])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    for s in pa.shikigami:
        s.level = 3                             # 满足手牌等级要求
    play(g, 0, 10010151)
    g._drain_queue()
    pa.orb = 0
    lv1 = next(c for c in pa.hand if db.cards[c.id].level == 1)
    g.apply({"op": "play_card", "uid": lv1.uid})       # [瞬发]：0 鬼火可用
    assert pa.health == 29                               # 使用时自伤 1
    g.deal_to_player(0, 8, Ref(player=1, shikigami=0))   # 幻境消灭
    g._drain_queue()
    assert pa.fields == []
    lv1b = next(c for c in pa.hand if db.cards[c.id].level == 1)
    with pytest.raises(IllegalAction):                   # 光环失效：瞬发没了
        g.apply({"op": "play_card", "uid": lv1b.uid})


def test_auto_use_combat_card(db, make_game):
    """胧月无眠型"再次使用此牌"（auto_use 扩展战斗牌）：凭空再次使用战斗牌——
    不耗鬼火/不占出击次数，照常发起完整战斗。"""
    combat_cid = 10010152
    db.cards[combat_cid] = F.card(combat_cid, card_type="combat", token=True,
                                  keywords=[])
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.Step(op="auto_use", card_id=combat_cid)])
    g = make_game()
    pa, pb = g.state.players
    pa.orb = 9
    move(g, 1, 0)                              # B0（3/4）驻战斗区
    orb_before = pa.orb
    play(g, 0, cid)
    assert pb.shikigami[0].health == 1         # 战斗照常（3 攻对 3/4）
    assert pa.orb == orb_before - 1            # 只耗法术本身 1 火（再次使用免费）
    assert any(c.id == combat_cid for c in pa.graveyard)   # 再次使用的牌入墓地


def test_repeat_atomic_defers_queue_through_insert_listeners(db, make_game):
    """星陨型整体重复：伤害批次的即时监听不得冲刷队列，抽牌须等到全部轮次后。"""
    db.cards[10010151] = F.card(
        10010151, cost=0, target=CHOOSE_ENEMY, token=True, block_kw={"mode": "atomic"},
        steps=[F.Step(op="repeat", count=2, mode="atomic", steps=[
            F.Step(op="damage", amount=1),
        ])])
    db.shikigami[100101].ability = F.block(when="on_after_shield", timing="insert")
    db.shikigami[100102].ability = F.block(
        F.Step(op="draw", count=1), when="on_damage", timing="queue")
    game = make_game()
    F.set_level(game, 1, 1)
    card = give(game, 0, 10010151)
    start = len(game.history)

    game.apply({"op": "play_card", "uid": card.uid,
                "target": Ref(player=1, shikigami=1)})

    observed = [name for name in game.history[start:]
                if name in {"on_damage", "on_draw"}]
    assert observed == ["on_damage", "on_damage", "on_draw", "on_draw"]


def test_zero_intensity_field_cannot_redirect_damage(db, make_game):
    """新月之哀型：耐久已归零、消灭仍待结算的幻境不能再把式神伤害降为耐久变化。"""
    _field(db, 10010151, intensity=1, abilities=[F.block(
        F.Step(op="redirect_to_field"), when="on_after_shield", priority=1,
        condition={"victim_shikigami": "self"})])
    game = make_game()
    player = game.state.players[0]
    field = _place_field(game, 0, 10010151, 1)
    field.intensity = 0  # 归零与 field_destroy 延时结算之间的合法中间态

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 2, Ref(player=1, shikigami=0))

    assert player.shikigami[0].health == 2


def test_repeated_combat_card_uses_sequential_battles(real_game):
    """胧月无眠：再次使用排到当前战斗结束后，不在攻击后回调中嵌套开战。"""
    game = real_game([100302, 100101, 100102, 100103], check_deck=False)
    player, enemy = F.battle_setup(game, {0: 3})
    player.orb = 9
    play(game, 0, 10030203)
    play(game, 0, 10030202)
    defender = enemy.shikigami[0]
    defender.base_power = 0
    defender.base_health = defender.health = 50
    F.move(game, 1, 0)
    start = len(game.history)

    play(game, 0, 10030207)

    preps = [index for index, name in enumerate(game.history)
             if index >= start and name == "on_before_battle_prep"]
    assert len(preps) == 3  # 第二次攻击后消灭最后一个幻境，仍会依法再用一次
    first_battle_end = game.history.index("on_battle_end", start)
    assert first_battle_end < preps[1]


def test_field_intensity_change_finishes_before_outer_queue(db, make_game):
    """月坠型：耐久变化前即时修饰不得插入外层受伤触发，变化后须先于其他分侧能力。"""
    _field(db, 10010151, intensity=15, abilities=[F.block(
        F.Step(op="boost_change", amount=2), when="on_before_field_intensity",
        timing="insert", condition={"field_self": True})])
    db.shikigami[100102].ability = F.block(
        F.Step(op="draw", count=1), when="on_damage", timing="queue")
    game = make_game()
    F.set_level(game, 1, 1)
    _place_field(game, 0, 10010151, 15)
    game.emit("on_damage", victim=Ref(player=1, shikigami=1), amount=1,
              source=Ref(player=0, shikigami=0), kind="combat")

    game._change_field_intensity(0, 0, 1, Ref(player=0, shikigami=0), "效果")
    game._drain_queue()

    before = game.history.index("on_before_field_intensity")
    changed = game.history.index("on_field_intensity_changed", before)
    drawn = game.history.index("on_draw", before)
    assert before < changed < drawn


def test_repeated_combat_card_stops_when_owner_defeated(real_game):
    """胧月无眠：连续复用中途式神气绝则后续复用安全终止，不抛未在场异常。"""
    game = real_game([100302, 100101, 100102, 100103], check_deck=False)
    player, enemy = F.battle_setup(game, {0: 3})
    player.orb = 9
    play(game, 0, 10030203)
    play(game, 0, 10030202)
    play(game, 0, 10030202)
    defender = enemy.shikigami[0]
    defender.base_power = 99
    defender.base_health = defender.health = 50
    F.move(game, 1, 0)
    start = len(game.history)

    play(game, 0, 10030207)

    assert player.shikigami[0].defeated
    assert game.history[start:].count("on_before_battle_prep") == 2


def test_summon_field_direct_and_random(db, make_game):
    """summon_field：card 指定 id 直接召唤（佛前石钵类，不经使用事件、耐久=卡牌值）；
    shikigami+pick=random 从该式神全部非 token 幻境牌随机召唤（竹取物语类）。"""
    _field(db, 10010161, intensity=4)
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.Step(op="summon_field", card=10010161)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, cid)
    assert [ph.card.id for ph in pa.fields] == [10010161]
    assert pa.fields[0].intensity == 4
    assert "on_summon_field" in g.history
    # pick=random 候选池 = db 中该式神全部非 token 幻境牌（token dummy 不入池）
    db.cards[10010162] = F.card(10010162, shikigami=100101, card_type="field",
                                intensity=2)
    cid2 = 10010152
    db.cards[cid2] = F.card(cid2, token=True, steps=[
        F.Step(op="summon_field", shikigami=100101, pick="random")])
    play(g, 0, cid2)
    assert len(pa.fields) == 2
    assert pa.fields[-1].card.id == 10010162        # 候选只有它（10010161 为 token）


def test_deck_top_play(db, make_game):
    """彼岸归航（幻境实体关键字 deck_top_play）：牌库顶的牌视同手牌使用——
    等级 1 不耗鬼火、使用后受 2 点伤害、用后进墓地不视为抽牌；无该幻境/
    非牌库顶不可用。"""
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    for s in pa.shikigami:
        s.level = 3                             # 满足手牌等级要求
    top = next(c for c in pa.hand if db.cards[c.id].level == 1)
    pa.hand.remove(top)
    pa.deck.insert(0, top)                      # 显式造牌库顶（开局抽牌后顶牌等级不定）
    with pytest.raises(IllegalAction):          # 无彼岸归航：不可用牌库顶
        g.apply({"op": "play_card", "uid": top.uid, "play_from": "deck"})
    _field(db, 10010151)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=10, shikigami=100101,
                                keywords=["deck_top_play"]))
    second = pa.deck[1]
    with pytest.raises(IllegalAction):          # 非牌库顶：不可用
        g.apply({"op": "play_card", "uid": second.uid, "play_from": "deck"})
    hand_before = len(pa.hand)
    g.apply({"op": "play_card", "uid": top.uid, "play_from": "deck"})
    assert pa.orb == 9                          # 等级 1：不耗鬼火
    assert pa.health == 28                      # 以此法使用：受 2 点伤害
    assert top in pa.graveyard                  # 用后进墓地
    assert len(pa.hand) == hand_before          # 不视为抽牌
    assert len(pa.deck) and pa.deck[0] is second


def test_field_grant_keyword_veil(db, make_game):
    """方圆之备型（field_op action=grant_keyword）：己方所有幻境获得[帷幕]
    （幻境实体关键字入列；choose 类取对象操作的帷幕排除随首卡落地）。"""
    _field(db, 10010151)
    _field(db, 10010152)
    g = make_game()
    pa = g.state.players[0]
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=2, shikigami=100101))
    cid = 10010153
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="field_op", side="self", pick="all", action="grant_keyword",
               keyword="veil")])
    pa.orb = 9
    play(g, 0, cid)
    assert all("veil" in ph.keywords for ph in pa.fields)


def test_field_played_grants_haste_and_attack(db, make_game):
    """觉醒·荒/命运螺旋型（纯数据组合验证条件键）：on_card_played 条件
    {card_type: "field"}——使用幻境牌时授予[迅捷]/可挂攻击类步骤。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="grant_keyword", keyword="haste", target=T(kind="self")),
        when="on_card_played", condition={"card_type": "field"})
    _field(db, 10010151)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, 10010151)
    g._drain_queue()
    s0 = pa.shikigami[0]
    assert any("haste" in lst for lst in
               (s0.keywords, s0.one_shot_keywords, s0.perm_keywords))


def test_effect_summon_field_is_not_card_play_for_haste(real_game):
    """竹取物语等效果召唤不是使用幻境牌；只有实际用牌才授予荒迅捷。"""
    game = real_game([100304, 100303, 100101, 100102], check_deck=False)
    player, _ = F.battle_setup(game, {0: 3, 1: 3})
    play(game, 0, 10030406)
    play(game, 0, 10030308)
    shiki = player.shikigami[0]
    assert all("haste" not in values for values in
               (shiki.keywords, shiki.one_shot_keywords, shiki.perm_keywords))

    play(game, 0, 10030401)
    assert "haste" in shiki.one_shot_keywords


def test_consumed_turn_haste_does_not_remove_later_regular_haste(real_game):
    """回合迅捷被出击消耗后，旧账本不得误删同回合后来授予的普通迅捷。"""
    g = real_game([100304, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 2})
    play(g, 0, 10030406)
    play(g, 0, 10030401)
    s0 = pa.shikigami[0]
    assert "haste" in s0.one_shot_keywords
    orb = pa.orb
    g.apply({"op": "assault", "index": 0})
    assert pa.orb == orb and "haste" not in s0.one_shot_keywords
    g._grant_keyword(s0, "haste")
    pass_turns(g, 1)
    assert "haste" in s0.one_shot_keywords


def test_haste_granted_by_card_use_persists_until_consumed(real_game):
    """未写回合期限的迅捷跨回合保留到出击消耗，不随回合结束移除。"""
    g = real_game([100304, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 2})
    play(g, 0, 10030406)
    play(g, 0, 10030401)
    g._drain_queue()
    s0 = pa.shikigami[0]
    assert "haste" in s0.one_shot_keywords
    pass_turns(g, 1)
    assert "haste" in s0.one_shot_keywords


def test_awaken_swaps_ability_pseudo_keywords(db, make_game):
    """能力伪关键字觉醒换绑（泷夜叉姬/久次良觉醒型）：觉醒时移除基础式神 def
    携带的伪关键字（power_if_field）、授予觉醒牌 keywords 携带的
    （power_per_field）——永久类别；非伪关键字（charge 等）不受影响。"""
    db.shikigami[100101].keywords.append("power_if_field")
    cid = 10010191
    db.cards[cid] = F.card(cid, token=True, subtype="awaken", level=2,
                           keywords=["power_per_field"],
                           awaken_power=0, awaken_health=1)
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 2})
    s0 = pa.shikigami[0]
    assert "power_if_field" in s0.perm_keywords       # 先天关键字按永久类别入列
    _field(db, 10010151)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=1, shikigami=100101))
    g._refresh_stat_auras()
    assert s0.eff_power == 4                          # 基础：有幻境 +1
    play(g, 0, cid)                                   # 觉醒
    assert "power_if_field" not in s0.perm_keywords   # 基础伪关键字移除
    assert "power_per_field" in s0.perm_keywords      # 觉醒伪关键字授予
    g._refresh_stat_auras()
    assert s0.eff_power == 5                          # 换绑后：每幻境 +1（2 个），不再 +1


def test_field_merge_awakened_merges_abilities_dedup(db, make_game):
    """觉醒·辉夜姬（定案(6)）：合并时把其他**不同名**幻境的能力块按幻境牌 id 去重
    添加到保留幻境——同名幻境的能力不叠加；此前合并携带的 id 随来源幻境传递
    （mods.merged_ability_ids）。"""
    _kaguya(db, awakened=True)
    _field(db, 10010151, intensity=3, abilities=[F.block(
        F.Step(op="draw", count=1), when="on_turn_start")])
    _field(db, 10010152, intensity=2, abilities=[F.block(
        F.Step(op="gain_orb", amount=1), when="on_turn_start")])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, 10010151)
    play(g, 0, 10010151)                            # 同名再召唤
    assert len(pa.fields) == 1
    assert pa.fields[0].intensity == 6              # 3 + 3
    assert not pa.fields[0].extra_abilities         # 同名能力不叠加
    play(g, 0, 10010152)                            # 不同名：合并其能力块
    assert len(pa.fields) == 1
    ph = pa.fields[0]
    assert ph.card.id == 10010152                   # 保留最后一个
    assert ph.intensity == 8                        # 6 + 2
    assert ph.card.mods["merged_ability_ids"] == [10010151]
    assert len(ph.extra_abilities) == 1             # 10010151 的能力块并入
    g._drain_queue()
    hand_before = len(pa.hand)
    g.emit("on_turn_start", player=0)               # 自身 + 合并块同批注册
    assert len(g.queue) == 2
    g._drain_queue()
    assert len(pa.hand) == hand_before + 1          # 合并的抽牌块已结算


def test_field_merge_real_kaguya_orders_self_and_merged_abilities(real_game):
    """真实觉醒辉夜姬保留龙首之玉时，同时机仍按燕子安贝→佛前石钵→龙首之玉执行。"""
    g = real_game([100303, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 3})
    play(g, 0, 10030306)
    source = Ref(player=0, shikigami=0)
    for cid in (10030301, 10030301, 10030304, 10030305):
        g._summon_field(0, None, g.db.cards[cid], source, intensity_override=1)
        g._drain_queue()

    assert len(pa.fields) == 1
    kept = pa.fields[0]
    assert kept.card.id == 10030305
    assert kept.intensity == 4
    assert kept.card.mods["merged_ability_ids"] == [10030301, 10030304]
    assert len(kept.extra_abilities) == (
        len(g.db.cards[10030301].abilities) + len(g.db.cards[10030304].abilities))

    pa.shikigami[0].health = 4
    start = len(g.state.timeline)
    g.emit("on_turn_end", player=0)
    g._drain_queue()
    timeline = g.state.timeline[start:]

    def position(predicate):
        return next(i for i, entry in enumerate(timeline) if predicate(entry))

    heal = position(lambda e: "恢复 1 点生命" in str(e.get("m", "")))
    summon = position(lambda e: "召唤了 石钵" in str(e.get("m", "")))
    damage = position(lambda e: e.get("v") == "damage" and e.get("p") == 1
                      and e.get("s") is None)
    assert heal < summon < damage
    field_entries = [e for e in g.triggers.entries(0)
                     if e.kind == "field" and e.payload is kept]
    assert [e.card_id for e in field_entries] == [
        10030301, 10030301, 10030304, 10030304, 10030305, 10030305]


def test_conditional_keywords_friendly_field(db, make_game):
    """conditional_keywords 算子 friendly_field（曜断型条件[瞬发]）：控制者有
    幻境才授予关键字。"""
    cid = 10010192
    db.cards[cid] = F.card(cid, token=True, card_type="combat", conditional_keywords=[
        {"keyword": "fast", "friendly_field": True}])
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 1})
    inst = give(g, 0, cid)
    cdef = db.cards[cid]
    assert "fast" not in g._card_keywords(pa, cdef, inst)   # 无幻境：不授予
    _field(db, 10010151)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    assert "fast" in g._card_keywords(pa, cdef, inst)       # 有幻境：授予


def test_conditional_keywords_deck_field_distinct(db, make_game):
    """conditional_keywords 算子 deck_field_distinct_ge（五道难题型条件[瞬发]）：
    牌库中本卡所属式神的不同名幻境牌数 ≥ n 才授予（其他式神的幻境牌不计）。"""
    cid = 10010193
    db.cards[cid] = F.card(cid, token=True, conditional_keywords=[
        {"keyword": "fast", "deck_field_distinct_ge": 2}])
    _field(db, 10010151, sid=100101)
    _field(db, 10010152, sid=100101)
    _field(db, 10010161, sid=100102)                        # 其他式神的幻境牌
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 1})
    inst = give(g, 0, cid)
    cdef = db.cards[cid]
    pa.deck.insert(0, F.CardInstance(uid=9001, id=10010161))
    assert "fast" not in g._card_keywords(pa, cdef, inst)   # 他式神幻境不计
    pa.deck.insert(0, F.CardInstance(uid=9002, id=10010151))
    pa.deck.insert(0, F.CardInstance(uid=9003, id=10010151))  # 同名不重复计
    assert "fast" not in g._card_keywords(pa, cdef, inst)
    pa.deck.insert(0, F.CardInstance(uid=9004, id=10010152))
    assert "fast" in g._card_keywords(pa, cdef, inst)       # 两种不同名：授予


def test_field_intensity_dynamic_amount(db, make_game):
    """星轨/星陨型动态数值：damage amount={field_intensity: self} = 触发幻境当前
    耐久；repeat count={field_intensity: self} 重复耐久次；幻境实体[贯通]
    （FieldState.keywords）使幻境能力伤害带贯通（溢出分流牌手）。"""
    _field(db, 10010151, intensity=8, abilities=[F.block(
        F.Step(op="damage", amount={"field_intensity": "self"},
               target=T(kind="all", pool="projectile")),
        F.Step(op="field_op", pick="self_field", action="destroy"),
        when="on_turn_start", condition={"active": "self"})])
    g = make_game()
    pa, pb = F.battle_setup(g)
    _place_field(g, 0, 10010151, 8, keywords=["piercing"])
    move(g, 1, 0)                                   # 敌方战斗区有人
    pb.shikigami[0].shield = 2
    g.emit("on_turn_start", player=0)
    g._drain_queue()
    assert pb.shikigami[0].health == 0              # 8 伤：2 护甲 + 4 生命
    assert pb.health == 28                          # 贯通溢出 2 给牌手
    assert pa.fields == []                          # 然后自毁
    # repeat 重复耐久次（星陨型）：3 耐久 → 3 次 2 伤
    _field(db, 10010152, intensity=3, abilities=[F.block(
        F.Step(op="repeat", count={"field_intensity": "self"}, steps=[
            {"op": "damage", "amount": 2,
             "target": {"kind": "all", "pool": "enemy_player"}}]),
        when="on_turn_start", condition={"active": "self"})])
    _place_field(g, 0, 10010152, 3)
    g.emit("on_turn_start", player=0)
    g._drain_queue()
    assert pb.health == 22                          # 28 - 3×2


def test_search_deck_field_intensity_boost(db, make_game):
    """五道难题型：search_deck(pick="choose", intensity_boost=5) 即使仅一个候选
    也挂起选择；所选原牌实例入手并获得 5 耐久修饰，使用时召唤耐久 = 牌面 + 5。"""
    _field(db, 10010161, intensity=5)
    cid = 10010194
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="search_deck", shikigami="self", card_type="field",
               pick="choose", intensity_boost=5)])
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 1})
    pa.deck.insert(0, F.CardInstance(uid=9001, id=10010161))
    play(g, 0, cid)
    pend = g.state.pending_choice
    assert pend is not None and pend["kind"] == "search_deck_pick"
    assert pend["options"] == [9001]
    assert not any(c.uid == 9001 for c in pa.hand)
    g.apply({"op": "choose", "uid": 9001, "player": 0})
    got = next(c for c in pa.hand if c.id == 10010161)
    assert got.mods["intensity_boost"] == 5
    assert g.state.pending_choice is None
    g.apply({"op": "play_card", "uid": got.uid})    # 打出检索到手的那张（非新发实例）
    assert pa.fields[0].intensity == 10             # 牌面 5 + 修饰 5
    play(g, 0, cid)                                 # 牌库已无候选：可用但无效果
    assert g.state.pending_choice is None


def test_search_deck_choose_selected_copy(db, make_game):
    """牌库选择检索按 uid 取所选实例，而非随机同名牌；非法候选与敌方作答被拒绝。"""
    _field(db, 10010161, intensity=5)
    _field(db, 10010162, intensity=4)
    cid = 10010194
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="search_deck", shikigami="self", card_type="field", pick="choose")])
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 1})
    pa.deck.insert(0, F.CardInstance(uid=9001, id=10010161))
    pa.deck.insert(0, F.CardInstance(uid=9002, id=10010162))
    play(g, 0, cid)
    assert g.state.pending_choice["options"] == [9002, 9001]  # 与牌库当前顺序一致
    with pytest.raises(IllegalAction):
        g.apply({"op": "choose", "uid": 9001, "player": 1})
    with pytest.raises(IllegalAction):
        g.apply({"op": "choose", "uid": 9999, "player": 0})
    g.apply({"op": "choose", "uid": 9002, "player": 0})
    assert any(c.uid == 9002 for c in pa.hand)
    assert any(c.uid == 9001 for c in pa.deck)
    assert g.state.pending_choice is None


@pytest.mark.parametrize("awakened", [False, True])
def test_real_combat_player_damage_gains_field_intensity(real_game, awakened):
    """荒造成战斗伤害含对牌手：基础与觉醒均使己方幻境 +1 耐久。"""
    g = real_game([100304, 100101, 100102, 100103], check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    if awakened:
        play(g, 0, 10030406)
    pa.fields.append(FieldState(card=CardInstance(uid=10030401, id=10030401), intensity=2, shikigami=100304))
    g.deal_to_player(1, 1, Ref(player=0, shikigami=0), kind="combat")
    g._drain_queue()
    assert pa.fields[0].intensity == 3


@pytest.mark.parametrize("awakened", [False, True])
def test_real_player_damage_requires_enemy_player(real_game, awakened):
    """孟婆基础与觉醒仅在伤害敌方牌手时磨牌，转移造成的自伤不触发。"""
    g = real_game([100308, 100101, 100102, 100103], check_deck=False)
    pa, pb = F.battle_setup(g, {0: 3 if awakened else 1})
    if awakened:
        play(g, 0, 10030807)
    before = len(pb.deck)
    g.deal_to_player(0, 1, Ref(player=0, shikigami=0))
    g._drain_queue()
    assert len(pb.deck) == before
    g.deal_to_player(1, 1, Ref(player=0, shikigami=0))
    g._drain_queue()
    assert len(pb.deck) == before - (5 if awakened else 1)


@pytest.mark.parametrize("card_id", [10030401, 10030404, 10030407])
def test_field_damage_visual_precedes_self_destroy(real_game, card_id):
    """荒的星轨/星陨/月坠均先造成伤害，再将幻境耐久归零并自毁。"""
    g = real_game([100304, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 3})
    play(g, 0, card_id)
    if card_id == 10030407:
        pa.fields[0].intensity = 30
    before = len(g.state.timeline)
    g.emit("on_turn_start", player=0)
    g._drain_queue()
    entries = g.state.timeline[before:]
    damage = next(i for i, entry in enumerate(entries) if entry.get("v") == "damage")
    destroy = next(i for i, entry in enumerate(entries)
                   if entry.get("v") == "field" and entry.get("new") == 0)
    assert damage < destroy


def test_real_summon_buff_only_new_summon(real_game):
    """佛前石钵耐久≥10时仅强化本次召唤者，准备区既有石钵不获得力量。"""
    from core.model import ShikigamiState

    g = real_game([100303, 100101, 100102, 100103], check_deck=False)
    pa, pb = F.battle_setup(g, {0: 2})
    play(g, 0, 10030304)
    pa.fields[0].intensity = 10
    old = ShikigamiState(id=10030399, kind="summon", level=1,
                         base_power=0, base_health=5, health=5)
    pa.shikigami.append(old)
    g.apply({"op": "end_turn"})
    new = pa.shikigami[-1]
    assert new is not old and new.id == 10030399
    assert old.temp_power == 0
    assert new.temp_power == 4


def test_real_yaml_discard_pick_card_type_choice(real_game):
    """真实余辉：选择幻境牌弃置后续跑抽三张，并清空 pending_choice。"""
    g = real_game([100304, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 2})
    fld = give(g, 0, 10030401)
    other = give(g, 0, 10010101)
    hand_before = len(pa.hand)
    play(g, 0, 10030403)
    pend = g.state.pending_choice
    assert pend is not None and pend["kind"] == "discard_pick"
    assert fld.uid in pend["options"]
    assert other.uid not in pend["options"]
    with pytest.raises(IllegalAction):
        g.apply({"op": "choose", "uid": other.uid, "player": 0})
    g.apply({"op": "choose", "uid": fld.uid, "player": 0})
    assert fld in pa.graveyard
    assert other in pa.hand
    assert g.state.pending_choice is None
    assert len(pa.hand) == hand_before + 2           # 弃 1 后抽 3


@pytest.mark.parametrize("intensity, draws", [(5, 1), (10, 2)])
def test_real_yaml_turn_start_draw_count(real_game, intensity, draws):
    """真实蓬莱玉枝：普通与耐久翻倍分支均使用正确的抽牌数量参数。"""
    g = real_game([100303, 100101, 100102, 100103], check_deck=False)
    pa, _ = F.battle_setup(g, {0: 3})
    play(g, 0, 10030307)
    pa.fields[0].intensity = intensity
    pa.orb = 0
    hand_before = len(pa.hand)
    g.emit("on_turn_start", player=0)
    g._drain_queue()
    assert len(pa.hand) == hand_before + draws
    assert pa.orb == draws


def test_summon_field_all_and_intensity_override(db, make_game):
    """觉醒·辉夜姬增强型：summon_field(pick="all", intensity=1) 召唤所属式神全部
    非 token 幻境牌各一、耐久覆写为 1；条件键 field_summon_distinct_ge 按本局
    召唤过的不同名幻境牌数（可限定所属式神）判定。"""
    # 候选池 = db 中该式神全部非 token 幻境牌（token dummy 不入池，须显式非 token）
    db.cards[10010161] = F.card(10010161, shikigami=100101, card_type="field",
                                intensity=5)
    db.cards[10010162] = F.card(10010162, shikigami=100101, card_type="field",
                                intensity=4)
    cid = 10010196
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="summon_field", shikigami=100101, pick="all", intensity=1)])
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 1})
    play(g, 0, cid)
    assert sorted(ph.card.id for ph in pa.fields) == [10010161, 10010162]
    assert all(ph.intensity == 1 for ph in pa.fields)   # 耐久覆写
    cond = {"field_summon_distinct_ge": {"count": 2, "shikigami": "self"}}
    holder = Ref(player=0, shikigami=0)
    assert targets_mod.match_condition(g, cond, {}, 0, holder=holder)
    cond3 = {"field_summon_distinct_ge": {"count": 3, "shikigami": "self"}}
    assert not targets_mod.match_condition(g, cond3, {}, 0, holder=holder)


def test_redirect_to_field_by_shikigami(db, make_game):
    """竹取物语/永劫轮回型：非幻境来源（形态/基础能力块，ctx.field 为 None）
    redirect_to_field(field_shikigami="self")——己方式神受伤由控制者首个所属
    幻境代承（max_amount 截断，超出部分照常结算）；victim_not_shikigami 排除
    持有者自身（其伤害由幻境自身能力块处理）；条件键
    friendly_field_intensity_ge 按任一幻境耐久判定。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="redirect_to_field", field_shikigami="self", max_amount=5),
        when="on_after_shield",
        condition={"victim_side": "friendly", "victim_kind": "shikigami",
                   "victim_not_shikigami": 100101})
    g = make_game()
    pa, pb = F.battle_setup(g)
    _field(db, 10010151, intensity=10)
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=10, shikigami=100101))
    s1 = pa.shikigami[1]
    hp0 = s1.health
    g.deal_to_shikigami(Ref(player=0, shikigami=1), 7, Ref(player=1, shikigami=0))
    assert pa.fields[0].intensity == 5              # 代承 5（max_amount 截断）
    assert s1.health == hp0 - 2                     # 超出 2 照常结算
    # 持有者自身受伤：victim_not_shikigami 排除，不经本块
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 3, Ref(player=1, shikigami=0))
    assert pa.fields[0].intensity == 5
    assert targets_mod.match_condition(
        g, {"friendly_field_intensity_ge": 5}, {}, 0)
    assert not targets_mod.match_condition(
        g, {"friendly_field_intensity_ge": 6}, {}, 0)


def test_field_op_pick_others(db, make_game):
    """燕子安贝型（field_op pick="others"）：给除触发来源幻境外的全部己方幻境
    加耐久——来源幻境自身不受影响。"""
    _field(db, 10010151, intensity=3, abilities=[F.block(
        F.Step(op="field_op", side="self", pick="others", amount=1),
        when="on_draw")])
    _field(db, 10010152, intensity=2)
    g = make_game()
    pa = g.state.players[0]
    _place_field(g, 0, 10010151, 3)
    _place_field(g, 0, 10010152, 2)
    g.emit("on_draw", player=0, count=1)
    g._drain_queue()
    assert pa.fields[0].intensity == 3              # 来源自身不加
    assert pa.fields[1].intensity == 3              # 其他幻境 +1


def test_stat_aura_field_count_stats(db, make_game):
    """星辰之境型（stat_aura kind="field_count_stats"）：控制者每有一个幻境，
    持有者 +1/+1——活局面量，幻境数变化随读取点刷新。"""
    cid = 10010197
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="stat_aura", kind="field_count_stats", power=1, health=1)])
    g = make_game()
    pa, _ = F.battle_setup(g, {0: 1})
    _field(db, 10010151)
    play(g, 0, cid)
    s0 = pa.shikigami[0]
    assert s0.eff_power == 3                        # 无幻境
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=1, shikigami=100101))
    g._refresh_stat_auras()
    assert s0.eff_power == 5                        # 2 幻境 +2
    assert s0.max_health == 6
    pa.fields.pop()
    g._refresh_stat_auras()
    assert s0.eff_power == 4                        # 幻境减少随读取回落


def test_player_source_damage_is_friendly(db, make_game):
    """己方伤害链补全：伤害来源为牌手自身（火照之路/彼岸归航自伤点
    deal_to_player(..., Ref(player=active))）同样满足 source_side: friendly——
    "每当你受到己方伤害时"能力（彼岸花基础/觉醒型，挂 on_player_damaged）可触发。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="damage", amount=1, target=T(kind="all", pool="enemy_player")),
        when="on_player_damaged",
        condition={"player": "self", "source_side": "friendly"})
    g = make_game()
    pa, pb = F.battle_setup(g)
    g.deal_to_player(0, 2, Ref(player=0))           # 牌手自身为来源（自伤）
    g._drain_queue()
    assert pb.health == 29                          # 触发反打 1
    assert pa.ext["self_damage_taken"] is True


def test_field_merge_trigger_on_ability_enter(db, make_game):
    """辉夜姬叠加的第二触发点（定案(6)）：能力进场时（on_ability_enter 自指）——
    队列已存在多个她的幻境时，能力进场（升级/复活/觉醒同通道）即合并。"""
    _kaguya(db)
    _field(db, 10010151, intensity=3)
    _field(db, 10010152, intensity=2)
    g = make_game()
    pa = g.state.players[0]
    pa.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=2, shikigami=100101))
    g._register_ability_countdown(0, 0)     # 能力进场（发 on_ability_enter）
    g._drain_queue()
    assert len(pa.fields) == 1
    assert pa.fields[0].card.id == 10010152
    assert pa.fields[0].intensity == 5


def test_field_merge_awaken_pick_all(db, make_game):
    """幻境觉醒 pick=all 多次召唤合并（原型：觉醒·辉夜姬[增强]，定案(15)+(6) 端到端）：按幻境牌 id 升序依次执行五次
    "召唤幻境事件"（各耐久=1——intensity 覆写）；五次召唤经觉醒能力合并为单实体：
    保留最后召唤者（id 最大）、5 耐久、其余四种的能力块按 id 去重全部并入。"""
    _kaguya(db, awakened=True)
    for cid in range(10010161, 10010166):   # 五种幻境牌（非 token，id 升序）
        db.cards[cid] = F.card(cid, shikigami=100101, card_type="field", intensity=4,
                               abilities=[F.block(F.Step(op="gain_orb", amount=1),
                                                  when="on_turn_start")])
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="summon_field", shikigami="self", pick="all", intensity=1)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, cid)
    assert len(pa.fields) == 1                      # 合并为单实体
    ph = pa.fields[0]
    assert ph.card.id == 10010165                   # 保留最后召唤（id 升序最大者）
    assert ph.intensity == 5                        # 五次各 1 耐久
    assert ph.card.mods["merged_ability_ids"] == [10010161, 10010162, 10010163, 10010164]
    assert len(ph.extra_abilities) == 4             # 其余四种能力块全部并入
    assert pa.ext["field_summon_ids"] == list(range(10010161, 10010166))


def test_after_shield_priority_redirect_beats_transfer(db, make_game):
    """伤害事件"护甲计算后"批次优先级分层（定案(7)）：「伤害改为非伤害」类
    （redirect_to_field，优先级 1）先于「伤害目标转移」类（血蝠之盾挂账 = 引擎
    内建优先级 2 段）——完整伤害改降后原事件终止：转移不再处理（挂账不消耗、
    牌手不受伤害），幻境耐久不足也没有溢出余量。"""
    _field(db, 10010151, intensity=4, abilities=[F.block(
        F.Step(op="redirect_to_field"), when="on_after_shield", priority=1,
        condition={"victim_shikigami": "self", "kind": "effect"})])
    g = make_game()
    pa, pb = g.state.players
    s0 = pa.shikigami[0]
    pb.shield = 0
    _place_field(g, 0, 10010151, 4)
    s0.ext["damage_redirects"] = [{"to": "player"}]     # 血蝠之盾挂账（优先级 2 段）
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 3, Ref(player=1, shikigami=0))
    assert pa.fields[0].intensity == 1              # 3 点全额改降幻境耐久
    assert s0.health == 4 and pa.health == 30       # 原事件终止：转移不处理
    assert len(s0.ext["damage_redirects"]) == 1     # 挂账未消耗
    # 耐久不足：完整 5 伤仍改为耐久降低事件，不产生待转移的余量
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 5, Ref(player=1, shikigami=0))
    g._drain_queue()
    assert pa.fields == []                          # 1 耐久改降后归零消灭
    assert pa.health == 30
    assert len(s0.ext["damage_redirects"]) == 1
    assert s0.health == 4


def test_redirect_first_same_name_only(db, make_game):
    """泷夜叉姬代受"首个同名"（定案(10)）：同名幻境存在多个时，只由幻境队列中
    首个同名幻境代受——靠后的同名幻境能力块为空操作（基础/觉醒形态同口径）。"""
    _field(db, 10010151, intensity=3, abilities=[F.block(
        F.Step(op="redirect_to_field"), when="on_after_shield", priority=1,
        condition={"victim_shikigami": "self", "kind": "effect"})])
    g = make_game()
    pa, pb = g.state.players
    s0 = pa.shikigami[0]
    pb.shield = 0
    _place_field(g, 0, 10010151, 3)
    _place_field(g, 0, 10010151, 5)
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 2, Ref(player=1, shikigami=0))
    assert [ph.intensity for ph in pa.fields] == [1, 5]     # 仅首个同名代受
    assert s0.health == 4
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 5, Ref(player=1, shikigami=0))
    g._drain_queue()
    assert [ph.intensity for ph in pa.fields] == [5]        # 靠后者不承伤也不承受溢出
    assert s0.health == 4


def test_redirect_split_by_damage_category(db, make_game):
    """永劫轮回②（定案(10)）："幻境改为对己方所有式神有效"——己方其他式神受
    伤害仍由两种幻境**分别**代受：日轮之城（field_card 指定牌）代受战斗伤害、
    新月之哀代受非战斗伤害（各自只在自己类别上生效）。"""
    _field(db, 10010161, intensity=5)       # 新月之哀型（非战斗）
    _field(db, 10010162, intensity=5)       # 日轮之城型（战斗）
    db.shikigami[100101] = F.shiki(100101, abilities=[
        F.block(F.Step(op="redirect_to_field", field_shikigami="self",
                       field_card=10010162),
                when="on_after_shield", priority=1,
                condition={"victim_side": "friendly", "victim_kind": "shikigami",
                           "victim_not_shikigami": 100101, "kind": "combat"}),
        F.block(F.Step(op="redirect_to_field", field_shikigami="self",
                       field_card=10010161),
                when="on_after_shield", priority=1,
                condition={"victim_side": "friendly", "victim_kind": "shikigami",
                           "victim_not_shikigami": 100101, "kind": "effect"}),
    ])
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.fields.append(FieldState(card=CardInstance(uid=10010161, id=10010161), intensity=5, shikigami=100101))
    pa.fields.append(FieldState(card=CardInstance(uid=10010162, id=10010162), intensity=5, shikigami=100101))
    # 己方其他式神受非战斗伤害 → 新月之哀代受
    g.deal_to_shikigami(Ref(player=0, shikigami=1), 3, Ref(player=1, shikigami=0))
    assert [ph.intensity for ph in pa.fields] == [2, 5]
    # 己方其他式神受战斗伤害 → 日轮之城代受
    g.deal_to_shikigami(Ref(player=0, shikigami=1), 2, Ref(player=1, shikigami=0),
                        kind="combat")
    assert [ph.intensity for ph in pa.fields] == [2, 3]


def test_field_op_enemy_targeted_excludes_veil(db, make_game):
    """幻境[帷幕]（定案(11)）：带[帷幕]的幻境不能成为**敌方**效果的目标——
    敌方取对象类 pick（first/max_intensity）候选池排除之；无目标效果（all）
    与己方效果不受影响。"""
    _field(db, 10010151)
    _field(db, 10010152)
    g = make_game()
    pa, pb = g.state.players
    pb.fields.append(FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=9, shikigami=100101,
                                keywords=["veil"]))
    pb.fields.append(FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=2, shikigami=100101))
    cid = 10010153
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="field_op", side="enemy", pick="max_intensity", action="destroy")])
    pa.orb = 9
    play(g, 0, cid)
    g._drain_queue()
    # 帷幕者（耐久 9 最大）免被指：消灭的是耐久 2 的
    assert [ph.card.id for ph in pb.fields] == [10010151]
    cid2 = 10010154
    db.cards[cid2] = F.card(cid2, token=True, steps=[
        F.Step(op="field_op", side="enemy", pick="all", action="intensity",
               amount=-1)])
    play(g, 0, cid2)
    assert pb.fields[0].intensity == 8              # 无目标效果不受帷幕影响


def test_choose_pool_exclude_shikigami(db, make_game):
    """白骨之盾"一个己方其他式神"（定案(12)）：choose 池经 exclude_shikigami
    过滤键排除卡牌所属式神本人——主动使用不能以他为目标（响应路径由
    victim_not_shikigami 保证，既有口径不变）。"""
    cid = 10010151
    db.cards[cid] = F.card(
        cid, token=True, steps=[F.Step(op="gain_shield", amount=4)],
        target=T(kind="choose", pool="friendly_shikigami",
                 exclude_shikigami=100101))
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    for s in pa.shikigami:
        s.level = 1                             # 在场才进 choose 池
    with pytest.raises(IllegalAction):
        play(g, 0, cid, target=Ref(player=0, shikigami=0))  # 久次良本人：不合法
    play(g, 0, cid, target=Ref(player=0, shikigami=1))      # 其他式神：合法
    assert pa.shikigami[1].shield == 4
    assert pa.shikigami[0].shield == 0


def test_field_threshold_within_turn_start_block(db, make_game):
    """月坠阈值判定收窄（定案(13)）："然后若耐久>=30"只在"己方回合开始时获得
    耐久"那一串结算内判定（获得耐久→然后若>=30 自毁并造成伤害）——其他途径
    获得耐久达阈值不自毁（不再挂 on_field_intensity_changed 任意途径判定）；
    同块多步共享首次判定快照（自毁归零后伤害步仍按判定时耐久通过）。"""
    _field(db, 10010151, intensity=15, abilities=[
        F.block(F.Step(op="boost_change", amount=2),
                when="on_before_field_intensity", condition={"field_self": True}),
        F.block(F.Step(op="field_op", pick="self_field", amount=3),
                F.Step(op="field_op", pick="self_field", action="destroy",
                       condition={"field_intensity_ge": 30}),
                F.Step(op="damage", amount=10,
                       target=T(kind="all", pool="enemy_character"),
                       condition={"field_intensity_ge": 30}),
                when="on_turn_start", condition={"active": "self"}),
    ])
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    _place_field(g, 0, 10010151, 26)
    # 其他途径获得耐久（26 + 10 + 2 = 38 达阈值）：不自毁、不造成伤害
    g._change_field_intensity(0, 0, 10, None, "效果")
    g._drain_queue()
    assert pa.fields[0].intensity == 38
    assert pb.health == 30
    # 己方回合开始：获得 3+2=5（26 复位口径 → 31 达阈值）→ 自毁并造成 10 伤
    pa.fields[0].intensity = 26
    g.emit("on_turn_start", player=0)
    g._drain_queue()
    assert pa.fields == []                          # 自毁出队
    assert pb.health == 20                          # 敌方牌手受 10
    assert pb.shikigami[0].defeated                 # 敌方式神同受 10（3/4 气绝）


def test_hand_card_type_play_condition(db, make_game):
    """余辉使用前提（定案(9)）：play_condition {hand_card_type: field}——手牌中
    有幻境牌才能使用（"弃一张幻境牌"蕴含的使用合法性谓词）；没有则不可用。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[F.Step(op="draw", count=1)],
                           play_condition={"hand_card_type": "field"})
    _field(db, 10010152)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    with pytest.raises(IllegalAction):
        play(g, 0, cid)                             # 手牌无幻境牌：不可用
    give(g, 0, 10010152)                            # 入手一张幻境牌
    play(g, 0, cid)                                 # 有了：可用


def test_discard_pick_empty_pool_continues(db, make_game):
    """余辉结算容错（定案(9)）：手牌无幻境候选时 discard_pick 不挂起，
    后续"抽三张牌"仍处理。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="discard_pick", card_type="field", count=1),
        F.Step(op="draw", count=3)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    before = len(pa.hand)
    play(g, 0, cid)                                 # 手牌无幻境牌：弃牌步空过
    assert g.state.pending_choice is None
    assert len(pa.hand) == before + 3               # 抽三张仍处理


def test_field_summon_pick_choice(db, make_game):
    """残阳无影"选择召唤一个泷夜叉姬的幻境"（定案(2)）：summon_field pick=choose
    开启 pending_choice（kind="field_summon_pick"，选项=她的非 token 幻境牌按
    id 升序）——玩家择一直接召唤（不经使用事件、不耗火、耐久=卡牌标注值），
    挂起块的后续步骤续跑；候选仅一张时不挂起直接召唤。"""
    for cid, inten in ((10010161, 3), (10010162, 5)):
        db.cards[cid] = F.card(cid, shikigami=100101, card_type="field",
                               intensity=inten)
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="summon_field", shikigami="self", pick="choose"),
        F.Step(op="draw", count=1)])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, cid)
    pend = g.state.pending_choice
    assert pend is not None and pend["kind"] == "field_summon_pick"
    assert pend["options"] == [10010161, 10010162]  # 按 id 升序
    with pytest.raises(IllegalAction):
        g.apply({"op": "end_turn"})                 # 挂起中拒绝 choose 以外指令
    orb_now, hand_before = pa.orb, len(pa.hand)
    g.apply({"op": "choose", "player": 0, "choice": 10010162})
    assert g.state.pending_choice is None
    assert [ph.card.id for ph in pa.fields] == [10010162]
    assert pa.fields[0].intensity == 5              # 卡牌标注值
    assert pa.orb == orb_now                        # 直接召唤不耗火
    assert len(pa.hand) == hand_before + 1          # 挂起块的抽牌步续跑
    # 候选仅一张：不挂起，直接召唤
    del db.cards[10010162]
    g2 = make_game()
    pa2 = g2.state.players[0]
    pa2.orb = 9
    play(g2, 0, cid)
    assert g2.state.pending_choice is None
    assert [ph.card.id for ph in pa2.fields] == [10010161]


def _redirect_block(exclude_sid: int):
    """"每当其他己方式神受伤时改由我承受"转移能力块（定案"转移链"测试用）。"""
    return F.block(
        F.Step(op="redirect_damage_to_self"),
        when="on_after_shield", priority=2,
        condition={"victim_side": "friendly", "victim_kind": "shikigami",
                   "victim_not_shikigami": exclude_sid})


def _grant_redirect(g, player: int, si: int, exclude_sid: int, uses: int = 99) -> TempGrant:
    """给式神注册一个被赋予的转移能力实例（TempGrant，能力进场序号区分实例）。"""
    grant = TempGrant(block=_redirect_block(exclude_sid), controller=player,
                      holder=Ref(player=player, shikigami=si),
                      uses=uses, seq=g.state.next_ability_seq())
    return g._register_temp_grant(grant)


def test_damage_redirect_chain_order(db, make_game):
    """转移链例1（定案"转移链"）：A 持形态能力"其他己方角色受伤改由我承受"，B 被
    赋予转移能力"其他角色受伤改由 B 承受"——A 受伤的场合：B 的赋予能力先触发
    （伤害目标改为 B），再触发 A 的形态能力（改由 A 承受），最终 A 受伤；B 的赋予
    能力在同一转移链上已执行过一次，不再触发（防回环）。"""
    db.shikigami[100101].ability = _redirect_block(100101)  # A（座 0）形态能力
    g = make_game()
    F.battle_setup(g)
    pb = g.state.players[1]
    _grant_redirect(g, 1, 1, 100102)                        # B（座 1）被赋予
    a, b = pb.shikigami[0], pb.shikigami[1]
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=0))
    assert a.health == 2                # 链 B赋予→A形态，最终 A 承受（4-2）
    assert b.health == 6                # B 无伤（其赋予能力在链上已执行，不再回环）


def test_damage_redirect_chain_double_grant(db, make_game):
    """转移链例2（定案"转移链"）：B 被赋予两个转移能力实例——A 受伤：第一次赋予
    先触发（→B），A 形态能力再触发（→A），第二次赋予触发（→B），最终 B 受伤；
    每个能力实例在同一转移链上各执行一次。"""
    db.shikigami[100101].ability = _redirect_block(100101)  # A 形态能力
    g = make_game()
    F.battle_setup(g)
    pb = g.state.players[1]
    _grant_redirect(g, 1, 1, 100102)    # 第一次赋予（能力进场序号小）
    _grant_redirect(g, 1, 1, 100102)    # 第二次赋予（序号大）
    a, b = pb.shikigami[0], pb.shikigami[1]
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=0))
    assert b.health == 4                # 链 ①→A形态→②，最终 B 承受（6-2）
    assert a.health == 4                # A 无伤


def test_damage_redirect_chain_no_loop(db, make_game):
    """转移链防循环（定案"转移链"）：两个"其他己方式神受伤改由我承受"同时在场——
    对第三方 C 的伤害按能力进场顺序经 A→B 各转移一次后终止（各自在同一链上只
    执行一次），最终 B 受伤，不再回环。"""
    db.shikigami[100101].ability = _redirect_block(100101)  # A
    db.shikigami[100102].ability = _redirect_block(100102)  # B
    g = make_game()
    F.battle_setup(g)
    pb = g.state.players[1]
    # 能力进场序号：A 先于 B（真实登记入口保持该次序）
    F.set_level(g, 1, 0)
    F.set_level(g, 1, 1)
    a, b, c = pb.shikigami[0], pb.shikigami[1], pb.shikigami[2]
    g.deal_to_shikigami(Ref(player=1, shikigami=2), 2, Ref(player=0, shikigami=0))
    assert b.health == 4                # A→B 各一次，最终 B 承受（6-2）
    assert a.health == 4 and c.health == 6


def test_damage_redirect_chain_dying_target(db, make_game):
    """转移链备注（定案"转移链"）：并行伤害事件中多个转移给同一目标——目标在第一次
    转移伤害后标记濒死（延时气绝），后续转移的新事件不再造成实际伤害（管线入口
    拦截），但各原事件仍被终止结算（原受伤者不受伤害）。"""
    from core.engine import _DamageEvent
    db.shikigami[100101].ability = _redirect_block(100101)  # A
    g = make_game()
    F.battle_setup(g)
    pb = g.state.players[1]
    a = pb.shikigami[0]
    a.health = 3
    src = Ref(player=0, shikigami=0)
    g._run_damage_queue([
        _DamageEvent(source=src, victim=Ref(player=1, shikigami=1), amount=4, kind="effect"),
        _DamageEvent(source=src, victim=Ref(player=1, shikigami=2), amount=4, kind="effect"),
        _DamageEvent(source=src, victim=Ref(player=1, shikigami=3), amount=4, kind="effect"),
    ])
    assert a.health <= 0 and (a.dying or a.defeated)  # 只承受第一次转移伤害（3-4，气绝清零）
    assert pb.shikigami[1].health == 6  # 原受伤者均不受伤害（各原事件均终止）
    assert pb.shikigami[2].health == 6
    assert pb.shikigami[3].health == 5


def test_damage_redirect_chain_immune_final_victim(db, make_game):
    """免疫只看最终受伤者（修正定案）：转移生成的新事件在护甲计算后优先级 3 接受
    免疫判定——代受者持"免疫敌方非战斗伤害"时，转移后的伤害被拦截（代受者与
    原受伤者均不受伤害）。"""
    db.shikigami[100101].ability = _redirect_block(100101)  # A 代受能力
    g = make_game()
    F.battle_setup(g)
    pb = g.state.players[1]
    a, b = pb.shikigami[0], pb.shikigami[1]
    a.immunities.append({"kind": "effect", "from": "enemy"})
    g.deal_to_shikigami(Ref(player=1, shikigami=1), 3, Ref(player=0, shikigami=0))
    assert a.health == 4                # 转移给 A 后被其免疫拦截
    assert b.health == 6                # 原受伤者无伤（原事件已终止）


@pytest.mark.parametrize("enhanced, expected", [(False, (4, 5)), (True, (6, 7))])
def test_stat_merge_same_effect_final_snapshot(real_game, enhanced, expected):
    """送祝福基础/增强：同效果对同目标的连续力量、生命刷新合并为最终快照。"""
    g = real_game([100117, 100101, 100102, 100104])
    pa, _ = F.battle_setup(g)
    pa.ext["dice_six_count"] = 3 if enhanced else 0
    play(g, 0, 10011702, target=Ref(player=0, shikigami=0))
    stats = [e for e in g.state.timeline
             if e.get("v") == "stat" and e.get("p") == 0 and e.get("s") == 0]
    assert len(stats) == 1
    assert (stats[0]["r"]["power"], stats[0]["r"]["health"]) == expected
    assert stats[0]["r"]["max_health"] == expected[1]


def test_stat_merge_shield_final_snapshot(real_game):
    """森之佑：力量、生命、护甲连续刷新只保留含全部最终数值的快照。"""
    g = real_game([100203, 100101, 100102, 100104], check_deck=False)
    F.battle_setup(g)
    before = len(g.state.timeline)
    play(g, 0, 10020302, target=Ref(player=0, shikigami=0))
    stats = [e for e in g.state.timeline[before:]
             if e.get("v") == "stat" and (e.get("r") or {}).get("reason") != "orb_spend"]
    assert len(stats) == 1
    assert (stats[0]["r"]["power"], stats[0]["r"]["health"],
            stats[0]["r"]["shield"]) == (3, 7, 1)


def test_stat_merge_multi_target_refresh_stays_parallel(db, make_game):
    """多目标各自合并力量/生命/护甲刷新，同一效果单元只产生一轮并行 stat。"""
    target = T(kind="all", pool="friendly_shikigami")
    db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="buff_power", amount=1, perm=True, target=target),
        F.Step(op="buff_health", amount=1, perm=True, target=target),
        F.Step(op="gain_shield", amount=1, target=target),
    ])
    g = make_game()
    pa, _ = F.battle_setup(g)
    for s in pa.shikigami:
        s.level = 1
    play(g, 0, 10010151)
    stats = [e for e in g.state.timeline
             if e.get("v") == "stat" and (e.get("r") or {}).get("reason") != "orb_spend"]
    assert len(stats) == 4
    assert len({e.get("g") for e in stats}) == 1 and stats[0]["g"] is not None


def test_step_chosen_side_branches_without_usage_methods(db, make_game):
    """单一选择目标按敌我分派步骤，不需要拆成多择使用方式。"""
    cid = 10010191
    db.cards[cid] = F.card(cid, token=True,
                           target=T(kind="choose", pool="any_shikigami"), steps=[
        F.Step(op="gain_shield", amount=1, condition={"chosen_side": "friendly"}),
        F.Step(op="gain_shield", amount=1, kind="fragile",
               condition={"chosen_side": "enemy"}),
    ])
    g = make_game()
    pa, pb = F.battle_setup(g)
    card = give(g, 0, cid)
    play(g, 0, cid, target={"player": 0, "shikigami": 0})
    assert pa.shikigami[0].shield == 1 and pb.shikigami[0].shield == 0
    pa.orb = 2
    card = give(g, 0, cid)
    play(g, 0, cid, target={"player": 1, "shikigami": 0})
    assert pa.shikigami[0].shield == 1 and pb.shikigami[0].shield == -1
    assert not db.cards[cid].methods
