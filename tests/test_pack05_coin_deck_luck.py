"""吉运缘结：硬币账本、运势修正、牌库顶与抽牌联动通用机制。"""
from core.model import Ref
from tests import factories as F
from tests.factories import give, pass_turns

T = F.T
Step = F.Step
SELF = T(kind="self")
ENEMY_PLAYER = T(kind="all", pool="enemy_player")
PROJECTILE = T(kind="all", pool="projectile")
SID = 100101
COIN = 10010151


class StubRng:
    def __init__(self, rolls=()):
        self.rolls = list(rolls)

    def randint(self, a, b):
        return self.rolls.pop(0) if self.rolls else a

    def choice(self, seq):
        return seq[0]

    def shuffle(self, seq):
        pass


def _coin(db, cid=COIN, steps=()):
    db.cards[cid] = F.card(cid, shikigami=SID, tags=["lucky_coin"], token=True,
                           steps=list(steps))
    return cid


def _play(game, cid):
    game.apply({"op": "play_card", "uid": give(game, 0, cid).uid})


def test_auto_use_hand_limit_after_each_and_tag_ledger(db, make_game):
    """手牌自动使用按 hand_seq 至多 N 张，每张后执行通用子步骤并计入 tag 账本。"""
    _coin(db)
    main = 10010152
    db.cards[main] = F.card(main, token=True, steps=[Step(
        op="auto_use", card_id=COIN, from_hand=True, limit=3,
        after_each=[{"op": "damage", "amount": 1, "target": PROJECTILE.model_dump()}])])
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    enemy.combat_index = None
    enemy.shield = 0
    coins = [give(game, 0, COIN) for _ in range(4)]

    _play(game, main)

    assert all(c in player.graveyard for c in coins[:3])
    assert coins[3] in player.hand
    assert enemy.health == enemy.max_health - 3
    assert player.ext["card_use_turn"]["tag:lucky_coin"] == 3
    assert player.ext["card_use_turn"][f"id:{COIN}"] == 3


def test_auto_use_returned_original_does_not_repeat(db, make_game):
    """硬币运势成功回原实例时，限量自动使用仍只处理开局的每张手牌一次。"""
    _coin(db, steps=[Step(op="luck_roll", x=1, then=[{"op": "bounce_self"}])])
    main = 10010152
    db.cards[main] = F.card(main, token=True, steps=[
        Step(op="auto_use", card_id=COIN, from_hand=True, limit=3)])
    game = make_game()
    game.rng = StubRng([1, 1, 1])
    player = game.state.players[0]
    player.orb = 9
    coins = [give(game, 0, COIN) for _ in range(4)]

    _play(game, main)

    assert all(c in player.hand for c in coins)
    assert player.ext["card_use_turn"]["tag:lucky_coin"] == 3


def test_card_aura_turn_use_limit_counts_manual_and_auto(db, make_game):
    """每回合首次同名 tag 卡牌免火；自动使用同样占用这个名额。"""
    _coin(db)
    aura = 10010152
    auto = 10010153
    db.cards[aura] = F.card(aura, token=True, steps=[Step(
        op="card_aura", tag="lucky_coin", cost_zero=True, turn_use_limit=1,
        scope="game")])
    db.cards[auto] = F.card(auto, token=True, steps=[
        Step(op="auto_use", card_id=COIN, from_hand=True, limit=1)])

    game = make_game()
    player = game.state.players[0]
    player.orb = 5
    _play(game, aura)
    first = give(game, 0, COIN)
    assert game._effective_cost(player, db.cards[COIN], first) == 0
    game.apply({"op": "play_card", "uid": first.uid})
    assert player.orb == 4
    second = give(game, 0, COIN)
    assert game._effective_cost(player, db.cards[COIN], second) == 1
    game.apply({"op": "play_card", "uid": second.uid})
    assert player.orb == 3

    other = make_game()
    player = other.state.players[0]
    player.orb = 5
    other.apply({"op": "play_card", "uid": give(other, 0, aura).uid})
    give(other, 0, COIN)
    other.apply({"op": "play_card", "uid": give(other, 0, auto).uid})
    manual = give(other, 0, COIN)
    assert other._effective_cost(player, db.cards[COIN], manual) == 1


def test_card_use_dynamic_value_and_condition(db, make_game):
    """战斗增强数值与骗局类条件读取同一本回合 tag 使用账本。"""
    _coin(db)
    auto = 10010152
    damage = 10010153
    db.cards[auto] = F.card(auto, token=True, steps=[
        Step(op="auto_use", card_id=COIN, from_hand=True, limit=2)])
    db.cards[damage] = F.card(damage, token=True, steps=[
        Step(op="damage", amount={"card_use_count": {"tag": "lucky_coin"}},
             target=ENEMY_PLAYER),
        Step(op="damage", amount=1, target=ENEMY_PLAYER,
             condition={"card_use_ge": {"tag": "lucky_coin", "count": 2}})])
    game = make_game()
    player, enemy = game.state.players
    player.orb = 9
    enemy.shield = 0
    give(game, 0, COIN)
    give(game, 0, COIN)
    _play(game, auto)

    _play(game, damage)

    assert enemy.health == enemy.max_health - 3


def test_luck_add_turn_stacks_caps_and_total_uses_final_dice(db, make_game):
    """占卜后修正可叠加且封顶 6；历史和累计条件只读修正后的最终有效骰点。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        Step(op="set_dice_modifier", mode="add_turn", value=1),
        Step(op="set_dice_modifier", mode="add_turn", value=1),
        Step(op="luck_roll", x=6),
        Step(op="luck_roll", x=6),
        Step(op="damage", amount=1, target=ENEMY_PLAYER,
             condition={"dice_total_ge": 12})])
    game = make_game()
    game.rng = StubRng([4, 6])
    player, enemy = game.state.players
    player.orb = 3
    enemy.shield = 0

    _play(game, cid)

    assert player.ext["dice_history"] == [6, 6]
    assert player.ext["dice_six_count"] == 2
    assert player.ext["luck_success_game"] == 2
    assert enemy.health == enemy.max_health - 1
    pass_turns(game)
    assert "dice_bonus_turn" not in player.ext


def test_luck_failure_retarget_can_include_original(db, make_game):
    """乱流失败分支将原攻击者改随机攻击敌方角色，随机池可包含原目标。"""
    db.shikigami[SID].abilities = [F.block(
        Step(op="battle_retarget", target=SELF, include_original=True),
        when="on_before_battle_prep", condition={"attacker_shikigami": "self"},
        luck={"x": 6, "on": "fail"})]
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[Step(op="launch_attack")])
    game = make_game()
    game.rng = StubRng([1])
    player, enemy = game.state.players
    player.orb = 3
    enemy.combat_index = 0
    original = enemy.shikigami[0]

    _play(game, cid)

    assert original.health == original.max_health - player.shikigami[0].eff_power


def test_deck_top_condition_move_and_reveal_memo(db, make_game):
    """牌库顶归属条件、置顶底与展示等级暂存可组合成基础能力和大河之歌。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        Step(op="move_deck_top", position="bottom",
             condition={"deck_top_belongs_to": "self"}),
        Step(op="reveal_deck_top", memo="deck_top_level"),
        Step(op="damage", amount={"memo": "deck_top_level"}, target=ENEMY_PLAYER)])
    game = make_game()
    player, enemy = game.state.players
    player.orb = 3
    enemy.shield = 0
    first = player.deck[0]
    first.id = 10010101
    second = player.deck[1]
    second.id = 10010304
    db.cards[10010304] = F.card(10010304, shikigami=100103, level=3)

    _play(game, cid)

    assert player.deck[-1] is first
    assert player.deck[0] is second
    assert enemy.health == enemy.max_health - 3
    assert any("展示" in line and db.cards[second.id].name in line
               for line in game.state.log)


def test_drawn_turn_conditional_keywords(db, make_game):
    """抽到回合是实例状态；同名牌只有本回合实际抽到的实例获得条件关键字。"""
    cid = 10010151
    cdef = F.card(cid, token=True, conditional_keywords=[
        {"keyword": "fast", "drawn_turn": True}])
    db.cards[cid] = cdef
    game = make_game()
    player = game.state.players[0]
    manual = give(game, 0, cid)
    top = player.deck[0]
    top.id = cid

    game.draw_cards(0, 1)

    assert "fast" not in game._card_keywords(player, cdef, manual)
    assert "fast" in game._card_keywords(player, cdef, top)
    pass_turns(game)
    assert "fast" not in game._card_keywords(player, cdef, top)


def test_first_drawn_belonging_card_attacks_with_immunity(db, make_game):
    """本回合首张抽到己方式神牌时自动攻击，本次免疫战斗伤害。"""
    db.shikigami[SID].abilities = [F.block(
        Step(op="grant_immunity", target=SELF, scope="next_battle"),
        Step(op="launch_attack"),
        when="on_card_moved",
        condition={"player": "self", "reason": "draw", "to_zone": "hand",
                   "card_belongs_to": "self", "draw_index": 1})]
    game = make_game()
    player, enemy = game.state.players
    enemy.combat_index = 0
    enemy.shikigami[0].level = 1
    player.deck[0].id = 10010101
    battles = game.history.count("on_before_battle_prep")

    game.draw_cards(0, 1)

    attacker = player.shikigami[0]
    assert game.history.count("on_before_battle_prep") == battles + 1
    assert attacker.health == attacker.max_health


def test_last_drawn_belongs_to_controls_extra_attack(db, make_game):
    """抽 1 后的额外攻击以刚抽牌归属为条件，非本式神牌不触发。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        Step(op="draw"),
        Step(op="launch_attack", condition={"last_drawn_belongs_to": "self"})])
    game = make_game()
    game.state.players[0].orb = 3
    game.state.players[0].deck[0].id = 10010101
    battles = game.history.count("on_before_battle_prep")
    _play(game, cid)
    assert game.history.count("on_before_battle_prep") == battles + 1

    other = make_game()
    other.state.players[0].orb = 3
    other.state.players[0].deck[0].id = 10010201
    battles = other.history.count("on_before_battle_prep")
    other.apply({"op": "play_card", "uid": give(other, 0, cid).uid})
    assert other.history.count("on_before_battle_prep") == battles


def test_form_event_return_to_deck_adds_permanent_form_mods(db, make_game):
    """任意形态离场均可把事件中的原实例回库，并强化之后装配的同名形态。"""
    form = 10010151
    other = 10010152
    db.cards[form] = F.card(form, card_type="form", form_power=2, form_health=4,
                            token=True, abilities=[F.block(
                                Step(op="return_to_deck", from_event=True,
                                     mods={"form_power_delta": 2, "form_health_delta": 1}),
                                when="on_form_destroyed")])
    db.cards[other] = F.card(other, card_type="form", form_power=1, form_health=2,
                             token=True)
    game = make_game()
    player = game.state.players[0]
    player.orb = 9
    original = give(game, 0, form)
    game.apply({"op": "play_card", "uid": original.uid})
    _play(game, other)

    assert original in player.deck
    assert player.shikigami[0].form.id == other

    _play(game, form)
    spirit = player.shikigami[0]
    assert spirit.form is not original
    assert spirit.base_power == 4
    assert spirit.max_health == 5


def test_defeat_draw_revive_and_conditional_reattach(db, make_game):
    """气绝离场时抽 1、复活；刚抽到本式神牌则墓地原形态重新结附。"""
    form = 10010151
    db.cards[form] = F.card(form, card_type="form", form_power=3, form_health=5,
                            token=True, abilities=[F.block(
                                Step(op="draw"),
                                Step(op="revive", target=SELF),
                                Step(op="reattach_form",
                                     condition={"last_drawn_belongs_to": "self"}),
                                when="on_form_destroyed")])
    game = make_game()
    player = game.state.players[0]
    player.orb = 3
    player.deck[0].id = 10010101
    original = give(game, 0, form)
    game.apply({"op": "play_card", "uid": original.uid})
    spirit = player.shikigami[0]
    spirit.health = 0

    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()

    assert not spirit.defeated
    assert spirit.form is original
    assert original not in player.graveyard


def test_damage_response_auto_coin_and_immunity(db, make_game):
    """受伤监听可在同一即时窗口自动用手牌硬币并免疫该次伤害。"""
    _coin(db)
    db.shikigami[SID].abilities = [F.block(
        Step(op="grant_immunity", target=SELF, scope="once", kind="all"),
        Step(op="auto_use", card_id=COIN, from_hand=True, limit=1),
        when="on_damage_start",
        condition={"victim_shikigami": "self", "hand_has": COIN})]
    cid = 10010152
    db.cards[cid] = F.card(cid, token=True, steps=[
        Step(op="damage", amount=5, target=SELF)])
    game = make_game()
    player = game.state.players[0]
    player.orb = 3
    coin = give(game, 0, COIN)
    spirit = player.shikigami[0]

    _play(game, cid)

    assert spirit.health == spirit.max_health
    assert coin in player.graveyard
    assert player.ext["card_use_turn"]["tag:lucky_coin"] == 1



def test_deck_top_not_belongs_to_requires_foreign_nonempty_card(db, make_game):
    """基础能力的“非本式神牌”条件在命中、未命中与空库时分别求值。"""
    game = make_game()
    player = game.state.players[0]
    holder = Ref(player=0, shikigami=0)
    condition = {"deck_top_not_belongs_to": "self"}
    player.deck[0].id = 10010101
    assert not game._match(condition, {}, 0, holder=holder)
    player.deck[0].id = 10010201
    assert game._match(condition, {}, 0, holder=holder)
    player.deck.clear()
    assert not game._match(condition, {}, 0, holder=holder)



def test_card_aura_grants_response_with_original_coin_effect(db, make_game):
    """卡牌光环可授予响应块；响应付费/名额与原硬币运势回手均走正常管线。"""
    coin = _coin(db)
    db.cards[coin].keywords.append("fast")
    response = {
        "when": "on_damage_start",
        "condition": {"victim_shikigami": "self"},
        "steps": [
            {"op": "grant_immunity", "target": {"kind": "self"}, "scope": "once",
             "kind": "all"},
            {"op": "luck_roll", "x": 4,
             "then": [{"op": "bounce_self"}]},
        ],
    }
    game = make_game()
    player, enemy = game.state.players
    game.state.active = 1
    player.card_auras.append({"shikigami": SID, "card_id": coin,
                              "scope": "form", "response": response})
    player.ext["dice_force_six"] = True
    instance = give(game, 0, coin)
    spirit = player.shikigami[0]

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 5, Ref(player=1, shikigami=0))
    game._drain_queue()

    assert spirit.health == spirit.max_health
    assert instance in player.hand
    assert player.fast_used
    assert player.ext["card_use_turn"]["tag:lucky_coin"] == 1
    assert game._response_used.get(0) is not None
