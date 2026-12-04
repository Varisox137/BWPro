"""横向卡牌弹窗共用的空白拖动平移容器。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, QRect, Qt
from PySide6.QtWidgets import QAbstractButton, QFrame, QLabel, QScrollArea, QWidget


class PanScrollArea(QScrollArea):
    """隐藏水平滚动条，以卡图透明区及内容空白处的左右拖动代替。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.NoFrame)
        self.setLineWidth(1)  # 仅由样式表绘制连续圆角边框，避免原生尖角面板遮挡
        self.setStyleSheet(
            "QScrollArea { background: transparent; border: 1px solid #8c8578;"
            " border-radius: 8px; }"
            "QScrollArea > QWidget#qt_scrollarea_viewport { background: transparent; }")
        self.viewport().setAutoFillBackground(False)
        self.card_press_handler = None
        self._pan_origin: QPoint | None = None
        self._pan_value = 0
        self.viewport().installEventFilter(self)

    def _watch_widget(self, widget: QWidget) -> None:
        widget.installEventFilter(self)
        for child in widget.findChildren(QWidget):
            child.installEventFilter(self)

    def setWidget(self, widget) -> None:
        super().setWidget(widget)
        if widget is not None:
            # 全局 QWidget 底色会以矩形盖住 QScrollArea 的圆角；只透明化内容面板，
            # 不波及内部按钮、卡图等交互控件。
            name = widget.objectName() or "panScrollContent"
            widget.setObjectName(name)
            widget.setStyleSheet(
                f"{widget.styleSheet()}\nQWidget#{name} {{ background: transparent; }}")
            layout = widget.layout()
            if layout is not None:
                margins = layout.contentsMargins()
                layout.setContentsMargins(margins.left(), max(10, margins.top()),
                                          margins.right(), max(10, margins.bottom()))
            self._watch_widget(widget)

    @staticmethod
    def _art_label(widget, content: QWidget):
        """找到点击处所属卡图的 QLabel；CardWidget 用鸭类型避免循环导入。"""
        current = widget
        while current is not None and current is not content:
            if isinstance(current, QLabel) and not current.pixmap().isNull():
                return current
            label = getattr(current, "art_label", None)
            if isinstance(label, QLabel) and not label.pixmap().isNull():
                return label
            current = current.parentWidget()
        return None

    def _blank_at(self, global_pos: QPoint) -> bool:
        content = self.widget()
        if content is None:
            return True
        local = content.mapFromGlobal(global_pos)
        if not content.rect().contains(local):
            return True
        child = content.childAt(local)
        if child is None:
            return True
        if isinstance(child, QAbstractButton):
            return False
        label = self._art_label(child, content)
        if label is None:
            return False
        point = label.mapFromGlobal(global_pos)
        pixmap = label.pixmap()
        rect = QRect((label.width() - pixmap.width()) // 2,
                     (label.height() - pixmap.height()) // 2,
                     pixmap.width(), pixmap.height())
        if not rect.contains(point):
            return True
        image = pixmap.toImage()
        x = min(image.width() - 1,
                max(0, int((point.x() - rect.x()) * image.width() / pixmap.width())))
        y = min(image.height() - 1,
                max(0, int((point.y() - rect.y()) * image.height() / pixmap.height())))
        left, top, right, bottom = image.width(), image.height(), -1, -1
        for scan_y in range(image.height()):
            for scan_x in range(image.width()):
                if image.pixelColor(scan_x, scan_y).alpha() > 0:
                    left = min(left, scan_x)
                    top = min(top, scan_y)
                    right = max(right, scan_x)
                    bottom = max(bottom, scan_y)
        if right < 0:
            return True
        # 只排除非透明紧边界之外；透明插画孔洞仍保留卡牌点击交互。
        return not QRect(left, top, right - left + 1, bottom - top + 1).contains(x, y)

    def begin_pan(self, global_pos: QPoint) -> None:
        self._pan_origin = QPoint(global_pos)
        self._pan_value = self.horizontalScrollBar().value()

    def update_pan(self, global_pos: QPoint) -> None:
        if self._pan_origin is None:
            return
        delta = global_pos.x() - self._pan_origin.x()
        self.horizontalScrollBar().setValue(self._pan_value - delta)

    def end_pan(self) -> None:
        self._pan_origin = None

    def eventFilter(self, watched, event) -> bool:
        if event.type() == QEvent.Type.ChildAdded:
            child = event.child()
            if isinstance(child, QWidget):
                self._watch_widget(child)
        elif event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.LeftButton:
            pos = event.globalPosition().toPoint()
            if self.card_press_handler is not None and self.card_press_handler(watched, pos):
                event.accept()
                return True
            if self._blank_at(pos):
                self.begin_pan(pos)
                event.accept()
                return True
        elif event.type() == QEvent.Type.MouseMove and self._pan_origin is not None:
            self.update_pan(event.globalPosition().toPoint())
            event.accept()
            return True
        elif event.type() == QEvent.Type.MouseButtonRelease and self._pan_origin is not None:
            self.end_pan()
            event.accept()
            return True
        return False  # 未命中空白平移区时一律放行给卡片/按钮，避免容器吞掉二次拖拽
