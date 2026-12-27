"""桌面 GUI 共用卡牌控件与详情弹窗。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFrame, QGraphicsOpacityEffect,
    QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from client import cardfmt
from client.gui.card_options import CardOption
from client.gui.cardart import card_pixmap
from client.gui.mechanisms import card_mechanisms, mechanism_panel
from client.gui.panning import PanScrollArea
from db.envs import env_label


class SuspendableDialog(QDialog):
    """对局必答弹窗：关闭动作禁用，最小化转交视图挂起而非进入任务栏。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlag(Qt.WindowCloseButtonHint, False)
        self.setWindowFlag(Qt.WindowMinimizeButtonHint, True)

    def closeEvent(self, event) -> None:
        event.ignore()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
            suspend = getattr(self.parent(), "suspend_choice_dialog", None)
            if callable(suspend):
                suspend(self)


_DIALOG_BUTTON_TEXT = {
    "Ok": "确定", "Cancel": "取消", "Close": "关闭", "Yes": "是", "No": "否",
    "Apply": "应用", "Open": "打开", "Save": "保存", "Discard": "不保存",
    "Reset": "重置", "Retry": "重试", "Ignore": "忽略", "Help": "帮助",
}


def polish_dialog_buttons(owner) -> None:
    """统一标准按钮中文与紧凑样式；也适用于输入框和 QMessageBox。"""
    targets = [owner] if isinstance(owner, (QDialogButtonBox, QMessageBox)) \
        else owner.findChildren(QDialogButtonBox)
    for target in targets:
        for name, text in _DIALOG_BUTTON_TEXT.items():
            enum_type = QDialogButtonBox if isinstance(target, QDialogButtonBox) else QMessageBox
            button = target.button(getattr(enum_type, name))
            if button is not None:
                button.setText(text)
        for button in target.buttons():
            button.setObjectName("dialogButton")
            button.setStyleSheet(
                "QPushButton { padding: 4px 12px; font-size: 14px; text-align: center; }")
            button.style().unpolish(button)
            button.style().polish(button)
            width = max(76, button.fontMetrics().horizontalAdvance(button.text()) + 26)
            button.setFixedSize(width, 30)


def show_message(parent, title: str, text: str, icon=QMessageBox.Information,
                 buttons=QMessageBox.Ok) -> int:
    """静态 QMessageBox 的中文按钮替代入口。"""
    box = QMessageBox(icon, title, text, buttons, parent)
    polish_dialog_buttons(box)
    return box.exec()


def show_warning(parent, title: str, text: str) -> int:
    return show_message(parent, title, text, QMessageBox.Warning)


def ask_confirmation(parent, title: str, text: str) -> int:
    return show_message(parent, title, text, QMessageBox.Question,
                        QMessageBox.Yes | QMessageBox.No)


def fill_card_row(layout, widgets: list["CardWidget"], page_size: int = 5) -> None:
    """按固定列数等宽排卡；不足页用空列保持相同列宽并左对齐。"""
    for widget in widgets:
        widget.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        layout.addWidget(widget, 1)
    for _ in range(page_size - len(widgets)):
        layout.addWidget(QWidget(), 1)


class CardWidget(QFrame):
    """静态卡面：有本地卡图时显示全卡，否则回退文字卡。"""

    clicked = Signal(object)
    detail_clicked = Signal(object)

    def __init__(self, cdef, copies: int = 0, editable: bool = False, parent=None, db=None,
                 display=None, level_color=None, art_context: dict | None = None,
                 art_height: int | None = None, frame_variant: str | None = None,
                 description_suffix: str | None = None, burst: int | None = None,
                 art_options: dict | None = None, art_fit: str = "both"):
        super().__init__(parent)
        self.cdef = cdef
        self.copies = copies
        self.setObjectName("card")
        self.setMinimumSize(0, 330)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 10)
        self.art_label = QLabel()
        self.art_label.setObjectName("cardArt")
        self.art_label.setAlignment(Qt.AlignCenter)
        self.art_label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.art_label.installEventFilter(self)
        layout.addWidget(self.art_label, 1)
        level = getattr(cdef, "level", None)
        self.level_label = QLabel(f"等级 {level}" if level is not None else " ")
        self.level_label.setObjectName("cardLevel")
        layout.addWidget(self.level_label)
        self.name_label = QLabel(cdef.name)
        self.name_label.setObjectName("cardName")
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setWordWrap(True)
        layout.addWidget(self.name_label)
        type_text = cardfmt.ctype_label(cdef)
        self.type_label = QLabel(type_text)
        self.type_label.setObjectName("cardMeta")
        self.type_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.type_label)
        stats = cardfmt.static_stats(cdef)
        self.stats_label = QLabel(stats or " ")
        self.stats_label.setObjectName("cardStats")
        self.stats_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.stats_label)
        suffix = (description_suffix if description_suffix is not None
                  else (art_options or {}).get("description_suffix"))
        override = (art_options or {}).get("description_override")
        base_text = override if override is not None else (cdef.text or "（无效果文本）")
        text = base_text + (suffix or "")
        self.text_label = QLabel(text)
        self.text_label.setObjectName("cardText")
        self.text_label.setWordWrap(True)
        self.text_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        layout.addWidget(self.text_label, 1)
        self._art_db = db
        self._art_height = art_height
        self._art_fit = art_fit
        self._art_options = dict(art_options or {})
        if display is not None:
            self._art_options["display"] = display
        if level_color is not None:
            self._art_options["level_color"] = level_color
        if burst is not None:
            self._art_options["burst"] = burst
        if description_suffix is not None:
            self._art_options["description_suffix"] = description_suffix
        if frame_variant is not None:
            self._art_options["frame_variant"] = frame_variant
        if art_context is not None:
            self._art_options["cache_context"] = art_context
        pixmap = self._request_art()
        if pixmap is not None and not pixmap.isNull():
            self._display_art = pixmap
            self.art_label.setPixmap(self._display_art)
            for label in (self.level_label, self.name_label, self.type_label,
                          self.stats_label, self.text_label):
                label.hide()
        else:
            self._display_art = None
            self.art_label.hide()
        footer = QHBoxLayout()
        self.count_label = QLabel(f"已选 {copies}/2")
        self.count_label.setObjectName("cardCount")
        self.count_label.setAlignment(Qt.AlignCenter)
        self.count_label.setFixedHeight(30)
        footer.addStretch(1)
        if editable:
            self.minus_button = QPushButton("−")
            self.plus_button = QPushButton("＋")
            for button in (self.minus_button, self.plus_button):
                button.setObjectName("cardStep")
                button.setFixedSize(32, 30)
            footer.addWidget(self.minus_button)
            footer.addStretch(1)
            footer.addWidget(self.count_label)
            footer.addStretch(1)
            footer.addWidget(self.plus_button)
        else:
            self.minus_button = self.plus_button = None
            footer.addWidget(self.count_label)
        footer.addStretch(1)
        layout.addLayout(footer)
        for child in self.findChildren(QLabel):
            child.setAttribute(Qt.WA_TransparentForMouseEvents)

    @property
    def art_width(self) -> int | None:
        return self._display_art.width() if self._display_art is not None else None

    @property
    def frame_axis_ratio(self) -> float:
        """卡框中线的水平位置；中部横向外沿可排除角标并跨过透明插画区。"""
        if self._display_art is None:
            return 0.5
        image = self._display_art.toImage()
        if image.isNull() or image.width() <= 0 or image.height() <= 0:
            return 0.5
        y = image.height() // 2
        runs = []
        start = None
        for x in range(image.width() + 1):
            opaque = x < image.width() and image.pixelColor(x, y).alpha() > 0
            if opaque and start is None:
                start = x
            elif not opaque and start is not None:
                runs.append((start, x))
                start = None
        if not runs:
            return 0.5
        left, right = runs[0][0], runs[-1][1]
        return (left + right) / (2 * image.width())

    def _request_art(self):
        if self._art_db is None:
            return None
        return card_pixmap(self.cdef, self._art_db, height=self._art_height,
                           **self._art_options)

    def _fit_art(self) -> None:
        source = self._display_art
        if source is None or self.art_label.width() <= 0 or self.art_label.height() <= 0:
            return
        if self._art_fit == "height":
            height = self.art_label.height()
            width = max(1, round(source.width() * height / source.height()))
            scaled = source.scaled(width, height, Qt.IgnoreAspectRatio,
                                   Qt.SmoothTransformation)
        else:
            scaled = source.scaled(
                self.art_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.art_label.setPixmap(scaled)

    def eventFilter(self, watched, event) -> bool:
        if watched is self.art_label and event.type() == QEvent.Resize:
            self._fit_art()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit_art()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.cdef)
        elif event.button() == Qt.RightButton:
            self.detail_clicked.emit(self.cdef)
        super().mouseReleaseEvent(event)


_NO_SELECTION = object()


def _wrap_button_text(button: QPushButton, text: str, width: int) -> str:
    """按实际字体宽度换行，避免长效果选项被 QPushButton 单边裁切。"""
    metrics = button.fontMetrics()
    lines = []
    for paragraph in text.split("\n"):
        current = ""
        for char in paragraph:
            candidate = current + char
            if current and metrics.horizontalAdvance(candidate) > width:
                lines.append(current)
                current = char
            else:
                current = candidate
        lines.append(current)
    return "\n".join(lines)


def _retain_size_when_hidden(widget: QWidget) -> None:
    policy = widget.sizePolicy()
    policy.setRetainSizeWhenHidden(True)
    widget.setSizePolicy(policy)


class CardChoiceView(PanScrollArea):
    """统一消费 CardOption；超宽内容用空白拖动平移。"""

    chosen = Signal(object)
    detail_clicked = Signal(object)

    def __init__(self, options, db=None, parent=None, *,
                 frame_variant: str | None = None, frame_variants: dict | None = None,
                 button_text: str = "选择", art_context: dict | None = None,
                 equal_height_art: bool = False):
        super().__init__(parent)
        self._syncing_height = False
        self.column_width = 194
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("choiceContent")
        row = QHBoxLayout(content)
        row.setContentsMargins(12, 4, 12, 8)
        self.options: list[CardOption] = []
        self.option_widgets = []
        self.option_buttons = {}
        self.reason_labels = {}
        self._wrappers = {}
        self._option_by_answer = {}
        self.selected = _NO_SELECTION
        for raw in options:
            if isinstance(raw, CardOption):
                option = raw
            else:
                value, cdef, label = raw
                option = CardOption(value, cdef, label=label)
            variant = (frame_variants or {}).get(option.answer, frame_variant)
            if variant is not None:
                option.art_options.setdefault("frame_variant", variant)
            self.options.append(option)
            self._option_by_answer[option.answer] = option
            if option.cdef is None:
                card = QPushButton()
                card.setObjectName("choiceText")
                card.setStyleSheet(
                    "QPushButton { padding: 8px; font-size: 16px; text-align: center; }")
                card.setFixedSize(180, 88)
                card.ensurePolished()
                label = option.label if option.label is not None else str(option.answer)
                card.setText(_wrap_button_text(card, label, 156))
                card.setToolTip(label)
                card.setEnabled(option.enabled)
            else:
                card = CardWidget(option.cdef, db=db, art_options=option.art_options,
                                  art_context=art_context,
                                  art_fit="height" if equal_height_art else "both")
                card.count_label.hide()
                card.setFixedSize(180, 390)
                card.setFrameShape(QFrame.NoFrame)
                card.setStyleSheet("background: transparent; border: none;")
                card.detail_clicked.connect(
                    lambda _cdef, selected=option: self.detail_clicked.emit(selected))
            if option.reason:
                card.setToolTip(option.reason)
            button = QPushButton(button_text)
            button.setObjectName("dialogButton")
            button.setFixedSize(96, 28)
            _retain_size_when_hidden(button)
            button.hide()
            reason = QLabel("" if option.enabled else f"不可用：{option.reason or '当前不可用'}")
            reason.setObjectName("choiceReason")
            reason.setWordWrap(True)
            reason.setFixedWidth(180)
            reason.setVisible(not option.enabled)
            wrapper = QWidget()
            wrapper.setObjectName("choiceContent")
            wrapper.setMinimumWidth(194)
            column = QVBoxLayout(wrapper)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(0)
            column.addWidget(card, 0, Qt.AlignCenter)
            column.addWidget(button, alignment=Qt.AlignCenter)
            column.addWidget(reason, alignment=Qt.AlignCenter)
            if not option.enabled:
                dim = QGraphicsOpacityEffect(wrapper)
                dim.setOpacity(0.45)
                wrapper.setGraphicsEffect(dim)
            card.clicked.connect(lambda _=None, value=option.answer: self.select(value))
            button.clicked.connect(lambda _checked=False, value=option.answer: self.confirm(value))
            self.option_widgets.append(card)
            self.option_buttons[option.answer] = button
            self.reason_labels[option.answer] = reason
            self._wrappers[option.answer] = wrapper
            row.addWidget(wrapper, 0, Qt.AlignVCenter)
        row.addStretch(1)
        self.setWidget(content)
        if equal_height_art:
            self._align_equal_height_art()
        self._sync_minimum_height()

    def _align_equal_height_art(self) -> None:
        """爆能等外扩角标只改变宽度；各卡按框体中线对齐同一列宽。"""
        cards = [card for card in self.option_widgets if isinstance(card, CardWidget)]
        if not cards:
            return
        self.column_width = max(
            194, max((card.art_width or 180) + 24 for card in cards))
        for card in cards:
            art_width = card.art_width or 180
            axis = card.frame_axis_ratio
            left = round(self.column_width / 2 - art_width * axis)
            right = self.column_width - art_width - left
            card.layout().setContentsMargins(left, 12, right, 10)
            card.setFixedWidth(self.column_width)
        for wrapper in self._wrappers.values():
            wrapper.setFixedWidth(self.column_width)

    def _sync_minimum_height(self) -> None:
        if self._syncing_height or self.widget() is None:
            return
        content_height = 0
        for index, option in enumerate(self.options):
            wrapper = self._wrappers[option.answer]
            column = wrapper.layout()
            margins = column.contentsMargins()
            button = self.option_buttons[option.answer]
            reason = self.reason_labels[option.answer]
            button_height = 0 if button.isHidden() else button.height() + column.spacing()
            reason_height = 0 if reason.isHidden() else reason.sizeHint().height() + column.spacing()
            content_height = max(
                content_height,
                self.option_widgets[index].height() + button_height + reason_height
                + margins.top() + margins.bottom(),
            )
        margins = self.widget().layout().contentsMargins()
        height = content_height + margins.top() + margins.bottom() + 2 * self.frameWidth()
        self._syncing_height = True
        self.setMinimumHeight(max(475, height))
        self._syncing_height = False
        self.updateGeometry()
        self.window().updateGeometry()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._sync_minimum_height()

    def select(self, value) -> None:
        option = self._option_by_answer.get(value)
        if option is None or not option.enabled:
            return
        if self.selected is not _NO_SELECTION and self.selected == value:
            self.confirm(value)
            return
        self.selected = value
        for current in self.options:
            answer = current.answer
            wrapper = self._wrappers[answer]
            selected = answer == value
            if selected:
                wrapper.setGraphicsEffect(None)
            else:
                dim = QGraphicsOpacityEffect(wrapper)
                dim.setOpacity(0.45)
                wrapper.setGraphicsEffect(dim)
            self.option_buttons[answer].setVisible(selected)
        self._sync_minimum_height()

    def confirm(self, value=_NO_SELECTION) -> None:
        value = self.selected if value is _NO_SELECTION else value
        if self.selected is _NO_SELECTION or value != self.selected:
            return
        option = self._option_by_answer.get(value)
        if option is not None and option.enabled:
            self.chosen.emit(value)


DETAIL_COLUMN_SPACING = 12


class CardDetailDialog(QDialog):
    """左侧大卡图、右侧独立滚动机制栏的单卡详情。"""

    def __init__(self, cdef, db=None, parent=None, runtime: dict | None = None,
                 level_color=None, art_options: dict | None = None,
                 status_entries=None, show_versions: bool = True):
        super().__init__(parent)
        self._cdef = cdef
        self._current_db = db
        self._base_db = db
        self._runtime = runtime
        self._status_entries = list(status_entries or [])
        self.setWindowTitle(cdef.name)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.detail_top = QHBoxLayout()
        self.detail_top.setSpacing(DETAIL_COLUMN_SPACING)
        detail_art_options = dict(art_options or {})
        if runtime is not None and runtime.get("render") is not None:
            detail_art_options["display"] = runtime["render"]
        if runtime is not None and runtime.get("description_suffix") is not None:
            detail_art_options["description_suffix"] = runtime["description_suffix"]
        if level_color is not None:
            detail_art_options["level_color"] = level_color
        self._detail_art_options = detail_art_options
        self.card_widget = CardWidget(
            cdef, db=db, art_height=512, art_options=detail_art_options)
        self.card_widget.count_label.hide()
        art_width = self.card_widget.art_width or 396
        panel_width = art_width + 24
        self.card_widget.setFixedWidth(panel_width)
        self.card_widget.setMinimumHeight(560)
        self.detail_top.addWidget(self.card_widget)
        self.status_mechanisms = list(status_entries or [])
        invocation_names = getattr(db, "invocations", {})
        status_render = [dict(entry, frame=entry.get("frame") or (
            "invocation" if entry.get("name") in invocation_names else "skill"))
                         for entry in self.status_mechanisms]
        self.status_panel, self.status_labels = mechanism_panel(
            status_render, self, chars_per_line=12, font_scale=1.0,
            max_height=512, width=panel_width)
        if self.status_panel is not None:
            self.status_panel.setMinimumHeight(self.card_widget.minimumHeight())
            self.status_panel.setMaximumHeight(16777215)
            self.detail_top.addWidget(self.status_panel)
        self.mechanism_panel, self.mechanism_labels = mechanism_panel(
            card_mechanisms(cdef, runtime, db), self, chars_per_line=12, font_scale=1.0,
            max_height=512, width=panel_width)
        if self.mechanism_panel is not None:
            self.mechanism_panel.setMinimumHeight(self.card_widget.minimumHeight())
            self.mechanism_panel.setMaximumHeight(16777215)
            self.detail_top.addWidget(self.mechanism_panel)
        self.detail_top.addStretch(1)
        layout.addLayout(self.detail_top, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        polish_dialog_buttons(buttons)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        self.buttons = buttons
        self.version_combo = None
        raw = (db.raw_cards.get(cdef.id) or db.raw_shikigami.get(cdef.id)
               if db is not None else None)
        history = (raw or {}).get("versions", {}).get("history", [])
        dates = [entry["date"] for entry in history
                 if isinstance(entry, dict) and isinstance(entry.get("date"), int)]
        if show_versions and len(dates) > 1:
            self.version_combo = QComboBox(self)
            for date in dates:
                self.version_combo.addItem(env_label(date), date)
            self.version_combo.setCurrentIndex(max(0, dates.index(cdef.version)))
            self.version_combo.currentIndexChanged.connect(self._change_version)
            bottom = QHBoxLayout()
            bottom.addWidget(self.version_combo)
            bottom.addStretch(1)
            bottom.addWidget(buttons)
            layout.addLayout(bottom)
        else:
            layout.addWidget(buttons, alignment=Qt.AlignRight)

    def _change_version(self, index: int) -> None:
        date = self.version_combo.itemData(index)
        db = self._base_db.at_date(date)
        cdef = db.cards.get(self._cdef.id) or db.shikigami.get(self._cdef.id)
        if cdef is not None:
            self._current_db = db
            self._set_cdef(cdef)

    @staticmethod
    def _discard_panel(layout, panel) -> None:
        if panel is not None:
            layout.removeWidget(panel)
            panel.hide()
            panel.deleteLater()

    def _set_cdef(self, cdef) -> None:
        """版本切换只替换内容控件；弹窗与版本选择器保持原实例。"""
        self._cdef = cdef
        self.setWindowTitle(cdef.name)
        previous_card = self.card_widget
        card = CardWidget(
            cdef, db=self._current_db, art_height=512,
            art_options=self._detail_art_options)
        card.count_label.hide()
        art_width = card.art_width or 396
        panel_width = art_width + 24
        card.setFixedWidth(panel_width)
        card.setMinimumHeight(560)
        self.detail_top.replaceWidget(previous_card, card)
        previous_card.hide()
        previous_card.deleteLater()
        self.card_widget = card
        self._discard_panel(self.detail_top, self.status_panel)
        self._discard_panel(self.detail_top, self.mechanism_panel)

        invocation_names = getattr(self._current_db, "invocations", {})
        status_render = [dict(entry, frame=entry.get("frame") or (
            "invocation" if entry.get("name") in invocation_names else "skill"))
                         for entry in self._status_entries]
        self.status_panel, self.status_labels = mechanism_panel(
            status_render, self, chars_per_line=12, font_scale=1.0,
            max_height=512, width=panel_width)
        self.mechanism_panel, self.mechanism_labels = mechanism_panel(
            card_mechanisms(cdef, self._runtime, self._current_db), self,
            chars_per_line=12, font_scale=1.0, max_height=512, width=panel_width)
        insert_at = 1
        for panel in (self.status_panel, self.mechanism_panel):
            if panel is not None:
                panel.setMinimumHeight(card.minimumHeight())
                panel.setMaximumHeight(16777215)
                self.detail_top.insertWidget(insert_at, panel)
                insert_at += 1
        self.adjustSize()
