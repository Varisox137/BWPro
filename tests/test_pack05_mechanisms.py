"""吉运缘结真实数据的通用机制端到端回归。"""
import pytest

from client.gui.battle_scene import usage_target
from core.engine import IllegalAction
from core.model import Ref
from tests import factories as F


TEAM = [100501, 100502, 100503, 100101]


def _levels(game, *players, level=3):
    for pi in players:
        for shiki in game.state.players[pi].shikigami:
            shiki.level = level


def _enter_spirit(game, index=0):
    shiki = game.state.players[0].shikigami[index]
    shiki.health = 0
    game.check_defeated(Ref(player=0, shikigami=index))
    return game.state.players[0].shikigami[index]


def test_conditional_hunt_target_matches_runtime_state(real_game):
    normal = real_game(TEAM)
    _levels(normal, 0, 1)
    normal_enemy = normal.state.players[1]
    normal_enemy.combat_index = 0
    normal_enemy.shikigami[0].base_power = 0
    normal_enemy.shikigami[0].base_health = 20
    normal_enemy.shikigami[0].health = 20
    normal.state.players[0].orb = 3
    cdef = normal.db.cards[10050106]

    assert usage_target(normal, 0, cdef, None).kind == "none"
    assert normal.usage_options(0, F.give(normal, 0, cdef.id))[0]["ok"]
    normal_card = F.give(normal, 0, cdef.id)
    normal.apply({"op": "play_card", "uid": normal_card.uid})

    game = real_game(TEAM)
    _levels(game, 0, 1)
    game.state.players[1].combat_index = 0
    game.state.players[1].shikigami[0].base_power = 0
    game.state.players[1].shikigami[0].base_health = 20
    game.state.players[1].shikigami[0].health = 20
    _enter_spirit(game)
    game.state.players[0].orb = 3

    assert usage_target(game, 0, cdef, None).kind == "choose"
    assert usage_target(game, 0, cdef, None).pool == "enemy_shikigami"
    assert game.usage_options(0, F.give(game, 0, cdef.id))[0]["ok"]
    without_target = F.give(game, 0, cdef.id)
    with pytest.raises(IllegalAction, match="需要选择"):
        game.apply({"op": "play_card", "uid": without_target.uid})
    with_target = F.give(game, 0, cdef.id)
    game.apply({"op": "play_card", "uid": with_target.uid,
                "target": {"player": 1, "shikigami": 0}})
    assert with_target in game.state.players[0].graveyard


def test_battle_power_cleanup_does_not_touch_replacement(real_game):
    game = real_game(TEAM)
    _levels(game, 0, 1)
    player, enemy = game.state.players
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_power = 10
    defender.base_health = 20
    defender.health = 20
    player.orb = 3
    card = F.give(game, 0, 10050101)

    game.apply({"op": "play_card", "uid": card.uid})

    spirit = player.shikigami[0]
    assert spirit.id == 10050199
    assert spirit.temp_power == 0
    assert spirit.eff_power == 1  # 20210107：幽魂形态基础力量 1


def test_combat_reuse_requires_new_defeat_and_reapplies_card(real_game):
    game = real_game(TEAM)
    _levels(game, 0, 1)
    player, enemy = game.state.players
    enemy.combat_index = 0
    enemy.shield = 0
    defender = enemy.shikigami[0]
    defender.base_power = 10
    defender.base_health = 20
    defender.health = 20
    player.orb = 3
    card = F.give(game, 0, 10050104)
    old_health = enemy.health
    battles_before = game.history.count("on_before_battle_prep")
    plays_before = game.history.count("on_card_played")

    game.apply({"op": "play_card", "uid": card.uid})

    assert game.history.count("on_before_battle_prep") == battles_before + 2
    assert game.history.count("on_card_played") == plays_before + 2
    assert old_health - enemy.health == 2  # 20210107：不甘之怒两次各 1 力量
    assert player.shikigami[0].id == 10050199
    assert player.shikigami[0].eff_power == 1
    assert card in player.graveyard


def test_combat_reuse_does_not_trigger_when_already_defeated(real_game):
    game = real_game(TEAM)
    _levels(game, 0, 1)
    _enter_spirit(game)
    game.state.players[0].orb = 3
    card = F.give(game, 0, 10050104)
    before = game.history.count("on_before_battle_prep")

    game.apply({"op": "play_card", "uid": card.uid})

    assert game.history.count("on_before_battle_prep") == before + 1


def test_effect_revive_restores_defeat_origin(real_game):
    game = real_game(TEAM)
    _levels(game, 0)
    player = game.state.players[0]
    game._record_turn_start_defeated()
    game._record_turn_start_defeated()
    _enter_spirit(game)
    player.orb = 3
    card = F.give(game, 0, 10050307)

    game.apply({"op": "play_card", "uid": card.uid})

    restored = player.shikigami[0]
    assert restored.id == 100501
    assert not restored.defeated
    assert restored.health == restored.max_health
    assert restored.in_play


def test_no_revive_blocks_effect_revive_before_origin_restore(real_game):
    game = real_game(TEAM)
    _levels(game, 0)
    player = game.state.players[0]
    game._record_turn_start_defeated()
    game._record_turn_start_defeated()
    player.orb = 3
    awaken = F.give(game, 0, 10050108)
    game.apply({"op": "play_card", "uid": awaken.uid})
    assert player.shikigami[0].id == 10050199
    player.orb = 3
    card = F.give(game, 0, 10050307)

    game.apply({"op": "play_card", "uid": card.uid})

    spirit = player.shikigami[0]
    assert spirit.id == 10050199
    assert spirit.defeated
    assert spirit.health == 0


def test_spell_piercing_overflow_reaches_player(real_game):
    game = real_game(TEAM)
    _levels(game, 0, 1)
    player, enemy = game.state.players
    enemy.shield = 0
    victim = enemy.shikigami[0]
    victim.health = 1
    victim.shield = 0
    player.orb = 3
    old_health = enemy.health
    card = F.give(game, 0, 10050201)

    game.apply({"op": "play_card", "uid": card.uid,
                "target": {"player": 1, "shikigami": 0}})

    assert victim.defeated
    assert enemy.health == old_health - 1
    assert card in player.deck


def test_field_invocation_attachment_independent_of_source_survival(real_game):
    game = real_game(TEAM)
    _levels(game, 0)
    player = game.state.players[0]
    field_card = F.CardInstance(uid=game.state.next_uid, id=10050308)
    game.state.next_uid += 1
    game._summon_field(0, field_card, game.db.cards[10050308], Ref(player=0, shikigami=0))
    player.shikigami[2].health = 0
    game.check_defeated(Ref(player=0, shikigami=2))

    game.emit("on_turn_start", player=0)
    game._drain_queue()

    entries = [e for e in player.shikigami[2].invocations if e["name"] == "宵月"]
    assert len(entries) == 1
    entry_uid = entries[0]["uid"]
    player.deck[0].id = 10050301
    game.draw_cards(0, 1)
    assert [e["uid"] for e in player.shikigami[2].invocations] == [entry_uid]
