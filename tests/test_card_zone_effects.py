"""吉运缘结前置的通用卡牌区域与动态数值效果。"""
import pytest

from core.model import CardInstance, Ref
from db.schema import InvocationDef, Step, TargetSpec as T
from tests import factories


def test_return_to_deck_shuffles_and_accumulates_same_name_damage(db, make_game):
    cid = 10010154
    db.cards[cid] = factories.card(
        cid, target=factories.CHOOSE_ENEMY,
        steps=[Step(op="damage", amount=2, piercing=True),
               Step(op="return_to_deck", shuffle=True, mods={"damage_boost": 2})])
    game = make_game()
    p = game.state.players[0]
    victim = game.state.players[1].shikigami[0]
    victim.level = 1
    victim.health = 20
    victim.shield = 0
    p.orb = 5

    first = factories.give(game, 0, cid)
    game.apply({"op": "play_card", "uid": first.uid,
                "target": {"player": 1, "shikigami": 0}})
    assert victim.health == 18
    assert first in p.deck
    assert p.card_mods[cid]["damage_boost"] == 2

    second = factories.give(game, 0, cid)
    p.orb = 5
    game.apply({"op": "play_card", "uid": second.uid,
                "target": {"player": 1, "shikigami": 0}})
    assert victim.health == 14


def test_dynamic_values_count_defeated_and_source_level(db, make_game):
    game = make_game()
    p = game.state.players[0]
    for i in (1, 2):
        p.shikigami[i].level = 1
        p.shikigami[i].defeated = True
    source = p.shikigami[0]
    source.level = 3
    power_step = Step(op="buff_power", amount={"friendly_defeated_count": "controller"})
    damage_step = Step(op="damage", amount={"source_level": "self", "per": 2})

    assert game._step_amount(power_step, None, source, game=game, controller=0) == 2
    assert game._step_amount(damage_step, None, source, game=game, controller=0) == 6


def test_hand_to_deck_choice_places_original_on_top_and_skips_empty_hand(db, make_game):
    cid = 10010155
    db.cards[cid] = factories.card(cid, steps=[Step(op="hand_to_deck", position="top")])
    game = make_game()
    p = game.state.players[0]
    p.orb = 3
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})
    pending = game.state.pending_choice
    assert pending["kind"] == "hand_deck_pick"
    chosen = next(c for c in p.hand if c.uid == pending["options"][0])
    game.apply({"op": "choose", "player": 0, "uid": chosen.uid})
    assert p.deck[0] is chosen
    assert game.state.pending_choice is None

    p.hand.clear()
    other = factories.give(game, 0, cid)
    p.orb = 3
    game.apply({"op": "play_card", "uid": other.uid})
    assert game.state.pending_choice is None


def test_combat_card_leaves_hand_before_hand_to_deck(db, make_game):
    """战斗牌使用时先离手，只有自身时没有可置库候选。"""
    cid = 10010157
    db.cards[cid] = factories.card(
        cid, card_type="combat", steps=[Step(op="hand_to_deck", position="top")])
    game = make_game()
    player = game.state.players[0]
    player.hand.clear()
    player.orb = 3
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})
    assert game.state.pending_choice is None
    assert card in player.graveyard


def test_reveal_deck_top_emits_public_visual(db, make_game):
    cid = 10010156
    db.cards[cid] = factories.card(cid, steps=[Step(op="reveal_deck_top")])
    game = make_game()
    player = game.state.players[0]
    player.orb = 3
    top = player.deck[0]
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})

    events = [entry for entry in game.state.timeline if entry.get("v") == "reveal"]
    assert len(events) == 1
    assert events[0] == {"k": "v", "v": "reveal", "p": 0, "u": top.uid,
                         "c": top.id, "pub": True}
    assert top.mods["revealed"] is True


def test_destroy_deck_top_owner_requires_matching_living_shikigami(db, make_game):
    cid = 10010156
    db.cards[cid] = factories.card(cid, steps=[Step(op="destroy_deck_top_owner", side="enemy")])
    game = make_game()
    p = game.state.players[0]
    enemy = game.state.players[1]
    enemy.shikigami[0].level = 1
    top = enemy.deck[0]
    top.id = 10010101
    p.orb = 3
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})

    assert enemy.shikigami[0].defeated
    assert enemy.deck[0] is top
    events = [entry for entry in game.state.timeline if entry.get("v") == "reveal"]
    assert len(events) == 1
    assert events[0]["p"] == 1 and events[0]["u"] == top.uid
    assert events[0]["c"] == top.id and events[0]["pub"] is True


def test_zero_orb_invocation_fast_and_consume_on_play(db, make_game):
    db.invocations["测试瞬发灵咒"] = InvocationDef(
        name="测试瞬发灵咒", unique="unique",
        zero_orb_fast=True, consume_on_play=True)
    game = make_game()
    p = game.state.players[0]
    game.attach_invocation("测试瞬发灵咒", player=0,
                           target=Ref(player=0, shikigami=0))
    p.orb = 0
    p.fast_used = False
    card = factories.give(game, 0, 10010101)

    assert game._effective_cost(p, db.cards[card.id], card) == 0
    game.apply({"op": "play_card", "uid": card.uid})
    assert not p.shikigami[0].invocations

    second = factories.give(game, 0, 10010102)
    assert game._effective_cost(p, db.cards[second.id], second) == 1


def test_invocation_override_extends_fast_to_all_friendly_cards(db, make_game):
    db.invocations["测试瞬发灵咒"] = InvocationDef(
        name="测试瞬发灵咒", unique="unique",
        zero_orb_fast=True, consume_on_play=True)
    override_id = 10010157
    db.cards[override_id] = factories.card(
        override_id, shikigami=None,
        steps=[Step(op="override_invocation", name="测试瞬发灵咒",
                    zero_orb_fast_all=True)])
    game = make_game()
    p = game.state.players[0]
    p.shikigami[1].level = 1
    p.orb = 3
    game.attach_invocation("测试瞬发灵咒", player=0,
                           target=Ref(player=0, shikigami=0))
    setup = factories.give(game, 0, override_id)
    game.apply({"op": "play_card", "uid": setup.uid})
    assert p.shikigami[0].invocations  # 设置牌不属于灵咒扩展前的持有者以外卡牌，不应误移除

    p.orb = 0
    other = factories.give(game, 0, 10010201)
    assert game._effective_cost(p, db.cards[other.id], other) == 0
    game.apply({"op": "play_card", "uid": other.uid})
    assert not p.shikigami[0].invocations


@pytest.mark.parametrize("extend_to_all", [False, True], ids=["base", "override"])
def test_zero_orb_invocation_not_consumed_by_paid_play(db, make_game, extend_to_all):
    """原有鬼火支付费用后变 0，不追溯触发宵月；觉醒扩域也遵循同一时点。"""
    db.invocations["测试瞬发灵咒"] = InvocationDef(
        name="测试瞬发灵咒", unique="unique",
        zero_orb_fast=True, consume_on_play=True)
    game = make_game()
    p = game.state.players[0]
    game.attach_invocation("测试瞬发灵咒", player=0,
                           target=Ref(player=0, shikigami=0))
    if extend_to_all:
        override_id = 10010157
        db.cards[override_id] = factories.card(
            override_id, shikigami=None,
            steps=[Step(op="override_invocation", name="测试瞬发灵咒",
                        zero_orb_fast_all=True)])
        p.shikigami[1].level = 1
        p.orb = 3
        setup = factories.give(game, 0, override_id)
        game.apply({"op": "play_card", "uid": setup.uid})

    p.orb = 1
    card_id = 10010201 if extend_to_all else 10010101
    card = factories.give(game, 0, card_id)
    game.apply({"op": "play_card", "uid": card.uid})

    assert p.orb == 0
    assert [entry["name"] for entry in p.shikigami[0].invocations] == ["测试瞬发灵咒"]

    second = factories.give(game, 0, card_id)
    game.apply({"op": "play_card", "uid": second.uid})
    assert not p.shikigami[0].invocations


def test_field_clears_orb_only_after_actual_spend(db, make_game):
    field_id = 10010158
    db.cards[field_id] = factories.card(
        field_id, card_type="field", intensity=5, tags=["clear_orb_on_spend"])
    game = make_game()
    p = game.state.players[0]
    field_card = CardInstance(uid=game.state.next_uid, id=field_id)
    game.state.next_uid += 1
    game._summon_field(0, field_card, db.cards[field_id], Ref(player=0, shikigami=0))
    p.orb = 2
    card = factories.give(game, 0, 10010101)

    game.apply({"op": "play_card", "uid": card.uid})

    assert p.orb == 0
    other = game.state.players[1]
    assert other.orb == 0

    other.orb = 2
    game._pay_orb(other, 1, 1, "测试")
    assert other.orb == 0  # 任一方幻境也清空敌方的实际付费


def test_drawn_card_belongs_to_holder_triggers_attach_only_while_alive(db, make_game):
    db.invocations["测试宵月"] = InvocationDef(name="测试宵月", unique="unique")
    db.shikigami[100101].abilities = [factories.block(
        Step(op="attach_invocation", name="测试宵月", target=factories.T(kind="self")),
        when="on_card_moved",
        condition={"reason": "draw", "to_zone": "hand", "card_belongs_to": "self"})]
    game = make_game()
    p = game.state.players[0]
    top = p.deck[0]
    top.id = 10010101

    game.draw_cards(0, 1)
    assert len(p.shikigami[0].invocations) == 1

    p.shikigami[0].defeated = True
    top = p.deck[0]
    top.id = 10010102
    game.draw_cards(0, 1)
    assert len(p.shikigami[0].invocations) == 1


def test_detach_all_invocations_and_full_heal(db, make_game):
    for name in ("灵咒甲", "灵咒乙"):
        db.invocations[name] = InvocationDef(name=name)
    cid = 10010159
    db.cards[cid] = factories.card(
        cid, target=factories.T(kind="choose", pool="any_shikigami"),
        steps=[Step(op="detach_invocation", from_targets=True, all=True),
               Step(op="heal", full=True)])
    game = make_game()
    p = game.state.players[0]
    target = p.shikigami[0]
    target.health = 1
    for name in ("灵咒甲", "灵咒乙"):
        game.attach_invocation(name, player=0, target=Ref(player=0, shikigami=0))
    p.orb = 3
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid,
                "target": {"player": 0, "shikigami": 0}})

    assert not target.invocations
    assert target.health == target.max_health


def test_consume_orb_can_target_opponent_with_zero_floor(db, make_game):
    cid = 10010160
    db.cards[cid] = factories.card(cid, steps=[Step(op="consume_orb", amount=3, side="opponent")])
    game = make_game()
    p = game.state.players[0]
    enemy = game.state.players[1]
    p.orb = 3
    enemy.orb = 1
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})

    assert enemy.orb == 0


def test_add_mod_persistent_defaults_to_played_card(db, make_game):
    cid = 10010161
    db.cards[cid] = factories.card(cid, steps=[Step(op="add_mod", to="persistent",
                                                   key="damage_boost", amount=2)])
    game = make_game()
    p = game.state.players[0]
    p.orb = 3
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})

    assert p.card_mods[cid]["damage_boost"] == 2
""

def test_orb_change_condition_matches_exact_new_value(db, make_game):
    game = make_game()
    from core.targets import match_condition

    condition = {"player": "opponent", "new": 1}
    assert match_condition(game, condition, {"player": 1, "old": 2, "new": 1}, 0)
    assert not match_condition(game, condition, {"player": 1, "old": 1, "new": 0}, 0)
    assert not match_condition(game, condition, {"player": 0, "old": 2, "new": 1}, 0)
