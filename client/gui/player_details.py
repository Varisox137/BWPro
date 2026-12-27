"""牌手幻境队列与牌手级能力详情。"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QVBoxLayout, QWidget,
)

from client.gui.details import player_ability_mechanisms
from client.gui.mechanisms import mechanism_panel
from client.gui.panning import PanScrollArea
from client.gui.widgets import (
    DETAIL_COLUMN_SPACING, CardDetailDialog, CardWidget, polish_dialog_buttons,
)


class PlayerDetailDialog(QDialog):
    """以整体空白拖动平移展示有序幻境及全部可见牌手能力。"""

    def __init__(self, game, player: int, viewer: int, parent=None):
        super().__init__(parent)
        state = game.state.players[player]
        self.setWindowTitle(state.name)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        self.scroll_area = PanScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        self.content_layout = QHBoxLayout(content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(DETAIL_COLUMN_SPACING)
        self.field_widgets = []
        art_width = 396

        def append_card(cdef, display, appearance_source):
            nonlocal art_width
            widget = CardWidget(
                cdef, db=game.db, display=display, art_height=512,
                art_options={"appearance_source": appearance_source})
            widget.count_label.hide()
            art_width = widget.art_width or art_width
            widget.setFixedWidth(art_width + 24)
            widget.setMinimumHeight(560)
            widget.detail_clicked.connect(
                lambda selected, source=appearance_source: CardDetailDialog(
                    selected, game.db, self,
                    art_options={"appearance_source": source}, show_versions=False).exec())
            self.content_layout.addWidget(widget)
            self.field_widgets.append(widget)

        for field in state.fields:
            append_card(
                game.db.cards[field.card.id], {"durability": field.intensity},
                field.card.appearance_source or field.card.origin_id)
        for ability in sorted(state.ability_displays, key=lambda entry: entry["seq"]):
            origin = ability.get("origin")
            if origin is not None:
                append_card(game.db.cards[origin], None, origin)

        self.ability_mechanisms = player_ability_mechanisms(
            state, player, viewer, include_permanent=False)
        self.ability_panel, self.ability_labels = mechanism_panel(
            self.ability_mechanisms, self, chars_per_line=12, font_scale=1.0,
            max_height=512, width=art_width + 24)
        if self.ability_panel is not None:
            self.content_layout.addWidget(self.ability_panel)
        self.content_layout.addStretch(1)
        self.scroll_area.setWidget(content)
        layout.addWidget(self.scroll_area, 1)
        field_columns = min(len(self.field_widgets), 3)
        columns = field_columns + (1 if self.ability_panel is not None else 0)
        default_width = (columns * (art_width + 24)
                         + max(0, columns - 1) * self.content_layout.spacing() + 48)
        self.resize(default_width, 700)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        polish_dialog_buttons(buttons)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons, alignment=Qt.AlignRight)
