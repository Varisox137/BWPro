"""牌库顶自动使用与缘结灵咒的通用机制回归。"""
import pytest

from core.model import Ref
from db.schema import InvocationDef
from tests import factories as F


BORE = 100507
YUANJIE = 100508
SUPPORT = [100591, 100592, 100593]
BOND = "缘结"
BOND_TARGET = F.T(kind="context", key="card_target")


class StubRng:
    def __init__(self):
        self.choice_pools = []

    def randint(self, a, b):
        return a

    def shuffle(self, seq):
        pass

    def choice(self, seq):
        self.choice_pools.append([
            (c.uid, bool(c.invocations)) for c in seq
        ])
        return seq[-1]


def _install(database):
    for sid in SUPPORT:
        database.shikigami[sid] = F.shiki(sid, faction="无相")
        for n in range(1, 5):
            database.cards[sid * 100 + n] = F.card(sid * 100 + n, shikigami=sid)
    database.invocations[BOND] = InvocationDef(
        name=BOND, unique="none",
        draw_trigger=F.block(
            F.Step(op="heal", amount=2, target=BOND_TARGET),
            F.Step(op="heal", amount=2, target=F.T(kind="all", pool="self_player")),
            when="on_invocation_drawn"))
    database.shikigami[BORE] = F.shiki(BORE, name="般若", power=3, health=4, faction="青岚")
    database.shikigami[YUANJIE] = F.shiki(
        YUANJIE, name="缘结神", power=1, health=5, faction="紫岩",
        abilities=[F.block(
            F.Step(op="attach_deck_invocation", name=BOND, count=1, side="self",
                   field_bonus="绯色花月"),
            when="on_turn_end", condition={"active": "self"})])
    for sid in (BORE, YUANJIE):
        for n in range(1, 9):
            cid = sid * 100 + n
            database.cards[cid] = F.card(
                cid, shikigami=sid, level=(n - 1) % 3 + 1,
                card_type="combat" if sid == BORE and (n <= 5 or n == 7) else "spell")

    database.cards[10050701] = F.card(
        10050701, shikigami=BORE, name="鬼袭", card_type="combat",
        steps=[F.Step(op="buff_power", amount=1, target=F.T(kind="self")),
               F.Step(op="battle_immunity", kind="all")],
        triggers=[F.block(
            F.Step(op="auto_use_deck_top", card_id=10050701),
            when="on_before_assault", trigger_scope="deck",
            condition={"card_position": "top",
                       "any_of": [{"attacker_shikigami": BORE},
                                  {"victim_shikigami": BORE}]})])
    database.cards[10050703] = F.card(
        10050703, shikigami=BORE, name="恶戏", card_type="combat",
        triggers=[F.block(
            F.Step(op="auto_use_deck_top", card_id=10050703),
            when="on_after_assault", timing="queue", trigger_scope="deck",
            condition={"attacker_shikigami": BORE, "card_position": "top"})])
    database.cards[10050704] = F.card(
        10050704, shikigami=BORE, name="怨海唤声", card_type="combat", level=2,
        conditional_keywords=[{"keyword": "fast", "player_ext": "divine_count_turn"}])
    database.cards[10050751] = F.card(
        10050751, shikigami=BORE, name="测试占卜", token=True,
        steps=[F.Step(op="divine", count=1)])

    database.cards[10050801] = F.card(
        10050801, shikigami=YUANJIE, name="结缘女神", card_type="form",
        form_power=2, form_health=5,
        abilities=[F.block(
            F.Step(op="turn_mark", key="bond_draw_form"),
            F.Step(op="draw", count=1),
            when="on_invocation_drawn",
            condition={"player": "self", "invocation": BOND,
                       "turn_mark_not": "bond_draw_form"})])
    database.cards[10050802] = F.card(
        10050802, shikigami=YUANJIE, name="绯色花月", card_type="field", intensity=5)
    database.cards[10050803] = F.card(
        10050803, shikigami=YUANJIE, name="旅人", level=2,
        steps=[F.Step(op="attach_deck_invocation", name=BOND, count=3, side="self",
                      field_bonus="绯色花月"),
               F.Step(op="draw", count=1, invocation=BOND)])
    database.cards[10050805] = F.card(
        10050805, shikigami=YUANJIE, name="神赐良缘", card_type="form", level=2,
        form_power=3, form_health=5,
        abilities=[F.block(
            F.Step(op="revive", target=BOND_TARGET),
            F.Step(op="buff_power", amount=1, target=BOND_TARGET),
            F.Step(op="buff_health", amount=1, target=BOND_TARGET),
            when="on_invocation_drawn",
            condition={"player": "self", "invocation": BOND})])
    database.cards[10050808] = F.card(
        10050808, shikigami=YUANJIE, name="觉醒·缘结神", level=3, subtype="awaken",
        awaken_power=2, awaken_health=2,
        steps=[F.Step(op="bump_ext", key="bond_effect_times", value=2,
                      host="controller", target=F.T(kind="self"))],
        abilities=[F.block(
            F.Step(op="attach_deck_invocation", name=BOND, count=2, side="self",
                   field_bonus="绯色花月"),
            when="on_turn_end", condition={"active": "self"})])


def _game(real_game, team):
    game = real_game(team)
    for player in game.state.players:
        player.orb = 9
        for spirit in player.shikigami:
            spirit.level = 3
    game.state.players[1].shield = 0
    return game, game.state.players[0], game.state.players[1]


def _play(game, cid):
    card = F.give(game, 0, cid)
    game.apply({"op": "play_card", "uid": card.uid})
    return card


def _set_top(game, cid):
    card = game.state.players[0].deck[0]
    card.id = cid
    game._sync_hand_triggers(game.state.players[0], card)
    return card


def _attach_to_top(game, cid=10059101):
    card = _set_top(game, cid)
    game.attach_invocation(BOND, player=0, card=card)
    return card


def _draw(game):
    game.draw_cards(0, 1)
    game._drain_queue()


def _complete_divine(game):
    while game.state.pending_choice is not None:
        pending = game.state.pending_choice
        assert pending["kind"] == "divine"
        game.apply({"op": "choose", "player": pending["player"],
                    "uid": pending["options"][0], "zone": "top"})


def _record_card_events(game):
    records = []
    original = game.emit

    def record(name, **payload):
        if name in ("on_before_card_play", "on_card_played"):
            records.append({"name": name, "payload": payload,
                            "assaults_left": game.state.players[0].assaults_left,
                            "orb": game.state.players[0].orb})
        return original(name, **payload)

    game.emit = record
    return records


def _assert_deck_auto_events(records, uid):
    events = [e for e in records if e["payload"]["uid"] == uid]
    assert [e["name"] for e in events] == ["on_before_card_play", "on_card_played"]
    assert events[1]["payload"]["play_from"] == "deck"
    assert events[1]["payload"]["triggered"] == "auto"
    return events


@pytest.mark.parametrize("mode", ["attack", "attacked"])
def test_deck_top_combat_auto_use_is_free_on_either_battle_side(real_game, gdb, mode):
    _install(gdb)
    game, player, _ = _game(real_game, [BORE, *SUPPORT])
    card = _set_top(game, 10050701)
    orb = player.orb
    assaults = player.assaults_left
    battles = game.history.count("on_before_battle_prep")
    events = _record_card_events(game)
    own = Ref(player=0, shikigami=0)
    other = Ref(player=1, shikigami=0)

    if mode == "attack":
        game.apply({"op": "assault", "index": 0})
    else:
        game.emit("on_before_assault", attacker=other, victim=own, origin="assault")
        game._drain_queue()

    assert card in player.graveyard
    assert card not in player.deck
    assert card.mods["revealed"]
    assert not player.fast_used
    assert game.history.count("on_before_battle_prep") > battles
    auto_events = _assert_deck_auto_events(events, card.uid)
    assert auto_events[0]["assaults_left"] == auto_events[1]["assaults_left"]
    assert auto_events[0]["orb"] == auto_events[1]["orb"]
    assert player.assaults_left == auto_events[1]["assaults_left"]
    assert player.orb == auto_events[1]["orb"]
    assert player.assaults_left == assaults - int(mode == "attack")
    assert player.orb == orb - int(mode == "attack")


def test_deck_top_combat_auto_use_after_attack(real_game, gdb):
    """攻击后自动使用战斗牌免费，并核对双方鬼火/出击次数及事件顺序。"""
    _install(gdb)
    game, player, _ = _game(real_game, [BORE, *SUPPORT])
    card = _set_top(game, 10050703)
    assaults = player.assaults_left
    battles = game.history.count("on_before_battle_prep")
    events = _record_card_events(game)

    game.emit("on_after_assault", attacker=Ref(player=0, shikigami=0))
    game._drain_queue()

    assert card in player.graveyard
    assert game.history.count("on_before_battle_prep") > battles
    assert player.orb == 9
    auto_events = _assert_deck_auto_events(events, card.uid)
    assert auto_events[0]["assaults_left"] == auto_events[1]["assaults_left"]
    assert player.assaults_left == auto_events[1]["assaults_left"] == assaults


def test_deck_top_combat_chain_inserts_into_current_battle(real_game, gdb):
    """恶戏攻击时连续鬼袭只强化该战斗，不增加战斗段数且自动使用均免费。"""
    _install(gdb)
    game, player, enemy = _game(real_game, [BORE, *SUPPORT])
    for index, cid in enumerate((10050703, 10050701, 10050701, 10059101)):
        player.deck[index].id = cid
        game._sync_hand_triggers(player, player.deck[index])
    enemy.combat_index = None
    enemy.deck[0].id = 10059101  # 排除镜像般若的牌库顶触发
    battles = game.history.count("on_before_battle_prep")

    game.apply({"op": "assault", "index": 0})

    assert game.history.count("on_before_battle_prep") == battles + 2
    assert enemy.health == 22  # 首次出击 3，恶戏战斗 3 + 两张鬼袭各 +1
    assert player.orb == 8 and player.assaults_left == 0
    assert [sum(card.id == cid for card in player.graveyard)
            for cid in (10050703, 10050701)] == [1, 2]
    assert player.shikigami[0].temp_power == 0


def test_divine_turn_grants_conditional_fast(real_game, gdb):
    _install(gdb)
    game, player, _ = _game(real_game, [BORE, *SUPPORT])
    cdef = game.db.cards[10050704]
    assert game._effective_cost(player, cdef) == 1

    _play(game, 10050751)
    _complete_divine(game)

    assert player.ext["divine_count_turn"] == 1
    assert game._effective_cost(player, cdef) == 0
    orb = player.orb
    _play(game, 10050704)
    assert player.orb == orb
    assert player.fast_used


def test_bond_draw_heals_corresponding_shikigami_and_player(real_game, gdb):
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    target = player.shikigami[1]
    target.health -= 1
    player.health = 20
    _attach_to_top(game)

    _draw(game)

    assert target.health == target.max_health
    assert player.health == 22


def test_bond_effect_repeats_after_source_defeated_and_despawned(real_game, gdb):
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    _play(game, 10050808)
    spirit = player.shikigami[0]
    spirit.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    spirit.despawned = True
    player.health = 20
    _attach_to_top(game)
    events = game.history.count("on_invocation_drawn")

    _draw(game)

    assert player.health == 24
    assert game.history.count("on_invocation_drawn") == events + 1
    assert player.ext["bond_effect_times"] == 2


def test_bond_repetition_is_atomic_before_delayed_heal_listeners(real_game, gdb):
    """觉醒缘结神的双次治疗属于同一效果，青坊主在治疗全部结束后逐个触发。"""
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, 100111, 100591, 100592])
    F.set_level(game, 0, 1, 3)
    _play(game, 10050808)
    player.health = 20
    _attach_to_top(game)
    before = len(game.state.timeline)

    _draw(game)

    events = [entry for entry in game.state.timeline[before:]
              if entry.get("v") in ("heal", "damage")]
    assert [(entry["v"], entry["p"], entry.get("s")) for entry in events[:2]] == [
        ("heal", 0, None), ("heal", 0, None)]
    assert [entry["v"] for entry in events] == ["heal", "heal"] + ["damage"] * 4
    assert player.health == 24


def test_linked_conditional_aura_refreshes_between_delayed_damage(real_game, gdb):
    """觉醒人面树与蛮勇剑豪的联动在青坊主两次延时伤害之间完成刷新。"""
    _install(gdb)
    game, player, enemy = _game(real_game, [YUANJIE, 100111, 100591, 100592])
    F.set_level(game, 0, 1, 3)
    target, holder = enemy.shikigami[:2]
    target.base_power = 3
    target.base_health = target.health = 6
    target.keywords.append("power_eq_health")
    holder.base_power = 3
    enemy.ext.setdefault("stat_auras", []).append({
        "kind": "friendly_other_count", "holder": [1, 1],
        "min_power": 6, "power": 3, "cap": 1,
    })
    game._refresh_stat_auras()
    _play(game, 10050808)
    player.health = 20
    _attach_to_top(game)

    class FirstRng:
        def choice(self, seq):
            return seq[0]

        def shuffle(self, _seq):
            pass

        def randint(self, low, _high):
            return low

        def sample(self, seq, _count):
            return seq[:1]

    game.rng = FirstRng()  # 两次投射均命中敌方面板式神，形成确定的 6→5→4 链
    before = len(game.state.timeline)

    _draw(game)

    entries = game.state.timeline[before:]
    damages = [index for index, entry in enumerate(entries)
               if entry.get("v") == "damage" and entry.get("p") == 1
               and entry.get("s") == 0]
    assert len(damages) >= 2
    between = entries[damages[0] + 1:damages[1]]
    refreshed = {(entry.get("p"), entry.get("s")) for entry in between
                 if entry.get("v") == "stat"}
    assert {(1, 0), (1, 1)} <= refreshed
    assert target.health == 4
    assert target.eff_power == 4
    assert holder.eff_power == 3


def test_bond_repetition_preserves_form_once_per_turn(real_game, gdb):
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    _play(game, 10050801)
    _play(game, 10050808)
    _attach_to_top(game)
    hand_before = len(player.hand)

    _draw(game)

    assert len(player.hand) == hand_before + 2
    assert player.ext["turn_marks"]["bond_draw_form"] is True


@pytest.mark.parametrize("times", [1, 2])
def test_bond_draw_trigger_precedes_nested_form_draw(real_game, gdb, times):
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    _play(game, 10050801)
    if times == 2:
        _play(game, 10050808)
    _attach_to_top(game)
    game.attach_invocation(BOND, player=0, card=player.deck[1])
    start = len(game.history)

    _draw(game)

    ordered = [name for name in game.history[start:]
               if name in ("on_heal", "on_before_draw")]
    expected = (["on_before_draw"] + ["on_heal"] * (2 * times)
                + ["on_before_draw"] + ["on_heal"] * (2 * times))
    assert ordered == expected


@pytest.mark.parametrize("defeated", [False, True])
def test_bond_form_revives_or_buffs_corresponding_shikigami(real_game, gdb, defeated):
    """缘结治疗按目标状态复活或增益，并核对永久/临时修正边界。"""
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    _play(game, 10050805)
    target = player.shikigami[1]
    if defeated:
        target.health = 0
        game.check_defeated(Ref(player=0, shikigami=1))
    _attach_to_top(game)

    _draw(game)

    assert not target.defeated
    assert (target.temp_power, target.temp_health) == (1, 1)
    assert (target.perm_power, target.perm_health) == (0, 0)


def test_deck_invocation_field_bonus_is_opt_in_and_stacks(real_game, gdb):
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    _play(game, 10050802)
    _play(game, 10050802)

    _play(game, 10050803)

    assert sum(any(e["name"] == BOND for e in c.invocations) for c in player.deck) == 4


def test_hand_invocation_path_does_not_read_deck_field_bonus(real_game, gdb):
    """都要在一起的手牌结附不读绯色花月的牌库结附加成。"""
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    _play(game, 10050802)
    _play(game, 10050802)
    card = F.give(game, 0, 10059101)

    game.attach_invocation(BOND, player=0, card=card)
    game.move_card(player, card, "deck")

    assert sum(any(e["name"] == BOND for e in c.invocations) for c in player.deck) == 1


def test_draw_with_invocation_selects_random_bonded_card(real_game, gdb):
    _install(gdb)
    game, player, _ = _game(real_game, [YUANJIE, *SUPPORT])
    game.rng = StubRng()
    unbonded_top = player.deck[0]
    player.health = 20

    _play(game, 10050803)

    pool = game.rng.choice_pools[-1]
    assert len(pool) == 3
    assert all(bonded for _, bonded in pool)
    chosen_uid = pool[-1][0]
    assert any(c.uid == chosen_uid for c in player.hand)
    assert unbonded_top in player.deck
    assert player.health == 22
