"""吉运缘结：鬼使黑/鬼使白双向切换与关联卡牌。"""
import pytest

from core import actions, targets
from core.engine import IllegalAction
from core.model import CardInstance, ExecContext, Ref
from tests import factories as F

BLACK = 100509
WHITE = 10050999
GUIDE = 10050905
LEADER = 10050951
SOUL_HUNT = 10050952
SUPPORT = [100101, 100102, 100103]


def _energy_defeat(cost):
    return F.block(
        F.Step(op="switch_shikigami", target=F.T(kind="self"),
               into=WHITE, reason="energy_defeat", energy_cost=cost),
        when="on_before_defeat", timing="insert",
        condition={"victim_shikigami": BLACK})


@pytest.fixture
def switch_db():
    db = F.base_db()
    db.shikigami[BLACK] = F.shiki(
        BLACK, name="鬼使黑", power=3, health=4,
        keywords=["charge"], ability=_energy_defeat(2))
    db.shikigami[WHITE] = F.shiki(
        WHITE, name="鬼使白", kind="transform", power=2, health=6,
        ability=F.block(
            F.Step(op="switch_shikigami", target=F.T(kind="self"),
                   into=BLACK, reason="countdown"), countdown=3))
    db.cards.update({
        10050901: F.card(10050901, shikigami=BLACK, card_type="combat",
                         steps=[F.Step(op="buff_power", amount=1, target=F.T(kind="self"))]),
        10050902: F.card(10050902, shikigami=BLACK, steps=[
            F.Step(op="switch_shikigami", target=F.T(kind="self"),
                   into=BLACK, reason="effect")]),
        10050903: F.card(10050903, shikigami=BLACK, card_type="form",
                         form_power=3, form_health=6),
        10050904: F.card(10050904, shikigami=BLACK),
        GUIDE: F.card(GUIDE, shikigami=BLACK, subtype="awaken", level=2,
                      abilities=[_energy_defeat(1)], steps=[
                          F.Step(op="transform_card", card_id=GUIDE,
                                 into=LEADER, game_wide=True)]),
        10050906: F.card(10050906, shikigami=BLACK, level=2, steps=[
            F.Step(op="switch_shikigami", target=F.T(kind="self"),
                   into=WHITE, reason="effect")]),
        10050907: F.card(
            10050907, shikigami=BLACK, card_type="combat", level=3,
            steps=[
                F.Step(op="buff_power", target=F.T(kind="self"),
                       amount={"card_use_game_count": {"card_id": 10050907}}),
                F.Step(op="gain_shield", target=F.T(kind="self"),
                       amount={"card_use_game_count": {"card_id": 10050907}}),
            ],
            temp_grants=[F.block(
                F.Step(op="reuse_card", count={"ext": "switch_back_count"}),
                when="on_after_assault")]),
        10050908: F.card(
            10050908, shikigami=BLACK, card_type="form", level=3,
            form_power=6, form_health=5,
            keywords=["fast", "lethal", "initiative"],
            steps=[F.Step(
                op="player_aura", when="on_turn_end", scope="form",
                steps=[
                    {"op": "switch_shikigami", "target": {"kind": "self"},
                     "into": WHITE, "reason": "effect"},
                    {"op": "gain_shield", "target": {"kind": "self"},
                     "amount": {"energy_of": "self"}},
                ])]),
        LEADER: F.card(
            LEADER, shikigami=BLACK, subtype="awaken", level=3, token=True,
            keywords=["fast"], abilities=[F.block(
                F.Step(op="switch_shikigami", target=F.T(kind="self"),
                       into=BLACK, reason="countdown"), countdown=1)]),
        SOUL_HUNT: F.card(SOUL_HUNT, shikigami=BLACK, level=3, token=True,
                          steps=[F.Step(op="damage", amount=1,
                                        target=F.T(kind="all", pool="projectile"))]),
    })
    return db


@pytest.fixture
def switch_game(switch_db):
    def _make():
        game = F.mk_game(switch_db, team=[BLACK, *SUPPORT])
        for player in game.state.players:
            for spirit in player.shikigami:
                spirit.level = 3
            player.orb = 9
        game.state.players[1].shield = 0
        return game
    return _make


def _ctx(game):
    return ExecContext(controller=0, source=Ref(player=0, shikigami=0))


def _switch(game, into, reason):
    actions.ACTIONS["switch_shikigami"](
        game, _ctx(game), targets=[Ref(player=0, shikigami=0)],
        into=into, reason=reason)
    game._drain_queue()


def _give_form(game, cid=10050903):
    card = CardInstance(uid=game.state.next_uid, id=cid)
    game.state.next_uid += 1
    player = game.state.players[0]
    game._play_form_card(player, 0, card, game.db.cards[cid], 0, [])
    return card


def _play(game, cid):
    card = F.give(game, 0, cid)
    game.apply({"op": "play_card", "uid": card.uid})
    return card


def test_energy_defeat_switch_spends_energy_and_accounts_one_kill(switch_game):
    game = switch_game()
    player, enemy = game.state.players
    black = player.shikigami[0]
    black.energy = 2
    black.health = 0

    game.check_defeated(Ref(player=0, shikigami=0),
                        source=Ref(player=1, shikigami=0))
    game._drain_queue()

    white = player.shikigami[0]
    assert white.id == WHITE and white.in_play
    assert white.energy == 0
    assert enemy.kill_total == 1
    assert game.history.count("on_shikigami_defeated") == 1
    assert player.ext.get("switch_back_count", 0) == 0


def test_energy_defeat_without_enough_energy_is_normal_defeat(switch_game):
    game = switch_game()
    player, enemy = game.state.players
    black = player.shikigami[0]
    black.energy = 1
    black.health = 0

    game.check_defeated(Ref(player=0, shikigami=0),
                        source=Ref(player=1, shikigami=0))
    game._drain_queue()

    assert player.shikigami[0] is black
    assert black.id == BLACK and black.defeated
    assert black.energy == 1
    assert enemy.kill_total == 1


def test_awakened_energy_defeat_switch_costs_one(switch_game):
    game = switch_game()
    black = game.state.players[0].shikigami[0]
    black.awakened = GUIDE
    F.set_level(game, 0, 0, 3)
    black.energy = 1
    black.health = 0

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    assert game.state.players[0].shikigami[0].id == WHITE
    assert game.state.players[0].shikigami[0].energy == 0


def test_white_defeat_restores_defeated_black_without_switch_back_count(switch_game):
    game = switch_game()
    player, enemy = game.state.players
    _give_form(game)
    _switch(game, WHITE, "effect")
    white = player.shikigami[0]
    white.health = 0

    game.check_defeated(Ref(player=0, shikigami=0),
                        source=Ref(player=1, shikigami=0))
    game._drain_queue()

    black = player.shikigami[0]
    assert black.id == BLACK and black.defeated
    assert black.revive_countdown == game.config.revive_countdown
    assert black.form is None
    assert enemy.kill_total == 1
    assert player.ext.get("switch_back_count", 0) == 0


def test_switch_snapshots_preserve_white_permanents_and_share_status(switch_game):
    game = switch_game()
    player = game.state.players[0]
    black = player.shikigami[0]
    _give_form(game)
    black.awakened = GUIDE
    black.temp_power = 2
    black.temp_health = 1
    black.perm_power = 1
    black.stuns.append({"kind": "normal", "turn": 1})
    black.invocations.append({"name": "测试灵咒", "player": 0, "source": None,
                              "health": 2})

    _switch(game, WHITE, "effect")
    white = player.shikigami[0]
    assert (white.base_power, white.base_health) == (2, 6)
    assert white.form is None
    assert (white.temp_power, white.temp_health, white.perm_power) == (0, 0, 0)
    assert white.stuns == black.stuns
    assert white.invocations == black.invocations
    assert (white.health, white.max_health) == (8, 8)  # 回满须计入保留灵咒的生命上限

    white.perm_power = 3
    white.temp_power = 5
    white.awakened = LEADER
    _switch(game, BLACK, "countdown")
    restored = player.shikigami[0]
    assert restored.form.id == 10050903
    assert restored.awakened == GUIDE
    assert (restored.temp_power, restored.temp_health, restored.perm_power) == (2, 1, 1)
    assert restored.stuns and restored.invocations[0]["name"] == "测试灵咒"
    assert player.ext["switch_back_count"] == 1

    _switch(game, WHITE, "effect")
    white_again = player.shikigami[0]
    assert white_again.awakened == LEADER
    assert white_again.perm_power == 3
    assert white_again.temp_power == 0
    assert white_again.countdown_initial == 1

    _switch(game, BLACK, "effect")
    effect_black = player.shikigami[0]
    assert effect_black.form is None
    assert (effect_black.temp_power, effect_black.perm_power) == (0, 1)
    assert effect_black.awakened == GUIDE
    assert player.ext["switch_back_count"] == 1


def test_white_allows_only_dedicated_original_cards(switch_game):
    game = switch_game()
    player = game.state.players[0]
    _switch(game, WHITE, "effect")

    forbidden = F.give(game, 0, 10050901)
    soul_hunt = F.give(game, 0, SOUL_HUNT)
    with pytest.raises(IllegalAction):
        game.apply({"op": "play_card", "uid": forbidden.uid})
    with pytest.raises(IllegalAction):
        game.apply({"op": "play_card", "uid": soul_hunt.uid})
    actions.ACTIONS["auto_use"](game, _ctx(game), targets=[], card_id=SOUL_HUNT)
    assert player.graveyard[-1].id == SOUL_HUNT

    _play(game, LEADER)
    assert player.shikigami[0].awakened == LEADER
    _play(game, 10050902)
    assert player.shikigami[0].id == BLACK

    game._transform_shikigami(player, 1, WHITE)
    ordinary = F.give(game, 0, 10010101)
    with pytest.raises(IllegalAction):
        game.apply({"op": "play_card", "uid": ordinary.uid})


def test_reuse_after_attack_scales_with_prior_uses_and_countdown_switches(switch_game):
    game = switch_game()
    player, enemy = game.state.players
    enemy.combat_index = None

    _play(game, 10050907)
    assert player.shikigami[0].shield == 0
    assert enemy.health == 27
    assert game.history.count("on_after_assault") == 1

    for _ in range(2):
        _switch(game, WHITE, "effect")
        _switch(game, BLACK, "countdown")
    _play(game, 10050907)

    assert game.history.count("on_after_assault") == 4
    assert player.shikigami[0].shield == 6
    assert player.ext["card_use_game"]["id:10050907"] == 4


def test_turn_end_switch_grants_current_energy_shield_even_as_white(switch_game):
    game = switch_game()
    player = game.state.players[0]
    player.shikigami[0].energy = 3
    _play(game, 10050908)

    game.emit("on_turn_end", player=0)
    game._drain_queue()
    white = player.shikigami[0]
    assert white.id == WHITE
    assert white.shield == 3

    white.energy = 2
    game.emit("on_turn_end", player=1)
    game._drain_queue()
    assert player.shikigami[0] is white
    assert white.shield == 5
    assert player.ext.get("switch_back_count", 0) == 0


def test_game_card_transform_covers_zones_and_future_generation(switch_game):
    game = switch_game()
    player = game.state.players[0]
    in_hand = F.give(game, 0, GUIDE)
    in_deck = player.deck[0]
    in_deck.id = GUIDE

    played = _play(game, GUIDE)

    assert played.id == LEADER
    assert in_hand.id == LEADER
    assert in_deck.id == LEADER
    assert player.ext["card_use_turn"]["id:10050905"] == 1
    assert "id:10050951" not in player.ext["card_use_turn"]

    actions.ACTIONS["generate"](
        game, _ctx(game), targets=[], card_id=GUIDE)
    generated = player.hand[-1]
    assert generated.id == LEADER

    actions.ACTIONS["auto_use"](game, _ctx(game), targets=[], card_id=GUIDE)
    assert player.ext["card_use_game"]["id:10050951"] == 1
    assert player.ext["card_use_game"]["id:10050905"] == 1



def test_countdown_switch_back_clears_dying_after_real_lethal_damage(switch_game):
    game = switch_game()
    player = game.state.players[0]
    black = player.shikigami[0]
    black.energy = 2
    ref = Ref(player=0, shikigami=0)

    game.deal_to_shikigami(ref, 99, Ref(player=1, shikigami=0))
    game._drain_queue()
    assert player.shikigami[0].id == WHITE

    _switch(game, BLACK, "countdown")
    restored = player.shikigami[0]
    assert restored.in_play and not restored.dying and not restored.defeated
    assert ref in targets.pool_refs(game, "enemy_shikigami", 1)

    game.deal_to_shikigami(ref, 1, Ref(player=1, shikigami=0))
    game._drain_queue()
    assert restored.health == restored.max_health - 1


def test_energy_switch_records_battle_defeat_and_clears_card_power(
        switch_game, monkeypatch):
    game = switch_game()
    player, enemy = game.state.players
    black = player.shikigami[0]
    black.energy = 2
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_power = 10
    defender.base_health = 20
    defender.health = 20
    ref = Ref(player=0, shikigami=0)
    battle_defeats = []
    account_kill = game._account_kill

    def observe_battle_defeat(source, victim, state):
        bid = game._battle_stack[-1]
        battle_defeats.append(list(game._battle_defeated.get(bid, [])))
        return account_kill(source, victim, state)

    monkeypatch.setattr(game, "_account_kill", observe_battle_defeat)
    _play(game, 10050901)

    white = player.shikigami[0]
    assert white.id == WHITE and white.in_play
    assert white.temp_power == 0
    assert battle_defeats == [[ref]]
    assert game.history.count("on_shikigami_defeated") == 1


def test_normal_transform_does_not_allow_white_dedicated_cards(switch_game):
    game = switch_game()
    player = game.state.players[0]
    game._transform_shikigami(player, 0, WHITE)
    assert player.shikigami[0].switch_origin is None

    for cid in (10050902, LEADER):
        card = F.give(game, 0, cid)
        with pytest.raises(IllegalAction):
            game.apply({"op": "play_card", "uid": card.uid})


def test_reuse_stops_when_attacker_dies_during_first_copy(switch_game):
    game = switch_game()
    player, enemy = game.state.players
    player.ext["switch_back_count"] = 2
    black = player.shikigami[0]
    black.shield = 5
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_power = 5
    defender.base_health = 20
    defender.health = 20

    _play(game, 10050907)

    assert black.defeated
    assert game.history.count("on_after_assault") == 2
