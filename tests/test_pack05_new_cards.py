"""吉运缘结：铁鼠、河童、鬼童丸真实数据端到端验收。"""
import pytest

from core.engine import IllegalAction
from core.model import Ref
from tests import factories as F

TIESHU = 100504
HETONG = 100505
GUITONGWAN = 100506
COIN = 10050451
SUPPORT = [100101, 100106, 100102]


class StubRng:
    def __init__(self, rolls=()):
        self.rolls = list(rolls)

    def randint(self, a, b):
        return self.rolls.pop(0) if self.rolls else a

    def choice(self, seq):
        return seq[0]

    def shuffle(self, seq):
        pass


def _game(real_game, sid, seed=1):
    game = real_game([sid, *SUPPORT], seed=seed)
    for player in game.state.players:
        for spirit in player.shikigami:
            spirit.level = 3
    player, enemy = game.state.players
    player.orb = 9
    enemy.orb = 9
    enemy.shield = 0
    return game, player, enemy


def _play(game, cid, target=None):
    card = F.give(game, 0, cid)
    cmd = {"op": "play_card", "uid": card.uid}
    if target is not None:
        cmd["target"] = target
    game.apply(cmd)
    return card


def _set_top(game, cid, player_index=0, position=0):
    card = game.state.players[player_index].deck[position]
    card.id = cid
    return card


def _draw(game, cid):
    card = _set_top(game, cid)
    game.draw_cards(0, 1)
    game._drain_queue()
    return card


def _complete_divine(game, zone="top"):
    while game.state.pending_choice is not None:
        pending = game.state.pending_choice
        assert pending["kind"] == "divine"
        game.apply({"op": "choose", "player": pending["player"],
                    "uid": pending["options"][0], "zone": zone})


def _turn_start(game):
    game.emit("on_turn_start", player=0)
    game._drain_queue()


# ---------------------------------------------------------------------------
# 铁鼠


def test_upgrade_generates_real_coin(real_game):
    game, player, _ = _game(real_game, TIESHU)
    before = sum(c.id == COIN for c in player.hand)
    game.emit("on_upgrade", player=0, shikigami=0, target=Ref(player=0, shikigami=0))
    game._drain_queue()
    assert sum(c.id == COIN for c in player.hand) == before + 1


def test_opening_and_defeated_upgrade_generate_coin(real_game):
    """开局自动升级与气绝时 0 升 1 均触发铁鼠能力。"""
    game = real_game([TIESHU, *SUPPORT])
    player = game.current
    assert sum(c.id == COIN for c in player.hand) == 1

    shiki = player.shikigami[0]
    shiki.defeated = True
    shiki.level = 0
    game._register_shikigami_triggers(0, 0)
    player.upgrades = 1
    game.state.phase = "upgrade"
    game.apply({"op": "upgrade", "index": 0})
    assert sum(c.id == COIN for c in player.hand) == 2


def test_coin_fast_and_original_instance_return_on_success(real_game):
    game, player, _ = _game(real_game, TIESHU)
    game.rng = StubRng([4, 3])
    player.orb = 1
    coin = F.give(game, 0, COIN)

    game.apply({"op": "play_card", "uid": coin.uid})

    assert player.orb == 1
    assert player.fast_used
    assert coin in player.hand
    assert coin not in player.graveyard

    game.apply({"op": "play_card", "uid": coin.uid})
    assert player.orb == 0
    assert coin in player.graveyard


def test_combat_damage_to_player_generates_coin(real_game):
    game, player, enemy = _game(real_game, TIESHU)
    enemy.combat_index = None
    before = sum(c.id == COIN for c in player.hand)

    _play(game, 10050401)

    assert enemy.health == 26
    assert sum(c.id == COIN for c in player.hand) == before + 1


def test_coin_form_direct_attacks_only_once_per_turn(real_game):
    game, player, enemy = _game(real_game, TIESHU)
    game.rng = StubRng([3, 3])
    _play(game, 10050402)
    battles = game.history.count("on_before_battle_prep")

    _play(game, COIN)
    _play(game, COIN)

    assert game.history.count("on_before_battle_prep") == battles + 1
    assert enemy.health == 27  # 20210107：生财有术形态力量 4→3


def test_coin_empowers_hand_combat_and_immunity(real_game):
    game, player, enemy = _game(real_game, TIESHU)
    game.rng = StubRng([3])
    combat = F.give(game, 0, 10050403)
    _play(game, COIN)
    defender = enemy.shikigami[0]
    defender.base_power = 10
    defender.base_health = 20
    defender.health = 20
    enemy.combat_index = 0
    attacker = player.shikigami[0]

    game.apply({"op": "play_card", "uid": combat.uid})

    assert defender.health == 16
    assert attacker.health == attacker.max_health


def test_damage_form_coin_response_immunizes_and_returns(real_game):
    game, player, enemy = _game(real_game, TIESHU)
    _play(game, 10050404)
    coin = F.give(game, 0, COIN)
    spirit = player.shikigami[0]
    F.pass_turns(game)
    player.fast_used = True
    player.orb = 1
    game.rng = StubRng([4])

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 5,
                           Ref(player=1, shikigami=0))
    game._drain_queue()

    assert spirit.health == spirit.max_health
    assert player.orb == 0
    assert coin in player.hand
    assert player.ext["card_use_turn"][f"id:{COIN}"] == 1


def test_coin_grants_hand_combat_lethal(real_game):
    game, player, enemy = _game(real_game, TIESHU)
    game.rng = StubRng([3])
    combat = F.give(game, 0, 10050405)
    _play(game, COIN)
    defender = enemy.shikigami[0]
    defender.base_health = 20
    defender.health = 20
    enemy.combat_index = 0

    game.apply({"op": "play_card", "uid": combat.uid})
    game._drain_queue()

    assert defender.defeated


def test_coin_form_gain_is_temporary_until_defeat(real_game):
    """钱多不压身未写“永久”，沿用获得身材至气绝清除的通用口径。"""
    game, player, _ = _game(real_game, TIESHU)
    game.rng = StubRng([3])
    _play(game, 10050406)
    spirit = player.shikigami[0]

    _play(game, COIN)
    game._drain_queue()

    assert (spirit.perm_power, spirit.perm_health) == (0, 0)
    assert (spirit.temp_power, spirit.temp_health) == (1, 1)
    spirit.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    assert (spirit.temp_power, spirit.temp_health) == (0, 0)


def test_windfall_uses_first_three_coins_and_projects_after_each(real_game):
    game, player, enemy = _game(real_game, TIESHU)
    game.rng = StubRng([4, 3, 4])
    enemy.combat_index = None
    coins = [F.give(game, 0, COIN) for _ in range(4)]

    _play(game, 10050407)

    assert enemy.health == 18
    # 开局升级所得硬币排最前；前三张为开局币、coins[0]、coins[1]。
    assert all(c in player.hand for c in (coins[1], coins[2], coins[3]))
    assert coins[0] in player.graveyard
    assert player.ext["card_use_turn"][f"id:{COIN}"] == 3


def test_awakened_first_coin_is_free_without_using_natural_fast(real_game):
    game, player, _ = _game(real_game, TIESHU)
    game.rng = StubRng([3])
    _play(game, 10050408)
    player.fast_used = True
    player.orb = 4
    coin = next(c for c in player.hand if c.id == COIN)

    assert game._effective_cost(player, game.db.cards[COIN], coin) == 0
    game.apply({"op": "play_card", "uid": coin.uid})

    assert player.orb == 4
    assert player.fast_used
    second = F.give(game, 0, COIN)
    assert game._effective_cost(player, game.db.cards[COIN], second) == 1


def test_awakened_coin_use_grants_turn_power_and_haste(real_game):
    game, player, _ = _game(real_game, TIESHU)
    game.rng = StubRng([3])
    _play(game, 10050408)
    coin = next(c for c in player.hand if c.id == COIN)
    spirit = player.shikigami[0]

    game.apply({"op": "play_card", "uid": coin.uid})
    game._drain_queue()

    assert spirit.temp_power == 1
    assert "haste" in spirit.one_shot_keywords


# ---------------------------------------------------------------------------
# 河童


def test_base_luck_success_divines_only_once_per_turn(real_game):
    game, player, enemy = _game(real_game, HETONG)
    game.rng = StubRng([4, 4])
    target = {"player": 1, "shikigami": 0}

    _play(game, 10050502, target)
    assert game.state.pending_choice["kind"] == "divine"
    assert len(game.state.pending_choice["options"]) == 1
    _complete_divine(game)
    _play(game, 10050502, target)

    assert game.state.pending_choice is None
    assert player.ext["turn_marks"]["hetong_divine"] is True


def test_divine_three_then_draw(real_game):
    game, player, _ = _game(real_game, HETONG)
    _play(game, 10050501)
    assert len(game.state.pending_choice["options"]) == 3
    hand_before = len(player.hand)

    _complete_divine(game, zone="bottom")

    assert len(player.hand) == hand_before + 1


@pytest.mark.parametrize("roll,expected_damage,expected_shield", [(4, 5, 0), (3, 0, -4)])
def test_water_bolt_fragile_then_luck_damage(real_game, roll, expected_damage, expected_shield):
    game, player, enemy = _game(real_game, HETONG)
    game.rng = StubRng([roll])
    target = enemy.shikigami[0]

    _play(game, 10050502, {"player": 1, "shikigami": 0})

    assert target.shield == expected_shield
    assert target.health == target.max_health - expected_damage
    if game.state.pending_choice is not None:
        _complete_divine(game)


def test_divine_form_dice_bonus_stacks_and_caps_at_six(real_game):
    game, player, enemy = _game(real_game, HETONG)
    _play(game, 10050503)
    _play(game, 10050501)
    _complete_divine(game)
    _play(game, 10050501)
    _complete_divine(game)
    assert player.ext["dice_bonus_turn"] == 2

    game.rng = StubRng([6])
    _play(game, 10050502, {"player": 1, "shikigami": 0})

    assert player.ext["dice_history"][-1] == 6
    assert player.ext["dice_bonus_turn"] == 2
    if game.state.pending_choice is not None:
        _complete_divine(game)


@pytest.mark.parametrize("mode", ["attack", "attacked"])
def test_summer_form_lifesteal_on_either_battle_side(real_game, mode):
    game, player, enemy = _game(real_game, HETONG)
    game.rng = StubRng([4])
    _play(game, 10050504)
    player.health = 20
    enemy.shikigami[0].base_health = 20
    enemy.shikigami[0].health = 20

    if mode == "attack":
        enemy.combat_index = 0
        game.apply({"op": "assault", "index": 0})
    else:
        player.combat_index = 0
        F.pass_turns(game)
        game.apply({"op": "assault", "index": 0})

    if game.state.pending_choice is not None:
        _complete_divine(game)
    assert player.health == 24


def test_awakened_luck_success_divines_and_draws(real_game):
    game, player, _ = _game(real_game, HETONG)
    game.rng = StubRng([4])
    _play(game, 10050505)
    _play(game, 10050502, {"player": 1, "shikigami": 0})
    assert game.state.pending_choice["kind"] == "divine"
    hand_before = len(player.hand)

    _complete_divine(game)

    assert len(player.hand) == hand_before + 1


def test_river_song_reveals_top_and_damages_all_by_level(real_game):
    game, player, enemy = _game(real_game, HETONG)
    top = _set_top(game, 10050407)

    _play(game, 10050506)

    assert player.deck[0] is top
    assert all(s.health == s.max_health - 3 for s in enemy.shikigami)
    assert any("展示" in line and "天降横财" in line for line in game.state.log)


def test_turbulence_failed_roll_retargets_including_original(real_game):
    game, player, enemy = _game(real_game, HETONG)
    _play(game, 10050507)
    game.rng = StubRng([1])
    enemy.combat_index = 0
    original = enemy.shikigami[0]
    original.base_health = 20
    original.health = 20

    game.apply({"op": "assault", "index": 0})

    assert original.health == 20 - player.shikigami[0].eff_power


@pytest.mark.parametrize("total,expected_stats,has_piercing", [
    (49, (8, 8), False),
    (50, (12, 12), False),
    (100, (16, 16), True),
])
def test_dice_total_thresholds_stack_form_enhancements(
        real_game, total, expected_stats, has_piercing):
    game, player, _ = _game(real_game, HETONG)
    player.ext["dice_history"] = [6] * (total // 6) + ([total % 6] if total % 6 else [])

    _play(game, 10050508)

    spirit = player.shikigami[0]
    assert (spirit.base_power, spirit.max_health) == expected_stats
    assert game._has_keyword(spirit, "unyielding")
    assert game._has_keyword(spirit, "piercing") == has_piercing


# ---------------------------------------------------------------------------
# 鬼童丸


def test_base_turn_start_moves_foreign_top_to_bottom(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    top = _set_top(game, 10010101)

    _turn_start(game)

    assert player.deck[-1] is top
    assert player.deck[0] is not top


def test_awakened_turn_start_has_both_deck_top_branches(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    _play(game, 10050604)
    own = _set_top(game, 10050602)
    spirit = player.shikigami[0]

    _turn_start(game)

    assert player.deck[0] is own
    assert spirit.perm_power == 1
    assert spirit.perm_health == 1

    foreign = _set_top(game, 10010101)
    _turn_start(game)
    assert player.deck[-1] is foreign
    assert spirit.perm_power == 1
    assert spirit.perm_health == 1


def test_first_draw_form_attacks_with_immunity_only_for_own_card(real_game):
    game, player, enemy = _game(real_game, GUITONGWAN)
    _play(game, 10050601)
    enemy.combat_index = 0
    enemy.shikigami[0].base_health = 20
    enemy.shikigami[0].health = 20
    battles = game.history.count("on_before_battle_prep")

    _draw(game, 10050602)

    spirit = player.shikigami[0]
    assert game.history.count("on_before_battle_prep") == battles + 1
    assert spirit.health == spirit.max_health

    other, _, _ = _game(real_game, GUITONGWAN, seed=2)
    _play(other, 10050601)
    battles = other.history.count("on_before_battle_prep")
    _draw(other, 10010101)
    _draw(other, 10050602)
    assert other.history.count("on_before_battle_prep") == battles


def test_drawn_combat_fast_allows_zero_orb_play(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    player.orb = 0
    card = _draw(game, 10050602)

    game.apply({"op": "play_card", "uid": card.uid})

    assert player.fast_used
    assert card in player.graveyard

    other, player, _ = _game(real_game, GUITONGWAN, seed=2)
    player.orb = 0
    player.fast_used = True
    card = F.give(other, 0, 10050602)
    assert other._effective_cost(player, other.db.cards[card.id], card) == 1
    with pytest.raises(IllegalAction, match="鬼火不足"):
        other.apply({"op": "play_card", "uid": card.uid})


def test_guide_returns_original_and_buffs_future_copies_globally(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    game.rng = StubRng()
    original = _play(game, 10050603)
    _play(game, 10050601)

    assert original in player.deck
    assert original not in player.graveyard
    assert player.card_mods[10050603]["form_power_delta"] == 2
    assert player.card_mods[10050603]["form_health_delta"] == 1

    _play(game, 10050603)
    spirit = player.shikigami[0]
    assert spirit.form is not original
    assert spirit.base_power == 5
    assert spirit.max_health == 7


def test_drawn_form_unyielding_prevents_lethal_damage(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    card = _draw(game, 10050605)
    game.apply({"op": "play_card", "uid": card.uid})
    spirit = player.shikigami[0]
    spirit.health = 2

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 9,
                           Ref(player=1, shikigami=0))
    game._drain_queue()

    assert not spirit.defeated
    assert spirit.health == 1
    assert "unyielding" not in spirit.one_shot_keywords


def test_drawn_hunt_combat_lethal_defeats_high_health_target(real_game):
    game, player, enemy = _game(real_game, GUITONGWAN)
    card = _draw(game, 10050606)
    defender = enemy.shikigami[0]
    defender.base_health = 20
    defender.health = 20

    game.apply({"op": "play_card", "uid": card.uid,
                "target": {"player": 1, "shikigami": 0}})
    game._drain_queue()

    assert defender.defeated


def test_shackle_player_damage_draws_and_extra_attacks_for_own_card(real_game):
    game, player, enemy = _game(real_game, GUITONGWAN)
    enemy.combat_index = None
    _set_top(game, 10050602)
    battles = game.history.count("on_before_battle_prep")

    _play(game, 10050607)

    assert game.history.count("on_before_battle_prep") == battles + 2
    assert any(c.id == 10050602 for c in player.hand)


def test_shackle_foreign_draw_does_not_extra_attack(real_game):
    game, player, enemy = _game(real_game, GUITONGWAN)
    enemy.combat_index = None
    _set_top(game, 10010101)
    battles = game.history.count("on_before_battle_prep")

    _play(game, 10050607)

    assert game.history.count("on_before_battle_prep") == battles + 1
    assert any(c.id == 10010101 for c in player.hand)


def test_moon_cloth_revives_and_reattaches_original_for_own_draw(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    original = _play(game, 10050608)
    _complete_divine(game)
    _set_top(game, 10050602)
    spirit = player.shikigami[0]
    spirit.health = 0

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    assert not spirit.defeated
    assert spirit.form is original
    assert original not in player.graveyard


def test_moon_cloth_revives_without_reattach_for_foreign_draw(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    original = _play(game, 10050608)
    _complete_divine(game)
    _set_top(game, 10010101)
    spirit = player.shikigami[0]
    spirit.health = 0

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    assert not spirit.defeated
    assert spirit.form is None
    assert original in player.graveyard
