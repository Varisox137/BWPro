"""四相琉璃已落地式神的真实 YAML 数据接线测试。"""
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
GLASS = 100605
SNOW = 100606
MASK = 100607
EGUI = 100608
ASURA = 100609
MONK_TEAM = [MONK, 100102, 100103, 100104]
CAT_TEAM = [CAT, 100102, 100103, 100104]
FIRE_TEAM = [FIRE, 100102, 100101, 100103]
FOX_TEAM = [FOX, 100102, 100103, 100104]
GLASS_TEAM = [GLASS, 100102, 100103, 100104]
SNOW_TEAM = [SNOW, 100102, 100103, 100104]
MASK_TEAM = [MASK, 100101, 100103, 100115]
MASK_RESPONSE_TEAM = [MASK, 100120, 100103, 100115]
MASK_HIGEKIRI_TEAM = [MASK, 100409, 100101, 100103]
EGUI_TEAM = [EGUI, 100102, 100103, 100104]
ASURA_TEAM = [ASURA, 100102, 100103, 100104]
FACTION_METHODS = [("hl", "红莲", "#hl"), ("zy", "紫岩", "#zy"),
                   ("ql", "青岚", "#ql"), ("cy", "苍叶", "#cy")]
HAND_KEYWORDS = [
    "haste", "piercing", "combo", "remote", "initiative", "direct", "hunt",
    "pierce", "unyielding", "critical", "lethal", "lifesteal", "veil", "barrier",
]


@pytest.fixture
def pack06_db():
    return CardDatabase.load("db").at_date(DATE)


def _game(db, team):
    return F.mk_game(db, team=team, check_deck=False)


def _asura_game(date=20210526):
    return _game(CardDatabase.load("db").at_date(date), ASURA_TEAM)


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

    pb.orb = 9
    pb.shikigami[0].level = 2
    game.state.active = 1
    F.play(game, 1, 10060104)  # 敌方同名形态不给己方额外减伤，双方各只减自己的 1
    game.state.active = 0
    enemy_monk = pb.shikigami[0]
    enemy_monk.base_health = enemy_monk.health = 20
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, None)
    game.deal_to_shikigami(Ref(player=1, shikigami=0), 3, None)
    game._drain_queue()
    assert monk.health == 14
    assert enemy_monk.health == 18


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
    assert cat.perm_keywords.count("permanent_haste") == 1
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


@pytest.mark.parametrize("awaken_id,team,faction,ally_index,base_health", [
    (10060306, FIRE_TEAM, "红莲", 1, 6),
    (10060403, FOX_TEAM, "紫岩", 3, 4),
])
def test_awakened_faction_aura_follows_revive_and_faction(
        pack06_db, awaken_id, team, faction, ally_index, base_health):
    game = _game(pack06_db, team)
    own, _ = F.battle_setup(game, {0: 3, ally_index: 1})
    other = own.shikigami[ally_index]
    other.faction = faction
    other.health = 1

    F.play(game, 0, awaken_id)
    assert (other.perm_power, other.perm_health) == (0, 0)
    assert (other.temp_power, other.temp_health) == (0, 0)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)
    assert (other.health, other.max_health) == (2, base_health + 1)

    game._refresh_stat_auras()  # 稳定状态的重复刷新不得重复增加当前生命
    assert other.health == 2
    other.defeated = True
    game._refresh_stat_auras()
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (0, 0)
    assert other.health == 2  # 离场只失去上限；当前生命由新上限钳制
    game._revive(own, 0, ally_index)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)
    assert other.health == base_health + 1

    other.faction = "紫岩" if faction == "红莲" else "红莲"
    game._refresh_stat_auras()
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (0, 0)
    assert other.health == base_health
    other.faction = faction
    game._refresh_stat_auras()
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)
    assert other.health == base_health + 1

    F.play(game, 0, awaken_id)
    auras = [a for a in own.ext["stat_auras"] if a.get("kind") == "friendly_faction"]
    assert len(auras) == 1
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)
    assert other.health == base_health + 1  # 重复觉醒登记不重复加血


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


@pytest.mark.parametrize("awaken", [False, True])
def test_other_faction_card_played_power_and_awakened_aura(pack06_db, awaken):
    """净琉璃基础/觉醒在使用其他苍叶牌后获得本回合力量，觉醒光环持续修饰其他苍叶。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 3, 1: 1})
    ally = pa.shikigami[1]
    ally.faction = "苍叶"
    if awaken:
        F.play(game, 0, 10060506)
        assert (ally.ext["dyn_power"], ally.ext["dyn_health"]) == (1, 1)
    else:
        F.play(game, 0, 10060501)
    assert pa.shikigami[0].temp_power == 0  # 自己的牌不触发

    F.play(game, 0, 10010201)
    assert pa.shikigami[0].temp_power == 1
    F.pass_turns(game, 1)
    assert pa.shikigami[0].temp_power == 0  # 半回合窗口在任一下一回合开始清除


def test_hand_luck_enhance_dedupes_current_keywords(pack06_db, monkeypatch):
    """明澈每张手牌独立增强；外来关键词从当前池剔除，池空仍逐次增加力量。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, _pb = F.battle_setup(game)
    first = F.give(game, 0, 10060502)
    second = F.give(game, 0, 10060502)
    pa.card_auras.append({"shikigami": GLASS, "keywords": ["haste"]})
    pools = []

    def choose(pool):
        pools.append([tier["key"] for tier in pool])
        return pool[0] if len(pools) == 1 else pool[-1]

    monkeypatch.setattr(game.rng, "choice", choose)
    game.emit("on_luck_success", judge=0)
    game._drain_queue()

    assert len(pools) == 2
    assert all("haste" not in pool for pool in pools)
    assert first.mods["enhance"] == second.mods["enhance"] == 1
    assert first.mods["keywords_add"] != second.mods["keywords_add"]
    assert game._card_keywords(pa, pack06_db.cards[first.id], first) >= {"haste"}

    pa.card_auras.clear()
    full = F.give(game, 0, 10060502)
    full.mods["keywords_add"] = list(HAND_KEYWORDS)
    game.emit("on_luck_success", judge=0)
    game.emit("on_luck_success", judge=0)
    game._drain_queue()
    assert full.mods["enhance"] == 2
    assert full.mods["keywords_add"] == HAND_KEYWORDS


@pytest.mark.parametrize("all_faction", [False, True])
def test_conditional_effect_damage_and_piercing(pack06_db, all_faction):
    """启示全苍叶时同一段效果伤害由 3 增至 4 并贯通，非全苍叶不贯通。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, pb = F.battle_setup(game)
    if all_faction:
        for shiki in pa.shikigami:
            shiki.faction = "苍叶"
    target = pb.shikigami[1]
    if all_faction:
        target.base_health = target.health = 2

    F.play(game, 0, 10060503, target=Ref(player=1, shikigami=1))

    if all_faction:
        assert target.defeated and pb.health == 28  # 4 点贯通，溢出 2
    else:
        assert target.health == 3 and pb.health == 30


@pytest.mark.parametrize("cid,team,faction,expected", [
    (10060501, GLASS_TEAM, "苍叶", (5, 5)),
    (10060604, SNOW_TEAM, "青岚", (5, 6)),
])
def test_other_alive_faction_power_only_form_snapshot(
        pack06_db, cid, team, faction, expected):
    """无染/画境苏生仅按其他未气绝同派系式神数量固化力量，生命保持各自白字。"""
    game = _game(pack06_db, team)
    pa, _pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    for index in (1, 2, 3):
        pa.shikigami[index].faction = faction
    pa.shikigami[2].defeated = True

    F.play(game, 0, cid)
    assert (pa.shikigami[0].base_power, pa.shikigami[0].base_health) == expected


def test_field_damage_boost_any_kind_and_both_players(pack06_db):
    """琉璃光境只看当前来源为己方苍叶式神，任意伤害类型与双方牌手均 +1。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060504)
    source = Ref(player=0, shikigami=0)

    game.deal_to_player(0, 2, source)
    game._drain_queue()
    assert pa.health == 27
    game.deal_to_player(1, 2, source, kind="combat")
    game._drain_queue()
    assert pb.health == 27

    pa.shikigami[0].faction = "红莲"
    game.deal_to_player(1, 2, source)
    game._drain_queue()
    assert pb.health == 25

    pb.orb = 9
    pb.shikigami[0].level = 2
    game.state.active = 1
    F.play(game, 1, 10060504)  # 敌方同名牌不修饰己方来源，双方各只计自己的 +1
    game.state.active = 0
    pa.shikigami[0].faction = "苍叶"
    game.deal_to_player(1, 2, source)
    game._drain_queue()
    assert pb.health == 22
    game.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    game._drain_queue()
    assert pa.health == 24


def test_countdown_luck_reduction_and_direct_attack(pack06_db):
    """双生运势成功减倒计时；归零攻击带一次性直击，越过敌方战斗区。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060505)
    shiki = pa.shikigami[0]
    assert shiki.countdown == 3

    game.emit("on_luck_success", judge=0)
    game._drain_queue()
    assert shiki.countdown == 2
    shiki.countdown = 1
    F.move(game, 1, 0)
    defender_health = pb.shikigami[0].health
    F.pass_turns(game, 2)

    assert pb.health == 24  # 形态 6 力量直击牌手
    assert pb.shikigami[0].health == defender_health
    assert shiki.countdown == 3


def test_countdown_resets_before_zero_effect(pack06_db, monkeypatch):
    """原版顺序：双生归零块发起攻击前，倒计时已经重置并刷新为 3。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060505)
    shiki = pa.shikigami[0]
    shiki.countdown = 0
    seen = []

    def capture(_ref, _shiki, **_kwargs):
        seen.append(shiki.countdown)
        return True

    monkeypatch.setattr(game, "_resolve_combat", capture)
    game._countdown_zero(0, 0)
    assert seen == [3]


def test_countdown_reentry_loop_is_capped(pack06_db, monkeypatch):
    """原版先重置顺序下，双生 + 萌即正义 + 三乱流仍须在专限处安全终止。"""
    game = _game(pack06_db, [GLASS, 100117, 100101, 100102])
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 3, 2: 3, 3: 3})
    pb.health = 999
    for shiki in pb.shikigami:
        shiki.base_power = 0
    F.play(game, 0, 10011707)
    F.play(game, 0, 10060505)
    for _ in range(3):
        _summon(game, 0, 10050507, 5)  # 判定者即己方净琉璃，覆盖真正的递归链
    calls = []
    original = game._resolve_combat

    def counted(*args, **kwargs):
        calls.append(args)
        return original(*args, **kwargs)

    monkeypatch.setattr(game, "_resolve_combat", counted)
    monkeypatch.setattr("core.engine.MAX_EVENT_CHAIN", 4)
    game.apply({"op": "assault", "index": 0})
    assert 1 <= len(calls) <= 5
    assert pa.shikigami[0].countdown == 3
    assert not game.queue


def test_continuous_direct_grant_survives_attack(pack06_db):
    """暗羽授予所有己方式神持续直击，攻击后不移除，也不攻击交战式神。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    F.play(game, 0, 10060507)
    assert all(game._has_keyword(shiki, "direct") for shiki in pa.shikigami)

    F.move(game, 1, 0)
    defender_health = pb.shikigami[0].health
    game.apply({"op": "assault", "index": 0})
    assert pb.health == 28
    assert pb.shikigami[0].health == defender_health
    assert game._has_keyword(pa.shikigami[0], "direct")


def test_random_order_effect_attacks_then_combat_card(pack06_db, monkeypatch):
    """净琉璃让其他苍叶各攻击一次，本牌来源只执行最后的正常战斗。"""
    game = _game(pack06_db, GLASS_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    pa.shikigami[1].faction = pa.shikigami[2].faction = "苍叶"
    pa.shikigami[3].faction = "红莲"
    monkeypatch.setattr(game.rng, "shuffle", lambda values: values.reverse())
    attackers = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name == "on_before_assault":
            attackers.append(payload["attacker"].shikigami)
        return original_emit(name, **payload)

    game.emit = record_emit
    F.play(game, 0, 10060508)

    assert attackers == [2, 1, 0]
    assert pb.health == 24  # 两次其他苍叶效果攻击 + 来源最后一次正常战斗
    for index in (0, 1, 2):
        assert any(entry.get("kind") == "combat_damage"
                   for entry in pa.shikigami[index].immunities)
    assert not pa.shikigami[3].immunities


@pytest.mark.parametrize("awaken", [False, True])
def test_second_faction_card_projectile_precedes_effect_and_awaken(pack06_db, awaken):
    """樱雪姬基础/觉醒在使用前第二张青岚牌投射 2，早于该牌眩晕；觉醒光环另生效。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1})
    ally = pa.shikigami[1]
    ally.faction = "青岚"
    if awaken:
        F.play(game, 0, 10060606)
        assert (ally.ext["dyn_power"], ally.ext["dyn_health"]) == (1, 1)
        pa.ext["faction_card_use_turn"].clear()
    F.play(game, 0, 10060603)  # 非全青岚：只抽牌，作为第一张
    game.history.clear()

    F.play(game, 0, 10060601, target=Ref(player=1, shikigami=1))

    assert pb.health == 28
    assert pb.shikigami[1].is_stunned
    assert game.history.index("on_player_damaged") < game.history.index("on_stun")


def test_stun_generate_and_token_damage(pack06_db):
    """意临眩晕任一式神并生成俱利伽罗丸；衍生牌瞬发且只伤害眩晕敌方式神。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, pb = F.battle_setup(game)
    F.play(game, 0, 10060601, target=Ref(player=1, shikigami=1))
    token = next(card for card in pa.hand if card.id == 10060651)
    assert pb.shikigami[1].is_stunned and token.generated
    pb.shikigami[2].stuns.append({"kind": "normal", "turn": pb.turn_count})
    wounded = [pb.shikigami[1].health, pb.shikigami[2].health]
    healthy = pb.shikigami[3].health
    pa.orb = 0

    _play(game, 10060651, card=token)

    assert pa.fast_used and pa.orb == 0
    assert pb.shikigami[1].health == wounded[0] - 2
    assert pb.shikigami[2].health == wounded[1] - 2
    assert pb.shikigami[3].health == healthy


def test_spell_before_play_energy_and_form_leave_inheritance(pack06_db):
    """窥秘之瞳法术使用前充能、回合末支付 4 投射眩晕；形态离场能量保留并继承。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, pb = F.battle_setup(game)
    F.play(game, 0, 10060602)
    shiki = pa.shikigami[0]
    assert game._has_keyword(shiki, "charge")

    F.play(game, 0, 10060601, target=Ref(player=1, shikigami=1))
    assert shiki.energy == 1
    shiki.energy = 4
    F.move(game, 1, 2)
    game.apply({"op": "end_turn"})
    assert shiki.energy == 0 and pb.shikigami[2].is_stunned

    game.state.active = 0
    shiki.energy = 3
    game._destroy_form(pa, 0, "测试")
    assert shiki.energy == 3 and not game._has_keyword(shiki, "charge")
    F.play(game, 0, 10060602)
    assert shiki.energy == 3 and game._has_keyword(shiki, "charge")


def test_divine_before_draw_all_faction(pack06_db):
    """勾勒全青岚时先挂起占卜 3，作答后才抽两张；其他局面直接抽两张。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 2})
    for shiki in pa.shikigami:
        shiki.faction = "青岚"
    before = len(pa.hand) + 1  # 计入即将给出的勾勒

    F.play(game, 0, 10060603)
    pending = game.state.pending_choice
    assert pending is not None and pending["kind"] == "divine" and pending["count"] == 3
    assert len(pa.hand) == before - 1
    game.apply({"op": "choose", "player": 0, "confirm": True,
                "placements": [{"uid": uid, "zone": "top"} for uid in pending["options"]]})
    assert game.state.pending_choice is None
    assert len(pa.hand) == before + 1


def test_second_faction_card_field_draw_on_both_turns(pack06_db):
    """红染之樱只统计控制者每回合青岚牌，双方回合均可在第二张时抽牌且可叠加。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060605)
    F.play(game, 0, 10060605)
    pa.hand.clear()  # 隔离手牌上限，只观察本测试直接发牌与幻境抽牌
    expected = len(pa.hand)

    for active in (0, 1):
        game.state.active = active
        for count in (1, 2):
            card = F.give(game, 0, 10060603)
            game.emit("on_before_card_play", player=0, card=card, card_type="spell",
                      shikigami=SNOW, card_faction="青岚", faction_use_count=count)
            game._drain_queue()
        expected += 4  # 两张测试手牌 + 两个幻境各抽一张
        assert len(pa.hand) == expected


def test_random_stun_then_destroy_all_stunned(pack06_db, monkeypatch):
    """写意先随机眩晕一个敌方式神，再消灭双方所有当前眩晕式神。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 3: 1})
    pa.shikigami[3].stuns.append({"kind": "normal", "turn": pa.turn_count})
    pb.shikigami[2].stuns.append({"kind": "normal", "turn": pb.turn_count})
    monkeypatch.setattr(game.rng, "sample", lambda pool, count: list(pool)[:count])

    F.play(game, 0, 10060607)

    assert pb.shikigami[0].defeated and pb.shikigami[2].defeated
    assert pa.shikigami[3].defeated
    assert pa.shikigami[0].in_play and pb.shikigami[1].in_play


def test_field_combat_immunity_and_dynamic_faction_stun(pack06_db):
    """山之石雪之雫只在己方回合按当前青岚派系免疫战斗伤害并眩晕受伤角色。"""
    game = _game(pack06_db, SNOW_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    F.play(game, 0, 10060608)
    source = pa.shikigami[0]
    source.faction = "青岚"
    ally = pa.shikigami[1]
    ally.faction = "青岚"

    game.deal_to_shikigami(Ref(player=1, shikigami=1), 2, Ref(player=0, shikigami=0),
                           kind="combat")
    game._drain_queue()
    assert pb.shikigami[1].is_stunned
    game.deal_to_player(1, 2, Ref(player=0, shikigami=0), kind="combat")
    game._drain_queue()
    assert pb.is_stunned

    game.state.active = 1
    game.deal_to_shikigami(Ref(player=0, shikigami=1), 2, Ref(player=1, shikigami=0),
                           kind="combat")
    game._drain_queue()
    assert ally.health == ally.max_health - 2


def test_field_combat_immunity_after_armor_barrier_and_visual_order(pack06_db):
    """山之石雪之雫走真实免疫：护甲/屏障先结算，免疫呈现随后；屏障未消耗免疫不得残留。"""
    for protection in ("shield", "barrier"):
        game = _game(pack06_db, SNOW_TEAM)
        pa, pb = F.battle_setup(game, levels={0: 3, 1: 1})
        F.play(game, 0, 10060608)
        pa.hand.clear()
        pb.hand.clear()  # 排除镜像卡组中响应牌对反击次序的干扰
        ally = pa.shikigami[1]
        ally.faction = "青岚"
        if protection == "shield":
            ally.shield = 2
        else:
            ally.one_shot_keywords.append("barrier")
        pb.shikigami[0].base_power = 5
        F.move(game, 1, 0)  # 让攻击交战并吃到 5 点反击，而非直击牌手
        game.state.timeline.clear()

        game.apply({"op": "assault", "index": 1})

        assert ally.health == ally.max_health
        assert ally.immunities == [{"kind": "combat_damage", "turn": game.state.turn}]
        # 己方回合内持续有效，不是一次性消耗；提前终止的屏障事件也保留至回合边界。
        if protection == "shield":
            assert ally.shield == 0
            armor = next(i for i, entry in enumerate(game.state.timeline)
                         if entry.get("v") == "stat" and entry.get("p") == 0
                         and entry.get("s") == 1 and entry.get("r", {}).get("shield") == 0
                         and str(entry.get("g", "")).endswith(":shield"))
            immune = next(i for i, entry in enumerate(game.state.timeline)
                          if entry.get("v") == "immune" and entry.get("p") == 0
                          and entry.get("s") == 1)
            assert armor < immune
        else:
            assert "barrier" not in ally.one_shot_keywords
            assert any(entry.get("v") == "damage" and entry.get("amount") == 0
                       and entry.get("p") == 0 and entry.get("s") == 1
                       for entry in game.state.timeline)
            assert not any(entry.get("v") == "immune" and entry.get("p") == 0
                           and entry.get("s") == 1 for entry in game.state.timeline)

            F.pass_turns(game, 1)  # 真实推进回合号，己方法术免疫随回合过期
            pb.assaults_left = 1
            pb.orb = 1
            pb.shikigami[0].stuns.clear()
            game.apply({"op": "assault", "index": 0})
            assert ally.health == ally.max_health - 5  # 上回合屏障后无免疫残留


@pytest.mark.parametrize("cid,permanent", [
    (10060701, False), (10060703, False), (10060707, True),
])
@pytest.mark.parametrize("method,faction,code", FACTION_METHODS)
def test_four_faction_play_methods(pack06_db, cid, permanent, method, faction, code):
    """新生双面/幻化万象/觉醒均须先选四个有色派系方式；只有新生双面再选式神。"""
    game = _game(pack06_db, MASK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    card = F.give(game, 0, cid)
    cdef = pack06_db.cards[cid]
    assert [(m.id, m.text, m.required) for m in cdef.methods] == [
        (mid, f"变为{mark}派系", True) for mid, _faction, mark in FACTION_METHODS
    ]
    option = next(x for x in game.usage_options(0, card) if x["id"] == method)
    assert option["label"] == f"变为{code}派系" and option["ok"]
    target = Ref(player=1, shikigami=1) if cid == 10060701 else None
    selected = next(m for m in cdef.methods if m.id == method)
    if target is None:
        assert selected.target is None
    else:
        assert selected.target.kind == "choose" and selected.target.pool == "any_shikigami"
    before = len(pa.hand)
    changed = pb.shikigami[1] if target is not None else pa.shikigami[0]
    original = changed.perm_faction

    _play(game, cid, target=target, method=method, card=card)

    assert changed.faction == faction
    assert changed.perm_faction == (faction if permanent else original)
    assert len(pa.hand) == (before if cid == 10060701 else before - 1)


@pytest.mark.parametrize("actual_faction", ["青岚", "红莲"])
def test_combat_card_faction_condition_after_response_swap(pack06_db, actual_faction):
    """心生七面在响应把牌手换成实际式神后判定：同派系必杀，不同派系免疫反击。"""
    game = _game(pack06_db, MASK_RESPONSE_TEAM)
    pa, pb = F.battle_setup(game)
    defender = pb.shikigami[1]
    defender.level = 2
    defender.faction = actual_faction
    pb.orb = 9
    F.give(game, 1, 10012006)  # 甜蜜的负担：响应攻击牌手，换成跳跳弟弟

    F.play(game, 0, 10060702)

    assert any(card.id == 10012006 for card in pb.graveyard)
    if actual_faction == "青岚":
        assert defender.defeated  # 3 点攻击伤害本身不致死，必杀使其气绝
    else:
        assert pb.combat_index == 1
        assert defender.health == 5  # 不同派系基础增伤：9-（2+1+1）
        assert pa.shikigami[0].health == pa.shikigami[0].max_health  # 免疫 5 点反击


@pytest.mark.parametrize("original_faction,final_faction,counter_damage", [
    ("红莲", "青岚", 6),  # 异→同：最终目标必杀，原目标不同派系反击 +1
    ("青岚", "红莲", 4),  # 同→异：最终目标免疫；若无免疫，同派系反击被面灵气 -1
])
def test_combat_card_faction_condition_after_final_retarget(
        pack06_db, monkeypatch, original_faction, final_faction, counter_damage):
    """心生七面按乱流最终改换目标判定，并把同一目标交给攻击伤害结算。"""
    game = _game(pack06_db, MASK_TEAM)
    pa, pb = F.battle_setup(game)
    mask = pa.shikigami[0]
    mask.base_health = mask.health = 20
    original = pb.shikigami[0]
    original.faction = original_faction
    original.base_power = 5
    original.base_health = original.health = 20
    final = pb.shikigami[1]
    final.faction = final_faction
    final.base_health = final.health = 20
    F.move(game, 1, 0)
    _summon(game, 0, 10050507, 5)
    final_ref = Ref(player=1, shikigami=1)
    choices = []
    monkeypatch.setattr(game.rng, "randint", lambda low, high: 1)  # 乱流运势 4 失败

    def choose_final(pool):
        assert final_ref in pool
        choices.append(final_ref)
        return final_ref

    monkeypatch.setattr(game.rng, "choice", choose_final)

    F.play(game, 0, 10060702)

    assert choices == [final_ref]
    assert original.health == 20  # 攻击未落到原交战目标
    if final_faction == "青岚":
        assert final.defeated  # 异→同：必杀，不免疫原目标的 6 点反击
        assert mask.health == 20 - counter_damage
    else:
        assert final.health == 16  # 同→异：4 点伤害，不必杀
        assert mask.health == 20  # 免疫原目标反击


def test_combat_card_condition_does_not_cover_battle_preparation(pack06_db):
    """心生七面不覆盖准备步骤：髭切嵌套攻击的反击先正常命中，外层反击才免疫。"""
    game = _game(pack06_db, MASK_HIGEKIRI_TEAM)
    pa, pb = F.battle_setup(game)
    onimusha = pb.shikigami[1]
    onimusha.faction = "红莲"
    onimusha.base_health = onimusha.health = 20
    game.attach_invocation("髭切", player=1, target=Ref(player=1, shikigami=1))
    F.move(game, 1, 1)

    F.play(game, 0, 10060702)

    assert "on_invocation_trigger" in game.history
    assert pa.shikigami[0].health == 3  # 仅准备步骤嵌套反击 2；外层反击被免疫
    assert onimusha.health == 16  # 外层攻击 2+1，加不同派系基础增伤 1


@pytest.mark.parametrize("date,expected_damage", [(20210330, 8), (20210605, 6)])
def test_faction_count_damage_and_friendly_draw(pack06_db, date, expected_damage):
    """自欺旧版为派系种数×2、20210605 为种数+2；禁断之面只统计己方。"""
    game = _game(pack06_db.at_date(date), MASK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2, 1: 1, 2: 1, 3: 1})
    for index, faction in enumerate(["青岚", "红莲", "紫岩", "青岚"]):
        pa.shikigami[index].faction = faction
    for index, faction in enumerate(["红莲", "青岚", "苍叶", "苍叶"]):
        pb.shikigami[index].faction = faction
    pa.shikigami[3].defeated = True
    target = pb.shikigami[1]
    target.base_health = target.health = 20

    F.play(game, 0, 10060704, target=Ref(player=1, shikigami=1))
    assert target.health == 20 - expected_damage  # 共 4 种；同派系无基础增减伤

    pa.hand.clear()
    F.play(game, 0, 10060705)
    assert len(pa.hand) == 3  # 己方青岚/红莲/紫岩三种，气绝的青岚不重复计入


def test_form_faction_change_effects_and_keyword_lifecycle(pack06_db, monkeypatch):
    """轮回之面进场不补发；回合开始随机切换，四类事件各授予来源关键词并结算效果。"""
    game = _game(pack06_db, MASK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2, 1: 1, 2: 1, 3: 1})
    F.set_level(game, 0, 2)
    F.play(game, 0, 10060706)
    mask = pa.shikigami[0]
    assert (mask.base_power, mask.base_health) == (5, 5)
    assert not any(game._has_keyword(mask, kw)
                   for kw in ("piercing", "unyielding", "veil", "haste"))
    assert all(shiki.perm_power == 0 for shiki in pa.shikigami)
    assert pb.health == 30

    monkeypatch.setattr(game.rng, "choice", lambda pool: "红莲")
    game.emit("on_turn_start", player=0)
    game._drain_queue()
    assert mask.faction == "红莲" and game._has_keyword(mask, "piercing")
    assert [shiki.perm_power for shiki in pa.shikigami] == [0, 0, 1, 0]  # 茨木另有永久 +1
    assert [shiki.temp_power for shiki in pa.shikigami] == [1, 1, 1, 1]  # 红莲为持续性临时力量

    pa.health = 20
    mask.health = 1
    _play(game, 10060701, target=Ref(player=0, shikigami=0), method="zy")
    assert (pa.health, mask.health) == (23, 4)
    assert game._has_keyword(mask, "unyielding")
    assert not game._has_keyword(mask, "piercing")

    for shiki in pb.shikigami:
        shiki.faction = "青岚"
    before = [shiki.health for shiki in pb.shikigami]
    _play(game, 10060701, target=Ref(player=0, shikigami=0), method="ql")
    assert game._has_keyword(mask, "veil") and not game._has_keyword(mask, "unyielding")
    assert [shiki.health for shiki in pb.shikigami] == [
        before[0],  # 镜像面灵气同派系基础减伤 1，抵消本次 1 伤
        *(value - 1 for value in before[1:]),
    ]

    pb.shikigami[1].faction = "苍叶"
    monkeypatch.setattr(game.rng, "sample", lambda pool, count: [list(pool)[1]])
    before = [shiki.health for shiki in pb.shikigami]
    _play(game, 10060701, target=Ref(player=0, shikigami=0), method="cy")
    assert game._has_keyword(mask, "haste") and not game._has_keyword(mask, "veil")
    assert pb.shikigami[1].health == before[1] - 2
    assert [shiki.health for index, shiki in enumerate(pb.shikigami) if index != 1] == [
        value for index, value in enumerate(before) if index != 1
    ]

    pa.assaults_left = 1
    orb_before = pa.orb
    game.apply({"op": "assault", "index": 0})
    assert (pa.orb, pa.assaults_left) == (orb_before, 0)  # 迅捷本次出击不耗鬼火
    assert not game._has_keyword(mask, "haste")
    assert mask.ext.get("faction_keyword_grants", []) == []


@pytest.mark.parametrize("keyword,aura_card", [("veil", 10040505), ("unyielding", 10040508)])
@pytest.mark.parametrize("order", ["faction_first", "aura_first"])
def test_invocation_aura_keyword_removal_preserves_faction_instance(
        pack06_db, keyword, aura_card, order):
    """灵咒光环与派系来源同名时按实际实例撤销，两种授予顺序后续切换均不残留。"""
    game = _game(pack06_db, [MASK, 100405, 100102, 100103])
    pa, _pb = F.battle_setup(game, levels={0: 3, 1: 3})
    pa.orb = 99
    mask = pa.shikigami[0]
    mask_ref = Ref(player=0, shikigami=0)
    mask.faction = "红莲"
    F.play(game, 0, 10060706)

    def grant_aura():
        if aura_card == 10040505:
            game.attach_invocation("鸮之守护", player=0, target=mask_ref)
            F.play(game, 0, aura_card)
        else:
            F.play(game, 0, aura_card, target=mask_ref)

    def keyword_count():
        return sum(values.count(keyword) for values in (
            mask.keywords, mask.one_shot_keywords, mask.perm_keywords))

    method = "ql" if keyword == "veil" else "zy"
    if order == "aura_first":
        grant_aura()
        _play(game, 10060701, target=mask_ref, method=method)
    else:
        _play(game, 10060701, target=mask_ref, method=method)
        grant_aura()
    assert keyword_count() == 2

    game._destroy_form(pa, 1, "测试")
    assert keyword_count() == 1
    assert not mask.ext.get("inv_aura_kw")
    assert [entry for entry in mask.ext.get("faction_keyword_grants", [])
            if entry["keyword"] == keyword]

    _play(game, 10060701, target=mask_ref, method="hl")
    assert not game._has_keyword(mask, keyword)
    assert not [entry for entry in mask.ext.get("faction_keyword_grants", [])
                if entry["keyword"] == keyword]


@pytest.mark.parametrize("path", ["source_defeat", "faction_change"])
def test_faction_aura_health_loss_checks_defeat_without_recursive_refresh(pack06_db, path):
    """动态生命降至不大于 0 时必须气绝；来源气绝与目标改派系均不递归刷新。"""
    game = _game(pack06_db, FIRE_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 3, 1: 1})
    pa.shikigami[1].faction = "红莲"
    F.play(game, 0, 10060306)
    target = pa.shikigami[1]
    target.base_health = 0
    target.health = target.max_health
    assert target.max_health == 1

    if path == "source_defeat":
        source = pa.shikigami[0]
        source.health = 0
        game.check_defeated(Ref(player=0, shikigami=0))
    else:
        target.faction = "紫岩"
        game._refresh_stat_auras()

    assert target.max_health == 0
    assert target.health == 0 and target.defeated
    assert target.revive_countdown == game.config.revive_countdown


def test_repeat_recalculates_source_faction_without_intermediate_drain(pack06_db, monkeypatch):
    """妒心为一个三轮整体：每轮重算同派系存活数、再切换，轮间不排水。"""
    game = _game(pack06_db, MASK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    for index, faction in enumerate(["青岚", "红莲", "红莲", "紫岩"]):
        pa.shikigami[index].faction = faction
    for index, faction in enumerate(["青岚", "苍叶", "苍叶", "青岚"]):
        pb.shikigami[index].faction = faction
    choices = iter(["红莲", "紫岩", "苍叶"])
    monkeypatch.setattr(game.rng, "choice", lambda pool: next(choices))
    observations = []
    original = game.deal_to_player

    def observe(player, amount, source, **kwargs):
        result = original(player, amount, source, **kwargs)
        observations.append((amount, pb.health))
        return result

    monkeypatch.setattr(game, "deal_to_player", observe)
    original_drain = game._drain_queue
    drain_health = []

    def observe_drain():
        drain_health.append(pb.health)
        return original_drain()

    monkeypatch.setattr(game, "_drain_queue", observe_drain)

    F.play(game, 0, 10060708)

    assert observations == [(3, 27), (3, 24), (2, 22)]
    assert drain_health and set(drain_health) == {22}  # 三轮之间没有排水，结束后才结算
    assert pa.shikigami[0].faction == "苍叶"


def test_repeat_stops_remaining_rounds_when_source_defeated(pack06_db, monkeypatch):
    """妒心首轮切换时面灵气气绝：后续投射与切换均跳过，不在整段中途排水复活。"""
    game = _game(pack06_db, MASK_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 3})
    mask = pa.shikigami[0]
    calls = []
    original = game.rng.choice

    def switch_and_defeat(pool):
        calls.append(True)
        result = original(pool)
        mask.health = 0
        game.check_defeated(Ref(player=0, shikigami=0))
        return result

    monkeypatch.setattr(game.rng, "choice", switch_and_defeat)
    original_damage = game.deal_to_player
    damages = []
    monkeypatch.setattr(game, "deal_to_player",
                        lambda *args, **kwargs: damages.append(args) or original_damage(*args, **kwargs))

    F.play(game, 0, 10060708)

    assert len(damages) == 1 and len(calls) == 1
    assert mask.defeated and mask.faction != "青岚"
    assert pb.health == 28  # 首轮双方各一个青岚，投射 2；后两轮无伤害


def test_removal_invocation_empty_unique_and_countdown(pack06_db):
    """空移除不结附；实际移除结附唯一饱腹，+2 力量并在两次己方回合开始后移除。"""
    assert "饱腹" in pack06_db.invocations
    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    egui = pa.shikigami[0]
    target = pb.shikigami[1]
    target.level = 2
    target.base_health = target.health = 20
    target_ref = Ref(player=1, shikigami=1)

    _play(game, 10060804, target=target_ref)
    assert target.health == 16  # 无形态仍造成 4 点伤害
    assert target.form is None and egui.invocations == []
    assert pa.ext.get("removal_counts_game", {}) == {}

    game.state.active = 1
    pb.orb = 9
    F.play(game, 1, 10010203)
    game.state.active = 0
    form = target.form
    _play(game, 10060804, target=target_ref)

    assert target.form is None and form in pb.graveyard
    assert target.health == 2  # 形态离场恢复 6 生命，再受 4 点伤害
    assert [e["name"] for e in egui.invocations] == ["饱腹"]
    assert (egui.eff_power, egui.countdown, egui.countdown_once) == (3, 2, True)
    assert pa.ext["removal_counts_game"] == {EGUI: 1}
    assert game.history.index("on_form_destroyed") < game.history.index("on_target_removed")

    game._note_target_removed(Ref(player=0, shikigami=0), 0, "form", Ref(player=1, shikigami=1))
    game._drain_queue()
    assert [e["name"] for e in egui.invocations] == ["饱腹"]
    assert egui.countdown == 2  # 唯一性替换而非叠加

    F.pass_turns(game, 2)
    assert egui.countdown == 1 and egui.eff_power == 3
    F.pass_turns(game, 2)
    assert egui.invocations == [] and egui.countdown is None and egui.eff_power == 1


def test_combat_strip_shield_uses_final_retarget(pack06_db, monkeypatch):
    """剥甲与获甲都落在乱流改换后的实际交战式神，原交战目标不受影响。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game)
    egui = pa.shikigami[0]
    egui.base_health = egui.health = 20
    original = pb.shikigami[0]
    original.base_power = 0  # 乱流后的反击仍来自原交战者，隔离其护甲消耗
    original.base_health = original.health = 20
    original.shield = 3
    final = pb.shikigami[1]
    final.base_health = final.health = 20
    final.shield = 5
    F.move(game, 1, 0)
    _summon(game, 0, 10050507, 5)
    final_ref = Ref(player=1, shikigami=1)
    monkeypatch.setattr(game.rng, "randint", lambda low, high: 1)
    monkeypatch.setattr(game.rng, "choice", lambda pool: final_ref)

    F.play(game, 0, 10060801)

    assert original.shield == 3 and original.health == 20
    assert final.shield == 0 and final.health == 18
    assert egui.shield == 5
    assert [e["name"] for e in egui.invocations] == ["饱腹"]
    assert pa.ext["removal_counts_game"] == {EGUI: 1}


@pytest.mark.parametrize("shield", [0, -3])
def test_combat_strip_shield_empty_and_fragile_do_not_attach(pack06_db, shield):
    """零护甲为空移除；破甲在攻击伤害前仍保持原值，二者均不结附饱腹或获得护甲。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game)
    pa.shikigami[0].base_health = pa.shikigami[0].health = 20
    defender = pb.shikigami[0]
    defender.base_health = defender.health = 20
    defender.shield = shield
    F.move(game, 1, 0)
    defender_ref = Ref(player=1, shikigami=0)
    shield_before_damage = []
    original_emit = game.emit

    def observe_shield(name, **payload):
        if name == "on_pre_shield_0" and payload.get("victim") == defender_ref:
            shield_before_damage.append(defender.shield)
        return original_emit(name, **payload)

    game.emit = observe_shield
    F.play(game, 0, 10060801)

    assert shield_before_damage == [shield]
    assert defender.shield == 0  # 破甲随后在伤害护甲计算中正常消耗
    assert pa.shikigami[0].shield == 0
    assert pa.shikigami[0].invocations == []
    assert pa.ext.get("removal_counts_game", {}) == {}


def test_combat_field_destroy_optional_and_full_chain(pack06_db):
    """无幻境时战斗照常；有幻境时必须作答，所选幻境完整消灭后才记移除。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game)
    F.play(game, 0, 10060802)
    assert game.state.pending_choice is None and pb.health == 28
    assert pa.shikigami[0].invocations == []

    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game)
    _summon(game, 0, 10060406, 2)
    _summon(game, 1, 10060406, 3)
    enemy_field = pb.fields[0]
    F.play(game, 0, 10060802)
    pending = game.state.pending_choice
    assert pending is not None and pending["kind"] == "field_pick"
    assert len(pending["options"]) == 2
    choice = next(x for x in pending["options"] if x.startswith("1:"))
    game.apply({"op": "choose", "player": 0, "choice": choice})

    assert len(pa.fields) == 1 and pb.fields == []
    assert enemy_field.card in pb.graveyard
    assert [e["name"] for e in pa.shikigami[0].invocations] == ["饱腹"]
    assert game.history.index("on_before_field_destroy") < game.history.index(
        "on_field_destroyed") < game.history.index("on_target_removed")


def test_invocation_keyword_aura_is_continuous_self_only(pack06_db):
    """饱腹只让饿鬼本人连续获得迅捷；不消耗光环，也不误删另一来源的迅捷实例。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, _pb = F.battle_setup(game)
    egui = pa.shikigami[0]
    ally = pa.shikigami[1]
    F.play(game, 0, 10060803)
    assert not game._has_keyword(egui, "haste")

    _attach(game, "饱腹")
    game.attach_invocation("饱腹", player=1, target=Ref(player=0, shikigami=1))
    game._refresh_stat_auras()
    assert game._has_keyword(egui, "haste")
    assert not game._has_keyword(ally, "haste")
    game._grant_keyword(egui, "haste")  # 独立的一次性来源
    assert egui.one_shot_keywords.count("haste") == 1

    pa.assaults_left = 1
    orb_before = pa.orb
    game.apply({"op": "assault", "index": 0})
    assert pa.orb == orb_before and pa.assaults_left == 0
    assert egui.one_shot_keywords.count("haste") == 0
    assert game._has_keyword(egui, "haste")

    game._remove_invocation(egui, egui.invocations[0], reason="测试")
    game._refresh_stat_auras()
    assert not game._has_keyword(egui, "haste")
    assert not game._has_keyword(ally, "haste")


def test_form_entry_conditional_keywords(pack06_db):
    """酒饱饭足仅在使用时持有饱腹才获得本形态的不屈与帷幕。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060805)
    egui = pa.shikigami[0]
    assert not game._has_keyword(egui, "unyielding")
    assert not game._has_keyword(egui, "veil")

    _attach(game, "饱腹")
    F.play(game, 0, 10060805)
    assert game._has_keyword(egui, "unyielding")
    assert game._has_keyword(egui, "veil")
    first_grants = list(egui.form.mods.get("granted_keywords", []))
    game._destroy_form(pa, 0, "测试")
    assert not game._has_keyword(egui, "unyielding")
    assert not game._has_keyword(egui, "veil")
    assert first_grants


def test_awakened_positive_perm_transfer_target_and_optional(pack06_db):
    """觉醒可选双方其他未气绝正永久增益；只转移正值，空目标正常觉醒且不移除。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    card = F.give(game, 0, 10060806)
    assert game.legal_targets(0, card) == []
    game.apply({"op": "play_card", "uid": card.uid})
    egui = pa.shikigami[0]
    assert (egui.perm_power, egui.perm_health) == (1, 1)
    assert egui.invocations == []

    game = _game(pack06_db, EGUI_TEAM)
    pa, pb = F.battle_setup(game, levels={0: 2})
    ally = pa.shikigami[1]
    ally.level = 1
    ally.perm_power, ally.perm_health = 2, -1
    pa.shikigami[2].level = 1
    pa.shikigami[2].perm_power = 4
    pa.shikigami[2].defeated = True
    enemy = pb.shikigami[1]
    enemy.perm_power, enemy.perm_health = 3, -2
    card = F.give(game, 0, 10060806)
    assert game.legal_targets(0, card) == [
        Ref(player=0, shikigami=1), Ref(player=1, shikigami=1),
    ]

    game.apply({"op": "play_card", "uid": card.uid,
                "target": Ref(player=1, shikigami=1)})
    egui = pa.shikigami[0]
    assert (enemy.perm_power, enemy.perm_health) == (0, -2)
    assert (ally.perm_power, ally.perm_health) == (2, -1)
    assert (egui.perm_power, egui.perm_health) == (4, 1)
    assert [e["name"] for e in egui.invocations] == ["饱腹"]


def test_repeat_deck_removal_type_branches(pack06_db):
    """回味依本次牌顶主类型分别鼓舞、治疗和抽牌；使用前提读饿鬼本人的饱腹。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 3})
    card = F.give(game, 0, 10060807)
    with pytest.raises(IllegalAction):
        game.apply({"op": "play_card", "uid": card.uid})
    assert not next(x for x in game.usage_options(0, card) if x["id"] is None)["ok"]

    _attach(game, "饱腹")
    pa.health = 20
    pa.deck.clear()
    for cid in (10060801, 10060803, 10060705, 10060705):
        pa.deck.append(CardInstance(uid=game.state.next_uid, id=cid))
        game.state.next_uid += 1
    hand_before = len(pa.hand) - 1
    game.apply({"op": "play_card", "uid": card.uid})

    assert [c.id for c in pa.zones["exiled"]] == [10060801, 10060803, 10060705]
    assert [(b["power"], b["shield"]) for b in pa.assault_boosts] == [(2, 2)]
    assert pa.health == 24
    assert len(pa.hand) == hand_before + 1
    assert pa.ext["removal_counts_game"] == {EGUI: 3}


def test_repeat_deck_removal_empty_overwrites_previous_type(pack06_db):
    """回味首轮移除战斗牌后，后两轮空库必须覆盖类型，不得重复旧鼓舞分支。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 3})
    _attach(game, "饱腹")
    pa.deck.clear()
    pa.deck.append(CardInstance(uid=game.state.next_uid, id=10060801))
    game.state.next_uid += 1
    hand_before = len(pa.hand)

    F.play(game, 0, 10060807)

    assert len(pa.zones["exiled"]) == 1
    assert [(b["power"], b["shield"]) for b in pa.assault_boosts] == [(2, 2)]
    assert pa.health == 30 and len(pa.hand) == hand_before
    assert pa.ext["removal_counts_game"] == {EGUI: 1}


def test_form_entry_removal_accumulation_and_keyword_cap(pack06_db, monkeypatch):
    """吞天跨区保留实例，每次进场累加当前总移除数；关键词仅自身历史去重且至多 14 项。"""
    game = _game(pack06_db, EGUI_TEAM)
    pa, _pb = F.battle_setup(game, levels={0: 3})
    monkeypatch.setattr(game.rng, "choice", lambda pool: pool[0])
    pa.ext["removal_counts_game"] = {EGUI: 2}
    card = F.give(game, 0, 10060808)
    card.mods["keywords_add"] = [HAND_KEYWORDS[0]]  # 外来关键词不占吞天自身强化历史
    game.apply({"op": "play_card", "uid": card.uid})
    egui = pa.shikigami[0]

    assert egui.form is card and (egui.base_power, egui.base_health) == (7, 7)
    assert card.mods["enhance_got"] == HAND_KEYWORDS[:2]
    assert all(game._has_keyword(egui, kw) for kw in HAND_KEYWORDS[:2])

    game._destroy_form(pa, 0, "测试回手")
    game.move_card(pa, card, "deck")
    assert card in pa.deck and card.mods["enhance_got"] == HAND_KEYWORDS[:2]
    game.move_card(pa, card, "hand")
    pa.ext["removal_counts_game"][EGUI] = 5
    game.apply({"op": "play_card", "uid": card.uid})
    assert (egui.base_power, egui.base_health) == (12, 12)
    assert card.mods["enhance_got"] == HAND_KEYWORDS[:7]

    game._destroy_form(pa, 0, "测试回手")
    game.move_card(pa, card, "hand")
    pa.ext["removal_counts_game"][EGUI] = 20
    game.apply({"op": "play_card", "uid": card.uid})
    assert (egui.base_power, egui.base_health) == (32, 32)
    assert card.mods["enhance_got"] == HAND_KEYWORDS
    assert set(card.mods["keywords_add"]) == set(HAND_KEYWORDS)
    assert len(card.mods["enhance_got"]) == len(set(card.mods["enhance_got"]))
    assert all(game._has_keyword(egui, kw) for kw in HAND_KEYWORDS)


def test_friendly_player_damage_ledger_and_turn_conditional_fast():
    """浴血只读本半回合的己方伤害；基础能力按受伤事件获得 1 力量。"""
    game = _asura_game()
    pa, _pb = F.battle_setup(game)
    asura_ref = Ref(player=0, shikigami=0)
    card = F.give(game, 0, 10060902)
    cdef = game.db.cards[card.id]
    assert "fast" not in game._card_keywords(pa, cdef, card)

    game.deal_to_player(0, 2, Ref(player=1, shikigami=0))
    game._drain_queue()
    assert pa.shikigami[0].temp_power == 0
    assert "fast" not in game._card_keywords(pa, cdef, card)

    game.deal_to_player(0, 2, asura_ref)
    game._drain_queue()
    assert pa.shikigami[0].temp_power == 1
    assert pa.ext["self_damage_taken_turn"] is True
    assert "fast" in game._card_keywords(pa, cdef, card)

    F.pass_turns(game, 1)
    assert "self_damage_taken_turn" not in pa.ext
    assert "fast" not in game._card_keywords(pa, cdef, card)


@pytest.mark.parametrize("date,form_health,expected_triggers", [
    (20210526, 7, 2),
    (20210605, 6, 1),
])
def test_attack_self_damage_form_versions(date, form_health, expected_triggers):
    """黑暗之子旧版每次攻击自伤；20210605 改为 2/6 且每回合一次。"""
    game = _asura_game(date)
    pa, pb = F.battle_setup(game)
    pb.combat_index = None
    F.play(game, 0, 10060901)
    asura = pa.shikigami[0]
    assert (asura.base_power, asura.base_health) == (2, form_health)

    for _ in range(2):
        pa.assaults_left = 1
        game.apply({"op": "assault", "index": 0})

    assert pa.health == 30 - expected_triggers
    assert asura.temp_power == expected_triggers


def test_friendly_character_damage_heals_shikigami_and_player():
    """无生炼狱分别处理式神与牌手受伤，只恢复己方来源造成的实际伤害。"""
    game = _asura_game()
    pa, _pb = F.battle_setup(game, levels={0: 1, 1: 1})
    F.play(game, 0, 10060903)
    ally_ref = Ref(player=0, shikigami=1)
    friendly_source = Ref(player=0, shikigami=0)
    enemy_source = Ref(player=1, shikigami=0)

    game.deal_to_shikigami(ally_ref, 3, friendly_source)
    game.deal_to_player(0, 4, friendly_source)
    game._drain_queue()
    assert pa.shikigami[1].health == pa.shikigami[1].max_health
    assert pa.health == 30

    game.deal_to_shikigami(ally_ref, 2, enemy_source)
    game.deal_to_player(0, 2, enemy_source)
    game._drain_queue()
    assert pa.shikigami[1].health == pa.shikigami[1].max_health - 2
    assert pa.health == 28


def test_combat_redirect_preserves_source_kind_and_expires():
    """征伐先消耗阿修罗护甲，再把保留来源与战斗类型的余量转移给牌手。"""
    game = _asura_game()
    pa, pb = F.battle_setup(game, levels={0: 2})
    asura = pa.shikigami[0]
    asura.base_health = asura.health = 20
    asura.shield = 3
    defender = pb.shikigami[0]
    defender.base_power = 5
    defender.base_health = defender.health = 20
    F.move(game, 1, 0)
    damaged = []
    original_emit = game.emit

    def observe(name, **payload):
        if name == "on_player_damaged" and payload["player"] == 0:
            damaged.append(payload)
        return original_emit(name, **payload)

    game.emit = observe
    F.play(game, 0, 10060904)

    assert asura.health == 20 and asura.shield == 0
    assert pa.health == 28
    assert len(damaged) == 1
    assert damaged[0]["source"] == Ref(player=1, shikigami=0)
    assert damaged[0]["kind"] == "combat" and damaged[0]["amount"] == 2

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 2,
                           Ref(player=1, shikigami=0), kind="combat")
    game._drain_queue()
    assert asura.health == 18 and pa.health == 28


def test_form_entry_friendly_damage_and_stats():
    """狱渊魔神以 6/7 进场并对己方牌手造成 5 点己方伤害。"""
    game = _asura_game()
    pa, _pb = F.battle_setup(game, levels={0: 2})
    F.play(game, 0, 10060905)
    asura = pa.shikigami[0]
    assert (asura.base_power, asura.base_health) == (6, 7)
    assert pa.health == 25
    assert asura.temp_power == 1


@pytest.mark.parametrize("defeated,countdown,expected_hits", [
    (False, 0, 1),
    (True, 2, 3),
])
def test_revive_countdown_snapshot_adds_damage_repeats(defeated, countdown, expected_hits):
    """破渊未气绝仍伤害一次；气绝时先快照倒计时，再复活并追加等量次数。"""
    game = _asura_game()
    pa, _pb = F.battle_setup(game, levels={0: 2})
    asura = pa.shikigami[0]
    if defeated:
        asura.health = 0
        game.check_defeated(Ref(player=0, shikigami=0))
        game._drain_queue()
        asura.revive_countdown = countdown

    F.play(game, 0, 10060906)

    assert asura.in_play
    assert pa.health == 30 - 2 * expected_hits
    assert asura.temp_power == expected_hits


def test_awaken_cancel_replaces_combat_damage_before_redirect():
    """觉醒取消原战斗伤害并另造非战斗己方伤害；同场征伐不再转移，且每回合一次。"""
    game = _asura_game()
    pa, pb = F.battle_setup(game, levels={0: 2})
    asura = pa.shikigami[0]
    defender = pb.shikigami[0]
    defender.base_power = 5
    defender.base_health = defender.health = 20
    F.move(game, 1, 0)
    F.play(game, 0, 10060907)
    asura.base_health = asura.health = 20
    asura.shield = 2
    damaged = []
    original_emit = game.emit

    def observe(name, **payload):
        if name == "on_player_damaged" and payload["player"] == 0:
            damaged.append(payload)
        return original_emit(name, **payload)

    game.emit = observe
    F.play(game, 0, 10060904)

    assert asura.health == 20 and asura.shield == 0
    assert pa.health == 27
    assert asura.temp_power == 3  # 新伤害触发觉醒第一段，获得等量力量
    assert len(damaged) == 1
    assert damaged[0]["source"] == Ref(player=0, shikigami=0)
    assert damaged[0]["kind"] == "effect" and damaged[0]["amount"] == 3

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 2,
                           Ref(player=1, shikigami=0), kind="combat")
    game._drain_queue()
    assert asura.health == 18 and pa.health == 27
    assert len(damaged) == 1


def test_all_character_parallel_damage_before_combat(monkeypatch):
    """无尽业火把双方八个未气绝式神与双方牌手放进同一并行伤害队列。"""
    game = _asura_game()
    pa, pb = F.battle_setup(game, levels={0: 3, 1: 1, 2: 1, 3: 1})
    pb.combat_index = None
    for player in (pa, pb):
        for shiki in player.shikigami:
            shiki.base_health = shiki.health = 20
    expected = {(pi, si) for pi in (0, 1) for si in range(4)} | {(0, None), (1, None)}
    groups = []
    original = game._run_damage_queue

    def observe(events, *args, **kwargs):
        groups.append([(event.victim, event.kind, event.amount) for event in events])
        return original(events, *args, **kwargs)

    monkeypatch.setattr(game, "_run_damage_queue", observe)
    F.play(game, 0, 10060908)

    wave = next(events for events in groups if len(events) == 10)
    assert {(victim.player, victim.shikigami) for victim, _kind, _amount in wave} == expected
    assert all(kind == "effect" and amount == 2 for _victim, kind, amount in wave)
    assert pa.health == 28
    assert pb.health == 22  # 全体伤害 2，随后 5+1 力量的战斗牌直击牌手
    assert pa.shikigami[0].health == 20 and pa.shikigami[0].shield == 1
    assert all(shiki.health == 18 for player in (pa, pb) for shiki in player.shikigami
               if shiki is not pa.shikigami[0])
