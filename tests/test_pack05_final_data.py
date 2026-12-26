"""吉运缘结末批真实数据行为验收。"""
import pytest

from core import actions, targets
from core.engine import IllegalAction
from core.model import ExecContext, Ref
from tests import factories as F

BORE = 100507
BOND = 100508
BLACK = 100509
WHITE = 10050999
SUPPORT = [100591, 100592, 100593]
SELF = Ref(player=0, shikigami=0)
ENEMY = Ref(player=1, shikigami=0)


class NoShuffleRng:
    def randint(self, a, b):
        return a

    def shuffle(self, seq):
        pass

    def choice(self, seq):
        return seq[0]

    def randrange(self, n):
        return 0


def _install_support(gdb):
    for sid in SUPPORT:
        if sid not in gdb.shikigami:
            gdb.shikigami[sid] = F.shiki(sid, faction="无相")
            for n in range(1, 5):
                cid = sid * 100 + n
                gdb.cards[cid] = F.card(cid, shikigami=sid)


def _game(real_game, gdb, main):
    _install_support(gdb)
    team = [main, *SUPPORT] if isinstance(main, int) else main
    game = real_game(team)
    for player in game.state.players:
        for index, card in enumerate(player.deck):
            card.id = SUPPORT[index % len(SUPPORT)] * 100 + index % 4 + 1
    for player in game.state.players:
        player.orb = 9
        player.shield = 0
        for spirit in player.shikigami:
            spirit.level = 3
    return game, game.state.players[0], game.state.players[1]


def _play(game, cid, **extra):
    card = F.give(game, 0, cid)
    game.apply({"op": "play_card", "uid": card.uid, **extra})
    return card


def _complete_choices(game):
    while game.state.pending_choice is not None:
        pending = game.state.pending_choice
        if pending["kind"] == "divine":
            game.apply({"op": "choose", "player": pending["player"],
                        "uid": pending["options"][0], "zone": "top"})
        elif pending["kind"] == "hand_deck_pick":
            game.apply({"op": "choose", "player": pending["player"],
                        "uid": pending["options"][0]})
        else:
            raise AssertionError(f"未预期的选择: {pending}")


def _set_top(game, cid, index=0):
    card = game.state.players[0].deck[index]
    card.id = cid
    return card


def _attach_top(game, cid=10059101):
    card = _set_top(game, cid)
    game.attach_invocation("缘结", player=0, card=card)
    return card


def _draw(game):
    game.draw_cards(0, 1)
    game._drain_queue()


def _record_play_events(game):
    records = []
    original = game.emit

    def record(name, **payload):
        if name in ("on_before_card_play", "on_card_played"):
            records.append((name, payload))
        return original(name, **payload)

    game.emit = record
    return records


def _switch(game, into, reason="effect"):
    actions.ACTIONS["switch_shikigami"](
        game, ExecContext(controller=0, source=SELF),
        targets=[SELF], into=into, reason=reason)
    game._drain_queue()


def test_release_date_boundary(gdb):
    current = gdb.at_date(20210207)
    early = gdb.at_date(20201224)
    assert BLACK in current.shikigami and WHITE in current.shikigami
    assert all(BLACK * 100 + n in current.cards for n in range(1, 9))
    assert all(cid in current.cards for cid in (10050951, 10050952))
    assert BLACK not in early.shikigami and WHITE not in early.shikigami
    assert all(BLACK * 100 + n not in early.cards for n in range(1, 9))
    assert all(cid not in early.cards for cid in (10050951, 10050952))
    assert BORE in early.shikigami and BOND in early.shikigami
    assert all(sid * 100 + n in early.cards
               for sid in (BORE, BOND) for n in range(1, 9))


def test_first_player_damage_divines_once_per_turn(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    game.deal_to_player(1, 1, SELF)
    game._drain_queue()
    assert game.state.pending_choice["kind"] == "divine"
    assert len(game.state.pending_choice["options"]) == 2
    _complete_choices(game)
    game.deal_to_player(1, 1, SELF)
    game._drain_queue()
    assert game.state.pending_choice is None
    assert player.ext["turn_marks"]["bore_divine"] is True


def test_deck_top_combat_auto_uses_real_card_on_either_side(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    card = _set_top(game, 10050701)
    battles = game.history.count("on_before_battle_prep")
    orb = player.orb
    events = _record_play_events(game)
    game.emit("on_before_assault", attacker=ENEMY, victim=SELF, origin="assault")
    game._drain_queue()
    assert card in player.graveyard and card.mods["revealed"]
    assert game.history.count("on_before_battle_prep") == battles + 1
    assert player.orb == orb and not player.fast_used
    own_events = [(name, payload) for name, payload in events
                  if payload.get("uid") == card.uid]
    assert [name for name, _ in own_events] == ["on_before_card_play", "on_card_played"]
    assert own_events[0][1]["play_from"] == "deck"
    assert own_events[1][1]["play_from"] == "deck"
    assert own_events[1][1]["triggered"] == "auto"


def test_draw_then_choose_hand_card_to_deck_top(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    chosen = F.give(game, 0, 10059101)
    top_before = player.deck[0]
    played = _play(game, 10050702)
    assert top_before in player.hand
    assert game.state.pending_choice["kind"] == "hand_deck_pick"
    assert played not in player.hand  # 使用中即离开原区域，不等效果完成后才离手
    assert played.uid not in game.state.pending_choice["options"]
    with pytest.raises(IllegalAction):
        game.apply({"op": "choose", "player": 0, "uid": played.uid})
    game.apply({"op": "choose", "player": 0, "uid": chosen.uid})
    assert player.deck[0] is chosen and chosen not in player.hand


def test_deck_top_combat_auto_use_after_attack(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    card = _set_top(game, 10050703)
    game.emit("on_after_assault", attacker=SELF)
    game._drain_queue()
    assert card in player.graveyard and card.mods["revealed"]
    assert player.orb == 9


def test_divine_turn_grants_combat_fast(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    assert game._effective_cost(player, gdb.cards[10050704]) == 1
    game.deal_to_player(1, 1, SELF)
    game._drain_queue()
    _complete_choices(game)
    assert game._effective_cost(player, gdb.cards[10050704]) == 0
    _play(game, 10050704)
    assert player.fast_used and player.orb == 9


def test_hand_to_deck_top_triggers_after_attack_auto_use(real_game, gdb):
    """换面置顶恶戏后，本次攻击后仍展示并免费自动使用恶戏追加一段攻击。"""
    game, player, enemy = _game(real_game, gdb, BORE)
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_power = 0
    defender.base_health = defender.health = 30
    chosen = F.give(game, 0, 10050703)
    card = F.give(game, 0, 10050702)
    battles = game.history.count("on_before_battle_prep")

    game.apply({"op": "play_card", "uid": card.uid})
    assert game.state.pending_choice["kind"] == "hand_deck_pick"
    game.apply({"op": "choose", "player": 0, "uid": chosen.uid})

    assert player.deck[0].id != 10050703  # 恶戏已在攻击后自动使用并离库
    assert chosen in player.graveyard and chosen.mods["revealed"]
    assert game.history.count("on_before_battle_prep") == battles + 2
    assert defender.health == 23  # 换面 4，追加恶戏 3
    assert player.orb == 8


def test_divine_during_combat_preserves_after_attack_auto_use(real_game, gdb):
    """战斗伤害触发占卜，置恶戏于牌顶并完成占卜后仍结算攻击后自动使用。"""
    game, player, enemy = _game(real_game, gdb, BORE)
    enemy.combat_index = None
    prank = player.deck[1]
    prank.id = 10050703
    other = player.deck[0]
    battles = game.history.count("on_before_battle_prep")

    game.apply({"op": "assault", "index": 0})
    assert game.state.pending_choice["kind"] == "divine"
    game.apply({"op": "choose", "player": 0, "uid": prank.uid, "zone": "top"})
    game.apply({"op": "choose", "player": 0, "uid": other.uid, "zone": "bottom"})

    assert game.state.pending_choice is None
    assert prank in player.graveyard and prank.mods["revealed"]
    assert game.history.count("on_before_battle_prep") == battles + 2
    assert enemy.health == 24  # 首次出击与追加恶戏各 3
    assert player.orb == 8


@pytest.mark.parametrize("sid,awaken_id", [
    (100123, 10012308),
    (BORE, 10050706),
    (BLACK, 10050905),
])
def test_awaken_haste_consistently_refreshes_on_ability_entry(
        real_game, gdb, sid, awaken_id):
    """觉醒迅捷均为可跨回合保留的一次性迅捷，消耗后由复活刷新。"""
    game, player, enemy = _game(real_game, gdb, sid)
    _play(game, awaken_id)
    spirit = player.shikigami[0]
    assert spirit.one_shot_keywords.count("haste") == 1

    game.apply({"op": "end_turn"})
    game.apply({"op": "end_turn"})
    assert spirit.one_shot_keywords.count("haste") == 1

    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_power = 0
    defender.base_health = defender.health = 30
    orb = player.orb
    game.apply({"op": "assault", "index": 0})
    assert player.orb == orb
    assert "haste" not in spirit.one_shot_keywords

    spirit.energy = 0
    spirit.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()
    game._revive(player, 0, 0)
    game._drain_queue()
    assert player.shikigami[0] is spirit
    assert spirit.one_shot_keywords.count("haste") == 1


def test_awaken_haste_refreshes_on_effect_revive(real_game, gdb):
    """觉醒迅捷在桃华灼灼等效果复活时同样重新进场，不限倒计时自然复活。"""
    game, player, _ = _game(real_game, gdb, [100119, BLACK, 100591, 100592])
    _play(game, 10050905)
    spirit = player.shikigami[1]
    game.deal_to_shikigami(Ref(player=0, shikigami=1), 99, None)
    game._drain_queue()
    assert spirit.defeated
    spirit.one_shot_keywords.clear()  # 模拟觉醒迅捷已在气绝前出击消耗

    _play(game, 10011907)

    assert not spirit.defeated
    assert spirit.one_shot_keywords.count("haste") == 1


def test_returned_combat_card_accumulates_power(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BORE)
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_health = defender.health = 30
    defender.base_power = 0
    _play(game, 10050705)
    assert player.card_mods[10050705]["enhance"] == 2
    assert any(c.id == 10050705 for c in player.deck)
    _play(game, 10050705)
    assert defender.health == 18


def test_awaken_replaces_base_and_grants_haste(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    _play(game, 10050706)
    spirit = player.shikigami[0]
    assert spirit.awakened == 10050706
    assert (spirit.perm_power, spirit.perm_health) == (1, 1)
    assert game._has_keyword(spirit, "haste")
    game.deal_to_player(1, 1, SELF)
    game._drain_queue()
    assert game.state.pending_choice["kind"] == "divine"


def test_combat_generates_five_deck_top_copies(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BORE)
    _play(game, 10050707)
    assert sum(c.id == 10050703 for c in player.deck) == 5


def test_form_critical_doubles_real_damage(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BORE)
    _play(game, 10050708)
    assert player.shikigami[0].form.id == 10050708
    health = enemy.shikigami[0].health
    game.deal_to_shikigami(ENEMY, 2, SELF)
    assert enemy.shikigami[0].health == health - 4


def test_turn_end_attaches_bond_to_deck(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    assert sum(any(e["name"] == "缘结" for e in c.invocations)
               for c in player.deck) == 1


def test_bond_draw_heals_corresponding_shikigami_and_player(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    target = player.shikigami[1]
    target.health -= 1
    player.health = 20
    _attach_top(game)
    _draw(game)
    assert target.health == target.max_health and player.health == 22


def test_bond_form_draws_only_once_per_turn(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _play(game, 10050801)
    _attach_top(game)
    before = len(player.hand)
    _draw(game)
    assert len(player.hand) == before + 2
    assert player.ext["turn_marks"]["bond_draw_form"] is True


def test_bond_field_adds_one_attachment_per_copy(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _play(game, 10050802)
    _play(game, 10050802)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    assert sum(any(e["name"] == "缘结" for e in c.invocations)
               for c in player.deck) == 3


def test_traveler_attaches_three_then_draws_bonded_card(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    player.health = 20
    hand_before = len(player.hand)
    _play(game, 10050803)
    assert len(player.hand) == hand_before + 1 and player.health == 22
    assert sum(any(e["name"] == "缘结" for e in c.invocations)
               for c in player.deck) == 2


def test_bond_form_gains_one_orb_per_turn(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _play(game, 10050804)
    _attach_top(game)
    player.orb = 2
    _draw(game)
    assert player.orb == 3
    assert player.ext["turn_marks"]["bond_orb_form"] is True


def test_bond_form_revives_and_buffs_corresponding_shikigami(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _play(game, 10050805)
    target = player.shikigami[1]
    target.health = 0
    game.check_defeated(Ref(player=0, shikigami=1))
    _attach_top(game)
    _draw(game)
    assert not target.defeated
    assert (target.temp_power, target.temp_health) == (1, 1)


def test_inspire_and_prior_bond_targets_gain_turn_keywords(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _attach_top(game)
    _draw(game)
    _play(game, 10050806)
    target = player.shikigami[1]
    other = player.shikigami[2]
    assert player.assault_boosts[-1]["power"] == 3
    assert player.assault_boosts[-1]["shield"] == 3
    assert game._has_keyword(target, "hunt") and game._has_keyword(target, "haste")
    assert not game._has_keyword(other, "hunt") and not game._has_keyword(other, "haste")


def test_bond_target_restores_defeat_origin(real_game, gdb):
    """幽魂经 defeat_origin 映射原座次，对应牌仍可触发神赐良缘复活。"""
    game, player, _ = _game(real_game, gdb, [100501, BOND, 100591, 100592])
    _play(game, 10050805)
    spirit = player.shikigami[0]
    spirit.health = 0
    game.check_defeated(SELF)
    assert player.shikigami[0].id == 10050199
    _attach_top(game, 10050101)

    _draw(game)

    restored = player.shikigami[0]
    assert restored.id == 100501 and not restored.defeated
    assert (restored.temp_power, restored.temp_health) == (1, 1)


def test_bond_target_tracks_switched_white_and_delayed_grant(real_game, gdb):
    """真实切换白经 transform_owner 接收对应牌效果，月下花监听正常登记。"""
    game, player, _ = _game(real_game, gdb, [BLACK, BOND, 100591, 100592])
    _switch(game, WHITE)
    white = player.shikigami[0]
    _attach_top(game, 10050901)

    _draw(game)
    _play(game, 10050806)

    assert player.shikigami[0] is white
    assert game._has_keyword(white, "hunt") and game._has_keyword(white, "haste")


def test_bond_without_corresponding_shikigami_still_completes_draw(real_game, gdb):
    """牌无所属座次时只跳过对应式神目标与月下花登记，抽牌和牌手治疗照常。"""
    game, player, _ = _game(real_game, gdb, BOND)
    player.health = 20
    card = _attach_top(game, 10050701)

    _draw(game)

    assert card in player.hand
    assert player.health == 22
    assert all(not spirit.delayed for spirit in player.shikigami)


def test_defeated_exists_uses_revivable_pool(real_game, gdb):
    """只有不可复活的觉醒幽魂时，惊鸿之舞的复活分支不进入随机池。"""
    game, player, _ = _game(real_game, gdb, [100501, 100202, 100591, 100592])
    _play(game, 10050108)
    _play(game, 10020208)
    assert player.shikigami[0].id == 10050199
    assert targets.pool_refs(game, "friendly_defeated", 0) == []

    class BranchRng:
        def __init__(self):
            self.pools = []

        def choice(self, seq):
            self.pools.append(list(seq))
            return seq[0]

    game.rng = BranchRng()
    game.state.active = 0
    game.emit("on_turn_start", player=0)
    game._drain_queue()

    assert len(game.rng.pools) == 1
    assert not any((branch.get("condition") or {}).get("friendly_defeated_exists")
                   for branch in game.rng.pools[0])


def test_hand_bonds_return_to_deck_then_draw_three(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _play(game, 10050802)
    hand_before = len(player.hand)
    game.rng = NoShuffleRng()
    _play(game, 10050807)
    assert len(player.hand) == hand_before
    bonded = [c for c in player.deck
              if any(e["name"] == "缘结" for e in c.invocations)]
    assert len(bonded) == 3


def test_hand_bond_return_preserves_prebonded_card_uid(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    for card in list(player.hand):
        game.move_card(player, card, "deck")
    old = F.give(game, 0, 10059101)
    game.attach_invocation("缘结", player=0, card=old)
    selected = [F.give(game, 0, 10059100 + n) for n in range(2, 5)]
    game.rng = NoShuffleRng()

    _play(game, 10050807)

    assert old in player.hand
    assert all(card in player.deck for card in selected)
    moved = {card.uid for card in player.deck} & {old.uid, *(c.uid for c in selected)}
    assert moved == {card.uid for card in selected}


def test_awakened_bond_attaches_two_and_repeats_healing(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BOND)
    _play(game, 10050808)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    assert sum(any(e["name"] == "缘结" for e in c.invocations)
               for c in player.deck) == 2
    player.health = 20
    _attach_top(game)
    _draw(game)
    assert player.health == 24
    assert player.ext["bond_effect_times"] == 2


@pytest.mark.parametrize("energy,expected", [(2, WHITE), (1, BLACK)])
def test_energy_defeat_switches_only_when_affordable(real_game, gdb, energy, expected):
    game, player, _ = _game(real_game, gdb, BLACK)
    spirit = player.shikigami[0]
    spirit.energy = energy
    spirit.health = 0
    game.check_defeated(SELF, source=ENEMY)
    game._drain_queue()
    assert player.shikigami[0].id == expected
    assert player.shikigami[0].energy == (0 if expected == WHITE else energy)
    if expected == WHITE:
        assert player.shikigami[0].in_play


def test_white_countdown_restores_black_and_counts(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    _play(game, 10050903)
    _switch(game, WHITE)
    assert player.shikigami[0].countdown_initial == 3
    game._countdown_zero(0, 0)
    game._drain_queue()
    assert player.shikigami[0].id == BLACK
    assert player.shikigami[0].form.id == 10050903
    assert player.ext["switch_back_count"] == 1


def test_pierce_burst_combat_ignores_armor_and_barrier(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BLACK)
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_health = defender.health = 20
    defender.base_power = 0
    defender.shield = 2
    defender.one_shot_keywords.append("barrier")
    player.shikigami[0].energy = 2
    _play(game, 10050901, play_method="burst")
    assert player.shikigami[0].energy == 0 and player.orb == 9
    assert defender.shield == 0 and defender.health == 16
    assert "barrier" not in defender.one_shot_keywords


def test_white_only_spell_switches_and_attacks_with_immunity(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BLACK)
    _switch(game, WHITE)
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_power = 10
    battles = game.history.count("on_before_battle_prep")
    _play(game, 10050902)
    assert player.shikigami[0].id == BLACK
    assert game.history.count("on_before_battle_prep") == battles + 1
    assert player.shikigami[0].in_play
    assert player.shikigami[0].health == player.shikigami[0].max_health


@pytest.mark.parametrize("cid", [10050902, 10050951])
def test_white_dedicated_cards_reject_black_and_allow_white(real_game, gdb, cid):
    game, player, _ = _game(real_game, gdb, BLACK)
    forbidden = F.give(game, 0, cid)
    with pytest.raises(IllegalAction):
        game.apply({"op": "play_card", "uid": forbidden.uid})

    _switch(game, WHITE)
    _play(game, cid)
    if cid == 10050902:
        assert player.shikigami[0].id == BLACK
    else:
        assert player.shikigami[0].awakened == cid


def test_form_damage_grants_energy_for_shikigami_and_player(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BLACK)
    _play(game, 10050903)
    player.shikigami[0].energy = 0
    game.deal_to_shikigami(ENEMY, 1, SELF)
    game.deal_to_player(1, 1, SELF)
    game._drain_queue()
    assert player.shikigami[0].energy == 2


def test_burst_hunt_combat_can_target_bench(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BLACK)
    enemy.combat_index = 0
    bench = enemy.shikigami[1]
    bench.base_health = bench.health = 20
    health = bench.health
    player.shikigami[0].energy = 2
    _play(game, 10050904, play_method="burst", target=Ref(player=1, shikigami=1))
    assert bench.health == health - 5
    assert player.shikigami[0].energy == 0


def test_awaken_renames_all_copies_and_switch_cost(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    other = F.give(game, 0, 10050905)
    played = _play(game, 10050905)
    assert played.id == other.id == 10050951
    assert player.ext["card_transforms"][10050905] == 10050951
    spirit = player.shikigami[0]
    assert spirit.awakened == 10050905
    spirit.energy = 2  # 20210304：觉醒切换消耗 1→2 能量
    spirit.health = 0
    game.check_defeated(SELF)
    game._drain_queue()
    assert player.shikigami[0].id == WHITE
    assert player.shikigami[0].energy == 0


def test_awaken_stats_stay_with_switch_origin(real_game, gdb, monkeypatch):
    """觉醒结算中黑气绝切白：永久身材仍落入黑快照，不错误增强白。"""
    game, player, _ = _game(real_game, gdb, BLACK)
    player.shikigami[0].energy = 2
    original_emit = game.emit
    switched = False

    def emit(name, **payload):
        nonlocal switched
        if name == "on_awakened" and not switched:
            switched = True
            player.shikigami[0].health = 0
            game.check_defeated(SELF)
        return original_emit(name, **payload)

    monkeypatch.setattr(game, "emit", emit)
    _play(game, 10050905)

    white = player.shikigami[0]
    assert white.id == WHITE
    assert white.switch_origin["awakened"] == 10050905
    assert (white.switch_origin["perm_power"], white.switch_origin["perm_health"]) == (1, 1)
    assert (white.perm_power, white.perm_health) == (0, 0)


def test_reverse_switch_awaken_stats_stay_with_counterpart(real_game, gdb, monkeypatch):
    """白觉醒结算中气绝还原黑：能力替换与永久身材仍归白快照。"""
    game, player, _ = _game(real_game, gdb, BLACK)
    _switch(game, WHITE)
    original_emit = game.emit
    defeated = False

    def emit(name, **payload):
        nonlocal defeated
        if name == "on_awakened" and not defeated:
            defeated = True
            player.shikigami[0].health = 0
            game.check_defeated(SELF)
        return original_emit(name, **payload)

    monkeypatch.setattr(game, "emit", emit)
    _play(game, 10050951)

    black = player.shikigami[0]
    assert black.id == BLACK
    assert black.switch_origin["awakened"] == 10050951
    assert (black.switch_origin["perm_power"], black.switch_origin["perm_health"]) == (2, 2)
    assert black.awakened != 10050951
    assert (black.perm_power, black.perm_health) == (0, 0)


def test_effect_switch_sets_countdown_buffs_and_attacks(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    battles = game.history.count("on_before_battle_prep")
    _play(game, 10050906)
    white = player.shikigami[0]
    assert white.id == WHITE and white.countdown_initial == 1
    assert (white.temp_power, white.temp_health) == (3, 1)
    assert game.history.count("on_before_battle_prep") == battles + 1


def test_reuse_scales_with_prior_uses_and_countdown_switches(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BLACK)
    enemy.combat_index = None
    _play(game, 10050907)
    assert player.shikigami[0].shield == 0 and enemy.health == 27
    for _ in range(2):
        _switch(game, WHITE)
        _switch(game, BLACK, "countdown")
    _play(game, 10050907)
    assert game.history.count("on_after_assault") == 4
    assert player.shikigami[0].shield == 6
    assert player.ext["card_use_game"]["id:10050907"] == 4


def test_player_aura_source_scope_preserves_legacy_and_form_self(real_game, gdb):
    """旧 game 监听的伤害仍无来源；form 监听的 self 在双方回合切白并给甲。"""
    game, player, enemy = _game(real_game, gdb, [100404, BLACK, 100591, 100592])
    player.quest_counts["quest_used"] = 7
    damaged = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name == "on_player_damaged":
            damaged.append(payload)
        return original_emit(name, **payload)

    game.emit = record_emit
    _play(game, 10040465)
    assert enemy.health == 27

    black = player.shikigami[1]
    black.energy = 3
    _play(game, 10050908)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    white = player.shikigami[1]
    assert white.id == WHITE and white.shield == 3

    white.energy = 2
    game.emit("on_turn_end", player=1)
    game._drain_queue()
    assert player.shikigami[1] is white and white.shield == 5
    assert damaged[0]["source"] is None


def test_turn_end_form_switches_and_grants_energy_shield(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    player.shikigami[0].energy = 3
    _play(game, 10050908)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    white = player.shikigami[0]
    assert white.id == WHITE and white.shield == 3
    white.energy = 2
    game.emit("on_turn_end", player=1)
    game._drain_queue()
    assert player.shikigami[0] is white and white.shield == 5


def test_form_aura_does_not_stack_when_replaced(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    player.shikigami[0].energy = 3
    _play(game, 10050908)
    _play(game, 10050908)

    game.emit("on_turn_end", player=0)
    game._drain_queue()

    assert len(player.auras) == 1
    assert player.shikigami[0].shield == 3


def test_form_aura_stops_after_white_defeat(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    player.shikigami[0].energy = 2
    _play(game, 10050908)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    assert player.shikigami[0].id == WHITE

    game.deal_to_shikigami(SELF, 99, ENEMY)
    game._drain_queue()
    assert player.shikigami[0].id == BLACK and player.shikigami[0].defeated
    player.shikigami[0].shield = 0
    game.emit("on_turn_end", player=1)
    game._drain_queue()

    assert not player.auras
    assert player.shikigami[0].shield == 0


def test_form_aura_stops_after_effect_switch_discards_form(real_game, gdb):
    game, player, _ = _game(real_game, gdb, BLACK)
    player.shikigami[0].energy = 2
    _play(game, 10050908)
    game.emit("on_turn_end", player=0)
    game._drain_queue()
    assert player.shikigami[0].id == WHITE

    _play(game, 10050902)
    black = player.shikigami[0]
    assert black.id == BLACK and black.form is None
    assert not player.auras
    black.shield = 0
    game.emit("on_turn_end", player=1)
    game._drain_queue()
    assert player.shikigami[0].id == BLACK
    assert player.shikigami[0].shield == 0


def test_awakened_white_auto_soul_hunt_inherits_damage_amount(real_game, gdb):
    game, player, enemy = _game(real_game, gdb, BLACK)
    _switch(game, WHITE)
    _play(game, 10050951)
    white = player.shikigami[0]
    assert white.awakened == 10050951 and white.countdown_initial == 1
    assert game._has_keyword(white, "unyielding")
    before = len(game.history)
    events = _record_play_events(game)
    game.deal_to_shikigami(SELF, 3, ENEMY)
    game._drain_queue()
    assert white.health == white.max_health - 3
    assert enemy.health == 27
    assert player.graveyard[-1].id == 10050952
    assert "on_card_played" in game.history[before:]
    played = [payload for name, payload in events
              if name == "on_card_played" and payload.get("card_id") == 10050952]
    assert len(played) == 1
    assert played[0]["play_from"] == "void" and played[0]["triggered"] == "auto"
