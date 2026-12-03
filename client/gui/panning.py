"""横向卡牌弹窗共用的空白拖动平移容器。"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtWidgets import QScrollArea


class PanScrollArea(QScrollArea):
    """隐藏水平滚动条，以内容空白处的左右拖动代替。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._pan_origin: QPoint | None = None
        self._pan_value = 0
        self.viewport().installEventFilter(self)

    def setWidget(self, widget) -> None:
        super().setWidget(widget)
        if widget is not None:
            widget.installEventFilter(self)

    def _blank_at(self, global_pos: QPoint) -> bool:
        content = self.widget()
        if content is None:
            return True
        local = content.mapFromGlobal(global_pos)
        return not content.rect().contains(local) or content.childAt(local) is None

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
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.LeftButton:
            pos = event.globalPosition().toPoint()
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
        return super().eventFilter(watched, event)
