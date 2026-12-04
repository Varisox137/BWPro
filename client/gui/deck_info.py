"""热坐与联机共用的牌库详情弹窗。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFrame, QHBoxLayout, QLabel,
    QVBoxLayout, QWidget,
)

from client.gui.cardart import card_pixmap
from client.gui.panning import PanScrollArea
from client.gui.ui_assets import cardback_pixmap, ui_pixmap
from client.gui.widgets import polish_dialog_buttons
from client.presentation import card_status_entries


class _DeckGroupWidget(QFrame):
    clicked = Signal()

    def __init__(self, group: dict, db, cardback_side: str, cardback_name, parent=None):
        super().__init__(parent)
        self.group = group
        self.cdef = None
        self.status_entries = []
        card = None
        if group["kind"] == "card":
            card = group["card"]
            card_id = card["id"] if isinstance(card, dict) else card.id
            self.cdef = db.cards[card_id]
            self.status_entries = (card.get("status_entries") if isinstance(card, dict)
                                   else None) or card_status_entries(card, db)
            pixmap = card_pixmap(self.cdef, db, height=330)
            position = str(group["position"])
            fallback = self.cdef.name
        else:
            first, last = group["first"], group["last"]
            pixmap = cardback_pixmap(cardback_side, name=cardback_name)
            position = str(first) if first == last else f"{first}-{last}"
            fallback = "未知卡牌"
        self.position_text = position
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.art_label = QLabel()
        self.art_label.setAlignment(Qt.AlignCenter)
        self.art_label.setFixedSize(180, 330)
        if pixmap is not None and not pixmap.isNull():
            self.art_label.setPixmap(pixmap.scaled(
                self.art_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.art_label.setText(fallback)
            self.art_label.setWordWrap(True)
        layout.addWidget(self.art_label)
        self.badge_label = None
        names = list(dict.fromkeys(entry["name"] for entry in self.status_entries))
        if names:
            asset = names[0] if len(names) == 1 else "多状态"
            badge = ui_pixmap(f"badges/{asset}.png").scaled(
                28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.badge_label = QLabel(self.art_label)
            self.badge_label.setPixmap(badge)
            self.badge_label.setFixedSize(28, 28)
            self.badge_label.move(4, 4)
            self.badge_label.setStyleSheet("background: transparent;")
            self.badge_label.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.badge_label.show()
        if self.cdef is not None:
            self.art_label.installEventFilter(self)
            self.art_label.setCursor(Qt.PointingHandCursor)
        self.position_label = QLabel(position)
        self.position_label.setAlignment(Qt.AlignCenter)
        self.position_label.setObjectName("deckPosition")
        layout.addWidget(self.position_label)

    def eventFilter(self, watched, event) -> bool:
        if (watched is self.art_label and self.cdef is not None
                and event.type() == QEvent.Type.MouseButtonRelease
                and event.button() == Qt.LeftButton):
            self.clicked.emit()
            return True
        return super().eventFilter(watched, event)


class DeckInfoDialog(QDialog):
    """已知卡显示卡面与序号，连续未知牌显示一张卡背与序号区间。"""

    detail_requested = Signal(object)

    def __init__(self, groups, invocation_counts, *, db, player_name="",
                 cardback_side="own", cardback_name=None, parent=None):
        super().__init__(parent)
        self.groups = list(groups)
        self.group_widgets = []
        self.known_cards = []
        self.back_ranges = []
        self.invocation_labels = []
        self.setWindowTitle(f"{player_name}的牌库详情" if player_name else "牌库详情")
        layout = QVBoxLayout(self)
        self.title_label = QLabel(f"正在查看{player_name}的牌库" if player_name
                                  else "正在查看牌库")
        self.title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title_label)
        self.scroll_area = PanScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        row = QHBoxLayout(content)
        row.setContentsMargins(12, 4, 12, 8)
        row.addStretch(1)
        for group in self.groups:
            item = _DeckGroupWidget(group, db, cardback_side, cardback_name)
            item.clicked.connect(lambda item=item: self.detail_requested.emit({
                "cdef": item.cdef, "status_entries": item.status_entries}))
            self.group_widgets.append(item)
            if item.cdef is not None:
                self.known_cards.append(item)
            else:
                self.back_ranges.append((group["first"], group["last"]))
            row.addWidget(item)
        row.addStretch(1)
        self.scroll_area.setWidget(content)
        layout.addWidget(self.scroll_area, 1)

        footer = QHBoxLayout()
        invocation_column = QVBoxLayout()
        for name, count in sorted(invocation_counts.items()):
            label = QLabel(f"{name} × {count}")
            label.setObjectName("deckInvocation")
            self.invocation_labels.append(label)
            invocation_column.addWidget(label)
        footer.addLayout(invocation_column)
        footer.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        polish_dialog_buttons(buttons)
        buttons.button(QDialogButtonBox.Close).setText("确认")
        buttons.rejected.connect(self.reject)
        footer.addWidget(buttons, alignment=Qt.AlignBottom | Qt.AlignRight)
        layout.addLayout(footer)
        self.position_texts = [item.position_text for item in self.group_widgets]
        visible = max(1, min(len(self.group_widgets), 5))
        self.resize(max(430, 36 + visible * 190), 460)
