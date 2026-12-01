"""气绝可行动实体与条件战斗牌、同实例复用。"""
from core.model import Ref
from db.schema import Step, TargetSpec as T
from tests import factories
from tests.test_defeated_actionable_form import _enter_spirit, _spirit_db


def test_conditional_combat_keywords_when_defeated(db, make_game):
    _spirit_db(db)
    cid = 10050104
    db.cards[cid] = factories.card(
        cid, shikigami=100501, card_type="combat", keywords=["direct"],
        target=T(kind="choose", pool="enemy_shikigami", battle=True),
        conditional_keywords=[{"keyword": "hunt", "if_defeated": True}],
        conditional_remove_keywords=[{"keyword": "direct", "if_defeated": True}])
    game = make_game(team=[100501, 100102, 100103, 100104])
    spirit = _enter_spirit(game)
    p = game.state.players[0]

    assert "hunt" in game._card_keywords(p, db.cards[cid])
    assert "direct" not in game._combat_card_keywords(p, db.cards[cid], spirit)
    assert "direct" in game._combat_card_keywords(p, db.cards[cid], p.shikigami[1])


def test_combat_card_reuses_same_instance_if_attacker_defeated(db, make_game):
    _spirit_db(db)
    cid = 10050104
    db.cards[cid] = factories.card(
        cid, shikigami=100501, card_type="combat",
        steps=[Step(op="reuse_card", on_defeat=True)])
    game = make_game(team=[100501, 100102, 100103, 100104])
    p, enemy = game.state.players
    defender = enemy.shikigami[0]
    enemy.combat_index = 0
    defender.level = 1
    defender.base_power = 10
    defender.base_health = 20
    defender.health = 20
    enemy.shield = 0
    p.orb = 3
    card = factories.give(game, 0, cid)
    before = game.history.count("on_before_battle_prep")

    game.apply({"op": "play_card", "uid": card.uid})

    assert game.history.count("on_before_battle_prep") == before + 2
    assert p.shikigami[0].id == 10050199
    assert card in p.graveyard


def test_conditional_keyword_removal_suppresses_inherent_direct(db, make_game):
    _spirit_db(db)
    cid = 10050103
    db.cards[cid] = factories.card(
        cid, shikigami=100501, card_type="combat",
        conditional_remove_keywords=[{"keyword": "direct", "if_defeated": True}])
    game = make_game(team=[100501, 100102, 100103, 100104])
    _enter_spirit(game)
    p, enemy = game.state.players
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.level = 1
    defender.base_health = defender.health = 20
    old_player_health = enemy.health
    p.orb = 3
    card = factories.give(game, 0, cid)

    game.apply({"op": "play_card", "uid": card.uid})

    assert defender.health == 18
    assert enemy.health == old_player_health
