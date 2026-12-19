"""四相琉璃前四式神的真实 YAML 数据接线测试。"""
import pytest

from core.engine import IllegalAction
from core.model import CardInstance, Ref, ShikigamiState
from db.loader import CardDatabase
from tests import factories as F

DATE = 20210330
MONK = 100601
CAT = 100602
FIRE = 100603
FOX = 100604
MONK_TEAM = [MONK, 100102, 100103, 100104]
CAT_TEAM = [CAT, 100102, 100103, 100104]
FIRE_TEAM = [FIRE, 100102, 100101, 100103]
FOX_TEAM = [FOX, 100102, 100103, 100104]


@pytest.fixture
def pack06_db():
    return CardDatabase.load("db").at_date(DATE)


def _game(db, team):
    return F.mk_game(db, team=team, check_deck=False)


def _play(game, cid, target=None, method=None, player=0, card=None):
    card = card or F.give(game, player, cid)
    cmd = {"op": "play_card", "uid": card.uid}
    if target is not None:
        cmd["target"] = target
    if method is not None:
        cmd["play_method"] = method
    game.apply(cmd)
    return card


def _attach(game, name, count=1, player=0, index=0):
    game.attach_invocation(name, player=player, target=Ref(player=player, shikigami=index),
                           count=count)


def _summon(game, player, cid, intensity):
    card = CardInstance(uid=game.state.next_uid, id=cid)
    game.state.next_uid += 1
    game._summon_field(player, card, game.db.cards[cid], None, "测试")
    game.state.players[player].fields[-1].intensity = intensity


@pytest.mark.parametrize("awaken,projectile", [(False, 2), (True, 3)])
def test_combat_damage_projectile_base_and_awakened(pack06_db, awaken, projectile):
    game = _game(pack06_db, MONK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    if awaken:
        F.play(game, 0, 10060105)
    enemy = pb.shikigami[1]
    enemy.base_power = 3
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3,
                           Ref(player=1, shikigami=1), kind="combat")
    game._drain_queue()
    assert pa.shikigami[0].health == (7 if awaken else 6) - 3
    assert pb.health == 30 - projectile


def test_enter_combat_then_forced_attack(pack06_db):
    game = _game(pack06_db, MONK_TEAM)
    pa, pb = F.battle_setup(game)
    F.play(game, 0, 10060101, target=Ref(player=1, shikigami=1))
    assert pa.combat_index == 0
    assert pa.shikigami[0].health == 5
    assert pb.shikigami[1].health == 4  # 基础投射命中攻击者


def test_enrage_on_spell_and_turn_delayed_damage(pack06_db):
    game = _game(pack06_db, MONK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060103, target=Ref(player=1, shikigami=1))
    assert pb.shikigami[1].health == 5
    assert game._has_keyword(pb.shikigami[1], "enraged")

    F.play(game, 0, 10060106)
    game.deal_to_shikigami(Ref(player=1, shikigami=2), 1,
                           Ref(player=0, shikigami=0))
    game._drain_queue()
    assert game._has_keyword(pb.shikigami[2], "enraged")
    F.pass_turns(game, 2)
    game.deal_to_shikigami(Ref(player=1, shikigami=3), 1,
                           Ref(player=0, shikigami=0))
    game._drain_queue()
    assert not game._has_keyword(pb.shikigami[3], "enraged")


def test_player_combat_redirect_then_damage_reduction(pack06_db):
    game = _game(pack06_db, MONK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060104)
    monk = pa.shikigami[0]
    monk.base_health = monk.health = 20
    pa.shield = 2
    game.deal_to_player(0, 5, Ref(player=1, shikigami=1), kind="combat")
    game._drain_queue()
    assert pa.health == 30
    assert monk.health == 18  # 牌手护甲吸收 2，转移 3，再减伤 1
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, None)
    game._drain_queue()
    assert monk.health == 16


def test_other_friendly_character_damage_redirect(pack06_db):
    game = _game(pack06_db, MONK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    F.play(game, 0, 10060107)
    monk = pa.shikigami[0]
    monk.base_health = monk.health = 30
    game.deal_to_shikigami(Ref(player=0, shikigami=1), 3, None)
    game.deal_to_player(0, 4, None)
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 2, None)
    game._drain_queue()
    assert pa.shikigami[1].health == 6
    assert pa.health == 30
    assert monk.health == 21


@pytest.mark.parametrize("taken,enhance", [(19, 2), (20, 6)])
def test_damage_taken_threshold_snapshot_tiers(pack06_db, taken, enhance):
    game = _game(pack06_db, MONK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    monk = pa.shikigami[0]
    monk.base_health = monk.health = 30
    game.deal_to_shikigami(Ref(player=0, shikigami=0), taken, None)
    game._drain_queue()
    card = F.give(game, 0, 10060108)
    # 真实版本定义参与生成与使用两次装配。
    game._materialize(pa, card, pack06_db.cards[card.id])
    _play(game, 10060108, card=card)
    assert monk.form.mods["enhance"] == enhance
    pb.shikigami[1].base_health = pb.shikigami[1].health = 1
    game.deal_to_shikigami(Ref(player=1, shikigami=1), 1,
                           Ref(player=0, shikigami=0))
    game._drain_queue()
    assert pb.shikigami[1].defeated
    assert pb.health == 30 - enhance


@pytest.mark.parametrize("awaken", [False, True])
def test_defeat_revive_invocation_and_awaken_attack(pack06_db, awaken):
    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    if awaken:
        F.play(game, 0, 10060208)
    cat = pa.shikigami[0]
    cat.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()
    assert cat.in_play
    assert len(cat.invocations) == 1
    assert pb.health == (26 if awaken else 30)


def test_invocation_count_combat_and_form_snapshots(pack06_db):
    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    _attach(game, "九命", count=2)
    F.play(game, 0, 10060201)
    assert pb.health == 24  # 3 基础 +1 战斗牌 +2 增强
    assert pa.shikigami[0].temp_power == 0  # 条件战力同样于战斗后清除
    F.play(game, 0, 10060202)
    assert (pa.shikigami[0].base_power, pa.shikigami[0].base_health) == (5, 4)


def test_turn_end_detach_and_combat_ally_defeat(pack06_db):
    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    _attach(game, "九命", count=2)
    F.play(game, 0, 10060203)
    F.pass_turns(game, 1)
    assert len(pa.shikigami[0].invocations) == 1

    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2, 1: 1})
    F.play(game, 0, 10060204)
    pa.shikigami[1].health = 0
    pa.combat_index = 1
    game.check_defeated(Ref(player=0, shikigami=1))
    game._drain_queue()
    assert pa.combat_index == 0 and pa.shikigami[1].in_play
    assert len(pa.shikigami[0].invocations) == 1

    summon_def = pack06_db.shikigami[10030399]
    pa.shikigami.append(ShikigamiState(
        id=summon_def.id, kind="summon", faction=summon_def.faction,
        perm_faction=summon_def.faction, level=1, base_power=1, base_health=1, health=1,
    ))
    pa.combat_index = len(pa.shikigami) - 1
    summon = pa.shikigami[-1]
    summon.health = 0
    game.check_defeated(Ref(player=0, shikigami=pa.combat_index))
    game._drain_queue()
    assert summon.despawned and summon.defeated
    assert pa.combat_index == 0
    assert len(pa.shikigami[0].invocations) == 2


def test_response_defeat_revive_followup_immunity(pack06_db):
    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    pa.orb = pb.orb = 9
    attacker = pb.shikigami[1]
    attacker.base_power = 10
    attacker.base_health = attacker.health = 20  # 确保首次交战反杀九命猫，而攻击者存活
    pa.combat_index = 0
    F.give(game, 0, 10060205)
    game.state.active = 1
    pb.assaults_left = 1
    game.apply({"op": "assault", "index": 1})
    assert pa.shikigami[0].in_play
    assert pa.shikigami[0].health == pa.shikigami[0].max_health  # 追加攻击免疫反击
    assert attacker.health == 13  # 首次反击 4（含响应战力）+ 追加攻击 3
    assert pb.quest_counts.get("attack", 0) == 1
    assert pa.quest_counts.get("attack", 0) == 1  # 追加攻击归属九命猫一方
    assert 10060205 in [c.id for c in pa.graveyard]


def test_pre_battle_attack_real_combat_card(pack06_db):
    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    target = pb.shikigami[1]
    target.base_power = 0
    target.base_health = target.health = 20
    pb.shikigami[0].base_power = 0
    F.play(game, 0, 10060206, target=Ref(player=1, shikigami=1))
    assert target.health == 12  # 前置 3，原战斗 3+2


def test_no_revive_play_gate_and_rebirth_sequence(pack06_db):
    game = _game(pack06_db, CAT_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    card = F.give(game, 0, 10060207)
    with pytest.raises(IllegalAction):
        _play(game, 10060207, card=card)
    removed = F.give(game, 0, 10060201)
    _attach(game, "九命", count=5)
    game._drain_queue()
    cat = pa.shikigami[0]
    assert cat.defeated and not game._can_revive(cat)
    assert card in pa.hand and removed not in pa.hand
    _play(game, 10060207, card=card)
    assert cat.in_play and game._can_revive(cat)
    assert len(cat.invocations) == 2
    assert (cat.perm_power, cat.perm_health) == (1, 1)
    assert cat.one_shot_keywords.count("haste") == 1
    generated = [c for c in pa.hand if c.generated]
    assert len(generated) == 2
    assert all(pack06_db.cards[c.id].card_type == "combat" for c in generated)


@pytest.mark.parametrize("awaken", [False, True])
def test_second_faction_card_before_play_and_awaken(pack06_db, awaken):
    game = _game(pack06_db, FIRE_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1})
    pa.shikigami[1].faction = "红莲"
    if awaken:
        F.play(game, 0, 10060306)
        assert (pa.shikigami[1].ext["dyn_power"], pa.shikigami[1].ext["dyn_health"]) == (1, 1)
    else:
        F.play(game, 0, 10060301)
    assert (pa.shikigami[0].temp_power, pa.shikigami[0].temp_health) == (0, 0)
    F.play(game, 0, 10010201)
    assert (pa.shikigami[0].temp_power, pa.shikigami[0].temp_health) == (1, 1)


@pytest.mark.parametrize("awaken_id,team,faction,ally_index", [
    (10060306, FIRE_TEAM, "红莲", 1),
    (10060403, FOX_TEAM, "紫岩", 3),
])
def test_awakened_faction_aura_follows_revive_and_faction(
        pack06_db, awaken_id, team, faction, ally_index):
    game = _game(pack06_db, team)
    own, _ = F.battle_setup(game, {0: 3, ally_index: 1})
    other = own.shikigami[ally_index]
    other.faction = faction

    F.play(game, 0, awaken_id)
    assert (other.perm_power, other.perm_health) == (0, 0)
    assert (other.temp_power, other.temp_health) == (0, 0)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)

    other.defeated = True
    game._refresh_stat_auras()
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (0, 0)
    game._revive(own, 0, ally_index)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)

    other.faction = "紫岩" if faction == "红莲" else "红莲"
    game._refresh_stat_auras()
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (0, 0)
    other.faction = faction
    game._refresh_stat_auras()
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)

    F.play(game, 0, awaken_id)
    auras = [a for a in own.ext["stat_auras"] if a.get("kind") == "friendly_faction"]
    assert len(auras) == 1
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)


def test_assault_boost_transfer_to_combat_card(pack06_db):
    game = _game(pack06_db, FIRE_TEAM)
    pa, pb = F.battle_setup(game)
    pa.orb = 1
    pa.assault_boosts.append({"power": 2, "shield": 3})
    pa.ext["boost_keyword"] = "piercing"
    card = F.give(game, 0, 10060301)
    assert game._fast_applies(pa, pack06_db.cards[card.id], card)
    _play(game, 10060301, card=card)
    assert pa.fast_used and pa.orb == 1
    assert pa.assault_boosts == [] and "boost_keyword" not in pa.ext
    assert pa.shikigami[0].shield == 3
    assert pb.health == 26


def test_power_threshold_aura_and_all_faction_hunt(pack06_db):
    game = _game(pack06_db, FIRE_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2, 1: 1})
    F.play(game, 0, 10060302)
    assert pa.shikigami[0].eff_power == 3
    pa.shikigami[1].temp_power = 5
    game._refresh_stat_auras()
    assert pa.shikigami[0].eff_power == 6
    for shiki in pa.shikigami:
        shiki.faction = "红莲"
    F.play(game, 0, 10060303, target=Ref(player=0, shikigami=1))
    assert game._has_keyword(pa.shikigami[1], "hunt")
    assert pa.shikigami[1].temp_power == 8


@pytest.mark.parametrize("cid,team,stat", [
    (10060304, FIRE_TEAM, "power"),
    (10060406, FOX_TEAM, "health"),
])
def test_field_entry_and_turn_start_stat_maximum(pack06_db, cid, team, stat):
    game = _game(pack06_db, team)
    pa, pb = F.battle_setup(game, levels={0: 2})
    if stat == "power":
        pa.shikigami[0].temp_power = 5
        pb.shikigami[0].temp_power = 5
    else:
        for player in (pa, pb):
            for i, shiki in enumerate(player.shikigami):
                shiki.health = 5 if i == 0 else 1
    before = len(pa.hand)
    F.play(game, 0, cid)
    assert len(pa.hand) == before + 1
    game.emit("on_turn_start", player=0)
    game._drain_queue()
    assert len(pa.hand) == before + 2
    game.state.active = 1
    game.emit("on_turn_start", player=1)
    game._drain_queue()
    assert len(pa.hand) == before + 2


@pytest.mark.parametrize("cid,team,faction,expected", [
    (10060305, FIRE_TEAM, "红莲", 6),
    (10060407, FOX_TEAM, "紫岩", 10),
])
def test_other_alive_faction_form_snapshot(pack06_db, cid, team, faction, expected):
    game = _game(pack06_db, team)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    for i in (1, 2, 3):
        pa.shikigami[i].faction = faction
    pa.shikigami[2].defeated = True
    F.play(game, 0, cid)
    assert (pa.shikigami[0].base_power, pa.shikigami[0].base_health) == (expected, expected)
    pa.shikigami[2].defeated = False
    game._refresh_stat_auras()
    assert pa.shikigami[0].base_power == expected  # 使用时快照，不随之后局面变化


def test_faction_alive_count_basic_boost(pack06_db):
    game = _game(pack06_db, FIRE_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    for i in (1, 2, 3):
        pa.shikigami[i].faction = "红莲"
    pa.shikigami[3].defeated = True
    F.play(game, 0, 10060307)
    assert pa.assault_boosts[-1]["power"] == 6
    assert pa.assault_boosts[-1]["shield"] == 6


def test_form_snapshot_stats_and_keywords_include_defeated(pack06_db):
    assert pack06_db.cards[10060308].effects.steps[0].model_extra["copy_keywords"] == [
        "haste", "piercing", "combo", "remote", "initiative", "direct", "hunt",
        "pierce", "unyielding", "critical", "lethal", "lifesteal", "veil", "barrier",
    ]
    game = _game(pack06_db, FIRE_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1})
    ally = pa.shikigami[1]
    ally.faction = "红莲"
    ally.temp_power = 2
    ally.perm_keywords.extend(["haste", "critical"])
    defeated = pa.shikigami[2]
    defeated.faction = "红莲"
    defeated.defeated = True
    defeated.perm_power = 4
    pa.shikigami[3].temp_power = 20
    F.play(game, 0, 10060308)
    fire = pa.shikigami[0]
    assert (fire.base_power, fire.base_health) == (13, 13)
    assert fire.one_shot_keywords.count("haste") == 1
    assert "haste" not in fire.perm_keywords
    assert "critical" in fire.keywords


@pytest.mark.parametrize("awaken", [False, True])
def test_other_faction_card_played_and_awaken(pack06_db, awaken):
    game = _game(pack06_db, FOX_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 3: 1})
    pa.shikigami[3].faction = "紫岩"
    if awaken:
        F.play(game, 0, 10060403)
        assert (pa.shikigami[3].ext["dyn_power"], pa.shikigami[3].ext["dyn_health"]) == (1, 1)
    else:
        F.play(game, 0, 10060401)
    assert pa.shikigami[0].temp_health == 0
    F.play(game, 0, 10010401)
    assert pa.shikigami[0].temp_health == 1


def test_combat_heal_overheal_power(pack06_db):
    game = _game(pack06_db, FOX_TEAM)
    pa, pb = F.battle_setup(game)
    F.play(game, 0, 10060401)
    assert pa.shikigami[0].temp_power == 2
    assert pa.shikigami[0].health == pa.shikigami[0].max_health
    assert pb.health == 26


def test_choice_method_heal_and_field_pick(pack06_db):
    game = _game(pack06_db, FOX_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 1, 1: 1})
    pa.shikigami[1].health = 5
    _play(game, 10060402, target=Ref(player=0, shikigami=1), method="heal")
    assert pa.shikigami[1].health == 6
    assert pa.shikigami[1].shield == 2

    game = _game(pack06_db, FOX_TEAM)
    pa, pb = F.battle_setup(game)
    _summon(game, 0, 10060406, 2)
    _summon(game, 1, 10060406, 2)
    _play(game, 10060402, method="field")
    pending = game.state.pending_choice
    assert pending is not None and pending["kind"] == "field_pick"
    assert len(pending["options"]) == 2
    choice = next(x for x in pending["options"] if x.startswith("1:"))
    game.apply({"op": "choose", "player": 0, "choice": choice})
    assert pa.fields[0].intensity == 2
    assert pb.fields[0].intensity == 5
    assert game.state.pending_choice is None


def test_combat_damage_fragile_and_self_shield(pack06_db):
    game = _game(pack06_db, FOX_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060404)
    game.deal_to_shikigami(Ref(player=1, shikigami=1), 2,
                           Ref(player=0, shikigami=0), kind="combat")
    game._drain_queue()
    assert pb.shikigami[1].shield == -3
    assert pa.shikigami[0].shield == 3
    game.deal_to_player(1, 2, Ref(player=0, shikigami=0), kind="combat")
    game._drain_queue()
    assert pb.shield == -3
    assert pa.shikigami[0].shield == 6


def test_revive_move_all_faction_bonus(pack06_db):
    game = _game(pack06_db.at_date(20210422), FOX_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2, 1: 1})
    for shiki in pa.shikigami:
        shiki.faction = "紫岩"
    ally = pa.shikigami[1]
    ally.health = 0
    game.check_defeated(Ref(player=0, shikigami=1))
    F.play(game, 0, 10060405, target=Ref(player=0, shikigami=1))
    assert ally.in_play and pa.combat_index == 1
    assert (ally.temp_power, ally.temp_health) == (1, 1)


def test_stackable_game_aura_permanent_faction_buffs(pack06_db):
    game = _game(pack06_db, FOX_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 2: 1})
    pa.shikigami[2].faction = "紫岩"
    pa.shikigami[2].health = 0
    game.check_defeated(Ref(player=0, shikigami=2))
    F.play(game, 0, 10060408)
    F.play(game, 0, 10060408)
    F.pass_turns(game, 1)
    assert len(pa.auras) == 2
    assert (pa.shikigami[2].perm_power, pa.shikigami[2].perm_health) == (2, 2)
    assert (pa.shikigami[0].perm_power, pa.shikigami[0].perm_health) == (2, 2)
    assert (pa.shikigami[1].perm_power, pa.shikigami[1].perm_health) == (0, 0)


def test_form_full_heal_on_both_turn_ends(pack06_db):
    """心经真实 YAML：结附后在己方与敌方回合结束均恢复全部生命。"""
    game = _game(pack06_db, MONK_TEAM)
    player, _enemy = F.battle_setup(game)
    F.play(game, 0, 10060102)
    monk = player.shikigami[0]

    for _ in range(2):
        monk.health = 1
        game.apply({"op": "end_turn"})
        assert monk.health == monk.max_health
