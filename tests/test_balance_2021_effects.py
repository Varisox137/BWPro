"""2021 年平衡性版本的效果与交互回归（真实 YAML 数据）。"""
from core.model import Ref
from tests import factories as F
from tests.factories import give, pass_turns, play


def _game(gdb, sid, date, level=3):
    game = F.mk_game(gdb.at_date(date), team=[sid, 100101, 100102, 100104],
                     check_deck=False)
    own, enemy = F.battle_setup(game, {0: level})
    return game, own, enemy


def _confirm_divine(game):
    pending = game.state.pending_choice
    assert pending is not None and pending["kind"] == "divine"
    game.apply({"op": "choose", "player": pending["player"], "confirm": True,
                "placements": [{"uid": uid, "zone": "top"}
                               for uid in pending["options"]]})


def test_destroy_damaged_enemy_and_damage_response(gdb):
    """记仇 20210204：主动消灭本回合伤害来源，牌手受敌方式神伤害时响应其来源。"""
    game, own, enemy = _game(gdb, 100108, 20210204, level=2)
    attacker = Ref(player=1, shikigami=0)
    game.deal_to_player(0, 1, attacker)
    play(game, 0, 10010806, target=attacker)
    assert enemy.shikigami[0].defeated

    game, own, enemy = _game(gdb, 100108, 20210204, level=2)
    response = give(game, 0, 10010806)
    pass_turns(game, 1)
    game.deal_to_player(0, 1, attacker)
    game._drain_queue()
    assert enemy.shikigami[0].defeated
    assert response in own.graveyard


def test_three_six_enhancement_grants_haste_only_in_new_version(gdb):
    """送祝福 20210330：三次 6 点增强追加[迅捷]，旧环境不提前获得。"""
    game, own, _ = _game(gdb, 100117, 20210330, level=1)
    own.ext["dice_six_count"] = 3
    target = own.shikigami[0]
    play(game, 0, 10011702, target=Ref(player=0, shikigami=0))
    assert "haste" in target.one_shot_keywords

    game, own, _ = _game(gdb, 100117, 20201224, level=1)
    own.ext["dice_six_count"] = 3
    target = own.shikigami[0]
    play(game, 0, 10011702, target=Ref(player=0, shikigami=0))
    assert "haste" not in target.one_shot_keywords


def test_field_play_divines_before_entry(gdb):
    """彼岸归航 20210330：使用时先占卜 2，再按既有幻境流程进场。"""
    game, _, _ = _game(gdb, 100305, 20210330)
    play(game, 0, 10030508)
    pending = game.state.pending_choice
    assert pending is not None and pending["kind"] == "divine" and pending["count"] == 2
    _confirm_divine(game)
    assert game.current.fields[-1].card.id == 10030508


def test_coffin_family_attack_has_battle_immunity(gdb):
    """棺材 20210330：复活跳跳家族后的当次攻击免疫战斗伤害，不再获得[不屈]。"""
    definition = gdb.at_date(20210330).shikigami[10040299]
    assert definition.coffin_assault_immunity is True
    assert "不屈" not in definition.text and "免疫战斗伤害" in definition.text


def test_combat_damage_to_player_attaches_invocation(gdb):
    """麓鸣·穿 20210330：命中式神不结附，伤害敌方牌手后才结附八尺琼曲玉。"""
    game, own, enemy = _game(gdb, 100408, 20210330, level=1)
    F.move(game, 1, 0)
    target = own.shikigami[0]
    play(game, 0, 10040801)
    assert not target.invocations
    game._retreat(enemy, 0)
    game._drain_queue()
    play(game, 0, 10040801)
    assert [entry["name"] for entry in target.invocations] == ["八尺琼曲玉"]


def test_divine_gain_orb_also_attaches_invocation(gdb):
    """月海潮生 20210204：占卜与得火后，为追月神结附宵月。"""
    game, own, _ = _game(gdb, 100503, 20210204, level=1)
    play(game, 0, 10050301)
    _confirm_divine(game)
    assert [entry["name"] for entry in own.shikigami[0].invocations] == ["宵月"]


def test_reconcile_snapshot_scopes_destroy_and_revive(gdb):
    """月盈则亏 20210204：只消灭敌方旧气绝者，只复活己方旧存活者。"""
    game, own, enemy = _game(gdb, 100503, 20210204)
    own.shikigami[2].level = 1
    own.shikigami[2].defeated = True
    own.shikigami[2].health = 0
    own.shikigami[2].revive_countdown = 3
    enemy.shikigami[1].defeated = True
    enemy.shikigami[1].health = 0
    enemy.shikigami[1].revive_countdown = 3
    own.ext["prev_turn_start_defeated"] = {
        "0:0": True, "0:2": False, "1:0": True, "1:1": False,
    }

    play(game, 0, 10050307)

    assert not own.shikigami[0].defeated       # 己方旧气绝者：不消灭
    assert not own.shikigami[2].defeated       # 己方旧存活者：复活
    assert enemy.shikigami[0].defeated         # 敌方旧气绝者：消灭
    assert enemy.shikigami[1].defeated         # 敌方旧存活者：不复活


def test_deck_top_match_grants_turn_power(gdb):
    """鬼童丸 20210330：牌顶本家牌改为本回合 +1 力量，非本家牌仍置底。"""
    game, own, _ = _game(gdb, 100506, 20210330, level=1)
    own.shikigami[0].temp_power = 0
    own.shikigami[0].ext["turn_power"] = 0
    own.deck[0].id = 10050601
    top = own.deck[0]
    game.emit("on_turn_start", player=0)
    game._drain_queue()
    assert own.shikigami[0].ext["turn_power"] == 1
    assert own.deck[0] is top

    own.shikigami[0].temp_power = 0
    own.shikigami[0].ext["turn_power"] = 0
    own.deck[0].id = 10010101
    top = own.deck[0]
    game.emit("on_turn_start", player=0)
    game._drain_queue()
    assert own.shikigami[0].temp_power == 0
    assert own.deck[-1] is top


def test_damage_auto_use_has_once_per_turn_gate(gdb):
    """冥界领路人 20210304：受伤自动使用魂狩改为每回合一次。"""
    definition = gdb.at_date(20210304).cards[10050951]
    ability = next(block for block in definition.abilities if block.when == "on_damage")
    assert ability.condition["turn_mark_not"] == "soul_hunt"
    assert ability.steps[0].op == "turn_mark"
    assert ability.steps[1].op == "auto_use"


def test_reveal_top_scales_damage_and_empty_deck_is_noop(gdb):
    for top_id, expected_health in ((10010101, 4), (10010407, 0)):
        game, own, enemy = _game(gdb, 100502, 20210422, level=2)
        top = own.deck[0]
        top.id = top_id
        deck_size = len(own.deck)
        enemy.shikigami[1].base_health = 6
        enemy.shikigami[1].health = 6

        play(game, 0, 10050206, target=Ref(player=1, shikigami=1))

        assert enemy.shikigami[1].health == expected_health
        assert len(own.deck) == deck_size and own.deck[0] is top

    game, own, enemy = _game(gdb, 100502, 20210422, level=2)
    enemy.shikigami[1].base_health = 6
    enemy.shikigami[1].health = 6
    own.deck.clear()
    play(game, 0, 10050206, target=Ref(player=1, shikigami=1))
    assert enemy.shikigami[1].health == 6
    assert 10050206 in [card.id for card in own.graveyard]
    assert not any("展示" in line for line in game.state.log)


def test_combat_power_applies_to_active_and_response(gdb):
    game, own, enemy = _game(gdb, 100206, 20210422, level=2)
    play(game, 0, 10020603)
    assert sum(s.max_health - s.health for s in enemy.shikigami) + 30 - enemy.health == 5
    assert own.shikigami[0].temp_power == 0

    game, own, enemy = _game(gdb, 100206, 20210422, level=2)
    own.combat_index = 0
    give(game, 0, 10020603)
    pass_turns(game, 1)
    game.apply({"op": "assault", "index": 0})
    assert sum(s.max_health - s.health for s in enemy.shikigami) + 30 - enemy.health == 5
    assert own.shikigami[0].temp_power == 0


def test_transformed_spell_loses_new_fast_keyword(gdb):
    game, own, _ = _game(gdb, 100104, 20210520, level=1)
    definition = gdb.at_date(20210520).cards[10010408]
    card = give(game, 0, 10010408)

    assert game._effective_cost(own, definition, card=card) == 0
    own.card_mods[10010408] = {"transformed": 1}
    assert game._effective_cost(own, definition, card=card) == 1


def test_awaken_keyword_recovers_after_revive(gdb):
    game, own, _ = _game(gdb, 100109, 20210520)
    shikigami = own.shikigami[0]
    play(game, 0, 10010906)
    assert "piercing" in shikigami.keywords

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 99, None)
    assert shikigami.defeated and "piercing" not in shikigami.keywords
    game._revive(own, 0, 0)
    game._drain_queue()
    assert not shikigami.defeated and "piercing" in shikigami.keywords


def test_enter_combat_response_requires_holder_in_combat(gdb):
    for holder_in_combat, expected_countdown in ((True, 2), (False, 6)):
        game, own, _ = _game(gdb, 100307, 20210520, level=1)
        own.shikigami[0].countdown = 6
        own.combat_index = 0 if holder_in_combat else None
        give(game, 0, 10030702)
        pass_turns(game, 1)

        F.move(game, 1, 1)
        game._drain_queue()

        assert own.shikigami[0].countdown == expected_countdown
        assert (10030702 in [card.id for card in own.graveyard]) is holder_in_combat


def test_removed_followup_immunity_allows_counter_damage(gdb):
    game, own, enemy = _game(gdb, 100602, 20210422, level=2)
    own.combat_index = 0
    enemy.shikigami[0].base_power = 10
    enemy.shikigami[0].base_health = 20
    enemy.shikigami[0].health = 20
    give(game, 0, 10060205)
    pass_turns(game, 1)

    game.apply({"op": "assault", "index": 0})

    assert not own.shikigami[0].defeated
    assert len(own.shikigami[0].invocations) == 2
    assert enemy.shikigami[0].health == 13


def test_revive_bonus_is_unconditional_and_enhancement_moves(gdb):
    for all_purple, expected_combat in ((False, None), (True, 1)):
        game, own, _ = _game(gdb, 100604, 20210422, level=2)
        own.shikigami[1].level = 1
        if all_purple:
            for shikigami in own.shikigami:
                shikigami.faction = "紫岩"
        ally = own.shikigami[1]
        ally.health = 0
        game.check_defeated(Ref(player=0, shikigami=1))

        play(game, 0, 10060405, target=Ref(player=0, shikigami=1))

        assert ally.in_play and own.combat_index == expected_combat
        assert (ally.temp_power, ally.temp_health) == (1, 1)
