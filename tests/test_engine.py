"""引擎核心流程：开局结构、出击经济、升级规则、回合开始阶段、气绝/复活、护甲清除、
抽牌事件管线、牌移动事件、灵咒框架。"""
import pytest

from core.engine import IllegalAction
from core.model import GameConfig, Ref
from db.schema import InvocationDef
from tests import factories as F
from tests.factories import give, pass_turns, play


def test_game_start_setup(make_game):
    g = make_game()
    a, b = g.state.players
    assert len(b.hand) == 5                        # 双方起始手牌均 5 张
    assert len(a.hand) == 6                        # 先手回合开始再抽 1 → 6 张
    assert b.shield == 5                           # 后手补偿 5 点牌手护甲
    assert a.shield == 0
    assert a.shikigami[0].level == 1               # 最左侧式神自动升至 1 级
    assert all(s.level == 0 for s in a.shikigami[1:])
    assert [s.home_slot for s in a.shikigami] == [1, 2, 3, 4]  # 准备区编号
    assert a.turn_count == 1 and b.turn_count == 0


def test_opening_upgrade_emits_visual_for_both_players(make_game):
    """双方最左式神开局自动升级均产生升级视觉事件。"""
    game = make_game()
    events = [(entry["p"], entry["s"]) for entry in game.state.timeline
              if entry.get("v") == "upgrade"]
    assert events == [(0, 0), (1, 0)]


def test_first_turn_economy(make_game):
    g = make_game(auto_skip_upgrade=False)
    a, b = g.state.players
    assert a.orb == 1                 # 先手第 1 回合 1 鬼火
    assert a.upgrades == 1            # 每个己方回合均有 1 次升级机会（含第 1 回合）
    assert a.assaults_left == 1
    g.apply({"op": "debug_skip_upgrade"})   # 调试跳过升级阶段进入主要阶段
    g.apply({"op": "end_turn"})
    assert b.orb == 2 and b.upgrades == 1 and b.turn_count == 1


def test_upgrade_phase_gating(make_game):
    """升级阶段：只能执行 upgrade；升级耗尽或无目标后进入主要阶段。"""
    g = make_game(auto_skip_upgrade=False)
    a = g.state.players[0]
    assert g.state.phase == "upgrade"
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 0})
    with pytest.raises(IllegalAction):
        g.apply({"op": "end_turn"})
    g.apply({"op": "upgrade", "index": 1})      # 0 级里升 1 级
    assert g.state.phase == "battle"
    assert a.upgrades == 0
    # 主要阶段才能使用非升级指令
    g.apply({"op": "end_turn"})


def test_mulligan_flow(db, make_game):
    """游戏开始阶段：调度 → 双方确认 → 入场升级 → 先手抽 1；换入牌继承换出牌的 hand_seq。"""
    g = make_game(mulligan=True)
    assert g.state.phase == "mulligan"
    with pytest.raises(IllegalAction):
        g.apply({"op": "end_turn"})   # 调度阶段不能用对战指令
    a, b = g.state.players
    assert len(a.hand) == 5 and a.mulligans_left == 3
    old_seq = a.hand[0].hand_seq
    g.apply({"op": "mulligan", "player": 0, "uid": a.hand[0].uid})
    assert len(a.hand) == 5 and a.mulligans_left == 2   # 返回 1 张再随机抽 1
    assert a.hand[0].hand_seq == old_seq                # 新牌继承原位置顺序编号
    assert g.state.log[-2:] == [
        f"{a.name} 调度了一张手牌（剩余 2 次）", f"{a.name} 进行了调度"]
    assert g.state.log_vis[-2:] == [0, 1]
    assert [entry.get("o") for entry in g.state.timeline[-2:]] == [0, 1]
    g.apply({"op": "ready", "player": 0})
    assert g.state.phase == "mulligan"                  # B 未确认
    g.apply({"op": "ready", "player": 1})
    assert g.state.phase == "battle"
    assert len(a.hand) == 6                             # 先手抽 1
    assert a.shikigami[0].level == 1                    # 入场后最左升 1 级


def test_hand_seq_compacts_on_leave(make_game):
    """手牌顺序编号始终 1..N；卡牌离开手牌后大于它的编号均 -1。"""
    g = make_game()
    a = g.state.players[0]
    # 找一张当前可打出的手牌（所属式神已 1 级且费用足够）
    starter_id = a.shikigami[0].id
    card = next(c for c in a.hand if g.db.cards[c.id].shikigami == starter_id)
    old_seq = card.hand_seq
    g.apply({"op": "play_card", "uid": card.uid})
    assert card not in a.hand
    assert all(c.hand_seq != old_seq for c in a.hand)
    # 剩余编号连续
    seqs = sorted(c.hand_seq for c in a.hand)
    assert seqs == list(range(1, len(a.hand) + 1))


def test_assault_costs_orb_and_action(make_game):
    g = make_game()
    a, b = g.state.players
    g.apply({"op": "assault", "index": 0})        # 3 攻打脸：后手 5 甲先吸收
    assert a.orb == 0 and a.assaults_left == 0    # 出击耗 1 火 + 每回合唯一出击次数
    assert b.shield == 2 and b.health == 30       # 5 甲 - 3 = 2
    with pytest.raises(IllegalAction):
        g.apply({"op": "assault", "index": 0})


def test_assault_error_query_is_read_only(make_game):
    g = make_game()
    before = g.state.model_dump()
    assert g.assault_error(0, 0) is None
    assert g.state.model_dump() == before

    g.current.orb = 0
    before = g.state.model_dump()
    assert "鬼火" in g.assault_error(0, 0)
    assert g.state.model_dump() == before


def test_upgrade_lowest_rule(make_game):
    g = make_game(auto_skip_upgrade=False)
    g.apply({"op": "debug_skip_upgrade"})
    g.apply({"op": "end_turn"})                  # B 第 1 回合
    g.apply({"op": "debug_skip_upgrade"})
    g.apply({"op": "end_turn"})                  # A 第 2 回合，1 次升级机会
    a = g.state.players[0]
    with pytest.raises(IllegalAction):
        g.apply({"op": "upgrade", "index": 0})    # 已 1 级，不是己方最低
    g.apply({"op": "upgrade", "index": 2})        # 0 级里任选其一
    assert a.shikigami[2].level == 1
    with pytest.raises(IllegalAction):
        g.apply({"op": "upgrade", "index": 1})    # 机会已用完


def test_extra_upgrade_turns(make_game):
    """先手第 7 / 后手第 3 个己方回合各 +1 升级机会。"""
    g = make_game(auto_skip_upgrade=False)
    a, b = g.state.players
    for _ in range(5):                            # 推进到 B 的第 3 回合
        if g.state.phase == "upgrade":
            g.apply({"op": "debug_skip_upgrade"})
        g.apply({"op": "end_turn"})
    assert b.turn_count == 3 and b.upgrades == 2
    for _ in range(7):                            # 推进到 A 的第 7 回合
        if g.state.phase == "upgrade":
            g.apply({"op": "debug_skip_upgrade"})
        g.apply({"op": "end_turn"})
    assert a.turn_count == 7 and a.upgrades == 2


def test_draw_after_turn_start_effects(db, make_game):
    """回合开始抽牌在回合开始触发的效果结算完之后。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="damage", amount=1, target=F.T(kind="all", pool="enemy_player")),
        when="on_turn_start", condition={"player": "self"}, timing="queue", mode="atomic")
    g = make_game()
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})                   # A 第 2 回合开始
    i_end = g.history.index("on_turn_end")
    i_start = g.history.index("on_turn_start", i_end)
    i_dmg = g.history.index("on_player_damaged", i_start)
    i_draw = g.history.index("on_draw", i_start)
    assert i_start < i_dmg < i_draw


def test_shield_clears_at_turn_start(make_game):
    """己方护甲（式神及牌手）在回合开始阶段清除。"""
    g = make_game()
    a, b = g.state.players
    a.shikigami[0].shield = 3
    a.shield = 2
    g.apply({"op": "end_turn"})                   # B 回合开始：B 的 5 甲被清除
    assert b.shield == 0
    g.apply({"op": "end_turn"})                   # A 回合开始
    assert a.shield == 0 and a.shikigami[0].shield == 0


def test_combat_zone_retreats_at_turn_start(make_game):
    """回合开始阶段：己方战斗区式神退回准备区（不视为出击/移动指令）。"""
    g = make_game()
    a = g.state.players[0]
    g.apply({"op": "assault", "index": 0})        # 出击后驻留战斗区
    assert a.combat_index == 0
    g.apply({"op": "end_turn"})                   # B 回合：A 的墙仍在战斗区
    assert a.combat_index == 0
    g.apply({"op": "end_turn"})                   # A 回合开始：退回准备区
    assert a.combat_index is None
    assert a.shikigami[0].in_play                 # 退回不是离场


def test_zero_level_ability_flag(db, make_game):
    """trigger_when_not_in_play：书翁/三尾狐类能力在 0 级（未升级）也可触发；未标记则不触发。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="draw", count=1),
        when="on_game_start", trigger_when_not_in_play=True)
    db.shikigami[100102].ability = F.block(
        F.Step(op="damage", amount=1, target=F.T(kind="all", pool="enemy_player")),
        when="on_game_start")                              # 未标记：0 级不触发
    g = make_game()
    a, b = g.state.players
    assert len(a.hand) == 7                                # 5 起始 + 1 游戏开始能力 + 1 先手抽
    assert len(b.hand) == 6                                # 5 起始 + 1 游戏开始能力
    assert a.health == 30 and b.health == 30               # 未标记的 0 级能力未触发


def test_defeated_and_revive(db, make_game):
    db.cards[10010151] = F.card(10010151, steps=[F.dmg(3)], token=True,
                                target=F.T(kind="choose", pool="enemy_shikigami"))
    g = make_game()
    b = g.state.players[1]
    b.shikigami[0].health = 3
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert b.shikigami[0].defeated is True
    assert b.shikigami[0].revive_countdown == 3
    for _ in range(6):                            # B 的 3 个回合开始递减后复活
        g.apply({"op": "end_turn"})
    assert b.shikigami[0].defeated is False
    assert b.shikigami[0].health == b.shikigami[0].max_health


def test_zero_level_cannot_revive(make_game):
    """0 级（未在场）式神不能复活（倒计时不递减）。"""
    g = make_game()
    s = g.state.players[0].shikigami[1]
    s.defeated = True
    s.revive_countdown = 1
    for _ in range(2):                                     # 推进到 A 的下个回合开始
        g.apply({"op": "end_turn"})
    assert s.defeated is True and s.revive_countdown == 1


def test_deck_out_loss(make_game):
    g = make_game()
    g.state.players[0].deck.clear()
    g.apply({"op": "end_turn"})
    g.apply({"op": "end_turn"})                   # A 回合开始抽牌时牌库为空 → 判负
    assert g.state.winner == 1


def test_mulligan_diagnostic_log_records_both_directions(make_game, caplog):
    """调度诊断日志记录换出与换入卡牌的 UID、id 和移动方向。"""
    game = make_game()
    game.state.phase = "mulligan"
    game.current.mulligans_left = 1
    card = game.current.hand[0]
    caplog.set_level("INFO", logger="bwpro.battle")

    game.apply({"op": "mulligan", "player": 0, "uid": card.uid})

    assert "调度换出" in caplog.text and "调度换入" in caplog.text
    assert f"uid={card.uid}" in caplog.text
    assert f"id={card.id}" in caplog.text
    assert "hand->deck" in caplog.text and "deck->hand" in caplog.text


def test_opening_mulligan_shuffles_only_after_actual_swap(make_game, monkeypatch):
    """开局调度未换牌不洗；实际换牌后直到本次调度收尾才洗牌一次。"""
    game = make_game()
    game.state.phase = "mulligan"
    calls = []
    original = game.shuffle_deck
    monkeypatch.setattr(game, "shuffle_deck",
                        lambda player: (calls.append(player), original(player)))
    game.apply({"op": "ready", "player": 0})
    assert calls == []

    game = make_game()
    game.state.phase = "mulligan"
    player = game.current
    calls = []
    original = game.shuffle_deck
    monkeypatch.setattr(game, "shuffle_deck",
                        lambda target: (calls.append(target), original(target)))
    game.apply({"op": "mulligan", "player": 0, "uid": player.hand[0].uid})
    assert calls == []
    game.apply({"op": "ready", "player": 0})
    assert calls == [player]


def test_mulligan_empty_hand_or_deck_is_noop(make_game, monkeypatch):
    """手牌或牌库为空时调度不执行，不扣次数、不洗牌，直接视为本次完成。"""
    for empty_zone in ("hand", "deck"):
        game = make_game()
        game.state.phase = "mulligan"
        player = game.current
        getattr(player, empty_zone).clear()
        calls = []
        monkeypatch.setattr(game, "shuffle_deck", lambda target: calls.append(target))
        before = (player.mulligans_left, list(player.hand), list(player.deck))

        game.apply({"op": "mulligan", "player": 0, "uid": 999999})

        assert player.mulligan_done
        assert (player.mulligans_left, player.hand, player.deck) == before
        assert calls == []


def test_battle_mulligan_without_swap_does_not_shuffle(db, make_game, monkeypatch):
    """战中调度直接结束或未换牌时不洗牌；至少交换一次才在收尾洗牌。"""
    cid = 10010169
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="mulligan_hand", times=2, shuffle=True)])
    game = make_game()
    player = game.current
    player.orb = 9
    play(game, 0, cid)
    calls = []
    monkeypatch.setattr(game, "shuffle_deck", lambda target: calls.append(target))

    game.apply({"op": "choose", "player": 0})
    assert calls == []


def test_move_swap_and_combat_trade(make_game):
    g = make_game()
    g.apply({"op": "debug_move", "args": {"player": 0, "index": 0}})
    g.apply({"op": "assault", "index": 0})        # A 0 号出击打脸并驻留
    g.apply({"op": "end_turn"})
    seen = []
    orig_emit = g.emit

    def spy(name, **kw):
        if name == "on_damage":
            seen.append(kw["victim"])
        orig_emit(name, **kw)

    g.emit = spy
    g.apply({"op": "assault", "index": 0})        # B 0 号撞 A 战斗区 0 号：3 ↔ 3
    a0 = g.state.players[0].shikigami[0]
    b0 = g.state.players[1].shikigami[0]
    assert a0.health == 1 and b0.health == 1      # 4 - 3，同时结算
    assert seen[0] == Ref(player=1, shikigami=0)  # 反击：攻击者先受伤
    assert seen[1] == Ref(player=0, shikigami=0)  # 攻击：被攻击者后受伤


def test_passive_only_in_play_and_own_turn(db, make_game):
    """被动只在式神情在场时触发，且只打在场目标（0 级不可被指定）。"""
    for sid in (100101, 100102):
        db.shikigami[sid].ability = F.block(
            F.Step(op="damage", amount=1, target=F.T(kind="all", pool="enemy_shikigami")),
            when="on_turn_end", condition={"player": "self"}, timing="queue", mode="atomic")
    g = make_game()
    g.apply({"op": "end_turn"})                   # A 结束：仅 100101（1 级在场）触发
    b = g.state.players[1]
    assert b.shikigami[0].health == 3             # 4 - 1（唯一在场目标）
    assert b.shikigami[1].health == 6             # 0 级未在场，不掉血
    g.apply({"op": "end_turn"})                   # B 结束：B 的 100101 触发
    assert g.state.players[0].shikigami[0].health == 3


def test_player_defeat_pending_end(db, make_game):
    """牌手气绝 → 待结束：已入队的触发能力不再执行；后续伤害/治疗对气绝牌手不再生效。"""
    # B 的式神能力：己方牌手受伤后抽 1（延时时机）——牌手致死后不应执行
    db.shikigami[100101].ability = F.block(
        F.Step(op="draw", count=1),
        when="on_player_damaged", condition={"player": "self"}, timing="queue", mode="atomic")
    db.cards[10010151] = F.card(
        10010151, token=True,
        target=F.T(kind="choose", pool="enemy_player"),
        steps=[F.dmg(40), F.Step(op="heal", amount=10)], block_kw={"mode": "atomic"})
    g = make_game()
    b = g.state.players[1]
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1)})
    assert b.defeated is True and g.state.winner == 0
    assert b.health == -5                         # 5 甲吸收后 35 点致死；后续治疗 10 不再生效
    assert len(b.hand) == 5                       # 已入队的"受伤后抽 1"被清除，不再执行


def test_pending_end_blocks_insert_abilities(db, make_game):
    """待结束：牌手气绝后，同一结算链内后续事件不再触发 insert 时机能力。"""
    # B 的式神能力：任意式神受伤后立即抽 1（即时时机）——牌手已气绝则不应执行
    db.shikigami[100101].ability = F.block(
        F.Step(op="draw", count=1),
        when="on_damage", timing="insert", mode="atomic")
    db.cards[10010151] = F.card(
        10010151, token=True,
        target=F.T(kind="choose", pool="enemy_player"),
        steps=[F.dmg(40),
               F.Step(op="damage", amount=1, target=F.T(kind="all", pool="enemy_shikigami"))],
        block_kw={"mode": "atomic"})
    g = make_game()
    b = g.state.players[1]
    initial_health = [s.health for s in b.shikigami]
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1)})
    assert b.defeated is True and g.state.winner == 0
    assert len(b.hand) == 5  # 气绝后的 on_damage 事件不再触发 insert 能力
    assert [s.health for s in b.shikigami] == initial_health  # 后续伤害步骤立即终止
    assert not any(entry.get("v") == "defeated" for entry in g.state.timeline)


def test_player_defeat_skips_same_event_and_card_wrapup(db, make_game):
    """致死当拍不再发受伤事件、执行插入能力或进行使用/弹回收尾。"""
    db.shikigami[100101].ability = F.block(
        F.Step(op="draw", count=1), when="on_player_damaged", timing="insert")
    db.cards[10010151] = F.card(
        10010151, token=True, keywords=["rebound"],
        target=F.T(kind="choose", pool="enemy_player"), steps=[F.dmg(40)])
    g = make_game()
    b = g.state.players[1]
    card = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": card.uid, "target": Ref(player=1)})

    assert b.defeated and g.state.winner == 0
    assert len(b.hand) == 5
    assert "on_player_damaged" not in g.history
    assert "on_card_played" not in g.history
    assert card in g.state.players[0].graveyard and card not in g.state.players[0].hand


def test_player_defeat_skips_luck_continuation(db, make_game):
    """运势成功后的致死步骤同样终止后续步骤与使用事件。"""
    db.cards[10010151] = F.card(
        10010151, token=True, target=F.T(kind="choose", pool="enemy_player"),
        steps=[F.dmg(40), F.Step(op="draw", count=1)],
        block_kw={"luck": 4, "mode": "atomic"})
    g = make_game()
    g.rng.randint = lambda _a, _b: 6
    b = g.state.players[1]
    card = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": card.uid, "target": Ref(player=1)})

    assert b.defeated and g.state.winner == 0
    assert len(b.hand) == 5
    assert "on_card_played" not in g.history


def test_player_defeat_stops_assault_wrapup(db, make_game):
    """普通交战致死后不再补发攻击后/战斗结束，也不播放后续气绝事件。"""
    g = make_game()
    a, b = g.state.players
    a.shikigami[0].base_power = 40
    b.health = 1
    b.shield = 0
    b.combat_index = None
    g.apply({"op": "assault", "index": 0})

    assert b.defeated and g.state.winner == 0
    assert "on_after_assault" not in g.history
    assert "on_battle_end" not in g.history
    assert not any(entry.get("v") == "defeated" for entry in g.state.timeline)


def test_player_defeat_stops_combat_and_extra_attacks(db, make_game):
    """战斗牌效果或首段额外攻击致死后，不再发起任何后续战斗。"""
    from core import actions
    from core.model import ExecContext

    db.cards[10010151] = F.card(
        10010151, card_type="combat",
        steps=[F.dmg(40, F.T(kind="all", pool="enemy_player"))])
    g = make_game()
    a, b = g.state.players
    b.health, b.shield, b.combat_index = 1, 0, None
    card = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": card.uid})
    assert b.defeated and g.state.winner == 0
    assert card in a.graveyard
    assert "on_before_assault" not in g.history
    assert a.combat_index is None

    g = make_game()
    a, b = g.state.players
    b.health, b.shield, b.combat_index = 1, 0, None
    for shiki in a.shikigami[:2]:
        shiki.base_power = 40
    refs = [Ref(player=0, shikigami=index) for index in (0, 1)]
    actions.ACTIONS["launch_attack"](
        g, ExecContext(controller=0), targets=refs, random_order=True)
    assert b.defeated and g.state.winner == 0
    assert g.history.count("on_before_assault") == 1
    assert a.combat_index != 1  # 首段攻击者已进场合法，第二名不得再进场


@pytest.mark.parametrize("op", ["random_damage", "distribute_damage"])
def test_player_defeat_stops_multi_wave_damage(db, make_game, op):
    """多波伤害先命中牌手后，后续波次与延后气绝均停止。"""
    params = ({"amount": 40, "pool": "enemy_character", "sequential": True}
              if op == "random_damage" else
              {"amount": 3, "pool": "enemy_character"})
    db.cards[10010151] = F.card(10010151, token=True, steps=[F.Step(op=op, **params)])
    g = make_game()
    calls = iter((True, False))
    g.rng.choice = lambda seq: seq[-1] if next(calls, False) else seq[0]
    b = g.state.players[1]
    b.health = 1
    b.shield = 0
    initial_health = [s.health for s in b.shikigami]
    card = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": card.uid})

    assert b.defeated and g.state.winner == 0
    assert [s.health for s in b.shikigami] == initial_health
    assert not any(entry.get("v") == "defeated" for entry in g.state.timeline)


def test_player_defeat_stops_repeat_substeps(db, make_game):
    """repeat(interleaved) 首轮致死后不再执行后续子步骤或重复轮次。"""
    db.cards[10010151] = F.card(
        10010151, token=True, target=F.T(kind="choose", pool="enemy_player"),
        steps=[F.Step(op="repeat", count=2, mode="interleaved",
                      steps=[F.dmg(40), F.Step(op="draw", count=1)])])
    g = make_game()
    b = g.state.players[1]
    card = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": card.uid, "target": Ref(player=1)})

    assert b.defeated and g.state.winner == 0
    assert len(b.hand) == 5
    assert "on_card_played" not in g.history


def test_draw_until_lethal_self_damage_skips_haste(db, make_game):
    """逐张自伤抽牌致死后，不再授予抽牌对应的迅捷。"""
    db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="draw_until", level_sum_ge=5,
               damage_per_draw=1, haste_per_draw=True)])
    g = make_game()
    a = g.state.players[0]
    a.health = 1
    a.orb = 9
    play(g, 0, 10010151)

    assert a.defeated and g.state.winner == 1
    assert all("haste" not in s.one_shot_keywords for s in a.shikigami)


def test_battle_end_lethal_skips_reuse(db, make_game, monkeypatch):
    """战斗结束事件致死时，即使攻击者已气绝也不再调用复用。"""
    from core import actions

    db.shikigami[100102].ability = F.block(
        F.dmg(40, F.T(kind="all", pool="enemy_player")), when="on_battle_end")
    db.cards[10010151] = F.card(
        10010151, shikigami=100101, card_type="combat",
        steps=[F.Step(op="reuse_card", on_defeat=True)])
    calls = []
    original = actions.ACTIONS["reuse_card"]

    def spy(game, ctx, **kwargs):
        calls.append(ctx.card)
        return original(game, ctx, **kwargs)

    monkeypatch.setitem(actions.ACTIONS, "reuse_card", spy)
    g = make_game()
    a, b = g.state.players
    a.shikigami[0].health = 1
    b.shikigami[0].base_power = 40
    b.health = 1
    b.shield = 0
    g.apply({"op": "assault", "index": 0})

    assert b.defeated and g.state.winner == 0
    assert calls == []


def test_defeat_event_has_source_and_reason(db, make_game):
    """气绝事件要素：来源、气绝者、原因（载荷供能力条件匹配）。"""
    db.cards[10010151] = F.card(10010151, steps=[F.dmg(3)], token=True,
                                target=F.T(kind="choose", pool="enemy_shikigami"))
    g = make_game()
    b = g.state.players[1]
    b.shikigami[0].health = 3
    seen = []
    orig_emit = g.emit
    def spy(name, **kw):
        if name == "on_shikigami_defeated":
            seen.append(kw)
        return orig_emit(name, **kw)
    g.emit = spy
    c = give(g, 0, 10010151)
    g.apply({"op": "play_card", "uid": c.uid, "target": Ref(player=1, shikigami=0)})
    assert len(seen) == 1
    assert seen[0]["victim"] == Ref(player=1, shikigami=0)
    assert seen[0]["source"] == Ref(player=0, shikigami=0)   # 伤害来源 = 出牌式神的所属
    assert seen[0]["reason"] == "伤害"


# ==========================================================================
# 爆牌 / 空库替换 / 战中调度 / 抽牌替换
# ==========================================================================

def test_hand_cap_burns_excess(db, make_game):
    """爆牌（hand_cap=12）：移入手牌超上限的牌转而置入墓地——抽牌与
    生成置入手牌共用 move_card 同一条路径。"""
    gen, token_cid = 10010167, 10010166
    db.cards[token_cid] = F.card(token_cid, token=True)
    db.cards[gen] = F.card(
        gen, steps=[F.Step(op="generate", card_id=token_cid, count=2)], token=True)
    g = make_game()
    pa = g.state.players[0]
    for _ in range(12 - len(pa.hand)):
        give(g, 0, token_cid)
    assert len(pa.hand) == 12
    grave_before = len(pa.zones.get("graveyard", []))
    g.draw_cards(0, 1)                            # 抽牌爆牌：牌库顶牌转墓地（抽牌事件单元完成时内联结算）
    assert len(pa.hand) == 12
    assert len(pa.zones["graveyard"]) == grave_before + 1
    # 生成置入手牌同路径：腾 1 格后打出生成 2 张 → 1 张入手、1 张爆掉
    g.move_card(pa, pa.hand[0], "graveyard")
    pa.orb = 9
    play(g, 0, gen)
    assert len(pa.hand) == 12
    burned = [c for c in pa.zones["graveyard"] if c.id == token_cid]
    assert len(burned) >= 1


def test_empty_deck_burn_replaces_loss(db, make_game):
    """觉醒·书翁型空库替换（全卡盘点(16) 裁决：牌手级永久能力，觉醒落点写
    p.ext["deck_out_burn"]）：牌库为空时抽牌改为对敌方牌手造成 10 点伤害（每张
    空抽各触发一次），伤害致死走正常牌手气绝判负；书翁气绝后能力仍在——不判负、
    照烧 10，伤害来源为无（式神不在场）。"""
    awaken_cid = 10010168
    db.cards[awaken_cid] = F.card(awaken_cid, subtype="awaken",
                                  tags=["deck_out_burn"], token=True)
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.orb = 9
    play(g, 0, awaken_cid)                        # 觉醒落点授予牌手级永久能力
    assert pa.ext["deck_out_burn"] == 0
    pa.deck.clear()
    for expected in (20, 10):
        pass_turns(g, 2)                          # A 回合开始空抽 → 烧 10
        assert pb.health == expected and g.state.winner is None
    pass_turns(g, 2)                              # 再空抽 → 30→0，敌方牌手气绝
    assert pb.defeated and g.state.winner == 0
    # 书翁气绝后：能力仍在（不判负、照烧 10），伤害来源为无
    g3 = make_game()
    pa3, pb3 = g3.state.players
    pb3.shield = 0
    pa3.orb = 9
    seen: list = []
    orig_deal = g3.deal_to_player

    def _spy(*a, **k):
        seen.append(a[2] if len(a) > 2 else k.get("source"))
        return orig_deal(*a, **k)

    g3.deal_to_player = _spy
    play(g3, 0, awaken_cid)
    s3 = pa3.shikigami[0]
    s3.health = 0
    g3.check_defeated(Ref(player=0, shikigami=0))
    g3._drain_queue()
    assert s3.defeated
    pa3.deck.clear()
    seen.clear()
    pass_turns(g3, 2)
    assert pb3.health == 20 and g3.state.winner is None  # 照烧 10、不判负
    assert seen and seen[-1] is None                     # 书翁不在场：无来源伤害
    # 对照：无该能力的空库抽牌照常判负
    g2 = make_game()
    g2.state.players[0].deck.clear()
    pass_turns(g2, 2)
    assert g2.state.winner == 1


def test_battle_mulligan_flow(db, make_game):
    """战中调度（云游，mulligan_hand）：出牌挂起 pending mulligan_pick——choose 带
    uid 先选换出牌再交换原位置，choose 不带 uid 提前结束；实际换过牌才洗牌，
    随后续跑挂起块的剩余步骤。"""
    cid = 10010169
    db.cards[cid] = F.card(
        cid, steps=[F.Step(op="mulligan_hand", times=3, shuffle=True),
                    F.Step(op="draw", count=1)], token=True)
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    hand_before = len(pa.hand)                    # 打出后净手牌（不含本牌）
    c = give(g, 0, cid)
    g.apply({"op": "play_card", "uid": c.uid})
    pend = g.state.pending_choice
    assert pend and pend["kind"] == "mulligan_pick" and pend["remaining"] == 3
    uid = pa.hand[0].uid
    g.apply({"op": "choose", "uid": uid, "player": 0})       # 换 1 张
    assert g.state.pending_choice["remaining"] == 2
    assert uid not in [c.uid for c in pa.hand]
    assert g.state.log[-2:] == [
        f"{pa.name} 调度了一张手牌（剩余 2 次）", f"{pa.name} 进行了调度"]
    assert g.state.log_vis[-2:] == [0, 1]
    g.apply({"op": "choose", "player": 0})                   # 提前结束 → 洗牌续块
    assert g.state.pending_choice is None
    assert len(pa.hand) == hand_before + 1        # 续块的 draw 1 已结算


def test_draw_to_pick_replaces_turn_draw(db, make_game):
    """明心型通常抽牌终止（全卡盘点(13)：回合开始触发型）——在场形态能力：己方回合
    开始时若牌库有牌则触发，牌手获得一次性"抽牌前终止通常抽牌"能力（draw_cancel_once）
    并检视牌库顶 3 张选 1 置入手牌（然后洗牌库）；牌库不足 3 张全检视；牌库没有牌
    不触发（通常抽牌照常、空库判负照旧）；一旦触发，执行时牌库已空也照常终止。"""
    cid = 10010170
    db.cards[cid] = F.card(
        cid, card_type="form", form_power=4, form_health=5, token=True,
        abilities=[F.block(
            F.Step(op="bump_ext", key="draw_cancel_once", value=1,
                   host="controller", target=F.T(kind="self")),
            F.Step(op="deck_top_pick", count=3, times=1),
            when="on_turn_start", condition={"player": "self", "deck_ge": 1})])
    g = make_game()
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, cid)
    hand_before = len(pa.hand)
    pass_turns(g, 2)                              # → A 第 2 回合开始：触发并挂起检视
    pend = g.state.pending_choice
    assert pend and pend["kind"] == "deck_top_pick" and len(pend["options"]) == 3
    g.apply({"op": "choose", "uid": pend["options"][0], "player": 0})
    assert g.state.pending_choice is None
    assert len(pa.hand) == hand_before + 1        # 通常抽牌已终止，仅检视入手 1 张
    # 牌库不足 3 张：全部检视（截断到 2）
    del pa.deck[2:]
    pass_turns(g, 2)
    pend = g.state.pending_choice
    assert len(pend["options"]) == 2
    g.apply({"op": "choose", "uid": pend["options"][0], "player": 0})
    # 牌库为空：不触发——通常抽牌照常，走空库判负
    pa.deck.clear()
    pass_turns(g, 2)
    assert g.state.winner == 1
    # 已授予终止能力后、抽牌点牌库已空：照常终止（不落入空库判定）——直接经
    # _turn_start_draw 验证一次性能力的消费语义（触发→执行间牌库被磨空的等价态）
    g2 = make_game()
    pa2 = g2.state.players[0]
    pa2.ext["draw_cancel_once"] = 1
    pa2.turn_count = 2                            # 越过先手首回合不抽的门槛
    pa2.deck.clear()
    g2._turn_start_draw(pa2, 0)
    assert g2.state.winner is None and not g2.state.pending_end
    assert "draw_cancel_once" not in pa2.ext      # 一次性：消费即移除


def test_termination_sources_terminate_multi_draw(db, make_game):
    """多张抽牌事件的终止语义（答复(4)）：三类终止源——明心一次性能力（盘点(13)，
    "抽牌前"终止通常抽牌）、deck_out_burn（觉醒·书翁型空库烧 10，盘点(16)）、
    空库判负——各自终止整个抽牌事件（剩余张数不再结算、整次不再发 on_draw）。"""
    # 终止源① 明心一次性能力：回合开始抽 X>1 张时"抽牌前"终止——无论剩余多少张
    # 没抽都只触发一次、只检视选 1 张
    cid = 10010171
    db.cards[cid] = F.card(
        cid, card_type="form", form_power=4, form_health=5, token=True,
        abilities=[F.block(
            F.Step(op="bump_ext", key="draw_cancel_once", value=1,
                   host="controller", target=F.T(kind="self")),
            F.Step(op="deck_top_pick", count=3, times=1),
            when="on_turn_start", condition={"player": "self", "deck_ge": 1})])
    g = make_game(config=GameConfig(draw_per_turn=2, auto_skip_upgrade=True))
    pa = g.state.players[0]
    pa.orb = 9
    play(g, 0, cid)
    g.history.clear()
    hand_before = len(pa.hand)
    g.apply({"op": "end_turn"})                  # B 回合正常抽 2
    after_enemy_turn = len(g.history)
    g.apply({"op": "end_turn"})                  # A 第 2 回合开始明心终止并挂起检视
    pend = g.state.pending_choice
    assert pend and pend["kind"] == "deck_top_pick" and len(pend["options"]) == 3
    assert "on_draw" not in g.history[after_enemy_turn:]  # 交互作答前通常抽牌尚未开始
    assert g.history.count("on_draw") == 1         # 仅 B 回合的整次一张
    g.apply({"op": "choose", "uid": pend["options"][0], "player": 0})
    assert g.state.pending_choice is None
    assert len(pa.hand) == hand_before + 1         # 只选 1 张入手（不是 2 张）

    # 终止源② deck_out_burn：多张抽牌遇到空库时烧 10 并终止——只烧一次、
    # 剩余张数不再各烧；已绑定牌照常入手
    awaken_cid = 10010172
    db.cards[awaken_cid] = F.card(awaken_cid, subtype="awaken",
                                  tags=["deck_out_burn"], token=True)
    g = make_game()
    pa, pb = g.state.players
    pb.shield = 0
    pa.ext["deck_out_burn"] = 0                   # 牌手级永久能力（盘点(16)）直接置位
    del pa.deck[1:]                               # 牌库只剩 1 张
    bound = pa.deck[0]
    g.history.clear()
    g.draw_cards(0, 3)                            # 第 1 层绑定 1 张；第 2 层空库 → 烧 10 终止
    assert g.history.count("on_before_draw") == 2
    assert pb.health == 20                        # 只烧一次（剩余 2 张不再各烧）
    assert g.state.winner is None and not g.state.pending_end
    assert bound in pa.hand and not pa.deck       # 已绑定牌单元完成时内联入手；牌库空
    assert "on_draw" not in g.history             # 被终止：整次 on_draw 不再发

    # 终止源③ 空库判负（无 deck_out_burn）：判负并终止整个抽牌事件链
    # （递归回卷）；已挂起的移动随 pending_end 丢弃（对局已结束，悬置离库牌
    # 不归位——端态报备）
    g = make_game()
    pa = g.state.players[0]
    del pa.deck[1:]                               # 牌库只剩 1 张
    g.history.clear()
    g.draw_cards(0, 3)                            # 第 2 层空库 → 判负终止
    assert "on_draw" not in g.history
    g._drain_queue()                              # pending_end → winner 落定
    assert g.state.winner == 1


# ==================== 抽牌事件管线 / 牌移动事件 ====================


def test_draw_pipeline_per_card_events(make_game):
    """多抽采用尾递归：每张的移动与抽到触发结算完后，才递归抽取下一张；
    未被终止时最后发整次一张 on_draw。"""
    g = make_game()
    g.history.clear()
    g.draw_cards(0, 2)
    per_card = ["on_card_enter_hand", "on_card_move", "on_card_moved"]
    assert g.history == (["on_before_draw"] + per_card
                         + ["on_before_draw"] + per_card + ["on_draw"])


def test_multi_draw_tail_recursion_resumes_after_choice(db, make_game):
    """首张抽到触发产生交互时，后续牌留在牌库；作答后按原顺序续抽并结算灵咒。"""
    db.invocations["占卜"] = InvocationDef(
        name="占卜", draw_trigger=F.block(F.Step(op="divine", count=1, side="self")))
    db.invocations["后"] = InvocationDef(
        name="后", draw_trigger=F.block(F.dmg(2, F.T(kind="all", pool="enemy_player"))))
    g = make_game()
    a, b = g.state.players
    b.shield = 0
    top, second = a.deck[0], a.deck[1]
    g.attach_invocation("占卜", player=0, card=top)
    g.attach_invocation("后", player=0, card=second)
    g._drain_queue()
    g.history.clear()

    g.draw_cards(0, 2)

    assert top in a.hand and second in a.deck
    assert b.health == 30
    assert g.state.pending_choice["kind"] == "divine"
    assert "on_draw" not in g.history
    g.apply({"op": "choose", "player": 0,
             "uid": g.state.pending_choice["options"][0], "zone": "top"})
    assert second in a.hand and top.hand_seq < second.hand_seq
    assert b.health == 28
    assert g.history.count("on_draw") == 1


def test_before_draw_count_is_remaining(db, make_game):
    """on_before_draw 的 count = 剩余抽取数（"抽X张"= 抽牌前插入结算"抽X-1张"的递归语义）。"""
    db.shikigami[100101].abilities = [
        F.block(F.dmg(1, F.T(kind="all", pool="enemy_player")),
                when="on_before_draw", condition={"count": 2}),
        F.block(F.dmg(2, F.T(kind="all", pool="enemy_player")),
                when="on_before_draw", condition={"count": 1}),
    ]
    g = make_game()
    b = g.state.players[1]
    b.shield = 0
    g.draw_cards(0, 2)
    g._drain_queue()  # on_before_draw 为即时时机——其实 emit 内已结算；drain 兜底
    assert b.health == 30 - 1 - 2          # 第 1 张 count=2、第 2 张 count=1


def test_card_move_log_visibility_and_shuffle_wording(db, make_game):
    """移动日志：所属方见卡名，对方仅公开实例见卡名；置库与洗库文案分流。"""
    g = make_game()
    a, _ = g.state.players
    card = a.deck[0]
    name = g.db.cards[card.id].name
    before = len(g.state.log)
    g.move_card(a, card, "hand", from_zone="deck", reason="draw")
    assert g.state.log[before:] == [f"{a.name} 抽到了【{name}】", f"{a.name} 抽了一张牌"]
    assert g.state.log_vis[before:] == [0, 1]

    g = make_game()
    a, _ = g.state.players
    card = a.deck[0]
    card.mods["revealed"] = True
    name = g.db.cards[card.id].name
    before = len(g.state.log)
    g.move_card(a, card, "hand", from_zone="deck", reason="draw")
    assert g.state.log[before:] == [f"{a.name} 抽到了【{name}】"]
    assert g.state.log_vis[before:] == [None]

    g = make_game()
    a, _ = g.state.players
    card = a.hand[0]
    name = g.db.cards[card.id].name
    before = len(g.state.log)
    g.move_card(a, card, "deck")
    assert g.state.log[before:] == [
        f"{a.name} 将【{name}】置入牌库", f"{a.name} 将一张牌置入牌库"]
    assert g.state.log_vis[before:] == [0, 1]

    card = a.hand[0]
    name = g.db.cards[card.id].name
    before = len(g.state.log)
    g.move_card(a, card, "deck", shuffle=True)
    assert g.state.log[before:] == [
        f"{a.name} 将【{name}】洗入牌库", f"{a.name} 将一张牌洗入牌库"]
    assert g.state.log_vis[before:] == [0, 1]

    generated = a.hand[0].model_copy(update={"uid": 9001})
    name = g.db.cards[generated.id].name
    before = len(g.state.log)
    g.move_card(a, generated, "hand", reason="generate", public=True)
    assert g.state.log[before:] == [f"{a.name} 将【{name}】置入手牌"]
    assert g.state.log_vis[before:] == [None]


def test_random_search_log_does_not_reveal_unique_candidate(db, make_game):
    """随机定向检索即使仅一个候选，也只给所属方显示卡名且无重复旧日志。"""
    cid = 10010157
    db.cards[cid] = F.card(cid, steps=[F.Step(op="search_deck", shikigami=100101)])
    g = make_game()
    a, _ = g.state.players
    a.orb = 3
    card = give(g, 0, cid)
    before = len(g.state.log)
    g.apply({"op": "play_card", "uid": card.uid})
    name = g.db.cards[a.hand[-1].id].name

    move_lines = [line for line in g.state.log[before:] if "置入手牌" in line]
    assert move_lines == [
        f"{a.name} 将【{name}】置入手牌", f"{a.name} 将一张牌置入手牌"]
    move_vis = [vis for line, vis in zip(g.state.log[before:], g.state.log_vis[before:])
                if "置入手牌" in line]
    assert move_vis == [0, 1]
    assert not any("检索了【" in line for line in g.state.log[before:])


def test_mulligan_move_logs_use_same_visibility(db, make_game):
    """调度换牌也按移动双方口径记录，通用调度行不重复泄露实例。"""
    g = make_game(mulligan=True)
    a, _ = g.state.players
    old = a.hand[0]
    old_name = g.db.cards[old.id].name
    before = len(g.state.log)
    g.apply({"op": "mulligan", "player": 0, "uid": old.uid})
    new = next(card for card in a.hand if card.hand_seq == old.hand_seq)
    new_name = g.db.cards[new.id].name

    assert g.state.log[before:before + 4] == [
        f"{a.name} 将【{old_name}】置入牌库",
        f"{a.name} 将一张牌置入牌库",
        f"{a.name} 将【{new_name}】置入手牌",
        f"{a.name} 将一张牌置入手牌",
    ]
    assert g.state.log_vis[before:before + 4] == [0, 1, 0, 1]
    assert g.state.log[before + 4:] == [
        f"{a.name} 调度了一张手牌（剩余 2 次）", f"{a.name} 进行了调度"]


def test_hand_cap_log_merges_burn_without_public_leak(db, make_game):
    """爆牌合并为一次上限入墓记录，匿名方不读取牌名。"""
    g = make_game()
    a, _ = g.state.players
    while len(a.hand) < 12:
        F.give(g, 0, 10010101)
    card = a.deck[0]
    name = g.db.cards[card.id].name
    before = len(g.state.log)
    g.move_card(a, card, "hand", from_zone="deck", reason="draw")

    assert g.state.log[before:] == [
        f"{a.name} 的手牌已达上限（12），【{name}】置入墓地（爆牌）",
        f"{a.name} 的手牌已达上限（12），一张牌置入墓地（爆牌）",
    ]
    assert g.state.log_vis[before:] == [0, 1]


def test_graveyard_move_logs_distinguish_lifecycle_and_effects(db, make_game):
    """用牌及形态/幻境离场不重复记录入墓，效果弃牌仍按双方口径记录。"""
    from core.model import FieldState

    g = make_game()
    a = g.state.players[0]
    before = len(g.state.log)
    play(g, 0, 10010101)
    assert not any("置入墓地" in line for line in g.state.log[before:])

    form_id = 10010190
    db.cards[form_id] = F.card(form_id, card_type="form")
    form = give(g, 0, form_id)
    g._remove_from_zone(a, form)
    g._attach_form(a, 0, form, db.cards[form_id])
    before = len(g.state.log)
    g._destroy_form(a, 0, "测试")
    assert not any("置入墓地" in line for line in g.state.log[before:])

    field_id = 10010191
    db.cards[field_id] = F.card(field_id, card_type="field", intensity=3)
    field_card = give(g, 0, field_id)
    g._remove_from_zone(a, field_card)
    field = FieldState(card=field_card, intensity=3)
    a.fields.append(field)
    before = len(g.state.log)
    g._destroy_field(0, field, None, "测试")
    assert not any("置入墓地" in line for line in g.state.log[before:])

    db.cards[10010101] = F.card(
        10010101, steps=[F.Step(op="discard", shikigami="all", count=1)])
    a.orb = 3
    before = len(g.state.log)
    play(g, 0, 10010101)
    move_lines = [line for line in g.state.log[before:] if "置入墓地" in line]
    assert len(move_lines) == 2
    assert "【" in move_lines[0] and "一张牌" in move_lines[1]


def test_usage_options_reject_empty_target_pool(db, make_game):
    """使用预检与正式出牌一致：没有合法目标时不可用，出现目标后恢复。"""
    g = make_game()
    db.cards[10011905] = F.card(
        10011905, token=True, target=F.T(kind="choose", pool="friendly_defeated"))
    card = F.give(g, 0, 10011905)
    option = g.usage_options(0, card)[0]
    assert not option["ok"]
    assert option["reason"] == "没有合法目标"

    F.set_level(g, 0, 1, 1)
    g.deal_to_shikigami(Ref(player=0, shikigami=1), 99, None)
    g._drain_queue()
    assert g.usage_options(0, card)[0]["ok"]


def test_card_move_event_payload(db, make_game):
    """牌移动事件载荷贯通：抽牌 = deck→hand/reason="draw"（条件匹配触发）；
    用牌入墓地 reason=None（不匹配，不触发）。"""
    db.shikigami[100101].ability = F.block(
        F.dmg(1, F.T(kind="all", pool="enemy_player")),
        when="on_card_moved",
        condition={"from_zone": "deck", "to_zone": "hand", "reason": "draw"})
    g = make_game()
    b = g.state.players[1]
    b.shield = 0
    play(g, 0, 10010101)                   # 用牌：hand→graveyard（reason=None）→ 不触发
    assert b.health == 30
    g.draw_cards(0, 1)
    assert b.health == 29                  # 抽牌事件单元完成时移动+其监听均已结算
    g._drain_queue()                       # 兜底（无残余）
    assert b.health == 29


# ==================== 灵咒框架 ====================


def test_invocation_draw_trigger_on_draw(db, make_game):
    """卡牌灵咒"抽到触发"：触发位于牌移动事件内部的延时时机——抽牌事件完成时
    移动结算、灵咒移除并触发（控制者=来源所属牌手），抽牌调用返回前均已内联完成。"""
    db.invocations["引魂"] = InvocationDef(
        name="引魂",
        draw_trigger=F.block(F.dmg(2, F.T(kind="all", pool="enemy_player"))))
    g = make_game()
    a, b = g.state.players
    b.shield = 0
    card = a.deck[0]
    g.attach_invocation("引魂", player=0, card=card)
    g._drain_queue()                         # 结附事件（无监听）排空
    assert [e["name"] for e in card.invocations] == ["引魂"]
    g.draw_cards(0, 1)
    assert card in a.hand and card.invocations == []
    assert b.health == 28


def test_invocation_removed_silently_on_non_draw_to_hand(db, make_game):
    """卡牌灵咒：检索等非抽牌入手静默移除（不触发"抽到触发"块）。"""
    db.invocations["引魂"] = InvocationDef(
        name="引魂",
        draw_trigger=F.block(F.dmg(2, F.T(kind="all", pool="enemy_player"))))
    g = make_game()
    a, b = g.state.players
    b.shield = 0
    card = a.deck[0]
    g.attach_invocation("引魂", player=0, card=card)
    g.move_card(a, card, "hand", reason="search")   # 检索入手
    assert card.invocations == []
    g._drain_queue()
    assert b.health == 30                  # 未触发


def test_invocation_draw_trigger_on_hand_cap_burst(db, make_game):
    """卡牌灵咒：爆牌仍触发并移除——先发 deck→hand（reason="draw"）移动事件，
    上限检查在"牌移动后"时机之后，再经 hand_cap 递归转墓地。"""
    db.invocations["引魂"] = InvocationDef(
        name="引魂",
        draw_trigger=F.block(F.dmg(2, F.T(kind="all", pool="enemy_player"))))
    g = make_game()
    a, b = g.state.players
    b.shield = 0
    card = a.deck[0]
    g.attach_invocation("引魂", player=0, card=card)
    g._drain_queue()
    while len(a.hand) < 12:                # 填满至手牌上限（hand_cap=12）
        give(g, 0, 10010201)
    g.draw_cards(0, 1)                     # 单元完成时：先触发并移除，再爆牌转墓地
    g._drain_queue()                       # 兜底（无残余）
    assert card in a.graveyard             # 爆牌：转墓地
    assert card.invocations == []
    assert b.health == 28                  # 已触发


def test_end_turn_choice_pauses_turn_transition(db, make_game):
    """回合结束中的占卜作答前，不得提前切换行动方或执行下一回合。"""
    db.shikigami[100101].abilities = [F.block(
        F.Step(op="divine", count=1, side="self"), when="on_turn_end",
        condition={"player": "self"})]
    game = make_game()
    before = len(game.state.timeline)

    game.apply({"op": "end_turn"})

    assert game.state.active == 0
    assert game.state.pending_choice["kind"] == "divine"
    assert not any(entry.get("v") == "turn_start"
                   for entry in game.state.timeline[before:])
    game.apply({"op": "choose", "player": 0,
                "uid": game.state.pending_choice["options"][0], "zone": "top"})
    assert game.state.active == 1
    assert any(entry.get("v") == "turn_start" for entry in game.state.timeline)


def test_invocation_draw_trigger_order_multi_draw(db, make_game):
    """多张抽牌按牌库顶向下依次入手，各牌的移动与灵咒也保持该顺序。"""
    db.invocations["先"] = InvocationDef(
        name="先", draw_trigger=F.block(F.dmg(1, F.T(kind="all", pool="enemy_player"))))
    db.invocations["后"] = InvocationDef(
        name="后", draw_trigger=F.block(F.dmg(2, F.T(kind="all", pool="enemy_player"))))
    g = make_game()
    a, b = g.state.players
    b.shield = 0
    top, second = a.deck[0], a.deck[1]
    g.attach_invocation("先", player=0, card=top)      # 牌库顶（第 1 张）
    g.attach_invocation("后", player=0, card=second)   # 第 2 张
    g._drain_queue()                                   # 结附事件（无监听）排空
    g.draw_cards(0, 2)
    assert b.health == 27                              # 1（顶牌灵咒）+ 2（第 2 张灵咒）
    trig = [m for m in g.state.log if "触发（抽到）" in m]
    assert len(trig) == 2 and "【先】" in trig[0] and "【后】" in trig[1]
    assert top in a.hand and second in a.hand
    assert top.hand_seq < second.hand_seq
    assert top.invocations == [] and second.invocations == []


def test_invocation_shikigami_buff_ability_and_defeat(db, make_game):
    """式神灵咒：效果类增减益结附期间生效（类光环层——读取时求值，非临时修正）；
    能力类参与收集（进场序号=结附时刻）；气绝时全部移除。"""
    db.invocations["刀鸣"] = InvocationDef(
        name="刀鸣", power=1, health=2,
        abilities=[F.block(F.dmg(1, F.T(kind="all", pool="enemy_player")),
                          when="on_turn_end")])
    g = make_game()
    a, b = g.state.players
    b.shield = 0
    s = a.shikigami[0]
    base_pow, base_max = s.eff_power, s.max_health
    g.attach_invocation("刀鸣", player=0, target=Ref(player=0, shikigami=0))
    assert s.eff_power == base_pow + 1 and s.max_health == base_max + 2
    assert s.invocations[0]["ability_seq"] > 0
    g.apply({"op": "end_turn"})            # on_turn_end（即时时机）：灵咒能力触发
    assert b.health == 29
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    g._drain_queue()
    assert s.defeated
    assert s.invocations == []             # 气绝移除（光环层随之失效）
    assert s.temp_power == 0 and s.temp_health == 0  # 灵咒从未借 temp 通道承载


def test_invocation_unique_removes_same_source_only(db, make_game):
    """[唯一]：结附后移除双方全场同源同名灵咒（移除在结附之后；新结附自身保留；
    异源同名保留）；被移除者的光环层增减益随之失效（eff_power 实时合计）。"""
    db.invocations["庇护"] = InvocationDef(name="庇护", unique="unique", power=1)
    g = make_game()
    a, b = g.state.players
    g.attach_invocation("庇护", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("庇护", player=1, target=Ref(player=1, shikigami=0))  # 异源同名
    g.attach_invocation("庇护", player=0, target=Ref(player=0, shikigami=1))  # 同源新结附
    assert a.shikigami[0].invocations == []            # 同源旧者移除
    assert a.shikigami[0].eff_power == 3               # 光环层随之失效（3=基础）
    assert len(a.shikigami[1].invocations) == 1        # 新结附保留
    assert a.shikigami[1].eff_power == 2               # 100102 基础 1 + 光环 1
    assert len(b.shikigami[0].invocations) == 1        # 异源同名保留
    # 卡牌上的同源同名一并移除（全场 = 式神 + 手牌/牌库中的卡牌）
    c1, c2 = a.deck[0], a.deck[1]
    g.attach_invocation("庇护", player=0, card=c1)
    assert a.shikigami[1].invocations == []            # 式神上的同源同名被移除
    assert len(c1.invocations) == 1                    # 新结附保留
    g.attach_invocation("庇护", player=0, card=c2)
    assert c1.invocations == []                        # 卡牌上的同源旧者移除
    assert len(c2.invocations) == 1


def test_invocation_shikigami_unique_per_shikigami(db, make_game):
    """[式神唯一]：仅移除该式神上同源同名灵咒；其他式神上的同名保留。"""
    db.invocations["影"] = InvocationDef(name="影", unique="shikigami_unique", power=1)
    g = make_game()
    a = g.state.players[0]
    g.attach_invocation("影", player=0, target=Ref(player=0, shikigami=0))
    g.attach_invocation("影", player=0, target=Ref(player=0, shikigami=1))
    g.attach_invocation("影", player=0, target=Ref(player=0, shikigami=0))  # 再结附 shiki0
    assert len(a.shikigami[0].invocations) == 1        # 旧的被移除，新结附保留
    assert (a.shikigami[0].invocations[0]["ability_seq"]
            > a.shikigami[1].invocations[0]["ability_seq"])
    assert len(a.shikigami[1].invocations) == 1        # 其他式神同名保留
    assert a.shikigami[0].eff_power == 4 and a.shikigami[1].eff_power == 2


def test_attach_invocation_op_and_event(db, make_game):
    """attach_invocation op：式神结附走 targets、卡牌结附走 uid；结附后
    发 on_invocation_attached（延时时机）。"""
    db.invocations["契"] = InvocationDef(name="契", power=1)
    db.cards[10010151] = F.card(
        10010151, token=True,
        target=F.T(kind="choose", pool="friendly_shikigami"),
        steps=[F.Step(op="attach_invocation", name="契")])
    g = make_game()
    a = g.state.players[0]
    a.orb = 9
    play(g, 0, 10010151, target=Ref(player=0, shikigami=0))   # 式神结附（targets）
    assert [e["name"] for e in a.shikigami[0].invocations] == ["契"]
    assert a.shikigami[0].eff_power == 4
    assert "on_invocation_attached" in g.history
    # 卡牌结附（uid 路径；targets 忽略）
    host = give(g, 0, 10010201)
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[F.Step(op="attach_invocation", name="契", uid=host.uid)])
    play(g, 0, 10010152)
    assert [e["name"] for e in host.invocations] == ["契"]


# ---------- ext 集中登记表（规则评审②）与 replace 守卫（评审⑤） ----------

def test_ext_registry_consistency():
    """ext 登记表一致性：登记键的宿主与清除时机均为合法常量值。"""
    from core import registry
    timings = {registry.CLEAR_OWN_TURN_START, registry.CLEAR_ANY_TURN_START,
               registry.CLEAR_OWN_TURN_END, registry.CLEAR_ON_DEFEAT,
               registry.CLEAR_FORM_LEAVE, registry.CLEAR_CONSUME,
               registry.CLEAR_RECOMPUTE, registry.CLEAR_NEVER}
    assert registry.EXT_KEYS, "登记表不应为空"
    for key, (host, timing) in registry.EXT_KEYS.items():
        assert host in ("shikigami", "player"), key
        assert timing in timings, key
        if timing == registry.CLEAR_ON_DEFEAT:
            assert host == "shikigami", key  # 气绝清除仅式神宿主


def test_ext_registry_boundary_clearing(db, make_game):
    """登记表驱动的边界自动清除：半回合键任一回合开始清、己方回合键己方开始清、
    气绝键随气绝清、never 键跨边界保留；turn_power 钩子同步扣 temp_power。"""
    g = make_game()
    pa = g.state.players[0]
    s = pa.shikigami[0]
    s.ext["min_health_turn"] = 1         # any_turn_start（式神）
    s.ext["turn_power"] = 2              # own_turn_start + 钩子（扣 temp_power）
    s.temp_power = 2
    s.ext["damage_redirects"] = []       # 空挂账不影响伤害流向，专验气绝清除
    s.ext["max_power"] = 9               # never
    pa.ext["turn_marks"] = {"x": 1}      # any_turn_start（牌手）
    pa.ext["energy_free_turn"] = False   # any_turn_start + 钩子（重置 True）
    pass_turns(g, 1)                     # B 回合开始：任一一开始边界
    assert "min_health_turn" not in s.ext
    assert "turn_marks" not in pa.ext
    assert pa.ext["energy_free_turn"] is True          # 钩子重置而非删除
    assert s.ext["turn_power"] == 2                    # 己方开始才清
    pass_turns(g, 1)                     # 回到 A 回合开始
    assert "turn_power" not in s.ext and s.temp_power == 0   # 钩子同步扣减
    assert s.ext["max_power"] == 9                       # never 键保留
    g.deal_to_shikigami(Ref(player=0, shikigami=0), 99,
                        Ref(player=1, shikigami=0), kind="combat")
    g._drain_queue()
    assert "damage_redirects" not in s.ext             # 气绝清除


def test_replace_engine_guard(db, make_game):
    """replace 引擎守卫（loader 校验之外的兜底）：into 非 kind=replace 定义
    直接 ValueError。"""
    db.shikigami[10010199] = F.shiki(10010199, kind="transform")
    g = make_game()
    with pytest.raises(ValueError):
        g._replace_shikigami(g.state.players[0], 0, 10010199)


def test_invocation_stats_aura_survives_reset(db, make_game):
    """灵咒身材增减益为类光环层（维护者定案）：reset_stats（日出有曜类）清除
    临时修正后，灵咒增减益立即继续生效；灵咒移除时增减益随之消失（无双重扣减，
    生命上限降低钳当前生命、不触发事件）。"""
    db.invocations["刃"] = InvocationDef(name="刃", power=2, health=3)
    db.cards[10010153] = F.card(
        10010153, shikigami=100101, token=True,
        steps=[F.Step(op="reset_stats", target=F.T(kind="self"))])  # 日出有曜式 self 目标
    g = make_game()
    a = g.state.players[0]
    s = a.shikigami[0]
    assert (s.eff_power, s.max_health) == (3, 4)     # 基础 3/4
    g.attach_invocation("刃", player=0, target=Ref(player=0, shikigami=0))
    assert (s.eff_power, s.max_health) == (5, 7)     # 光环层 +2/+3
    assert s.temp_power == 0 and s.temp_health == 0  # 不经 temp 通道
    s.temp_power = 1                                 # 模拟其它来源的临时修正
    a.orb = 9
    play(g, 0, 10010153)                             # reset_stats（self=所属式神）
    assert s.temp_power == 0                         # 临时修正被清除
    assert (s.eff_power, s.max_health) == (5, 7)     # 灵咒增减益立即继续生效
    assert s.health == 7                             # reset_stats 置满（含灵咒上限）
    g._remove_invocation(s, s.invocations[0], reason="唯一")
    assert (s.eff_power, s.max_health) == (3, 4)     # 移除即失效，无双重扣减
    assert s.health == 4                             # 上限降低钳当前生命


def test_card_trigger_display_suppressed_when_holder_not_in_play(real_game):
    """结算明细显示过滤（维护者改进①）：卡牌触发器（CardDef.triggers 游离触发块）
    的持有式神不在场（0 级未在场/气绝）时，结算期间不产生日志/明细行（效果照常结算）；
    持有式神在场时照常记录。用例：姑获鸟'伞剑'（10010601）——队友出击时手牌得修饰。"""
    # 持有式神不在场：姑获鸟 1 号位 0 级（0 号位白狼开局自动 1 级并出击）
    g = real_game(team=[100101, 100106, 100104, 100113])
    F.battle_setup(g, {0: 1})
    assert not g.state.players[0].shikigami[1].in_play
    card = give(g, 0, 10010601)
    g.apply({"op": "assault", "index": 0})
    assert not [m for m in g.state.log if "卡牌光环生效" in m]
    assert not [m for m in g.state.settle_log if "卡牌光环生效" in m]
    assert not [e for e in g.state.timeline if "卡牌光环生效" in e.get("m", "")]
    # 效果本身照常结算（伞剑为光环授予：[瞬发]卡牌光环已挂到牌手级列表）
    assert any(a.get("card_id") == 10010601 for a in g.state.players[0].card_auras)

    # 持有式神在场：照常记录
    g2 = real_game(team=[100101, 100106, 100104, 100113])
    F.battle_setup(g2, {0: 1, 1: 1})
    give(g2, 0, 10010601)
    g2.apply({"op": "assault", "index": 0})
    assert [m for m in g2.state.log if "卡牌光环生效" in m]
