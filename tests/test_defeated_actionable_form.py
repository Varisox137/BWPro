"""气绝中可行动的变形实体通用规则。"""
from core.model import Ref
from db.schema import Step
from tests import factories


def _spirit_db(db):
    original = factories.shiki(100501, power=3, health=3, defeat_into=10050199)
    spirit = factories.shiki(
        10050199, name="测试幽魂", kind="transform", power=2, health=0,
        keywords=["direct"], defeated_actionable=True, cannot_block=True)
    db.shikigami[100501] = original
    db.shikigami[10050199] = spirit
    for n in range(1, 9):
        db.cards[10050100 + n] = factories.card(10050100 + n, shikigami=100501)
    return db


def _enter_spirit(game, player=0):
    p = game.state.players[player]
    p.shikigami[0].level = 1
    p.shikigami[0].health = 0
    game.check_defeated(Ref(player=player, shikigami=0))
    return p.shikigami[0]


def test_defeated_transform_preserves_countdown_and_allows_actions(db, make_game):
    _spirit_db(db)
    game = make_game(team=[100501, 100102, 100103, 100104])
    spirit = _enter_spirit(game)

    assert spirit.id == 10050199
    assert spirit.defeated
    assert spirit.revive_countdown == game.config.revive_countdown
    assert game.assault_error(0, 0) is None

    game.state.players[0].orb = 2
    game.state.players[0].assaults_left = 1
    old_health = game.state.players[1].health
    game.state.players[1].shield = 0
    game.apply({"op": "assault", "index": 0})
    assert game.state.players[1].health == old_health - 2

    card = factories.give(game, 0, 10050101)
    game.state.players[0].orb = 2
    game.apply({"op": "play_card", "uid": card.uid})
    assert card in game.state.players[0].graveyard


def test_defeated_transform_restores_original_at_zero(db, make_game):
    _spirit_db(db)
    game = make_game(team=[100501, 100102, 100103, 100104])
    game.state.players[0].shikigami[0].perm_power = 2
    _enter_spirit(game)

    for _ in range(game.config.revive_countdown):
        game._turn_start_revive(game.state.players[0], 0)

    restored = game.state.players[0].shikigami[0]
    assert restored.id == 100501
    assert not restored.defeated
    assert restored.health == restored.max_health
    assert restored.perm_power == 2


def test_no_revive_keeps_spirit_and_permanent_haste(db, make_game):
    _spirit_db(db)
    game = make_game(team=[100501, 100102, 100103, 100104])
    spirit = _enter_spirit(game)
    spirit.perm_keywords.extend(["no_revive", "permanent_haste"])

    for _ in range(game.config.revive_countdown + 2):
        game._turn_start_revive(game.state.players[0], 0)

    current = game.state.players[0].shikigami[0]
    assert current.id == 10050199
    assert current.defeated
    assert current.revive_countdown == 0
    game.state.players[0].orb = 0
    game.state.players[0].assaults_left = 1
    game.apply({"op": "assault", "index": 0})
    assert "permanent_haste" in current.perm_keywords


def test_cannot_block_entity_is_bypassed_by_untargeted_attack(db, make_game):
    _spirit_db(db)
    game = make_game(team=[100501, 100102, 100103, 100104])
    _enter_spirit(game, player=1)
    defender = game.state.players[1]
    defender.shield = 0
    defender.combat_index = 0
    attacker = game.state.players[0].shikigami[0]
    attacker.level = 1
    old_health = defender.health

    game._resolve_combat(Ref(player=0, shikigami=0), attacker, origin="assault")

    assert defender.health == old_health - attacker.eff_power


def test_spirit_defeat_does_not_run_defeat_flow_twice(db, make_game):
    _spirit_db(db)
    game = make_game(team=[100501, 100102, 100103, 100104])
    spirit = _enter_spirit(game)
    before = list(game.history)

    game.check_defeated(Ref(player=0, shikigami=0), reason="消灭")

    assert game.state.players[0].shikigami[0] is spirit
    assert game.history == before


def test_awaken_keywords_survive_defeat_transform(db, make_game):
    _spirit_db(db)
    awaken_id = 10050108
    db.cards[awaken_id] = factories.card(
        awaken_id, shikigami=100501, level=3, subtype="awaken",
        keywords=["no_revive", "permanent_haste"],
        steps=[Step(op="destroy", target=factories.T(kind="self"))])
    game = make_game(team=[100501, 100102, 100103, 100104])
    p = game.state.players[0]
    p.shikigami[0].level = 3
    p.orb = 3
    card = factories.give(game, 0, awaken_id)

    game.apply({"op": "play_card", "uid": card.uid})

    spirit = p.shikigami[0]
    assert spirit.id == 10050199
    assert "no_revive" in spirit.perm_keywords
    assert "permanent_haste" in spirit.perm_keywords
    for _ in range(game.config.revive_countdown + 1):
        game._turn_start_revive(p, 0)
    assert p.shikigami[0].id == 10050199


def test_spirit_permanent_power_stacks_without_leaking_to_original(db, make_game):
    _spirit_db(db)
    cid = 10050102
    db.cards[cid] = factories.card(
        cid, shikigami=100501,
        steps=[Step(op="destroy", target=factories.T(kind="self")),
               Step(op="buff_power", amount=1, perm=True, target=factories.T(kind="self"))])
    game = make_game(team=[100501, 100102, 100103, 100104])
    p = game.state.players[0]
    p.orb = 5

    for _ in range(2):
        card = factories.give(game, 0, cid)
        game.apply({"op": "play_card", "uid": card.uid})
        p.orb = 5

    spirit = p.shikigami[0]
    assert spirit.id == 10050199
    assert spirit.perm_power == 2
    assert spirit.eff_power == 4
    for _ in range(game.config.revive_countdown):
        game._turn_start_revive(p, 0)
    assert p.shikigami[0].id == 100501
    assert p.shikigami[0].perm_power == 0


def test_ids_power_aura_applies_to_actionable_defeated_entity(db, make_game):
    _spirit_db(db)
    cid = 10050102
    db.cards[cid] = factories.card(
        cid, shikigami=100501,
        steps=[Step(op="destroy", target=factories.T(kind="self")),
               Step(op="stat_aura", kind="ids_power", ids=[10050199],
                    power=1, scope="game")])
    game = make_game(team=[100501, 100102, 100103, 100104])
    p = game.state.players[0]

    for expected in (3, 4):
        p.orb = 3
        card = factories.give(game, 0, cid)
        game.apply({"op": "play_card", "uid": card.uid})
        assert p.shikigami[0].id == 10050199
        assert p.shikigami[0].eff_power == expected

    for _ in range(game.config.revive_countdown):
        game._turn_start_revive(p, 0)
    assert p.shikigami[0].id == 100501
    assert p.shikigami[0].eff_power == 3
