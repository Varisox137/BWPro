"""吉运缘结与既有机制的跨卡互动回归。"""
import pytest

from core import targets
from core.engine import IllegalAction
from core.model import CardInstance, Ref
from tests import factories as F

WUSHI = 100501
BAIMUGUI = 100502
ZHUIYUE = 100503
YINGHUA = 100403
HETONG = 100505
GUITONGWAN = 100506
SUPPORT = [100101, 100106, 100102]


class SequenceRng:
    def __init__(self, rolls=(), choices=(), game=None):
        self.rolls = list(rolls)
        self.choices = list(choices)
        self.game = game
        self.choice_pools = []
        self.retarget_depths = []

    def randint(self, a, b):
        return self.rolls.pop(0) if self.rolls else a

    def choice(self, seq):
        self.choice_pools.append(list(seq))
        if self.game is not None and self.game._battle_stack:
            bid = self.game._battle_stack[-1]
            self.retarget_depths.append(len(self.game._battle_retarget.get(bid, [])))
        return self.choices.pop(0) if self.choices else seq[0]

    def sample(self, seq, n):
        return list(seq)[:n]

    def shuffle(self, seq):
        pass


def _game(real_game, sid, seed=1):
    support = [100107, 100108, 100101] if sid in (BAIMUGUI, ZHUIYUE) else SUPPORT
    if sid == WUSHI:
        support = [100119, 100101, 100106]
    game = real_game([sid, *support], seed=seed)
    for player in game.state.players:
        for spirit in player.shikigami:
            spirit.level = 3
    player, enemy = game.state.players
    player.orb = 9
    enemy.orb = 9
    enemy.shield = 0
    return game, player, enemy


def _play(game, cid, target=None, player=0):
    card = F.give(game, player, cid)
    cmd = {"op": "play_card", "uid": card.uid}
    if target is not None:
        cmd["target"] = target
    game.apply(cmd)
    return card


def _give_form(game, cid, player=0, index=0):
    card = CardInstance(uid=game.state.next_uid, id=cid)
    game.state.next_uid += 1
    p = game.state.players[player]
    game._play_form_card(p, index, card, game.db.cards[cid], player, [])
    return card


def _enter_spirit(game, player=0, index=0):
    spirit = game.state.players[player].shikigami[index]
    spirit.health = 0
    game.check_defeated(Ref(player=player, shikigami=index))
    game._drain_queue()
    return game.state.players[player].shikigami[index]


def test_defeated_actionable_uses_original_cards_and_assaults(real_game):
    game, player, enemy = _game(real_game, WUSHI)
    spirit = _enter_spirit(game)
    enemy.combat_index = None

    card = _play(game, 10050102)
    old_health = enemy.health
    game.apply({"op": "assault", "index": 0})

    assert card in player.graveyard
    assert spirit.id == 10050199
    # 20210107 基础力量 2→1，切腹的本局光环再 +1。
    assert spirit.eff_power == 2
    assert enemy.health == old_health - 2


def test_defeated_actionable_is_not_normal_target_and_cannot_block_projectile(real_game):
    game, _, enemy = _game(real_game, BAIMUGUI)
    enemy.shikigami[0].id = WUSHI
    spirit = _enter_spirit(game, player=1)
    enemy.combat_index = 0
    targeted = F.give(game, 0, 10050201)

    assert Ref(player=1, shikigami=0) not in game.legal_targets(0, targeted)
    assert targets.pool_refs(game, "projectile", 0) == [Ref(player=1)]
    assert spirit.health == 0


def test_awakened_defeated_actionable_is_not_revive_target(real_game):
    game, player, _ = _game(real_game, WUSHI)
    _play(game, 10050108)
    spirit = player.shikigami[0]
    player.shikigami[2].health = 0
    game.check_defeated(Ref(player=0, shikigami=2))
    game._drain_queue()
    revive = F.give(game, 0, 10011905)

    assert Ref(player=0, shikigami=0) not in game.legal_targets(0, revive)
    assert Ref(player=0, shikigami=2) in game.legal_targets(0, revive)
    game.apply({"op": "play_card", "uid": revive.uid,
                "target": {"player": 0, "shikigami": 2}})

    assert spirit.id == 10050199 and spirit.defeated
    assert not player.shikigami[2].defeated


def test_awaken_stats_apply_to_defeated_actionable_form(real_game):
    """觉醒先使自己气绝，永久身材随后结算到同座次的幽魂而非原式神快照。"""
    game, player, _ = _game(real_game, WUSHI)
    _play(game, 10050108)
    spirit = player.shikigami[0]
    awaken = game.db.cards[10050108]

    assert spirit.id == 10050199
    assert spirit.perm_power == awaken.awaken_power
    assert spirit.eff_power == game.db.shikigami[10050199].power + awaken.awaken_power
    assert spirit.defeat_origin["perm_power"] == 0


def test_curse_triggers_when_drawn_card_burns_over_hand_cap(real_game):
    game, _, enemy = _game(real_game, BAIMUGUI)
    game.state.active = 1
    while len(enemy.hand) < game.cfg(1, "hand_cap"):
        F.give(game, 1, 10010101)
    marked = enemy.deck[0]
    game.attach_invocation("诅咒", player=0, card=marked)

    game.draw_cards(1, 1)
    game._drain_queue()

    assert marked in enemy.graveyard
    assert marked.invocations == []
    pending = game.state.pending_choice
    assert pending["kind"] == "effect_pick" and pending["player"] == 1
    game.apply({"op": "choose", "player": 1, "choice": "max_health"})
    assert enemy.ext["curse_used"] == ["max_health"]


def test_zero_orb_invocation_requires_actual_draw_not_placement(real_game):
    game, player, _ = _game(real_game, ZHUIYUE)
    drawn = player.deck[0]
    drawn.id = 10050301
    game.draw_cards(0, 1)
    game._drain_queue()
    assert any(inv["name"] == "宵月" for inv in player.shikigami[0].invocations)

    game, player, _ = _game(real_game, ZHUIYUE, seed=2)
    placed = player.deck[0]
    placed.id = 10050301
    game.move_card(player, placed, "hand", reason="search")
    game._drain_queue()
    assert not player.shikigami[0].invocations


@pytest.mark.parametrize("free_kind", ["fast", "cost_zero"])
def test_zero_orb_invocation_is_consumed_by_already_free_play(real_game, free_kind):
    game, player, _ = _game(real_game, ZHUIYUE)
    game.attach_invocation("宵月", player=0, target=Ref(player=0, shikigami=0))
    cdef = game.db.cards[10050301]
    if free_kind == "fast":
        cdef.keywords.append("fast")
    else:
        cdef.cost = 0
    player.orb = 0
    card = F.give(game, 0, cdef.id)

    assert game._effective_cost(player, cdef, card) == 0
    game.apply({"op": "play_card", "uid": card.uid})

    assert not player.shikigami[0].invocations
    assert player.orb == 0


def test_replacing_form_does_not_apply_its_own_leave_buff(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    game.rng = SequenceRng()
    first = _play(game, 10050603)
    second = _play(game, 10050603)
    spirit = player.shikigami[0]

    assert spirit.form is second
    assert first in player.deck
    assert (spirit.base_power, spirit.max_health) == (3, 6)
    assert player.card_mods[10050603]["form_power_delta"] == 2
    assert player.card_mods[10050603]["form_health_delta"] == 1

    _play(game, 10050603)
    assert (spirit.base_power, spirit.max_health) == (5, 7)


def test_divine_not_opened_outside_controller_turn(real_game):
    game, player, _ = _game(real_game, GUITONGWAN)
    game.state.active = 1
    player.deck[0].id = 10050602
    player.shikigami[0].form = _give_form(game, 10050608)

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    assert game.state.pending_choice is None


def test_hunt_any_target_excludes_enemy_player_but_allows_friendly(real_game):
    game, player, enemy = _game(real_game, YINGHUA)
    spirit = player.shikigami[0]
    _give_form(game, 10040308)
    spirit.keywords.append("hunt")
    enemy.combat_index = 0

    with pytest.raises(IllegalAction, match="出击目标"):
        game.apply({"op": "assault", "index": 0,
                    "target": {"player": 1}})

    friendly = player.shikigami[1]
    friendly.health = 1
    old_enemy_health = enemy.health
    game.apply({"op": "assault", "index": 0,
                "target": {"player": 0, "shikigami": 1}})

    assert friendly.health == 1 + spirit.eff_power
    assert enemy.health == old_enemy_health


def test_stacked_retarget_rolls_immediately_and_applies_in_order(real_game):
    game, player, enemy = _game(real_game, HETONG)
    _play(game, 10050507)
    game.state.active = 1
    _play(game, 10050507, player=1)
    game.state.active = 0
    enemy.combat_index = 0
    defender = enemy.shikigami[0]
    defender.base_health = 20
    defender.health = 20
    rng = SequenceRng(
        rolls=[1, 1],
        choices=[Ref(player=1, shikigami=0), Ref(player=1)], game=game)
    game.rng = rng
    old_enemy_health = enemy.health
    expected_pool = targets.pool_refs(game, "enemy_character", 0)

    game.apply({"op": "assault", "index": 0})

    assert rng.choice_pools == [expected_pool, expected_pool]
    assert rng.retarget_depths == [0, 1]
    assert defender.health == 20
    assert enemy.health == old_enemy_health - player.shikigami[0].eff_power


def test_divine_then_multi_draw_enters_top_card_first(real_game):
    """瞥视未来占卜置顶的牌必须是随后抽两张中的第一张。"""
    game, player, _ = _game(real_game, BAIMUGUI)
    top, second = player.deck[:2]
    before = len(game.state.timeline)

    _play(game, 10050204)
    game.apply({"op": "choose", "player": 0, "uid": top.uid, "zone": "top"})

    drawn = [entry["u"] for entry in game.state.timeline[before:]
             if entry.get("v") == "hand" and entry.get("reason") == "draw"]
    assert drawn == [top.uid, second.uid]
    assert top.mods["draw_index_turn"] == 1
    assert second.mods["draw_index_turn"] == 2


def test_invocation_clear_visual_follows_trigger_at_full_health(real_game):
    game = real_game([100508, 100112, 100118, 100107])
    marked = game.current.deck[0]
    game.attach_invocation("缘结", player=1, card=marked)

    game.draw_cards(0, 1)
    game._drain_queue()

    assert marked.invocations == []
    hand = next(index for index, entry in enumerate(game.state.timeline)
                if entry.get("v") == "hand" and entry.get("u") == marked.uid)
    clear = next(index for index, entry in enumerate(game.state.timeline)
                 if entry.get("v") == "invocation_clear" and entry.get("u") == marked.uid)
    assert clear > hand
