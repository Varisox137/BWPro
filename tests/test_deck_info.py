"""占卜牌库知识的分组、生命周期与联机脱敏。"""
from tests import factories as F
from tests.test_divination import DIVINE_CARD, _answer_all, _divine_card
from tests.test_server import _started_room, run


def _open_divine(game, *, player=0, side="self", count=2):
    game.state.active = player
    game.state.players[player].orb = 3
    card = F.give(game, player, DIVINE_CARD)
    game.apply({"op": "play_card", "player": player, "uid": card.uid})
    pending = game.state.pending_choice
    assert pending["kind"] == "divine"
    return list(pending["options"])


def test_deck_info_groups_unknown_ranges_and_hides_ids(db, make_game):
    _divine_card(db, count=2)
    game = make_game()
    player = game.state.players[0]
    first, second, *_ = player.deck
    first.mods["internal"] = "hotseat-only"
    _open_divine(game)
    _answer_all(game, [(first.uid, "top"), (second.uid, "bottom")])

    groups = game.deck_info(0, 0)

    assert [group["kind"] for group in groups] == ["card", "backs", "card"]
    assert groups[0]["card"]["uid"] == first.uid
    assert groups[0]["card"]["mods"] == {"internal": "hotseat-only"}
    assert groups[0]["position"] == 1
    assert groups[1] == {"kind": "backs", "first": 2, "last": len(player.deck) - 1}
    assert groups[2]["card"]["uid"] == second.uid
    assert groups[2]["position"] == len(player.deck)


def test_deck_knowledge_survives_non_shuffle_moves_and_shuffle_clears_it(
        db, make_game, monkeypatch):
    _divine_card(db, count=1)
    game = make_game()
    player = game.state.players[0]
    known = player.deck[0]
    _open_divine(game, count=1)
    _answer_all(game, [(known.uid, "top")])

    game.move_card(player, known, "hand", reason="search")
    game.move_card(player, known, "deck")
    groups = game.deck_info(0, 0)
    assert groups[-1]["kind"] == "card"
    assert groups[-1]["card"]["uid"] == known.uid
    assert groups[-1]["position"] == len(player.deck)

    monkeypatch.setattr(game.rng, "shuffle", lambda deck: deck.reverse())
    game.shuffle_deck(player)
    assert game.deck_info(0, 0) == [
        {"kind": "backs", "first": 1, "last": len(player.deck)}]


def test_enemy_divination_knowledge_belongs_to_source_and_shuffle_clears_all_viewers(
        db, make_game):
    _divine_card(db, count=1, side="enemy")
    game = make_game()
    target = game.state.players[1]
    known = target.deck[0]
    _open_divine(game, player=0, side="enemy", count=1)
    _answer_all(game, [(known.uid, "top")])

    assert game.deck_info(0, 1)[0]["kind"] == "card"
    assert game.deck_info(1, 1) == [
        {"kind": "backs", "first": 1, "last": len(target.deck)}]

    _divine_card(db, count=1, side="self")
    options = _open_divine(game, player=1, count=1)
    _answer_all(game, [(options[0], "top")])
    assert game.deck_info(1, 1)[0]["kind"] == "card"

    game.shuffle_deck(target)
    assert game.deck_info(0, 1)[0]["kind"] == "backs"
    assert game.deck_info(1, 1)[0]["kind"] == "backs"


def test_card_status_entries_are_ordered_and_remove_hand_only_effects(db, make_game):
    """状态条目固定排序、每种灵咒去重；加护/蚀印离开手牌即移除且回手不恢复。"""
    from client.presentation import card_status_entries

    game = make_game()
    card = game.current.deck[0]
    card.mods.update({"revealed": True, "shelter": ["加护效果"], "etch": ["蚀印效果"]})
    card.invocations.extend([{"name": "梦魇"}, {"name": "梦魇"}])
    assert [entry["name"] for entry in card_status_entries(card, game.db)] == [
        "已展示", "加护", "蚀印", "梦魇"]
    game.move_card(game.current, card, "hand")
    game.move_card(game.current, card, "graveyard")
    assert "shelter" not in card.mods and "etch" not in card.mods
    assert card.mods["revealed"] is True


def test_online_deck_info_is_per_viewer_and_never_serializes_unknown_ids(db):
    async def go():
        _divine_card(db, count=2, side="enemy")
        room, ws0, ws1 = await _started_room(db)
        for pi in (0, 1):
            room.game.apply({"op": "ready", "player": pi})
        viewer = room.seat_to_player[0]
        target = 1 - viewer
        game = room.game
        game.state.phase = "battle"
        game.state.players[viewer].upgrades = 0
        first, second, *_ = game.state.players[target].deck
        from db.schema import InvocationDef
        db.invocations["梦魇"] = InvocationDef(name="梦魇", text="梦魇文本")
        first.mods["internal"] = "must-not-leak"
        first.mods["shelter"] = ["加护效果"]
        first.invocations.append({"name": "梦魇", "player": viewer, "source": None})
        _open_divine(game, player=viewer, side="enemy")
        _answer_all(game, [(first.uid, "top"), (second.uid, "bottom")])

        await room.broadcast_state()
        source_payload = [m for m in ws0.messages if m["type"] == "state"][-1]["payload"]
        other_payload = [m for m in ws1.messages if m["type"] == "state"][-1]["payload"]
        source_groups = source_payload["deck_info"][target]
        assert [group["kind"] for group in source_groups] == ["card", "backs", "card"]
        assert source_groups[0]["card"] == {
            "uid": first.uid, "id": first.id,
            "status_entries": [{"name": "加护", "text": "加护效果"},
                               {"name": "梦魇", "text": "梦魇文本"}],
        }
        assert "status_entries" not in source_groups[1]
        assert "mods" not in source_groups[0]["card"]
        assert "invocations" not in source_groups[0]["card"]
        assert source_groups[1] == {
            "kind": "backs", "first": 2, "last": len(game.state.players[target].deck) - 1}
        assert "id" not in source_groups[1] and "uid" not in source_groups[1]
        assert other_payload["deck_info"][target] == [{
            "kind": "backs", "first": 1, "last": len(game.state.players[target].deck)}]

        await room.resync(room.conns[0])
        resynced = [m for m in ws0.messages if m["type"] == "state"][-1]["payload"]
        assert resynced["deck_info"] == source_payload["deck_info"]
        room._cancel_timer()

    run(go())
