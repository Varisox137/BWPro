"""四相琉璃版本通用机制测试；测试数据均为程序内合成定义。"""
import random

import pytest

from core import targets
from core.engine import IllegalAction
from core.model import ExecContext, Ref
from db.schema import InvocationDef, Step
from tests import factories as F

T = F.T


def test_enraged_only_limits_legal_normal_assaults(db, make_game):
    """其他式神在激怒者眩晕时不受限；激怒者恢复后重新限制。"""
    game = make_game()
    player = game.state.players[0]
    player.shikigami[1].level = 1
    player.shikigami[0].keywords.append("enraged")
    player.shikigami[0].stuns.append({"kind": "normal"})

    assert game.assault_error(0, 1) is None
    player.shikigami[0].stuns.clear()
    assert game.assault_error(0, 1) is not None
    assert game.assault_error(0, 0) is None


def test_enraged_clears_after_attack_and_defeat(db, make_game):
    """攻击后和气绝时均清除全部类别的激怒状态。"""
    game = make_game()
    player = game.state.players[0]
    player.shikigami[0].keywords.extend(["enraged", "enraged"])
    player.shikigami[0].one_shot_keywords.extend(["enraged", "enraged"])
    player.shikigami[0].perm_keywords.extend(["enraged", "enraged"])
    during_attack = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name == "on_before_assault":
            during_attack.append(game._has_keyword(player.shikigami[0], "enraged"))
        return original_emit(name, **payload)

    game.emit = record_emit
    game.apply({"op": "assault", "index": 0})
    assert during_attack == [True]  # 20210330：攻击后清除，而非战斗准备前清除
    assert not game._has_keyword(player.shikigami[0], "enraged")

    player.shikigami[0].keywords.extend(["enraged", "enraged"])
    player.shikigami[0].one_shot_keywords.extend(["enraged", "enraged"])
    player.shikigami[0].perm_keywords.extend(["enraged", "enraged"])
    player.shikigami[0].health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    assert not game._has_keyword(player.shikigami[0], "enraged")


def test_enraged_does_not_limit_combat_cards_or_effect_attacks(db, make_game):
    """激怒只限制常规出击，战斗牌与效果攻击仍可选择其他式神。"""
    db.cards[10010251] = F.card(10010251, shikigami=100102, card_type="combat", token=True)
    game = make_game()
    player, enemy = game.state.players
    enemy.shield = 0
    player.shikigami[1].level = 1
    player.shikigami[0].keywords.append("enraged")
    player.orb = 9

    F.play(game, 0, 10010251)
    assert enemy.health == 29  # 1 号位以自身 1 力量正常攻击

    player.assaults_left = 1
    ref = Ref(player=0, shikigami=1)
    game._resolve_combat(ref, player.shikigami[1], origin="effect")
    assert enemy.health == 28


def test_faction_target_filter_and_all_friendly_condition(db, make_game):
    """派系过滤适用于选择目标与全体目标；全派系条件按字面包含气绝式神。"""
    game = make_game()
    player = game.state.players[0]
    player.shikigami[1].level = 1
    player.shikigami[1].defeated = True
    player.shikigami[2].faction = "红莲"
    player.shikigami[3].faction = "红莲"
    spec = T(kind="all", pool="friendly_shikigami", include_defeated=True, faction="红莲")

    assert targets.resolve(game, spec, ExecContext(controller=0)) == [
        Ref(player=0, shikigami=0), Ref(player=0, shikigami=1),
    ]
    assert targets.match_condition(game, {"friendly_all_faction": "红莲"}, {}, 0)
    player.shikigami[3].faction = "紫岩"
    assert not targets.match_condition(game, {"friendly_all_faction": "红莲"}, {}, 0)


def test_faction_dynamic_count_and_current_stat_sum(db, make_game):
    """派系动态数值统一支持数量、当前力量和当前生命，并支持存活及其他口径。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="buff_power", amount={
            "faction_stats": {"faction": "红莲", "scope": "friendly_others",
                              "alive": True, "value": "power"},
        }, target=T(kind="self"))],
    )
    game = make_game()
    player = game.state.players[0]
    player.shikigami[1].level = 1
    player.shikigami[1].temp_power = 2
    player.shikigami[2].level = 1
    player.shikigami[2].faction = "红莲"
    player.shikigami[2].defeated = True
    player.shikigami[2].temp_power = 8

    F.play(game, 0, 10010151)
    assert player.shikigami[0].temp_power == 3

    step = Step(op="buff_power", amount={
        "faction_stats": {"faction": "红莲", "scope": "friendly",
                          "include_defeated": True, "value": "count"},
    })
    assert game._step_amount(step, None, player.shikigami[0], game=game, controller=0) == 3
    step = Step(op="buff_health", amount={
        "faction_stats": {"faction": "红莲", "scope": "friendly_others",
                          "include_defeated": True, "value": "health"},
    })
    assert game._step_amount(step, None, player.shikigami[0], game=game, controller=0) == 12


def test_faction_change_event_permanence_and_random_other(db, make_game):
    """只有实际改变才发即时事件；临时/永久字段分离，随机另一派系不含旧派系。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="change_faction", faction="青岚", target=T(kind="self"))],
    )
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[Step(op="change_faction", faction="苍叶", permanent=True,
                    target=T(kind="self"))],
    )
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="change_faction", random_other=True, target=T(kind="self"))],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 99
    monk = player.shikigami[0]
    events = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name == "on_faction_changed":
            events.append(payload)
        return original_emit(name, **payload)

    game.emit = record_emit
    F.play(game, 0, 10010151)
    assert monk.faction == "青岚" and monk.perm_faction == "红莲"
    assert events == [{
        "target": Ref(player=0, shikigami=0), "old": "红莲", "new": "青岚",
        "source": Ref(player=0, shikigami=0),
    }]
    assert game.state.log[-1] == f"{db.shikigami[100101].name} 变为【青岚】派系"
    assert game.state.timeline[-1] == {
        "k": "v", "v": "faction", "p": 0, "s": 0, "new": "青岚"}

    F.play(game, 0, 10010151)
    assert len(events) == 1
    F.play(game, 0, 10010152)
    assert monk.faction == "苍叶" and monk.perm_faction == "苍叶"
    assert events[-1]["old"] == "青岚" and events[-1]["new"] == "苍叶"

    for _ in range(12):
        previous = monk.faction
        F.play(game, 0, 10010153)
        assert monk.faction in {"红莲", "紫岩", "青岚", "苍叶"} - {previous}
        assert monk.perm_faction == "苍叶"
    assert len(events) == 14


def test_faction_change_same_current_permanence_across_forms(db, make_game):
    """当前派系相同仍更新永久派系且不发事件，跨形态替换与离场均保持。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=5, form_health=5, token=True)
    db.cards[10010152] = F.card(
        10010152, card_type="form", form_power=4, form_health=6, token=True)
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="change_faction", faction="青岚", permanent=True,
                    target=T(kind="self"))],
    )
    db.cards[10010154] = F.card(
        10010154, token=True,
        steps=[Step(op="switch_form", into=10010152, target=T(kind="self"))],
    )
    db.cards[10010155] = F.card(
        10010155, token=True,
        steps=[Step(op="destroy_form", target=T(kind="self"))],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    monk = player.shikigami[0]
    monk.faction = "青岚"

    F.play(game, 0, 10010151)
    F.play(game, 0, 10010153)
    assert monk.faction == "青岚" and monk.perm_faction == "青岚"
    assert "on_faction_changed" not in game.history

    F.play(game, 0, 10010154)
    assert monk.form.id == 10010152
    assert monk.faction == "青岚" and monk.perm_faction == "青岚"
    F.play(game, 0, 10010155)
    assert monk.form is None
    assert monk.faction == "青岚" and monk.perm_faction == "青岚"
    assert "on_faction_changed" not in game.history


def test_faction_keyword_form_entry_switch_and_leave(db, make_game):
    """形态进场不补发；切换与离场仅撤销该形态来源的旧关键词实例。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=5, form_health=5, token=True,
        abilities=[F.block(
            Step(op="grant_keyword", keyword="piercing", scope="faction",
                 target=T(kind="self")),
            when="on_faction_changed",
            condition={"target_shikigami": "self", "new": "红莲"},
        )],
    )
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[Step(op="change_faction", faction="红莲", target=T(kind="self"))],
    )
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="change_faction", faction="青岚", target=T(kind="self"))],
    )
    db.cards[10010154] = F.card(
        10010154, token=True,
        steps=[Step(op="destroy_form", target=T(kind="self"))],
    )
    db.cards[10010155] = F.card(
        10010155, card_type="form", form_power=4, form_health=6, token=True)
    db.cards[10010156] = F.card(
        10010156, token=True,
        steps=[Step(op="switch_form", into=10010155, target=T(kind="self"))],
    )
    game = make_game()
    game.state.players[0].orb = 99
    monk = game.state.players[0].shikigami[0]
    monk.faction = "青岚"

    F.play(game, 0, 10010151)
    assert not game._has_keyword(monk, "piercing")
    F.play(game, 0, 10010152)
    assert monk.keywords.count("piercing") == 1
    form_uid = monk.form.uid
    assert monk.ext["faction_keyword_grants"] == [
        {"uid": form_uid, "keyword": "piercing", "cls": "continuous", "index": 0},
    ]

    game._grant_keyword(monk, "piercing")  # 其他来源的同名持续关键词
    F.play(game, 0, 10010153)
    assert monk.keywords.count("piercing") == 1
    assert monk.ext.get("faction_keyword_grants", []) == []

    F.play(game, 0, 10010152)
    F.play(game, 0, 10010156)  # switch_form 替换同样只清理旧形态来源
    assert monk.form.id == 10010155
    assert monk.keywords.count("piercing") == 1
    assert monk.ext.get("faction_keyword_grants", []) == []
    F.play(game, 0, 10010154)
    assert monk.form is None and monk.keywords.count("piercing") == 1


def test_faction_keyword_consumed_instance_does_not_remove_other_source(db, make_game):
    """本形态的一次性迅捷消耗后，下次切换不把其他来源的同名实例误删。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=5, form_health=5, token=True,
        abilities=[F.block(
            Step(op="grant_keyword", keyword="haste", scope="faction",
                 target=T(kind="self")),
            when="on_faction_changed",
            condition={"target_shikigami": "self", "new": "苍叶"},
        )],
    )
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[Step(op="change_faction", faction="苍叶", target=T(kind="self"))],
    )
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="change_faction", faction="红莲", target=T(kind="self"))],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 99
    monk = player.shikigami[0]

    F.play(game, 0, 10010151)
    F.play(game, 0, 10010152)
    game._grant_keyword(monk, "haste")  # 其他来源的同名一次性关键词
    assert monk.one_shot_keywords.count("haste") == 2
    game.apply({"op": "assault", "index": 0})
    assert monk.one_shot_keywords.count("haste") == 1
    assert monk.ext.get("faction_keyword_grants", []) == []

    F.play(game, 0, 10010153)
    assert monk.one_shot_keywords.count("haste") == 1


@pytest.mark.parametrize("order", ["faction_first", "turn_first"])
def test_faction_keyword_mixed_turn_haste_consumes_one_source(db, make_game, order):
    """派系迅捷与回合迅捷混合时，一次出击只核销实际消耗实例的来源。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=5, form_health=5, token=True,
        abilities=[F.block(
            Step(op="grant_keyword", keyword="haste", scope="faction",
                 target=T(kind="self")),
            when="on_faction_changed",
            condition={"target_shikigami": "self", "new": "苍叶"},
        )],
    )
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[Step(op="change_faction", faction="苍叶", target=T(kind="self"))],
    )
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="change_faction", faction="红莲", target=T(kind="self"))],
    )
    db.cards[10010154] = F.card(
        10010154, token=True,
        steps=[Step(op="grant_keyword", keyword="haste", scope="turn",
                    target=T(kind="self"))],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    monk = player.shikigami[0]
    ref = Ref(player=0, shikigami=0)

    F.play(game, 0, 10010151)
    if order == "turn_first":
        F.play(game, 0, 10010154)
    F.play(game, 0, 10010152)
    if order == "faction_first":
        F.play(game, 0, 10010154)
    assert monk.one_shot_keywords.count("haste") == 2

    game.apply({"op": "assault", "index": 0})
    faction_entries = monk.ext.get("faction_keyword_grants", [])
    turn_entries = [e for e in player.ext.get("turn_keyword_grants", [])
                    if e["ref"] == ref and e["keyword"] == "haste"]
    assert monk.one_shot_keywords.count("haste") == 1
    assert (len(faction_entries), len(turn_entries)) == (
        (0, 1) if order == "faction_first" else (1, 0))

    F.play(game, 0, 10010153)
    game.apply({"op": "end_turn"})
    assert monk.one_shot_keywords.count("haste") == 0
    assert monk.ext.get("faction_keyword_grants", []) == []
    assert not [e for e in player.ext.get("turn_keyword_grants", [])
                if e["ref"] == ref and e["keyword"] == "haste"]


@pytest.mark.parametrize("mode", ["remove", "remove_all", "pierce"])
def test_faction_keyword_all_removal_paths_sync_ledger(db, make_game, mode):
    """通用移除、全量移除与穿刺清屏障均同步来源，后续切换不误删新来源。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=5, form_health=5, token=True,
        abilities=[F.block(
            Step(op="grant_keyword", keyword="barrier", scope="faction",
                 target=T(kind="self")),
            when="on_faction_changed",
            condition={"target_shikigami": "self", "new": "红莲"},
        )],
    )
    db.cards[10010152] = F.card(
        10010152, token=True,
        steps=[Step(op="change_faction", faction="红莲", target=T(kind="self"))],
    )
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="change_faction", faction="青岚", target=T(kind="self"))],
    )
    db.cards[10010154] = F.card(
        10010154, token=True,
        steps=[Step(op="remove_keyword", keyword="barrier", cls="one_shot",
                    all=mode == "remove_all", target=T(kind="self"))],
    )
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    monk = player.shikigami[0]
    monk.faction = "青岚"

    F.play(game, 0, 10010151)
    F.play(game, 0, 10010152)
    game._grant_keyword(monk, "barrier")
    if mode == "pierce":
        enemy.shikigami[0].level = 1
        enemy.shikigami[0].perm_keywords.append("pierce")
        game.deal_to_shikigami(Ref(player=0, shikigami=0), 1,
                               Ref(player=1, shikigami=0), kind="effect")
        game._drain_queue()
    else:
        F.play(game, 0, 10010154)
    remaining = 1 if mode == "remove" else 0
    assert monk.one_shot_keywords.count("barrier") == remaining
    assert monk.ext.get("faction_keyword_grants", []) == []

    game._grant_keyword(monk, "barrier")
    F.play(game, 0, 10010153)
    assert monk.one_shot_keywords.count("barrier") == remaining + 1


def test_faction_count_damage_draw_and_repeat(db, make_game):
    """自欺/禁断之面型动态种数只计未气绝式神，并通用于伤害、抽牌与重复次数。"""
    any_count = {"faction_count": {"scope": "any"}, "per": 2}
    friendly_count = {"faction_count": {"scope": "friendly"}}
    db.cards[10010151] = F.card(
        10010151, token=True, target=T(kind="choose", pool="enemy_shikigami"),
        steps=[Step(op="damage", amount=any_count)],
    )
    db.cards[10010152] = F.card(
        10010152, token=True, steps=[Step(op="draw", count=friendly_count)],
    )
    db.cards[10010153] = F.card(
        10010153, token=True,
        steps=[Step(op="repeat", count=friendly_count,
                    steps=[Step(op="draw", count=1)])],
    )
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    player.shikigami[1].level = 1
    player.shikigami[2].level = 1
    player.shikigami[2].defeated = True  # 紫岩不计
    player.shikigami[3].level = 1
    player.shikigami[3].faction = "青岚"
    for shiki in enemy.shikigami:
        shiki.level = 1
    enemy.shikigami[2].defeated = True
    victim = enemy.shikigami[0]

    F.play(game, 0, 10010151, target=Ref(player=1, shikigami=0))
    assert victim.defeated and victim.ext["damage_taken_game"] == 6  # 三种派系 ×2

    hand_before = len(player.hand)
    F.play(game, 0, 10010152)
    assert len(player.hand) == hand_before + 2  # 己方红莲/青岚两种
    hand_before = len(player.hand)
    F.play(game, 0, 10010153)
    assert len(player.hand) == hand_before + 2


def test_damage_redirect_preserves_original_shield_but_not_piercing(db, make_game):
    """己方牌手战斗伤害转移：牌手护甲先吸收，新事件无贯通且不会再次转移。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=3, form_health=4, token=True,
        abilities=[F.block(
            Step(op="redirect_damage_to_self"),
            when="on_after_shield", priority=2,
            condition={"victim_side": "friendly", "victim_kind": "player", "kind": "combat"},
        )],
    )
    game = make_game()
    player, enemy = game.state.players
    player.shield = 2
    F.play(game, 0, 10010151)
    monk = player.shikigami[0]
    monk.health = 2

    game.deal_to_player(0, 5, Ref(player=1, shikigami=0), kind="combat")
    game._drain_queue()

    assert player.shield == 0
    assert player.health == 30
    assert monk.defeated  # 转移的 5 点不贯通，没有溢出给己方牌手


def test_actual_damage_taken_game_ledger_and_snapshot_damage_mod(db, make_game):
    """实际受伤本局累计；形态在使用时把 2/6 增伤与贯通固化到卡牌实例。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=3, form_health=20, token=True,
        keywords=["piercing"],
        conditional_mods=[
            {"damage_taken_game_le": 19, "exclusive_group": "damage_tier",
             "mods": {"enhance": 2}},
            {"damage_taken_game_ge": 20, "exclusive_group": "damage_tier",
             "mods": {"enhance": 6}},
        ],
        abilities=[F.block(
            Step(op="boost_damage", amount={"enhance": True}),
            Step(op="pierce_damage"),
            when="on_damage_start",
            condition={"source_shikigami": "self", "kind_not": "combat"},
        )],
    )
    game = make_game()
    player, enemy = game.state.players
    enemy.shield = 0
    monk = player.shikigami[0]
    monk.base_health = 30
    monk.health = 30
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 19, None)
    assert monk.ext["damage_taken_game"] == 19

    F.play(game, 0, 10010151)
    assert monk.form.mods["enhance"] == 2
    monk.health = monk.max_health
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 1, None)
    assert monk.ext["damage_taken_game"] == 20
    # 已进场实例保持 +2；后续同名新实例才按 20 点账本获得 +6。
    enemy.shikigami[0].health = 1
    game.deal_to_shikigami(Ref(player=1, shikigami=0), 1, Ref(player=0, shikigami=0))
    assert enemy.health == 28  # 1 + 2，溢出 2

    second = F.give(game, 0, 10010151)
    game._materialize(player, second, db.cards[second.id])
    assert second.mods["enhance"] == 6


def _stackable_retained_invocation(db, *, threshold=False):
    from db.schema import InvocationDef
    abilities = []
    if threshold:
        abilities = [F.block(
            Step(op="remove_exclusive_cards", except_ids=[10010107], target=T(kind="self")),
            Step(op="grant_keyword", keyword="no_revive", cls="perm", target=T(kind="self")),
            Step(op="destroy", target=T(kind="self")),
            when="on_invocation_attached",
            condition={"invocation": "九命", "target_shikigami": "self",
                       "invocation_count_ge": {"name": "九命", "count": 5}},
        )]
    db.invocations["九命"] = InvocationDef(
        name="九命", unique="none", retain_on_defeat=True,
        removal_protection="owner_cards", abilities=abilities,
    )


def test_invocation_retention_and_owner_card_removal_protection(db, make_game):
    """可叠加灵咒气绝保留；其他式神卡牌不能移除，所属式神卡牌可以。"""
    _stackable_retained_invocation(db)
    for owner in (100101, 100102):
        db.cards[owner * 100 + 51] = F.card(
            owner * 100 + 51, shikigami=owner, token=True,
            target=T(kind="choose", pool="friendly_shikigami"),
            steps=[Step(op="detach_invocation", from_targets=True, names=["九命"])],
        )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    cat = Ref(player=0, shikigami=0)
    game.attach_invocation("九命", player=0, target=cat, count=2)

    F.play(game, 0, 10010251, target=cat)
    assert len(player.shikigami[0].invocations) == 2
    F.play(game, 0, 10010151, target=cat)
    assert player.shikigami[0].invocations == []

    game.attach_invocation("九命", player=0, target=cat, count=2)
    player.shikigami[0].health = 0
    game.check_defeated(cat)
    assert len(player.shikigami[0].invocations) == 2


def test_invocation_threshold_removes_exclusive_cards_from_every_zone(db, make_game):
    """五层立即移除所有当前及扩展区域中的专属牌（保留指定 id），并禁止复活。"""
    _stackable_retained_invocation(db, threshold=True)
    game = make_game()
    player = game.state.players[0]
    player.shikigami[0].base_health = 20
    player.shikigami[0].health = 20
    player.deck.clear()
    kept = F.give(game, 0, 10010107)
    for zone, cid in (("hand", 10010101), ("deck", 10010102),
                      ("graveyard", 10010103), ("future_zone", 10010104)):
        card = F.CardInstance(uid=game.state.next_uid, id=cid)
        game.state.next_uid += 1
        game.move_card(player, card, zone)

    game.attach_invocation("九命", player=0, target=Ref(player=0, shikigami=0), count=5)
    game._drain_queue()

    cat = player.shikigami[0]
    assert cat.defeated and not game._can_revive(cat)
    assert kept in player.hand
    remaining = [(name, c.id) for name, zone in player.zones.items() if name != "exiled"
                 for c in zone if game._card_belongs_to(db.cards[c.id], 100101)
                 and c.id != 10010107]
    assert not remaining, remaining


def test_invocation_threshold_redafeats_after_base_revive(db, make_game):
    """基础能力先复活并结附第五层时，阈值随后再次气绝且不能复活。"""
    _stackable_retained_invocation(db, threshold=True)
    db.shikigami[100101].ability = F.block(
        Step(op="revive", target=T(kind="self")),
        Step(op="attach_invocation", name="九命", target=T(kind="self")),
        when="on_shikigami_defeated", trigger_when_defeated=True,
    )
    game = make_game()
    cat = game.state.players[0].shikigami[0]
    game.attach_invocation("九命", player=0, target=Ref(player=0, shikigami=0), count=4)
    cat.health = 0

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    assert cat.defeated and not game._can_revive(cat)
    assert len(cat.invocations) >= 5


def test_no_revive_blocks_coffin_conversion(db, make_game):
    """不能复活的气绝式神不会被死而复生通道替换为棺材。"""
    db.shikigami[10010199] = F.shiki(10010199, kind="transform")
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, token=True,
        target=T(kind="choose", pool="friendly_defeated"),
        steps=[Step(op="to_coffin", into=10010199)],
    )
    game = make_game()
    player = game.state.players[0]
    player.shikigami[1].level = 1
    cat = player.shikigami[0]
    cat.perm_keywords.append("no_revive")
    cat.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))

    F.play(game, 0, 10010251, target=Ref(player=0, shikigami=0))
    assert player.shikigami[0] is cat
    assert cat.coffin_origin is None and cat.defeated


def test_rebirth_removal_precedes_revive_and_later_bonuses(db, make_game):
    """向死而生顺序：清九命和禁复活→复活→结附两层→永久身材/迅捷→随机两战斗牌。"""
    _stackable_retained_invocation(db)
    db.cards[10010151] = F.card(10010151, card_type="combat")
    db.cards[10010152] = F.card(10010152, card_type="combat")
    db.cards[10010153] = F.card(
        10010153, token=True, playable_when_defeated=True,
        steps=[
            Step(op="detach_invocation", names=["九命"], target=T(kind="self")),
            Step(op="remove_keyword", keyword="no_revive", all=True, target=T(kind="self")),
            Step(op="revive", target=T(kind="self")),
            Step(op="attach_invocation", name="九命", count=2, target=T(kind="self")),
            Step(op="buff_power", amount=1, perm=True, target=T(kind="self")),
            Step(op="buff_health", amount=1, perm=True, target=T(kind="self")),
            Step(op="grant_keyword", keyword="permanent_haste", cls="perm",
                 target=T(kind="self")),
            Step(op="generate", card_type="combat", count=2),
        ],
    )
    game = make_game()
    player = game.state.players[0]
    cat = player.shikigami[0]
    game.attach_invocation("九命", player=0, target=Ref(player=0, shikigami=0), count=5)
    cat.perm_keywords.extend(["no_revive", "no_revive"])
    cat.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    player.orb = 9

    F.play(game, 0, 10010153)

    assert cat.in_play and game._can_revive(cat)
    assert len(cat.invocations) == 2
    assert (cat.perm_power, cat.perm_health) == (1, 1)
    assert cat.perm_keywords.count("permanent_haste") == 1
    generated = [c for c in player.hand if c.generated]
    assert len(generated) == 2
    assert all(db.cards[c.id].card_type == "combat" for c in generated)


def test_response_revive_followup_attack_has_combat_immunity(db, make_game):
    """报复响应被攻击后：若已气绝则复活并额外攻击，该攻击免疫反击伤害。"""
    db.cards[10010151] = F.card(
        10010151, card_type="combat", token=True, keywords=["trigger"],
        response=F.block(when="on_before_assault", condition={"victim_shikigami": "self"}),
        temp_grants=[F.block(
            Step(op="revive", target=T(kind="self")),
            Step(op="grant_immunity", scope="next_battle", target=T(kind="self")),
            Step(op="launch_attack", target=T(kind="self")),
            when="on_after_assault", condition={"battle_defeated": "self"},
        )],
    )
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    enemy.orb = 9
    enemy.shield = 0
    enemy.shikigami[0].base_power = 10
    enemy.shikigami[0].base_health = 20
    enemy.shikigami[0].health = 20
    player.combat_index = 0
    F.give(game, 0, 10010151)

    game.state.active = 1
    enemy.assaults_left = 1
    game.apply({"op": "assault", "index": 0})

    cat = player.shikigami[0]
    assert cat.in_play and cat.health == cat.max_health, (game.history, game.state.settle_log)
    assert enemy.shikigami[0].health == 14  # 首次反击 3 + 追加攻击 3
    assert enemy.quest_counts.get("attack", 0) == 1
    assert player.quest_counts.get("attack", 0) == 1  # 追加攻击归属九命猫一方
    assert 10010151 in [c.id for c in player.graveyard]


def test_response_conditional_combat_power_not_repeated(db, make_game):
    """响应插入战斗的条件战力只提取一次，且随战斗结束清理。"""
    db.cards[10010151] = F.card(
        10010151, card_type="combat", token=True, keywords=["trigger"],
        response=F.block(when="on_before_assault", condition={"victim_shikigami": "self"}),
        steps=[Step(op="buff_power", amount=2, target=T(kind="self"),
                    condition={"shikigami_active": 100101})],
    )
    game = make_game()
    player, enemy = game.state.players
    player.orb = enemy.orb = 9
    enemy.shield = 0
    enemy.shikigami[0].base_power = 1
    enemy.shikigami[0].base_health = 20
    enemy.shikigami[0].health = 20
    player.combat_index = 0
    F.give(game, 0, 10010151)

    game.state.active = 1
    enemy.assaults_left = 1
    game.apply({"op": "assault", "index": 0})

    assert enemy.shikigami[0].health == 15  # 基础 3 + 条件战力 2，仅一段攻击
    assert player.shikigami[0].temp_power == 0


def _pre_battle_combat(db):
    db.cards[10010151] = F.card(
        10010151, card_type="combat", token=True, keywords=["hunt"],
        target=T(kind="choose", pool="enemy_shikigami"),
        steps=[
            Step(op="buff_power", amount=2),
            Step(op="pre_battle_attack", at="chosen", skip_if_target_defeated=True,
                 continue_on_defeat=True),
        ],
    )


def test_pre_battle_attack_does_not_inherit_card_power(db, make_game):
    """前置额外攻击不吃战斗牌力量；攻击者未气绝时原战斗保留该力量。"""
    _pre_battle_combat(db)
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    defender = enemy.shikigami[1]
    defender.level = 1
    defender.base_power = 0
    defender.base_health = 20
    defender.health = 20
    enemy.shikigami[0].base_power = 0

    game.apply({"op": "play_card", "uid": F.give(game, 0, 10010151).uid,
                "target": Ref(player=1, shikigami=1)})

    assert defender.health == 12  # 前置 3 + 原战斗（3 + 2）
    assert player.shikigami[0].temp_power == 0


def test_pre_battle_attack_target_defeat_skips_original(db, make_game):
    """前置攻击击杀原追猎目标后，不再执行原战斗并清理本牌力量。"""
    _pre_battle_combat(db)
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    defender = enemy.shikigami[1]
    defender.level = 1
    defender.base_power = 0
    defender.health = 2
    before = game.current.quest_counts.get("attack", 0)

    game.apply({"op": "play_card", "uid": F.give(game, 0, 10010151).uid,
                "target": Ref(player=1, shikigami=1)})

    assert defender.defeated
    assert game.current.quest_counts["attack"] == before + 1
    assert player.shikigami[0].temp_power == 0


def test_pre_battle_attacker_defeat_continues_original_without_card_power(db, make_game):
    """前置攻击中即使复活过也算气绝过：原战斗继续，但不享本牌力量。"""
    _pre_battle_combat(db)
    db.shikigami[100101].ability = F.block(
        Step(op="revive", target=T(kind="self")),
        when="on_shikigami_defeated", trigger_when_defeated=True,
    )
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    defender = enemy.shikigami[1]
    defender.level = 1
    defender.base_power = 10
    defender.base_health = 20
    defender.health = 20

    game.apply({"op": "play_card", "uid": F.give(game, 0, 10010151).uid,
                "target": Ref(player=1, shikigami=1)})

    assert player.shikigami[0].in_play
    assert defender.health == 14  # 前置 3 + 原战斗 3；复活后不回补本牌 +2
    assert player.shikigami[0].temp_power == 0


def test_faction_play_count_before_effect_and_turn_reset(db, make_game):
    """使用前第二张红莲牌（含自己的牌）触发临时增益，回合计数重置。"""
    db.shikigami[100101].ability = F.block(
        Step(op="buff_power", amount=1, target=T(kind="self")),
        Step(op="buff_health", amount=1, target=T(kind="self")),
        when="on_before_card_play",
        condition={"player": "self", "card_faction": "红莲", "faction_use_count": 2},
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    fire = player.shikigami[0]
    fire.level = 3

    F.play(game, 0, 10010101)
    assert (fire.temp_power, fire.temp_health) == (0, 0)
    F.play(game, 0, 10010201)
    assert (fire.temp_power, fire.temp_health) == (1, 1)
    F.play(game, 0, 10010102)
    assert (fire.temp_power, fire.temp_health) == (1, 1)
    F.pass_turns(game, 2)
    player.orb = 9
    F.play(game, 0, 10010103)
    assert (fire.temp_power, fire.temp_health) == (1, 1)


def test_assault_boost_fast_condition_negative(db, make_game):
    """没有力量、护甲或关键词出击加成时不获得瞬发。"""
    db.cards[10010151] = F.card(
        10010151, card_type="combat", token=True,
        conditional_keywords=[{"keyword": "fast", "assault_boosts_nonzero": True}],
        steps=[Step(op="consume_assault_boosts")],
    )
    game = make_game()
    card = F.give(game, 0, 10010151)
    assert not game._fast_applies(game.state.players[0], db.cards[card.id], card)


def test_friendly_other_stat_aura_threshold_count_and_faction(db, make_game):
    """同一动态光环支持力量阈值存在性与每个未气绝派系式神计数。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=3, form_health=10, token=True,
        steps=[Step(op="stat_aura", kind="friendly_other_count", min_power=6,
                    power=3, cap=1)],
    )
    db.cards[10010152] = F.card(
        10010152, card_type="form", form_power=3, form_health=10, token=True,
        steps=[Step(op="stat_aura", kind="friendly_other_count", faction="红莲",
                    alive=True, power=1, health=1)],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    player.shikigami[2].level = 1
    player.shikigami[2].faction = "红莲"
    player.shikigami[2].defeated = True

    F.play(game, 0, 10010151)
    assert player.shikigami[0].eff_power == 3
    player.shikigami[1].temp_power = 5
    game._refresh_stat_auras()
    assert player.shikigami[0].eff_power == 6

    F.play(game, 0, 10010152)
    game._refresh_stat_auras()
    # 形态替换清除旧光环；新光环仅计存活的 1 号位。
    assert player.shikigami[0].eff_power == 4
    assert player.shikigami[0].max_health == 11


def test_conditional_stat_aura_converges_after_linked_health_change(db, make_game):
    """人面树生命降力后，蛮勇剑豪依赖该力量的条件光环须在同一结算点撤销。"""
    db.shikigami[100101].keywords.append("power_eq_health")
    db.shikigami[100101].power = 3
    db.shikigami[100101].health = 6
    db.shikigami[100102].power = 3
    game = make_game()
    _pa, pb = F.battle_setup(game, {0: 1, 1: 1})
    target, holder = pb.shikigami[:2]
    pb.ext.setdefault("stat_auras", []).append({
        "kind": "friendly_other_count", "holder": [1, 1],
        "min_power": 6, "power": 3, "cap": 1,
    })
    game._refresh_stat_auras()
    assert target.eff_power == 6
    assert holder.eff_power == 6

    game.deal_to_shikigami(Ref(player=1, shikigami=0), 1, None)
    game._drain_queue()
    assert target.health == 5
    assert target.eff_power == 5
    assert holder.eff_power == 3


def test_power_zero_iteration_uses_previous_aura_snapshot(db, make_game, monkeypatch):
    """力量覆写分支也必须读取上一轮 overlay，条件光环不得提前稳定到旧值。"""
    from core.registry import STAT_AURAS

    def add_six(_game, _aura, _pi, src):
        src.ext["dyn_power"] += 6

    monkeypatch.setitem(STAT_AURAS, "test_add_six", add_six)
    game = make_game()
    player, _pb = F.battle_setup(game, {0: 1, 1: 1})
    target, holder = player.shikigami[:2]
    target.ext["power_zero"] = True
    # 条件先于实际授予求值，必须靠上一轮 overlay 看到目标已达到 6。
    player.ext["stat_auras"] = [
        {"kind": "friendly_other_count", "holder": [0, 1],
         "min_power": 6, "power": 3, "cap": 1},
        {"kind": "test_add_six", "holder": [0, 0]},
    ]

    game._refresh_stat_auras()

    assert target.eff_power == 6
    assert holder.eff_power == 4  # 基础 1 + 条件光环 3


def test_mutually_incompatible_stat_auras_detect_state_cycle(db, make_game, monkeypatch):
    """DIY 条件光环互相否定对方时检测状态环，不无限迭代或污染读取快照。"""
    from core.registry import STAT_AURAS

    def low_power(_game, aura, _pi, src):
        other = next(s for s in aura["all"] if s is not src)
        if other.eff_power <= 3:
            src.ext["dyn_power"] += 3

    def high_power(_game, aura, _pi, src):
        other = next(s for s in aura["all"] if s is not src)
        if other.eff_power >= 6:
            src.ext["dyn_power"] += 3

    monkeypatch.setitem(STAT_AURAS, "test_low_power", low_power)
    monkeypatch.setitem(STAT_AURAS, "test_high_power", high_power)
    game = make_game()
    player, _pb = F.battle_setup(game, {0: 1, 1: 1})
    for index, kind in enumerate(("test_low_power", "test_high_power")):
        player.ext.setdefault("stat_auras", []).append({
            "kind": kind, "holder": [0, index], "all": list(player.shikigami),
        })
    monkeypatch.setattr("core.engine.MAX_STAT_AURA_PASSES", 8, raising=False)

    game._refresh_stat_auras()

    assert all("_aura_read_power" not in s.ext and "_aura_read_health" not in s.ext
               for s in player.shikigami)
    assert any("状态刷新循环" in str(entry) for entry in game.state.timeline)


def test_stat_aura_cycle_detection_includes_noninitial_transient(db, make_game, monkeypatch):
    """状态环检测覆盖长前缀：1→2→3→4→5→4 中的初始状态不属于循环。"""
    from core.registry import STAT_AURAS

    def transient(_game, _aura, _pi, src):
        step = int(src.ext.get("transient_probe", 0)) + 1
        src.ext["transient_probe"] = step
        src.ext["dyn_power"] += step if step <= 3 else (4 if step % 2 == 0 else 5)

    monkeypatch.setitem(STAT_AURAS, "test_transient", transient)
    game = make_game()
    player, _pb = F.battle_setup(game, {0: 1})
    player.ext["stat_auras"] = [{"kind": "test_transient", "holder": [0, 0]}]

    game._refresh_stat_auras()

    assert player.shikigami[0].ext["transient_probe"] == 6
    assert any("状态刷新循环" in str(entry) for entry in game.state.timeline)


def test_power_eq_health_is_evaluated_after_other_auras_and_power_zero(db, make_game):
    """力量=生命最后求值，先叠加其他光环与力量覆写，不能直接读取初始力量。"""
    game = make_game()
    player = game.current
    player.ext["stat_auras"] = [
        {"kind": "friendly_faction", "scope": "game", "source_id": 100101,
         "faction": "红莲", "power": 1, "health": 1}]
    shiki = player.shikigami[1]
    shiki.level = 1
    shiki.faction = "红莲"
    shiki.base_power = 2
    shiki.base_health = 4
    shiki.health = 4
    shiki.perm_keywords.append("power_eq_health")

    game._refresh_stat_auras()
    assert shiki.eff_power == 6  # 基础力量 2 + 光环 1 + 生命 5 - 基础力量 2 = 6

    shiki.ext["power_zero"] = True
    game._refresh_stat_auras()
    assert shiki.eff_power == 1  # 基础力量与力量=生命均被覆写，其他光环 +1 仍保留


def test_dynamic_lethal_aura_emits_single_defeated_stat_snapshot(db, make_game):
    """动态生命上限致死时，后续小卡刷新不得重入并重复记录气绝者快照。"""
    game = make_game()
    player = game.current
    source, victim = player.shikigami[:2]
    source.level = 1
    source.faction = "红莲"
    victim.level = 1
    victim.faction = "红莲"
    victim.base_health = 1
    victim.health = 1
    player.ext["stat_auras"] = [
        {"kind": "friendly_faction", "scope": "game", "source_id": source.id,
         "faction": "红莲", "health": -1}]

    game._refresh_stat_auras()

    assert victim.defeated
    snapshots = [event for event in game.state.timeline
                 if event.get("k") == "v" and event.get("v") == "stat"
                 and event.get("p") == 0 and event.get("s") == 1]
    assert len(snapshots) == 1


def test_friendly_faction_stat_aura_tracks_sources_and_once_key(db, make_game):
    """同 once_key 按来源独立；来源换座、气绝与复活均正确重算其他同派系式神。"""
    for card_id in (10010151, 10010251):
        db.cards[card_id] = F.card(
            card_id, shikigami=card_id // 100, token=True,
            steps=[Step(op="stat_aura", kind="friendly_faction", scope="game",
                        faction="红莲", power=1, health=1, once_key="awaken_faction")],
        )
    game = make_game()
    player, _ = F.battle_setup(game, {0: 1, 1: 1, 2: 1})
    for shiki in player.shikigami[:3]:
        shiki.faction = "红莲"
    F.play(game, 0, 10010151)
    F.play(game, 0, 10010251)
    source = player.shikigami[0]
    other = player.shikigami[1]
    target = player.shikigami[2]

    assert len(player.ext["stat_auras"]) == 2
    assert (target.ext["dyn_power"], target.ext["dyn_health"]) == (2, 2)
    assert (source.ext["dyn_power"], source.ext["dyn_health"]) == (1, 1)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)

    player.shikigami[0], player.shikigami[1] = other, source
    game._refresh_stat_auras()
    assert (target.ext["dyn_power"], target.ext["dyn_health"]) == (2, 2)

    source.health = 0
    game.check_defeated(Ref(player=0, shikigami=1))
    game._drain_queue()
    assert (target.ext["dyn_power"], target.ext["dyn_health"]) == (1, 1)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (0, 0)

    game._revive(player, 0, 1)
    assert (target.ext["dyn_power"], target.ext["dyn_health"]) == (2, 2)
    assert (other.ext["dyn_power"], other.ext["dyn_health"]) == (1, 1)


def test_heal_overheal_converts_to_power_even_at_full_health(db, make_game):
    """本步治疗过量转力量：满血时全额转化，普通治疗事件仍照常发出。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="heal", amount=2, overheal_power=1, target=T(kind="self"))],
    )
    game = make_game()
    shiki = game.state.players[0].shikigami[0]

    F.play(game, 0, 10010151)
    assert shiki.health == shiki.max_health
    assert shiki.temp_power == 2
    assert "on_heal" in game.history


def test_keyword_only_assault_boost_is_consumed(db, make_game):
    """仅有关键词的出击加成也满足瞬发条件并被夜袭型效果消耗。"""
    db.cards[10010151] = F.card(
        10010151, card_type="combat", token=True,
        conditional_keywords=[{"keyword": "fast", "assault_boosts_nonzero": True}],
        steps=[Step(op="consume_assault_boosts")],
    )
    game = make_game()
    player = game.state.players[0]
    player.ext["boost_keyword"] = "haste"
    player.orb = 1
    card = F.give(game, 0, 10010151)

    game.apply({"op": "play_card", "uid": card.uid})
    assert player.fast_used and player.orb == 1
    assert "boost_keyword" not in player.ext


def test_transformed_defeat_does_not_trigger_original_revive_but_retains_invocation(db, make_game):
    """变形物气绝不触发原式神基础复活；还原后的原式神仍保留九命。"""
    _stackable_retained_invocation(db)
    db.shikigami[10010199] = F.shiki(10010199, kind="transform", power=1, health=1)
    db.shikigami[100101].ability = F.block(
        Step(op="revive", target=T(kind="self")),
        Step(op="attach_invocation", name="九命", target=T(kind="self")),
        when="on_shikigami_defeated", trigger_when_defeated=True,
        condition={"transformed_not": True},
    )
    game = make_game()
    player = game.state.players[0]
    game.attach_invocation("九命", player=0, target=Ref(player=0, shikigami=0), count=2)
    game._transform_shikigami(player, 0, 10010199)
    player.shikigami[0].health = 0

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    original = player.shikigami[0]
    assert original.id == 100101 and original.defeated
    assert len(original.invocations) == 2


def test_conditional_mod_exclusive_tier_refreshes_between_generate_and_play(db, make_game):
    """怒目档位在生成点获得低档后，达到阈值的使用点应替换为高档而非累加。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=3, form_health=20, token=True,
        conditional_mods=[
            {"damage_taken_game_le": 19, "exclusive_group": "damage_tier",
             "mods": {"enhance": 2}},
            {"damage_taken_game_ge": 20, "exclusive_group": "damage_tier",
             "mods": {"enhance": 6}},
        ],
    )
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, token=True,
        steps=[Step(op="generate", card_id=10010151)],
    )

    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    monk = player.shikigami[0]
    monk.base_health = 40
    monk.health = 40
    F.play(game, 0, 10010251)
    generated = next(c for c in player.hand if c.generated)
    assert generated.mods["enhance"] == 2
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 20, None)

    game.apply({"op": "play_card", "uid": generated.uid})
    assert monk.form is generated
    assert generated.mods["enhance"] == 6

    low = make_game(seed=2)
    low_player = low.state.players[0]
    low_player.orb = 9
    low_player.shikigami[1].level = 1
    F.play(low, 0, 10010251)
    low_card = next(c for c in low_player.hand if c.generated)
    low.apply({"op": "play_card", "uid": low_card.uid})
    assert low_card.mods["enhance"] == 2


def test_invocation_threshold_also_exiles_current_form_after_form_leave(db, make_game):
    """五层时结附中的专属形态也移除，随后形态离场不会把它重新留在墓地。"""
    _stackable_retained_invocation(db, threshold=True)
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=2, form_health=10, token=True)
    game = make_game()
    player = game.state.players[0]
    F.play(game, 0, 10010151)
    form = player.shikigami[0].form

    game.attach_invocation("九命", player=0, target=Ref(player=0, shikigami=0), count=5)
    game._drain_queue()

    assert player.shikigami[0].defeated
    assert form in player.zones["exiled"]
    assert form not in player.graveyard
    remaining = [(zone, c.id) for zone, cards in player.zones.items() if zone != "exiled"
                 for c in cards if game._card_belongs_to(db.cards[c.id], 100101)
                 and c.id != 10010107]
    assert not remaining, remaining


def test_invocation_count_reduction_uses_owner_card_protection(db, make_game):
    """其他式神效果驱动的减量会被拒绝；所属式神自身效果可正常减少九命。"""
    _stackable_retained_invocation(db)
    for owner in (100101, 100102):
        db.cards[owner * 100 + 51] = F.card(
            owner * 100 + 51, shikigami=owner, token=True,
            target=T(kind="choose", pool="friendly_shikigami"),
            steps=[Step(op="inv_count_mod", name="九命", add=-1)],
        )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    cat = Ref(player=0, shikigami=0)
    game.attach_invocation("九命", player=0, target=cat, count=2)

    F.play(game, 0, 10010251, target=cat)
    assert len(player.shikigami[0].invocations) == 2
    assert not any("灵咒【九命】数量" in line for line in game.state.log)
    F.play(game, 0, 10010151, target=cat)
    assert len(player.shikigami[0].invocations) == 1


def test_form_snapshot_replaces_previous_use_on_same_instance(db, make_game):
    """同一形态实例回手再用时覆盖旧实时快照，持久增强不重复也不被覆盖。"""
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=2, form_health=5, token=True,
        steps=[Step(op="snapshot_form",
                    power={"faction_stats": {"faction": "红莲", "scope": "friendly_others",
                                             "value": "power"}},
                    health={"faction_stats": {"faction": "红莲", "scope": "friendly_others",
                                              "value": "health"}},
                    faction="红莲", copy_keywords=["critical"])],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    player.shikigami[1].keywords.append("critical")
    player.card_mods[10010151] = {"form_power_delta": 2}

    F.play(game, 0, 10010151)
    shiki = player.shikigami[0]
    card = shiki.form
    assert (shiki.base_power, shiki.base_health) == (5, 11), card.mods  # 2 + 持久2 + 快照1
    assert "critical" in shiki.keywords

    game._destroy_form(player, 0, "测试回手")
    game.move_card(player, card, "hand")
    player.shikigami[1].temp_power = 2
    player.shikigami[1].keywords.remove("critical")
    game.apply({"op": "play_card", "uid": card.uid})

    assert shiki.form is card
    assert (shiki.base_power, shiki.base_health) == (7, 11)  # 本次快照 3，而非旧1+新3
    assert "critical" not in shiki.keywords
    assert card.mods["form_power_delta"] == 5  # 持久2 + 当前快照3


def test_basic_boost_shield_supports_dynamic_faction_count(db, make_game):
    """义盟型鼓舞护甲支持派系数量×2；力量与固定数值路径保持原接口。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="basic_boost", power=1, shield={
            "faction_stats": {"faction": "红莲", "scope": "friendly_others",
                              "value": "count"},
            "per": 2,
        })],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1
    player.shikigami[2].level = 1
    player.shikigami[2].faction = "红莲"

    F.play(game, 0, 10010151)
    assert player.assault_boosts[-1]["power"] == 1
    assert player.assault_boosts[-1]["shield"] == 4


def test_field_pick_timeout_uses_choice_answer(db):
    """联机超时对当前幻境选择使用 choice，而非把复合选项误作 uid。"""
    from server.room import Room
    room = Room("TEST", db, rng=random.Random(1))
    pending = {"kind": "field_pick", "player": 0, "options": ["0:10", "1:11"]}

    cmd, _notice = room._timeout_choice_command(pending)
    assert cmd["op"] == "choose" and cmd["player"] == 0
    assert cmd["choice"] in pending["options"]
    assert "uid" not in cmd


def test_enraged_clears_when_initiative_kill_ends_battle_early(db, make_game):
    """先攻致死且无贯通会提前终止战斗，仍属于攻击后并清除全部激怒。"""
    game = make_game()
    player, enemy = game.state.players
    attacker = player.shikigami[0]
    attacker.keywords.extend(["initiative", "enraged", "enraged"])
    attacker.perm_keywords.append("enraged")
    defender = enemy.shikigami[0]
    defender.health = 1
    enemy.combat_index = 0

    game.apply({"op": "assault", "index": 0})
    assert defender.defeated
    assert not game._has_keyword(attacker, "enraged")


def test_cancelled_attack_does_not_clear_enraged(db, make_game):
    """攻击在宣言阶段被取消时不进入攻击后，激怒保留。"""
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, token=True, keywords=["trigger"],
        response=F.block(Step(op="cancel_attack"), when="on_before_assault"),
    )
    game = make_game()
    player, enemy = game.state.players
    player.shikigami[0].keywords.append("enraged")
    enemy.shikigami[1].level = 1
    enemy.orb = 9
    F.give(game, 1, 10010251)

    game.apply({"op": "assault", "index": 0})
    assert game._has_keyword(player.shikigami[0], "enraged")


def test_field_choice_excludes_enemy_veil_by_candidate_owner(db, make_game):
    """双方幻境取对象选择按候选所属方过滤敌方帷幕，而非只看 side 参数。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="field_op", side="any", pick="choose", action="intensity", amount=3)],
    )
    db.cards[10010152] = F.card(10010152, card_type="field", intensity=2, token=True)
    game = make_game()
    for pi in (0, 1):
        card = F.CardInstance(uid=game.state.next_uid, id=10010152)
        game.state.next_uid += 1
        game._summon_field(pi, card, db.cards[card.id], None, "测试")
    game.state.players[1].fields[0].keywords.append("veil")

    F.play(game, 0, 10010151)
    pending = game.state.pending_choice
    assert pending is not None
    assert len(pending["options"]) == 1
    assert pending["options"][0].startswith("0:")


def test_faction_relation_and_event_endpoint_factions(db, make_game):
    """事件来源/受伤者派系按当前式神派系读取；关系任一端为牌手即不成立。"""
    game = make_game()
    source = Ref(player=0, shikigami=0)
    victim = Ref(player=1, shikigami=0)
    event = {"source": source, "victim": victim}
    same = {"left": "source", "right": "victim", "relation": "same"}
    different = {"left": "source", "right": "victim", "relation": "different"}

    assert targets.match_condition(game, {"source_faction": "红莲"}, event, 0)
    assert targets.match_condition(game, {"victim_faction": "红莲"}, event, 0)
    assert targets.match_condition(game, {"faction_relation": same}, event, 0)
    assert not targets.match_condition(game, {"faction_relation": different}, event, 0)

    game.state.players[1].shikigami[0].faction = "青岚"
    assert not targets.match_condition(game, {"victim_faction": "红莲"}, event, 0)
    assert targets.match_condition(game, {"victim_faction": "青岚"}, event, 0)
    assert not targets.match_condition(game, {"faction_relation": same}, event, 0)
    assert targets.match_condition(game, {"faction_relation": different}, event, 0)

    for endpoint in ("source", "victim"):
        player_event = dict(event)
        player_event[endpoint] = Ref(player=event[endpoint].player)
        assert not targets.match_condition(game, {"faction_relation": same}, player_event, 0)
        assert not targets.match_condition(game, {"faction_relation": different}, player_event, 0)
        assert not targets.match_condition(
            game, {f"{endpoint}_faction": "红莲"}, player_event, 0)


def _count_removals_as_temp_power(db, sid=100101):
    db.shikigami[sid].ability = F.block(
        Step(op="buff_power", amount={"removal_count": "self"}, target=T(kind="self")),
        when="on_target_removed", condition={"source_shikigami": "self"},
    )


def test_actual_removal_shield_only_and_ledger(db, make_game):
    """仅正护甲的实际移除计入一次；零护甲与破甲均不触发，动态值读取累计次数。"""
    _count_removals_as_temp_power(db)
    db.cards[10010151] = F.card(
        10010151, token=True, target=T(kind="choose", pool="any_character"),
        steps=[Step(op="strip_shield", only="shield")],
    )
    game = make_game()
    player, enemy = F.battle_setup(game)
    source = player.shikigami[0]
    victim = enemy.shikigami[0]
    target = Ref(player=1, shikigami=0)
    removed_events = []
    original_emit = game.emit

    def record_emit(name, **payload):
        if name == "on_target_removed":
            removed_events.append(payload)
        return original_emit(name, **payload)

    game.emit = record_emit
    F.play(game, 0, 10010151, target=target)
    assert player.ext.get("removal_counts_game", {}) == {}
    victim.shield = -3
    F.play(game, 0, 10010151, target=target)
    assert victim.shield == -3
    assert player.ext.get("removal_counts_game", {}) == {}

    victim.shield = 3
    F.play(game, 0, 10010151, target=target)
    assert victim.shield == 0
    assert player.ext["removal_counts_game"] == {100101: 1}
    assert source.temp_power == 1
    assert game.history.count("on_target_removed") == 1
    assert len(removed_events) == 1
    event = removed_events[0]
    assert event["source"] == Ref(player=0, shikigami=0)
    assert event["target_kind"] == "shield" and event["target"] == target
    assert event["amount"] == 1


def test_actual_removal_form_runs_leave_chain(db, make_game):
    """无形态为空操作；实际移除形态先走完整离场能力，再计一次移除。"""
    _count_removals_as_temp_power(db)
    db.cards[10010151] = F.card(
        10010151, token=True, target=T(kind="choose", pool="any_shikigami"),
        steps=[Step(op="destroy_form")],
    )
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, card_type="form", form_power=2, form_health=5,
        token=True,
        abilities=[F.block(
            Step(op="buff_power", amount=1, target=T(kind="self")),
            when="on_form_destroyed", condition={"target_shikigami": "self"},
        )],
    )
    game = make_game()
    player, _enemy = F.battle_setup(game)
    player.shikigami[1].level = 1
    target = Ref(player=0, shikigami=1)

    F.play(game, 0, 10010151, target=target)
    assert player.ext.get("removal_counts_game", {}) == {}
    F.play(game, 0, 10010251)
    form = player.shikigami[1].form
    F.play(game, 0, 10010151, target=target)

    assert player.shikigami[1].form is None
    assert form in player.graveyard
    assert player.shikigami[1].temp_power == 1
    assert player.ext["removal_counts_game"] == {100101: 1}
    assert game.history.count("on_form_destroyed") == 1
    assert game.history.count("on_target_removed") == 1


def test_actual_removal_field_runs_full_destroy_chain(db, make_game):
    """无合法幻境不记账；显式移除完整触发消灭前后事件与消灭前能力。"""
    _count_removals_as_temp_power(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="field_op", side="enemy", pick="first", action="destroy")],
    )
    db.cards[10010251] = F.card(
        10010251, shikigami=100102, card_type="field", intensity=2, token=True,
        abilities=[F.block(
            Step(op="buff_power", amount=1, target=T(kind="self")),
            when="on_before_field_destroy",
        )],
    )
    game = make_game()
    player, enemy = F.battle_setup(game)

    F.play(game, 0, 10010151)
    assert player.ext.get("removal_counts_game", {}) == {}
    field_card = F.CardInstance(uid=game.state.next_uid, id=10010251)
    game.state.next_uid += 1
    game._summon_field(1, field_card, db.cards[10010251], None, "测试")
    F.play(game, 0, 10010151)

    assert enemy.fields == [] and field_card in enemy.graveyard
    assert enemy.shikigami[1].temp_power == 1
    assert player.ext["removal_counts_game"] == {100101: 1}
    before = game.history.index("on_before_field_destroy")
    after = game.history.index("on_field_destroyed")
    removed = game.history.index("on_target_removed")
    assert before < after < removed


def test_damage_defeat_does_not_count_as_actual_removal(db, make_game):
    """普通伤害造成气绝不是移除，不触发事件或累计账本。"""
    _count_removals_as_temp_power(db)
    game = make_game()
    player, enemy = F.battle_setup(game)
    enemy.shikigami[0].health = 1

    game.deal_to_shikigami(
        Ref(player=1, shikigami=0), 1, Ref(player=0, shikigami=0))
    game._drain_queue()

    assert enemy.shikigami[0].defeated
    assert player.ext.get("removal_counts_game", {}) == {}
    assert "on_target_removed" not in game.history


def test_positive_perm_gain_filter_and_transfer(db, make_game):
    """觉醒型双方目标排除自身、气绝及 0/0；正增益分别转移且每个目标只记一次。"""
    db.shikigami[100608] = F.shiki(100608)
    for n in range(1, 9):
        cid = 10060800 + n
        db.cards[cid] = F.card(cid, shikigami=100608, level=(n - 1) % 3 + 1)
    _count_removals_as_temp_power(db, 100608)
    db.cards[10060851] = F.card(
        10060851, shikigami=100608, token=True,
        target=T(kind="choose", pool="any_shikigami", exclude_shikigami=100608,
                 perm_gain_positive=True, optional=True),
        steps=[Step(op="transfer_positive_perm_bonus")],
    )
    game = make_game(team=[100608, 100102, 100103, 100104])
    player, enemy = F.battle_setup(game)
    for shiki in player.shikigami[1:]:
        shiki.level = 1
    source = player.shikigami[0]
    mixed = player.shikigami[1]
    mixed.perm_power, mixed.perm_health = 2, -1
    player.shikigami[2].perm_power = 4
    player.shikigami[2].defeated = True
    enemy_target = enemy.shikigami[1]
    enemy_target.perm_power, enemy_target.perm_health = 3, -2
    card = F.give(game, 0, 10060851)

    assert game.legal_targets(0, card) == [
        Ref(player=0, shikigami=1), Ref(player=1, shikigami=1),
    ]
    with pytest.raises(IllegalAction):
        F.play(game, 0, 10060851, target=Ref(player=0, shikigami=3))
    assert player.ext.get("removal_counts_game", {}) == {}

    game.apply({"op": "play_card", "uid": card.uid,
                "target": Ref(player=0, shikigami=1)})
    assert (mixed.perm_power, mixed.perm_health) == (0, -1)
    assert (source.perm_power, source.perm_health) == (2, 0)
    assert player.ext["removal_counts_game"] == {100608: 1}
    assert source.temp_power == 1

    both = player.shikigami[3]
    both.perm_power, both.perm_health = 1, 2
    F.play(game, 0, 10060851, target=Ref(player=0, shikigami=3))
    assert (both.perm_power, both.perm_health) == (0, 0)
    assert (source.perm_power, source.perm_health) == (3, 2)
    assert player.ext["removal_counts_game"] == {100608: 2}
    assert source.temp_power == 3

    F.play(game, 0, 10060851, target=Ref(player=1, shikigami=1))
    assert (enemy_target.perm_power, enemy_target.perm_health) == (0, -2)
    assert (source.perm_power, source.perm_health) == (6, 2)
    assert player.ext["removal_counts_game"] == {100608: 3}
    assert source.temp_power == 6


def test_actual_removal_deck_type_memo_overwrites_empty_result(db, make_game):
    """同一效果连续磨牌时，空库覆盖上一轮类型；后续类型条件不得复用旧 memo。"""
    _count_removals_as_temp_power(db)
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[
            Step(op="remove_deck", side="self", position="top",
                 memo="removed_card_type"),
            Step(op="buff_power", amount=1, target=T(kind="self"),
                 condition={"memo_card_type": "spell"}),
            Step(op="remove_deck", side="self", position="top",
                 memo="removed_card_type"),
            Step(op="buff_power", amount=1, target=T(kind="self"),
                 condition={"memo_card_type": "spell"}),
        ],
    )
    game = make_game()
    player, _enemy = F.battle_setup(game)
    player.deck.clear()
    top = F.CardInstance(uid=game.state.next_uid, id=10010101)
    game.state.next_uid += 1
    player.deck.append(top)

    F.play(game, 0, 10010151)

    assert player.deck == [] and player.zones["exiled"] == [top]
    assert player.ext["removal_counts_game"] == {100101: 1}
    assert player.shikigami[0].temp_power == 2
    assert game.history.count("on_target_removed") == 1


def test_form_snapshot_accumulate_preserves_previous_instance_bonus(db, make_game):
    """accumulate=True 回手再用时累加本次动态快照；默认覆盖模式由既有测试守护。"""
    amount = {"faction_stats": {"faction": "红莲", "scope": "friendly_others",
                                "alive": True, "value": "count"}}
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=2, form_health=5, token=True,
        steps=[Step(op="snapshot_form", power=amount, health=amount, accumulate=True)],
    )
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    player.shikigami[1].level = 1

    F.play(game, 0, 10010151)
    shiki = player.shikigami[0]
    card = shiki.form
    assert (shiki.base_power, shiki.base_health) == (3, 6)

    game._destroy_form(player, 0, "测试回手")
    game.move_card(player, card, "hand")
    player.shikigami[2].level = 1
    player.shikigami[2].faction = "红莲"
    game.apply({"op": "play_card", "uid": card.uid})

    assert shiki.form is card
    assert (shiki.base_power, shiki.base_health) == (5, 8)
    assert card.mods["form_power_delta"] == 3
    assert card.mods["form_health_delta"] == 3


def test_invocation_aura_holder_target_self(db, make_game):
    """friendly_invocation 的 holder=self 只强化光环持有者，其他同灵咒己方式神不受影响。"""
    db.invocations["标记"] = InvocationDef(name="标记")
    db.cards[10010151] = F.card(
        10010151, card_type="form", form_power=2, form_health=5, token=True,
        steps=[Step(op="stat_aura", kind="friendly_invocation", name="标记",
                    holder="self", power=1, keywords=["haste"])],
    )
    game = make_game()
    player, _enemy = F.battle_setup(game)
    F.play(game, 0, 10010151)
    game.attach_invocation("标记", player=0, target=Ref(player=0, shikigami=0))
    game.attach_invocation("标记", player=0, target=Ref(player=0, shikigami=1))
    game._refresh_stat_auras()

    assert player.shikigami[0].eff_power == 3
    assert game._has_keyword(player.shikigami[0], "haste")
    assert player.shikigami[1].eff_power == 1
    assert not game._has_keyword(player.shikigami[1], "haste")


def test_repeat_count_uses_actual_removal_ledger(db, make_game):
    """repeat 的 removal_count 与身材动态值共用同一来源式神本局实际移除次数。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        steps=[Step(op="repeat", count={"removal_count": "self"}, steps=[
            Step(op="buff_power", amount=1, target=T(kind="self")),
        ])],
    )
    game = make_game()
    player, _enemy = F.battle_setup(game)
    player.ext["removal_counts_game"] = {100101: 3}

    F.play(game, 0, 10010151)

    assert player.shikigami[0].temp_power == 3


def test_play_condition_holder_has_invocation_uses_card_owner(db, make_game):
    """play_condition 的 holder 是卡牌所属式神，而非任意己方结附者。"""
    db.invocations["标记"] = InvocationDef(name="标记")
    db.cards[10010151] = F.card(
        10010151, token=True, play_condition={"holder_has_invocation": "标记"},
    )
    game = make_game()
    player, _enemy = F.battle_setup(game)
    card = F.give(game, 0, 10010151)
    game.attach_invocation("标记", player=0, target=Ref(player=0, shikigami=1))
    with pytest.raises(IllegalAction):
        game.apply({"op": "play_card", "uid": card.uid})

    game.attach_invocation("标记", player=0, target=Ref(player=0, shikigami=0))
    game.apply({"op": "play_card", "uid": card.uid})
    assert card in player.graveyard
