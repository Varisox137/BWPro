"""固定坐标对局场景与卡牌图元。"""
from __future__ import annotations

import json
import logging
import math
from functools import lru_cache

from PySide6.QtCore import (
    QEasingCurve, QLineF, QPointF, QPropertyAnimation, QRectF, QSizeF, Qt, QTimer,
    QVariantAnimation, Signal,
)
from PySide6.QtGui import (
    QBrush, QColor, QFont, QFontDatabase, QIcon, QImage, QLinearGradient, QPainter,
    QPainterPath, QPen, QPixmap, QPolygonF, QRegion, QTransform,
)
from PySide6.QtWidgets import (
    QApplication, QGraphicsObject, QGraphicsPathItem, QGraphicsPixmapItem,
    QGraphicsRectItem, QGraphicsScene, QGraphicsTextItem, QGraphicsView,
)

from client.gui import opening
from client.gui.card_appearance import entity_appearance, instance_appearance
from client.gui.cardart import card_pixmap, entity_pixmap, field_pixmap, seat_level_color
from client.gui.loading import LoadingIndicator
from client.gui.portrait import bwpdiy_root
from client.gui.ui_assets import (
    cardback_pixmap, damage_number_pixmap, description_font_family, dice_face,
    empty_deck_pixmap, heal_number_pixmap, load_gui_settings, turn_pixmap, ui_pixmap,
)
from core import targets
from core.model import CardInstance, FieldState, Ref

_LOGGER = logging.getLogger("bwpro.animation")

SCENE_WIDTH = 1600
SCENE_HEIGHT = 900
HAND_SIZE = QSizeF(180, 256)  # 原始卡图高 512 的 50%
CENTER_HAND_SIZE = QSizeF(220, 312)
HAND_FADE_DURATION = 500
HAND_HOLD_DURATION = 1000
END_TURN_SIZE = 208
# 参考点仅保存相对回合按钮中心的偏移；水平偏移可整体调整牌库位置。
_DECK_REFERENCE_OFFSETS = ((127, -203), (60, -351), (-25, -399), (-71, -423))
_DECK_REFERENCE_ANGLES = (25, 40, 45)
_DECK_SCALE = SCENE_HEIGHT / 1280
_DECK_CARD_WIDTH = math.hypot(
    _DECK_REFERENCE_OFFSETS[1][0] - _DECK_REFERENCE_OFFSETS[0][0],
    _DECK_REFERENCE_OFFSETS[1][1] - _DECK_REFERENCE_OFFSETS[0][1])
_DECK_CARD_HEIGHT = round(512 * _DECK_CARD_WIDTH / 276)
DECK_BACK_SIZE = QSizeF(_DECK_CARD_WIDTH * _DECK_SCALE, _DECK_CARD_HEIGHT * _DECK_SCALE)
_DECK_HORIZONTAL_SHIFT = 0.0
SHIKI_SIZE = QSizeF(148, 210)
PLAYER_SIZE = QSizeF(210, 130)
FIELD_HEAD_SIZE = 128
FIELD_SIZE = 88
FIELD_SPACING = 8
# 不带耐久组件时的内层银框顶点（BWPDIY 原生 88/128 输出）。
FIELD_BARE_BOUNDS = {
    FIELD_SIZE: (11, 11, 77, 77),
    FIELD_HEAD_SIZE: (15, 17, 112, 112),
}
HAND_Z = 40
SHIKI_Z = 10
FIELD_Z = SHIKI_Z + 1
FOCUS_Z = 80
DRAG_Z = 100
ENEMY_HAND_Y = -178  # 手牌放大后保持原下缘，避免遮住敌方式神
OWN_HAND_Y = 772  # 对局区域下缘外仅保留一半卡图高度（256px 中的 128px）


def _entity_render_signature(shiki, form, seat: int, show_defeated_countdown: bool,
                             theme: str) -> tuple:
    return (
        shiki.id, shiki.awakened, form.id if form is not None else None, shiki.level,
        shiki.base_power, shiki.base_health, shiki.perm_power, shiki.perm_health,
        shiki.temp_power, shiki.temp_health, shiki.eff_power, shiki.health,
        shiki.max_health, shiki.shield, shiki.combat_power, shiki.energy,
        shiki.countdown, shiki.revive_countdown, shiki.defeated,
        show_defeated_countdown, seat, theme,
        tuple(shiki.keywords), tuple(shiki.one_shot_keywords), tuple(shiki.perm_keywords),
        bool(shiki.ext.get("power_zero")),
    )


@lru_cache(maxsize=1)
def _stat_font_family() -> str:
    path = bwpdiy_root() / "assets" / "fonts" / "方正北魏楷书.ttf"
    font_id = QFontDatabase.addApplicationFont(str(path))
    families = QFontDatabase.applicationFontFamilies(font_id)
    return families[0] if families else "北魏楷书"


def card_owner_seat(game, player, cdef) -> int | None:
    owners = {sid for sid in (cdef.shikigami, cdef.shikigami2) if sid is not None}
    for index, shiki in enumerate(player.shikigami):
        if shiki.home_slot is None:
            continue
        identities = {shiki.id, shiki.transform_owner, shiki.ext.get("replace_owner")}
        if owners & identities:
            return index
    return None


def hand_card_status(card, *, invocation_names=None) -> str | None:
    """手牌大卡临时状态；入手动画可用快照覆盖已经移除的牌库灵咒。"""
    from client.presentation import card_status_badge, card_status_entries

    entries = card_status_entries(card, invocation_names=invocation_names)
    return card_status_badge(entries)


def display_hand(game, pi: int, viewer: int):
    """敌方保留入手序；常态己方仅显示排序。"""
    player = game.state.players[pi]
    if pi != viewer:
        return sorted(player.hand, key=lambda card: card.hand_seq)

    def sort_key(card):
        cdef = game.db.cards[card.id]
        seat = card_owner_seat(game, player, cdef)
        return (len(player.shikigami) if seat is None else seat,
                cdef.level or 0, card.id, card.hand_seq)

    return sorted(player.hand, key=sort_key)


def combat_position(scene_width: int, top: bool) -> QPointF:
    return QPointF(646 + (scene_width - SCENE_WIDTH) / 2, 220 if top else 460)


def center_hand_position(scene_width: int) -> QPointF:
    """中央展示的框顶左点：对齐双方战斗区式神卡中心的连线中点。"""
    top = combat_position(scene_width, True)
    bottom = combat_position(scene_width, False)
    return QPointF(
        top.x() + (SHIKI_SIZE.width() - CENTER_HAND_SIZE.width()) / 2,
        (top.y() + bottom.y() + SHIKI_SIZE.height() - CENTER_HAND_SIZE.height()) / 2)


def _end_turn_center(scene_width: float) -> QPointF:
    return QPointF(scene_width - 168 + END_TURN_SIZE / 2,
                   348 + END_TURN_SIZE / 2)


def _deck_reference_cards() -> tuple[tuple[float, float, float], ...]:
    """返回三组卡牌相对按钮中心的 w/h 与顶边顺时针旋转角。"""
    cards = []
    for index, angle in enumerate(_DECK_REFERENCE_ANGLES):
        tr = _DECK_REFERENCE_OFFSETS[index + 1]
        # 第一个 TL 也只用于量距；实际顶点统一由对应参考线的垂线校正。
        tl = (tr[0] + _DECK_CARD_WIDTH * math.sin(math.radians(angle)),
              tr[1] + _DECK_CARD_WIDTH * math.cos(math.radians(angle)))
        top_w, top_h = tr[0] - tl[0], tr[1] - tl[1]
        down_w = top_h / _DECK_CARD_WIDTH * _DECK_CARD_HEIGHT
        down_h = -top_w / _DECK_CARD_WIDTH * _DECK_CARD_HEIGHT
        center_w = (tl[0] + tr[0] + down_w) / 2
        center_h = (tl[1] + tr[1] + down_h) / 2
        rotation = math.degrees(math.atan2(top_h, -top_w))
        cards.append((center_w, center_h, rotation))
    return tuple(cards)


def deck_back_layout(player: int, index: int, viewer: int,
                     scene_width: float = SCENE_WIDTH):
    top = player != viewer
    position_index = index if top else 2 - index
    center_w, center_h, rotation = _deck_reference_cards()[position_index]
    button_center = _end_turn_center(scene_width)
    center = QPointF(
        button_center.x() - center_w * _DECK_SCALE + _DECK_HORIZONTAL_SHIFT,
        button_center.y() + center_h * _DECK_SCALE)
    if not top:
        center.setY(2 * button_center.y() - center.y())
        rotation = -rotation
    center = QPointF(round(center.x()), round(center.y()))
    position = center - QPointF(DECK_BACK_SIZE.width() / 2, DECK_BACK_SIZE.height() / 2)
    return position, rotation, 22 - index if top else 20 + index


def _field_vertex(center: QPointF, size: int, side: str) -> QPointF:
    left, top, right, bottom = FIELD_BARE_BOUNDS[size]
    if side == "left":
        return QPointF(center.x() - size / 2 + left, center.y())
    if side == "right":
        return QPointF(center.x() - size / 2 + right, center.y())
    if side == "top":
        return QPointF(center.x(), center.y() - size / 2 + top)
    return QPointF(center.x(), center.y() - size / 2 + bottom)


def field_queue_layout(player: int, viewer: int, index: int,
                       width: float, height: float) -> QPointF:
    # 先按裸框计算顶点邻接，再以最终图元中心放置：奇数位在上、偶数位在下。
    own = player == viewer
    size = int(width)
    center = QPointF(66, (766 - FIELD_SPACING - FIELD_HEAD_SIZE / 2) if own
                         else 4 + PLAYER_SIZE.height() + FIELD_SPACING + FIELD_HEAD_SIZE / 2)
    for step in range(1, index + 1):
        previous_size = FIELD_HEAD_SIZE if step == 1 else FIELD_SIZE
        previous_side = "top" if own else "bottom"
        next_side = "left" if step % 2 else "right"
        previous_point = _field_vertex(center, previous_size, previous_side)
        distance = (5 if own else 4) if step == 1 else 4
        gap = QPointF(distance if step % 2 else -distance,
                      -distance if own else distance)
        target = previous_point + gap
        next_point = _field_vertex(target, size, next_side)
        center = target + (target - next_point)
    # 己方 2+ 位再上移 2、左移 1；敌方 2+ 位下移 1。
    if index:
        center += QPointF(-1, -2) if own else QPointF(0, 1)
    return center - QPointF(width / 2, height / 2)


def layout_positions(game=None, viewer: int = 0,
                     scene_width: float = SCENE_WIDTH,
                     excluded_hand: set[int] | None = None) -> dict[tuple, QPointF]:
    """固定布局；excluded_hand 是尚未完成入手动画、暂不占位的卡牌 uid。"""
    extra = scene_width - SCENE_WIDTH
    center_shift = extra / 2
    positions = {
        ("phase",): QPointF(65, 422),
        ("menu",): QPointF(1352 + extra, 16),
        ("log",): QPointF(12, 422),
        ("end_turn",): _end_turn_center(scene_width) - QPointF(
            END_TURN_SIZE / 2, END_TURN_SIZE / 2),
        ("return_dialog",): _end_turn_center(scene_width) - QPointF(
            END_TURN_SIZE / 2 + 112, 17),
        ("enemy_hand_label",): QPointF(scene_width - 250, 156),
        ("enemy_deck",): QPointF(scene_width - 250, 268),
        ("own_deck",): QPointF(scene_width - 250, 572),
        ("own_hand_label",): QPointF(scene_width - 250, 680),
        ("handoff",): QPointF(1216 + extra, 435),
        ("turn_order",): QPointF(1, 340),
        ("target_label",): QPointF(1120 + extra, 400),
        ("cancel_target",): QPointF(1120 + extra, 440),
        ("error",): QPointF(1, 540),
        ("result_banner",): QPointF(520 + center_shift, 250),
        ("result_back",): QPointF(730 + center_shift, 660),
        ("upgrade_phase",): QPointF(411 + center_shift, 422),
    }
    for pi in (0, 1):
        top = pi != viewer
        positions[("player", pi)] = QPointF(12, 4 if top else 766)
        for index in range(3):
            positions[("deck_back", pi, index)] = deck_back_layout(
                pi, index, viewer, scene_width)[0]
    if game is None:
        return positions

    excluded_hand = excluded_hand or set()
    arc = (120, 86, 86, 120)
    ready_x = (196, 421, 871, 1096)
    ready_positions = list(zip(ready_x, arc))
    for pi, player in enumerate(game.state.players):
        top = pi != viewer
        for index in range(min(5, len(player.fields))):
            size = FIELD_HEAD_SIZE if index == 0 else FIELD_SIZE
            positions[("field", pi, index)] = field_queue_layout(
                pi, viewer, index, size, size)
        if (pi == viewer and player.deck
                and any("deck_top_play" in field.keywords for field in player.fields)):
            top_index = max(0, min(3, len(player.deck)) - 1)
            positions[("deck_top", pi)] = deck_back_layout(
                pi, top_index, viewer, scene_width)[0]
        for index, shiki in enumerate(player.shikigami):
            if shiki.despawned:
                continue  # 召唤物离场后不保留图元；坑位仅供引擎下标稳定
            if player.combat_index == index:
                position = combat_position(scene_width, top)
            else:
                x, y = ready_positions[index]
                # 己方准备区随半高露出的手牌上移，保留卡图之间的垂直间距。
                position = QPointF(x + center_shift, y if top else (640 - y))
            positions[("shiki", pi, index)] = position
        cards = [card for card in display_hand(game, pi, viewer)
                 if card.uid not in excluded_hand]
        spacing = 70 if len(cards) <= 8 else 490 / (len(cards) - 1)
        right = scene_width - 12
        for order, card in enumerate(cards):
            x = right - HAND_SIZE.width() - spacing * (len(cards) - 1 - order)
            y = ENEMY_HAND_Y if top else OWN_HAND_Y
            positions[("hand", card.uid)] = QPointF(x, y)
    return positions


def usage_target(game, pi: int, cdef, usage_id):
    if isinstance(usage_id, str) and usage_id.startswith("choice:"):
        choice = int(usage_id.split(":", 1)[1])
        sub = game.db.cards[cdef.options[choice]]
        player = game.state.players[pi]
        method = game._required_method(game._card_methods(player, sub))
        if method is not None and method.target is not None:
            return method.target
        return sub.target
    player = game.state.players[pi]
    if usage_id is not None:
        method = next((method for method in game._card_methods(player, cdef)
                       if method.id == usage_id), None)
        return game.card_target(player, cdef, method)
    return game.card_target(player, cdef)


class BattleCardItem(QGraphicsObject):
    def __init__(self, key, size=HAND_SIZE):
        super().__init__()
        self.key = key
        self.cdef = None
        self.pixmap = None
        self.revealed = True
        self.default_size = QSizeF(size)
        self.size = QSizeF(size)
        self.art_size = QSizeF(size)
        self.shiki_text = ""
        self.avatar_shape = "circle"
        self.text_color = QColor("#26221c")
        self.player_name = ""
        self.health = self.max_health = self.shield = 0
        self.health_color = "white"
        self.orb = self.assaults_left = 0
        self.orb_display_count = 2
        self.orb_overflow = 0
        self.inspire_power = self.inspire_shield = 0
        self.assault_keyword = None
        self.player = self.index = self.uid = None
        self.payload = key
        self.keywords: list[str] = []
        self.legal_targets: list[Ref] = []
        self.target_required = False
        self.targetable = False
        self.playable = False
        self.border_color = "yellow"
        self.dragging = False
        self.setAcceptedMouseButtons(Qt.LeftButton | Qt.RightButton)
        self.setZValue(SHIKI_Z if key[0] in ("shiki", "player") else HAND_Z)

    def set_art(self, pixmap) -> None:
        """牌框占布局槽位；外扩状态标记只增加绘制区，不改变牌框尺寸。"""
        self.prepareGeometryChange()
        self.pixmap = pixmap
        self.size = self.art_size = QSizeF(self.default_size)
        if pixmap is not None and not pixmap.isNull() and pixmap.width() and pixmap.height():
            base_height = getattr(pixmap, "base_height", pixmap.height())
            scale = min(self.default_size.width() / pixmap.width(),
                        self.default_size.height() / base_height)
            self.size = QSizeF(pixmap.width() * scale, base_height * scale)
            self.art_size = QSizeF(pixmap.width() * scale, pixmap.height() * scale)

    def boundingRect(self):
        rect = QRectF(QPointF(0, 0), self.art_size)
        if self.dragging or self.targetable or self.playable:
            return rect.adjusted(-4, -4, 4, 4)
        return rect

    def shape(self):
        """正常手牌按 alpha 轮廓命中；占位卡图整块命中，避免透明区穿透。"""
        if self.key[0] not in ("hand", "deck_top") or self.pixmap is None \
                or self.pixmap.isNull() or getattr(self.pixmap, "placeholder", False):
            return super().shape()
        image = self.pixmap.toImage().scaled(
            self.art_size.toSize(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        path = QPainterPath()
        for y in range(image.height()):
            run_start = -1
            for x in range(image.width() + 1):
                opaque = x < image.width() and image.pixelColor(x, y).alpha() > 0
                if opaque and run_start < 0:
                    run_start = x
                elif not opaque and run_start >= 0:
                    path.addRect(run_start, y, x - run_start, 1)
                    run_start = -1
        return path

    def update(self, *args) -> None:
        self.prepareGeometryChange()
        super().update(*args)

    def _operation_glow_color(self) -> QColor:
        colors = {"yellow": "#f3d56b", "blue": "#75b9d1", "green": "#78c896"}
        if self.dragging or self.targetable:
            return QColor("#f3d56b")
        if self.key[0] == "hand" and self.border_color == "yellow":
            return QColor("#d9b96a")
        return QColor(colors[self.border_color])

    def _paint_operation_glow(self, painter: QPainter, rect: QRectF) -> None:
        color = self._operation_glow_color()
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, color.lighter(145))
        gradient.setColorAt(1, color.darker(115))
        painter.save()
        if self.pixmap is not None and not self.pixmap.isNull():
            source = self.pixmap.toImage().scaled(
                rect.size().toSize(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
            glow = QImage(source.size(), QImage.Format_ARGB32)
            glow.fill(Qt.transparent)
            glow_painter = QPainter(glow)
            glow_painter.fillRect(glow.rect(), gradient)
            glow_painter.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            glow_painter.drawImage(0, 0, source.convertToFormat(QImage.Format_Alpha8))
            glow_painter.end()
            for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4),
                           (-3, -3), (-3, 3), (3, -3), (3, 3)):
                painter.drawImage(rect.topLeft() + QPointF(dx, dy), glow)
        else:
            painter.setPen(QPen(QBrush(gradient), 4))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 8, 8)
        painter.restore()

    def paint(self, painter: QPainter, option, widget=None):
        del option, widget
        rect = QRectF(QPointF(0, 0), self.size)
        if self.dragging or self.targetable or self.playable:
            self._paint_operation_glow(painter, rect)
        if self.pixmap is not None and not self.pixmap.isNull():
            painter.drawPixmap(QRectF(QPointF(0, 0), self.art_size),
                               self.pixmap, QRectF(self.pixmap.rect()))
        elif self.key[0] == "player":
            self._paint_player(painter, rect)
        elif self.key[0] == "shiki":
            painter.setPen(QPen(QColor("#d9b96a"), 3))
            painter.setBrush(QColor(45, 55, 65, 220))
            painter.drawRect(rect)
            painter.setPen(self.text_color)
            painter.drawText(rect.adjusted(5, 5, -5, -5),
                             Qt.TextWordWrap | Qt.AlignCenter, self.shiki_text)
        elif self.key[0] in ("hand", "card_use") and self.revealed:
            painter.setPen(QPen(QColor("#d9b96a"), 2))
            painter.setBrush(QColor(45, 55, 65, 220))
            painter.drawRect(rect)
            painter.setPen(self.text_color)
            text = self.cdef.name if self.cdef is not None else "卡牌"
            painter.drawText(rect.adjusted(5, 5, -5, -5),
                             Qt.TextWordWrap | Qt.AlignCenter, text)
        elif self.key[0] in ("hand", "deck_back", "card_use") and not self.revealed:
            painter.setPen(QPen(QColor("#d9b96a"), 2))
            painter.setBrush(QColor(45, 55, 65, 240))
            painter.drawRect(rect)
            painter.drawRect(rect.adjusted(7, 7, -7, -7))

    def _paint_player(self, painter: QPainter, rect: QRectF) -> None:
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        avatar = QRectF(rect.left() + 2, rect.top() + 2, 104, 104)
        painter.setPen(QPen(QColor("#d9b96a"), 3))
        painter.setBrush(QColor(45, 65, 82, 235))
        painter.drawEllipse(avatar)
        painter.setPen(QColor("#f7f0dc"))
        font = painter.font()
        font.setFamily(description_font_family())
        font.setPointSize(24)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(avatar, Qt.AlignCenter, self.player_name[:1])

        def draw_stat(box, icon_name, value, icon_size, text_size):
            icon = ui_pixmap(f"stats/{icon_name}.png").scaled(
                icon_size, icon_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_rect = QRectF(box.center().x() - icon.width() / 2,
                               box.center().y() - icon.height() / 2,
                               icon.width(), icon.height())
            painter.drawPixmap(icon_rect, icon, QRectF(icon.rect()))
            stat_font = QFont(_stat_font_family(), text_size)
            painter.setFont(stat_font)
            text_box = box.translated(0, 2)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                painter.setPen(QColor("#141121"))
                painter.drawText(text_box.translated(dx, dy), Qt.AlignCenter, str(value))
            painter.setPen(QColor(self.health_color if icon_name == "health" else "#fff4e0"))
            painter.drawText(text_box, Qt.AlignCenter, str(value))

        hp = QRectF(avatar.right() - 40, avatar.bottom() - 30, 52, 38)
        draw_stat(hp, "health", self.health, 34, 16)
        if self.shield:
            shield = QRectF(hp.left(), hp.top() - 31, 52, 32)
            draw_stat(shield, "weak" if self.shield < 0 else "shield", self.shield, 30, 14)

        side_x = avatar.right() + 8
        orb_size = 14
        for index in range(self.orb_display_count):
            orb = QRectF(side_x + index * (orb_size + 4), avatar.top() + 6,
                         orb_size, orb_size)
            painter.setPen(QPen(QColor("#d9b96a"), 1))
            painter.setBrush(QColor("#d9b96a") if index < self.orb
                             else QColor(35, 40, 45, 180))
            painter.drawEllipse(orb)
        # 出击次数与鼓舞/压制合并：力量在左、次数/特殊加成居中、护甲在右。
        component = QRectF(avatar.right() - 12, avatar.top() + 38, 116, 30)
        boost_font = QFont(_stat_font_family(), 12)
        boost_font.setBold(True)
        painter.setFont(boost_font)

        def draw_boost_stat(x, icon_name, value):
            icon = ui_pixmap(f"stats/{icon_name}.png").scaled(
                32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_rect = QRectF(x + (32 - icon.width()) / 2,
                               component.top() + (32 - icon.height()) / 2,
                               icon.width(), icon.height())
            painter.drawPixmap(icon_rect, icon, QRectF(icon.rect()))
            text = f"{value:+d}"
            text_box = QRectF(x, component.top() + 1, 32, 32)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                painter.setPen(QColor("#141121"))
                painter.drawText(text_box.translated(dx, dy), Qt.AlignCenter, text)
            painter.setPen(QColor("#fff4e0"))
            painter.drawText(text_box, Qt.AlignCenter, text)

        if self.inspire_power:
            draw_boost_stat(component.left(), "power", self.inspire_power)
        if self.inspire_shield:
            draw_boost_stat(component.left() + 72,
                            "weak" if self.inspire_shield < 0 else "shield",
                            self.inspire_shield)
        special_assets = {
            "combo": "连击", "remote": "远程", "lifesteal": "吸血",
            "lethal": "必杀", "unyielding": "不屈", "piercing": "贯通",
        }
        asset = special_assets.get(self.assault_keyword, "出击次数")
        attack_icon = ui_pixmap(f"assault/{asset}.png").scaled(
            26, 26, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if self.assaults_left <= 0:
            attack_icon = QIcon(attack_icon).pixmap(attack_icon.size(), QIcon.Disabled)
        attack = QRectF(component.left() + 44, component.top(), 26, 26)
        painter.setBrush(Qt.NoBrush)
        if self.assaults_left > 0:
            gradient = QLinearGradient(attack.topLeft(), attack.bottomRight())
            gradient.setColorAt(0, QColor("#f3d56b"))
            gradient.setColorAt(1, QColor("#9d7d35"))
            painter.setPen(QPen(QBrush(gradient), 2))
            painter.drawEllipse(attack.adjusted(-3, -3, 3, 3))
        painter.drawPixmap(attack, attack_icon, QRectF(attack_icon.rect()))
        name = QRectF(rect.left(), rect.top() + 104, rect.width(), 22)
        painter.setPen(self.text_color)
        painter.drawText(name, Qt.AlignLeft | Qt.AlignVCenter, self.player_name)
        painter.restore()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.scene().drag_controller.press(self, event.scenePos())
        event.accept()

    def mouseMoveEvent(self, event) -> None:
        self.scene().drag_controller.move(event.scenePos())
        event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.RightButton:
            if self.key[0] == "hand" and not self.revealed:
                event.accept()
                return
            if (self.key[0] == "player"
                    and not QRectF(2, 2, 104, 104).contains(self.mapFromScene(event.scenePos()))):
                event.accept()
                return
            kind = ("player_ability" if self.key[0] == "field"
                    and getattr(self, "ability_display", False) else self.key[0])
            self.scene().read_detail_requested.emit(kind, self.payload)
        else:
            self.scene().drag_controller.release(event.scenePos())
        event.accept()


class FieldOverflowItem(QGraphicsObject):
    def __init__(self, key, size=QSizeF(FIELD_SIZE, FIELD_SIZE)):
        super().__init__()
        self.key = key
        self.size = QSizeF(size)
        self.player = key[1]
        self.index = key[2]
        self.payload = None
        self.playable = False
        self.text_color = QColor("#26221c")
        self.setAcceptedMouseButtons(Qt.RightButton)
        self.setZValue(FIELD_Z)

    def boundingRect(self):
        return QRectF(QPointF(0, 0), self.size)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.RightButton:
            self.scene().read_detail_requested.emit("player", Ref(player=self.player))
        event.accept()

    def paint(self, painter: QPainter, option, widget=None):
        del option, widget
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = self.boundingRect().adjusted(3, 3, -3, -3)
        diamond = QPolygonF([
            QPointF(rect.center().x(), rect.top()),
            QPointF(rect.right(), rect.center().y()),
            QPointF(rect.center().x(), rect.bottom()),
            QPointF(rect.left(), rect.center().y()),
        ])
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor("#8b8192"))
        gradient.setColorAt(1, QColor("#514b5b"))
        painter.setPen(QPen(QColor("#b8a9bf"), 1.5))
        painter.setBrush(QBrush(gradient))
        painter.drawPolygon(diamond)
        radius = max(3.0, self.size.width() / 18)
        spacing = radius * 3.2
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#e5dbe8"))
        for offset in (-spacing, 0, spacing):
            center = self.boundingRect().center() + QPointF(offset, 0)
            painter.drawEllipse(center, radius, radius)


class BattleVisualItem(QGraphicsObject):
    """由若干相对偏移的透明素材组成的非交互视觉图元。"""

    def __init__(self, layers=()):
        super().__init__()
        self.layers = []
        self._bounds = QRectF()
        self.setAcceptedMouseButtons(Qt.NoButton)
        self.set_layers(layers)

    def set_layers(self, layers) -> None:
        self.prepareGeometryChange()
        self.layers = list(layers)
        self._bounds = QRectF()
        for pixmap, offset in self.layers:
            self._bounds = self._bounds.united(
                QRectF(offset, QSizeF(pixmap.size())))
        self.update()

    def boundingRect(self):
        return self._bounds

    def paint(self, painter: QPainter, option, widget=None):
        del option, widget
        for pixmap, offset in self.layers:
            painter.drawPixmap(offset, pixmap)


class BattleAnimationLayer:
    def __init__(self, scene):
        self.scene = scene
        self.items = []

    def add(self, item) -> None:
        item.setZValue(DRAG_Z)
        self.scene.addItem(item)
        self.items.append(item)

    def clear(self) -> None:
        for item in self.items:
            if item.scene() is self.scene:
                self.scene.removeItem(item)
        self.items.clear()


class BattleDragController:
    def __init__(self, scene):
        self.scene = scene
        self.item = None
        self.press_pos = QPointF()
        self.dragged = False
        self.drag_ghost = None
        self.drag_arrow = None

    def press(self, item: BattleCardItem, scene_pos: QPointF) -> bool:
        self.cancel()
        if item.scene() is not self.scene:
            return False
        readonly_detail = (
            self.scene.game_over and item.key[0] in ("hand", "shiki", "player")
            and (item.key[0] != "hand" or item.revealed))
        if not self.scene.inputs_open and not item.targetable and not readonly_detail:
            return False
        if item.key[0] == "hand" and not item.revealed:
            return False
        self.item = item
        self.press_pos = QPointF(scene_pos)
        return True

    def move(self, scene_pos: QPointF) -> None:
        item = self.item
        if item is None:
            return
        if not self.scene.inputs_open:
            self.cancel()
            return
        kind = item.key[0]
        can_drag = item.playable and self.scene.phase == "battle" \
            and kind in ("shiki", "hand", "deck_top")
        if not can_drag:
            return
        if not self.dragged:
            if QLineF(self.press_pos, scene_pos).length() <= QApplication.startDragDistance():
                return
            self._start_drag()
        ghost_rect = self.drag_ghost.boundingRect()
        self.drag_ghost.setPos(scene_pos - QPointF(ghost_rect.width() / 2,
                                                   ghost_rect.height() / 2))
        path = QPainterPath(item.sceneBoundingRect().center())
        path.lineTo(scene_pos)
        self.drag_arrow.setPath(path)

    def release(self, scene_pos: QPointF) -> None:
        item = self.item
        if item is None:
            return
        scene = self.scene
        kind = item.key[0]
        dragged = self.dragged
        source_rect = QRectF(item.scenePos(), item.size)
        target_ref = next((candidate.payload for candidate in scene.items(scene_pos)
                           if isinstance(candidate, BattleCardItem)
                           and isinstance(candidate.payload, Ref)), None)
        self.cancel()
        if not dragged:
            if (kind == "shiki" and scene.phase == "upgrade" and item.playable
                    and item.player == scene.viewer):
                scene.action_requested.emit({"op": "upgrade", "index": item.index})
            elif (kind in ("shiki", "player")
                  and item.payload in scene.legal_targets):
                scene.target_requested.emit(kind, item.payload)
            return
        if source_rect.contains(scene_pos):
            return
        if kind == "shiki":
            if "hunt" not in item.keywords:
                scene.action_requested.emit({"op": "assault", "index": item.index})
            elif target_ref in item.legal_targets:
                scene.action_requested.emit({"op": "assault", "index": item.index,
                                             "target": target_ref})
        elif kind in ("hand", "deck_top"):
            command = {"op": "play_card", "uid": item.uid}
            if kind == "deck_top":
                command["play_from"] = "deck"
            if target_ref in item.legal_targets:
                command["target"] = target_ref
                scene.action_requested.emit(command)
            elif not item.target_required and (target_ref is None or not item.legal_targets):
                scene.action_requested.emit(command)

    def cancel(self) -> None:
        was_dragged = self.dragged
        if self.item is not None:
            self.item.dragging = False
            self.item.setOpacity(1)
            self.item.update()
        self.item = None
        self.dragged = False
        self.scene.animation_layer.clear()
        self.drag_ghost = None
        self.drag_arrow = None
        self.scene._sync_focus()
        if was_dragged:
            self.scene._refresh_all_art()

    def _start_drag(self) -> None:
        item = self.item
        self.scene._stop_move_animation(item, refresh=False)
        # 手牌/牌库顶出牌拖动残影固定为原始高度 25%。
        ghost_size = (QSizeF(item.size) * 0.5 if item.key[0] in ("hand", "deck_top")
                      else QSizeF(item.size))
        if item.pixmap is not None and not item.pixmap.isNull():
            pixmap = item.pixmap.scaled(ghost_size.toSize(), Qt.KeepAspectRatio,
                                        Qt.SmoothTransformation)
            self.drag_ghost = QGraphicsPixmapItem(pixmap)
        else:
            self.drag_ghost = QGraphicsRectItem(QRectF(QPointF(0, 0), ghost_size))
            self.drag_ghost.setPen(QPen(QColor("#d9b96a"), 2))
            self.drag_ghost.setBrush(QColor(45, 55, 65, 180))
        self.drag_ghost.setOpacity(0.65)
        self.drag_ghost.setPos(item.scenePos())
        self.drag_arrow = QGraphicsPathItem()
        self.drag_arrow.setPen(QPen(QColor("#f3d56b"), 3))
        self.scene.animation_layer.add(self.drag_ghost)
        self.scene.animation_layer.add(self.drag_arrow)
        item.dragging = True
        item.setOpacity(1)
        self.dragged = True
        item.update()
        self.scene.focus_for_drag(item)


class BattleView(QGraphicsView):
    def __init__(self, scene: BattleScene, parent=None):
        super().__init__(scene, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setMinimumSize(0, 0)
        self.fit_scene()

    def fit_scene(self) -> None:
        viewport = self.viewport()
        if viewport.width() > 0 and viewport.height() > 0:
            self.scene().set_viewport_size(viewport.width(), viewport.height())
        self.fitInView(self.scene().sceneRect(), Qt.KeepAspectRatio)
        # QGraphicsView 默认仍会绘制 sceneRect 外的图元；显式裁剪两侧留白。
        scene_rect = self.mapFromScene(self.scene().sceneRect()).boundingRect()
        self.viewport().setMask(QRegion(scene_rect))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.fit_scene()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.fit_scene()


class BattleScene(QGraphicsScene):
    target_requested = Signal(str, object)
    read_detail_requested = Signal(str, object)
    action_requested = Signal(dict)
    animations_settled = Signal()
    opening_finished = Signal()

    def __init__(self, db):
        super().__init__(0, 0, SCENE_WIDTH, SCENE_HEIGHT)
        self.db = db
        self.game = None
        self.layout_width = SCENE_WIDTH
        self._control_keys = {}
        self.cards: dict[tuple, BattleCardItem] = {}
        self._move_animations: dict[BattleCardItem, QPropertyAnimation] = {}
        self._card_use_animations: list[QVariantAnimation] = []
        self._card_use_items: dict[QVariantAnimation, BattleCardItem] = {}
        self._card_use_sources: dict[QVariantAnimation, dict] = {}
        self._hand_animation_cache: dict[int, tuple] = {}
        self._animation_timeline: list[dict] | None = None
        self._visual_animations: list[QVariantAnimation] = []
        self._visual_items: dict[QVariantAnimation, BattleVisualItem] = {}
        self._visual_events: dict[QVariantAnimation, dict] = {}
        self._visual_queue: list[dict] = []
        self._visual_trace_seq = 0
        self._defeat_visuals: set[tuple[int, int]] = set()
        self.deck_backs: dict[tuple, BattleCardItem] = {}
        self.upgrade_badges: dict[int, QGraphicsPixmapItem] = {}
        self.phase = None
        self.viewer = 0
        self.theme = "light"
        self.inputs_open = False
        self.final_art_blocked = False  # 热坐交接前禁止用回合开始后的终值兜底刷新
        self.game_over = False
        self.enemy_cardback: str | None = None
        self.legal_targets: list[Ref] = []
        self.menu_item = None
        self.log_item = None
        self.end_turn_item = None
        self.animation_layer = BattleAnimationLayer(self)
        self.focus_overlay = QGraphicsPathItem()
        self.focus_overlay.setZValue(FOCUS_Z)
        self.focus_overlay.setPen(QPen(Qt.NoPen))
        self.focus_overlay.setBrush(QColor(0, 0, 0, 150))
        self.focus_overlay.setAcceptedMouseButtons(Qt.NoButton)
        self.focus_overlay.hide()
        self.addItem(self.focus_overlay)
        self.banner_item = QGraphicsTextItem()
        self.banner_item.setFont(QFont("Microsoft YaHei", 42, QFont.Bold))
        self.banner_item.setDefaultTextColor(QColor("#f3d56b"))
        self.banner_item.setZValue(DRAG_Z + 20)
        self.banner_item.setAcceptedMouseButtons(Qt.NoButton)
        self.banner_item.hide()
        self.addItem(self.banner_item)
        self.banner_pixmap_item = BattleVisualItem()
        self.banner_pixmap_item.setZValue(DRAG_Z + 20)
        self.banner_pixmap_item.hide()
        self.addItem(self.banner_pixmap_item)
        self.banner_timer = QTimer(self)
        self.banner_timer.setInterval(30)
        self.banner_timer.timeout.connect(self._advance_banner)
        self._banner_frame = self._banner_frames = 0
        self.opening_background = QGraphicsRectItem(0, 0, SCENE_WIDTH, SCENE_HEIGHT)
        self.opening_background.setZValue(DRAG_Z + 27)
        self.opening_background.setAcceptedMouseButtons(Qt.NoButton)
        self.opening_background.hide()
        self.addItem(self.opening_background)
        self.opening_item = BattleVisualItem()
        self.opening_item.setZValue(DRAG_Z + 28)
        self.opening_item.hide()
        self.addItem(self.opening_item)
        self.opening_accent_item = BattleVisualItem()
        self.opening_accent_item.setZValue(DRAG_Z + 29)
        self.opening_accent_item.hide()
        self.addItem(self.opening_accent_item)
        self.opening_timer = QTimer(self)
        self.opening_timer.setInterval(30)
        self.opening_timer.timeout.connect(self._advance_opening)
        self._opening_stage = None
        self._opening_game = None
        self._opening_viewer = 0
        self._opening_frame = self._opening_frames = 0
        self.loading_item = QGraphicsTextItem()
        self.loading_item.setFont(QFont("Microsoft YaHei", 32, QFont.Bold))
        self.loading_item.setDefaultTextColor(QColor("#f3d56b"))
        self.loading_item.setZValue(DRAG_Z + 30)
        self.loading_item.setAcceptedMouseButtons(Qt.NoButton)
        self.loading_item.hide()
        self.addItem(self.loading_item)
        self.loading_background = QGraphicsRectItem(0, 0, SCENE_WIDTH, SCENE_HEIGHT)
        self.loading_background.setBrush(QColor("#f3efe8"))
        self.loading_background.setZValue(DRAG_Z + 29)
        self.loading_background.setAcceptedMouseButtons(Qt.NoButton)
        self.loading_background.hide()
        self.addItem(self.loading_background)
        self.loading = LoadingIndicator("正在准备对局", self.loading_item.setPlainText, self)
        self._loading_done = self._loading_total = 0
        self.drag_controller = BattleDragController(self)
        self.text_color = "#26221c"

    def set_text_color(self, color: str, theme: str | None = None) -> None:
        self.text_color = color
        theme_changed = theme is not None and theme != self.theme
        if theme is not None:
            self.theme = theme
        if theme_changed:
            for item in (*self.cards.values(), *self.deck_backs.values()):
                item._render_signature = None
        for item in self.cards.values():
            item.text_color = QColor(color)
            item.update()
        for item in (self.banner_item, self.loading_item):
            item.setDefaultTextColor(QColor(color))

    def _cardback_name(self, player: int) -> str:
        own = player == self.viewer
        if not own and self.enemy_cardback is not None:
            return self.enemy_cardback
        return load_gui_settings()["own_cardback" if own else "enemy_cardback"]

    def _cardback_pixmap(self, player: int, *, landscape: bool = False) -> QPixmap:
        own = player == self.viewer
        return cardback_pixmap(
            "own" if own else "enemy", landscape=landscape,
            name=None if own else self.enemy_cardback)

    def set_enemy_cardback(self, name: str | None) -> None:
        if name == self.enemy_cardback:
            return
        self.enemy_cardback = name
        self._hand_animation_cache.clear()
        if self.game is not None:
            self.refresh_cardbacks()

    def _sync_deck_back(self, key: tuple, back: BattleCardItem) -> None:
        if self.game is None:
            return
        player_index = key[1]
        player = self.game.state.players[player_index]
        side = "enemy" if player_index != self.viewer else "own"
        light = player.ext.get("deck_out_burn") is not None if not player.deck else None
        cardback = self._cardback_name(player_index) if player.deck else None
        signature = (side, bool(player.deck), light, cardback, self.theme)
        if getattr(back, "_render_signature", None) != signature:
            if player.deck:
                # 牌库只取卡背牌体内图，去掉原外框在旋转后显露的两侧黑边。
                pixmap = self._cardback_pixmap(player_index).copy(6, 0, 264, 512)
            else:
                pixmap = empty_deck_pixmap(light)
            back.set_art(pixmap)
            back._render_signature = (
                signature if pixmap is not None and not pixmap.isNull() else None)
        position, rotation, z_value = deck_back_layout(
            player_index, key[2], self.viewer, self.layout_width)
        back.setPos(position)
        back.setRotation(rotation)
        back.setZValue(z_value)
        back.update()

    def _sync_deck_top_item(self, key: tuple, item: BattleCardItem, positions: dict,
                            art_context: dict, inputs_open: bool, defer_art: bool) -> None:
        """彼岸归航：仅控制者视角在牌库最上层叠加可使用的顶牌。"""
        pi = key[1]
        player = self.game.state.players[pi]
        card = player.deck[0]
        cdef = self.db.cards[card.id]
        item.cdef = cdef
        item.revealed = True
        item.player = pi
        item.index = None
        item.uid = card.uid
        item.payload = card
        item.default_size = QSizeF(DECK_BACK_SIZE)
        usage = self.game.usage_options(pi, card, play_from="deck")
        legal_usage = [option for option in usage if option["ok"]]
        item.border_color = (
            "green" if len(legal_usage) > 1 or (len(legal_usage) == 1
                                            and legal_usage[0]["id"] is not None) else
            "blue" if len(legal_usage) == 1 and legal_usage[0]["cost"] == 0 else "yellow")
        target_specs = []
        allows_blank = False
        if pi == self.viewer == self.game.state.active and self.game.state.phase == "battle":
            for option in usage:
                if not option["ok"]:
                    continue
                spec = usage_target(self.game, pi, cdef, option["id"])
                if spec.kind == "choose":
                    target_specs.append(spec)
                else:
                    allows_blank = True
        item.target_required = bool(target_specs) and not allows_blank
        item.legal_targets = []
        for spec in target_specs:
            for ref in targets.spec_pool_refs(self.game, spec, pi, targeted=True):
                if ref not in item.legal_targets:
                    item.legal_targets.append(ref)
        item.playable = bool(
            inputs_open and pi == self.viewer == self.game.state.active
            and self.game.state.phase == "battle" and legal_usage)
        item.targetable = False
        # 顶牌身份、灵咒与可用状态随每次牌库变更即时刷新，不等动画队列清空。
        pixmap = card_pixmap(
            cdef, self.db, level_color=seat_level_color(
                card_owner_seat(self.game, player, cdef)),
            status=hand_card_status(card), cache_context=art_context,
            height=max(1, int(round(DECK_BACK_SIZE.height()))),
            appearance_source=card.appearance_source or card.origin_id)
        item.set_art(pixmap)
        item.setPos(positions[key])
        top_index = max(0, min(3, len(player.deck)) - 1)
        _position, _rotation, z_value = deck_back_layout(
            pi, top_index, self.viewer, self.layout_width)
        item.setTransformOriginPoint(item.boundingRect().center())
        item.setRotation(0)  # 顶牌与手牌同向，便于读取卡面与灵咒标记
        item.setZValue(z_value + 5)
        item.update()

    def set_viewport_size(self, width: int, height: int) -> None:
        """宽窗口扩展场景横向布局，避免等比缩放留下两侧信箱边。"""
        layout_width = max(SCENE_WIDTH, SCENE_HEIGHT * width / height)
        if abs(layout_width - self.layout_width) < 0.01:
            return
        self.layout_width = layout_width
        self.setSceneRect(0, 0, layout_width, SCENE_HEIGHT)
        self.loading_background.setRect(self.sceneRect())
        positions = layout_positions(self.game, self.viewer, scene_width=layout_width)
        for proxy, key in self._control_keys.items():
            proxy.setPos(positions[key])
        for key, item in self.cards.items():
            if key in positions:
                item.setPos(positions[key])
        for key, item in self.deck_backs.items():
            self._sync_deck_back(key, item)
        for item in (self.banner_item, self.banner_pixmap_item, self.loading_item):
            if item.isVisible():
                rect = item.boundingRect()
                item.setPos((layout_width - rect.width()) / 2,
                            (SCENE_HEIGHT - rect.height()) / 2)

    def _start_banner(self, item, duration: int) -> None:
        rect = item.boundingRect()
        item.setPos((self.layout_width - rect.width()) / 2,
                    (SCENE_HEIGHT - rect.height()) / 2)
        item.setTransformOriginPoint(rect.center())
        item.setScale(0.85)
        item.setOpacity(0)
        item.show()
        self._banner_frame = 0
        self._banner_frames = max(1, round(duration / self.banner_timer.interval()))
        self.banner_timer.start()

    def show_banner(self, text: str, duration: int = 900) -> None:
        self.banner_pixmap_item.hide()
        self.banner_item.setPlainText(text)
        self._start_banner(self.banner_item, duration)

    def show_turn_banner(self, own_turn: bool, duration: int = 900) -> None:
        self.banner_item.hide()
        name = "your_turn" if own_turn else "opponent_turn"
        suffix = "dark" if self.theme == "light" else "light"
        pixmap = turn_pixmap(own_turn, self.theme).scaledToWidth(
            400, Qt.SmoothTransformation)
        self.banner_pixmap_item.set_layers([(pixmap, QPointF())])
        self.banner_pixmap_item.setProperty("assetName", f"{name}_{suffix}")
        self._start_banner(self.banner_pixmap_item, duration)

    def _advance_banner(self) -> None:
        if not self._banner_frames:
            self.hide_banner()
            return
        self._banner_frame += 1
        progress = self._banner_frame / self._banner_frames
        opacity = min(1, progress * 4) if progress < 0.75 else (1 - progress) * 4
        for item in (self.banner_item, self.banner_pixmap_item):
            item.setScale(0.85 + 0.15 * min(1, progress * 2))
            item.setOpacity(max(0, opacity))
        if progress >= 1:
            self.hide_banner()
            self.animations_settled.emit()  # 唤醒等待回合横幅的终局/交接检查

    def hide_banner(self) -> None:
        self.banner_timer.stop()
        self._banner_frame = self._banner_frames = 0
        self.banner_item.hide()
        self.banner_pixmap_item.hide()

    def show_opening_sequence(self, game, viewer: int) -> None:
        """按独立的渐现、保持、渐隐时长展示阵容与先后手。"""
        self.hide_banner()
        self._opening_game = game
        self._opening_viewer = viewer
        self._opening_stage_durations = {
            "preview": 500, "preview_hold": 1500,
            "preview_battle": 300, "preview_battle_hold": 1200, "preview_out": 500,
            "order": 500, "order_hold": 1000,
            "order_badge": 500, "order_badge_hold": 1000, "order_out": 500,
        }
        self.opening_background.setRect(self.sceneRect())
        from client.gui.app import THEMES
        self.opening_background.setBrush(QColor(THEMES[self.theme]["bg"]))
        self.opening_background.show()
        self.opening_item.set_layers([(
            opening.opening_preview_pixmap(
                game, viewer, round(self.layout_width), include_battle=False),
            QPointF())])
        self.opening_accent_item.set_layers([(
            opening.opening_battle_pixmap(round(self.layout_width)), QPointF())])
        self._set_opening_stage("preview")
        self.opening_timer.start()

    def _set_opening_stage(self, stage: str) -> None:
        self._opening_stage = stage
        self._opening_frame = 0
        self._opening_frames = max(1, round(
            self._opening_stage_durations[stage] / self.opening_timer.interval()))
        self.opening_item.show()
        self.opening_item.setOpacity(0 if stage in ("preview", "order") else 1)
        if stage in ("preview_battle", "preview_battle_hold", "preview_out",
                     "order_badge", "order_badge_hold", "order_out"):
            self.opening_accent_item.show()
            self.opening_accent_item.setOpacity(
                0 if stage in ("preview_battle", "order_badge") else 1)
        else:
            self.opening_accent_item.hide()
        if stage == "order":
            self.opening_item.set_layers([(
                opening.opening_order_pixmap(
                    self._opening_game, self._opening_viewer, round(self.layout_width),
                    include_badge=False),
                QPointF())])
        elif stage == "order_badge":
            self.opening_accent_item.set_layers([(
                opening.opening_order_badge_pixmap(
                    self._opening_game, self._opening_viewer, round(self.layout_width)),
                QPointF())])

    def _advance_opening(self) -> None:
        if self._opening_game is None:
            return
        if self._opening_frame < self._opening_frames:
            self._opening_frame += 1
            if self._opening_stage.endswith("_hold"):
                return
            progress = self._opening_frame / self._opening_frames
            fading_out = self._opening_stage in ("preview_out", "order_out")
            opacity = 1 - progress if fading_out else progress
            if self._opening_stage in ("preview", "order"):
                self.opening_item.setOpacity(opacity)
            else:
                self.opening_item.setOpacity(opacity if fading_out else 1)
                self.opening_accent_item.setOpacity(opacity)
            return
        next_stage = {
            "preview": "preview_hold",
            "preview_hold": "preview_battle",
            "preview_battle": "preview_battle_hold",
            "preview_battle_hold": "preview_out",
            "preview_out": "order",
            "order": "order_hold",
            "order_hold": "order_badge",
            "order_badge": "order_badge_hold",
            "order_badge_hold": "order_out",
        }.get(self._opening_stage)
        if next_stage is None:
            self.hide_opening()
            self.opening_finished.emit()
        else:
            self._set_opening_stage(next_stage)

    def hide_opening(self, *, start_queued: bool = True) -> None:
        self.opening_timer.stop()
        self._opening_stage = None
        self._opening_game = None
        self._opening_frame = self._opening_frames = 0
        self.opening_item.hide()
        self.opening_accent_item.hide()
        self.opening_background.hide()
        if start_queued:
            self._start_queued_visuals()

    def show_loading(self, prefix: str) -> None:
        self.loading.start(prefix)
        rect = self.loading_item.boundingRect()
        self.loading_item.setPos((self.layout_width - rect.width()) / 2,
                                 (SCENE_HEIGHT - rect.height()) / 2)
        self.loading_background.show()
        self.loading_item.show()

    def loading_tick(self) -> None:
        self._loading_done += 1
        self.loading.set_progress(self._loading_done, self._loading_total)
        self.loading.tick()

    def hide_loading(self) -> None:
        self.loading.stop()
        self.loading_item.hide()
        self.loading_background.hide()

    def add_control(self, widget, key: tuple, size=None):
        if size is not None:
            widget.setFixedSize(*size)
        widget.setAttribute(Qt.WA_TranslucentBackground)
        widget.setAutoFillBackground(False)
        if widget.inherits("QLabel"):
            widget.setStyleSheet(widget.styleSheet() + "background: transparent;")
        proxy = self.addWidget(widget)
        self._control_keys[proxy] = key
        proxy.setPos(layout_positions(scene_width=self.layout_width)[key])
        proxy.setZValue(60)
        return proxy

    def _hand_render_signature(self, card, revealed: bool, detail: dict,
                               owner_seat: int | None, own: bool,
                               status: str | None) -> tuple:
        appearance = instance_appearance(card, self.db) if revealed else None
        player = self.viewer if own else 1 - self.viewer
        cardback = None if revealed else self._cardback_name(player)
        return (
            card.id, revealed, status,
            json.dumps(detail, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            (appearance["frame_variant"], appearance["art_index"]) if appearance else None,
            cardback, seat_level_color(owner_seat), int(HAND_SIZE.height()), self.theme,
        )

    def _sync_hand_art(self, item: BattleCardItem, card, cdef, revealed: bool,
                       detail: dict, owner_seat: int | None, own: bool,
                       art_context: dict, *, invocation_names=None) -> None:
        status = hand_card_status(card, invocation_names=invocation_names)
        signature = self._hand_render_signature(
            card, revealed, detail, owner_seat, own, status)
        if getattr(item, "_render_signature", None) == signature:
            return
        height = int(HAND_SIZE.height())
        player = self.viewer if own else 1 - self.viewer
        pixmap = (card_pixmap(cdef, self.db, display=detail.get("render"),
                              level_color=seat_level_color(owner_seat), status=status,
                              cache_context=art_context, height=height,
                              appearance_source=card.appearance_source or card.origin_id)
                  if cdef is not None else self._cardback_pixmap(player))
        item.set_art(pixmap)
        item._render_signature = (
            signature if pixmap is not None and not pixmap.isNull() else None)

    def refresh_cardbacks(self) -> None:
        """设置页保存卡背后立即刷新当前对局，无需重建场景。"""
        for key, item in self.deck_backs.items():
            self._sync_deck_back(key, item)
        for key, item in self.cards.items():
            if key[0] == "hand" and not item.revealed:
                own = item.player == self.viewer
                card = next(card for card in self.game.state.players[item.player].hand
                            if card.uid == key[1])
                self._sync_hand_art(item, card, None, False, {}, None, own, {})
                item.update()

    def set_focus(self, items) -> None:
        """用带轮廓孔洞的暗色遮罩突出图元，其余画面统一压暗。"""
        path = QPainterPath()
        path.addRect(self.sceneRect().adjusted(0, -120, 0, 120))
        for item in items:
            rect = item.sceneBoundingRect()
            if isinstance(item, BattleCardItem) and item.pixmap is not None \
                    and not item.pixmap.isNull():
                image = item.pixmap.toImage().scaled(
                    rect.size().toSize(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                for y in range(image.height()):
                    run_start = -1
                    for x in range(image.width() + 1):
                        opaque = x < image.width() and image.pixelColor(x, y).alpha() > 0
                        if opaque and run_start < 0:
                            run_start = x
                        elif not opaque and run_start >= 0:
                            path.addRect(rect.left() + run_start, rect.top() + y,
                                         x - run_start, 1)
                            run_start = -1
                continue
            path.addRoundedRect(rect, 6, 6)
        path.setFillRule(Qt.OddEvenFill)
        self.focus_overlay.setPath(path)
        self.focus_overlay.show()

    def clear_focus(self) -> None:
        self.focus_overlay.hide()
        self.focus_overlay.setPath(QPainterPath())

    @property
    def visual_busy(self) -> bool:
        return bool(self._visual_animations or self._visual_queue or self._move_animations)

    def _sync_focus(self) -> None:
        if self.drag_controller.dragged:
            return
        if self.phase == "upgrade":
            items = [item for key, item in self.cards.items()
                     if key[0] == "shiki" and self.inputs_open and item.playable]
        elif self.legal_targets:
            items = []
            for ref in self.legal_targets:
                key = (("player", ref.player) if ref.shikigami is None
                       else ("shiki", ref.player, ref.shikigami))
                item = self.cards.get(key)
                if item is not None:
                    items.append(item)
        else:
            items = []
        if items:
            self.set_focus(items)
        else:
            self.clear_focus()
        self._sync_upgrade_badges()

    def _sync_upgrade_badges(self) -> None:
        for badge in self.upgrade_badges.values():
            self.removeItem(badge)
        self.upgrade_badges.clear()
        if self.phase != "upgrade" or not self.inputs_open:
            return
        player = self.game.state.players[self.viewer]
        for index in self.game.legal_upgrade_indices(self.viewer):
            target_level = player.shikigami[index].level + 1
            asset = (bwpdiy_root() / "assets" / "levels"
                     / f"level_{target_level}_{seat_level_color(index)}.png")
            pixmap = QPixmap(str(asset)).scaled(
                52, 52, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            badge = QGraphicsPixmapItem(pixmap)
            shiki = self.cards.get(("shiki", self.viewer, index))
            if shiki is None:
                continue
            badge.setPos(shiki.x() + (shiki.size.width() - pixmap.width()) / 2,
                         shiki.y() - pixmap.height() - 8)
            badge.setZValue(FOCUS_Z + 10)
            self.addItem(badge)
            self.upgrade_badges[index] = badge

    def focus_for_drag(self, source: BattleCardItem) -> None:
        # 只高亮需要选择的合法目标；牌库顶无目标拖拽不显示牌库区域遮罩。
        refs = list(source.legal_targets)
        if not refs and source.key[0] == "deck_top":
            self.clear_focus()
            return
        items = [source]
        for ref in refs:
            key = (("player", ref.player) if ref.shikigami is None
                   else ("shiki", ref.player, ref.shikigami))
            item = self.cards.get(key)
            if item is not None and item not in items:
                items.append(item)
        self.set_focus(items)

    def _stop_move_animation(self, item: BattleCardItem, *, refresh=True) -> None:
        for event in self._visual_queue:
            if event.get("v") == "_move" and event.get("item") is item:
                self._trace_visual("cancel", event)
        self._visual_queue[:] = [event for event in self._visual_queue
                                 if not (event.get("v") == "_move"
                                         and event.get("item") is item)]
        animation = self._move_animations.pop(item, None)
        if animation is not None:
            animation.stop()
            if animation in self._visual_animations:
                self._visual_animations.remove(animation)
            event = self._visual_events.pop(animation, {})
            if event.get("_central"):
                self._finish_hand_event(item, event)
            self._trace_visual("cancel", event)
            animation.deleteLater()
            self._start_queued_visuals()
            if refresh:
                self._refresh_all_art()

    def _animate_position(self, item: BattleCardItem, target: QPointF,
                          group=None, timeline_index=None, trace_id=None) -> None:
        self._visual_queue[:] = [event for event in self._visual_queue
                                 if not (event.get("v") == "_move"
                                         and event.get("item") is item)]
        start = QPointF(item.pos())
        if start == target and item not in self._move_animations:
            item.setPos(target)
            if trace_id is not None:
                self._trace_visual("skip", {"v": "_move", "item": item,
                                            "_t": timeline_index, "_trace": trace_id})
            return
        self._queue_or_start_visual(
            {"v": "_move", "item": item, "start": start, "target": QPointF(target),
             "g": group, "_t": timeline_index, "_trace": trace_id})

    def _start_move_event(self, event: dict) -> None:
        item = event["item"]
        item.show()
        animation = QPropertyAnimation(item, b"pos", self)
        animation.setDuration(180)
        animation.setEasingCurve(QEasingCurve.Linear)
        animation.setStartValue(event["start"])
        animation.setEndValue(event["target"])
        self._move_animations[item] = animation
        self._visual_animations.append(animation)
        self._visual_events[animation] = dict(event)
        animation.finished.connect(
            lambda item=item, animation=animation: self._finish_move_animation(item, animation))
        animation.start()

    def _finish_move_animation(self, item: BattleCardItem, animation) -> None:
        if self._move_animations.get(item) is animation:
            del self._move_animations[item]
            if animation in self._visual_animations:
                self._visual_animations.remove(animation)
            event = self._visual_events.pop(animation, {})
            if event.get("_central"):
                self._finish_hand_event(item, event)
            self._trace_visual("finish", event)
            animation.deleteLater()
            self._start_queued_visuals()
            self._refresh_all_art()

    def animate_card_use(self, uid: int, card_id: int, player: int,
                         response: bool = False, timeline_index: int | None = None) -> None:
        if response:
            self.play_visual_event({"v": "response", "p": player, "_t": timeline_index})
        self._queue_or_start_visual(
            {"v": "_card_use", "u": uid, "c": card_id, "p": player,
             "response": response, "_t": timeline_index})

    def _start_card_use_event(self, event: dict) -> None:
        uid, card_id, player = event["u"], event["c"], event["p"]
        cdef = self.db.cards[card_id]
        cached = self._hand_animation_cache.get(uid)
        if cached is None:
            source_pos = QPointF(
                self.layout_width - HAND_SIZE.width() - 1,
                ENEMY_HAND_Y if player != self.viewer else OWN_HAND_Y)
            source_pixmap = None
            source_size = QSizeF(HAND_SIZE)
            source_revealed = player == self.viewer
        else:
            source_pos, source_pixmap, source_size, source_revealed = cached
            source_pos = QPointF(source_pos)
            source_size = QSizeF(source_size)
        item = BattleCardItem(("card_use", uid), size=source_size)
        item.cdef = cdef
        item.player = player
        item.revealed = source_revealed
        item.text_color = QColor(self.text_color)
        if not source_revealed or source_pixmap is None or source_pixmap.isNull():
            source_pixmap = self._cardback_pixmap(player)
        item.set_art(source_pixmap)
        item.setAcceptedMouseButtons(Qt.NoButton)
        item.setZValue(DRAG_Z + 10)
        item.setPos(source_pos)
        item.setTransformOriginPoint(item.boundingRect().center())
        self.addItem(item)

        animation = QVariantAnimation(self)
        animation.setDuration(900)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        big_size = QSizeF(220, 312)
        instance = self.game._card_by_uid(uid) if self.game is not None else None
        appearance_source = (instance.appearance_source or instance.origin_id
                             if instance is not None else None)
        big_pixmap = card_pixmap(
            cdef, self.db, cache_context={}, height=int(round(big_size.height())),
            appearance_source=appearance_source)
        self._card_use_animations.append(animation)
        self._visual_animations.append(animation)
        self._visual_events[animation] = dict(event)
        self._card_use_items[animation] = item
        self._card_use_sources[animation] = {
            "source_pos": source_pos,
            "source_size": source_size,
            "big_pos": QPointF(
                70 if player == self.viewer else self.layout_width - 70 - big_size.width(),
                (SCENE_HEIGHT - big_size.height()) / 2),
            "big_size": big_size,
            "big_pixmap": big_pixmap,
            "flipped": False,
        }
        animation.valueChanged.connect(
            lambda value, animation=animation: self._update_card_use(animation, value))
        animation.finished.connect(
            lambda animation=animation: self._finish_card_use(animation))
        animation.start()

    def _update_card_use(self, animation, progress: float) -> None:
        item = self._card_use_items.get(animation)
        source = self._card_use_sources.get(animation)
        if item is None or source is None:
            return
        flip_end = 0.28
        if progress >= flip_end / 2 and not source["flipped"]:
            source["flipped"] = True
            item.revealed = True
            item.default_size = QSizeF(source["big_size"])
            if source["big_pixmap"] is not None and not source["big_pixmap"].isNull():
                item.set_art(source["big_pixmap"])
        item.setTransformOriginPoint(item.boundingRect().center())
        if progress < flip_end:
            flip = progress / flip_end
            target = source["big_pos"]
            item.setPos(source["source_pos"] + (target - source["source_pos"]) * flip)
            transform = QTransform()
            transform.scale(max(0.02, abs(1 - 2 * flip)), 1)
            item.setTransform(transform)
            item.setOpacity(1)
        else:
            item.setPos(source["big_pos"])
            item.setTransform(QTransform())
            item.setOpacity(1 if progress < 0.75 else max(0, (1 - progress) / 0.25))

    def _finish_card_use(self, animation) -> None:
        if animation not in self._card_use_items:
            return
        self._card_use_animations.remove(animation)
        if animation in self._visual_animations:
            self._visual_animations.remove(animation)
        event = self._visual_events.pop(animation, {})
        self._trace_visual("finish", event)
        item = self._card_use_items.pop(animation)
        self._card_use_sources.pop(animation, None)
        if item.scene() is self:
            self.removeItem(item)
        animation.deleteLater()
        self._start_queued_visuals()
        self._refresh_all_art()

    def defeat_countdown_hidden(self, player: int, index: int) -> bool:
        return (player, index) in self._defeat_visuals

    @staticmethod
    def _visual_target_key(event: dict) -> tuple:
        kind = event.get("v")
        if kind == "response":
            return ("scene",)
        if kind == "_move":
            return event["item"].key
        if kind == "_card_use":
            return ("card_use", event["u"])
        if kind == "hand":
            return ("hand", event["u"])
        player = int(event.get("p", 0))
        index = event.get("s")
        return ("shiki", player, index) if index is not None else ("player", player)

    def _animation_can_start(self, event: dict) -> bool:
        if self._opening_stage is not None and event.get("v") == "upgrade":
            return False
        target = self._visual_target_key(event)
        active = list(self._visual_events.values())
        if any(self._visual_target_key(current) == target for current in active):
            return False
        if not active:
            return True
        group = event.get("g")
        return group is not None and all(current.get("g") == group for current in active)

    def _trace_visual(self, stage: str, event: dict) -> None:
        _LOGGER.debug(
            "动画追踪 id=%s stage=%s timeline=%s kind=%s group=%s target=%s "
            "amount=%s dice=%s queued=%d active=%d",
            event.get("_trace"), stage, event.get("_t"), event.get("v"),
            event.get("g"), self._visual_target_key(event), event.get("amount"),
            event.get("dice"), len(self._visual_queue), len(self._visual_animations))

    def _start_traced_visual(self, event: dict) -> None:
        if self._opening_stage is not None and event.get("v") == "upgrade":
            self._trace_visual("wait", event)
            self._visual_queue.append(event)
            return  # 开局升级须等阵容与先后手遮罩结束，其他事件保持原有时序
        stage = "delegate" if event.get("v") in ("move", "hand") else "start"
        self._trace_visual(stage, event)
        self._start_visual_event(event)

    def _queue_or_start_visual(self, event: dict) -> None:
        event = dict(event)
        if event.get("_trace") is None:
            self._visual_trace_seq += 1
            event["_trace"] = self._visual_trace_seq
        if self._animation_can_start(event):
            self._start_traced_visual(event)
        else:
            self._trace_visual("wait", event)
            self._visual_queue.append(event)

    def _start_queued_visuals(self) -> None:
        """默认全局 FIFO；同组事件可越过其他组的等待项并行播放。"""
        index = 0
        while index < len(self._visual_queue):
            event = self._visual_queue[index]
            if not self._animation_can_start(event):
                index += 1
                continue
            self._visual_queue.pop(index)
            self._start_traced_visual(event)

    @staticmethod
    def order_visual_entries(entries: list[dict]) -> list[dict]:
        uses = {entry.get("u") for entry in entries if entry.get("k") == "a"}
        awakened = {}
        for entry in entries:
            uid = entry.get("awaken")
            if entry.get("v") == "stat" and uid in uses:
                if uid not in awakened:
                    awakened[uid] = dict(entry)
                else:
                    awakened[uid]["r"] = entry["r"]
        if not awakened:
            return list(entries)
        awakened_uids = set(awakened)
        ordered = []
        for entry in entries:
            if entry.get("v") == "stat" and entry.get("awaken") in awakened_uids:
                continue
            ordered.append(entry)
            uid = entry.get("u") if entry.get("k") == "a" else None
            if uid in awakened:
                ordered.append(awakened.pop(uid))
        return ordered

    def play_visual_event(self, event: dict) -> None:
        kind = event.get("v")
        if kind not in ("defeated", "luck", "luck_dice", "luck_reroll", "luck_result",
                        "heal", "damage", "immune", "response", "upgrade", "move",
                        "assault", "stat", "countdown", "countdown_proc", "revive", "hand",
                        "deck", "reveal", "field", "invocation_clear", "faction"):
            return
        if kind == "response" and int(event.get("p", -1)) == self.viewer:
            return  # 仅提示对方响应
        if kind == "luck_result" and bool(event.get("success")) == bool(event.get("on_fail")):
            return  # 成功生效只显示大吉；失败生效只显示大凶，另一分支不显示字样
        events = ([dict(event, v="luck_dice"), dict(event, v="luck_result")]
                  if kind == "luck" else [event])
        for current in events:
            self._queue_or_start_visual(current)

    def _hand_event_target(self, event: dict, item: BattleCardItem,
                           card_positions: dict) -> QPointF:
        """敌方的入手落点固定为末张，避免暴露实际手牌排列信息。"""
        player = int(event.get("p", self.viewer))
        key = ("hand", event["u"])
        position = card_positions.get(key, QPointF())
        if player != self.viewer:
            candidates = [candidate for candidate in card_positions
                          if candidate[0] == "hand"
                          and any(card.uid == candidate[1]
                                  for card in self.game.state.players[player].hand)]
            if candidates:
                position = card_positions[max(candidates, key=lambda candidate:
                                               card_positions[candidate].x())]
        return position + QPointF(item.default_size.width() - item.size.width(), 0)

    def _start_hand_event(self, event: dict) -> None:
        player = int(event.get("p", self.viewer))
        uid = event["u"]
        burst = bool(event.get("burst"))
        item = self.cards.get(("hand", uid))
        if item is None and burst:
            card = self.game._card_by_uid(uid)
            cdef = (self.db.cards.get(event.get("c"))
                    if player == self.viewer or event.get("pub") else None)
            item = BattleCardItem(("hand", uid))
            item.player = player
            item.uid = uid
            item.payload = card
            item.cdef = cdef
            item.revealed = cdef is not None
            item.default_size = QSizeF(HAND_SIZE)
            pixmap = (card_pixmap(
                cdef, self.db, height=int(HAND_SIZE.height()),
                status=(hand_card_status(card, invocation_names=event.get("inv", []))
                        if card is not None else None))
                      if cdef is not None else self._cardback_pixmap(player))
            item.set_art(pixmap)
            self.cards[("hand", uid)] = item
            self.addItem(item)
        if (item is None or self.game is None
                or (not burst and uid not in {
                    card.uid for card in self.game.state.players[player].hand})):
            self._trace_visual("skip", event)
            return
        card_positions = self._hand_animation_layouts.get(uid)
        if card_positions is None:
            card_positions = layout_positions(
                self.game, self.viewer, scene_width=self.layout_width)
        target = self._hand_event_target(event, item, card_positions)
        final_size = QSizeF(item.default_size)
        final_pixmap = item.pixmap
        final_cdef = item.cdef
        final_revealed = item.revealed
        reason = event.get("reason")
        if reason not in ("draw", "generate"):
            if event.get("from") == "deck":
                backs = [back for key, back in self.deck_backs.items() if key[1] == player]
                if backs:
                    item.setPos(max(backs, key=lambda back: back.zValue()).pos())
                else:
                    index = 0 if player == self.viewer else 2
                    source = layout_positions(scene_width=self.layout_width)[
                        ("deck_back", player, index)]
                    item.setPos(source)
            else:
                source = self.cards.get(("player", player))
                if source is not None:
                    item.setPos(source.pos())
            item.show()
            group = event.get("g") if event.get("g") is not None else ("hand_reflow", uid)
            self._animate_position(item, target, group=group,
                                   timeline_index=event.get("_t"),
                                   trace_id=event.get("_trace"))
            for key, other in self.cards.items():
                if (key[0] != "hand" or other is item or not other.isVisible()
                        or key not in card_positions):
                    continue
                other_target = card_positions[key] + QPointF(
                    other.default_size.width() - other.size.width(), 0)
                self._animate_position(other, other_target, group=group)
            self._start_queued_visuals()
            return

        center = center_hand_position(self.layout_width)
        if reason == "draw":
            backs = [back for key, back in self.deck_backs.items() if key[1] == player]
            if backs:
                source = max(backs, key=lambda back: back.zValue()).pos()
            else:
                index = 0 if player == self.viewer else 2
                source = layout_positions(scene_width=self.layout_width)[
                    ("deck_back", player, index)]
            item.setPos(source)
            item.setOpacity(1)
        else:
            source = QPointF(center)
            item.setPos(center)
            item.setOpacity(0)
        if player == self.viewer:
            center_pixmap = final_pixmap
        elif event.get("pub") and event.get("c") is not None:
            card = self.game._card_by_uid(uid)
            center_pixmap = card_pixmap(
                self.db.cards[event["c"]], self.db,
                height=int(CENTER_HAND_SIZE.height()),
                status=(hand_card_status(card, invocation_names=event.get("inv", []))
                        if card is not None else None),
                appearance_source=(card.appearance_source or card.origin_id)
                if card is not None else None)
        else:
            center_pixmap = self._cardback_pixmap(player)
        item.default_size = QSizeF(CENTER_HAND_SIZE)
        item.set_art(center_pixmap)
        item.show()
        hold = (0 if reason == "generate" and player != self.viewer
                and not event.get("pub") else HAND_HOLD_DURATION)
        duration = HAND_FADE_DURATION + hold + HAND_FADE_DURATION
        animation = QVariantAnimation(self)
        animation.setDuration(duration)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        group = event.get("g") if event.get("g") is not None else ("hand_reflow", uid)
        visual = dict(
            event, g=group, _central=True, _source=source, _center=center, _target=target,
            _duration=duration, _hold=hold, _final_size=final_size,
            _final_pixmap=final_pixmap, _final_cdef=final_cdef,
            _final_revealed=final_revealed)
        self._move_animations[item] = animation
        self._visual_animations.append(animation)
        self._visual_events[animation] = visual
        animation.valueChanged.connect(
            lambda progress, item=item, animation=animation:
            self._update_hand_event(item, animation, progress))
        animation.finished.connect(
            lambda item=item, animation=animation: self._finish_move_animation(item, animation))
        animation.start()
        for key, other in self.cards.items():
            if (key[0] != "hand" or other is item or not other.isVisible()
                    or key not in card_positions):
                continue
            other_target = card_positions[key] + QPointF(
                other.default_size.width() - other.size.width(), 0)
            self._animate_position(other, other_target, group=group)

    def _update_hand_event(self, item: BattleCardItem, animation, progress: float) -> None:
        event = self._visual_events.get(animation, {})
        if not event or progress is None:
            return
        elapsed = progress * event["_duration"]
        source, center, target = event["_source"], event["_center"], event["_target"]
        hold = event["_hold"]
        if elapsed < HAND_FADE_DURATION:
            ratio = elapsed / HAND_FADE_DURATION
            if event.get("reason") == "draw" or event.get("v") == "reveal":
                item.setPos(source + (center - source) * ratio)
            else:
                item.setPos(center)
                item.setOpacity(ratio)
            return
        if elapsed < HAND_FADE_DURATION + hold:
            item.setPos(center)
            item.setOpacity(1)
            return
        remaining = event["_duration"] - HAND_FADE_DURATION - hold
        ratio = 1 if remaining <= 0 else (elapsed - HAND_FADE_DURATION - hold) / remaining
        if event.get("burst"):
            item.setPos(center)
            item.setOpacity(max(0, 1 - ratio))
        else:
            item.setOpacity(1)
            item.setPos(center + (target - center) * ratio)

    def _start_deck_event(self, event: dict) -> None:
        """置库从中央渐现后移入牌库；展示从牌库移到中央，停留后返回。"""
        player = int(event.get("p", self.viewer))
        reveal = event.get("v") == "reveal"
        card = self.game._card_by_uid(event["u"])
        cdef = (self.db.cards.get(event.get("c"))
                if player == self.viewer or event.get("pub") else None)
        item = BattleCardItem(("deck_reveal" if reveal else "deck_move", event["u"]),
                              size=CENTER_HAND_SIZE)
        item.player = player
        item.uid = event["u"]
        item.cdef = cdef
        item.revealed = cdef is not None
        pixmap = (card_pixmap(
            cdef, self.db, height=int(CENTER_HAND_SIZE.height()),
            status=(hand_card_status(card, invocation_names=event.get("inv", []))
                    if card is not None else None),
            appearance_source=(card.appearance_source or card.origin_id)
            if card is not None else None) if cdef is not None
                  else self._cardback_pixmap(player))
        item.set_art(pixmap)
        center = center_hand_position(self.layout_width)
        backs = [back for key, back in self.deck_backs.items() if key[1] == player]
        if backs:
            target = max(backs, key=lambda back: back.zValue()).pos()
        else:
            index = 0 if player == self.viewer else 2
            target = layout_positions(scene_width=self.layout_width)[
                ("deck_back", player, index)]
        item.setPos(target if reveal else center)
        item.setOpacity(1 if reveal else 0)
        self.addItem(item)
        hold = HAND_HOLD_DURATION if player == self.viewer or event.get("pub") else 0
        duration = HAND_FADE_DURATION + hold + HAND_FADE_DURATION
        animation = QVariantAnimation(self)
        animation.setDuration(duration)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        visual = dict(
            event, _central=True, _source=target if reveal else center,
            _center=center, _target=target,
            _duration=duration, _hold=hold, _final_size=QSizeF(CENTER_HAND_SIZE),
            _final_pixmap=pixmap, _final_cdef=cdef, _final_revealed=item.revealed)
        self._move_animations[item] = animation
        self._visual_animations.append(animation)
        self._visual_events[animation] = visual
        animation.valueChanged.connect(
            lambda progress, item=item, animation=animation:
            self._update_hand_event(item, animation, progress))
        animation.finished.connect(
            lambda item=item, animation=animation: self._finish_move_animation(item, animation))
        animation.start()

    def _finish_hand_event(self, item: BattleCardItem, event: dict) -> None:
        if event.get("v") in ("deck", "reveal"):
            if item.scene() is self:
                self.removeItem(item)
            return
        if event.get("burst"):
            self.cards.pop(("hand", event["u"]), None)
            if item.scene() is self:
                self.removeItem(item)
            return
        item.default_size = QSizeF(event["_final_size"])
        item.set_art(event["_final_pixmap"])
        item.cdef = event["_final_cdef"]
        item.revealed = event["_final_revealed"]
        item.setOpacity(1)
        item.setPos(event["_target"])
        item.update()

    def _start_visual_event(self, event: dict) -> None:
        kind = event.get("v")
        if kind == "hand":
            self._start_hand_event(event)
            return
        if kind in ("deck", "reveal"):
            self._start_deck_event(event)
            return
        if kind == "field":
            item = next((item for key, item in self.cards.items()
                         if key[0] == "field" and getattr(item, "uid", None) == event.get("u")),
                        None)
            if item is not None:
                field = item.payload
                intensity = int(event["new"])
                render_field = field.model_copy(update={"intensity": intensity})
                pixmap = field_pixmap(
                    render_field, self.db, cache_context={}, height=int(item.size.height()))
                item.set_art(pixmap)
                item.field_intensity = intensity
                item._render_signature = (
                    (field.card.uid, field.card.id, intensity,
                     field.card.appearance_source, field.card.origin_id)
                    if pixmap is not None and not pixmap.isNull() else None)
                item.update()
            return
        if kind == "invocation_clear":
            hand = self.cards.get(("hand", event.get("u")))
            refresh = getattr(hand, "_hand_refresh", None)
            if hand is not None and refresh is not None:
                self._sync_hand_art(hand, *refresh, {})
                hand.update()
            return
        if kind in ("stat", "countdown", "countdown_proc", "revive"):
            player = int(event.get("p", self.viewer))
            index = event.get("s")
            snapshot = event.get("r") or {}
            if index is None:
                target = self.cards.get(("player", player))
                if target is not None:
                    current = self.game.state.players[player]
                    target.health = snapshot.get("health", current.health)
                    target.max_health = snapshot.get("max_health", current.max_health)
                    target.shield = snapshot.get("shield", current.shield)
                    target.orb = snapshot.get("orb", current.orb)
                    target.orb_display_count = snapshot.get(
                        "orb_display_count", min(4, max(2, target.orb)))
                    target.assaults_left = snapshot.get("assaults_left", current.assaults_left)
                    target.inspire_power = snapshot.get(
                        "inspire_power", sum(b.get("power", 0) for b in current.assault_boosts))
                    target.inspire_shield = snapshot.get(
                        "inspire_shield", sum(b.get("shield", 0) for b in current.assault_boosts))
                    target.assault_keyword = snapshot.get(
                        "assault_keyword", current.ext.get("boost_keyword"))
                    target.health_color = (
                        "red" if target.health < target.max_health
                        else "green" if target.max_health > 30 else "white")
                    target.update()
            else:
                target = self.cards.get(("shiki", player, index))
                self._refresh_defeated_entity(player, index, snapshot=event.get("r"))
            item = BattleVisualItem()
            item.setProperty("assetName", kind)
            if target is not None:
                item.setPos(target.sceneBoundingRect().center())
            item.setZValue(DRAG_Z + 15)
            item.setOpacity(0)
            self.addItem(item)
            animation = QVariantAnimation(self)
            animation.setDuration(200)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            self._visual_animations.append(animation)
            self._visual_items[animation] = item
            self._visual_events[animation] = dict(event)
            animation.valueChanged.connect(
                lambda value, animation=animation: self._update_visual(animation, value))
            animation.finished.connect(
                lambda animation=animation: self._finish_visual(animation))
            animation.start()
            return
        if kind == "assault":
            image = ui_pixmap("assault/出击.png")
            player = int(event.get("p", self.viewer))
            x = 70 if player == self.viewer else self.layout_width - 70 - image.width()
            item = BattleVisualItem([(image, QPointF(-image.width() / 2,
                                                     -image.height() / 2))])
            item.setProperty("assetName", kind)
            item.setPos(x + image.width() / 2, SCENE_HEIGHT / 2)
            item.setZValue(DRAG_Z + 15)
            item.setOpacity(0)
            self.addItem(item)
            animation = QVariantAnimation(self)
            animation.setDuration(900)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            self._visual_animations.append(animation)
            self._visual_items[animation] = item
            self._visual_events[animation] = dict(event)
            animation.valueChanged.connect(
                lambda value, animation=animation: self._update_visual(animation, value))
            animation.finished.connect(
                lambda animation=animation: self._finish_visual(animation))
            animation.start()
            return
        if kind == "move":
            player = int(event.get("p", self.viewer))
            index = int(event.get("s", 0))
            item = self.cards.get(("shiki", player, index))
            if item is not None:
                positions = layout_positions(
                    self.game, self.viewer, scene_width=self.layout_width)
                target = positions.get(
                    ("shiki", player, index),
                    combat_position(self.layout_width, player != self.viewer))
                if event.get("zone") == "combat":
                    target = combat_position(self.layout_width, player != self.viewer)
                # 零距离进场也会被 _animate_position 跳过；先显示新召唤物图元。
                item.show()
                self._animate_position(item, target, group=event.get("g"),
                                       timeline_index=event.get("_t"),
                                       trace_id=event.get("_trace"))
            else:
                self._trace_visual("skip", event)
            return
        if kind == "_move":
            self._start_move_event(event)
            return
        if kind == "_card_use":
            self._start_card_use_event(event)
            return
        player = int(event.get("p", self.viewer))
        index = event.get("s")
        target_key = (("shiki", player, index) if index is not None
                      else ("player", player))
        target = self.cards.get(target_key)
        if kind == "response":
            center = self.sceneRect().center()
        elif target is None:
            self._trace_visual("skip", event)
            return
        else:
            center = target.sceneBoundingRect().center()
        if kind == "defeated":
            key = (player, int(index))
            self._defeat_visuals.add(key)
            self._refresh_defeated_entity(*key, snapshot=event.get("r"))
        if kind in ("defeated", "immune"):
            asset = ("defeat_" + (load_gui_settings()["defeated_variant"] or "rose")
                     if kind == "defeated" else "immune")
            word = ui_pixmap(f"animations/{asset}.png").scaled(
                160, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            lift = 12 if kind == "defeated" else 0
            layers = [(word, QPointF(-word.width() / 2, -word.height() / 2 - lift))]
        elif kind == "response":
            left = ui_pixmap("animations/response_1.png").scaled(
                220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            right = ui_pixmap("animations/response_2.png").scaled(
                220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            layers = [(left, QPointF(-left.width(), -left.height() / 2)),
                      (right, QPointF(0, -right.height() / 2))]
        elif kind == "faction":
            code = {"红莲": "red", "紫岩": "purple", "青岚": "blue", "苍叶": "green"}.get(
                event.get("new"), "red")
            word = ui_pixmap(f"factions/{code}_2.png").scaled(
                128, 128, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            layers = [(word, QPointF(-word.width() / 2, -word.height() / 2))]
        elif kind == "upgrade":
            color = load_gui_settings()["upgrade_variant"] or "yellow"
            word = ui_pixmap(f"animations/up_{color}.png").scaled(
                96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            layers = [(word, QPointF(-word.width() / 2,
                                     -target.size.height() / 2 - word.height() - 8))]
        elif kind == "damage":
            background = ui_pixmap("numbers/damage_background.png").scaledToWidth(
                180, Qt.SmoothTransformation)
            number = damage_number_pixmap(
                int(event.get("amount", 0)), max_width=round(background.width() * 0.85))
            layers = [(background, QPointF(-background.width() / 2,
                                           -background.height() / 2)),
                      (number, QPointF(-number.width() / 2, -number.height() / 2))]
        elif kind == "heal":
            number = heal_number_pixmap(int(event.get("amount", 0))).scaledToHeight(
                72, Qt.SmoothTransformation)
            layers = [(number, QPointF(-number.width() / 2, -number.height() / 2))]
        elif kind == "luck_dice":
            dice = dice_face(int(event.get("dice", 1))).scaled(
                96, 96, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            layers = [(dice, QPointF(-dice.width() / 2, -dice.height() / 2))]
        else:
            result_name = ("dice_reroll" if kind == "luck_reroll" else
                           "dice_successful" if event.get("success") else "dice_unsuccessful")
            result = ui_pixmap(f"animations/{result_name}.png").scaled(
                180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            layers = [(result, QPointF(-result.width() / 2, -result.height() / 2 - 12))]
        item = BattleVisualItem(layers)
        item.setProperty("assetName", f"faction_{code}_2" if kind == "faction" else kind)
        item.setPos(center)
        item.setZValue(DRAG_Z + 15)
        item.setOpacity(0)
        self.addItem(item)
        animation = QVariantAnimation(self)
        animation.setDuration(2000 if kind == "faction" else 650)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        self._visual_animations.append(animation)
        self._visual_items[animation] = item
        self._visual_events[animation] = dict(event)
        animation.valueChanged.connect(
            lambda value, animation=animation: self._update_visual(animation, value))
        animation.finished.connect(
            lambda animation=animation: self._finish_visual(animation))
        animation.start()

    def _update_visual(self, animation, progress: float) -> None:
        item = self._visual_items.get(animation)
        if item is not None:
            item.setOpacity(min(1, progress * 4) if progress < 0.75
                            else max(0, (1 - progress) * 4))

    def _finish_visual(self, animation) -> None:
        if animation not in self._visual_items:
            return
        self._visual_animations.remove(animation)
        item = self._visual_items.pop(animation)
        event = self._visual_events.pop(animation, {})
        self._trace_visual("finish", event)
        if event.get("v") == "defeated":
            key = (int(event.get("p", 0)), int(event.get("s", 0)))
            self._defeat_visuals.discard(key)
            self._refresh_defeated_entity(*key, snapshot=event.get("r"))
            shiki = self.game.state.players[key[0]].shikigami[key[1]]
            if shiki.despawned:
                # 召唤物气绝动画结束即离场，不保留“气绝时间无限”的小卡。
                card_key = ("shiki", *key)
                card = self.cards.pop(card_key, None)
                if card is not None:
                    self.removeItem(card)
        if event.get("v") == "damage" and event.get("u") is not None:
            # 梦魇：入手快照标记保留到该牌伤害动画结束，再按当前实例状态重绘
            hand = self.cards.get(("hand", event["u"]))
            refresh = getattr(hand, "_hand_refresh", None)
            if hand is not None and refresh is not None:
                self._sync_hand_art(hand, *refresh, {})
        if item.scene() is self:
            self.removeItem(item)
        animation.deleteLater()
        self._start_queued_visuals()
        self._refresh_all_art()

    def _refresh_defeated_entity(self, player: int, index: int,
                                 snapshot: dict | None = None) -> None:
        item = self.cards.get(("shiki", player, index))
        if item is None or self.game is None:
            return
        shiki = self.game.state.players[player].shikigami[index]
        form_id = (snapshot["form"] if snapshot is not None and "form" in snapshot
                   else shiki.form.id if shiki.form is not None else None)
        form = self.db.cards[form_id] if form_id is not None else None
        item.keywords = list((snapshot or {}).get("keywords", item.keywords))
        item.border_color = (
            "blue" if self.game.state.phase == "battle" and any(keyword in item.keywords for keyword in ("haste", "permanent_haste"))
            else "yellow")
        appearance_source = (
            snapshot.get("appearance_source")
            if snapshot is not None and "appearance_source" in snapshot
            else (shiki.form.appearance_source or shiki.form.origin_id)
            if shiki.form is not None else None)
        item.set_art(entity_pixmap(
            shiki, self.db, seat=index, form=form, cache_context={}, height=210,
            show_defeated_countdown=not self.defeat_countdown_hidden(player, index),
            snapshot=snapshot, appearance_source=appearance_source))
        item._render_signature = None
        item.update()

    def _sync_entity_art(self, item: BattleCardItem, shiki, seat: int, form,
                         art_context: dict) -> None:
        show_defeated_countdown = not self.defeat_countdown_hidden(item.player, seat)
        appearance = entity_appearance(shiki, self.db)
        signature = _entity_render_signature(
            shiki, form, seat, show_defeated_countdown, self.theme) + (
                appearance["frame_variant"], appearance["art_index"])
        if getattr(item, "_render_signature", None) == signature:
            return
        appearance_source = ((shiki.form.appearance_source or shiki.form.origin_id)
                             if shiki.form is not None else None)
        pixmap = entity_pixmap(
            shiki, self.db, seat=seat, form=form, cache_context=art_context, height=210,
            show_defeated_countdown=show_defeated_countdown,
            appearance_source=appearance_source)
        item.set_art(pixmap)
        item._render_signature = (
            signature if pixmap is not None and not pixmap.isNull() else None)

    def _refresh_all_art(self) -> None:
        """动画队列清空后统一更新数值与卡图，避免结算状态抢先显示。"""
        if (self.game is None or self._visual_animations or self._visual_queue
                or self._move_animations):
            return
        if self.final_art_blocked:
            self.animations_settled.emit()  # 仍需通知热坐进入交接，但不提前刷新终值
            return
        art_context = {}
        for pi, player in enumerate(self.game.state.players):
            player_item = self.cards.get(("player", pi))
            if player_item is not None:
                player_item.health = player.health
                player_item.max_health = player.max_health
                player_item.shield = player.shield
                player_item.orb = min(4, player.orb)
                player_item.assaults_left = player.assaults_left
                player_item.inspire_power = sum(
                    boost.get("power", 0) for boost in player.assault_boosts)
                player_item.inspire_shield = sum(
                    boost.get("shield", 0) for boost in player.assault_boosts)
                player_item.assault_keyword = player.ext.get("boost_keyword")
                player_item.health_color = self._player_health_color(player)
                player_item.update()
            for index, shiki in enumerate(player.shikigami):
                if shiki.despawned:
                    continue
                item = self.cards.get(("shiki", pi, index))
                if item is None:
                    continue
                form = self.db.cards[shiki.form.id] if shiki.form is not None else None
                item.keywords = list(shiki.keywords + shiki.one_shot_keywords
                                     + shiki.perm_keywords)
                item.border_color = (
                    "blue" if self.game.state.phase == "battle" and any(keyword in item.keywords for keyword in ("haste", "permanent_haste"))
                    else "yellow")
                self._sync_entity_art(item, shiki, index, form, art_context)
                item.update()
        self._sync_focus()
        self.animations_settled.emit()

    def reset_animations(self, *, clear_cards: bool = False) -> None:
        for event in (*self._visual_events.values(), *self._visual_queue):
            self._trace_visual("cancel", event)
        self.hide_opening(start_queued=False)
        for item, animation in list(self._move_animations.items()):
            event = self._visual_events.get(animation, {})
            if event.get("_central"):
                self._finish_hand_event(item, event)
        for animation in self._move_animations.values():
            animation.stop()
            animation.deleteLater()
        self._move_animations.clear()
        for animation in self._card_use_animations:
            animation.stop()
            animation.deleteLater()
        self._card_use_animations.clear()
        for item in self._card_use_items.values():
            if item.scene() is self:
                self.removeItem(item)
        self._card_use_items.clear()
        self._card_use_sources.clear()
        for animation in self._visual_animations:
            animation.stop()
            animation.deleteLater()
        self._visual_animations.clear()
        for item in self._visual_items.values():
            if item.scene() is self:
                self.removeItem(item)
        self._visual_items.clear()
        self._visual_events.clear()
        self._visual_queue.clear()
        if clear_cards:
            for item in (*self.cards.values(), *self.deck_backs.values()):
                if item.scene() is self:
                    self.removeItem(item)
            self.cards.clear()
            self.deck_backs.clear()
        for item in (*self.cards.values(), *self.deck_backs.values()):
            item._render_signature = None
        for key, item in self.cards.items():
            if key[0] == "hand":
                item.show()
        self._defeat_visuals.clear()
        self._hand_animation_cache.clear()
        self._animation_timeline = None
        self.inputs_open = False
        self.enemy_cardback = None
        self.game = None

    def clear_hands(self) -> None:
        self.drag_controller.cancel()
        self.reset_animations()
        for key, item in list(self.cards.items()):
            if key[0] == "hand":
                self.removeItem(item)
                del self.cards[key]

    @staticmethod
    def _player_health_color(player) -> str:
        if player.health < player.max_health:
            return "red"
        return "green" if player.max_health > 30 else "white"

    def sync_state(self, game, viewer, hand_info, inputs_open,
                   pending_entries=None, play_pending=True) -> None:
        previous_game = self.game
        preserve_drag = self.drag_controller.dragged and viewer == self.viewer
        if previous_game is not None and viewer != self.viewer:
            self.reset_animations()
            previous_game = None
        previous_timeline = self._animation_timeline
        timeline = game.state.timeline
        if pending_entries is not None:
            online_entries = list(pending_entries)
        else:
            online_entries = []
            if (previous_game is not None and previous_game is not game
                    and previous_timeline is not None
                    and timeline[:len(previous_timeline)] == previous_timeline):
                online_entries = timeline[len(previous_timeline):]
        timeline_indexes = {id(entry): index for index, entry in enumerate(timeline)}
        online_entries = [dict(entry, _t=timeline_indexes.get(id(entry), entry.get("_t")))
                          for entry in online_entries]
        online_entries = self.order_visual_entries(online_entries)
        if game.state.winner is not None:
            loser = 1 - game.state.winner if game.state.winner in (0, 1) else None
            terminal = next((index for index in range(len(online_entries) - 1, -1, -1)
                             if online_entries[index].get("v") == "damage"
                             and online_entries[index].get("s") is None
                             and (loser is None or online_entries[index].get("p") == loser)),
                            None)
            online_entries = (online_entries[:terminal + 1]
                              if terminal is not None else [])
        animation_entries = pending_entries if pending_entries is not None else online_entries
        structured_moves = {(entry["p"], entry["s"]): entry.get("zone")
                            for entry in animation_entries if entry.get("v") == "move"}
        pending_stat_snapshots = {}
        pending_field_intensity = {}
        for entry in animation_entries:
            if entry.get("v") == "stat":
                pending_stat_snapshots.setdefault(
                    (entry.get("p"), entry.get("s")), entry.get("r") or {})
            elif entry.get("v") == "field":
                pending_field_intensity.setdefault(entry.get("u"), entry.get("old"))
        pending_hand = {entry["u"]: entry for entry in animation_entries
                        if entry.get("k") == "v" and entry.get("v") == "hand"}
        # 灵咒效果产生的后续同步不再携带原 hand 条目；活动/排队快照须一直保留到
        # invocation_clear（或既有伤害完成入口），不能按已移除的实例终值提前重绘。
        for visual in [*self._visual_queue, *self._visual_events.values()]:
            if visual.get("v") == "hand" and visual.get("inv"):
                pending_hand.setdefault(visual["u"], visual)
        pending_removed_fields = {
            entry["u"] for entry in animation_entries
            if entry.get("v") == "field" and entry.get("new") == 0}
        pending_removed_fields |= {
            event["u"] for event in self._visual_events.values()
            if event.get("v") == "field" and event.get("new") == 0}
        # 终态已移除的幻境仍按上一份可见队列保留到归零动画结束；也避免热坐交接前
        # 用对方回合开始后的终态重排队列。重连没有旧图元时直接采用服务端终态。
        display_fields = {}
        for pi, player in enumerate(game.state.players):
            previous_items = sorted(
                (item for key, item in self.cards.items()
                 if key[0] == "field" and key[1] == pi
                 and getattr(item.payload, "card", None) is not None),
                key=lambda item: item.index)
            if previous_items and pending_removed_fields:
                current_uids = {field.card.uid for field in player.fields}
                fields = [item.payload for item in previous_items
                          if item.payload.card.uid in current_uids
                          or item.payload.card.uid in pending_removed_fields]
                known = {field.card.uid for field in fields}
                fields.extend(field for field in player.fields
                              if field.card.uid not in known)
                display_fields[pi] = fields
            else:
                display_fields[pi] = list(player.fields)
        # 队列统一由当前幻境与永久能力组成；能力按首次进场顺序位于队尾。
        display_queue = {
            pi: ([("field", field) for field in display_fields[pi]]
                 + [("ability", entry) for entry in sorted(
                     player.ability_displays, key=lambda entry: entry["seq"])])
            for pi, player in enumerate(game.state.players)
        }
        defer_art = bool(animation_entries or self.visual_busy or preserve_drag)
        self._animation_timeline = list(timeline)
        self.game = game
        self.phase = game.state.phase
        self.viewer = viewer
        self.inputs_open = inputs_open
        self.game_over = game.state.winner is not None
        if not preserve_drag:
            self.drag_controller.cancel()
        previous_pending = (getattr(self, "_hand_animation_layouts", {})
                            if self.visual_busy else {})
        excluded = set(previous_pending) | set(pending_hand)
        positions = layout_positions(game, viewer, scene_width=self.layout_width,
                                     excluded_hand=excluded)
        for pi, entries in display_queue.items():
            for index in range(min(5, len(entries))):
                # 只有真实队首幻境使用大卡槽；无幻境时能力仍为小卡槽。
                size = FIELD_HEAD_SIZE if index == 0 and entries[index][0] == "field" \
                    else FIELD_SIZE
                positions[("field", pi, index)] = field_queue_layout(
                    pi, viewer, index, size, size)
        # 召唤物已离场仍保留原图元到受伤、气绝与回位动画结束；活动动画期间的
        # 间接同步也不能仅因本批 animation_entries 为空而提前删除图元。
        retained_visuals = [*animation_entries, *self._visual_queue,
                            *self._visual_events.values()]
        retained_despawned = {
            ("shiki", entry.get("p"), entry.get("s")) for entry in retained_visuals
            if entry.get("v") in ("defeated", "move") and entry.get("s") is not None
            and game.state.players[entry["p"]].shikigami[entry["s"]].despawned}
        for key in retained_despawned:
            if key not in positions:
                item = self.cards.get(key)
                positions[key] = (QPointF(item.pos()) if item is not None else
                                  combat_position(self.layout_width, key[1] != self.viewer))
        self._hand_animation_layouts = {}
        pending_order = list(dict.fromkeys([*previous_pending, *pending_hand]))
        for uid in pending_order:
            excluded.discard(uid)
            self._hand_animation_layouts[uid] = layout_positions(
                game, viewer, scene_width=self.layout_width, excluded_hand=excluded)
        self._hand_animation_cache = {
            key[1]: (QPointF(item.pos()), item.pixmap, QSizeF(item.size), item.revealed)
            for key, item in self.cards.items() if key[0] in ("hand", "deck_top")
        }
        art_context = {}
        self._loading_done = 0
        self._loading_total = len(retained_despawned) + sum(
            sum(not shiki.despawned for shiki in player.shikigami) + len(player.hand)
            + min(5, len(display_queue[pi]))
            for pi, player in enumerate(game.state.players))
        self.loading.set_progress(0, self._loading_total)
        expected = {key for key in positions
                    if key[0] in ("hand", "shiki", "player", "deck_top", "field")}
        expected |= set(retained_despawned)
        expected |= {("hand", uid) for uid in self._hand_animation_layouts}
        for key in set(self.cards) - expected:
            item = self.cards.pop(key)
            # 同步过程中不发送 animations_settled，避免重入后清空本批布局。
            self._stop_move_animation(item, refresh=False)
            self.removeItem(item)

        for pi, player in enumerate(game.state.players):
            count = min(3, len(player.deck))
            visible_indexes = (set(range(3 - count, 3)) if pi == viewer
                               else set(range(count)))
            if not player.deck:
                visible_indexes = {2 if pi == viewer else 0}  # 空库占位仍保留牌库顶位置
            for index in range(3):
                deck_key = ("deck_back", pi, index)
                back = self.deck_backs.get(deck_key)
                if index not in visible_indexes:
                    if back is not None:
                        self.removeItem(back)
                        del self.deck_backs[deck_key]
                    continue
                if back is None:
                    back = BattleCardItem(deck_key, size=DECK_BACK_SIZE)
                    back.revealed = False
                    back.setAcceptedMouseButtons(Qt.RightButton)
                    back.setTransformOriginPoint(back.boundingRect().center())
                    self.addItem(back)
                    self.deck_backs[deck_key] = back
                self._sync_deck_back(deck_key, back)
            for index, (entry_kind, entry) in enumerate(display_queue[pi][:5]):
                key = ("field", pi, index)
                overflow = len(display_queue[pi]) > 5 and index == 4
                item = self.cards.get(key)
                if item is not None and isinstance(item, FieldOverflowItem) != overflow:
                    self.removeItem(item)
                    item = None
                size = (FIELD_HEAD_SIZE if index == 0 and entry_kind == "field"
                        else FIELD_SIZE)
                if item is None:
                    item = (FieldOverflowItem(key) if overflow else
                            BattleCardItem(key, size=QSizeF(size, size)))
                    self.addItem(item)
                    self.cards[key] = item
                # 奇数位的耐久组件覆盖偶数位；银框本体仍按几何间距排列。
                item.setZValue(FIELD_Z + (1 if not index % 2 else 0))
                item.setAcceptedMouseButtons(Qt.RightButton)
                item.player = pi
                item.index = index
                item.ability_display = entry_kind == "ability"
                position = positions[key]
                item.setPos(position + QPointF(size - item.size.width(), 0))
                if overflow:
                    item.update()
                    self.loading_tick()
                    continue
                if entry_kind == "ability":
                    origin = int(entry["origin"])
                    card = CardInstance(uid=-int(entry["seq"]), id=origin,
                                        appearance_source=origin)
                    render_field = FieldState(card=card, intensity=int(entry["count"]))
                else:
                    render_field = entry
                previous_uid = getattr(item, "uid", None)
                previous_intensity = getattr(item, "field_intensity", render_field.intensity)
                item.payload = render_field if entry_kind == "field" else render_field.card
                item.cdef = self.db.cards[render_field.card.id]
                item.uid = render_field.card.uid
                item.playable = item.targetable = False
                if entry_kind == "field" and render_field.card.uid in pending_field_intensity:
                    intensity = pending_field_intensity[render_field.card.uid]
                elif entry_kind == "field" and defer_art and previous_uid == render_field.card.uid:
                    intensity = previous_intensity
                else:
                    intensity = render_field.intensity
                if intensity != render_field.intensity:
                    render_field = render_field.model_copy(update={"intensity": intensity})
                item.field_intensity = intensity
                glow = entry_kind == "field" and index == 0
                with_icon = entry_kind == "field"
                with_number = entry_kind == "field" or entry["stackable"]
                signature = (
                    entry_kind, render_field.card.uid, render_field.card.id, intensity,
                    render_field.card.appearance_source, render_field.card.origin_id,
                    glow, with_icon, with_number,
                )
                if getattr(item, "_render_signature", None) != signature:
                    pixmap = field_pixmap(
                        render_field, self.db, cache_context=art_context, height=size,
                        glow=glow, with_icon=with_icon, with_number=with_number)
                    item.set_art(pixmap)
                    item._render_signature = (
                        signature if pixmap is not None and not pixmap.isNull() else None)
                item.update()
                self.loading_tick()
            top_key = ("deck_top", pi)
            if top_key in positions:
                item = self.cards.get(top_key)
                if item is None:
                    item = BattleCardItem(top_key, size=DECK_BACK_SIZE)
                    self.addItem(item)
                    self.cards[top_key] = item
                self._sync_deck_top_item(
                    top_key, item, positions, art_context, inputs_open, defer_art)
            ref = Ref(player=pi)
            key = ("player", pi)
            item = self.cards.get(key)
            created = item is None
            if item is None:
                item = BattleCardItem(key, size=PLAYER_SIZE)
                self.addItem(item)
                self.cards[key] = item
            item.player = pi
            item.payload = ref
            item.player_name = player.name
            if not defer_art or created:
                item.health = player.health
                item.max_health = player.max_health
                item.shield = player.shield
                item.orb = min(4, player.orb)
                item.orb_display_count = min(4, max(2, player.orb))
                item.orb_overflow = 0
                item.assaults_left = player.assaults_left
                item.inspire_power = sum(boost.get("power", 0)
                                         for boost in player.assault_boosts)
                item.inspire_shield = sum(boost.get("shield", 0)
                                          for boost in player.assault_boosts)
                item.assault_keyword = player.ext.get("boost_keyword")
                item.health_color = self._player_health_color(player)
            item.shiki_text = ""
            item.targetable = ref in self.legal_targets
            item.setPos(positions[key])
            item.update()

            for index, shiki in enumerate(player.shikigami):
                key = ("shiki", pi, index)
                if shiki.despawned and key not in retained_despawned:
                    continue
                item = self.cards.get(key)
                created = item is None
                if item is None:
                    item = BattleCardItem(key, size=SHIKI_SIZE)
                    self.addItem(item)
                    self.cards[key] = item
                definition = self.db.shikigami[shiki.id]
                awaken = "觉醒·" if shiki.awakened is not None else ""
                statuses = [f"护甲/破甲 {shiki.shield}"]
                if shiki.countdown is not None:
                    statuses.append(f"倒计时 {shiki.countdown}")
                item.shiki_text = (
                    f"{awaken}{definition.name}\n等级 {shiki.level}\n"
                    f"力量 {max(0, shiki.eff_power)}　生命 {shiki.health}/{shiki.max_health}\n"
                    f"{'　'.join(statuses)}"
                )
                form = self.db.cards[shiki.form.id] if shiki.form is not None else None
                item.cdef = form
                item.player = pi
                if not defer_art or created:
                    self._sync_entity_art(item, shiki, index, form, art_context)
                item.index = index
                item.uid = None
                item.payload = Ref(player=pi, shikigami=index)
                current_keywords = list(shiki.keywords + shiki.one_shot_keywords
                                        + shiki.perm_keywords)
                stat_snapshot = pending_stat_snapshots.get((pi, index))
                item.keywords = (list(stat_snapshot.get("keywords", current_keywords))
                                 if stat_snapshot is not None else current_keywords)
                item.border_color = (
                    "blue" if game.state.phase == "battle" and any(keyword in item.keywords for keyword in ("haste", "permanent_haste"))
                    else "yellow")
                item.legal_targets = (
                    targets.pool_refs(game, "enemy_shikigami", pi, targeted=True)
                    if pi == viewer == game.state.active and "hunt" in item.keywords else [])
                item.targetable = item.payload in self.legal_targets
                item.playable = bool(
                    inputs_open and pi == viewer == game.state.active
                    and ((game.state.phase == "battle"
                          and game.assault_error(pi, index) is None)
                         or (game.state.phase == "upgrade"
                             and index in game.legal_upgrade_indices(pi))))
                if created:
                    move_zone = structured_moves.get((pi, index))
                    if move_zone == "combat":
                        # 新进场/召唤物先藏在原驻留者准备区，待回位完成后才移入战斗区。
                        retreat = next((seat for (player, seat), zone in structured_moves.items()
                                        if player == pi and zone == "ready" and seat != index),
                                       None)
                        item.setPos(positions.get(
                            ("shiki", pi, retreat),
                            combat_position(self.layout_width, pi != viewer)))
                        item.hide()
                    else:
                        item.setPos(positions.get(
                            key, combat_position(self.layout_width, pi != viewer)))
                elif previous_game is None:
                    if structured_moves.get((pi, index)) == "ready":
                        item.setPos(combat_position(self.layout_width, pi != viewer))
                    else:
                        item.setPos(positions.get(
                            key, combat_position(self.layout_width, pi != viewer)))
                elif not defer_art and (pi, index) not in structured_moves:
                    self._animate_position(item, positions[key])
                item.update()
                self.loading_tick()

        for pi, player in enumerate(game.state.players):
            own = pi == viewer
            for order, card in enumerate(display_hand(game, pi, viewer)):
                key = ("hand", card.uid)
                revealed = own or bool(card.mods.get("revealed"))
                cdef = self.db.cards[card.id] if revealed else None
                detail = hand_info.get(card.uid, {}) if own else {}
                owner_seat = card_owner_seat(game, player, cdef) if cdef is not None else None
                item = self.cards.get(key)
                if item is None:
                    item = BattleCardItem(key)
                    self.addItem(item)
                    self.cards[key] = item
                hand_event = pending_hand.get(card.uid)
                if hand_event is not None:
                    timeline_index = hand_event.get("_t")
                    event_key = (card.uid, timeline_index if timeline_index is not None
                                 else id(hand_event))
                    if getattr(item, "_hand_event_key", None) != event_key:
                        active = self._visual_events.get(
                            self._move_animations.get(item), {})
                        if not (active.get("_central") and active.get("u") == card.uid):
                            item._hand_event_key = event_key
                            item.hide()
                item.cdef = cdef
                item._hand_refresh = (card, cdef, revealed, detail, owner_seat, own)
                item.default_size = QSizeF(HAND_SIZE)
                self._sync_hand_art(
                    item, card, cdef, revealed, detail, owner_seat, own, art_context,
                    invocation_names=(hand_event.get("inv", [])
                                      if hand_event is not None else None))
                item.revealed = revealed
                item.player = pi
                item.index = None
                item.uid = card.uid
                item.payload = card if revealed else None
                item.keywords = list(detail.get("keywords", []))
                usage = detail.get("usage", [])
                legal_usage = [option for option in usage if option["ok"]]
                item.border_color = (
                    "green" if len(legal_usage) > 1 or (len(legal_usage) == 1
                                            and legal_usage[0]["id"] is not None) else
                    "blue" if len(legal_usage) == 1 and legal_usage[0]["cost"] == 0
                    else "yellow"
                )
                target_specs = []
                allows_blank = False
                if (own and pi == game.state.active and cdef is not None
                        and game.state.phase == "battle"):
                    for option in usage:
                        if not option["ok"]:
                            continue
                        spec = usage_target(game, pi, cdef, option["id"])
                        if spec.kind == "choose":
                            target_specs.append(spec)
                        else:
                            allows_blank = True
                item.target_required = bool(target_specs) and not allows_blank
                item.legal_targets = []
                for spec in target_specs:
                    for ref in targets.spec_pool_refs(game, spec, pi, targeted=True):
                        if ref not in item.legal_targets:
                            item.legal_targets.append(ref)
                item.playable = bool(
                    inputs_open and own and game.state.phase == "battle"
                    and any(option["ok"] for option in usage))
                item.targetable = False
                card_positions = self._hand_animation_layouts.get(card.uid, positions)
                position = card_positions[key]
                x = position.x() + item.default_size.width() - item.size.width()
                target_pos = QPointF(x, position.y())
                move_animation = self._move_animations.get(item)
                if move_animation is not None:
                    # 中央抽牌使用 0→1 进度动画，目标位置也已按排队情况锁定；
                    # 误设 QPointF 终点会破坏插值并造成中途停帧、末帧瞬移。
                    if not self._visual_events.get(move_animation, {}).get("_central"):
                        move_animation.setEndValue(target_pos)
                else:
                    item.setPos(target_pos)
                for queued in self._visual_queue:
                    if queued.get("v") == "_move" and queued.get("item") is item:
                        queued["target"] = QPointF(target_pos)
                item.setZValue(HAND_Z + order / 1000)
                item.update()
                self.loading_tick()
        for item in self.cards.values():
            item.text_color = QColor(self.text_color)
            item.update()
        self._sync_focus()
        for entry in online_entries if play_pending else ():
            if entry.get("k") == "a":
                self.animate_card_use(entry["u"], entry["c"], entry["p"],
                                      response=bool(entry.get("r")),
                                      timeline_index=entry.get("_t"))
            elif entry.get("k") == "v":
                self.play_visual_event(entry)
