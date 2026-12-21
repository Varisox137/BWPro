import pytest

from core import actions
from core.model import CardInstance, ExecContext, GameConfig, Ref, TempGrant
from db.schema import InvocationDef
from tests import factories as F


def test_trigger_registry_order_remove_and_snapshot(make_game):
    game = make_game()
    block = F.block(when="on_draw")
    first = game.triggers.register(controller=0, kind="test", block=block)
    second = game.triggers.register(controller=0, kind="test", block=block)
    other = game.triggers.register(controller=1, kind="test", block=block)
    assert second.seq > first.seq
    assert game.triggers.entries(0) == (first, second)
    snapshot = game.triggers.entries(0)
    game.triggers.unregister(first)
    assert snapshot == (first, second)
    assert game.triggers.entries(0) == (second,)
    assert game.triggers.entries(1) == (other,)
    game.triggers.unregister(first)  # 重复注销幂等


def _entries(game, kind, player=0):
    return [e for e in game.triggers.entries(player) if e.kind == kind]


def _switch_game(db, make_game, black_abilities, white_abilities):
    black, white = 100509, 10050999
    db.shikigami[black] = F.shiki(black, name="鬼使黑", abilities=black_abilities)
    db.shikigami[white] = F.shiki(white, name="鬼使白", kind="transform",
                                  abilities=white_abilities)
    for n in range(1, 9):
        cid = black * 100 + n
        db.cards[cid] = F.card(cid, shikigami=black)
    return make_game(team=[black, 100101, 100102, 100103])


def test_trigger_registry_form_leave_and_awaken_rebind(db, make_game):
    normal = F.block(when="on_draw")
    second = F.block(when="on_turn_end")
    countdown = F.block(when="on_draw", countdown=2)
    db.shikigami[100101].abilities = [normal, second, countdown]
    form_block = F.block(when="on_form_destroyed", condition={"target_shikigami": "self"})
    form_def = F.card(10010151, card_type="form", form_power=4, form_health=6,
                      abilities=[form_block], token=True)
    awakened_blocks = [F.block(when="on_draw"), F.block(when="on_after_heal")]
    awakened_def = F.card(10010152, subtype="awaken", level=2,
                          abilities=awakened_blocks, token=True)
    db.cards[form_def.id] = form_def
    db.cards[awakened_def.id] = awakened_def
    game = make_game()
    player = game.state.players[0]
    shiki = player.shikigami[0]
    shiki.level = 1
    game._register_ability_countdown(0, 0)
    base_entries = _entries(game, "ability")
    assert [e.block for e in base_entries] == [normal, second]
    assert all(e.holder == Ref(player=0, shikigami=0) for e in base_entries)

    form = CardInstance(uid=9001, id=form_def.id)
    game._attach_form(player, 0, form, form_def)
    form_entries = _entries(game, "form")
    assert [e.block for e in form_entries] == [form_block]
    assert form_entries[0].seq > base_entries[-1].seq
    assert form_entries[0].card_uid == form.uid

    awakened = CardInstance(uid=9002, id=awakened_def.id)
    game._awaken_rebind(player, 0, 0, awakened_def, awakened, awakened.uid)
    rebound = _entries(game, "ability")
    assert [e.block for e in rebound] == awakened_blocks
    assert all(e not in base_entries for e in rebound)
    assert _entries(game, "form") == form_entries

    game.queue.clear()
    game._destroy_form(player, 0, "test")
    assert _entries(game, "form") == []
    assert any(pend.block is form_block for pend in game.queue)


def test_trigger_registry_lifecycle_defeat_revive_and_not_in_play(db, make_game):
    normal = F.block(when="on_draw")
    defeated = F.block(when="on_turn_end", trigger_when_defeated=True)
    not_in_play = F.block(when="on_turn_start", trigger_when_not_in_play=True)
    db.shikigami[100101].abilities = [normal, defeated, not_in_play,
                                      F.block(when="on_draw", countdown=2)]
    other_normal = F.block(when="on_draw")
    other_not_in_play = F.block(when="on_game_start", trigger_when_not_in_play=True)
    db.shikigami[100102].abilities = [other_normal, other_not_in_play]
    game = make_game()
    player = game.state.players[0]

    all_initial = _entries(game, "ability")
    initial = [e for e in all_initial if e.holder == Ref(player=0, shikigami=0)]
    assert [e.block for e in initial] == [normal, defeated, not_in_play]
    second_initial = [e for e in all_initial if e.holder == Ref(player=0, shikigami=1)]
    assert [e.block for e in second_initial] == [other_not_in_play]

    shiki = player.shikigami[0]
    shiki.health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    defeated_entries = [e for e in _entries(game, "ability")
                        if e.holder == Ref(player=0, shikigami=0)]
    assert [e.block for e in defeated_entries] == [defeated]
    assert defeated_entries[0] is initial[1]

    game._revive(player, 0, 0)
    revived = [e for e in _entries(game, "ability")
               if e.holder == Ref(player=0, shikigami=0)]
    assert [e.block for e in revived] == [normal, defeated, not_in_play]
    assert all(new.seq > old.seq for new, old in zip(revived, initial))

    player.shikigami[1].level = 1
    game._register_ability_countdown(0, 1)
    second_active = [e for e in _entries(game, "ability")
                     if e.holder == Ref(player=0, shikigami=1)]
    assert [e.block for e in second_active] == [other_normal, other_not_in_play]


def test_trigger_registry_untransform_reenters_snapshot_sources(db, make_game):
    base = F.block(when="on_draw")
    db.shikigami[100101].ability = base
    transform = F.block(when="on_turn_end")
    db.shikigami[10010198] = F.shiki(10010198, kind="transform", ability=transform)
    form_block = F.block(when="on_after_heal")
    form_def = F.card(10010151, card_type="form", abilities=[form_block], token=True)
    db.cards[form_def.id] = form_def
    db.invocations["测试灵咒"] = InvocationDef(
        name="测试灵咒", abilities=[F.block(when="on_turn_start")])
    game = make_game()
    player = game.state.players[0]
    game._attach_form(player, 0, CardInstance(uid=9101, id=form_def.id), form_def)
    game.attach_invocation("测试灵咒", player=0, target=Ref(player=0, shikigami=0))
    actions.delay_grant(game, ExecContext(
        controller=0, source=Ref(player=0, shikigami=0)),
        targets=[], when="on_draw")
    old = {kind: _entries(game, kind) for kind in
           ("ability", "form", "invocation", "delayed")}
    assert all(old.values())

    game._transform_shikigami(player, 0, 10010198)
    assert [e.block for e in _entries(game, "ability")] == [transform]
    assert all(_entries(game, kind) == [] for kind in ("form", "invocation", "delayed"))

    game._untransform(0, 0)
    for kind in ("ability", "form", "invocation", "delayed"):
        restored = _entries(game, kind)
        assert len(restored) == len(old[kind])
        assert all(new.seq > previous.seq for new, previous in zip(restored, old[kind]))
    assert _entries(game, "ability")[0].block is base
    assert _entries(game, "form")[0].block is form_block


def test_spell_echo_untransformed_snapshot_clears_registry_entry(db, make_game):
    db.shikigami[10010198] = F.shiki(10010198, kind="transform")
    game = make_game()
    player = game.state.players[0]
    source = Ref(player=0, shikigami=0)
    actions.spell_echo(game, ExecContext(controller=0, source=source),
                       targets=[], sequence=[10010101])
    original_echo = player.shikigami[0].ext["spell_echo"]
    assert _entries(game, "spell_echo")[0].payload is original_echo

    game._transform_shikigami(player, 0, 10010198)
    game._untransform(0, 0)
    restored = player.shikigami[0]
    assert restored.ext["spell_echo"] is not original_echo

    F.pass_turns(game, 2)

    assert "spell_echo" not in restored.ext
    assert _entries(game, "spell_echo") == []


def test_trigger_registry_replace_entry_removes_old_slot_sources(db, make_game):
    db.shikigami[100101].ability = F.block(when="on_draw")
    replacement = F.block(when="on_turn_end")
    db.shikigami[10010198] = F.shiki(10010198, kind="replace", ability=replacement)
    form_def = F.card(10010151, card_type="form",
                      abilities=[F.block(when="on_after_heal")], token=True)
    db.cards[form_def.id] = form_def
    game = make_game()
    player = game.state.players[0]
    game._attach_form(player, 0, CardInstance(uid=9201, id=form_def.id), form_def)

    game._replace_shikigami(player, 0, 10010198)

    assert [e.block for e in _entries(game, "ability")] == [replacement]
    assert _entries(game, "form") == []


def test_trigger_registry_invocation_retain_and_precise_removal(db, make_game):
    db.invocations["普通"] = InvocationDef(
        name="普通", abilities=[F.block(when="on_draw")])
    db.invocations["留存"] = InvocationDef(
        name="留存", retain_on_defeat=True,
        abilities=[F.block(when="on_draw"), F.block(when="on_draw", countdown=2)])
    game = make_game()
    player = game.state.players[0]
    game.attach_invocation("普通", player=0, target=Ref(player=0, shikigami=0))
    game.attach_invocation("留存", player=0, target=Ref(player=0, shikigami=0))
    registered = _entries(game, "invocation")
    assert len(registered) == 2
    retained = next(e for e in registered if e.payload["name"] == "留存")
    assert all(e.payload in player.shikigami[0].invocations for e in registered)

    player.shikigami[0].health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    assert _entries(game, "invocation") == [retained]
    game._revive(player, 0, 0)
    assert _entries(game, "invocation") == [retained]

    game._remove_invocation(player.shikigami[0], retained.payload,
                            reason="test", ref=Ref(player=0, shikigami=0))
    assert _entries(game, "invocation") == []


def test_trigger_registry_field_disable_and_destroy(db, make_game):
    disabled = F.block(F.Step(op="field_rebound"), when="on_before_field_destroy")
    other = F.block(when="on_draw")
    cdef = F.card(10010151, card_type="field", intensity=3,
                  abilities=[disabled, other], token=True)
    db.cards[cdef.id] = cdef
    game = make_game()
    game._summon_field(0, None, cdef, None)
    field = game.state.players[0].fields[0]
    assert [e.block for e in _entries(game, "field")] == [disabled, other]

    actions.field_rebound(game, ExecContext(
        controller=0, field=field, block=disabled), targets=[])
    assert [e.block for e in _entries(game, "field")] == [other]
    game._destroy_field(0, field, None, "test")
    assert _entries(game, "field") == []

    inst = CardInstance(uid=9301, id=cdef.id, mods={"disabled_abilities": [0]})
    game._summon_field(0, inst, cdef, None)
    assert [e.block for e in _entries(game, "field")] == [other]


def test_trigger_registry_player_aura_and_delayed_boundaries(db, make_game):
    form_def = F.card(10010151, card_type="form", token=True)
    db.cards[form_def.id] = form_def
    game = make_game()
    player = game.state.players[0]
    source = Ref(player=0, shikigami=0)
    ctx = ExecContext(controller=0, source=source)
    actions.player_aura(game, ctx, targets=[], when="on_draw", scope="game")
    actions.player_aura(game, ctx, targets=[], when="on_draw", scope="form")
    auras = _entries(game, "player_aura")
    assert [e.scope for e in auras] == ["game", "form"]
    assert auras[0].holder is None
    assert auras[1].holder == source

    game._attach_form(player, 0, CardInstance(uid=9401, id=form_def.id), form_def)
    game._destroy_form(player, 0, "test")
    assert [e.scope for e in _entries(game, "player_aura")] == ["game"]

    actions.delay_grant(game, ctx, targets=[], when="on_draw",
                        bind="player", scope="turn")
    delayed = player.delayed[0]
    entry = _entries(game, "delayed")[0]
    assert entry.payload is delayed and entry.controller == 0 and entry.holder is None
    game.emit("on_draw", player=0, count=1)
    assert player.delayed == []
    assert all(e.payload is not delayed for e in _entries(game, "delayed"))


def test_trigger_registry_enemy_temp_grant_keeps_controller(db, make_game):
    game = make_game()
    game.state.active = 0
    enemy = game.state.players[1]
    enemy.orb = 0
    grant = TempGrant(block=F.block(F.Step(op="gain_orb", amount=1), when="on_draw"),
                      controller=1, holder=Ref(player=1, shikigami=0))
    game._register_temp_grant(grant)
    entry = _entries(game, "temp", player=1)[0]
    assert entry.controller == 1 and entry.payload is grant
    assert _entries(game, "temp", player=0) == []

    pending = next(pend for pend in game._collect({"name": "on_draw"})
                   if pend.temp_grant is grant)
    assert pending.ctx.controller == 1
    assert grant.uses == 0
    assert game._collect({"name": "on_draw"}) == []
    assert game._pending_from_trigger(entry, {"name": "on_draw"}) is None
    assert grant not in game.state.temp_grants
    assert _entries(game, "temp", player=1) == []

    game._resolve_pending(pending)
    assert enemy.orb == 1


def test_temp_grant_unlimited_uses_not_consumed(db, make_game):
    game = make_game()
    player = game.state.players[0]
    player.orb = 0
    grant = TempGrant(block=F.block(F.Step(op="gain_orb", amount=1), when="on_draw"),
                      controller=0, uses=None)
    game._register_temp_grant(grant)
    registered = _entries(game, "temp")[0]

    first = game._collect({"name": "on_draw"})
    second = game._collect({"name": "on_draw"})

    assert len(first) == len(second) == 1
    assert grant.uses is None
    assert grant in game.state.temp_grants
    assert registered in _entries(game, "temp")
    game._resolve_pending(first[0])
    game._resolve_pending(second[0])
    assert player.orb == 2
    assert grant in game.state.temp_grants
    assert registered in _entries(game, "temp")


def test_summon_registers_real_trigger(real_game):
    game = real_game([100121, 100101, 100102, 100103], check_deck=False)
    F.play(game, 0, 10012103)
    summon_index = len(game.state.players[0].shikigami) - 1
    registered = [entry for entry in _entries(game, "ability")
                  if entry.holder == Ref(player=0, shikigami=summon_index)]
    assert len(registered) == 1

    game.apply({"op": "end_turn"})
    game.apply({"op": "assault", "index": 0})

    assert game.state.players[1].shikigami[0].is_stunned


def test_invocation_count_increase_registers_abilities(db, make_game):
    db.invocations["可叠能力"] = InvocationDef(
        name="可叠能力", unique="none",
        abilities=[F.block(F.Step(op="gain_orb", amount=1), when="on_draw")])
    game = make_game()
    player = game.state.players[0]
    target = Ref(player=0, shikigami=0)
    game.attach_invocation("可叠能力", player=0, target=target)
    actions.inv_count_mod(game, ExecContext(controller=0, source=target),
                          targets=[target], name="可叠能力", add=1)
    assert len(_entries(game, "invocation")) == 2

    player.orb = 0
    game.emit("on_draw", player=0, count=1)
    game._drain_queue()
    assert player.orb == 2


def test_trigger_collection_uses_registry_order_across_sources(db, make_game):
    form_block = F.block(when="on_draw")
    form_def = F.card(10010151, card_type="form", abilities=[form_block], token=True)
    db.cards[form_def.id] = form_def
    game = make_game()
    pa, pb = game.state.players
    source = Ref(player=0, shikigami=0)

    actions.player_aura(game, ExecContext(controller=0, source=source),
                        targets=[], when="on_draw", scope="game")
    aura = _entries(game, "player_aura")[0]
    game._attach_form(pa, 0, CardInstance(uid=9801, id=form_def.id), form_def)
    form = _entries(game, "form")[0]
    current_grant = TempGrant(block=F.block(when="on_draw"), controller=0, holder=source)
    game._register_temp_grant(current_grant)
    current_temp = _entries(game, "temp")[0]

    db.shikigami[100101].ability = F.block(when="on_draw")
    pb.shikigami[0].level = 1
    game._register_ability_countdown(1, 0)
    enemy_ability = next(entry for entry in _entries(game, "ability", player=1)
                         if entry.holder == Ref(player=1, shikigami=0))
    enemy_grant = TempGrant(block=F.block(when="on_draw"), controller=1,
                            holder=Ref(player=1, shikigami=0))
    game._register_temp_grant(enemy_grant)
    enemy_temp = _entries(game, "temp", player=1)[0]

    game.queue.clear()
    game.emit("on_draw", player=0, count=1)

    expected = [aura, form, current_temp, enemy_ability, enemy_temp]
    assert [(pend.ctx.controller, pend.seq) for pend in game.queue] == [
        (entry.controller, entry.seq) for entry in expected]


def test_trigger_snapshot_executes_after_holder_defeated_after_collect(db, make_game):
    def retarget(game, ctx, *, targets, player, shikigami):
        ctx.event["target"] = Ref(player=player, shikigami=shikigami)

    actions.ACTIONS["test_trigger_retarget"] = retarget
    db.shikigami[100101].ability = F.block(
        F.Step(op="damage", amount=99, target=F.T(kind="context", key="target")),
        F.Step(op="test_trigger_retarget", player=0, shikigami=2),
        when="on_before_assault")
    db.shikigami[100102].ability = F.block(
        F.Step(op="gain_orb", amount=1), when="on_before_assault",
        condition={"target_shikigami": "self"})
    game = make_game()
    player = game.state.players[0]
    player.shikigami[1].level = 1
    game._register_ability_countdown(0, 1)
    player.orb = 0

    game.emit("on_before_assault", target=Ref(player=0, shikigami=1))

    assert player.shikigami[1].defeated
    assert player.orb == 1


def test_response_condition_rechecked_after_collect(db, make_game):
    def retarget(game, ctx, *, targets, player, shikigami):
        ctx.event["victim"] = Ref(player=player, shikigami=shikigami)

    actions.ACTIONS["test_response_retarget"] = retarget
    response_id = 10010151
    db.shikigami[100101].ability = F.block(
        F.Step(op="test_response_retarget", player=1, shikigami=0),
        when="on_before_assault", condition={"victim_side": "friendly"})
    db.cards[response_id] = F.card(
        response_id, shikigami=100101, cost=1, level=1, keywords=["trigger"],
        token=True, when="on_before_assault",
        block_kw={"condition": {"victim_side": "friendly"}},
        steps=[F.Step(op="gain_shield", amount=1, target=F.T(kind="self"))])
    game = make_game()
    player = game.state.players[0]
    card = F.give(game, 0, response_id)
    game.state.active = 1
    player.orb = 1

    game.emit("on_before_assault", victim=Ref(player=0, shikigami=1))

    assert card in player.hand
    assert player.orb == 1
    assert player.shikigami[0].shield == 0


def test_trigger_registry_switch_roundtrip_restores_current_payloads(db, make_game):
    black = F.block(when="on_draw")
    white = F.block(when="on_turn_end")
    game = _switch_game(db, make_game, [black], [white])
    player = game.state.players[0]
    form_def = F.card(10050951, shikigami=100509, card_type="form",
                      abilities=[F.block(when="on_after_heal")], token=True)
    db.cards[form_def.id] = form_def
    db.invocations["切换留存"] = InvocationDef(
        name="切换留存", abilities=[F.block(when="on_draw")])
    game._attach_form(player, 0, CardInstance(uid=9501, id=form_def.id), form_def)
    actions.delay_grant(game, ExecContext(
        controller=0, source=Ref(player=0, shikigami=0)), targets=[], when="on_draw")
    game.attach_invocation("切换留存", player=0, target=Ref(player=0, shikigami=0))
    actions.player_aura(game, ExecContext(
        controller=0, source=Ref(player=0, shikigami=0)),
        targets=[], when="on_turn_end", scope="form")
    old_form = _entries(game, "form")[0]
    old_delayed = _entries(game, "delayed")[0]
    invocation = _entries(game, "invocation")[0]
    aura = _entries(game, "player_aura")[0]

    game._switch_shikigami(player, 0, 0, 10050999, "effect")
    assert [e.block for e in _entries(game, "ability")] == [white]
    assert _entries(game, "form") == []
    assert _entries(game, "delayed") == []
    assert _entries(game, "invocation") == [invocation]
    assert _entries(game, "player_aura") == [aura]

    game._switch_shikigami(player, 0, 0, 100509, "countdown")
    current = player.shikigami[0]
    restored_form = _entries(game, "form")
    restored_delayed = _entries(game, "delayed")
    assert len(restored_form) == 1 and restored_form[0] is not old_form
    assert restored_form[0].card_uid == current.form.uid
    assert restored_form[0].seq > old_form.seq
    assert len(restored_delayed) == 1 and restored_delayed[0] is not old_delayed
    assert restored_delayed[0].payload is current.delayed[0]
    assert restored_delayed[0].seq > old_delayed.seq
    assert _entries(game, "invocation") == [invocation]
    assert _entries(game, "player_aura") == [aura]


def test_trigger_registry_switch_effect_black_unregisters_deleted_aura(db, make_game):
    game = _switch_game(db, make_game, [F.block(when="on_draw")],
                        [F.block(when="on_turn_end")])
    player = game.state.players[0]
    db.invocations["切换留存"] = InvocationDef(
        name="切换留存", abilities=[F.block(when="on_draw")])
    game.attach_invocation("切换留存", player=0, target=Ref(player=0, shikigami=0))
    actions.player_aura(game, ExecContext(
        controller=0, source=Ref(player=0, shikigami=0)),
        targets=[], when="on_turn_end", scope="form")
    invocation = _entries(game, "invocation")[0]
    aura = _entries(game, "player_aura")[0]

    game._switch_shikigami(player, 0, 0, 10050999, "effect")
    assert _entries(game, "player_aura") == [aura]
    game._switch_shikigami(player, 0, 0, 100509, "effect")
    assert player.auras == []
    assert _entries(game, "player_aura") == []
    assert _entries(game, "invocation") == [invocation]


def test_trigger_registry_switch_defeated_registers_current_exception(db, make_game):
    black_defeated = F.block(when="on_shikigami_defeated", trigger_when_defeated=True,
                             condition={"victim_shikigami": "self"})
    white_defeated = F.block(when="on_shikigami_defeated", trigger_when_defeated=True)
    game = _switch_game(db, make_game,
                        [F.block(when="on_draw"), black_defeated],
                        [F.block(when="on_draw"), white_defeated])
    player = game.state.players[0]
    game._switch_shikigami(player, 0, 0, 10050999, "effect")
    game.queue.clear()

    player.shikigami[0].health = 0
    game.check_defeated(Ref(player=0, shikigami=0))

    assert player.shikigami[0].id == 100509 and player.shikigami[0].defeated
    assert [e.block for e in _entries(game, "ability")] == [black_defeated]
    assert any(pend.block is black_defeated for pend in game.queue)


def test_trigger_registry_coffin_break_replaces_coffin_ability(db, make_game):
    original_defeated = F.block(when="on_shikigami_defeated", trigger_when_defeated=True,
                                condition={"victim_shikigami": "self"})
    db.shikigami[100101].abilities = [F.block(when="on_draw"), original_defeated]
    coffin = F.block(when="on_draw")
    db.shikigami[10010199] = F.shiki(10010199, kind="transform", ability=coffin)
    game = make_game()
    player = game.state.players[0]
    player.shikigami[0].health = 0
    game.check_defeated(Ref(player=0, shikigami=0))
    game._to_coffin(player, 0, 0, 10010199)
    game.queue.clear()
    assert [e.block for e in _entries(game, "ability")] == [coffin]

    player.shikigami[0].health = 0
    game.check_defeated(Ref(player=0, shikigami=0))

    assert player.shikigami[0].id == 100101 and player.shikigami[0].defeated
    assert [e.block for e in _entries(game, "ability")] == [original_defeated]
    assert any(pend.block is original_defeated for pend in game.queue)


def test_trigger_registry_defeat_untransform_restores_snapshot_sources(db, make_game):
    original_defeated = F.block(when="on_shikigami_defeated", trigger_when_defeated=True,
                                condition={"victim_shikigami": "self"})
    db.shikigami[100101].abilities = [F.block(when="on_draw"), original_defeated]
    transform_blocks = [F.block(when="on_draw"),
                        F.block(when="on_turn_end", trigger_when_defeated=True)]
    db.shikigami[10010198] = F.shiki(10010198, kind="transform",
                                     abilities=transform_blocks)
    form_leave = F.block(when="on_form_destroyed", condition={"target_shikigami": "self"})
    form_def = F.card(10010151, card_type="form", abilities=[form_leave], token=True)
    db.cards[form_def.id] = form_def
    db.invocations["变形留存"] = InvocationDef(
        name="变形留存", retain_on_defeat=True, abilities=[F.block(when="on_draw")])
    observed = []
    game = None

    def trace(entry):
        if entry.get("kind") == "event" and entry.get("summary") == "on_form_destroyed":
            observed.append(list(_entries(game, "form")))

    game = make_game(trace_sink=trace)
    player = game.state.players[0]
    game._attach_form(player, 0, CardInstance(uid=9601, id=form_def.id), form_def)
    game.attach_invocation("变形留存", player=0, target=Ref(player=0, shikigami=0))
    retained = _entries(game, "invocation")[0]
    game._transform_shikigami(player, 0, 10010198)
    assert [e.block for e in _entries(game, "ability")] == transform_blocks
    game.queue.clear()

    player.shikigami[0].health = 0
    game.check_defeated(Ref(player=0, shikigami=0))

    assert [e.block for e in _entries(game, "ability")] == [original_defeated]
    invocations = _entries(game, "invocation")
    assert len(invocations) == 1 and invocations[0] is not retained
    assert invocations[0].payload is player.shikigami[0].invocations[0]
    assert len(observed) == 1
    assert [e.card_uid for e in observed[0]] == [9601]
    assert any(pend.block is form_leave for pend in game.queue)
    assert any(pend.block is original_defeated for pend in game.queue)


def test_response_usage_cost_checked_after_earlier_trigger(db, make_game):
    response_id = 10010151
    db.shikigami[100101].ability = F.block(
        F.Step(op="gain_orb", amount=1), when="on_before_assault",
        condition={"victim_side": "friendly"})
    db.cards[response_id] = F.card(
        response_id, shikigami=100101, cost=1, level=1, keywords=["trigger"],
        token=True, when="on_before_assault",
        block_kw={"condition": {"victim_side": "friendly"}},
        steps=[F.Step(op="gain_shield", amount=1, target=F.T(kind="self"))])
    game = make_game()
    player = game.state.players[0]
    player.shikigami[1].level = 1
    F.move(game, 0, 1)
    card = F.give(game, 0, response_id)
    player.orb = 0
    game.apply({"op": "end_turn"})
    assert player.orb == 0

    game.apply({"op": "assault", "index": 0})

    assert player.orb == 0
    assert card in player.graveyard
    assert player.shikigami[0].shield == 1


def test_response_trigger_starting_hand_and_mulligan(db, make_game):
    response_id = 10010101
    db.cards[response_id] = F.card(
        response_id, shikigami=100101, keywords=["trigger"], when="on_draw")
    game = make_game(mulligan=True, config=GameConfig(starting_hand=31))
    player = game.state.players[0]
    starting = [card for card in player.hand if card.id == response_id]
    assert starting
    assert game.history == []
    registered = _entries(game, "response")
    assert len(registered) == len(starting)
    assert {entry.card_uid for entry in registered} == {card.uid for card in starting}
    assert all(entry.payload in starting for entry in registered)

    card = starting[0]
    old_entry = next(entry for entry in registered if entry.payload is card)
    index = player.hand.index(card)
    game._swap_hand_card(player, card)

    assert old_entry not in _entries(game, "response")
    replacement = player.hand[index]
    replacement_entries = [entry for entry in _entries(game, "response")
                           if entry.payload is replacement]
    assert len(replacement_entries) == (replacement.id == response_id)
    if replacement_entries:
        assert replacement_entries[0].card_uid == replacement.uid
        assert replacement_entries[0].seq > old_entry.seq


def test_response_trigger_leave_return_and_play_paths(db, make_game):
    spell_id, form_id, field_id = 10010151, 10010152, 10010153
    for cid, card_type in ((spell_id, "spell"), (form_id, "form"),
                           (field_id, "field")):
        db.cards[cid] = F.card(
            cid, shikigami=100101, card_type=card_type, keywords=["trigger"],
            token=True, when="on_draw",
            form_power=2 if card_type == "form" else None,
            form_health=5 if card_type == "form" else None,
            intensity=1 if card_type == "field" else None)
    game = make_game()
    player = game.state.players[0]
    player.orb = 9

    card = F.give(game, 0, spell_id)
    first = _entries(game, "response")[0]
    assert first.kind == "response" and first.card_uid == card.uid
    assert first.payload is card
    game.move_card(player, card, "graveyard")
    assert _entries(game, "response") == []
    game.move_card(player, card, "hand")
    returned = _entries(game, "response")[0]
    assert returned.payload is card and returned.seq > first.seq
    game.apply({"op": "play_card", "uid": card.uid})
    assert _entries(game, "response") == []
    assert card in player.graveyard

    form = F.give(game, 0, form_id)
    assert _entries(game, "response")[0].payload is form
    game.apply({"op": "play_card", "uid": form.uid})
    assert _entries(game, "response") == []
    assert player.shikigami[0].form is form

    field = F.give(game, 0, field_id)
    assert _entries(game, "response")[0].payload is field
    game.apply({"op": "play_card", "uid": field.uid})
    assert _entries(game, "response") == []
    assert player.fields[0].card is field


def test_response_trigger_dynamic_grant_and_revoke(db, make_game):
    response_id, form_id = 10010151, 10010152
    db.cards[response_id] = F.card(response_id, shikigami=100101, token=True)
    db.cards[form_id] = F.card(
        form_id, shikigami=100101, card_type="form", form_power=2,
        form_health=5, token=True)
    game = make_game()
    player = game.state.players[0]
    card = F.give(game, 0, response_id)
    assert _entries(game, "response") == []
    game._attach_form(player, 0, CardInstance(uid=9701, id=form_id),
                      db.cards[form_id])

    actions.card_aura(
        game, ExecContext(controller=0, source=Ref(player=0, shikigami=0)),
        targets=[], shikigami=100101, card_id=response_id, scope="form",
        response={"when": "on_draw", "steps": []})
    granted = _entries(game, "response")
    assert len(granted) == 1 and granted[0].payload is card
    assert granted[0].block.when == "on_draw"

    game._destroy_form(player, 0, "test")
    assert _entries(game, "response") == []


def test_response_dying_self_victim_exception_at_execution(db, make_game):
    response_id = 10010151
    db.cards[response_id] = F.card(
        response_id, shikigami=100101, keywords=["trigger"], token=True,
        when="on_before_defeat", block_kw={"condition": {"victim_shikigami": "self"}},
        steps=[F.Step(op="gain_shield", amount=1, target=F.T(kind="self"))])
    game = make_game()
    player = game.state.players[0]
    card = F.give(game, 0, response_id)
    game.state.active = 1
    player.orb = 1
    holder = player.shikigami[0]
    holder.dying = True

    game.emit("on_before_defeat", victim=Ref(player=0, shikigami=0))

    assert card in player.graveyard
    assert holder.shield == 1


def test_response_trigger_turn_use_limit_restores_after_ledger_clear(db, make_game):
    response_id, stable_id = 10010151, 10010152
    db.cards[response_id] = F.card(response_id, shikigami=100101, token=True)
    db.cards[stable_id] = F.card(
        stable_id, shikigami=100101, keywords=["trigger"], token=True,
        when="on_after_heal")
    game = make_game()
    player = game.state.players[0]
    used = F.give(game, 0, response_id)
    remaining = F.give(game, 0, response_id)
    stable = F.give(game, 0, stable_id)
    actions.card_aura(
        game, ExecContext(controller=0, source=Ref(player=0, shikigami=0)),
        targets=[], shikigami=100101, card_id=response_id, scope="game",
        turn_use_limit=1, response={"when": "on_draw", "steps": []})
    old_entry = next(entry for entry in _entries(game, "response")
                     if entry.payload is remaining)
    stable_entry = next(entry for entry in _entries(game, "response")
                        if entry.payload is stable)

    game.apply({"op": "play_card", "uid": used.uid})
    assert used in player.graveyard
    assert all(entry.payload is not remaining for entry in _entries(game, "response"))
    assert stable_entry in _entries(game, "response")

    F.pass_turns(game, 1)

    assert "card_use_turn" not in player.ext
    restored = [entry for entry in _entries(game, "response")
                if entry.payload is remaining]
    assert len(restored) == 1 and restored[0].seq > old_entry.seq
    assert stable_entry in _entries(game, "response")


def test_hand_trigger_scope_is_per_instance(db, make_game):
    cid = 10010161
    db.cards[cid] = F.card(
        cid, token=True,
        triggers=[F.block(
            F.Step(op="add_mod", to="instance", key="enhance", amount=1),
            when="on_after_heal", trigger_scope="hand")])
    game = make_game()
    player = game.state.players[0]
    first = F.give(game, 0, cid)
    second = F.give(game, 0, cid)
    entries = _entries(game, "card_trigger")
    assert [(entry.card_uid, entry.scope) for entry in entries] == [
        (first.uid, "hand"), (second.uid, "hand")]
    assert all(entry.payload in (first, second) for entry in entries)

    game.emit("on_after_heal")
    game._drain_queue()
    assert first.mods["enhance"] == 1 and second.mods["enhance"] == 1

    game.move_card(player, first, "graveyard")
    game.emit("on_after_heal")
    game._drain_queue()
    assert first.mods["enhance"] == 1 and second.mods["enhance"] == 2

    third = F.give(game, 0, cid)
    assert "enhance" not in third.mods
    assert [entry.card_uid for entry in _entries(game, "card_trigger")] == [
        second.uid, third.uid]


def test_game_trigger_scope_counts_once_and_preserves_history(db, make_game):
    cid = 10010161
    db.cards[cid] = F.card(
        cid, token=True,
        triggers=[F.block(
            F.Step(op="add_mod", to="persistent", key="enhance", amount=1),
            when="on_after_heal", trigger_scope="game")])
    game = make_game()
    player = game.state.players[0]
    entries = _entries(game, "card_trigger")
    assert len(entries) == 1
    assert entries[0].card_id == cid and entries[0].card_uid is None
    assert entries[0].scope == "game" and entries[0].payload is None
    F.give(game, 0, cid)
    F.give(game, 0, cid)

    game.emit("on_after_heal")
    game._drain_queue()
    assert player.card_mods[cid]["enhance"] == 1

    generated = F.give(game, 0, cid)
    game._materialize(player, generated, db.cards[cid])
    assert generated.mods["enhance"] == 1


def test_deck_top_trigger_scope_uses_only_actual_top_instance(db, make_game):
    cid = 10010161
    db.cards[cid] = F.card(
        cid, token=True, steps=[F.Step(op="gain_orb", amount=1)],
        triggers=[F.block(
            F.Step(op="auto_use_deck_top", card_id=cid),
            when="on_after_assault", trigger_scope="deck",
            condition={"card_position": "top"})])
    game = make_game()
    player = game.state.players[0]
    for card in list(player.deck):
        game.move_card(player, card, "graveyard")
    first = F.give(game, 0, cid)
    second = F.give(game, 0, cid)
    game.move_card(player, first, "deck")
    game.move_card(player, second, "deck")
    entries = _entries(game, "card_trigger")
    assert [(entry.card_uid, entry.scope) for entry in entries] == [
        (first.uid, "deck"), (second.uid, "deck")]

    pending = [pend for pend in game._collect({"name": "on_after_assault"})
               if pend.ctx.card in (first, second)]
    assert len(pending) == 1 and pending[0].ctx.card is first
    orb = player.orb
    game.emit("on_after_assault")
    game._drain_queue()

    assert player.orb == orb + 1
    assert first in player.graveyard and second in player.deck
    assert [entry.card_uid for entry in _entries(game, "card_trigger")] == [second.uid]


@pytest.mark.parametrize("zone", ["hand", "deck"])
def test_transform_card_registers_new_scope_without_old_entry(db, make_game, zone):
    old_id, new_id = 10010161, 10010162
    db.cards[old_id] = F.card(old_id, token=True)
    if zone == "hand":
        trigger = F.block(
            F.Step(op="add_mod", to="instance", key="enhance"),
            when="on_after_heal", trigger_scope="hand")
        steps = []
    else:
        trigger = F.block(
            F.Step(op="auto_use_deck_top", card_id=new_id),
            when="on_after_heal", trigger_scope="deck",
            condition={"card_position": "top"})
        steps = [F.Step(op="gain_orb", amount=1)]
    db.cards[new_id] = F.card(new_id, token=True, steps=steps, triggers=[trigger])
    game = make_game()
    player = game.state.players[0]
    card = F.give(game, 0, old_id)
    if zone == "deck":
        game.move_card(player, card, "deck")
        player.deck.remove(card)
        player.deck.insert(0, card)
    assert _entries(game, "card_trigger") == []

    actions.transform_card(
        game, ExecContext(controller=0), targets=[],
        card_id=old_id, into=new_id, game_wide=True)

    entries = _entries(game, "card_trigger")
    assert len(entries) == 1
    assert entries[0].payload is card and entries[0].scope == zone
    assert entries[0].card_id == new_id and entries[0].card_uid == card.uid
    orb = player.orb
    game.emit("on_after_heal")
    game._drain_queue()
    if zone == "hand":
        assert card.mods["enhance"] == 1
    else:
        assert card in player.graveyard and player.orb == orb + 1
