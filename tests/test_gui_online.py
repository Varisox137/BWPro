"""桌面 GUI 联机视图与 NetBridge 测试（QT_QPA_PLATFORM=offscreen）。"""
import json
import os
import threading
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QObject, QPointF, Qt, Signal
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QGraphicsSceneMouseEvent

from client import presentation as cli
from client.gui.app import MainWindow
from client.gui.online import NetBridge, OnlineBattleView, OnlineView
from client.gui.widgets import CardWidget
from db import deckcode, deckstore
from tests import factories as F


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


class FakeWS:
    def __init__(self, messages=()):
        self.messages = list(messages)
        self.sent = []
        self.closed = False

    def __iter__(self):
        return iter(self.messages)

    def send(self, text):
        self.sent.append(text)

    def close(self):
        self.closed = True


class FakeBridge(QObject):
    message = Signal(dict)
    disconnected = Signal(str)

    def __init__(self, ws):
        super().__init__()
        self.ws = ws
        self.sent = []

    def start(self):
        pass

    def send(self, msg):
        self.sent.append(msg)

    def send_cmd(self, cmd):
        self.sent.append({"type": "cmd", "cmd": cmd})

    def close(self):
        self.ws.close()


@pytest.fixture
def view(qapp, db, tmp_path):
    widget = OnlineView(db, store_path=tmp_path / "decks.json",
                        bridge_factory=FakeBridge)
    yield widget
    if widget.bridge is not None:
        widget.bridge.close()
    widget.close()
    widget.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()


def save_standard_deck(db, path):
    groups = deckcode.group_deck(db, F.TEAM, F.deck_of(*F.TEAM))
    deckstore.save_decks(db, [{"name": "联机卡组", "groups": groups, "env": None}], path)


def wait_for(qapp, predicate, timeout=3):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        qapp.processEvents()
        time.sleep(0.005)
    raise AssertionError("等待联机界面状态超时")


def test_net_bridge_forwards_messages_and_sends_without_wait(qapp):
    ws = FakeWS([json.dumps({"type": "notice", "text": "公告"}),
                 json.dumps({"type": "lobby", "ready": [], "deadline": None})])
    bridge = NetBridge(ws)
    received = []
    disconnected = []
    bridge.message.connect(received.append)
    bridge.disconnected.connect(disconnected.append)
    bridge.start()
    bridge._thread.join(timeout=2)
    for _ in range(10):
        qapp.processEvents()
    assert [msg["type"] for msg in received] == ["notice", "lobby"]
    assert disconnected == ["连接已断开"]
    bridge.send_cmd({"op": "ready"})
    assert json.loads(ws.sent[0]) == {"type": "cmd", "cmd": {"op": "ready"}}


def test_connection_runs_in_background_and_enters_lobby(qapp, db, view, monkeypatch):
    view.server_edit.setText("localhost:1037")
    warnings = []
    monkeypatch.setattr("client.gui.online.show_warning",
                        lambda _parent, title, text: warnings.append((title, text)),
                        raising=False)
    view.opener = lambda _url: (_ for _ in ()).throw(OSError("拒绝连接"))
    assert view.connect_server()
    wait_for(qapp, lambda: bool(warnings))
    assert "拒绝连接" in warnings[-1][1]
    assert view.connect_button.isEnabled()
    assert view.stack.currentWidget() is view.connect_page

    started, release = threading.Event(), threading.Event()
    sockets = []

    def open_socket(_url):
        started.set()
        release.wait(2)
        sockets.append(FakeWS())
        return sockets[-1]

    view.opener = open_socket
    assert view.connect_server()
    assert started.wait(1)
    assert not view.connect_button.isEnabled()
    assert not view.connect_server()
    qapp.processEvents()
    release.set()
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge))
    assert view.connect_button.isEnabled()
    assert view.server_url == "ws://localhost:1037/ws"
    assert view.stack.currentWidget() is view.lobby_page
    assert view.deck_combo.currentIndex() < 0
    assert not view.create_room()
    view.room_edit.setText("ABC123")
    assert not view.join_room()


def test_lobby_buttons_are_compact(qapp, view):
    assert view.server_edit.text() == "bwpro.varisox137.top"
    for button in (view.connect_button, view.create_button, view.join_button,
                   view.ready_button, view.env_button, view.leave_button):
        assert button.text()                       # 不得因裁切丢失按钮文案
        assert button.objectName() == "small"     # 使用小按钮 padding/字体，而非全局大按钮
        assert button.height() <= 36
        assert button.width() <= 220


def test_room_leave_and_navigation_preserve_connection_hierarchy(qapp, view):
    back = []
    view.on_back = lambda: back.append(True)
    view._open_bridge(FakeWS())
    view.stack.setCurrentWidget(view.lobby_page)  # 连接成功后的既有页面切换
    assert view.stack.currentWidget() is view.lobby_page
    view.in_lobby = True
    view.room_id = "ABC123"
    view.leave_room()
    assert view.bridge.sent == [{"type": "leave"}]

    view.handle_message({"type": "left"})
    assert not view.in_lobby
    assert view.stack.currentWidget() is view.lobby_page
    assert view.bridge is not None       # 仅退出房间，保持服务器连接
    assert view.room_id is None and view.token is None
    assert back == []

    bridge = view.bridge
    view.leave_to_menu()
    assert back == [True]
    assert view.bridge is bridge and not bridge.ws.closed
    assert view.stack.currentWidget() is view.lobby_page


def test_joined_owner_can_leave_before_opponent_arrives(qapp, view):
    view._open_bridge(FakeWS())
    view.handle_message({"type": "joined", "room_id": "ABC123",
                         "token": "1234abcd", "seat": 0})
    assert view.leave_button.isEnabled()
    view.leave_button.click()
    assert view.bridge.sent == [{"type": "leave"}]
    assert not view.bridge.ws.closed


def test_leave_clears_token_so_fresh_join_sends_new_identity(qapp, db, view):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view._open_bridge(FakeWS())
    view.handle_message({"type": "joined", "room_id": "ABC123",
                         "token": "1234abcd", "seat": 0})
    view.handle_message({"type": "left"})

    assert view.token_edit.text() == ""
    view.room_edit.setText("DEF456")
    assert view.join_room()
    msg = view.bridge.sent[-1]
    assert msg["type"] == "join" and msg["room_id"] == "DEF456"
    assert msg["token"] is None
    assert msg["deck_code"] == view.deck_code


def test_environment_edit_tracks_mode_and_room_membership(qapp, view):
    view._open_bridge(FakeWS())
    view._render_lobby()
    view.mode_combo.setCurrentIndex(view.mode_combo.findData("free"))
    assert view.env_edit.isEnabled()
    view.mode_combo.setCurrentIndex(view.mode_combo.findData("standard"))
    assert not view.env_edit.isEnabled()
    view.mode_combo.setCurrentIndex(view.mode_combo.findData("free"))
    assert view.env_edit.isEnabled()

    view.handle_message({"type": "joined", "room_id": "ABC123",
                         "token": "1234abcd", "seat": 0})
    view.handle_message({"type": "lobby", "ready": [], "deadline": None,
                         "mode": "free", "env_date": 20191212})
    assert view.env_edit.isEnabled()
    view.handle_message({"type": "lobby", "ready": ["玩家"], "deadline": None,
                         "mode": "free", "env_date": 20191212})
    assert not view.env_edit.isEnabled()
    view.handle_message({"type": "left"})
    assert view.env_edit.isEnabled()

    view.handle_message({"type": "joined", "room_id": "DEF456",
                         "token": "5678efab", "seat": 1})
    view.handle_message({"type": "lobby", "ready": [], "deadline": None,
                         "mode": "free", "env_date": 20191212})
    assert not view.env_edit.isEnabled()
    view.handle_message({"type": "left"})
    assert view.env_edit.isEnabled()


def test_free_room_requires_explicit_environment_but_standard_does_not(qapp, db, view):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view._open_bridge(FakeWS())
    view.mode_combo.setCurrentIndex(view.mode_combo.findData("free"))
    view.env_edit.clear()
    assert not view.create_room()
    assert "环境" in view.lobby_error.text()
    assert view.bridge.sent == []

    view.mode_combo.setCurrentIndex(view.mode_combo.findData("standard"))
    assert view.create_room()
    assert view.bridge.sent[-1]["type"] == "create"
    assert "env_date" not in view.bridge.sent[-1]


def test_lobby_messages_render_ready_environment_and_notices(qapp, db, view):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view.player_name = "玩家"
    view.deck_name = "联机卡组"
    view.handle_message({"type": "joined", "room_id": "ABC123", "token": "令牌", "seat": 0})
    deadline = time.time() + 15
    view.handle_message({"type": "lobby", "ready": ["玩家"], "deadline": deadline,
                         "mode": "free", "env_date": 20191212})
    assert "ABC123" in view.room_label.text()
    assert "联机卡组" in view.self_label.text()
    assert "取消准备" in view.ready_button.text()
    assert "20191212" in view.env_edit.text()
    assert "15" in view.lobby_status.text() or "14" in view.lobby_status.text()
    view.ready_button.click()
    assert view.ready_button.isEnabled()
    view.handle_message({"type": "notice", "text": "服务器公告"})
    assert "服务器公告" in view.lobby_error.text()
    view.handle_message({"type": "peer_left", "name": "对手"})
    assert "等待" in view.lobby_status.text()


def test_online_token_is_copyable_and_read_only(qapp, view):
    from PySide6.QtWidgets import QLineEdit

    assert view.token_edit.echoMode() == QLineEdit.Normal
    assert view.token_edit.isReadOnly()


def test_online_battle_notice_is_visible_until_message_is_cleared(qapp, view):
    view.stack.setCurrentWidget(view.battle)
    view.battle.error_label.hide()
    view.handle_message({"type": "notice", "text": "服务器公告"})
    assert not view.battle.error_label.isHidden()
    assert view.battle.error_label.text() == "公告：服务器公告"
    view.battle.error_label.clear()
    assert view.battle.error_label.isHidden()


def test_online_own_hand_label_and_deck_label_use_shared_layout(qapp, db):
    from client.gui.battle_scene import layout_positions

    battle = OnlineBattleView(db, send_command=lambda _command: None)
    positions = layout_positions()
    assert positions[("enemy_hand_label",)] == QPointF(1350, 156)
    assert positions[("own_hand_label",)] == QPointF(1350, 680)
    for label in (battle.enemy_hand_label, battle.own_hand_label,
                  battle.enemy_deck_label, battle.own_deck_label):
        assert (label.width(), label.height()) == (68, 64)
    battle.close()


def test_online_battle_state_push_and_command_send(qapp, db, make_game):
    game = make_game(mulligan=True)
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.timeline_timer.setInterval(0)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = json.loads(json.dumps(cli.hand_cards_info(game, 1)))
    battle.set_state(payload, timer={"kind": "mulligan", "deadline": time.time() + 30},
                     log=["开局"], timeline=[])
    assert "⏱ 调度 0:" in battle.phase_label.text()
    assert all(isinstance(uid, int) for uid in battle.hand_info())
    assert battle.viewer == 1
    assert battle.stack.currentWidget() is battle.battle_page
    scene = battle.battle_scene
    assert len([key for key in scene.cards if key[0] == "hand"
                and scene.cards[key].player == 1]) == 5
    slots = {key: item for key, item in scene.cards.items() if key[0] == "shiki"}
    refs = {key: item.payload for key, item in slots.items()}
    assert scene.cards[("player", 0)].y() < scene.cards[("player", 1)].y()
    battle.me = 0
    battle.refresh()
    assert not battle._handoff_pending
    assert battle.handoff_dialog is None
    assert {key: item for key, item in scene.cards.items() if key[0] == "shiki"} == slots
    assert {key: item.payload for key, item in slots.items()} == refs
    assert scene.cards[("player", 1)].y() < scene.cards[("player", 0)].y()
    battle.show_log()
    battle.reset_session()
    assert battle.log_dialog.isHidden()
    battle.me = 1
    battle.set_state(payload, timer={"kind": "mulligan", "deadline": time.time() + 30},
                     log=["开局"], timeline=[])
    uid = game.state.players[1].hand[0].uid
    dialog = battle.choice_dialog
    assert dialog is not None and dialog._pending["kind"] == "mulligan"
    QTest.mouseClick(dialog.option_view.option_widgets[0], Qt.LeftButton)
    QTest.mouseClick(dialog.option_view.option_buttons[uid], Qt.LeftButton)
    qapp.processEvents()
    assert sent[0]["op"] == "mulligan" and sent[0]["player"] == 1
    assert battle.choice_dialog is dialog and not dialog.isEnabled()
    assert game.state.players[1].hand[0].uid == uid  # 本地 state 不被直接修改
    game.apply({"op": "mulligan", "player": 1, "uid": uid})
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = json.loads(json.dumps(cli.hand_cards_info(game, 1)))
    battle.set_state(payload, log=[], timeline=[])
    assert battle.choice_dialog is dialog and dialog.isEnabled()
    assert set(dialog.option_view.option_buttons) == {
        card.uid for card in game.state.players[1].hand}
    battle.close()


def test_online_phase_countdown_preserves_two_lines(qapp, db, make_game):
    game = make_game(mulligan=True)
    battle = OnlineBattleView(db, send_command=lambda _command: None)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"),
                     timer={"kind": "mulligan", "deadline": time.time() + 30},
                     log=[], timeline=[])
    battle._update_countdown()
    battle._update_countdown()
    active = game.state.players[game.state.active]
    assert battle._phase_lines() == (
        f"{active.name} 回合{active.turn_count}", "调度阶段")
    text = battle.phase_label.text()
    assert text.count("⏱") == 1
    assert f"{active.name} 回合{active.turn_count}" in text
    assert '<div style="font-size:20px">调度阶段　⏱ 调度 0:' in text
    battle.close()


def test_online_actions_remain_available_during_timeline(qapp, db, make_game):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[{"m": "结算"}])
    assert battle.timeline_queue
    assert battle._can_send({"op": "end_turn"})
    battle._awaiting_state = True
    assert not battle._can_send({"op": "end_turn"})
    battle.close()


def test_online_card_use_animation_for_both_players_is_nonblocking_and_cleans_up(
        qapp, db, make_game):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=[])
    scene = battle.battle_scene
    assert not scene._card_use_animations

    cards = [game.state.players[pi].hand[0] for pi in (0, 1)]
    entries = [{"k": "a", "u": card.uid, "c": card.id, "p": pi}
               for pi, card in enumerate(cards)]
    for pi, card in enumerate(cards):
        game.state.players[pi].hand.remove(card)
    game.state.timeline.extend(entries)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=entries)

    assert not battle.timeline_queue
    assert battle._inputs_open()
    for _ in range(10):
        if scene._card_use_animations:
            break
        for animation in list(scene._visual_animations):
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
    assert len(scene._card_use_animations) == 1
    first = scene._card_use_animations[0]
    assert scene._card_use_items[first].cdef.id == cards[0].id
    first.setCurrentTime(first.duration())
    qapp.processEvents()
    assert len(scene._card_use_animations) == 1
    second = scene._card_use_animations[0]
    assert scene._card_use_items[second].cdef.id == cards[1].id
    second.setCurrentTime(second.duration())
    qapp.processEvents()
    assert not scene._card_use_animations
    assert not scene._card_use_items
    assert not battle.played_timeline
    battle.close()


def test_online_reset_session_clears_animations_and_reconnect_history(qapp, db, make_game):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=[])
    scene = battle.battle_scene

    card = game.state.players[0].hand[0]
    game.state.players[0].hand.remove(card)
    game.state.players[0].combat_index = 0
    entry = {"k": "a", "u": card.uid, "c": card.id, "p": 0}
    move = {"k": "v", "v": "move", "p": 0, "s": 0, "zone": "combat"}
    entries = [move, entry]
    game.state.timeline.extend(entries)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=entries)
    assert scene._move_animations
    assert not scene._card_use_animations
    for _ in range(10):
        if scene._card_use_animations:
            break
        for animation in list(scene._visual_animations):
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
    assert scene._card_use_animations
    assert scene._animation_timeline

    battle.reset_session()
    assert not scene._move_animations
    assert not scene._card_use_animations
    assert not scene._card_use_items
    assert scene._animation_timeline is None

    battle.set_state(payload, log=[], timeline=[])
    assert not scene._move_animations
    assert not scene._card_use_animations
    assert not scene._card_use_items
    battle.close()


def test_online_second_start_resize_before_state(qapp, view, make_game):
    game = make_game(mulligan=False)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    view.me = view.battle.me = 0
    view.battle.set_state(payload, log=[], timeline=[])
    scene = view.battle.battle_scene
    assert scene.deck_backs

    view.handle_message({"type": "start", "player_index": 0, "opponent": "B"})
    assert scene.game is None and scene.deck_backs
    view.battle.battle_view.resize(2000, 900)
    scene.set_viewport_size(2000, 900)
    view.battle.set_state(payload, log=[], timeline=[])
    assert scene.game is not None


def test_online_state_push_clears_pending_usage(qapp, db, make_game):
    game = make_game(mulligan=False)
    db.cards[10010153] = F.card(10010153, token=True, cost=0, level=0)
    db.cards[10010154] = F.card(10010154, token=True, cost=1, level=3)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[10010153, 10010154])
    card = F.give(game, 0, 10010161)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(payload, log=[], timeline=[])
    assert battle.play_card(card.uid)
    assert battle._usage_pending is not None
    assert battle.usage_dialog is not None

    battle.set_state(payload, log=[], timeline=[])
    assert battle._usage_pending is None
    assert battle.usage_dialog is None
    assert battle.choice_dialog is None
    assert battle._inputs_open()
    battle.close()


def test_online_usage_options_consume_server_hand_info(qapp, db, make_game, monkeypatch):
    game = make_game(mulligan=False)
    db.cards[10010153] = F.card(10010153, token=True, cost=0, level=0)
    db.cards[10010154] = F.card(10010154, token=True, cost=1, level=3)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[10010153, 10010154])
    card = F.give(game, 0, 10010161)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 0
    battle.set_state(payload, log=[], timeline=[])

    def local_calculation_forbidden(*_args):
        raise AssertionError("联机主动多择不应重新调用本地 usage_options")

    monkeypatch.setattr(battle.game, "usage_options", local_calculation_forbidden)
    assert battle.play_card(card.uid)
    options = battle.usage_dialog.option_view.options
    assert [(option.answer, option.cdef.id, option.enabled) for option in options] == [
        ("choice:0", 10010153, True), ("choice:1", 10010154, False)]
    battle.usage_dialog.option_view.select("choice:0")
    battle.usage_dialog.option_view.confirm()
    qapp.processEvents()
    assert sent == [{"op": "play_card", "uid": card.uid, "choice": 0}]
    battle.close()


def test_online_missing_usage_never_falls_back_to_local_rules(db, make_game):
    from types import MethodType, SimpleNamespace
    from client.gui.battle import HotseatView

    game = make_game(mulligan=False)
    card = game.current.hand[0]

    def local_calculation_forbidden(*_args):
        raise AssertionError("缺少服务器 usage 时联机不得本地推规则")

    game.usage_options = local_calculation_forbidden
    view = SimpleNamespace(game=game, db=db, _inputs_open=lambda: True,
                           hand_info=lambda: {card.uid: {}})
    view._usage_options = MethodType(OnlineBattleView._usage_options, view)
    assert not HotseatView.play_card(view, card.uid)


def test_online_state_push_only_loads_initial_or_reconnect_state(qapp, db, make_game, monkeypatch):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    calls = []
    monkeypatch.setattr(battle.battle_scene, "show_loading",
                        lambda prefix: calls.append(("show", prefix)))
    monkeypatch.setattr(battle.battle_scene, "hide_loading",
                        lambda: calls.append(("hide",)))

    battle.set_state(payload, log=[], timeline=[])
    battle.set_state(payload, log=[], timeline=[])
    assert calls == [("show", "正在准备对局"), ("hide",)]

    battle.reset_session()
    battle.set_state(payload, log=[], timeline=[])
    assert calls == [("show", "正在准备对局"), ("hide",)] * 2
    battle.close()


def test_online_reset_session_clears_pending_usage_before_reconnect(qapp, db, make_game):
    game = make_game(mulligan=False)
    db.cards[10010153] = F.card(10010153, token=True, cost=0, level=0)
    db.cards[10010154] = F.card(10010154, token=True, cost=1, level=3)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[10010153, 10010154])
    card = F.give(game, 0, 10010161)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(payload, log=[], timeline=[])
    assert battle.play_card(card.uid)
    assert battle._usage_pending is not None

    battle.reset_session()
    assert battle._usage_pending is None
    assert battle.usage_dialog is None
    battle.set_state(payload, log=[], timeline=[])
    assert battle._usage_pending is None
    assert battle.usage_dialog is None
    assert battle._inputs_open()
    battle.close()


def test_online_enemy_turn_blocks_all_active_inputs(qapp, db, make_game):
    game = make_game(mulligan=False)
    game.state.active = 1
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=[])
    scene = battle.battle_scene
    assert not battle._inputs_open()
    assert not battle.end_turn_button.isEnabled()
    assert all(not item.playable for key, item in scene.cards.items()
               if key[0] in ("hand", "shiki") and item.player == 0)
    hand = scene.cards[("hand", game.state.players[0].hand[0].uid)]
    shiki = scene.cards[("shiki", 0, 0)]
    assert not scene.drag_controller.press(hand, hand.scenePos())
    assert not scene.drag_controller.press(shiki, shiki.scenePos())
    assert not battle.end_turn()
    assert not battle.assault(0)
    assert not battle.play_card(hand.uid)
    assert sent == []
    battle.close()


def test_online_sanitized_enemy_hand_keeps_distinct_private_slots(qapp, db, make_game):
    from server.room import sanitize_state

    game = make_game(mulligan=False)
    enemy = game.state.players[1]
    for card, hand_seq in zip(enemy.hand, (50, 10, 40, 20, 30)):
        card.hand_seq = hand_seq
    revealed = enemy.hand[1]
    revealed.mods["revealed"] = True
    payload = sanitize_state(game.state.model_dump(mode="json"), viewer=0)
    payload["hand_info"] = json.loads(json.dumps(cli.hand_cards_info(game, 0)))
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(payload, log=[], timeline=[])

    sanitized = battle.game.state.players[1].hand
    assert len(sanitized) == 5
    assert [card.hand_seq for card in sorted(sanitized, key=lambda c: c.hand_seq)] == [
        10, 20, 30, 40, 50]
    items = [battle.battle_scene.cards[("hand", card.uid)]
             for card in sorted(sanitized, key=lambda c: c.hand_seq)]
    assert len({item.key for item in items}) == 5
    assert [item.x() for item in items] == sorted(item.x() for item in items)
    assert len({item.x() for item in items}) == 5
    revealed_item = battle.battle_scene.cards[("hand", revealed.uid)]
    assert items.index(revealed_item) == 0
    assert revealed_item.revealed and revealed_item.cdef.id == revealed.id
    assert revealed_item.payload.id == revealed.id
    for card, item in zip(sorted(sanitized, key=lambda c: c.hand_seq), items):
        if card.uid == revealed.uid:
            continue
        assert card.id == 0 and card.mods == {}
        assert item.cdef is None and item.payload is None
    battle.close()


def test_reconnect_restores_pending_choice(qapp, db, make_game):
    game = make_game(mulligan=True)
    game.state.pending_choice = {"kind": "deck_top_pick", "player": 1,
                                 "options": [c.uid for c in game.state.players[1].deck[:2]],
                                 "remaining": 1}
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 1)
    battle.set_state(payload, log=[], timeline=[])
    assert battle.choice_dialog is not None
    battle.answer_pending(game.state.pending_choice["options"][0])
    assert sent[0]["op"] == "choose"
    battle.close()


def test_online_choice_immediate_feedback_sends_once_waits_and_reconnects(qapp, db, make_game):
    game = make_game(mulligan=True)
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    card = F.give(game, 1, field_id)
    game._open_discard_pick(1, 1, card_type="field")
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 1)
    battle.set_state(payload, log=[], timeline=[])
    unanswered = battle.choice_dialog
    unanswered_cards = unanswered.findChildren(CardWidget)
    destroyed = []
    unanswered.destroyed.connect(lambda: destroyed.append(True))
    battle.reset_session()
    assert unanswered.isHidden()
    QTest.mouseClick(unanswered_cards[0], Qt.LeftButton)
    assert sent == []
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()
    assert destroyed == [True]

    battle.set_state(payload, log=[], timeline=[])
    dialog = battle.choice_dialog
    assert dialog is not unanswered
    cards = dialog.findChildren(CardWidget)
    assert len(cards) == 1

    QTest.mouseClick(cards[0], Qt.LeftButton)
    QTest.mouseClick(dialog.option_view.option_buttons[card.uid], Qt.LeftButton)
    assert sent == []
    assert dialog.isHidden()
    assert not dialog.isEnabled()
    assert battle.choice_dialog is None
    dialog.option_view.confirm(card.uid)
    qapp.processEvents()
    assert sent == [{"op": "choose", "player": 1, "uid": card.uid}]
    assert battle._awaiting_state
    assert battle.choice_dialog is None
    assert battle._choice_key is None
    battle._sync_pending_choice()
    assert len(sent) == 1
    assert battle.choice_dialog is None

    battle.reset_session()
    battle.set_state(payload, log=[], timeline=[])
    restored = battle.choice_dialog
    assert restored is not None and restored is not dialog
    assert not restored.isHidden()
    assert len(restored.findChildren(CardWidget)) == 1
    restored.reject()
    assert not restored.isHidden()
    battle.close()


def test_online_suspended_choice_reset_clears_restore_entry(qapp, db, make_game):
    """联机会话重置不得让上一局的挂起弹窗或恢复按钮泄漏到新局。"""
    game = make_game(mulligan=True)
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    card = F.give(game, 1, field_id)
    game._open_discard_pick(1, 1, card_type="field")
    battle = OnlineBattleView(db, send_command=lambda _command: None)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 1)
    battle.set_state(payload, log=[], timeline=[])
    dialog = battle.choice_dialog

    dialog.showMinimized()
    qapp.processEvents()
    assert dialog.isHidden()
    assert battle._suspended_dialog is dialog
    assert battle.return_dialog_button.isVisible()
    battle.reset_session()
    assert battle._suspended_dialog is None
    assert not battle.return_dialog_button.isVisible()

    battle.set_state(payload, log=[], timeline=[])
    assert battle.choice_dialog is not dialog
    assert not battle.choice_dialog.isHidden()
    assert battle._suspended_dialog is None
    battle.close()


def test_online_suspended_choice_rebinds_same_pending_state(qapp, db, make_game):
    """相同 pending 推送复用挂起弹窗时也更新游戏上下文，恢复后可作答。"""
    game = make_game(mulligan=True)
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    card = F.give(game, 1, field_id)
    game._open_discard_pick(1, 1, card_type="field")
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 1)
    battle.set_state(payload, log=[], timeline=[])
    dialog = battle.choice_dialog
    dialog.showMinimized()
    qapp.processEvents()

    battle.set_state(payload, log=[], timeline=[])
    assert battle.choice_dialog is dialog
    battle.return_dialog_button.click()
    dialog.option_view.select(card.uid)
    dialog.option_view.confirm(card.uid)
    qapp.processEvents()

    assert sent == [{"op": "choose", "player": 1, "uid": card.uid}]
    battle.close()


def test_online_pending_resolution_while_suspended_refreshes_inputs(qapp, db, make_game):
    """挂起中收到 pending 消失的新 state 后，场景与回合按钮必须立即解锁。"""
    game = make_game(mulligan=False)
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    F.give(game, 0, field_id)
    game._open_discard_pick(0, 1, card_type="field")
    battle = OnlineBattleView(db, send_command=lambda _command: None)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=[])
    battle.choice_dialog.showMinimized()
    qapp.processEvents()

    game.state.pending_choice = None
    resolved = game.state.model_dump(mode="json")
    resolved["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(resolved, log=[], timeline=[])

    assert battle._suspended_dialog is None
    assert battle._inputs_open()
    assert battle.battle_scene.inputs_open
    assert battle.end_turn_button.isEnabled()
    battle.close()


def test_online_suspended_mulligan_blocks_public_commands(qapp, db, make_game):
    """初始调度挂起后，公开 ready/mulligan 方法也不得发送指令。"""
    game = make_game(mulligan=True)
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=[])
    battle.choice_dialog.showMinimized()
    qapp.processEvents()

    assert not battle.ready()
    assert not battle.mulligan(game.current.hand[0].uid)
    assert sent == []
    battle.close()


def test_online_suspended_usage_blocks_end_turn(qapp, db, make_game):
    """多择使用方式挂起后，联机结束回合不得绕过界面输入锁。"""
    game = make_game(mulligan=False)
    db.cards[10010153] = F.card(10010153, token=True, cost=0, level=0)
    db.cards[10010154] = F.card(10010154, token=True, cost=0, level=0)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[10010153, 10010154])
    card = F.give(game, 0, 10010161)
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, log=[], timeline=[])
    assert battle.play_card(card.uid)
    battle.usage_dialog.showMinimized()
    qapp.processEvents()

    assert not battle.end_turn()
    assert sent == []
    battle.close()


def _click_online_choice_without_processing(db, make_game):
    game = make_game(mulligan=True)
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    card = F.give(game, 1, field_id)
    game._open_discard_pick(1, 1, card_type="field")
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 1)
    battle.set_state(payload, log=[], timeline=[])
    dialog = battle.choice_dialog
    QTest.mouseClick(dialog.findChildren(CardWidget)[0], Qt.LeftButton)
    QTest.mouseClick(dialog.option_view.option_buttons[card.uid], Qt.LeftButton)
    assert sent == []
    assert dialog.isHidden()
    return battle, payload, sent


def test_online_choice_session_boundary_reset_cancels_answer(
        qapp, db, make_game, monkeypatch):
    import sys

    battle, _payload, sent = _click_online_choice_without_processing(db, make_game)
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args))
    battle.reset_session()
    try:
        qapp.processEvents()
    except Exception as error:
        errors.append(error)

    assert errors == []
    assert sent == []
    assert battle.game is None
    assert battle.choice_dialog is None
    battle.close()


def test_online_choice_session_boundary_game_over_does_not_reopen(qapp, db, make_game):
    battle, _payload, sent = _click_online_choice_without_processing(db, make_game)
    battle.show_game_over(None, "player_left")
    qapp.processEvents()

    assert sent == []
    assert battle.choice_dialog is None
    assert battle._choice_key is None
    battle.close()


def test_online_choice_session_boundary_equal_new_state_is_not_answered(qapp, db, make_game):
    battle, payload, sent = _click_online_choice_without_processing(db, make_game)
    old_game = battle.game
    old_pending = old_game.state.pending_choice
    battle.set_state(payload, log=[], timeline=[])
    new_pending = battle.game.state.pending_choice
    assert battle.game is not old_game
    assert new_pending == old_pending
    assert new_pending is not old_pending
    new_dialog = battle.choice_dialog
    assert new_dialog is not None and not new_dialog.isHidden()

    qapp.processEvents()
    assert sent == []
    assert not battle._awaiting_state
    assert battle.choice_dialog is new_dialog
    assert not new_dialog.isHidden()
    battle.close()


def test_online_choice_session_boundary_destroy_cancels_answer(
        qapp, db, make_game, monkeypatch):
    import sys

    battle, _payload, sent = _click_online_choice_without_processing(db, make_game)
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args))
    battle.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    try:
        qapp.processEvents()
    except Exception as error:
        errors.append(error)

    assert errors == []
    assert sent == []


def test_online_choice_dialog_receive_error_restores_retry(qapp, db, make_game):
    game = make_game(mulligan=True)
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    card = F.give(game, 1, field_id)
    game._open_discard_pick(1, 1, card_type="field")
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 1
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 1)
    battle.set_state(payload, log=[], timeline=[])
    first_dialog = battle.choice_dialog
    QTest.mouseClick(first_dialog.findChildren(CardWidget)[0], Qt.LeftButton)
    QTest.mouseClick(first_dialog.option_view.option_buttons[card.uid], Qt.LeftButton)
    qapp.processEvents()
    command = {"op": "choose", "player": 1, "uid": card.uid}
    assert sent == [command]

    battle.receive_error("选择已失效")
    restored = battle.choice_dialog
    assert restored is not None and restored is not first_dialog
    assert not restored.isHidden()
    assert not battle._awaiting_state
    QTest.mouseClick(restored.findChildren(CardWidget)[0], Qt.LeftButton)
    QTest.mouseClick(restored.option_view.option_buttons[card.uid], Qt.LeftButton)
    qapp.processEvents()
    assert sent == [command, command]
    battle.close()


def test_online_failed_send_does_not_lock_inputs(qapp, db, make_game):
    game = make_game(mulligan=True)
    battle = OnlineBattleView(db, send_command=lambda _cmd: False)
    battle.me = 1
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[])
    uid = game.state.players[1].hand[0].uid
    assert not battle.mulligan(uid)
    assert not battle._awaiting_state
    assert not battle.error_label.isHidden()
    battle.close()


def test_online_nested_state_push_keeps_latest_scene(qapp, db, make_game, monkeypatch):
    old_game = make_game(mulligan=True)
    new_game = make_game(mulligan=True)
    new_game.state.players[0].health = 17
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    nested = []
    monkeypatch.setattr(battle.battle_scene.loading, "tick", lambda: nested.append(1) or (
        battle.set_state(new_game.state.model_dump(mode="json"), log=[], timeline=[])
        if len(nested) == 1 else None))
    battle.set_state(old_game.state.model_dump(mode="json"), log=[], timeline=[])
    assert battle.game.state.players[0].health == 17
    assert battle.battle_scene.cards[("player", 0)].health == 17
    battle.close()


def test_online_page_show_restarts_clock_and_environment_updates_scene(qapp, view):
    view.leave_to_menu()
    assert not view.clock.isActive()
    view.show()
    qapp.processEvents()
    assert view.clock.isActive()
    view._apply_env(20191212)
    assert view.battle.db is view.db
    assert view.battle.battle_scene.db is view.db


def test_hidden_online_state_queues_without_restarting_timers(qapp, view, make_game):
    game = make_game(mulligan=False)
    view.me = view.battle.me = 0
    view.show()
    qapp.processEvents()
    view.leave_to_menu()
    view.hide()
    qapp.processEvents()
    assert not view.battle.timeline_timer.isActive()
    assert not view.battle.countdown_timer.isActive()

    view.handle_message({
        "type": "state", "payload": game.state.model_dump(mode="json"),
        "timer": {"kind": "turn", "deadline": time.time() + 30},
        "timeline": [{"m": "隐藏期间结算"}],
    })
    assert view.battle.game is not None
    assert view.battle.timeline_queue
    assert not view.battle.timeline_timer.isActive()
    assert not view.battle.countdown_timer.isActive()

    view.show()
    qapp.processEvents()
    assert view.battle.timeline_timer.isActive()
    assert view.battle.countdown_timer.isActive()


def test_main_window_online_page_and_theme(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    view = win.pages["online"]
    assert isinstance(view, OnlineView)
    win.toggle_theme()
    assert view.theme == "dark"
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view.bridge_factory = FakeBridge
    sockets = []

    def open_socket(_url):
        sockets.append(FakeWS())
        return sockets[-1]

    view.opener = open_socket
    assert view.connect_server()
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge))
    assert isinstance(view.bridge, FakeBridge)
    view.room_id = "ABC123"
    view.token = "1234abcd"
    view.battle.timeline_queue.append((None, "待恢复结算"))
    view.battle.timeline_timer.start()
    win.go("online")
    assert win.game_menu_button.isHidden()
    view.stack.setCurrentWidget(view.battle)
    assert not win.game_menu_button.isHidden()
    bridge = view.bridge
    win.back_button.click()
    assert win.stack.currentIndex() == 0
    assert not sockets[0].closed and view.bridge is bridge
    assert view.room_id == "ABC123" and view.token == "1234abcd"
    assert view.stack.currentWidget() is view.battle
    assert not view.clock.isActive()
    assert not view.battle.timeline_timer.isActive()
    assert not view.battle.countdown_timer.isActive()

    win.show()
    win.go("online")
    qapp.processEvents()
    assert win.stack.currentWidget() is view
    assert view.stack.currentWidget() is view.battle
    assert view.clock.isActive()
    assert view.battle.timeline_timer.isActive()
    assert view.battle.countdown_timer.isActive()

    win.game_menu_button.click()
    assert win.stack.currentIndex() == 0
    assert view.bridge is bridge and not sockets[0].closed
    assert view.stack.currentWidget() is view.battle
    assert not view.clock.isActive()
    assert not view.battle.timeline_timer.isActive()
    assert not view.battle.countdown_timer.isActive()
    win.go("online")
    qapp.processEvents()
    assert view.stack.currentWidget() is view.battle
    assert view.clock.isActive()
    assert view.battle.timeline_timer.isActive()
    assert view.battle.countdown_timer.isActive()
    win.close()


def test_disconnected_join_reopens_socket_and_sends_token(qapp, db, view):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view.server_url = "ws://localhost:1037/ws"
    view.opener = lambda _url: FakeWS()
    view.room_id = "ABC123"
    view.token = "令牌"
    view.room_edit.setText(view.room_id)
    view.token_edit.setText(view.token)
    view.bridge = None  # 手动“加入 / 重连”通道；自动重连由独立用例覆盖
    assert view.join_room()
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge) and view.bridge.sent,
             timeout=2)
    assert isinstance(view.bridge, FakeBridge)
    msg = view.bridge.sent[0]
    assert msg["type"] == "join" and msg["token"] == "令牌"
    assert msg["deck_code"] is None


@pytest.mark.parametrize("inputs_were_closed", [False, True])
def test_online_message_game_over_is_read_only_and_resettable(
        qapp, db, make_game, monkeypatch, inputs_were_closed):
    game = make_game(mulligan=False)
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, timeline=[{"m": "终局后记录"}])
    battle._awaiting_state = inputs_were_closed
    battle._update_input_widgets()
    assert battle._inputs_open() is not inputs_were_closed

    battle.show_game_over(None, "engine_error")
    assert not battle._inputs_open()
    assert not battle.end_turn_button.isEnabled()
    assert battle.battle_scene.game_over
    assert not battle._can_send({"op": "upgrade", "index": 0})
    assert not battle._can_send({"op": "end_turn"})
    assert not battle.upgrade(0)
    assert not battle.end_turn()
    assert sent == []

    details = []
    monkeypatch.setattr(battle, "show_shiki_detail", details.append)
    item = battle.battle_scene.cards[("shiki", 0, 0)]
    event = QGraphicsSceneMouseEvent(QEvent.GraphicsSceneMouseRelease)
    event.setButton(Qt.RightButton)
    event.setScenePos(item.scenePos())
    item.mouseReleaseEvent(event)
    assert details == [item.payload]
    while battle.timeline_queue:
        battle.play_next_timeline()
    assert battle.battle_scene.game_over
    assert not battle._inputs_open()

    battle.reset_session()
    assert not battle.battle_scene.game_over
    battle.set_state(payload, log=[], timeline=[])
    assert battle._inputs_open()
    assert battle._can_send({"op": "end_turn"})
    battle.close()


def test_online_winner_state_blocks_direct_commands(qapp, db, make_game):
    game = make_game(mulligan=False)
    game.state.winner = 0
    sent = []
    battle = OnlineBattleView(db, send_command=sent.append)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[])
    assert not battle._inputs_open()
    assert not battle._can_send({"op": "upgrade", "index": 0})
    assert not battle._can_send({"op": "end_turn"})
    assert not battle.upgrade(0)
    assert not battle.end_turn()
    assert sent == []
    battle.close()


@pytest.mark.parametrize("winner", [None, 0])
def test_online_game_over_clears_targeting_and_restores_details(
        qapp, db, make_game, monkeypatch, winner):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[])
    scene = battle.battle_scene
    item = scene.cards[("player", 0)]
    battle.pending_command = {"op": "play_card", "uid": game.current.hand[0].uid}
    battle.target_specs = [("target", {})]
    battle.legal_targets = [item.payload]
    scene.legal_targets = [item.payload]
    battle._render_state()
    assert item.targetable and not battle.cancel_target_button.isHidden()

    if winner is not None:
        battle.game.state.winner = winner
    details, targets = [], []
    monkeypatch.setattr(battle, "show_player_detail", details.append)
    monkeypatch.setattr(battle, "choose_target", targets.append)
    battle.show_game_over(winner, "engine_error")

    assert battle.pending_command is None
    assert battle.target_specs == []
    assert battle.legal_targets == []
    assert scene.legal_targets == []
    assert not item.targetable
    assert battle.cancel_target_button.isHidden()
    assert battle.target_label.isHidden()
    avatar_pos = item.scenePos() + QPointF(50, 50)
    event = QGraphicsSceneMouseEvent(QEvent.GraphicsSceneMouseRelease)
    event.setButton(Qt.RightButton)
    event.setScenePos(avatar_pos)
    item.mouseReleaseEvent(event)
    assert details == [0]
    assert targets == []
    assert not battle.result_banner.isHidden()
    battle.close()


@pytest.mark.parametrize("winner", [None, 0])
def test_online_game_over_clears_usage_and_pending_choice(
        qapp, db, make_game, winner):
    game = make_game(mulligan=False)
    db.cards[10010153] = F.card(10010153, token=True, cost=0, level=0)
    db.cards[10010154] = F.card(10010154, token=True, cost=1, level=3)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[10010153, 10010154])
    card = F.give(game, 0, 10010161)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(payload, log=[], timeline=[])
    assert battle.play_card(card.uid)
    assert battle._usage_pending is not None
    assert battle.usage_dialog is not None
    battle.game.state.pending_choice = {
        "kind": "deck_top_pick", "player": 0, "remaining": 1,
        "options": [card.uid for card in battle.game.current.deck[:2]],
    }
    battle._sync_pending_choice()
    dialog = battle.choice_dialog
    assert dialog is not None and not dialog.isHidden()
    dialog.showMinimized()
    qapp.processEvents()
    assert battle._suspended_dialog is dialog
    assert battle.return_dialog_button.isVisible()

    if winner is not None:
        battle.game.state.winner = winner
    battle.show_game_over(winner, "engine_error")

    assert battle._usage_pending is None
    assert battle.usage_dialog is None
    assert battle.choice_dialog is None
    assert battle.choice_dialog is None
    assert battle._choice_key is None
    assert battle._suspended_dialog is None
    assert not battle.return_dialog_button.isVisible()
    assert dialog.isHidden()
    assert not battle.result_banner.isHidden()
    battle.close()


def test_online_result_waits_only_for_lethal_player_damage(qapp, db, make_game):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[])
    scene = battle.battle_scene

    enemy = battle.game.state.players[1]
    battle.game.deal_to_player(1, enemy.health + enemy.shield, None)
    battle.game._drain_queue()
    assert battle.game.state.winner == 0
    battle.game.state.timeline.extend([
        {"k": "v", "v": "defeated", "p": 1, "s": 0},
        {"k": "v", "v": "move", "p": 1, "s": 0, "zone": "ready"},
    ])
    payload = battle.game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(battle.game, 0)
    started = []
    original = scene._start_traced_visual

    def track(event):
        started.append(event["v"])
        original(event)

    scene._start_traced_visual = track
    battle.set_state(payload, log=[], timeline=[])
    assert scene.visual_busy
    assert battle.result_banner.isHidden()

    while scene.visual_busy:
        for animation in list(scene._visual_animations):
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
    assert started and started[-1] == "damage"
    assert "defeated" not in started and "move" not in started
    assert not battle.result_banner.isHidden()
    assert not battle.result_back.isHidden()
    battle.close()


def test_online_result_waits_visual_busy_winner_none_immediate(qapp, db, make_game):
    game = make_game(mulligan=False)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[])
    scene = battle.battle_scene
    scene.play_visual_event({"v": "damage", "p": 0, "s": 0, "amount": 3})
    assert scene.visual_busy

    battle.show_game_over(None, "player_left")
    assert not battle.result_banner.isHidden()
    assert "player_left" in battle.result_banner.text()
    battle.close()


def test_game_over_is_immediate_during_timeline_playback(qapp, db, make_game, monkeypatch):
    game = make_game(mulligan=True)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    battle.set_state(payload, timeline=[{"m": "最后结算"}])
    battle.show_game_over(None, "player_left")
    assert battle.timeline_queue
    assert not battle.result_banner.isHidden()
    assert "player_left" in battle.result_banner.text()

    repeated_shows = []
    monkeypatch.setattr(battle.result_banner, "show", lambda: repeated_shows.append(True))
    while battle.timeline_queue:
        played_count = len(battle.played_timeline)
        battle.play_next_timeline()
        assert len(battle.played_timeline) == played_count + 1
        assert not battle.result_banner.isHidden()
    assert repeated_shows == []
    assert [message for _seq, message in battle.played_timeline] == ["最后结算"]
    assert battle.battle_scene.game_over
    assert not battle._inputs_open()
    battle.close()


def test_online_timeline_not_duplicated_in_application_log(qapp, db, make_game, caplog):
    import logging

    game = make_game(mulligan=True)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.timeline_timer.setInterval(0)
    with caplog.at_level(logging.INFO, logger="bwpro.battle"):
        battle.set_state(game.state.model_dump(mode="json"),
                         timeline=[{"m": "联机结算记录"}])
        while battle.timeline_queue:
            battle.play_next_timeline()
    assert not any(record.message.startswith("OnlineBattleView")
                   and "联机结算记录" in record.message for record in caplog.records)
    battle.close()


def test_online_writes_only_server_trace(qapp, db, make_game, caplog):
    import logging

    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    with caplog.at_level(logging.INFO, logger="bwpro.battle"):
        battle.receive_trace([{"kind": "op", "message": "服务端 op", "owner": 0}])
    assert any("服务端 op" in record.message for record in caplog.records)
    battle.close()


def test_online_state_message_forwards_server_trace(qapp, db, make_game, view, caplog):
    import logging

    game = make_game(mulligan=True)
    view.me = 0
    view.battle.me = 0
    with caplog.at_level(logging.INFO, logger="bwpro.battle"):
        view.handle_message({
            "type": "state",
            "payload": game.state.model_dump(mode="json"),
            "trace": [{"kind": "event", "message": "state 转发追踪", "owner": 0,
                       "seq": 7, "summary": "on_turn_start"}],
        })
    assert any(record.name == "bwpro.battle" and "state 转发追踪" in record.message
               and "seq=7" in record.message for record in caplog.records)


def test_online_card_detail_uses_payload_runtime_without_recalculation(
        qapp, db, make_game, monkeypatch):
    game = make_game(mulligan=True)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.timeline_timer.setInterval(0)
    battle.me = 0
    payload = game.state.model_dump(mode="json")
    card = game.state.players[0].hand[0]
    payload["hand_info"] = {
        str(card.uid): {"cost": 0, "stats": "联机运行时唯一标记", "keywords": [],
                        "enhance": 0, "quest": None, "playable": True, "usage": []},
    }
    battle.set_state(payload, log=[], timeline=[])
    seen = {}

    def capture_exec(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    battle.show_card_detail(battle.game.state.players[0].hand[0])
    assert not hasattr(seen["dialog"], "runtime_label")
    battle.close()


def test_online_missing_hand_info_never_falls_back_to_local_calculation(
        qapp, db, make_game, monkeypatch):
    game = make_game(mulligan=True)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.timeline_timer.setInterval(0)
    battle.me = 0
    battle.set_state(game.state.model_dump(mode="json"), log=[], timeline=[])
    assert battle.hand_info() == {}
    seen = {}

    def capture_exec(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    battle.show_card_detail(battle.game.state.players[0].hand[0])
    assert not hasattr(seen["dialog"], "runtime_label")
    battle.close()


@pytest.fixture(autouse=True)
def isolated_cardart_home(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "home"))


def test_online_scene_card_art_uses_payload_render(qapp, db, make_game, monkeypatch):
    from client.gui import battle_scene

    game = make_game(mulligan=True)
    card = game.state.players[0].hand[0]
    render = {"power+": 4, "shield+": 2}
    runtime = {"cost": 1, "stats": "", "keywords": [], "render": render,
               "enhance": 0, "quest": None, "playable": True, "usage": []}
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = {str(card.uid): runtime}
    calls = []

    def capture_pixmap(cdef, database, *, display=None, level_color=None, status=None,
                       cache_context=None, height=None, **_kwargs):
        calls.append((cdef, display, level_color))
        return None

    monkeypatch.setattr(battle_scene, "card_pixmap", capture_pixmap)
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    battle.set_state(payload, log=[], timeline=[])
    assert (db.cards[card.id], render, "red") in calls
    battle.close()


def test_online_hand_art_keeps_payload_runtime_separate(
        qapp, db, make_game, tmp_path, monkeypatch):
    from client.gui import cardart
    from client.gui.widgets import CardWidget
    from tests.test_gui_builder import _cardart_config

    game = make_game(mulligan=True)
    card = game.state.players[0].hand[0]
    cdef = db.cards[card.id]
    library_dir = tmp_path / "library"
    _cardart_config(library_dir, cdef.id, cdef.version, "#336699")
    monkeypatch.setattr(cardart, "library_root", lambda: library_dir)
    cardart.clear_cardart_caches()
    battle = OnlineBattleView(db, send_command=lambda _cmd: None)
    battle.me = 0
    runtime = {"cost": 0, "stats": "联机卡图运行时唯一标记", "keywords": [],
               "enhance": 0, "quest": None, "playable": True, "usage": []}
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = {str(card.uid): runtime}
    try:
        battle.set_state(payload, log=[], timeline=[])
        item = battle.battle_scene.cards[("hand", card.uid)]
        assert item.pixmap is not None and not item.pixmap.isNull()
        assert item.cdef is cdef and item.payload.uid == card.uid
        assert battle.hand_info() == {card.uid: runtime}

        seen = {}

        def capture_exec(dialog):
            seen["dialog"] = dialog
            return QDialog.Rejected

        monkeypatch.setattr(QDialog, "exec", capture_exec)
        battle.show_card_detail(card)
        dialog = seen["dialog"]
        assert not hasattr(dialog, "runtime_label")
        assert not dialog.findChild(CardWidget).art_label.pixmap().isNull()
        assert cdef.text != runtime["stats"]
        dialog.close()
    finally:
        battle.close()
        cardart.clear_cardart_caches()


def test_online_connection_refreshes_name_from_settings(qapp, view, monkeypatch):
    configured = {"player_name": "设置玩家甲"}
    monkeypatch.setattr("client.gui.online.load_gui_settings",
                        lambda: configured, raising=False)
    view.opener = lambda _url: FakeWS()
    assert not hasattr(view, "name_edit")
    assert view.connect_server()
    assert view.player_name == "设置玩家甲"
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge), timeout=2)
    assert isinstance(view.bridge, FakeBridge)
    configured["player_name"] = "设置玩家乙"
    assert view.player_name == "设置玩家甲"  # 已连接后不被设置变更改写
    assert view.back_to_previous() is False
    assert view.connect_server()
    assert view.player_name == "设置玩家乙"
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge), timeout=2)
    assert isinstance(view.bridge, FakeBridge)


def test_online_hello_reports_cached_client_ip_without_route_probe(qapp, db, view, monkeypatch):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view._open_bridge(FakeWS())
    view.player_name = "当前房间身份"
    view._client_ip = "192.0.2.8"
    monkeypatch.setattr("client.gui.online.load_gui_settings",
                        lambda: {"own_cardback": "三途花境", "player_name": "新设置名"},
                        raising=False)
    monkeypatch.setattr("client.gui.online.net.public_ip",
                        lambda: pytest.fail("create/join 不得在主线程探测 IP"))

    assert view.create_room()
    created = view.bridge.sent[-1]
    assert created["name"] == "当前房间身份"
    assert created["client_ip"] == "192.0.2.8"
    assert created["cardback"] == "三途花境"

    view.room_edit.setText("ABC123")
    view.token_edit.clear()
    assert view.join_room()
    joined = view.bridge.sent[-1]
    assert joined["name"] == "当前房间身份"
    assert joined["client_ip"] == "192.0.2.8"
    assert joined["cardback"] == "三途花境"


def test_online_connection_caches_client_ip_in_background(qapp, db, view, monkeypatch):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    main_thread = threading.get_ident()
    calls = []

    def route_ip():
        calls.append(threading.get_ident())
        return "192.0.2.9"

    monkeypatch.setattr("client.gui.online.net.public_ip", route_ip)
    view.opener = lambda _url: FakeWS()
    assert view.connect_server()
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge), timeout=2)
    assert isinstance(view.bridge, FakeBridge)
    assert len(calls) == 1 and calls[0] != main_thread
    assert view.create_room()
    assert view.bridge.sent[-1]["client_ip"] == "192.0.2.9"


def test_online_state_applies_and_resets_opponent_cardback(qapp, db, view, make_game):
    game = make_game(mulligan=False)
    payload = game.state.model_dump(mode="json")
    payload["hand_info"] = cli.hand_cards_info(game, 0)
    view.me = view.battle.me = 0
    view.handle_message({"type": "state", "payload": payload,
                         "opponent_cardback": "三途花境"})
    assert view.battle.battle_scene.enemy_cardback == "三途花境"
    view.handle_message({"type": "state", "payload": payload})
    assert view.battle.battle_scene.enemy_cardback is None
    view.handle_message({"type": "state", "payload": payload,
                         "opponent_cardback": "三途花境"})
    view.handle_message({"type": "joined", "room_id": "NEW123",
                         "token": "新令牌", "seat": 0})
    assert view.battle.battle_scene.enemy_cardback is None
    view.handle_message({"type": "state", "payload": payload,
                         "opponent_cardback": "三途花境"})
    view.battle.reset_session()
    assert view.battle.battle_scene.enemy_cardback is None


def test_online_direct_join_refreshes_new_identity_but_reconnect_preserves_it(
        qapp, db, view, monkeypatch):
    configured = {"player_name": "设置新名", "own_cardback": "月明风清"}
    monkeypatch.setattr("client.gui.online.load_gui_settings",
                        lambda: configured, raising=False)
    main_thread = threading.get_ident()
    route_threads = []

    def route_ip():
        route_threads.append(threading.get_ident())
        return ""

    monkeypatch.setattr("client.gui.online.net.public_ip", route_ip)
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view.server_url = "ws://localhost:1037/ws"
    view.opener = lambda _url: FakeWS()
    view.room_edit.setText("ABC123")
    view.player_name = "旧页面名"
    assert view.join_room()
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge) and view.bridge.sent,
             timeout=2)
    assert view.bridge.sent[-1]["name"] == "设置新名"
    assert len(route_threads) == 1

    view.player_name = "已入座身份"
    view.room_id = "ABC123"
    view.token = "重连令牌"
    view.token_edit.setText(view.token)
    configured["player_name"] = "不应覆盖房间身份"
    view.bridge = None  # 手动重连：保留已入座身份，不刷新设置页玩家名
    assert view.join_room()
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge) and view.bridge.sent,
             timeout=2)
    assert view.bridge.sent[-1]["name"] == "已入座身份"
    assert len(route_threads) == 2
    assert all(thread != main_thread for thread in route_threads)


def test_repeated_join_during_connect_preserves_pending_and_auto_joins(
        qapp, db, view, monkeypatch):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    monkeypatch.setattr("client.gui.online.net.public_ip", lambda: "")
    view.server_url = "ws://localhost:1037/ws"
    view.room_edit.setText("ABC123")
    started, release = threading.Event(), threading.Event()
    sockets = []

    def open_socket(_url):
        started.set()
        release.wait(2)
        sockets.append(FakeWS())
        return sockets[-1]

    view.opener = open_socket
    assert view.join_room()
    assert started.wait(1)
    assert view._pending_join
    assert not view.join_room()  # 连接中重复点击：直接忽略
    release.set()
    assert view._pending_join  # 不得因重复点击清除首轮请求

    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge) and view.bridge.sent,
             timeout=2)
    assert isinstance(view.bridge, FakeBridge)
    assert [msg["type"] for msg in view.bridge.sent] == ["join"]
    assert not view._pending_join


def test_pending_join_cleared_by_navigation_and_explicit_new_connection(
        qapp, view, monkeypatch):
    view._pending_join = True
    view.stack.setCurrentWidget(view.lobby_page)
    assert view.back_to_previous() is False
    assert not view._pending_join

    view._pending_join = True
    view.leave_to_menu()
    assert not view._pending_join

    monkeypatch.setattr("client.gui.online.net.public_ip", lambda: "")
    view.opener = lambda _url: FakeWS()
    view._pending_join = True
    assert view.connect_server()
    assert not view._pending_join
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge), timeout=2)
    assert isinstance(view.bridge, FakeBridge)
    assert not view.bridge.sent  # 普通连接不得消费陈旧 join


def test_pending_join_cleared_by_failure_and_cancelled_connection(view, monkeypatch):
    warnings = []
    monkeypatch.setattr("client.gui.online.show_warning",
                        lambda *_args: warnings.append(_args))
    view._connecting = True
    view._pending_join = True
    view._connection_failed("ws://localhost:1037/ws", "失败")
    assert not view._pending_join and warnings

    ws = FakeWS()
    view._connecting = True
    view._pending_join = True
    view._expect_close = True
    view._connection_succeeded(ws, "ws://localhost:1037/ws")
    assert not view._pending_join
    assert ws.closed and view.bridge is None


def _sync_test_package(pack_id=201):
    import yaml
    from diy.sync import read_package_data

    sid = 100000 + pack_id * 100 + 1
    return read_package_data({
        "pack.yaml": yaml.safe_dump({"id": pack_id, "name": "联机同步测试"}),
        "shiki.yaml": yaml.safe_dump({
            "id": sid, "name": "同步测试",
            "versions": {"history": [{"date": 20261113, "power": 3, "health": 4}]},
        }),
    })


def test_online_diy_option_defaults_off_and_scopes_create_join(qapp, db, view):
    save_standard_deck(db, view.store_path)
    view.reload_decks()
    view._open_bridge(FakeWS())
    assert not view.diy_checkbox.isChecked()
    assert view.create_room()
    assert "diy" not in view.bridge.sent[-1]
    view.room_edit.setText("ABC123")
    view.token_edit.clear()
    assert view.join_room()
    assert "diy" not in view.bridge.sent[-1]

    view.diy_checkbox.setChecked(True)
    assert view.create_room()
    assert view.bridge.sent[-1]["diy"] is True
    assert view.join_room()
    assert view.bridge.sent[-1]["diy"] is True


def test_online_diy_sync_upload_download_and_done_on_gui_thread(qapp, view, monkeypatch):
    from diy import runtime as diy_runtime
    from diy import sync as diy_sync

    package = _sync_test_package()
    local = {}
    monkeypatch.setattr(diy_sync, "collect_packages", lambda _roots: dict(local))
    loaded = []
    monkeypatch.setattr(diy_runtime, "load_database",
                        lambda **kwargs: loaded.append(kwargs) or view.base_db)
    view._open_bridge(FakeWS())
    view.handle_message({"type": "joined", "room_id": "DIY001", "token": "令牌",
                         "seat": 0, "diy": True})
    view.handle_message({"type": "diy_sync_request"})
    assert view.bridge.sent[-1] == {"type": "diy_manifest", "packs": []}
    required = [{"pack_id": package["pack_id"],
                 "content_hash": package["content_hash"]}]
    view.handle_message({"type": "diy_sync_state", "required": required})
    assert not any(msg["type"] == "diy_sync_done" for msg in view.bridge.sent)
    view.handle_message({"type": "diy_package", "package": package})
    assert loaded[-1]["download_versions"] == {201: package["content_hash"]}
    assert view.bridge.sent[-1]["type"] == "diy_sync_done"
    assert view.active_downloads() == {(201, package["content_hash"])}

    local[201] = package
    view.handle_message({"type": "diy_sync_request"})
    assert view.bridge.sent[-1]["type"] == "diy_manifest"
    view.handle_message({"type": "diy_upload_request", "pack_id": 201,
                         "content_hash": package["content_hash"]})
    assert view.bridge.sent[-1] == {"type": "diy_pack", "package": package}
    assert "mechanisms.py" not in view.bridge.sent[-1]["package"]["files"]


def test_online_diy_sync_failure_returns_to_lobby_with_reason(qapp, view):
    view._open_bridge(FakeWS())
    view.handle_message({"type": "joined", "room_id": "DIY001", "token": "令牌",
                         "seat": 0, "diy": True})
    view.handle_message({"type": "diy_sync_failed", "reason": "包版本冲突"})
    assert view.bridge.sent[-1] == {"type": "leave"}
    view.handle_message({"type": "left"})
    assert view.room_id is None
    assert "包版本冲突" in view.lobby_error.text()
    assert view.active_downloads() == set()


def test_online_reconnect_uses_room_snapshot_hash_without_sync_done(
        qapp, view, monkeypatch):
    from diy import runtime as diy_runtime

    package = _sync_test_package()
    loaded = []
    monkeypatch.setattr(diy_runtime, "load_database",
                        lambda **kwargs: loaded.append(kwargs) or view.base_db)
    view._open_bridge(FakeWS())
    required = [{"pack_id": 201, "content_hash": package["content_hash"]}]
    view.handle_message({"type": "joined", "room_id": "DIY001", "token": "令牌",
                         "seat": 1, "diy": True, "diy_required": required,
                         "player_index": 1})
    view.handle_message({"type": "diy_package", "package": package})
    assert loaded[-1]["download_versions"] == {201: package["content_hash"]}
    assert not any(msg["type"] == "diy_sync_done" for msg in view.bridge.sent)
    assert view.active_downloads() == {(201, package["content_hash"])}


def test_connected_lobby_hides_room_controls_until_joined(qapp, view):
    view._open_bridge(FakeWS())
    view.stack.setCurrentWidget(view.lobby_page)
    view._render_lobby()
    assert view.deck_label.text() == "选择卡组"
    for widget in (view.room_label, view.self_label, view.peer_label, view.ready_label,
                   view.ready_button, view.leave_button, view.env_button):
        assert widget.isHidden()

    view.handle_message({"type": "joined", "room_id": "ABC123", "token": "令牌", "seat": 0})
    for widget in (view.room_label, view.self_label, view.peer_label, view.ready_label,
                   view.ready_button, view.leave_button):
        assert not widget.isHidden()
    view.handle_message({"type": "left"})
    for widget in (view.room_label, view.self_label, view.peer_label, view.ready_label,
                   view.ready_button, view.leave_button, view.env_button):
        assert widget.isHidden()


def test_main_window_online_back_disconnects_before_returning_to_menu(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    view = win.pages["online"]
    win.go("online")
    assert win.back_button.text() == "返回主菜单"
    view._open_bridge(FakeWS())
    view.stack.setCurrentWidget(view.lobby_page)
    win._sync_game_menu_button()
    assert win.back_button.text() == "退出服务器"

    bridge = view.bridge
    win.back_button.click()
    assert bridge.ws.closed
    assert view.bridge is None
    assert view.stack.currentWidget() is view.connect_page
    assert win.stack.currentWidget() is view
    assert win.back_button.text() == "返回主菜单"
    win.back_button.click()
    assert win.stack.currentIndex() == 0
    win.close()


def test_online_diy_toggle_reloads_matching_decks(qapp, db, tmp_path):
    sid = 110101
    diy_db = F.db_of(
        list(db.shikigami.values()) + [F.shiki(sid, faction="红莲")],
        list(db.cards.values()) + [F.card(sid * 100 + n, shikigami=sid)
                                   for n in range(1, 9)],
    )
    widget = OnlineView(diy_db, official_db=db, store_path=tmp_path / "decks.json",
                        bridge_factory=FakeBridge)
    team = F.TEAM[:3] + [sid]
    groups = deckcode.group_deck(diy_db, team, F.deck_of(*team))
    deckstore.save_decks(diy_db, [{"name": "DIY", "groups": groups, "env": None}],
                         widget.store_path)
    widget.reload_decks()
    assert widget.entries == []
    widget.diy_checkbox.setChecked(True)
    assert [entry["name"] for entry in widget.entries] == ["DIY"]
    assert widget.base_db is diy_db
    widget.diy_checkbox.setChecked(False)
    assert widget.entries == []
    assert widget.base_db is db
    widget.close()
    widget.deleteLater()


def test_online_free_rules_include_nonstandard_diy_deck(qapp, db, tmp_path):
    sid = 110101
    diy_db = F.db_of(
        list(db.shikigami.values()) + [F.shiki(sid, faction="红莲")],
        list(db.cards.values()) + [F.card(sid * 100 + n, shikigami=sid)
                                   for n in range(1, 9)],
    )
    widget = OnlineView(diy_db, official_db=db, store_path=tmp_path / "decks.json",
                        bridge_factory=FakeBridge)
    team = F.TEAM[:3] + [sid]
    groups = deckcode.group_deck(diy_db, team, F.deck_of(*team)[:-1])
    deckstore.save_decks(diy_db, [{"name": "自由DIY", "groups": groups, "env": None}],
                         widget.store_path)
    widget.diy_checkbox.setChecked(True)
    widget.rules_combo.setCurrentIndex(widget.rules_combo.findData("free"))
    assert [entry["name"] for entry in widget.entries] == ["自由DIY"]
    widget.close()
    widget.deleteLater()


def test_online_disconnect_auto_reconnects_with_public_ip_and_start_code(
        qapp, view, monkeypatch):
    monkeypatch.setattr("client.gui.online.net.public_ip", lambda: "8.8.8.8", raising=False)
    monkeypatch.setattr("client.gui.online.net.machine_id", lambda: "a" * 32, raising=False)
    view.server_url = "ws://localhost:1037/ws"
    view.opener = lambda _url: FakeWS()
    view._open_bridge(FakeWS())
    view.handle_message({"type": "joined", "room_id": "ABC123", "token": "旧令牌",
                         "seat": 0, "player_index": 0})
    view.handle_message({"type": "start", "player_index": 0, "opponent": "乙",
                         "you_first": True, "reconnect_code": "abcd1234"})
    view.on_disconnected("网络中断")
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge) and view.bridge.sent)
    msg = view.bridge.sent[-1]
    assert msg["type"] == "join" and msg["room_id"] == "ABC123"
    assert msg["reconnect_code"] == "abcd1234"
    assert msg["client_ip"] == "8.8.8.8"
    assert msg["machine_id"] == "a" * 32
    assert "token" not in msg


def test_online_lobby_disconnect_auto_reconnects_with_token_and_machine_id(
        qapp, view, monkeypatch):
    monkeypatch.setattr("client.gui.online.net.public_ip", lambda: "8.8.8.8", raising=False)
    monkeypatch.setattr("client.gui.online.net.machine_id", lambda: "a" * 32, raising=False)
    view.server_url = "ws://localhost:1037/ws"
    view.opener = lambda _url: FakeWS()
    view._open_bridge(FakeWS())
    view.handle_message({"type": "joined", "room_id": "ABC123", "token": "旧令牌", "seat": 0})
    view.on_disconnected("网络中断")
    wait_for(qapp, lambda: isinstance(view.bridge, FakeBridge) and view.bridge.sent)
    msg = view.bridge.sent[-1]
    assert msg["type"] == "join" and msg["token"] == "旧令牌"
    assert msg["client_ip"] == "8.8.8.8" and msg["machine_id"] == "a" * 32
    assert "reconnect_code" not in msg
    assert view.server_edit.text() == "localhost:1037"
