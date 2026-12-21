"""牌库灵咒触发的不重复效果选择。"""
import pytest

from core.engine import IllegalAction
from db.schema import InvocationDef, Step, TargetSpec as T
from tests import factories


CURSE_CHOICES = [
    {"id": "health_cap", "label": "生命上限变为8",
     "steps": [{"op": "set_max_health", "amount": 8,
                "target": {"kind": "all", "pool": "self_player"}}]},
    {"id": "discard_half", "label": "丢弃一半手牌",
     "steps": [{"op": "discard_random", "count": {"hand_count_half": "controller"},
                "target": {"kind": "all", "pool": "self_player"}}]},
    {"id": "defeat_two", "label": "随机两个己方未气绝式神气绝",
     "steps": [{"op": "destroy",
                "target": {"kind": "all", "pool": "friendly_shikigami", "random": 2}}]},
    {"id": "lose", "label": "输掉本局游戏",
     "steps": [{"op": "win_game", "target": {"kind": "all", "pool": "enemy_player"}}]},
]


def _curse_db(db):
    db.invocations["测试诅咒"] = InvocationDef(
        name="测试诅咒", draw_trigger=factories.block(
            Step(op="choose_once_effect", ledger="curse_used",
                 chooser="event_player", own_turn_only=True, choices=CURSE_CHOICES)))


def _draw_curse(game, player=1):
    p = game.state.players[player]
    marked = p.deck[0]
    game.attach_invocation("测试诅咒", player=1 - player, card=marked)
    game.draw_cards(player, 1)
    return marked


def _choose(game, choice):
    pending = game.state.pending_choice
    game.apply({"op": "choose", "player": pending["player"], "choice": choice})


def test_once_effect_choice_is_made_by_drawer_only_in_own_turn(db, make_game):
    _curse_db(db)
    game = make_game()
    game.state.active = 1
    p = game.state.players[1]
    p.health = 20
    _draw_curse(game)

    pending = game.state.pending_choice
    assert pending["kind"] == "effect_pick"
    assert pending["player"] == 1
    assert pending["options"] == [x["id"] for x in CURSE_CHOICES]
    with pytest.raises(IllegalAction):
        game.apply({"op": "choose", "player": 0, "choice": "health_cap"})
    _choose(game, "health_cap")

    assert p.max_health == 8
    assert p.health == 8
    assert p.ext["curse_used"] == ["health_cap"]

    _draw_curse(game)
    assert "health_cap" not in game.state.pending_choice["options"]


def test_once_effect_discard_half_rounds_down(db, make_game):
    _curse_db(db)
    game = make_game()
    game.state.active = 1
    p = game.state.players[1]
    p.hand[:] = p.hand[:4]
    _draw_curse(game)
    assert len(p.hand) == 5

    _choose(game, "discard_half")

    assert len(p.hand) == 3
    assert p.ext["curse_used"] == ["discard_half"]


def test_once_effect_random_defeat_and_loss(db, make_game):
    _curse_db(db)
    game = make_game()
    game.state.active = 1
    p = game.state.players[1]
    for s in p.shikigami:
        s.level = 1

    _draw_curse(game)
    _choose(game, "defeat_two")
    assert sum(s.defeated for s in p.shikigami) == 2

    _draw_curse(game)
    _choose(game, "lose")
    assert game.state.pending_loser == 1


def test_once_effect_multiple_curses_in_one_draw_resolve_sequentially(db, make_game):
    _curse_db(db)
    game = make_game()
    game.state.active = 1
    player = game.state.players[1]
    for card in player.deck[:2]:
        game.attach_invocation("测试诅咒", player=0, card=card)

    game.draw_cards(1, 2)
    assert game.state.pending_choice["kind"] == "effect_pick"
    _choose(game, "health_cap")
    assert game.state.pending_choice is not None
    assert game.state.pending_choice["kind"] == "effect_pick"
    assert "health_cap" not in game.state.pending_choice["options"]
    _choose(game, "discard_half")

    assert game.state.pending_choice is None
    assert player.ext["curse_used"] == ["health_cap", "discard_half"]


def test_once_effect_skips_off_turn_and_when_all_used(db, make_game):
    _curse_db(db)
    game = make_game()
    p = game.state.players[1]

    _draw_curse(game)
    assert game.state.pending_choice is None

    game.state.active = 1
    p.ext["curse_used"] = [x["id"] for x in CURSE_CHOICES]
    _draw_curse(game)
    assert game.state.pending_choice is None
