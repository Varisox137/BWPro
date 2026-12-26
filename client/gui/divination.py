"""占卜双区拖拽弹窗：上方牌顶向下，下方牌底向上。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt, Signal
from PySide6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from client.gui.panning import PanScrollArea
from client.gui.widgets import CardWidget, SuspendableDialog

_CARD_WIDTH = 180
_CARD_HEIGHT = 278  # 卡图高 256，加 CardWidget 上下边距
_CARD_SPACING = 6
_VISIBLE_CARDS = 5


class _DivineCard(CardWidget):
    def __init__(self, option, db, dialog: "DivineDialog", art_context=None):
        super().__init__(option.cdef, editable=False, db=db, art_context=art_context,
                         art_options=option.art_options)
        self.option = option
        self._dialog = dialog
        self.count_label.hide()
        self.setMinimumSize(0, 0)
        self.setFixedSize(_CARD_WIDTH, _CARD_HEIGHT)
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("background: transparent; border: none;")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dialog.begin_drag(self)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if event.buttons() & Qt.LeftButton:
            self._dialog.update_drag(self, event.globalPosition().toPoint())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        pos = event.globalPosition().toPoint()
        if event.button() == Qt.LeftButton:
            self._dialog.finish_drag(self, pos)
            event.accept()
            return
        if event.button() == Qt.RightButton:
            self._dialog.detail_clicked.emit(self.option)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class DivineDialog(SuspendableDialog):
    """只维护临时排列；落位镜像与最终确认使用不同信号。"""

    order_changed = Signal(list)
    confirmed = Signal(list)
    detail_clicked = Signal(object)

    def __init__(self, options, db, player_name="", parent=None, art_context=None):
        super().__init__(parent)
        self.setWindowTitle("占卜")
        self.top_cards: list[_DivineCard] = []
        self.bottom_cards: list[_DivineCard] = []
        self._drag_card = None
        self._drag_origin = None
        self._drag_zone = None
        self._drag_index = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 12)
        layout.setSpacing(6)
        title = QLabel(f"{player_name}：占卜 {len(options)} 张牌" if player_name
                       else f"占卜 {len(options)} 张牌")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self.top_row, self._top_content, self._top_layout = self._make_row()
        self.bottom_row, self._bottom_content, self._bottom_layout = self._make_row()
        layout.addWidget(QLabel("牌库顶（从左到右：从顶向下）"), alignment=Qt.AlignCenter)
        layout.addWidget(self.top_row)
        self.divider = QFrame()
        self.divider.setFrameShape(QFrame.HLine)
        self.divider.setFrameShadow(QFrame.Plain)
        layout.addWidget(self.divider)
        layout.addWidget(self.bottom_row)
        layout.addWidget(QLabel("牌库底（从左到右：从底向上）"), alignment=Qt.AlignCenter)

        self.insertion_line = QFrame(self)
        self.insertion_line.setFixedSize(3, _CARD_HEIGHT)
        self.insertion_line.setStyleSheet("background: #d8ad45; border: none;")
        self.insertion_line.hide()
        self.done_button = QPushButton("完成占卜")
        self.done_button.setObjectName("dialogButton")
        self.done_button.setFixedSize(96, 30)
        self.done_button.clicked.connect(self._confirm)
        layout.addWidget(self.done_button, alignment=Qt.AlignRight)

        for option in options:
            card = _DivineCard(option, db, self, art_context=art_context)
            self.top_cards.append(card)
            self._top_layout.addWidget(card)
        self.resize(self.sizeHint())

    def _make_row(self):
        row = PanScrollArea(self)
        row.card_press_handler = self._card_at_press
        row.setWidgetResizable(True)
        row.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget(self)
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(4, 4, 4, 4)
        content_layout.setSpacing(_CARD_SPACING)
        row.setWidget(content)
        width = (_VISIBLE_CARDS * _CARD_WIDTH
                 + (_VISIBLE_CARDS - 1) * _CARD_SPACING + 8)
        row.setFixedSize(width, _CARD_HEIGHT + 28)  # 20px 上下拖动留白 + 边框
        return row, content, content_layout

    def _cards(self, zone: str) -> list[_DivineCard]:
        return self.top_cards if zone == "top" else self.bottom_cards

    def _card_at_press(self, watched, global_pos: QPoint) -> bool:
        current = watched
        while current is not None and current is not self:
            if isinstance(current, _DivineCard):
                self.begin_drag(current)
                return True
            current = current.parentWidget()
        return False

    def _content(self, zone: str):
        return self._top_content if zone == "top" else self._bottom_content

    def _row_layout(self, zone: str):
        return self._top_layout if zone == "top" else self._bottom_layout

    def placements(self) -> list[dict]:
        top = [{"uid": card.option.answer, "zone": "top"} for card in self.top_cards]
        bottom = [{"uid": card.option.answer, "zone": "bottom"}
                  for card in reversed(self.bottom_cards)]
        return top + bottom

    def bottom_center_global(self) -> QPoint:
        return self.bottom_row.viewport().mapToGlobal(
            self.bottom_row.viewport().rect().center())

    def begin_drag(self, card: _DivineCard) -> None:
        if self._drag_card is not None or not self.isEnabled():
            return
        zone = "top" if card in self.top_cards else "bottom"
        cards = self._cards(zone)
        if card not in cards:
            return
        index = cards.index(card)
        self._drag_origin = (zone, index)
        cards.remove(card)
        self._row_layout(zone).removeWidget(card)
        global_pos = card.mapToGlobal(card.rect().topLeft())
        card.setParent(self)
        card.move(self.mapFromGlobal(global_pos))  # 重挂载不改变屏幕位置，避免下半区跳到上半区
        card.show()
        card.raise_()
        card.grabMouse()  # setParent 会丢弃 press 时的抓取，显式接管后续移动/释放
        self._drag_card = card
        self._drag_zone = None
        self._drag_index = None

    def update_drag(self, card: _DivineCard, global_pos: QPoint) -> None:
        if card is not self._drag_card:
            return
        local = self.mapFromGlobal(global_pos)
        card.move(local.x() - card.width() // 2, local.y() - card.height() // 2)
        card.raise_()
        if not self.rect().contains(local):
            self._drag_zone = self._drag_index = None
            self.insertion_line.hide()
            return
        boundary = self.divider.mapToGlobal(self.divider.rect().center()).y()
        zone = "top" if global_pos.y() < boundary else "bottom"
        cards = self._cards(zone)
        index = len(cards)
        for candidate_index, candidate in enumerate(cards):
            center = candidate.mapToGlobal(candidate.rect().center())
            if global_pos.x() < center.x():
                index = candidate_index
                break
        self._drag_zone, self._drag_index = zone, index
        if cards:
            anchor = cards[index] if index < len(cards) else cards[-1]
            anchor_pos = anchor.mapToGlobal(anchor.rect().topLeft() if index < len(cards)
                                            else anchor.rect().topRight())
            line_x = anchor_pos.x() + (-_CARD_SPACING // 2 if index < len(cards)
                                       else _CARD_SPACING // 2)
        else:
            row = self.top_row if zone == "top" else self.bottom_row
            line_x = (row.viewport().mapToGlobal(row.viewport().rect().center()).x()
                      - self.insertion_line.width() // 2)
        row = self.top_row if zone == "top" else self.bottom_row
        row_top = row.viewport().mapToGlobal(row.viewport().rect().topLeft()).y()
        self.insertion_line.move(self.mapFromGlobal(QPoint(line_x, row_top)).x(),
                                 self.mapFromGlobal(QPoint(line_x, row_top)).y() + 4)
        self.insertion_line.show()
        self.insertion_line.raise_()
        card.raise_()

    def finish_drag(self, card: _DivineCard, global_pos: QPoint) -> None:
        if card is not self._drag_card:
            return
        inside = self.rect().contains(self.mapFromGlobal(global_pos))
        if inside and self._drag_zone is not None:
            zone, index = self._drag_zone, self._drag_index
        else:
            zone, index = self._drag_origin
        cards = self._cards(zone)
        index = max(0, min(index, len(cards)))
        card.setParent(self._content(zone))
        self._row_layout(zone).insertWidget(index, card)
        cards.insert(index, card)
        card.show()
        if QWidget.mouseGrabber() is card:
            card.releaseMouse()
        self._drag_card = None
        self._drag_origin = None
        self._drag_zone = self._drag_index = None
        self.insertion_line.hide()
        self.order_changed.emit(self.placements())

    def cancel_drag(self) -> None:
        """异常关闭或 Esc 时回到拖拽前排列，不镜像一次未完成的落位。"""
        card = self._drag_card
        if card is None:
            return
        zone, index = self._drag_origin
        card.setParent(self._content(zone))
        self._row_layout(zone).insertWidget(index, card)
        self._cards(zone).insert(index, card)
        card.show()
        if QWidget.mouseGrabber() is card:
            card.releaseMouse()
        self._drag_card = None
        self._drag_origin = None
        self._drag_zone = self._drag_index = None
        self.insertion_line.hide()

    def changeEvent(self, event) -> None:
        if event.type() == QEvent.WindowStateChange and self.isMinimized():
            self.cancel_drag()
        super().changeEvent(event)

    def reject(self) -> None:
        self.cancel_drag()
        suspend = getattr(self.parent(), "suspend_choice_dialog", None)
        if callable(suspend):
            suspend(self)
        else:
            super().reject()

    def closeEvent(self, event) -> None:
        self.cancel_drag()
        event.ignore()

    def _confirm(self) -> None:
        if self._drag_card is not None:
            return
        self.setEnabled(False)
        self.confirmed.emit(self.placements())
