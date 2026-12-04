"""占卜的顶/底排序、实际数量、来源方权限与事件。"""
import pytest

from core.engine import IllegalAction
from core.model import CardInstance, Ref
from db.schema import EffectBlock, Step, TargetSpec as T
from server.room import sanitize_state
from tests import factories


DIVINE_CARD = 10010151


def _divine_card(db, count=2, side="self", shikigami=100101):
    db.cards[DIVINE_CARD] = factories.card(
        DIVINE_CARD, shikigami=shikigami,
        steps=[Step(op="divine", count=count, side=side)])


def _answer_all(game, placements):
    for uid, zone in placements:
        game.apply({"op": "choose", "player": game.state.pending_choice["player"],
                    "uid": uid, "zone": zone})


def test_divine_orders_each_card_on_top_and_bottom(db, make_game):
    _divine_card(db, count=3)
    game = make_game()
    p = game.state.players[0]
    p.orb = 3
    original = list(p.deck)
    card = factories.give(game, 0, DIVINE_CARD)

    game.apply({"op": "play_card", "uid": card.uid})
    pending = game.state.pending_choice
    assert pending["kind"] == "divine"
    assert pending["player"] == 0
    assert pending["options"] == [c.uid for c in original[:3]]
    assert [x["card_id"] for x in pending["previews"]] == [c.id for c in original[:3]]

    _answer_all(game, [(original[0].uid, "top"), (original[1].uid, "bottom"),
                       (original[2].uid, "top")])
    assert game.state.pending_choice is None
    assert p.deck == [original[0], original[2], *original[3:], original[1]]


def test_divine_batch_placements_match_sequential_order(db, make_game):
    _divine_card(db, count=4)
    game = make_game()
    game.state.players[0].orb = 3
    original = list(game.state.players[0].deck)
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})

    game.apply({"op": "choose", "player": 0, "confirm": True, "placements": [
        {"uid": original[2].uid, "zone": "top"},
        {"uid": original[0].uid, "zone": "top"},
        {"uid": original[1].uid, "zone": "bottom"},
        {"uid": original[3].uid, "zone": "bottom"},
    ]})

    assert game.state.pending_choice is None
    assert game.state.players[0].deck == [
        original[2], original[0], *original[4:], original[1], original[3]]


def test_divine_mirror_does_not_move_cards(db, make_game):
    _divine_card(db, count=2)
    game = make_game()
    game.state.players[0].orb = 3
    original = list(game.state.players[0].deck)
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    placements = [{"uid": original[1].uid, "zone": "top"},
                  {"uid": original[0].uid, "zone": "bottom"}]

    game.apply({"op": "choose", "player": 0,
                "placements": placements, "confirm": False})

    assert game.state.players[0].deck == original
    assert game.state.pending_choice["placements"] == placements


def test_divine_batch_rejects_duplicate_without_mutating_deck(db, make_game):
    _divine_card(db, count=2)
    game = make_game()
    game.state.players[0].orb = 3
    original = list(game.state.players[0].deck)
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})

    with pytest.raises(IllegalAction, match="每张待选牌恰好出现一次"):
        game.apply({"op": "choose", "player": 0, "confirm": True, "placements": [
            {"uid": original[0].uid, "zone": "top"},
            {"uid": original[0].uid, "zone": "bottom"},
        ]})

    assert game.state.players[0].deck == original


def test_divine_enemy_deck_is_controlled_by_source_and_emits_actual_count(db, make_game):
    _divine_card(db, count=2, side="enemy")
    db.shikigami[100101].abilities = [EffectBlock(
        when="on_divine", condition={"source_side": "friendly"},
        steps=[Step(op="damage", amount={"event": "count"},
                    target=T(kind="all", pool="projectile"))])]
    game = make_game()
    source, target = game.state.players
    source.orb = 3
    target.shield = 0
    original = list(target.deck)
    old_health = target.health
    card = factories.give(game, 0, DIVINE_CARD)

    game.apply({"op": "play_card", "uid": card.uid})
    assert game.state.pending_choice["player"] == 0
    assert game.state.pending_choice["target_player"] == 1
    with pytest.raises(IllegalAction):
        game.apply({"op": "choose", "player": 1, "uid": original[0].uid, "zone": "top"})

    _answer_all(game, [(original[0].uid, "bottom"), (original[1].uid, "top")])
    assert target.deck == [original[1], *original[2:], original[0]]
    assert target.health == old_health - 2


def test_divine_bonus_only_applies_to_source_friendly_shikigami(db, make_game):
    _divine_card(db, count=2, side="enemy")
    game = make_game()
    source, target = game.state.players
    source.orb = 3
    target.deck[:] = target.deck[:3]
    original = list(target.deck)
    form = CardInstance(uid=game.state.next_uid, id=10010152)
    game.state.next_uid += 1
    db.cards[form.id] = factories.card(form.id, shikigami=100101, card_type="form",
                                       tags=["divine_bonus"], form_power=3, form_health=4)
    source.shikigami[0].form = form
    card = factories.give(game, 0, DIVINE_CARD)

    game.apply({"op": "play_card", "uid": card.uid})
    assert game.state.pending_choice["count"] == 3

    _answer_all(game, [(original[0].uid, "top"), (original[1].uid, "top"),
                       (original[2].uid, "top")])

    game.state.active = 1
    target.orb = 3
    enemy_card = factories.give(game, 1, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": enemy_card.uid})
    assert game.state.pending_choice["count"] == 2


def test_divine_pending_choice_sanitizes_target_deck_for_non_operator(db, make_game):
    _divine_card(db, count=2, side="enemy")
    game = make_game()
    game.state.players[0].orb = 3
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})

    from server.room import _online_pending_status

    game.state.players[1].deck[0].invocations.append({"name": "梦魇"})
    source_view = _online_pending_status(
        game, 0, sanitize_state(game.state.model_dump(mode="json"), 0))
    target_view = sanitize_state(game.state.model_dump(mode="json"), 1)

    assert source_view["pending_choice"]["previews"]
    assert source_view["pending_choice"]["previews"][0]["status"] == "nightmare"
    assert "mods" not in source_view["pending_choice"]["previews"][0]
    assert "previews" not in target_view["pending_choice"]
    assert target_view["pending_choice"]["options"] == [0, 0]
    assert all(c["id"] == 0 for c in source_view["players"][1]["zones"]["deck"])


def test_divine_bonus_requires_shikigami_source(db, make_game):
    db.cards[DIVINE_CARD] = factories.card(
        DIVINE_CARD, shikigami=None,
        steps=[Step(op="divine", count=2, side="self")])
    game = make_game()
    p = game.state.players[0]
    p.orb = 3
    p.deck[:] = p.deck[:3]
    form = CardInstance(uid=game.state.next_uid, id=10010152)
    game.state.next_uid += 1
    db.cards[form.id] = factories.card(form.id, shikigami=100101, card_type="form",
                                       tags=["divine_bonus"], form_power=3, form_health=4)
    p.shikigami[0].form = form
    card = factories.give(game, 0, DIVINE_CARD)

    game.apply({"op": "play_card", "uid": card.uid})

    assert game.state.pending_choice["count"] == 2
