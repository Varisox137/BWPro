"""占卜及关联选择在热坐/联机共用视图层的指令 schema。"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from client.gui.battle import HotseatView
from client.gui.card_options import resolve_card_option
from core.model import GameConfig
from tests import factories
from tests.test_divination import DIVINE_CARD, _divine_card


class _View:
    def __init__(self, game):
        self.game = game
        self.commands = []

    def apply_command(self, command):
        self.commands.append(command)
        return True


def test_divine_answer_sends_zone_and_uses_pending_preview(db, make_game):
    _divine_card(db, count=1, side="enemy")
    game = make_game()
    game.state.players[0].orb = 3
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    pending = game.state.pending_choice
    view = _View(game)

    assert HotseatView.answer_pending(view, (pending["options"][0], "bottom"))
    assert view.commands == [{"op": "choose", "player": 0,
                              "uid": pending["options"][0], "zone": "bottom"}]

    inspected = next(card for card in game.state.players[1].deck
                     if card.uid == pending["options"][0])
    inspected.invocations.append({"name": "梦魇"})
    option = resolve_card_option(game, 0, pending, pending["options"][0],
                                 pending["previews"][0])
    assert option.cdef.id == pending["previews"][0]["card_id"]
    assert option.instance is None
    assert option.art_options["status"] == "nightmare"


@pytest.fixture
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def hotseat(qapp, db, tmp_path):
    widget = HotseatView(db, store_path=tmp_path / "decks.json")
    widget.timeline_timer.stop()
    yield widget
    widget.close()
    widget.deleteLater()
    qapp.processEvents()


def test_hotseat_divine_dialog_confirm_preserves_order_and_allows_actions(qapp, hotseat):
    db = hotseat.db
    _divine_card(db, count=2, side="self")
    players = [("玩家A", list(factories.TEAM), factories.deck_of(*factories.TEAM)),
               ("玩家B", list(factories.TEAM), factories.deck_of(*factories.TEAM))]
    hotseat.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                       config=GameConfig(auto_skip_upgrade=True))
    game = hotseat.game
    p = game.state.players[0]
    p.orb = 3
    original = list(p.deck)
    first, second = original[:2]
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    hotseat.refresh()
    scene = hotseat.battle_scene
    while scene._visual_queue or scene._visual_animations:
        if scene._opening_stage is not None and not scene._visual_animations:
            # 开局阵容/自动升级不由 QPropertyAnimation 驱动，必须显式推进，
            # 否则 upgrade 永远堵在视觉队列首部。
            scene._opening_frame = scene._opening_frames
            scene._advance_opening()
            qapp.processEvents()
            continue
        for animation in list(scene._visual_animations):
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
    dialog = hotseat.choice_dialog

    assert dialog is not None
    card = dialog.top_cards[0]
    dialog.begin_drag(card)
    dialog.update_drag(card, dialog.bottom_center_global())
    dialog.finish_drag(card, dialog.bottom_center_global())
    assert p.deck == original
    assert game.state.pending_choice["placements"] == dialog.placements()
    dialog.done_button.click()
    qapp.processEvents()

    assert game.state.pending_choice is None
    assert p.deck[0] is second
    assert p.deck[-1] is first
    assert hotseat.apply_command({"op": "end_turn", "player": 0})
    assert game.state.active == 1


def test_hotseat_divine_minimize_restores_same_arrangement(qapp, hotseat):
    """占卜最小化不确认；恢复后保留上下区排列并继续完成。"""
    _divine_card(hotseat.db, count=2, side="self")
    players = [("玩家A", list(factories.TEAM), factories.deck_of(*factories.TEAM)),
               ("玩家B", list(factories.TEAM), factories.deck_of(*factories.TEAM))]
    hotseat.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                       config=GameConfig(auto_skip_upgrade=True))
    game = hotseat.game
    game.current.orb = 3
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    hotseat.refresh()
    scene = hotseat.battle_scene
    while scene._visual_queue or scene._visual_animations:
        if scene._opening_stage is not None and not scene._visual_animations:
            # 开局阵容/自动升级不由 QPropertyAnimation 驱动，必须显式推进，
            # 否则 upgrade 永远堵在视觉队列首部。
            scene._opening_frame = scene._opening_frames
            scene._advance_opening()
            qapp.processEvents()
            continue
        for animation in list(scene._visual_animations):
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
    dialog = hotseat.choice_dialog
    moved = dialog.top_cards[0]
    dialog.begin_drag(moved)
    dialog.update_drag(moved, dialog.bottom_center_global())
    dialog.finish_drag(moved, dialog.bottom_center_global())
    before = dialog.placements()

    dialog.showMinimized()
    qapp.processEvents()
    assert dialog.isHidden()
    assert hotseat.choice_dialog is dialog
    assert hotseat.return_dialog_button.isVisible()
    assert game.state.pending_choice is not None
    assert not hotseat.end_turn()

    hotseat.return_dialog_button.click()
    assert hotseat.choice_dialog is dialog
    assert not dialog.isHidden()
    assert dialog.placements() == before
    assert dialog.bottom_cards == [moved]

    mirrors = []
    dialog.order_changed.connect(mirrors.append)
    dragging = dialog.top_cards[0]
    dialog.begin_drag(dragging)
    dialog.showMinimized()
    qapp.processEvents()
    assert dialog.placements() == before
    assert dialog.top_cards[0] is dragging
    assert dialog._drag_card is None
    assert dialog._drag_origin is None
    assert dialog.insertion_line.isHidden()
    assert mirrors == []
    hotseat.return_dialog_button.click()

    dialog.done_button.click()
    qapp.processEvents()
    assert game.state.pending_choice is None
    assert hotseat.choice_dialog is None
    assert not hotseat.return_dialog_button.isVisible()


def test_hotseat_divine_confirm_closes_during_handoff_animation(qapp, hotseat):
    """热坐交接等待中完成占卜：即使后续动画未播完，也必须关闭已禁用的旧弹窗。"""
    from db.schema import Step

    db = hotseat.db
    _divine_card(db, count=2, side="self")
    db.cards[DIVINE_CARD].effects.steps.append(Step(op="draw", count=1))
    players = [("玩家A", list(factories.TEAM), factories.deck_of(*factories.TEAM)),
               ("玩家B", list(factories.TEAM), factories.deck_of(*factories.TEAM))]
    hotseat.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                       config=GameConfig(auto_skip_upgrade=True))
    game = hotseat.game
    game.state.players[0].orb = 3
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    hotseat.refresh()
    scene = hotseat.battle_scene
    while scene._visual_queue or scene._visual_animations:
        if scene._opening_stage is not None and not scene._visual_animations:
            # 开局阵容/自动升级不由 QPropertyAnimation 驱动，必须显式推进，
            # 否则 upgrade 永远堵在视觉队列首部。
            scene._opening_frame = scene._opening_frames
            scene._advance_opening()
            qapp.processEvents()
            continue
        for animation in list(scene._visual_animations):
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
    dialog = hotseat.choice_dialog
    assert dialog is not None
    assert not hotseat.battle_scene.visual_busy
    hotseat._handoff_waiting = True

    dialog.done_button.click()
    qapp.processEvents()

    assert game.state.pending_choice is None
    assert hotseat.choice_dialog is None


def test_online_divine_mirrors_without_blocking_then_confirms_once(qapp, db, make_game):
    from client.gui.online import OnlineBattleView

    _divine_card(db, count=2)
    game = make_game()
    game.state.players[0].orb = 3
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    payload = game.state.model_dump(mode="json")
    sent = []
    view = OnlineBattleView(db, send_command=sent.append)
    try:
        view.me = 0
        view.set_state(payload, log=[], timeline=[])
        dialog = view.choice_dialog
        card = dialog.top_cards[0]
        dialog.begin_drag(card)
        dialog.update_drag(card, dialog.bottom_center_global())
        dialog.finish_drag(card, dialog.bottom_center_global())
        assert sent[-1]["confirm"] is False
        assert sent[-1]["placements"] == dialog.placements()
        assert not view._awaiting_state
        dialog.done_button.click()
        dialog.done_button.click()
        assert [command.get("confirm") for command in sent] == [False, True]
        assert sent[-1]["placements"] == dialog.placements()
        assert view._awaiting_state
    finally:
        view.close()
        view.deleteLater()


def _divine_options(db, count):
    from client.gui.card_options import CardOption

    return [CardOption(1000 + index, db.cards[10010101])
            for index in range(count)]


def test_divine_dialog_drag_and_bottom_submission_order(qapp, db):
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QLabel, QWidget
    from client.gui.divination import DivineDialog

    dialog = DivineDialog(_divine_options(db, 4), db, player_name="玩家A")
    try:
        dialog.show()
        qapp.processEvents()
        assert [card.option.answer for card in dialog.top_cards] == [1000, 1001, 1002, 1003]
        assert not dialog.bottom_cards
        assert dialog.top_row.viewport().width() == dialog.bottom_row.viewport().width()
        bottom_label = next(label for label in dialog.findChildren(QLabel)
                            if label.text().startswith("牌库底"))
        assert bottom_label.y() > dialog.bottom_row.y()
        assert len({card.y() for card in dialog.top_cards}) == 1
        assert len({card.x() for card in dialog.top_cards}) == len(dialog.top_cards)
        assert all(card.art_label.pixmap().height() == 256 for card in dialog.top_cards)
        assert dialog.top_row.viewport().height() >= dialog.top_cards[0].height() + 20

        card = dialog.top_cards[0]
        dialog.begin_drag(card)
        assert QWidget.mouseGrabber() is card
        assert [item.option.answer for item in dialog.top_cards] == [1001, 1002, 1003]
        dialog.update_drag(card, dialog.bottom_center_global())
        assert dialog.insertion_line.isVisible()
        dialog.finish_drag(card, dialog.bottom_center_global())
        assert [item.option.answer for item in dialog.bottom_cards] == [1000]

        card = dialog.top_cards[0]
        anchor = dialog.bottom_cards[-1]
        append = anchor.mapToGlobal(anchor.rect().bottomRight())
        dialog.begin_drag(card)
        dialog.update_drag(card, append)
        dialog.finish_drag(card, append)
        assert [item.option.answer for item in dialog.top_cards] == [1002, 1003]
        assert [item.option.answer for item in dialog.bottom_cards] == [1000, 1001]
        assert dialog.placements() == [
            {"uid": 1002, "zone": "top"}, {"uid": 1003, "zone": "top"},
            {"uid": 1001, "zone": "bottom"}, {"uid": 1000, "zone": "bottom"},
        ]

        before = dialog.placements()
        card = dialog.top_cards[0]
        outside = dialog.mapToGlobal(QPoint(-100, -100))
        dialog.begin_drag(card)
        dialog.update_drag(card, outside)
        dialog.finish_drag(card, outside)
        assert dialog.placements() == before

        confirmed = []
        dialog.confirmed.connect(confirmed.append)
        dialog.done_button.click()
        assert confirmed == [dialog.placements()]
        assert not dialog.isEnabled()
    finally:
        dialog.close()
        dialog.deleteLater()


def test_divine_dialog_empty_zone_line_center_and_bottom_card_redrag(qapp, db):
    from client.gui.divination import DivineDialog

    dialog = DivineDialog(_divine_options(db, 2), db, player_name="玩家A")
    try:
        dialog.show()
        qapp.processEvents()
        card = dialog.top_cards[0]
        dialog.begin_drag(card)
        dialog.update_drag(card, dialog.bottom_center_global())
        line_center = dialog.insertion_line.mapToGlobal(
            dialog.insertion_line.rect().center()).x()
        row_center = dialog.bottom_row.viewport().mapToGlobal(
            dialog.bottom_row.viewport().rect().center()).x()
        assert line_center == row_center
        dialog.finish_drag(card, dialog.bottom_center_global())

        moved = dialog.bottom_cards[0]
        target = dialog.top_row.viewport().mapToGlobal(
            dialog.top_row.viewport().rect().center())
        dialog.begin_drag(moved)
        dialog.update_drag(moved, target)
        dialog.finish_drag(moved, target)
        assert not dialog.bottom_cards
        assert [item.option.answer for item in dialog.top_cards] == [1000, 1001]
    finally:
        dialog.close()
        dialog.deleteLater()


def test_divine_dialog_bottom_card_mouse_redrag(qapp, db):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from client.gui.divination import DivineDialog

    dialog = DivineDialog(_divine_options(db, 2), db, player_name="玩家A")
    try:
        dialog.show()
        qapp.processEvents()
        card = dialog.top_cards[0]
        dialog.begin_drag(card)
        dialog.update_drag(card, dialog.bottom_center_global())
        dialog.finish_drag(card, dialog.bottom_center_global())
        moved = dialog.bottom_cards[0]
        before = moved.mapToGlobal(moved.rect().topLeft())

        QTest.mousePress(moved, Qt.LeftButton)
        assert dialog._drag_card is moved
        assert moved.mapToGlobal(moved.rect().topLeft()) == before
        target = dialog.top_row.viewport().mapToGlobal(
            dialog.top_row.viewport().rect().center())
        dialog.update_drag(moved, target)
        QTest.mouseRelease(moved, Qt.LeftButton)
        assert not dialog.bottom_cards
        assert [item.option.answer for item in dialog.top_cards] == [1000, 1001]
    finally:
        dialog.close()
        dialog.deleteLater()


@pytest.mark.parametrize("close_method", ["reject", "close"])
def test_divine_dialog_cancel_during_drag_releases_mouse(qapp, db, close_method):
    from PySide6.QtWidgets import QWidget
    from client.gui.divination import DivineDialog

    dialog = DivineDialog(_divine_options(db, 2), db, player_name="玩家A")
    card = dialog.top_cards[0]
    try:
        dialog.show()
        qapp.processEvents()
        dialog.begin_drag(card)
        assert QWidget.mouseGrabber() is card
        getattr(dialog, close_method)()
        qapp.processEvents()
        assert QWidget.mouseGrabber() is None
    finally:
        if QWidget.mouseGrabber() is card:
            card.releaseMouse()
        dialog.close()
        dialog.deleteLater()


def test_pan_scroll_area_uses_blank_drag_instead_of_horizontal_bar(qapp):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtWidgets import QFrame, QWidget
    from client.gui.panning import PanScrollArea

    area = PanScrollArea()
    content = QWidget()
    content.setFixedSize(1000, 250)
    area.setWidget(content)
    area.resize(500, 300)
    area.show()
    qapp.processEvents()
    try:
        assert area.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
        assert area.frameShape() == QFrame.NoFrame
        assert "border-radius: 8px" in area.styleSheet()
        assert "QWidget#panScrollContent" in content.styleSheet()
        assert "background: transparent" in content.styleSheet()
        assert area.horizontalScrollBar().maximum() > 0
        area.begin_pan(QPoint(400, 100))
        area.update_pan(QPoint(200, 100))
        assert area.horizontalScrollBar().value() == 200
        area.end_pan()
        area.update_pan(QPoint(100, 100))
        assert area.horizontalScrollBar().value() == 200
    finally:
        area.close()
        area.deleteLater()


def test_pan_scroll_area_transparent_art_and_padding_are_draggable(qapp):
    """卡图透明像素及上下留白都属于平移热区，只有非透明卡面保留原交互。"""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QColor, QPainter, QPixmap
    from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget
    from client.gui.panning import PanScrollArea

    area = PanScrollArea()
    content = QWidget()
    layout = QHBoxLayout(content)
    layout.setContentsMargins(20, 20, 20, 20)
    art = QLabel()
    art.setObjectName("cardArt")
    art.setAlignment(Qt.AlignCenter)
    art.setFixedSize(100, 100)
    pixmap = QPixmap(100, 100)
    pixmap.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pixmap)
    painter.fillRect(50, 0, 50, 100, QColor(20, 40, 60, 255))
    painter.setCompositionMode(QPainter.CompositionMode_Clear)
    painter.fillRect(60, 40, 10, 10, Qt.transparent)
    painter.end()
    art.setPixmap(pixmap)
    layout.addWidget(art)
    area.setWidget(content)
    area.resize(300, 200)
    area.show()
    qapp.processEvents()
    try:
        transparent = art.mapToGlobal(QPoint(10, 50))
        opaque = art.mapToGlobal(QPoint(90, 50))
        inner_transparent = art.mapToGlobal(QPoint(65, 45))
        padding = art.mapToGlobal(QPoint(50, -10))
        assert area._blank_at(transparent)
        assert not area._blank_at(opaque)
        assert not area._blank_at(inner_transparent)
        assert area._blank_at(padding)
    finally:
        area.close()
        area.deleteLater()
