"""桌面 GUI 本地热坐对战测试（QT_QPA_PLATFORM=offscreen）。"""
import math
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QColor, QFontMetrics, QImage, QPainter, QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QLabel, QMessageBox, QPushButton, QScrollArea,
)

from client.gui.app import THEMES, MainWindow
from client.gui.battle import DeckSelectDialog, HotseatView
from client.gui.widgets import CardDetailDialog, CardWidget
from core.model import CardInstance, GameConfig, Ref
from db import deckcode, deckstore
from db.schema import InvocationDef
from tests import factories as F


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


@pytest.fixture
def view(qapp, db, tmp_path):
    widget = HotseatView(db, store_path=tmp_path / "decks.json")
    widget.timeline_timer.setInterval(0)
    yield widget
    widget.timeline_timer.stop()
    widget.close()
    widget.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()


def advance_visual_animations(scene, animations=None):
    """推进一轮测试动画；事件处理可能删除同批其他对象，每次访问前重查成员资格。"""
    active = scene._visual_animations if animations is None else animations
    for animation in list(active):
        if animation not in scene._visual_animations:
            continue
        duration = animation.duration()
        if animation not in scene._visual_animations:
            continue
        animation.setCurrentTime(duration)
        QApplication.processEvents()


def settle_visuals(view):
    scene = view.battle_scene
    while scene._visual_queue or scene._visual_animations:
        if scene._opening_stage is not None and not scene._visual_animations:
            # 开局期间视觉事件只排队；测试收尾器须像真实计时器一样推进遮罩，
            # 否则队列非空但没有可推进的活动动画，会在这里空转。
            scene._opening_frame = scene._opening_frames
            scene._advance_opening()
            QApplication.processEvents()
            continue
        advance_visual_animations(scene)


def settle(view):
    while view._handoff_pending or view.timeline_queue:
        if view._handoff_pending:
            view.confirm_handoff()
        if view.timeline_queue:
            view.play_next_timeline()
    settle_visuals(view)
    if view._mulligan_start_dialog is not None:
        view._confirm_mulligan_start()


def log_lines(view):
    return [view.log_list.item(i).text() for i in range(view.log_list.count())]


def scene_items(view, kind, player=None):
    return [item for key, item in view.battle_scene.cards.items()
            if key[0] == kind and (player is None or item.player == player)]


def player_tuple(name="玩家"):
    return name, list(F.TEAM), F.deck_of(*F.TEAM)


def start(view, **kwargs):
    finish_opening = kwargs.pop("finish_opening", True)
    kwargs.setdefault("first", 0)
    kwargs.setdefault("shuffle_team", False)
    kwargs.setdefault("config", GameConfig(auto_skip_upgrade=True))
    view.start_game(player_tuple("玩家A"), player_tuple("玩家B"), seed=7, **kwargs)
    settle(view)
    if finish_opening and view.game.state.phase == "mulligan":
        scene = view.battle_scene
        for _ in range(20):
            if scene._opening_stage is None:
                break
            scene._opening_frame = scene._opening_frames
            scene._advance_opening()
            QApplication.processEvents()
    if view._mulligan_start_dialog is not None:
        view._confirm_mulligan_start()


@pytest.fixture(autouse=True)
def isolated_cardart_home(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "home"))


@pytest.fixture(autouse=True)
def accept_exit_confirmation(monkeypatch):
    monkeypatch.setattr("client.gui.battle.ask_confirmation", lambda *_args: QMessageBox.Yes)


def test_hand_art_preserves_runtime_and_detail(qapp, view, tmp_path, monkeypatch):
    from client.gui import cardart
    from client.gui.widgets import CardWidget
    from tests.test_gui_builder import _cardart_config

    library_dir = tmp_path / "library"
    monkeypatch.setattr(cardart, "library_root", lambda: library_dir)
    cardart.clear_cardart_caches()
    try:
        start(view, mulligan=False)
        card = view.game.state.players[0].hand[0]
        cdef = view.db.cards[card.id]
        _cardart_config(library_dir, cdef.id, cdef.version, "#336699")
        runtime = {"cost": 0, "stats": "手牌运行时唯一标记", "keywords": [],
                   "enhance": 0, "quest": None, "playable": True, "usage": []}
        monkeypatch.setattr(view, "hand_info", lambda: {card.uid: runtime})
        view.refresh()
        settle(view)
        item = view.battle_scene.cards[("hand", card.uid)]
        assert item.cdef is cdef
        assert item.revealed
        assert item.pixmap is not None and not item.pixmap.isNull()

        seen = {}

        def capture_exec(dialog):
            seen["dialog"] = dialog
            return QDialog.Rejected

        monkeypatch.setattr(QDialog, "exec", capture_exec)
        view.show_card_detail(card)
        dialog = seen["dialog"]
        assert not hasattr(dialog, "runtime_label")
        detail_card = dialog.findChild(CardWidget)
        assert not detail_card.art_label.pixmap().isNull()
        assert cdef.text != runtime["stats"]
        dialog.close()
    finally:
        cardart.clear_cardart_caches()


def test_illegal_action_after_partial_effect_starts_pending_visuals(qapp, view):
    """部分效果已产生视觉事件后再报错，也必须启动队列而非等下次操作才播放。"""
    start(view, mulligan=False)
    view.db.cards[10010151] = F.card(10010151, token=True, steps=[
        F.Step(op="buff_power", amount=1, target=F.T(kind="self")),
        F.Step(op="unregistered_test_action"),
    ])
    card = F.give(view.game, 0, 10010151)
    view.timeline_timer.stop()

    assert not view.play_card(card.uid)
    qapp.processEvents()

    assert "未知动作" in view.error_label.text()
    scene = view.battle_scene
    assert scene._visual_queue or scene._visual_animations


def test_deck_out_result_waits_for_turn_start_visuals(qapp, view):
    """空牌库通常抽牌判负：回合开始横幅与效果动画全部收尾后才显示终局。"""
    start(view, mulligan=False)
    view.db.shikigami[100101].ability = F.block(
        F.Step(op="buff_power", amount=1, target=F.T(kind="self")),
        when="on_turn_start", condition={"player": "self"}, timing="queue")
    F.set_level(view.game, 0, 0)  # 让新能力走真实进场登记
    view.game.state.players[0].deck.clear()
    view.end_turn()  # 进入玩家 B 回合
    settle(view)

    view.end_turn()  # 玩家 A 回合开始：先能力，再因通常抽牌空库判负

    scene = view.battle_scene
    assert view.game.state.winner == 1
    assert view.result_banner.isHidden()
    assert scene._visual_queue or scene._visual_animations
    settle(view)
    assert view.result_banner.isHidden()  # 独立回合横幅未结束时也不提前终局
    scene._banner_frame = scene._banner_frames
    scene._advance_banner()  # 横幅自然收尾应主动唤醒终局检查
    assert not view.result_banner.isHidden()


def test_battle_labels_use_card_description_font(qapp, view):
    """主界面按钮、阶段、数量、提示及结果文本统一使用卡面描述字体。"""
    from client.gui.ui_assets import description_font_family

    start(view, mulligan=False)
    expected = description_font_family()
    widgets = [
        view.phase_label, view.order_label, view.log_button, view.end_turn_button,
        view.return_dialog_button, view.enemy_hand_label, view.enemy_deck_label,
        view.own_deck_label, view.own_hand_label, view.target_label,
        view.cancel_target_button, view.handoff_button, view.result_banner,
        view.result_back, view.menu_button, view.error_label, view.log_list,
    ]
    assert all(widget.font().family() == expected for widget in widgets)


def test_fixed_seed_setting_controls_hotseat_rng(qapp, view):
    """固定 seed 设置持久化，启用输入后热坐初始手牌可重复。"""
    from client.gui.settings import SettingsView
    from client.gui.ui_assets import load_gui_settings

    settings = SettingsView(view.db)
    assert not settings.fixed_seed_edit.isEnabled()
    settings.fixed_seed_checkbox.setChecked(True)
    assert settings.fixed_seed_edit.isEnabled()
    settings.fixed_seed_edit.setText("123")
    settings.fixed_seed_edit.editingFinished.emit()
    saved = load_gui_settings()
    assert saved["fixed_seed_enabled"] == "1" and saved["fixed_seed"] == "123"
    settings.close()

    view.start_game(player_tuple("玩家A"), player_tuple("玩家B"), first=0,
                    shuffle_team=False, mulligan=False)
    first = [[card.id for card in player.hand] for player in view.game.state.players]
    view.start_game(player_tuple("玩家A"), player_tuple("玩家B"), first=0,
                    shuffle_team=False, mulligan=False)
    second = [[card.id for card in player.hand] for player in view.game.state.players]
    assert first == second


def test_ui_click_and_dialog_events_are_logged(qapp, view, caplog):
    """GUI 按钮与弹窗事件写入独立 UI 诊断日志，不进局内对局记录。"""
    caplog.set_level("INFO", logger="bwpro.ui")
    start(view)
    dialog = view.choice_dialog
    QTest.mouseClick(dialog.done_button, Qt.LeftButton)
    qapp.processEvents()
    assert "按钮点击" in caplog.text
    assert "弹窗" in caplog.text


def test_summon_entity_uses_card_artwork_config(qapp, gdb):
    """石钵等召唤物的卡图配置位于 cards 目录，小卡不得退成灰底占位。"""
    from client.gui.cardart import entity_pixmap
    from core.model import ShikigamiState

    definition = gdb.shikigami[10030399]
    shiki = ShikigamiState(
        id=definition.id, kind="summon", level=1,
        base_power=definition.power, base_health=definition.health,
        health=definition.health)
    pixmap = entity_pixmap(shiki, gdb, height=210)
    assert pixmap is not None and not pixmap.isNull()
    image = pixmap.toImage()
    colorful = False
    for y in range(12, min(150, image.height() - 20)):
        for x in range(8, image.width() - 8):
            color = image.pixelColor(x, y)
            channels = (color.red(), color.green(), color.blue())
            if color.alpha() and max(channels) - min(channels) > 40:
                colorful = True
                break
        if colorful:
            break
    assert colorful, "召唤物未使用 cards 目录中的实际卡图"


def test_startup_only_lists_standard_and_enters_game(qapp, db, tmp_path, view):
    groups = deckcode.group_deck(db, F.TEAM, F.deck_of(*F.TEAM))
    deckstore.save_decks(db, [
        {"name": "标准A", "groups": groups, "env": None},
        {"name": "非标准", "groups": [(F.TEAM[0], [])], "env": None},
        {"name": "标准B", "groups": groups, "env": None},
    ], view.store_path)
    dialog = DeckSelectDialog(db, view.store_path, "玩家A")
    assert [entry["name"] for entry in dialog.entries] == ["标准A", "标准B"]
    assert dialog.selected_entry()["name"] == "标准A"
    dialog.close()

    view.start_from_decks(0, 1, first=0, shuffle_team=False)
    assert view.game is not None
    assert view.game.state.phase == "mulligan"
    assert view.stack.currentWidget() is view.battle_page
    view._confirm_mulligan_start()
    assert len(scene_items(view, "player")) == 2
    assert len(scene_items(view, "shiki")) == 8


def test_hotseat_setup_rules_and_player_name_input(qapp, db, tmp_path, view):
    groups = deckcode.group_deck(db, F.TEAM, F.deck_of(*F.TEAM))
    deckstore.save_decks(db, [{"name": "标准", "groups": groups, "env": None}],
                         view.store_path)
    assert [view.rules_combo.itemText(i) for i in range(view.rules_combo.count())] == [
        "标准", "无限"]
    dialog = DeckSelectDialog(db, view.store_path, "玩家A")
    assert dialog.name_edit.text() == "玩家A"
    dialog.name_edit.setText("测试牌手")
    assert dialog.player_name() == "测试牌手"
    dialog.close()

    view._start_entries(deckstore.load_decks(db, view.store_path)[0],
                        deckstore.load_decks(db, view.store_path)[0],
                        player_a="测试牌手", player_b="对手", first=0, shuffle_team=False)
    assert [player.name for player in view.game.state.players] == ["测试牌手", "对手"]


def test_hotseat_setup_environment_controls_game_database(qapp, db, tmp_path):
    widget = HotseatView(db, store_path=tmp_path / "decks.json")
    groups = deckcode.group_deck(db, F.TEAM, F.deck_of(*F.TEAM))
    deckstore.save_decks(db, [{"name": "标准", "groups": groups, "env": None}],
                         widget.store_path)
    assert widget.env_combo.currentData() is None
    assert not widget.diy_checkbox.isChecked()
    widget.env_combo.addItem(str(F.VER), F.VER)
    widget.env_combo.setCurrentIndex(widget.env_combo.count() - 1)
    widget.start_from_decks(0, 0, first=0, shuffle_team=False)
    assert widget.base_db is db
    assert widget.db is not db
    assert widget.battle_scene.db is widget.db
    assert set(widget.db.shikigami) == set(db.shikigami)
    widget.close()
    widget.deleteLater()


def test_hotseat_standard_rules_follow_data_environment(qapp, db, tmp_path):
    widget = HotseatView(db, store_path=tmp_path / "decks.json")
    widget.env_combo.addItem("20210329", 20210329)
    widget.env_combo.addItem("20210330", 20210330)
    widget.env_combo.setCurrentIndex(widget.env_combo.findData(20210329))
    assert widget.current_rules().max_factions is None
    widget.env_combo.setCurrentIndex(widget.env_combo.findData(20210330))
    assert widget.current_rules().max_factions == 2
    widget.close()
    widget.deleteLater()


def test_hotseat_diy_toggle_refreshes_available_decks(qapp, db, tmp_path):
    sid = 110101
    diy_db = F.db_of(
        list(db.shikigami.values()) + [F.shiki(sid, faction="红莲")],
        list(db.cards.values()) + [F.card(sid * 100 + n, shikigami=sid)
                                   for n in range(1, 9)],
    )
    widget = HotseatView(diy_db, official_db=db,
                         store_path=tmp_path / "decks.json")
    team = F.TEAM[:3] + [sid]
    groups = deckcode.group_deck(diy_db, team, F.deck_of(*team))
    deckstore.save_decks(diy_db, [{"name": "DIY", "groups": groups, "env": None}],
                         widget.store_path)
    assert DeckSelectDialog(widget._game_database(), widget.store_path, "玩家A").entries == []
    widget.diy_checkbox.setChecked(True)
    dialog = DeckSelectDialog(widget._game_database(), widget.store_path, "玩家A")
    assert [entry["name"] for entry in dialog.entries] == ["DIY"]
    assert widget.base_db is diy_db
    dialog.close()
    widget.close()
    widget.deleteLater()


def test_hotseat_free_rules_include_nonstandard_diy_deck(qapp, db, tmp_path):
    sid = 110101
    diy_db = F.db_of(
        list(db.shikigami.values()) + [F.shiki(sid, faction="红莲")],
        list(db.cards.values()) + [F.card(sid * 100 + n, shikigami=sid)
                                   for n in range(1, 9)],
    )
    widget = HotseatView(diy_db, official_db=db,
                         store_path=tmp_path / "decks.json")
    team = F.TEAM[:3] + [sid]
    cards = F.deck_of(*team)[:-1]
    groups = deckcode.group_deck(diy_db, team, cards)
    deckstore.save_decks(diy_db, [{"name": "自由DIY", "groups": groups, "env": None}],
                         widget.store_path)
    widget.diy_checkbox.setChecked(True)
    widget.rules_combo.setCurrentIndex(widget.rules_combo.findData("free"))
    dialog = DeckSelectDialog(widget._game_database(), widget.store_path, "玩家A",
                              rules=widget.current_rules())
    assert [entry["name"] for entry in dialog.entries] == ["自由DIY"]
    dialog.close()
    widget.close()
    widget.deleteLater()


def test_perspective_reuses_slots_and_continuous_ellipse(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    assert not hasattr(view, "seat_label")
    assert len(scene_items(view, "player")) == 2 and len(scene_items(view, "shiki")) == 8
    assert all(not item.shiki_text.startswith(("1.", "2.", "3.", "4."))
               for item in scene_items(view, "shiki"))
    slots = {key: item for key, item in scene.cards.items() if key[0] == "shiki"}
    refs = {key: item.payload for key, item in slots.items()}
    assert scene.cards[("player", 1)].y() < scene.cards[("player", 0)].y()
    assert scene.cards[("player", 1)].pos() == QPointF(12, 4)
    assert scene.cards[("player", 0)].pos() == QPointF(12, 766)
    assert [scene.cards[("shiki", 1, index)].y() for index in range(4)] == [
        120, 86, 86, 120]
    assert [scene.cards[("shiki", 0, index)].y() for index in range(4)] == [
        520, 554, 554, 520]  # 半高露出的手牌与准备区同步上移
    assert [scene.cards[("shiki", 0, index)].x() for index in range(4)] == [
        196, 421, 871, 1096]
    view.apply_theme("light", THEMES["light"])
    assert "QLabel#enemyHandBack, QLabel#deckCount" in view.styleSheet()

    view.game.state.active = 1
    view.refresh()
    settle(view)
    assert {key: item for key, item in scene.cards.items() if key[0] == "shiki"} == slots
    assert {key: item.payload for key, item in slots.items()} == refs
    assert scene.cards[("player", 0)].y() < scene.cards[("player", 1)].y()


def test_field_queue_direction_and_overflow(qapp, view, monkeypatch):
    from client.gui import battle_scene
    from client.gui.battle_scene import FieldOverflowItem, field_queue_layout
    from core.model import FieldState

    assert field_queue_layout(0, 0, 0, 128, 128) == QPointF(2, 630)
    assert field_queue_layout(0, 0, 1, 88, 88) == QPointF(59, 596)
    assert field_queue_layout(1, 0, 0, 128, 128) == QPointF(2, 142)
    assert field_queue_layout(1, 0, 1, 88, 88) == QPointF(59, 215)
    assert field_queue_layout(0, 1, 0, 128, 128) == QPointF(2, 142)
    assert field_queue_layout(1, 1, 4, 88, 88) == QPointF(22, 485)
    assert field_queue_layout(1, 0, 4, 88, 88).y() + 88 == 414

    def fake_field_pixmap(field, _db, *, height=None, **_kwargs):
        pixmap = QPixmap(height, height)
        pixmap.fill(QColor("#735a91"))
        return pixmap

    monkeypatch.setattr(battle_scene, "field_pixmap", fake_field_pixmap)
    view.db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=6)
    start(view, mulligan=False)
    for pi, count in ((0, 6), (1, 1)):
        view.game.state.players[pi].fields = [
            FieldState(card=CardInstance(uid=pi * 10 + i + 1, id=10010151), intensity=6)
            for i in range(count)
        ]
    scene = view.battle_scene
    scene.sync_state(view.game, 0, {}, True)
    keys = [key for key in scene.cards if key[0] == "field" and key[1] == 0]
    assert sorted(key[2] for key in keys) == [0, 1, 2, 3, 4]
    assert isinstance(scene.cards[("field", 0, 4)], FieldOverflowItem)
    assert not isinstance(scene.cards[("field", 1, 0)], FieldOverflowItem)
    first = scene.cards[("field", 0, 0)]
    assert first.pos().y() + first.size.height() == 758
    assert first.pos() == QPointF(2, 630)
    assert first.zValue() > scene.cards[("shiki", 0, 0)].zValue()
    assert scene.cards[("field", 1, 0)].pos() == QPointF(2, 142)
    assert all(item.acceptedMouseButtons() & Qt.RightButton
               for key, item in scene.cards.items() if key[0] == "field")
    for key, item in scene.cards.items():
        if key[0] != "field":
            continue
        shiki = scene.cards[("shiki", key[1], 0)]
        assert item.sceneBoundingRect().right() <= 196
        assert item.sceneBoundingRect().right() <= shiki.pos().x()
    own_items = [scene.cards[("field", 0, index)] for index in range(5)]
    assert own_items[0].zValue() > own_items[1].zValue()
    assert own_items[2].zValue() > own_items[1].zValue()
    assert own_items[2].zValue() > own_items[3].zValue()
    assert own_items[4].zValue() > own_items[3].zValue()
    # 奇数位耐久组件覆盖偶数位；队首邻边与后续邻边按渐变间距排列。
    for current, following, expected in zip(own_items, own_items[1:], (91, 74, 74, 74)):
        a = current.sceneBoundingRect()
        b = following.sceneBoundingRect()
        center_distance = (abs(a.center().x() - b.center().x())
                           + abs(a.center().y() - b.center().y()))
        assert center_distance == expected
        assert center_distance < (a.width() + b.width()) / 2

    view.game.state.players[0].fields = []
    view.game.state.players[1].fields = [
        FieldState(card=CardInstance(uid=20 + i, id=10010151), intensity=6)
        for i in range(5)
    ]
    scene.sync_state(view.game, 0, {}, True)
    assert not [key for key in scene.cards if key[0] == "field" and key[1] == 0]
    enemy_items = [scene.cards[("field", 1, index)] for index in range(5)]
    assert all(not isinstance(item, FieldOverflowItem) for item in enemy_items)
    assert [item.pos() for item in enemy_items] == [
        QPointF(2, 142), QPointF(59, 215), QPointF(22, 252),
        QPointF(59, 289), QPointF(22, 326),
    ]


def test_field_durability_uses_right_center_layout(qapp, gdb, monkeypatch):
    """耐久组件沿用全局横坐标，垂直中心与幻境中心对齐。"""
    from bwpdiy.render import portrait as portrait_render
    from client.gui.cardart import field_pixmap
    from client.gui.portrait import load_global_layouts
    from core.model import CardInstance, FieldState

    captured = {}
    original = portrait_render._field_durability_component

    def capture(*args, **kwargs):
        captured.update(args[1])
        return original(*args, **kwargs)

    monkeypatch.setattr(portrait_render, "_field_durability_component", capture)
    field = FieldState(card=CardInstance(uid=1, id=10030407), intensity=7)
    image = field_pixmap(field, gdb, height=88)
    assert image is not None and not image.isNull()
    configured_x = load_global_layouts()["幻境小图"]["elements"]["durability"]["pos"][0]
    assert captured["pos"] == [configured_x, 91]


def test_field_queue_dynamic_glow_and_ability_overflow(qapp, view, monkeypatch):
    """队首泛光随补位更新；省略号计入牌手能力，能力组件按叠加性绘制。"""
    from client.gui import battle_scene
    from client.gui.battle_scene import FieldOverflowItem
    from core.model import FieldState

    calls = {}

    def fake_field_pixmap(field, _db, *, height=None, **kwargs):
        calls.setdefault(field.card.uid, []).append(kwargs)
        pixmap = QPixmap(height, height)
        pixmap.fill(QColor("#735a91"))
        return pixmap

    monkeypatch.setattr(battle_scene, "field_pixmap", fake_field_pixmap)
    view.db.cards[10010151] = F.card(10010151, card_type="field", token=True, intensity=6)
    start(view, mulligan=False)
    player = view.game.current
    player.fields = [
        FieldState(card=CardInstance(uid=i + 1, id=10010151), intensity=6)
        for i in range(4)
    ]
    player.ability_displays = [
        {"key": "stack", "origin": 10010101, "source_name": "叠加能力",
         "text": "叠加原文", "stackable": True, "count": 3, "seq": 10},
        {"key": "unique", "origin": 10010102, "source_name": "唯一能力",
         "text": "唯一原文", "stackable": False, "count": 1, "seq": 11},
    ]
    scene = view.battle_scene
    scene.sync_state(view.game, 0, {}, True)
    assert isinstance(scene.cards[("field", 0, 4)], FieldOverflowItem)
    assert calls[1][-1]["glow"] is True
    assert all(calls[uid][-1]["glow"] is False for uid in (2, 3, 4))

    player.fields.pop(0)
    scene.sync_state(view.game, 0, {}, True)
    assert calls[2][-1]["glow"] is True  # 原第二位补为队首
    assert not isinstance(scene.cards[("field", 0, 4)], FieldOverflowItem)
    stack = scene.cards[("field", 0, 3)]
    unique = scene.cards[("field", 0, 4)]
    assert stack.ability_display and stack.payload.id == 10010101
    assert unique.ability_display and unique.payload.id == 10010102
    assert calls[stack.uid][-1]["glow"] is False
    assert calls[stack.uid][-1]["with_icon"] is False
    assert calls[stack.uid][-1]["with_number"] is True
    assert calls[unique.uid][-1]["with_icon"] is False
    assert calls[unique.uid][-1]["with_number"] is False


def test_field_and_ability_right_click_detail_shortcuts(qapp, view, monkeypatch):
    """幻境/能力小图分别打开当前原牌；省略号打开所属牌手完整队列。"""
    from PySide6.QtWidgets import QGraphicsSceneMouseEvent
    from core.model import FieldState

    view.db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=9)
    start(view, mulligan=False)
    scene = view.battle_scene
    player = view.game.current
    player.fields = [FieldState(
        card=CardInstance(uid=1, id=10010151), intensity=7)]
    player.ability_displays = [{
        "key": "stack", "origin": 10010101, "source_name": "叠加能力",
        "text": "叠加原文", "stackable": True, "count": 3, "seq": 10,
    }]
    details, players = [], []
    monkeypatch.setattr(view, "show_card_detail",
                        lambda card, art_options=None: details.append((card, art_options)))
    monkeypatch.setattr(view, "show_player_detail", players.append)
    scene.sync_state(view.game, 0, {}, True)

    def right_click(item):
        event = QGraphicsSceneMouseEvent(QEvent.GraphicsSceneMouseRelease)
        event.setButton(Qt.RightButton)
        event.setScenePos(item.sceneBoundingRect().center())
        item.mouseReleaseEvent(event)

    field = player.fields[0]
    right_click(scene.cards[("field", 0, 0)])
    right_click(scene.cards[("field", 0, 1)])
    assert details[0][0] is field.card
    assert details[0][1]["display"]["durability"] == 7
    assert details[1][0].id == 10010101

    player.fields.extend(FieldState(
        card=CardInstance(uid=i + 2, id=10010151), intensity=2)
        for i in range(5))
    scene.sync_state(view.game, 0, {}, True)
    right_click(scene.cards[("field", 0, 4)])
    assert players == [0]


def test_field_queue_sync_reuses_items_and_refreshes_durability(qapp, view, monkeypatch):
    from client.gui import battle_scene
    from client.gui.battle_scene import FieldOverflowItem
    from core.model import FieldState

    calls = []

    def fake_field_pixmap(field, _db, *, height=None, **_kwargs):
        calls.append((field.card.uid, field.intensity, height,
                      field.card.appearance_source))
        pixmap = QPixmap(height, height)
        pixmap.fill(QColor("#735a91"))
        return pixmap

    monkeypatch.setattr(battle_scene, "field_pixmap", fake_field_pixmap)
    view.db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=6)
    start(view, mulligan=False)
    player = view.game.state.players[0]
    player.fields = [
        FieldState(card=CardInstance(uid=i + 1, id=10010151), intensity=6)
        for i in range(6)
    ]
    scene = view.battle_scene
    scene.sync_state(view.game, 0, {}, True)
    original = {key: item for key, item in scene.cards.items() if key[0] == "field"}
    assert len(calls) == 4

    calls.clear()
    scene.sync_state(view.game, 0, {}, True)
    assert calls == []
    assert all(scene.cards[key] is item for key, item in original.items())

    player.fields[0].intensity = 9
    scene.sync_state(view.game, 0, {}, True)
    assert calls == [(1, 9, 128, None)]
    assert scene.cards[("field", 0, 0)] is original[("field", 0, 0)]

    calls.clear()
    player.fields[0].card.appearance_source = 10010151
    scene.sync_state(view.game, 0, {}, True)
    assert calls == [(1, 9, 128, 10010151)]
    assert scene.cards[("field", 0, 0)] is original[("field", 0, 0)]

    calls.clear()
    removed = player.fields.pop(0)
    assert removed.card.uid == 1
    scene.sync_state(view.game, 0, {}, True)
    assert [scene.cards[("field", 0, index)].payload.card.uid
            for index in range(5)] == [2, 3, 4, 5, 6]
    assert scene.cards[("field", 0, 0)] is original[("field", 0, 0)]
    assert scene.cards[("field", 0, 1)] is original[("field", 0, 1)]
    assert not isinstance(scene.cards[("field", 0, 4)], FieldOverflowItem)
    assert len(calls) == 5

    player.fields.clear()
    scene.sync_state(view.game, 0, {}, True)
    assert not [key for key in scene.cards if key[0] == "field"]


def test_hand_status_badges():
    from client.gui.battle_scene import hand_card_status

    card = CardInstance(uid=1, id=10010101)
    assert hand_card_status(card) is None
    card.mods["revealed"] = True
    assert hand_card_status(card) == "shown"
    card.invocations = [{"name": "梦魇"}]
    assert hand_card_status(card) == "multi_status"
    card.mods.clear()
    assert hand_card_status(card) == "nightmare"
    assert hand_card_status(card, invocation_names=[]) is None
    card.invocations = []
    card.mods["shelter"] = ["测试加护"]
    assert hand_card_status(card) == "bless"
    card.invocations = [{"name": "诅咒"}]
    assert hand_card_status(card) == "multi_status"
    card.mods.clear()
    assert hand_card_status(card) == "curse"


def test_status_card_art_keeps_unmarked_frame_height(qapp, view):
    from client.gui.cardart import card_pixmap
    from client.gui.battle_scene import BattleCardItem, HAND_SIZE

    definition = view.db.cards[10010101]
    plain = card_pixmap(definition, view.db, height=256)
    marked = card_pixmap(definition, view.db, height=256, status="nightmare")
    assert marked.height() > plain.height()
    assert marked.base_height == plain.height()
    assert getattr(marked, "placeholder", False)

    item = BattleCardItem(("hand", 1), size=HAND_SIZE)
    item.set_art(marked)
    assert item.size.height() == plain.height()
    assert item.art_size.height() == marked.height()


def test_hand_hit_shape_uses_alpha_instead_of_rectangle(qapp, view):
    from client.gui.battle_scene import BattleCardItem, BattleScene

    scene = BattleScene(view.db)
    left = BattleCardItem(("hand", 1))
    left_pixmap = QPixmap(180, 256)
    left_pixmap.fill(Qt.white)
    left.set_art(left_pixmap)
    left.setPos(100, 100)
    image = QImage(180, 256, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.fillRect(90, 0, 90, 256, Qt.white)
    painter.end()
    right = BattleCardItem(("hand", 2))
    right.set_art(QPixmap.fromImage(image))
    right.setPos(150, 100)
    right.setZValue(left.zValue() + 1)
    scene.addItem(left)
    scene.addItem(right)

    hits = scene.items(QPointF(155, 110))
    assert left in hits and right not in hits
    assert right in scene.items(QPointF(250, 110))


def test_placeholder_hand_art_is_transparent_and_keeps_top_hit(qapp):
    """占位插画不加底衬，且其透明外延不把点击让给下层手牌。"""
    from client.gui.cardart import _paint_placeholder_name
    from client.gui.battle_scene import BattleCardItem

    pixmap = QPixmap(180, 256)
    pixmap.fill(Qt.transparent)
    _paint_placeholder_name(pixmap, "占位卡名", "#26221c", entity=False)
    item = BattleCardItem(("hand", 1))
    item.set_art(pixmap)
    assert pixmap.toImage().pixelColor(45, 60).alpha() == 0
    assert item.shape().contains(QPointF(10, 10))


def test_scene_hand_order_reveal_and_overlay(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    own = view.game.state.players[0]
    enemy = view.game.state.players[1]
    revealed = enemy.hand[1]
    revealed.mods["revealed"] = True
    view.refresh()
    settle(view)

    enemy_items = [scene.cards[("hand", card.uid)] for card in
                   sorted(enemy.hand, key=lambda card: card.hand_seq)]
    assert [item.revealed for item in enemy_items] == [False, True, False, False, False]
    assert enemy_items[1].cdef.id == revealed.id
    assert enemy_items[1].payload is revealed
    assert enemy_items[1]._render_signature[2] == "shown"
    assert all(item.cdef is None and item.payload is None for item in
               (enemy_items[0], *enemy_items[2:]))
    assert enemy_items[0].zValue() > scene.cards[("shiki", 1, 0)].zValue()
    assert scene.cards[("hand", own.hand[0].uid)].boundingRect().height() == 256


def test_nightmare_snapshot_cleared_after_damage(qapp, view):
    from PySide6.QtCore import QVariantAnimation
    from client.gui.battle_scene import BattleVisualItem

    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.current.hand[0]
    scene.sync_state(
        view.game, 0, view.hand_info(), True,
        pending_entries=[{"k": "v", "v": "hand", "p": 0, "u": card.uid,
                          "from": "deck", "inv": ["梦魇"]}])
    item = scene.cards[("hand", card.uid)]
    assert item._render_signature[2] == "nightmare"
    assert card.invocations == []

    animation = QVariantAnimation()
    visual = BattleVisualItem()
    scene.addItem(visual)
    scene._visual_items[animation] = visual
    scene._visual_events[animation] = {"v": "damage", "u": card.uid}
    scene._visual_animations.append(animation)
    scene._finish_visual(animation)
    assert item._render_signature[2] is None


def test_invocation_clear_event_refreshes_hand_art(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.current.hand[0]
    scene.sync_state(
        view.game, 0, view.hand_info(), True,
        pending_entries=[{"k": "v", "v": "hand", "p": 0, "u": card.uid,
                          "from": "deck", "inv": ["缘结"]}])
    item = scene.cards[("hand", card.uid)]
    assert item._render_signature[2] == "bond"
    updates = []
    original_update = item.update

    def record_update(*args):
        updates.append(args)
        return original_update(*args)

    monkeypatch.setattr(item, "update", record_update)
    card.invocations = []
    scene._start_visual_event({"v": "invocation_clear", "u": card.uid})

    assert item._render_signature[2] is None
    assert updates
    settle_visuals(view)


def test_hand_invocation_snapshot_survives_effect_sync(qapp, view):
    """灵咒效果引发后续状态同步时，入手快照保留到 invocation_clear。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.current.hand[0]
    hand_event = {"k": "v", "v": "hand", "p": 0, "u": card.uid,
                  "from": "deck", "reason": "draw", "inv": ["缘结"]}
    scene.sync_state(view.game, 0, view.hand_info(), True,
                     pending_entries=[hand_event])
    item = scene.cards[("hand", card.uid)]
    assert item._render_signature[2] == "bond"

    scene.sync_state(view.game, 0, view.hand_info(), True, play_pending=False,
                     pending_entries=[{"k": "v", "v": "heal", "p": 0, "amount": 2}])
    assert item._render_signature[2] == "bond", list(scene._visual_events.values())

    scene._start_visual_event({"v": "invocation_clear", "u": card.uid})
    assert item._render_signature[2] is None
    settle_visuals(view)


def test_own_hand_display_sort_preserves_acquisition_sequence(qapp, db, view):
    neutral = F.card(19990001, shikigami=None, token=True)
    db.cards[neutral.id] = neutral
    start(view, mulligan=False)
    own = view.game.current
    F.give(view.game, 0, neutral.id)
    for sequence, card in zip(range(40, 0, -1), own.hand):
        card.hand_seq = sequence
    original_sequences = {card.uid: card.hand_seq for card in own.hand}
    view.refresh()
    settle(view)

    def sort_key(card):
        cdef = db.cards[card.id]
        owners = {sid for sid in (cdef.shikigami, cdef.shikigami2) if sid is not None}
        seat = next((index for index, shiki in enumerate(own.shikigami)
                     if shiki.id in owners or (shiki.transform_owner is not None
                                              and shiki.transform_owner in owners)), 4)
        return seat, cdef.level or 0, card.id, card.hand_seq

    expected = sorted(own.hand, key=sort_key)
    items = sorted((item for key, item in view.battle_scene.cards.items()
                    if key[0] == "hand" and item.player == 0), key=lambda item: item.x())
    assert [item.uid for item in items] == [card.uid for card in expected]
    assert items[-1].cdef.shikigami is None
    assert {card.uid: card.hand_seq for card in own.hand} == original_sequences


def test_hand_layout_spacing_and_vertical_anchor(qapp, view):
    from client.gui.battle_scene import (
        ENEMY_HAND_Y, HAND_SIZE, OWN_HAND_Y, SCENE_HEIGHT, layout_positions,
    )

    assert SCENE_HEIGHT - OWN_HAND_Y == HAND_SIZE.height() / 2
    start(view, mulligan=False)
    enemy = view.game.state.players[1]
    for count, spacing in ((8, 70), (9, 490 / 8), (12, 490 / 11)):
        enemy.hand[:] = [card.model_copy(update={"uid": 1000 + i, "hand_seq": i + 1})
                         for i, card in enumerate((enemy.hand * 3)[:count])]
        positions = layout_positions(view.game, view.viewer)
        points = [positions[("hand", card.uid)] for card in enemy.hand]
        assert [points[i + 1].x() - points[i].x() for i in range(count - 1)] == pytest.approx(
            [spacing] * (count - 1))
        assert points[-1].x() + HAND_SIZE.width() == 1588
        assert points[-1].x() - points[0].x() + HAND_SIZE.width() == pytest.approx(
            spacing * (count - 1) + HAND_SIZE.width())
        assert all(point.y() == ENEMY_HAND_Y for point in points)

    own_points = [layout_positions(view.game, view.viewer)[("hand", card.uid)]
                  for card in view.game.state.players[0].hand]
    assert all(point.y() == OWN_HAND_Y for point in own_points)
    view.game.state.phase = "mulligan"
    mulligan_points = [layout_positions(view.game, view.viewer)[("hand", card.uid)]
                       for card in view.game.state.players[0].hand]
    assert all(point.y() == OWN_HAND_Y for point in mulligan_points)


def test_hand_layout_shifts_shikigami_slots_left(qapp, view):
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    positions = layout_positions(view.game, view.viewer)
    assert [positions[("shiki", 0, index)].x() for index in range(4)] == [
        196, 421, 871, 1096]
    view.game.state.players[0].combat_index = 0
    assert layout_positions(view.game, view.viewer)[("shiki", 0, 0)].x() == 646


def test_hand_spacing_twelve_cards_avoid_shikigami_and_keep_placeholder(qapp, view):
    start(view, mulligan=False)
    for pi in (1, 0):
        player = view.game.state.players[pi]
        player.hand[:] = [card.model_copy(update={"uid": 1000 + pi * 100 + i,
                                                  "hand_seq": i + 1})
                          for i, card in enumerate((player.hand * 3)[:12])]
        view.refresh()
        settle(view)
        items = sorted((view.battle_scene.cards[("hand", card.uid)] for card in player.hand),
                       key=lambda item: item.x())
        assert len(items) == 12
        assert items[1].x() < items[0].x() + items[0].boundingRect().width()
        assert items[1].x() - items[0].x() == pytest.approx(490 / 11)
        assert items[-1].x() + items[-1].boundingRect().width() <= 1612
        shiki_items = [view.battle_scene.cards[("shiki", pi, index)] for index in range(4)]
        assert all(not hand.sceneBoundingRect().intersects(shiki.sceneBoundingRect())
                   for hand in items for shiki in shiki_items)
    shiki = view.battle_scene.cards[("shiki", 0, 0)]
    assert "力量" in shiki.shiki_text and "生命" in shiki.shiki_text
    assert "等级" in shiki.shiki_text


@pytest.mark.parametrize("auto_skip_upgrade", [True, False], ids=["battle", "upgrade"])
def test_hand_spacing_highlighted_fallback_cards_avoid_shikigami(
        qapp, view, auto_skip_upgrade):
    from client.gui.battle_scene import HAND_SIZE

    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=auto_skip_upgrade))
    if auto_skip_upgrade:
        view.game.current.orb = 1
    for pi in (1, 0):
        player = view.game.state.players[pi]
        player.hand[:] = [card.model_copy(update={"uid": 2000 + pi * 100 + i,
                                                  "hand_seq": i + 1})
                          for i, card in enumerate((player.hand * 3)[:12])]
        if auto_skip_upgrade and pi == 0:
            player.hand[0] = player.hand[0].model_copy(update={"id": 10010101})
        view.refresh()
        settle(view)
        hands = [view.battle_scene.cards[("hand", card.uid)] for card in player.hand]
        shikigami = [view.battle_scene.cards[("shiki", pi, index)] for index in range(4)]
        if pi == 0:
            assert any(item.playable for item in shikigami)
            if auto_skip_upgrade:
                assert any(item.playable for item in hands)
        for item in hands:
            item.set_art(None)
            item.playable = True
            item.update()
        for item in shikigami:
            item.targetable = True
            item.update()
        assert all(item.size == HAND_SIZE for item in hands)
        assert all(not hand.sceneBoundingRect().intersects(shiki.sceneBoundingRect())
                   for hand in hands for shiki in shikigami)


def test_scene_missing_hand_and_form_art_renders_full_card(qapp, db, view):
    def assert_full_card(item):
        image = QImage(item.size.toSize(), QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        item.paint(painter, None)
        painter.end()
        assert any(image.pixelColor(x, y).alpha() > 0
                   for x in range(image.width()) for y in range(image.height()))

    start(view, mulligan=False)
    hand = view.battle_scene.cards[("hand", view.game.current.hand[0].uid)]
    assert hand.pixmap is not None and not hand.pixmap.isNull()
    assert_full_card(hand)

    form_id = 10010151
    db.cards[form_id] = F.card(form_id, name="无图形态", card_type="form")
    view.game.current.shikigami[0].form = CardInstance(uid=10000, id=form_id)
    view.refresh()
    settle(view)
    form = view.battle_scene.cards[("shiki", 0, 0)]
    assert form.pixmap is not None and not form.pixmap.isNull()
    assert_full_card(form)


def test_scene_render_failure_has_visible_text_fallback(qapp, view, monkeypatch):
    from client.gui import battle_scene

    monkeypatch.setattr(battle_scene, "card_pixmap", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(battle_scene, "entity_pixmap", lambda *_args, **_kwargs: None)
    start(view, mulligan=False)
    items = [view.battle_scene.cards[("hand", view.game.current.hand[0].uid)],
             view.battle_scene.cards[("shiki", 0, 0)]]
    for item in items:
        image = QImage(item.size.toSize(), QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        item.paint(painter, None)
        painter.end()
        assert any(image.pixelColor(x, y).alpha() > 0
                   for x in range(image.width()) for y in range(image.height()))


def test_scene_render_checks_resources_once_per_changed_sync(qapp, view, monkeypatch):
    from client.gui import cardart

    start(view, mulligan=False)
    calls = []
    original = cardart._renderer_resource_digest

    def counted(*args):
        calls.append(args)
        return original(*args)

    monkeypatch.setattr(cardart, "_renderer_resource_digest", counted)
    view.refresh()
    assert calls == []
    for player in view.game.state.players:
        for shiki in player.shikigami:
            shiki.health -= 1
    view.refresh()
    assert len(calls) == 1


def test_card_owner_seat_handles_dual_owner_and_replacement(qapp, db, view):
    from client.gui.battle_scene import card_owner_seat

    start(view, mulligan=False)
    player = view.game.current
    dual = F.card(10010151, shikigami=999999, shikigami2=100104, card_type="reinforce")
    assert card_owner_seat(view.game, player, dual) == 3
    player.shikigami[1].ext["replace_owner"] = 100102
    assert card_owner_seat(view.game, player, db.cards[10010201]) == 1
    player.shikigami[2].transform_owner = 100103
    assert card_owner_seat(view.game, player, db.cards[10010301]) == 2


def test_battle_page_has_zero_outer_margins(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    hotseat = win.pages["hotseat"]
    online = win.pages["online"]
    for page in (hotseat, online):
        value = page.layout().contentsMargins()
        assert (value.left(), value.top(), value.right(), value.bottom()) == (0, 0, 0, 0)

    def margins():
        value = win.centralWidget().layout().contentsMargins()
        return value.left(), value.top(), value.right(), value.bottom()

    def chrome_margins():
        value = win.outer.itemAt(0).layout().contentsMargins()
        return value.left(), value.top(), value.right(), value.bottom()

    win.go("hotseat")
    assert margins() == (12, 12, 12, 12)
    assert chrome_margins() == (0, 0, 0, 0)
    hotseat.stack.setCurrentWidget(hotseat.battle_page)
    assert margins() == (0, 0, 0, 0)
    assert chrome_margins() == (12, 12, 12, 0)
    win.go("builder")
    assert margins() == (12, 12, 12, 12)
    assert chrome_margins() == (0, 0, 0, 0)
    win.go("online")
    online.stack.setCurrentWidget(online.battle)
    assert margins() == (0, 0, 0, 0)
    assert chrome_margins() == (12, 12, 12, 0)
    online.stack.setCurrentWidget(online.connect_page)
    assert margins() == (12, 12, 12, 12)
    assert chrome_margins() == (0, 0, 0, 0)
    win.go_menu()
    assert margins() == (12, 12, 12, 12)
    assert chrome_margins() == (0, 0, 0, 0)
    win.close()


def test_shiki_card_has_no_extra_stat_text_badge(qapp, view):
    start(view, mulligan=False)
    item = view.battle_scene.cards[("shiki", 0, 0)]
    assert not hasattr(item, "_stat_badge")


def test_hand_playable_border_colors(qapp, view):
    start(view, mulligan=False)
    game = view.game
    game.db.cards[10010151] = F.card(10010151, token=True, cost=0)
    game.db.cards[10010152] = F.card(
        10010152, token=True,
        methods=[F.method("free", cost=0), F.method("paid", cost=1)])
    free_option, paid_option, gated_option = 10010153, 10010154, 10010155
    game.db.cards[free_option] = F.card(free_option, token=True, cost=0, level=0)
    game.db.cards[paid_option] = F.card(paid_option, token=True, cost=1, level=0)
    game.db.cards[gated_option] = F.card(gated_option, token=True, cost=1, level=3)
    game.db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[free_option, gated_option])
    game.db.cards[10010162] = F.card(
        10010162, token=True, card_type="reinforce", shikigami2=100102,
        options=[paid_option, gated_option])
    free = F.give(game, 0, 10010151)
    multi = F.give(game, 0, 10010152)
    single_free = F.give(game, 0, 10010161)
    single_paid = F.give(game, 0, 10010162)
    view.refresh(); settle(view)
    assert view.battle_scene.cards[("hand", free.uid)].border_color == "blue"
    assert view.battle_scene.cards[("hand", multi.uid)].border_color == "green"
    assert view.battle_scene.cards[("hand", single_free.uid)].border_color == "green"
    assert view.battle_scene.cards[("hand", single_paid.uid)].border_color == "green"
    assert view.battle_scene.cards[("shiki", 0, 0)].border_color == "yellow"


def test_single_non_base_usage_has_green_outline(qapp, db, view):
    """唯一合法项不是基础使用时显示绿色；无合法目标则完全不可操作。"""
    db.cards[10010151] = F.card(
        10010151, token=True,
        methods=[F.method("burst", energy_cost=2, keywords=["fast"])])
    db.cards[10010152] = F.card(
        10010152, token=True, cost=0, target=F.T(kind="choose", pool="friendly_defeated"))
    start(view, mulligan=False)
    game = view.game
    game.current.orb = 0
    game.current.shikigami[0].energy = 2
    burst = F.give(game, 0, 10010151)
    no_target = F.give(game, 0, 10010152)
    view.refresh()
    settle(view)

    legal = [option for option in game.usage_options(0, burst) if option["ok"]]
    assert [option["id"] for option in legal] == ["burst"]
    assert view.battle_scene.cards[("hand", burst.uid)].border_color == "green"
    assert not game.usage_options(0, no_target)[0]["ok"]
    assert not view.battle_scene.cards[("hand", no_target.uid)].playable


def test_usage_reasons_are_concise_and_prioritized(qapp, db, view):
    """多择提示使用单行短类别，同时限制按鬼火/能量/等级/眩晕/目标/条件排序。"""
    from client.gui.card_options import concise_usage_reason, usage_card_option

    assert concise_usage_reason("爆能 X 需要至少 1 点能量") == "能量不足"
    db.cards[10010151] = F.card(
        10010151, token=True, level=3,
        methods=[F.method("burst", energy_cost=2)])
    db.cards[10010152] = F.card(
        10010152, token=True, cost=0, target=F.T(kind="choose", pool="friendly_defeated"))
    db.cards[10010153] = F.card(
        10010153, token=True, play_condition={"hand_count_ge": 99})
    db.cards[10010154] = F.card(10010154, token=True, shikigami=100199)
    start(view, mulligan=False)
    game = view.game
    card = F.give(game, 0, 10010151)
    no_target = F.give(game, 0, 10010152)
    condition = F.give(game, 0, 10010153)
    foreign = F.give(game, 0, 10010154)

    def reason(target, method_id=None):
        usage = next(option for option in game.usage_options(0, target)
                     if option["id"] == method_id)
        return usage_card_option(game, 0, target, usage).reason

    game.current.orb = 0
    game.current.shikigami[0].energy = 0
    assert reason(card, "burst") == "鬼火不足"
    game.current.orb = 3
    game.current.shikigami[0].health = 1  # 避免日和坊生命代偿掩盖能量不足
    assert reason(card, "burst") == "能量不足"
    game.current.shikigami[0].energy = 3
    assert reason(card, "burst") == "等级不足"
    game.current.shikigami[0].level = 3
    game.current.shikigami[0].stuns.append({"source": None})
    assert reason(card, "burst") == "式神眩晕"
    game.current.shikigami[0].stuns.clear()
    assert reason(no_target) == "无合法目标"
    assert reason(condition) == "条件不满足"
    assert reason(foreign) == "被效果限制"


def test_playable_card_uses_alpha_contour_glow_not_tight_box(qapp):
    from PySide6.QtCore import QSizeF
    from PySide6.QtGui import QPixmap
    from client.gui.battle_scene import BattleCardItem

    pixmap = QPixmap(40, 60)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setBrush(Qt.white)
    painter.setPen(Qt.NoPen)
    painter.drawEllipse(8, 4, 24, 52)
    painter.end()
    item = BattleCardItem(("hand", 99), size=QSizeF(40, 60))
    item.set_art(pixmap)

    def render():
        image = QImage(item.size.toSize(), QImage.Format_ARGB32)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        item.paint(painter, None)
        painter.end()
        return image

    item.playable = True
    assert item._operation_glow_color().name() == "#d9b96a"
    glowing = render()
    assert glowing.pixelColor(2, 2).alpha() == 0
    assert glowing.pixelColor(5, 30).alpha() > 0
    item.playable = False
    plain = render()
    assert plain.pixelColor(2, 2).alpha() == 0
    assert plain.pixelColor(5, 30).alpha() == 0


def test_operation_glow_bounds_cover_scene_update_region(qapp):
    from PySide6.QtCore import QRectF, QSizeF
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QGraphicsScene
    from client.gui.battle_scene import BattleCardItem

    item = BattleCardItem(("hand", 99), size=QSizeF(40, 60))
    item.set_art(QPixmap(40, 60))
    scene = QGraphicsScene()
    scene.addItem(item)
    item.playable = True
    scene.update()
    assert item.boundingRect() == QRectF(-4, -4, 48, 68)
    item.playable = False
    item.update()
    assert item.boundingRect() == QRectF(0, 0, 40, 60)


def test_phase_label_shows_two_lines_and_remaining_upgrades(qapp, view):
    start(view, mulligan=False,
          config=GameConfig(auto_skip_upgrade=False, extra_upgrade_turns=(1, 3)))
    game = view.game
    assert view._phase_lines() == ("玩家A 回合1", "升级阶段·剩余 2 次")
    assert view.phase_label.textFormat() == Qt.RichText
    assert "玩家A 回合1" in view.phase_label.text()
    assert '<div style="font-size:20px">升级阶段·剩余 2 次</div>' in view.phase_label.text()
    assert not hasattr(view.battle_scene, "upgrade_item")
    view.upgrade(1)
    settle(view)
    assert game.current.upgrades == 1
    assert view._phase_lines() == ("玩家A 回合1", "升级阶段·剩余 1 次")
    assert '<div style="font-size:20px">升级阶段·剩余 1 次</div>' in view.phase_label.text()


def test_handoff_preserves_phase_until_confirmed(qapp, view):
    start(view, mulligan=False)
    before = view.phase_label.text()
    assert view.end_turn()
    assert view._handoff_pending
    assert view.phase_label.text() == before
    view.confirm_handoff()
    assert "玩家B 回合1" in view.phase_label.text()


@pytest.mark.parametrize(("attribute", "keyword"), [
    ("keywords", "haste"), ("one_shot_keywords", "haste"),
    ("perm_keywords", "haste"), ("perm_keywords", "permanent_haste"),
])
def test_haste_assault_border_is_blue_for_all_keyword_sources(qapp, view, attribute, keyword):
    start(view, mulligan=False)
    shiki = view.game.current.shikigami[0]
    getattr(shiki, attribute).append(keyword)
    view.refresh()
    settle(view)
    item = view.battle_scene.cards[("shiki", 0, 0)]
    assert item.playable
    assert item.border_color == "blue"
    view.battle_scene._refresh_defeated_entity(0, 0, snapshot={"keywords": [keyword]})
    assert item.border_color == "blue"


def test_haste_upgrade_border_remains_yellow(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    view.game.current.shikigami[1].one_shot_keywords.append("haste")
    view.refresh()
    settle(view)
    item = view.battle_scene.cards[("shiki", 0, 1)]
    assert view.game.state.phase == "upgrade"
    assert item.playable
    assert item.border_color == "yellow"


def test_one_shot_haste_border_returns_yellow_after_assault(qapp, view):
    start(view, mulligan=False)
    shiki = view.game.current.shikigami[0]
    shiki.one_shot_keywords.append("haste")
    view.refresh()
    settle(view)
    assert view.battle_scene.cards[("shiki", 0, 0)].border_color == "blue"
    view.assault(0)
    settle(view)
    assert "haste" not in shiki.one_shot_keywords
    assert view.battle_scene.cards[("shiki", 0, 0)].border_color == "yellow"


def test_opening_mulligan_start_requires_confirmation_before_scene(qapp, view):
    """阵容与先后手结束后先确认调度方，确认前不显示场况和起手。"""
    view.start_game(player_tuple("玩家A"), player_tuple("玩家B"), seed=7,
                    first=0, shuffle_team=False, config=GameConfig(auto_skip_upgrade=True))
    scene = view.battle_scene
    for _ in range(20):
        if scene._opening_stage is None:
            break
        scene._opening_frame = scene._opening_frames
        scene._advance_opening()
        qapp.processEvents()
    dialog = view._mulligan_start_dialog
    assert dialog is not None and dialog.isVisible()
    assert "由【玩家A】先进行调度初始手牌" in dialog.prompt.text()
    assert view.choice_dialog is None
    assert not scene.cards
    assert not view.cancel_target_button.isVisible()
    assert not hasattr(view, "default_target_button")
    assert not view.end_turn_button.isVisible()
    assert view.phase_label.text() == ""
    assert view.enemy_hand_label.text() == ""
    assert view.enemy_deck_label.text() == ""
    assert view.own_deck_label.text() == ""
    assert view.own_hand_label.text() == ""

    view._confirm_mulligan_start()
    qapp.processEvents()
    assert view._mulligan_start_dialog is None
    assert view.choice_dialog is not None
    assert scene.cards
    assert view.end_turn_button.isVisible()


def test_initial_mulligan_waits_for_opening_and_reviews_final_hand(qapp, view):
    view.start_game(player_tuple("玩家A"), player_tuple("玩家B"), seed=7,
                    first=0, shuffle_team=False, config=GameConfig(auto_skip_upgrade=True))
    scene = view.battle_scene
    assert scene._opening_stage == "preview"
    assert view.choice_dialog is None
    for _ in range(20):
        if scene._opening_stage is None:
            break
        scene._opening_frame = scene._opening_frames
        scene._advance_opening()
        qapp.processEvents()
    view._confirm_mulligan_start()
    dialog = view.choice_dialog
    assert dialog is not None and dialog._pending["kind"] == "mulligan"
    assert dialog.done_button.text() == "完成调度"
    player = view.game.state.players[0]
    final_hand = [card.uid for card in player.hand]
    dialog.done_button.click()
    qapp.processEvents()
    assert player.mulligan_done
    assert view.choice_dialog is dialog and dialog.isVisible()
    assert dialog.done_button.text() == "切换玩家"
    assert set(dialog.option_view.option_buttons) == set(final_hand)
    assert view._handoff_pending
    dialog.done_button.click()
    qapp.processEvents()
    assert view.choice_dialog is None
    assert view._handoff_pending
    assert scene.handoff_item.isVisible()
    assert not scene_items(view, "hand")
    view.confirm_handoff()
    qapp.processEvents()
    assert view.choice_dialog is not dialog
    assert view.choice_dialog._pending["player"] == 1
    assert view.viewer == 1


@pytest.mark.parametrize("replace_all", [False, True], ids=["ready", "third-replacement"])
def test_initial_mulligan_dialog_closes_before_each_handoff(qapp, view, replace_all):
    start(view)
    game = view.game
    for pi in (0, 1):
        player = game.state.players[pi]
        dialog = view.choice_dialog
        assert dialog is not None and dialog._pending["kind"] == "mulligan"
        assert set(dialog.option_view.option_buttons) == {card.uid for card in player.hand}
        replacements = 3 if replace_all else 1
        initial_height = dialog.height()
        for replacement in range(replacements):
            replaced = player.hand[0].uid
            target = dialog.option_view.option_widgets[0]
            QTest.mouseClick(target, Qt.LeftButton)
            QTest.mouseClick(dialog.option_view.option_buttons[replaced], Qt.LeftButton)
            qapp.processEvents()
            assert replaced not in {card.uid for card in player.hand}, (
                pi, replacement, dialog.option_view.selected,
                dialog.option_view._pan_origin)
            if replacement < replacements - 1:
                settle(view)
                assert view.choice_dialog is dialog
                assert dialog.isEnabled()
                assert set(dialog.option_view.option_buttons) == {
                    card.uid for card in player.hand}
                assert dialog.height() == initial_height
        if not replace_all:
            dialog.done_button.click()
            qapp.processEvents()
        assert player.mulligan_done
        settle_visuals(view)
        assert view._handoff_pending, (view.viewer, view._handoff_waiting,
                                       [p.mulligan_done for p in game.state.players])
        assert view.choice_dialog is dialog
        assert dialog.done_button.text() == "切换玩家"
        dialog.done_button.click()
        qapp.processEvents()
        assert view.choice_dialog is None
        assert view.battle_scene.handoff_item.isVisible()
        assert not scene_items(view, "hand")
        view.confirm_handoff()
        settle(view)
        assert view.viewer == (pi + 1) % 2
    assert game.state.phase == "battle"


def test_initial_mulligan_has_no_hand_or_deck_visual_events(qapp, view):
    start(view)
    before = len(view.game.state.timeline)
    assert view.mulligan(view.game.current.hand[0].uid)
    assert view.ready()
    entries = view.game.state.timeline[before:]
    assert not any(entry.get("v") in ("hand", "deck") for entry in entries)
    assert not any(entry.get("v") == "hand" and entry.get("burst")
                   for entry in entries)


def test_initial_mulligan_completion_has_no_hand_motion(qapp, view, monkeypatch):
    start(view)
    scene = view.battle_scene
    calls = []
    original = scene._animate_position

    def record(item, target, *args, **kwargs):
        if item.key[0] in ("hand", "deck_back", "deck_top", "deck_move"):
            calls.append((item.key, item.pos(), target))
        return original(item, target, *args, **kwargs)

    monkeypatch.setattr(scene, "_animate_position", record)
    events = []
    original_event = scene._start_hand_event

    def record_event(event):
        events.append((event.get("u"), event.get("reason"), event.get("from"),
                       event.get("_t"), event.get("_central")))
        return original_event(event)

    monkeypatch.setattr(scene, "_start_hand_event", record_event)
    initial = [(index, entry.get("u"), entry.get("reason"))
               for index, entry in enumerate(view.game.state.timeline)
               if entry.get("v") == "hand"]
    deferred = []
    for pi in (0, 1):
        assert view.mulligan(view.game.state.players[pi].hand[0].uid)
        settle(view)
        assert view.ready()
        settle_visuals(view)
        assert view._handoff_pending
        deferred.append([(entry.get("u"), entry.get("reason"), entry.get("_t"))
                         for entry in view._deferred_visuals if entry.get("v") == "hand"])
        view.confirm_handoff()
        settle(view)

    assert not calls, (events, initial, deferred)


def test_initial_mulligan_keeps_background_scene_stable(qapp, view, monkeypatch):
    start(view)
    scene = view.battle_scene
    hand_keys = {key for key in scene.cards if key[0] == "hand"}
    calls = []
    original = scene.sync_state

    def record(*args, **kwargs):
        calls.append((args, kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(scene, "sync_state", record)
    assert view.mulligan(view.game.current.hand[0].uid)
    while view.timeline_queue:
        view.play_next_timeline()
    qapp.processEvents()

    assert not calls
    assert {key for key in scene.cards if key[0] == "hand"} == hand_keys
    assert view.choice_dialog is not None


def test_mulligan_rebuild_keeps_dialog_geometry_stable(qapp, view, monkeypatch):
    """同数候选换牌时不得短暂收起选项区，否则主窗口右侧会随弹窗缩放矢闪。"""
    start(view)
    dialog = view.choice_dialog
    initial = dialog.size()
    sizes = []
    original = dialog.resizeEvent

    def record(event):
        sizes.append(dialog.size())
        original(event)

    monkeypatch.setattr(dialog, "resizeEvent", record)
    uid = view.game.current.hand[0].uid
    QTest.mouseClick(dialog.option_view.option_widgets[0], Qt.LeftButton)
    qapp.processEvents()
    QTest.mouseClick(dialog.option_view.option_buttons[uid], Qt.LeftButton)
    qapp.processEvents()

    assert all(size == initial for size in sizes), sizes
    assert dialog.size() == initial


def test_mulligan_log_counts_follow_hotseat_viewer(qapp, view):
    start(view)
    for pi in (0, 1):
        player = view.game.state.players[pi]
        detail = f"{player.name} 调度了一张手牌（剩余 2 次）"
        generic = f"{player.name} 进行了调度"
        assert view.mulligan(player.hand[0].uid)
        settle(view)
        assert detail in log_lines(view)
        assert generic not in log_lines(view)
        assert view.ready()
        settle_visuals(view)
        assert view._handoff_pending
        view.confirm_handoff()
        settle(view)
        assert detail not in log_lines(view)
        assert generic in log_lines(view)
        assert all("剩余" not in line or not line.startswith(player.name)
                   for line in log_lines(view))


def test_playable_hand_has_no_blue_frame(qapp, view):
    start(view, mulligan=False)
    item = view.battle_scene.cards[("hand", view.game.current.hand[0].uid)]
    item.playable = True
    item.targetable = item.dragging = False
    image = QImage(item.size.toSize(), QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    assert image.pixelColor(2, 2).name() != "#75b9d1"


def test_hand_deck_text_contrast_and_visible_outer_margins(qapp, view):
    start(view, mulligan=False)
    view.apply_theme("light", THEMES["light"])
    for label in (view.enemy_hand_label, view.enemy_deck_label,
                  view.own_deck_label, view.own_hand_label, view.phase_label,
                  view.order_label, view.upgrade_label):
        assert f"color: {THEMES['light']['text']}" in label.styleSheet()
        assert "font-weight: 600" in label.styleSheet()
    for button in (view.log_button, view.result_back):
        assert button.testAttribute(Qt.WA_TranslucentBackground)
        assert f"color: {THEMES['light']['text']}" in button.styleSheet()
    assert view.end_turn_button.testAttribute(Qt.WA_TranslucentBackground)
    scene = view.battle_scene
    assert scene.cards[("player", 0)].x() == 12
    assert scene.log_item.x() == 12
    hand = max((item for key, item in scene.cards.items()
                if key[0] == "hand" and item.player == 0), key=lambda item: item.x())
    assert hand.x() + hand.size.width() == 1588

    from client.gui.battle_scene import HAND_SIZE, layout_positions
    positions = layout_positions(view.game, view.viewer)
    for key in ("enemy_hand_label", "enemy_deck", "own_deck", "own_hand_label"):
        assert positions[(key,)].x() == 1350
    wide = layout_positions(view.game, view.viewer, scene_width=1800)
    rightmost_hand = max(wide[("hand", card.uid)].x()
                         for card in view.game.current.hand) + HAND_SIZE.width()
    assert rightmost_hand == 1788
    assert wide[("end_turn",)] == QPointF(1632, 348)


def test_summoned_fifth_shikigami_keeps_refresh_and_next_upgrade_available(qapp, db, view):
    """召唤物只占战斗区、不改变准备区座次，离场后不保留气绝小卡。"""
    from client.gui.battle_scene import layout_positions

    summon_id = 900001
    card_id = 10010151
    db.shikigami[summon_id] = F.shiki(summon_id, kind="summon")
    db.cards[card_id] = F.card(
        card_id, token=True, steps=[F.Step(op="summon", shikigami=summon_id)])
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    view.upgrade(1)
    settle(view)
    card = F.give(view.game, 0, card_id)
    view.refresh()
    settle(view)
    ready_before = [layout_positions(view.game, view.viewer)[("shiki", 0, index)]
                    for index in range(4)]

    assert view.play_card(card.uid)
    settle(view)
    game = view.game
    assert len(game.state.players[0].shikigami) == 5
    positions = layout_positions(game, view.viewer)
    summon_key = ("shiki", 0, 4)
    assert [positions[("shiki", 0, index)] for index in range(4)] == ready_before
    assert positions[summon_key].x() == 646 and positions[summon_key].y() == 460
    summoned_item = view.battle_scene.cards[summon_key]
    assert summoned_item.pos() == positions[summon_key]
    assert summoned_item.isVisible()
    assert summoned_item.pixmap is not None and not summoned_item.pixmap.isNull()

    summoned = game.state.players[0].shikigami[4]
    summoned.health = 0
    game.check_defeated(Ref(player=0, shikigami=4), reason="测试")
    game._drain_queue()
    assert summoned.despawned and game.state.players[0].combat_index is None

    view.refresh()
    settle(view)
    assert summon_key not in view.battle_scene.cards
    assert summon_key not in layout_positions(game, view.viewer)
    assert view.end_turn()
    settle(view)

    assert game.state.active == view.viewer == 1
    assert game.state.phase == "upgrade"
    legal = game.legal_upgrade_indices(1)
    assert legal
    assert view.battle_scene.cards[("shiki", 1, legal[0])].playable
    assert view.upgrade(legal[0])
    settle(view)
    assert game.state.phase == "battle"


def test_player_item_has_original_avatar_orbs_and_badges(qapp, view):
    start(view, mulligan=False)
    player = view.game.current
    player.assault_boosts.append({"power": 2, "shield": 3})
    view.refresh()
    settle(view)
    item = view.battle_scene.cards[("player", 0)]
    assert item.avatar_shape == "circle"
    assert item.health == player.health and item.max_health == player.max_health
    assert item.orb == player.orb and item.assaults_left == player.assaults_left
    assert item.inspire_power == 2 and item.inspire_shield == 3


def test_player_item_paints_combined_assault_component(qapp, view, monkeypatch):
    """出击组件：力量/护甲分居两侧，特殊关键字替换中央图标并同步剩余次数。"""
    from client.gui import battle_scene

    start(view, mulligan=False)
    player = view.game.current
    player.assault_boosts.append({"power": 2, "shield": -1})
    player.ext["boost_keyword"] = "combo"
    player.assaults_left = 0
    view.refresh()
    item = view.battle_scene.cards[("player", view.viewer)]
    assert item.assault_keyword == "combo"
    assert item.assaults_left == 0
    used = []
    original = battle_scene.ui_pixmap

    def recording_pixmap(relative, **kwargs):
        used.append(relative)
        return original(relative, **kwargs)

    monkeypatch.setattr(battle_scene, "ui_pixmap", recording_pixmap)
    image = QImage(240, 150, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    assert "stats/power.png" in used
    assert "stats/weak.png" in used
    assert "assault/连击.png" in used
    assert "assault/出击次数.png" not in used

    used.clear()
    item.assault_keyword = None
    item.assaults_left = 1
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    assert "assault/出击次数.png" in used


def test_player_item_paints_health_and_signed_shield_icons(qapp, view, monkeypatch):
    from client.gui import battle_scene

    start(view, mulligan=False)
    view.game.current.shield = -3
    view.refresh()
    item = view.battle_scene.cards[("player", view.viewer)]
    used = []
    original = battle_scene.ui_pixmap

    def recording_pixmap(relative, **kwargs):
        used.append(relative)
        return original(relative, **kwargs)

    monkeypatch.setattr(battle_scene, "ui_pixmap", recording_pixmap)
    image = QImage(240, 150, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    assert "stats/health.png" in used
    assert "stats/weak.png" in used
    assert "stats/shield.png" not in used

    used.clear()
    item.shield = 3
    image = QImage(240, 150, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    assert "stats/shield.png" in used
    assert "stats/weak.png" not in used


def test_player_health_icon_preserves_native_aspect(qapp, view, monkeypatch):
    from client.gui import battle_scene

    start(view, mulligan=False)
    item = view.battle_scene.cards[("player", view.viewer)]
    item.shield = 0
    original = battle_scene.ui_pixmap
    color = QColor("#123456")

    def native_pixmap(relative, **kwargs):
        if relative == "stats/health.png":
            pixmap = QPixmap(63, 77)
            pixmap.fill(color)
            return pixmap
        return original(relative, **kwargs)

    monkeypatch.setattr(battle_scene, "ui_pixmap", native_pixmap)
    image = QImage(240, 150, QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    xs = []
    ys = []
    for y in range(image.height()):
        for x in range(image.width()):
            if image.pixelColor(x, y) == color:
                xs.append(x)
                ys.append(y)
    width = max(xs) - min(xs) + 1
    height = max(ys) - min(ys) + 1
    assert height == 34
    assert width / height == pytest.approx(63 / 77, abs=0.025)


def test_card_detail_hides_deck_builder_copy_count(qapp, view, monkeypatch):
    start(view, mulligan=False)
    seen = {}

    def capture(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture)
    view.show_card_detail(view.game.current.hand[0])
    labels = seen["dialog"].findChildren(QLabel, "cardCount")
    assert labels and all(label.isHidden() for label in labels)


def test_scene_card_art_preserves_ratio_and_visible_outer_margins(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    for key, max_size in ((("hand", view.game.current.hand[0].uid), (180, 256)),
                          (("shiki", 0, 0), (148, 210))):
        item = scene.cards[key]
        pixmap = item.pixmap
        assert pixmap is not None and not pixmap.isNull()
        assert item.size.width() / item.size.height() == pytest.approx(
            pixmap.width() / pixmap.height())
        assert item.size.width() <= max_size[0]
        assert item.size.height() <= max_size[1]
    assert scene.cards[("player", 0)].x() == 12
    own_hand = max((item for key, item in scene.cards.items()
                    if key[0] == "hand" and item.player == 0), key=lambda item: item.x())
    assert own_hand.x() + own_hand.size.width() == 1588


def test_hand_drag_ghost_uses_quarter_native_height(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("hand", view.game.current.hand[0].uid)]
    assert item.size.height() == 256
    item.playable = True
    origin = item.scenePos()
    scene.drag_controller.press(item, origin)
    scene.drag_controller.move(origin + QPointF(180, -90))
    assert scene.drag_controller.drag_ghost is not None
    assert scene.drag_controller.drag_ghost.boundingRect().height() == pytest.approx(128)
    scene.drag_controller.cancel()


def test_scene_card_art_geometry_change_is_notified(qapp, view, monkeypatch):
    start(view, mulligan=False)
    item = view.battle_scene.cards[("hand", view.game.current.hand[0].uid)]
    called = []
    monkeypatch.setattr(item, "prepareGeometryChange", lambda: called.append(True))
    item.set_art(item.pixmap)
    assert called


def test_shiki_detail_uses_diy_card_art(qapp, view, monkeypatch):
    start(view, mulligan=False)
    seen = {}

    def capture(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture)
    view.show_shiki_detail(Ref(player=0, shikigami=0))
    dialog = seen["dialog"]
    pixmap = dialog.main_art_label.pixmap()
    assert pixmap is not None and not pixmap.isNull()
    assert dialog.main_art_label.width() / dialog.main_art_label.height() == pytest.approx(
        dialog.main_art_pixmap.width() / dialog.main_art_pixmap.height(), abs=0.2)


def test_hand_detail_uses_owner_seat_level_color(qapp, view, monkeypatch):
    start(view, mulligan=False)
    card = next(card for card in view.game.current.hand
                if view.db.cards[card.id].shikigami == 100102)
    seen = {}

    class Detail:
        def __init__(self, *args, level_color=None, **kwargs):
            seen["level_color"] = level_color

        def exec(self):
            return QDialog.Rejected

    monkeypatch.setattr("client.gui.battle.CardDetailDialog", Detail)
    view.show_card_detail(card)
    assert seen["level_color"] == "cyan"


@pytest.mark.parametrize("zone", ["form", "field"])
def test_public_instance_detail_uses_actual_owner_seat(qapp, view, monkeypatch, zone):
    from client.gui.card_options import CardOption
    from core.model import FieldState

    start(view, mulligan=False)
    card = CardInstance(uid=880100, id=10010201)
    opponent = view.game.state.players[1]
    if zone == "form":
        opponent.shikigami[1].form = card
    else:
        opponent.fields.append(FieldState(card=card, intensity=3))
    view.game.current.shikigami[1].home_slot = None
    seen = {}

    class Detail:
        def __init__(self, *args, level_color=None, **kwargs):
            seen["level_color"] = level_color

        def exec(self):
            return QDialog.Rejected

    monkeypatch.setattr("client.gui.battle.CardDetailDialog", Detail)
    option = CardOption(card.uid, view.db.cards[card.id], instance=card)
    view.show_card_option_detail(option)
    assert seen["level_color"] == "cyan"


def test_shiki_detail_uses_seat_level_color(qapp, view, monkeypatch):
    start(view, mulligan=False)
    seen = {}

    def capture(_shiki, _db, *, seat=None, height=None):
        seen["seat"] = seat

    monkeypatch.setattr("client.gui.details.shikigami_pixmap", capture)
    from client.gui.details import ShikigamiDetailDialog
    ShikigamiDetailDialog(view.game, Ref(player=0, shikigami=2), 0, view)
    assert seen["seat"] == 2


def test_upgrade_focus_only_highlights_legal_shikigami(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    scene = view.battle_scene
    legal = set(view.game.legal_upgrade_indices(0))
    assert legal
    overlay = scene.focus_overlay
    assert overlay.isVisible()
    path = overlay.path()
    for index in range(4):
        item = scene.cards[("shiki", 0, index)]
        center = item.sceneBoundingRect().center()
        assert item.playable == (index in legal)
        assert path.contains(center) == (index not in legal)
    assert path.contains(scene.cards[("player", 0)].sceneBoundingRect().center())
    assert view._phase_lines()[1] == "升级阶段·剩余 1 次"
    assert not view.upgrade_label.isHidden()
    assert set(scene.upgrade_badges) == legal
    for index, badge in scene.upgrade_badges.items():
        shiki = scene.cards[("shiki", 0, index)]
        assert not badge.pixmap().isNull()
        assert badge.y() + badge.boundingRect().height() <= shiki.y()
        assert badge.zValue() > overlay.zValue()


def test_upgrade_focus_requires_current_legal_action(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    scene = view.battle_scene
    assert scene.focus_overlay.isVisible()
    assert scene.focus_overlay.path().elementCount() > 40  # 轮廓而非矩形孔洞
    scene.sync_state(view.game, 0, view.hand_info(), False)
    assert not scene.focus_overlay.isVisible()
    scene.sync_state(view.game, 1, {}, True)
    assert not scene.focus_overlay.isVisible()


def test_untargeted_assault_drag_highlights_only_source_and_arrow(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    source = scene.cards[("shiki", 0, 0)]
    enemy_player = scene.cards[("player", 1)]
    other = scene.cards[("shiki", 0, 1)]
    scene.drag_controller.press(source, source.scenePos())
    scene.drag_controller.move(source.scenePos() + QPointF(180, -90))
    assert scene.drag_controller.dragged
    assert source.opacity() == 1
    path = scene.focus_overlay.path()
    assert not path.contains(source.sceneBoundingRect().center())
    assert path.contains(enemy_player.sceneBoundingRect().center())
    assert path.contains(other.sceneBoundingRect().center())
    assert scene.drag_controller.drag_arrow.isVisible()
    scene.drag_controller.cancel()
    assert not scene.focus_overlay.isVisible()


def test_direct_assault_focus_does_not_highlight_default_player(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    source = scene.cards[("shiki", 0, 0)]
    source.keywords.append("direct")
    view.game.state.players[1].combat_index = 0
    scene.focus_for_drag(source)
    path = scene.focus_overlay.path()
    assert not path.contains(source.sceneBoundingRect().center())
    assert path.contains(scene.cards[("player", 1)].sceneBoundingRect().center())
    assert path.contains(scene.cards[("shiki", 1, 0)].sceneBoundingRect().center())
    scene.drag_controller.cancel()


def test_player_orb_and_turn_button_stay_bounded(qapp, view):
    start(view, mulligan=False)
    view.apply_theme("light", THEMES["light"])
    player = view.game.current
    player.orb = 6
    player.graveyard.extend(list(player.hand[:2])
                            if isinstance(player.graveyard, list) else [])
    view.refresh()
    settle(view)
    item = view.battle_scene.cards[("player", 0)]
    assert item.orb == 4
    assert item.orb_display_count == 4
    assert item.orb_overflow == 0
    assert not hasattr(item, "graveyard_count")
    assert not hasattr(view, "field_labels")
    assert view.end_turn_button.width() == view.end_turn_button.height() == 208
    assert "border-radius: 104px" in view.styleSheet()
    assert "text-align: center" in view.styleSheet()
    assert view.end_turn_button.mask().isNull()
    assert view.end_turn_button.iconSize() == view.end_turn_button.size()


def test_battle_window_minimum_height_fits_common_900px_window(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    try:
        win.go("hotseat")
        start(win.pages["hotseat"], mulligan=False)
        win.show()
        qapp.processEvents()
        assert win.minimumSizeHint().height() <= 900
    finally:
        win.close()


def test_battle_view_keeps_aspect_ratio_with_letterboxing(qapp, view):
    start(view, mulligan=False)
    view.resize(1000, 1000)
    view.show()
    qapp.processEvents()
    battle_view = view.battle_view
    transform = battle_view.transform()
    assert transform.m11() == pytest.approx(transform.m22())
    mapped = battle_view.mapFromScene(view.battle_scene.sceneRect()).boundingRect()
    viewport = battle_view.viewport().rect()
    assert mapped.left() >= viewport.left() - 1
    assert mapped.top() >= viewport.top() - 1
    assert mapped.right() <= viewport.right() + 1
    assert mapped.bottom() <= viewport.bottom() + 1


def test_scene_hand_and_controls_fit_horizontally_with_fixed_turn_center(
        qapp, db, tmp_path, monkeypatch):
    from client.gui import cardart
    from tests.test_gui_builder import _cardart_config

    library_dir = tmp_path / "library"
    monkeypatch.setattr(cardart, "library_root", lambda: library_dir)
    cardart.clear_cardart_caches()
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    try:
        win.go("hotseat")
        view = win.pages["hotseat"]
        start(view, mulligan=False)
        card = view.game.state.players[0].hand[0]
        cdef = db.cards[card.id]
        _cardart_config(library_dir, cdef.id, cdef.version, "#336699")
        view.refresh()
        settle(view)
        win.resize(1600, 900)
        win.show()
        qapp.processEvents()

        scene = view.battle_scene
        assert view.battle_view.scene() is scene
        for item in scene_items(view, "hand"):
            rect = item.sceneBoundingRect()
            assert scene.sceneRect().left() <= rect.left()
            assert rect.right() <= scene.sceneRect().right()
        for proxy in (scene.menu_item, scene.log_item):
            assert scene.sceneRect().contains(
                proxy.sceneBoundingRect())
        assert scene.end_turn_item.sceneBoundingRect().center() == QPointF(
            scene.sceneRect().width() - 64, 452)
        assert scene.cards[("hand", card.uid)].pixmap is not None
        assert win.height() <= 900 and win.minimumSizeHint().height() <= 900
    finally:
        win.close()
        cardart.clear_cardart_caches()


def test_scene_labels_do_not_occlude_shikigami(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene

    def proxy(widget):
        return next(item for item in scene.items()
                    if hasattr(item, "widget") and item.widget() is widget)

    shiki_rects = [item.sceneBoundingRect() for item in scene_items(view, "shiki")]
    for widget in (view.phase_label, view.own_hand_label):
        rect = proxy(widget).sceneBoundingRect()
        assert all(not rect.intersects(shiki_rect) for shiki_rect in shiki_rects)
    assert view.target_label.isHidden()
    assert view.error_label.isHidden()


def test_shiki_placeholder_contains_name_level_and_stats(qapp, view):
    start(view, mulligan=False)
    view.resize(1600, 900)
    view.show()
    qapp.processEvents()
    item = view.battle_scene.cards[("shiki", 0, 0)]
    shiki = view.game.state.players[0].shikigami[0]
    assert view.db.shikigami[shiki.id].name in item.shiki_text
    assert f"等级 {shiki.level}" in item.shiki_text
    assert f"力量 {shiki.eff_power}" in item.shiki_text
    assert item.size.height() == 210


def test_combat_zone_reuses_items_and_returns_them_to_preparation(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    combatant = scene.cards[("shiki", 0, 0)]
    origin = combatant.pos()
    view.assault(0)
    settle(view)
    assert scene.cards[("shiki", 0, 0)] is combatant
    assert combatant.pos() != origin
    assert combatant.y() < scene.cards[("shiki", 0, 1)].y()
    view.game.state.players[0].combat_index = None
    view.refresh()
    settle(view)
    assert scene.cards[("shiki", 0, 0)] is combatant
    assert combatant.pos() == origin


def test_assault_timer_finishes_and_refreshes_public_state(qapp, view):
    import time

    start(view, mulligan=False)
    view.timeline_timer.setInterval(1)
    enemy = view.game.state.players[1]
    before = enemy.health + enemy.shield + sum(
        shiki.health + shiki.shield for shiki in enemy.shikigami)
    assert view.assault(0)
    deadline = time.monotonic() + 2
    while view.timeline_queue and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.005)
    qapp.processEvents()
    settle(view)
    assert not view.timeline_queue
    after = enemy.health + enemy.shield + sum(
        shiki.health + shiki.shield for shiki in enemy.shikigami)
    assert after < before
    player_item = view.battle_scene.cards[("player", 1)]
    assert (player_item.health, player_item.shield) == (enemy.health, enemy.shield)
    target_text = view.battle_scene.cards[("shiki", 1, 0)].shiki_text
    assert f"生命 {enemy.shikigami[0].health}/{enemy.shikigami[0].max_health}" in target_text
    assert any("战斗开始" in message for _owner, message in view.played_timeline)
    assert view.end_turn_button.isEnabled()


def test_assault_consumption_refreshes_player_before_battle(qapp, view):
    """确认出击并消耗加成后，牌手快照先于出击动画刷新次数与加成。"""
    start(view, mulligan=False)
    player = view.game.current
    player.assault_boosts.append({"power": 2, "shield": 1})
    player.ext["boost_keyword"] = "combo"
    before = len(view.game.state.timeline)
    assert view.assault(0)
    entries = view.game.state.timeline[before:]
    stat = next(entry for entry in entries if entry.get("v") == "stat"
                and entry.get("p") == 0 and entry.get("s") is None)
    assault = next(entry for entry in entries if entry.get("v") == "assault")
    assert entries.index(stat) < entries.index(assault)
    assert stat["r"]["assaults_left"] == 0
    assert stat["r"]["inspire_power"] == 0
    assert stat["r"]["inspire_shield"] == 0
    assert stat["r"]["assault_keyword"] is None

    scene = view.battle_scene
    scene.reset_animations()
    scene.sync_state(view.game, 0, view.hand_info(), True,
                     pending_entries=entries, play_pending=False)
    scene.play_visual_event(stat)
    item = scene.cards[("player", 0)]
    assert item.assaults_left == 0
    assert item.inspire_power == item.inspire_shield == 0
    assert item.assault_keyword is None
    settle_visuals(view)


def test_combat_card_boost_consumption_emits_player_snapshot(qapp, db, view):
    """允许战斗牌消耗出击加成时，也在战斗结算前生成牌手刷新快照。"""
    db.cards[10010154] = F.card(10010154, card_type="combat", token=True, steps=[])
    start(view, mulligan=False)
    player = view.game.current
    player.orb = 9
    player.ext["boost_flags"] = [{"kind": "combat_card"}]
    player.assault_boosts.append({"power": 3, "shield": 0})
    card = F.give(view.game, 0, 10010154)
    before = len(view.game.state.timeline)
    assert view.play_card(card.uid)
    entries = view.game.state.timeline[before:]
    stats = [entry for entry in entries if entry.get("v") == "stat"
             and entry.get("p") == 0 and entry.get("s") is None]
    assert stats[-1]["r"]["inspire_power"] == 0, [
        (entry.get("v"), entry.get("r")) for entry in entries]
    assert player.assault_boosts == []


def test_scene_both_combatants_do_not_overlap_preparation(qapp, view):
    start(view, mulligan=False)
    view.game.state.players[0].combat_index = 0
    view.game.state.players[1].combat_index = 0
    view.refresh()
    settle(view)
    scene = view.battle_scene
    enemy = scene.cards[("shiki", 1, 0)]
    own = scene.cards[("shiki", 0, 0)]
    assert enemy.y() < own.y()
    assert not enemy.sceneBoundingRect().intersects(own.sceneBoundingRect())
    preparation = [item for key, item in scene.cards.items()
                   if key[0] == "shiki" and key[2] != 0]
    assert all(not combatant.sceneBoundingRect().intersects(item.sceneBoundingRect())
               for combatant in (enemy, own) for item in preparation)
    assert scene.sceneRect().contains(enemy.sceneBoundingRect())
    assert scene.sceneRect().contains(own.sceneBoundingRect())
    assert enemy.pos() == QPointF(646, 220)
    assert own.pos() == QPointF(646, 460)


def test_battle_entities_use_diy_small_card_renderer(qapp, view, monkeypatch):
    from client.gui import battle_scene

    calls = []
    monkeypatch.setattr(battle_scene, "entity_pixmap",
                        lambda shiki, db, *, seat, form=None, cache_context=None, height=None, show_defeated_countdown=True, **_kwargs:
                        calls.append((shiki, seat, form)), raising=False)
    start(view, mulligan=False)
    expected = {id(s) for p in view.game.state.players for s in p.shikigami}
    assert expected <= {id(call[0]) for call in calls}
    assert {call[0].id for call in calls} == set(view.db.shikigami)
    shiki = view.game.current.shikigami[0]
    form = view.db.cards[shiki.id * 100 + 1]
    shiki.form = CardInstance(uid=9999, id=form.id)
    calls.clear()
    view.refresh()
    assert any(call[2] == form for call in calls)


def test_loading_indicator_uses_real_tenths(qapp):
    from client.gui.loading import LoadingIndicator

    now = [0.0]
    seen = []
    indicator = LoadingIndicator("正在准备对局", seen.append, clock=lambda: now[0])
    indicator.start()
    assert seen[-1] == "正在准备对局 0.0s"
    now[0] = 0.19
    indicator.tick()
    assert seen[-1] == "正在准备对局 0.1s"
    now[0] = 0.21
    indicator.tick()
    assert seen[-1] == "正在准备对局 0.2s"
    indicator.stop()
    now[0] = 1.0
    indicator.tick()
    assert seen[-1] == "正在准备对局 0.2s"
    indicator.start(total=12)
    assert seen[-1] == "正在准备对局（0/12） 0.0s"
    indicator.set_progress(3, 12)
    now[0] = 1.21
    indicator.tick()
    assert seen[-1] == "正在准备对局（3/12） 0.2s"


def test_scene_loading_lifecycle(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    assert not scene.loading_item.isVisible()
    scene.show_loading("正在准备对局")
    assert scene.loading_item.isVisible()
    assert "0.0s" in scene.loading_item.toPlainText()
    scene.loading_tick()
    scene.hide_loading()
    assert not scene.loading_item.isVisible()
    assert not scene.loading._timer.isActive()


def test_opening_and_turn_start_banners(qapp, view):
    start(view, finish_opening=False)
    scene = view.battle_scene
    assert scene._opening_stage == "preview"
    assert scene.opening_item.isVisible() and scene.opening_timer.isActive()
    while scene._opening_stage != "order":
        scene._opening_frame = scene._opening_frames
        scene._advance_opening()
    assert scene._opening_stage == "order"
    scene.hide_opening()
    start(view, mulligan=False)
    scene.hide_opening()
    view.end_turn()
    settle(view)
    assert scene.banner_pixmap_item.property("assetName") == "your_turn_dark"
    assert scene.banner_pixmap_item.isVisible() and scene.banner_timer.isActive()
    scene.hide_banner()
    assert not scene.banner_item.isVisible() and not scene.banner_pixmap_item.isVisible()
    scene.show_banner("回合开始")
    view.return_to_menu()
    assert not scene.banner_timer.isActive() and not scene.banner_item.isVisible()


def test_scene_sources_have_independent_legal_targets(qapp, db, view):
    shiki_card_id = 10010151
    character_card_id = 10010152
    db.cards[shiki_card_id] = F.card(
        shiki_card_id, token=True, target=F.T(kind="choose", pool="enemy_shikigami"))
    db.cards[character_card_id] = F.card(
        character_card_id, token=True, target=F.T(kind="choose", pool="enemy_character"))
    start(view, mulligan=False)
    view.game.current.shikigami[0].keywords.append("hunt")
    shiki_card = F.give(view.game, 0, shiki_card_id)
    character_card = F.give(view.game, 0, character_card_id)
    view.refresh()
    settle(view)

    scene = view.battle_scene
    hunt = scene.cards[("shiki", 0, 0)]
    non_hunt = scene.cards[("shiki", 0, 1)]
    shiki_source = scene.cards[("hand", shiki_card.uid)]
    character_source = scene.cards[("hand", character_card.uid)]
    enemy_ref = Ref(player=1, shikigami=0)
    assert enemy_ref in hunt.legal_targets
    assert Ref(player=1) not in hunt.legal_targets
    assert non_hunt.legal_targets == []
    assert enemy_ref in shiki_source.legal_targets
    assert Ref(player=1) not in shiki_source.legal_targets
    assert enemy_ref in character_source.legal_targets
    assert Ref(player=1) in character_source.legal_targets
    assert shiki_source.target_required and character_source.target_required
    assert hunt.legal_targets is not shiki_source.legal_targets
    assert shiki_source.legal_targets is not character_source.legal_targets
    normal = scene.cards[("hand", view.game.current.hand[0].uid)]
    assert normal.legal_targets == []


def test_non_hunt_drag_outside_source_assaults(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    calls = []
    monkeypatch.setattr(view, "assault", lambda index, target=None:
                        calls.append((index, target)) or True)
    drag = scene.drag_controller
    drag.press(item, item.scenePos())
    drag.move(item.scenePos() + QPointF(180, -90))
    drag.release(item.scenePos() + QPointF(180, -90))
    assert calls == [(0, None)]


def test_drag_click_and_return_to_source_cancel(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    details, calls = [], []
    monkeypatch.setattr(view, "show_shiki_detail", details.append)
    monkeypatch.setattr(view, "assault", lambda index, target=None:
                        calls.append((index, target)) or True)
    origin = item.scenePos()
    scene.drag_controller.press(item, origin)
    scene.drag_controller.release(origin)
    assert details == [] and calls == []
    scene.drag_controller.press(item, origin)
    scene.drag_controller.move(origin + QPointF(180, 0))
    scene.drag_controller.release(origin)
    assert calls == []
    scene.inputs_open = False
    assert scene.drag_controller.press(item, origin) is False


def test_hunt_and_targeted_card_require_legal_drop(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.current.shikigami[0].keywords.append("hunt")
    card_id = 10010151
    view.db.cards[card_id] = F.card(
        card_id, token=True, target=F.T(kind="choose", pool="enemy_shikigami"))
    card = F.give(view.game, 0, card_id)
    view.refresh()
    settle(view)
    assaults, plays = [], []
    monkeypatch.setattr(view, "assault", lambda index, target=None:
                        assaults.append((index, target)) or True)
    monkeypatch.setattr(view, "play_card", lambda uid, usage_id=..., target=None, from_drag=False:
                        plays.append((uid, target)) or True)
    enemy = scene.cards[("shiki", 1, 0)]
    drop = enemy.scenePos() + QPointF(20, 20)
    shiki_item = scene.cards[("shiki", 0, 0)]
    scene.drag_controller.press(shiki_item, shiki_item.scenePos())
    scene.drag_controller.move(drop)
    assert scene.drag_controller.dragged
    scene.drag_controller.release(drop)
    assert assaults == [(0, Ref(player=1, shikigami=0))]
    hand_item = scene.cards[("hand", card.uid)]
    scene.drag_controller.press(hand_item, hand_item.scenePos())
    scene.drag_controller.move(drop)
    assert scene.drag_controller.dragged
    scene.drag_controller.release(drop)
    assert plays == [(card.uid, Ref(player=1, shikigami=0))]

    for item in (shiki_item, hand_item):
        scene.drag_controller.press(item, item.scenePos())
        scene.drag_controller.move(QPointF(20, 450))
        assert scene.drag_controller.dragged
        scene.drag_controller.release(QPointF(20, 450))
    assert assaults == [(0, Ref(player=1, shikigami=0))]
    assert plays == [(card.uid, Ref(player=1, shikigami=0))]


def test_untargeted_card_drag_plays_without_target(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    card = F.give(view.game, 0, 10010101)
    view.refresh()
    settle(view)
    assert view.db.cards[card.id].target.kind != "choose"
    plays = []
    monkeypatch.setattr(view, "play_card", lambda uid, usage_id=..., target=None, from_drag=False:
                        plays.append((uid, target)) or True)
    item = scene.cards[("hand", card.uid)]
    drop = item.scenePos() + QPointF(-180, -160)
    scene.drag_controller.press(item, item.scenePos())
    scene.drag_controller.move(drop)
    path = scene.focus_overlay.path()
    assert path.contains(scene.cards[("player", 1)].sceneBoundingRect().center())
    assert path.contains(scene.cards[("shiki", 1, 0)].sceneBoundingRect().center())
    scene.drag_controller.release(drop)
    assert plays == [(card.uid, None)]


def test_drag_sources_require_current_legal_action(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    player = view.game.current
    card = F.give(view.game, 0, 10010101)
    player.assaults_left = 0
    player.orb = 0
    view.refresh()
    settle(view)
    shiki = scene.cards[("shiki", 0, 0)]
    hand = scene.cards[("hand", card.uid)]
    assert not shiki.playable and not hand.playable
    for item in (shiki, hand):
        assert scene.drag_controller.press(item, item.scenePos())
        scene.drag_controller.move(item.scenePos() + QPointF(180, -90))
        assert not scene.drag_controller.dragged
        assert scene.drag_controller.drag_ghost is None
        scene.drag_controller.cancel()

    player.assaults_left = 1
    player.orb = 1
    view.refresh()
    settle(view)
    assert shiki.playable and hand.playable
    view.game.current.shikigami[0].stuns.append({"kind": "normal"})
    view.refresh()
    settle(view)
    assert not shiki.playable


def test_scene_assault_playable_allows_energy_payment(qapp, view):
    start(view, mulligan=False)
    player = view.game.current
    shiki_state = player.shikigami[0]
    player.assaults_left = 0
    player.orb = 0
    player.ext["energy_assault"] = {"holder": [0, 0], "cost": 3}
    shiki_state.energy = 3
    view.refresh()
    settle(view)
    assert view.battle_scene.cards[("shiki", 0, 0)].playable

    shiki_state.energy = 2
    view.refresh()
    settle(view)
    assert not view.battle_scene.cards[("shiki", 0, 0)].playable


def test_scene_assault_playable_follows_enraged_attacker(qapp, view):
    start(view, mulligan=False)
    player = view.game.current
    player.shikigami[1].level = 1
    player.shikigami[1].keywords.append("enraged")
    view.refresh()
    settle(view)
    assert not view.battle_scene.cards[("shiki", 0, 0)].playable
    assert view.battle_scene.cards[("shiki", 0, 1)].playable


def test_scene_assault_playable_follows_combat_zone_lock(qapp, db, view):
    form_id = 10010151
    db.cards[form_id] = F.card(
        form_id, token=True, card_type="form", form_power=3, form_health=5,
        tags=["combat_lock"])
    start(view, mulligan=False)
    own, enemy = view.game.state.players
    own.shikigami[1].level = 1
    own.combat_index = 0
    enemy.combat_index = 0
    enemy.shikigami[0].form = CardInstance(uid=10000, id=form_id)
    view.refresh()
    settle(view)
    assert not view.battle_scene.cards[("shiki", 0, 1)].playable

    own.shikigami[1].keywords.append("remote")
    view.refresh()
    settle(view)
    assert view.battle_scene.cards[("shiki", 0, 1)].playable


def test_scene_native_render_heights(qapp, view, monkeypatch):
    from client.gui import battle_scene

    heights = []
    monkeypatch.setattr(battle_scene, "card_pixmap",
                        lambda _cdef, _db, **kwargs: heights.append(("card", kwargs.get("height"))))
    monkeypatch.setattr(battle_scene, "entity_pixmap",
                        lambda _shiki, _db, **kwargs: heights.append(("entity", kwargs.get("height"))))
    start(view)
    assert ("card", 256) in heights and ("entity", 210) in heights
    heights.clear()
    start(view, mulligan=False)
    assert ("card", 256) in heights and ("entity", 210) in heights


def test_scene_card_art_receives_runtime_display(qapp, db, view, monkeypatch):
    from client.gui import battle_scene

    calls = []

    def capture_pixmap(cdef, database, *, display=None, level_color=None, status=None,
                       cache_context=None, height=None, **_kwargs):
        calls.append((cdef, display, level_color))
        return None

    entity_calls = []

    def capture_entity(shiki, database, *, seat, form=None, cache_context=None, height=None,
                       show_defeated_countdown=True, **_kwargs):
        entity_calls.append((shiki, seat, form))
        return None

    monkeypatch.setattr(battle_scene, "card_pixmap", capture_pixmap)
    monkeypatch.setattr(battle_scene, "entity_pixmap", capture_entity)
    start(view, mulligan=False)
    card = next(card for card in view.game.current.hand
                if view.db.cards[card.id].shikigami == 100103)
    render = {"power+": 2, "health+": -1}
    runtime = {"cost": 1, "stats": "", "keywords": [], "render": render,
               "enhance": 0, "quest": None, "playable": True, "usage": []}
    monkeypatch.setattr(view, "hand_info", lambda: {card.uid: runtime})
    form_id = 10010151
    form = F.card(form_id, token=True, card_type="form", form_power=3, form_health=5)
    db.cards[form_id] = form
    shiki = view.game.current.shikigami[2]
    shiki.form = CardInstance(uid=10000, id=form_id)
    shiki.perm_power = 2
    shiki.health = 3
    calls.clear()
    view.refresh()
    settle(view)
    assert (view.db.cards[card.id], render, "purple") in calls
    assert (shiki, 2, form) in entity_calls


@pytest.fixture
def render_calls(view, monkeypatch):
    from client.gui import battle_scene

    calls = {"entity": [], "card": [], "cardback": []}
    for name in ("entity_pixmap", "card_pixmap", "cardback_pixmap"):
        original = getattr(battle_scene, name)

        def capture(*args, _original=original, _name=name, **kwargs):
            calls[_name.removesuffix("_pixmap")].append((args, kwargs))
            return _original(*args, **kwargs)

        monkeypatch.setattr(battle_scene, name, capture)
    return calls


def clear_render_calls(calls):
    for entries in calls.values():
        entries.clear()


def test_scene_unchanged_render_signature_reuses_only_stable_art(
        qapp, db, view, render_calls, monkeypatch):
    form = F.card(10010151, token=True, card_type="form", form_power=3, form_health=5)
    db.cards[form.id] = form
    start(view, mulligan=False)
    clear_render_calls(render_calls)
    view.refresh()
    settle(view)
    assert all(not entries for entries in render_calls.values())

    shiki = view.game.current.shikigami[0]
    for attribute, value in (("health", shiki.health - 1),
                             ("form", CardInstance(uid=10000, id=form.id)),
                             ("level", shiki.level + 1)):
        setattr(shiki, attribute, value)
        clear_render_calls(render_calls)
        view.refresh()
        settle(view)
        assert [call[0][0] for call in render_calls["entity"]] == [shiki]
        assert not render_calls["card"] and not render_calls["cardback"]

    for mutate in (lambda: shiki.keywords.append("piercing"),
                   lambda: shiki.ext.update(dyn_power=2)):
        mutate()
        clear_render_calls(render_calls)
        view.refresh()
        settle(view)
        assert [call[0][0] for call in render_calls["entity"]] == [shiki]
        assert not render_calls["card"] and not render_calls["cardback"]

    card = view.game.current.hand[0]
    runtime = view.hand_info()
    monkeypatch.setattr(view, "hand_info", lambda: runtime)
    runtime[card.uid]["render"] = {"power+": 2, "health+": -1}
    runtime[card.uid]["keywords"] = [*runtime[card.uid]["keywords"], "瞬发"]
    usage = runtime[card.uid]["usage"]
    runtime[card.uid]["usage"] = [dict(option, cost=0) for option in usage]
    clear_render_calls(render_calls)
    view.refresh()
    settle(view)
    assert [call[0][0].id for call in render_calls["card"]] == [card.id]
    assert not render_calls["entity"] and not render_calls["cardback"]

    runtime[card.uid]["usage"] = [dict(option, ok=False) for option in usage]
    view.refresh()
    settle(view)
    assert not view.battle_scene.cards[("hand", card.uid)].playable


def test_scene_unchanged_render_signature_invalidates_snapshot_view_and_reset(
        qapp, view, render_calls):
    start(view, mulligan=False)
    scene = view.battle_scene
    shiki = view.game.current.shikigami[0]
    snapshot = dict(power=shiki.eff_power - shiki.combat_power,
                    health=shiki.health, max_health=shiki.max_health,
                    combat_power=shiki.combat_power, shield=shiki.shield,
                    defeated=shiki.defeated, countdown=shiki.countdown,
                    revive_countdown=shiki.revive_countdown, revive_pending=False)
    clear_render_calls(render_calls)
    scene.play_visual_event({"k": "v", "v": "stat", "p": 0, "s": 0, "r": snapshot})
    assert [call[0][0] for call in render_calls["entity"]] == [shiki]
    clear_render_calls(render_calls)
    advance_visual_animations(scene)
    assert [call[0][0] for call in render_calls["entity"]] == [shiki]

    clear_render_calls(render_calls)
    view.viewer = 1
    view.refresh()
    settle(view)
    assert all(render_calls.values())

    clear_render_calls(render_calls)
    scene.reset_animations()
    view.refresh()
    settle(view)
    assert all(render_calls.values())


def test_scene_unchanged_render_signature_invalidates_visual_settings(
        qapp, view, render_calls, monkeypatch):
    from client.gui import battle_scene
    from client.gui.card_appearance import save_card_appearance
    from client.gui.ui_assets import load_gui_settings, named_cardbacks, save_gui_settings

    start(view, mulligan=False)
    scene = view.battle_scene
    clear_render_calls(render_calls)
    scene.set_text_color("#ffffff", "dark")
    view.refresh()
    settle(view)
    assert all(render_calls.values())

    card = view.game.current.hand[0]
    save_card_appearance(card.id, "blue")
    clear_render_calls(render_calls)
    view.refresh()
    settle(view)
    matching_copies = sum(hand_card.id == card.id for hand_card in view.game.current.hand)
    assert [call[0][0].id for call in render_calls["card"]] == [card.id] * matching_copies
    assert not render_calls["entity"] and not render_calls["cardback"]

    enemy_card = view.game.state.players[1].hand[0]
    enemy_card.mods["revealed"] = True
    clear_render_calls(render_calls)
    view.refresh()
    settle(view)
    assert [call[0][0].id for call in render_calls["card"]] == [enemy_card.id]

    original_owner_seat = battle_scene.card_owner_seat
    monkeypatch.setattr(
        battle_scene, "card_owner_seat",
        lambda game, player, cdef: 2 if cdef is not None and cdef.id == card.id
        else original_owner_seat(game, player, cdef))
    clear_render_calls(render_calls)
    view.refresh()
    settle(view)
    assert [call[0][0].id for call in render_calls["card"]] == [card.id] * matching_copies

    settings = load_gui_settings()
    settings["enemy_cardback"] = next(
        name for name in named_cardbacks() if name != settings["enemy_cardback"])
    save_gui_settings(settings)
    clear_render_calls(render_calls)
    scene.refresh_cardbacks()
    expected_enemy_backs = len(scene.deck_backs) // 2 + len(view.game.state.players[1].hand) - 1
    assert len(render_calls["cardback"]) == expected_enemy_backs
    assert not render_calls["entity"] and not render_calls["card"]
    clear_render_calls(render_calls)
    view.refresh()
    settle(view)
    assert all(not entries for entries in render_calls.values())


def test_scene_reset_then_resize_without_game(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    assert scene.deck_backs
    scene.reset_animations()
    assert scene.game is None
    scene.set_viewport_size(2000, 900)
    assert scene.layout_width == 2000


def test_scene_failed_render_is_retried_without_redrawing_successes(qapp, view, monkeypatch):
    from client.gui import battle_scene

    start(view, mulligan=False)
    scene = view.battle_scene
    shiki = view.game.current.shikigami[0]
    card = view.game.current.hand[0]
    original_entity = battle_scene.entity_pixmap
    original_card = battle_scene.card_pixmap
    failures = {"entity": True, "card": True}
    entity_attempts = []
    card_attempts = []

    def fail_entity_once(*args, **kwargs):
        entity_attempts.append(args[0])
        if failures["entity"] and args[0] is shiki:
            failures["entity"] = False
            return None
        return original_entity(*args, **kwargs)

    def fail_card_once(*args, **kwargs):
        card_attempts.append(args[0].id)
        if failures["card"] and args[0].id == card.id:
            failures["card"] = False
            return None
        return original_card(*args, **kwargs)

    monkeypatch.setattr(battle_scene, "entity_pixmap", fail_entity_once)
    monkeypatch.setattr(battle_scene, "card_pixmap", fail_card_once)
    scene.reset_animations()
    view.refresh()
    assert scene.cards[("shiki", 0, 0)].pixmap is None
    assert scene.cards[("hand", card.uid)].pixmap is None

    entity_attempts.clear()
    card_attempts.clear()
    view.refresh()
    assert entity_attempts == [shiki]
    assert card_attempts == [card.id]
    assert scene.cards[("shiki", 0, 0)].pixmap is not None
    assert not scene.cards[("shiki", 0, 0)].pixmap.isNull()
    assert scene.cards[("hand", card.uid)].pixmap is not None
    assert not scene.cards[("hand", card.uid)].pixmap.isNull()


def test_scene_direct_sync_state_viewer_change_invalidates_signatures(
        qapp, view, render_calls):
    from client import presentation as cli

    start(view, mulligan=False)
    scene = view.battle_scene
    clear_render_calls(render_calls)
    scene.sync_state(view.game, 1, cli.hand_cards_info(view.game, 1), False)
    assert scene.viewer == 1
    assert all(render_calls.values())


def test_drag_visuals_cancel_and_hand_left_click_has_no_detail(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.current.hand[0]
    details = []
    monkeypatch.setattr(view, "show_card_detail", details.append)
    hand = scene.cards[("hand", card.uid)]
    scene.drag_controller.press(hand, hand.scenePos())
    scene.drag_controller.release(hand.scenePos())
    assert details == []

    shiki = scene.cards[("shiki", 0, 0)]
    scene.drag_controller.press(shiki, shiki.scenePos())
    scene.drag_controller.move(shiki.scenePos() + QPointF(180, -90))
    assert scene.drag_controller.drag_ghost is not None
    assert scene.drag_controller.drag_arrow is not None
    assert scene.drag_controller.drag_ghost.zValue() == 100
    assert scene.drag_controller.drag_arrow.zValue() == 100
    scene.drag_controller.cancel()
    assert scene.drag_controller.drag_ghost is None
    assert scene.drag_controller.drag_arrow is None
    assert shiki.opacity() == 1


def test_mulligan_dialog_width_grows_to_five_cards_then_scrolls(qapp, view):
    start(view)
    dialog = view.choice_dialog
    player = view.game.current
    template = player.hand[0]
    player.hand[:] = [template]
    view.refresh()
    qapp.processEvents()
    assert view.choice_dialog is dialog
    one_width = dialog.option_view.width()

    player.hand[:] = [template.model_copy(update={"uid": 1000 + index, "hand_seq": index + 1})
                      for index in range(5)]
    view.refresh()
    qapp.processEvents()
    five_width = dialog.option_view.width()
    assert view.choice_dialog is dialog
    assert one_width < five_width
    assert dialog.option_view.widget().sizeHint().width() <= dialog.option_view.viewport().width()

    player.hand.append(template.model_copy(update={"uid": 1006, "hand_seq": 6}))
    view.refresh()
    qapp.processEvents()
    assert view.choice_dialog is dialog
    assert dialog.option_view.width() == five_width
    assert dialog.option_view.widget().sizeHint().width() > dialog.option_view.viewport().width()
    assert dialog.option_view.horizontalScrollBar().maximum() > 0
    done = next(button for button in dialog.findChildren(QPushButton)
                if button.text() == "完成调度")
    assert done.objectName() == "dialogButton"
    assert done.width() <= 100
    assert done.x() > dialog.width() / 2


def test_initial_mulligan_click_selection_keeps_dialog_operable(qapp, view):
    """首次选择只置灰其他卡，确认后仍能继续调度并完成，不出现全窗禁用。"""
    start(view)
    dialog = view.choice_dialog
    uid = dialog.option_view.options[0].answer
    QTest.mouseClick(dialog.option_view.option_widgets[0], Qt.LeftButton)
    qapp.processEvents()
    assert dialog.option_view.selected == uid
    assert dialog.isEnabled()

    dialog.option_view.confirm(uid)
    qapp.processEvents()
    assert view.game.current.mulligans_left == 2
    assert dialog.isEnabled()
    second = dialog.option_view.options[1].answer
    dialog.option_view.select(second)
    dialog.option_view.confirm(second)
    qapp.processEvents()
    assert view.game.current.mulligans_left == 1
    assert dialog.isEnabled()
    third = dialog.option_view.options[2].answer
    dialog.option_view.select(third)
    dialog.option_view.confirm(third)
    qapp.processEvents()
    assert view.game.current.mulligan_done
    assert dialog.isEnabled()
    dialog.done_button.click()
    qapp.processEvents()
    assert view._handoff_pending
    assert dialog.isEnabled()


def test_initial_mulligan_uses_dialog_without_activating_scene_hand(qapp, view):
    from client.gui.battle_scene import HAND_SIZE, OWN_HAND_Y

    start(view)
    scene = view.battle_scene
    items = scene_items(view, "hand", player=0)
    assert view.choice_dialog is not None
    assert all(item.y() == OWN_HAND_Y and item.default_size.width() == HAND_SIZE.width()
               for item in items)
    assert all(not item.playable for item in items)
    assert not scene.focus_overlay.isVisible()
    assert view.order_label.text() == "己方先手"
    assert view.order_label.isHidden()


def test_mulligan_answer_recovers_from_stale_context(qapp, view, monkeypatch):
    """作答时上下文已变化也重新同步弹窗，不能永久停留在全窗禁用状态。"""
    start(view)
    dialog = view.choice_dialog
    uid = dialog.option_view.options[0].answer
    monkeypatch.setattr(view, "mulligan_with_review",
                        lambda *_args: setattr(view, "viewer", 1) or False)
    dialog.option_view.select(uid)
    dialog.option_view.confirm(uid)
    qapp.processEvents()
    assert dialog.isEnabled()


def test_mulligan_failed_answer_reenables_same_pending_dialog(qapp, view, monkeypatch):
    """相同 pending 的作答失败也必须恢复可点击，不能因复用提前返回而灰屏。"""
    start(view)
    dialog = view.choice_dialog
    uid = dialog.option_view.options[0].answer
    monkeypatch.setattr(view, "mulligan_with_review", lambda *_args: False)
    dialog._answer(uid)
    pending = dialog._pending
    view._choice_key = (pending.get("kind"), pending.get("player"), pending.get("stage"),
                        tuple(pending.get("options", [])), repr(pending.get("previews")))
    dialog.setEnabled(False)  # 与 _answer 的禁用状态一致，随后同步相同 pending
    view._sync_pending_choice()
    qapp.processEvents()
    assert dialog.isEnabled()


def test_choice_immediate_feedback_restores_invalid_answer(qapp, db, view, monkeypatch):
    option_ids = [10010161, 10010162]
    for cid in option_ids:
        db.cards[cid] = F.card(cid, shikigami=100101, card_type="field", intensity=3)
    start(view, mulligan=False)
    game = view.game
    game._open_field_summon_pick(0, option_ids)
    view.refresh()
    dialog = view.choice_dialog
    answers = []
    real_answer = view.answer_pending

    def record_answer(value):
        answers.append(value)
        return real_answer(value)

    monkeypatch.setattr(view, "answer_pending", record_answer)
    invalid_id = 999999
    dialog._answer(invalid_id)
    assert dialog.isHidden()
    assert not dialog.isEnabled()
    assert answers == []
    qapp.processEvents()

    assert answers == [invalid_id]
    assert game.state.pending_choice["options"] == option_ids
    restored = view.choice_dialog
    assert restored is not None
    assert not restored.isHidden()
    assert restored.isEnabled()
    assert not view.error_label.isHidden()


def test_choice_session_boundary_return_to_menu_cancels_answer(
        qapp, db, view, monkeypatch):
    import sys

    option_ids = [10010161, 10010162]
    for cid in option_ids:
        db.cards[cid] = F.card(cid, shikigami=100101, card_type="field", intensity=3)
    start(view, mulligan=False)
    view.game._open_field_summon_pick(0, option_ids)
    view.refresh()
    dialog = view.choice_dialog
    dialog.option_view.select(option_ids[0])
    dialog.option_view.option_buttons[option_ids[0]].click()
    errors = []
    monkeypatch.setattr(sys, "excepthook", lambda *args: errors.append(args))

    assert view.return_to_menu()
    try:
        qapp.processEvents()
    except Exception as error:
        errors.append(error)
    assert errors == []
    assert view.game is None
    assert view.choice_dialog is None


def test_scene_commands_apply_through_existing_engine(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    scene = view.battle_scene
    upgrade = scene.cards[("shiki", 0, 1)]
    scene.drag_controller.press(upgrade, upgrade.scenePos())
    scene.drag_controller.release(upgrade.scenePos())
    settle(view)
    assert view.game.state.phase == "battle"
    assert view.game.current.shikigami[1].level == 1

    attacker = scene.cards[("shiki", 0, 0)]
    drop = attacker.scenePos() + QPointF(180, -90)
    scene.drag_controller.press(attacker, attacker.scenePos())
    scene.drag_controller.move(drop)
    scene.drag_controller.release(drop)
    settle(view)
    assert view.game.current.combat_index == 0
    assert view.game.current.assaults_left == 0
    assert view.game.current.orb == 0

    card = F.give(view.game, 0, 10010101)
    view.game.current.orb = 1
    view.refresh()
    settle(view)
    hand = scene.cards[("hand", card.uid)]
    drop = hand.scenePos() + QPointF(-180, -160)
    scene.drag_controller.press(hand, hand.scenePos())
    scene.drag_controller.move(drop)
    scene.drag_controller.release(drop)
    settle(view)
    assert card not in view.game.current.hand
    assert view.game.current.orb == 0
    assert view.pending_command is None


def test_play_card_error_is_visible_until_message_is_cleared(qapp, view):
    start(view, mulligan=False)
    card = view.game.current.hand[0]
    assert view.error_label.isHidden()
    assert not view.play_card(card.uid, usage_id="missing")
    assert not view.error_label.isHidden()
    assert view.error_label.text() == "该使用方式当前不可用"
    view.error_label.clear()
    assert view.error_label.isHidden()


def test_play_card_drop_target_validates_selected_usage(qapp, db, view):
    main_id, shiki_id, player_id = 10010121, 10010151, 10010152
    db.cards[shiki_id] = F.card(
        shiki_id, token=True, target=F.T(kind="choose", pool="enemy_shikigami"))
    db.cards[player_id] = F.card(
        player_id, token=True, target=F.T(kind="choose", pool="enemy_player"))
    db.cards[main_id] = F.card(
        main_id, card_type="reinforce", shikigami2=100102,
        options=[shiki_id, player_id])
    start(view, mulligan=False)
    card = F.give(view.game, 0, main_id)
    view.refresh()
    settle(view)
    assert not view.play_card(card.uid, usage_id="choice:0", target=Ref(player=1))
    assert card in view.game.current.hand
    assert view.play_card(card.uid, usage_id="choice:1", target=Ref(player=1))
    settle(view)
    assert card not in view.game.current.hand


def test_drag_method_targets_and_blank_drop_follow_selected_usage(qapp, db, view, monkeypatch):
    card_id = 10010151
    db.cards[card_id] = F.card(
        card_id, token=True, target=F.T(kind="choose", pool="enemy_shikigami"),
        methods=[F.method("player", target=F.T(kind="choose", pool="enemy_player")),
                 F.method("untargeted", target=F.T())])
    start(view, mulligan=False)
    scene = view.battle_scene
    commands = []
    real_apply = view.game.apply

    def record_apply(command):
        commands.append(dict(command))
        return real_apply(command)

    monkeypatch.setattr(view.game, "apply", record_apply)
    selected = ["untargeted"]

    def give_card():
        card = F.give(view.game, 0, card_id)
        view.game.current.orb = 1
        view.refresh()
        settle(view)
        return card, scene.cards[("hand", card.uid)]

    def drag(item, drop):
        scene.drag_controller.press(item, item.scenePos())
        scene.drag_controller.move(drop)
        assert scene.drag_controller.dragged
        scene.drag_controller.release(drop)

    card, hand = give_card()
    assert not hand.target_required
    assert hand.legal_targets == [Ref(player=1, shikigami=0), Ref(player=1)]
    own_player = scene.cards[("player", 0)]
    drag(hand, own_player.scenePos() + QPointF(20, 20))
    assert commands == [] and view.pending_command is None
    view.cancel_targeting()

    selected[0] = "player"
    enemy_player = scene.cards[("player", 1)]
    drag(hand, enemy_player.scenePos() + QPointF(20, 20))
    view.usage_dialog.option_view.select(selected[0])
    view.usage_dialog.option_view.confirm()
    qapp.processEvents()
    settle(view)
    assert commands == [{"op": "play_card", "uid": card.uid,
                         "play_method": "player", "target": Ref(player=1)}]

    card, hand = give_card()
    drag(hand, QPointF(20, 450))
    assert len(commands) == 1 and card in view.game.current.hand
    assert view.pending_command is None
    view.cancel_targeting()
    selected[0] = "untargeted"
    drag(hand, QPointF(20, 450))
    view.usage_dialog.option_view.select(selected[0])
    view.usage_dialog.option_view.confirm()
    qapp.processEvents()
    settle(view)
    assert commands[-1] == {"op": "play_card", "uid": card.uid,
                            "play_method": "untargeted"}
    assert card not in view.game.current.hand


@pytest.mark.parametrize("aura_grant", [False, True], ids=["defined", "aura-merged"])
def test_subcard_method_target_override_gui(qapp, db, view, aura_grant):
    main_id, sub_id = 10010121, 10010151
    base_target = F.T(kind="choose", pool="enemy_player")
    method_target = F.T(kind="choose", pool="enemy_shikigami")
    db.cards[sub_id] = F.card(
        sub_id, token=True, cost=0, target=base_target,
        methods=[F.method("mode", required=True,
                          target=None if aura_grant else method_target)])
    db.cards[main_id] = F.card(main_id, token=True, options=[sub_id])
    start(view, mulligan=False)
    if aura_grant:
        view.game.current.card_auras.append({
            "shikigami": 100101, "card_id": sub_id, "scope": "game",
            "grant_method": {"id": "mode", "target": method_target.model_dump()},
        })
    card = F.give(view.game, 0, main_id)
    view.refresh()
    settle(view)

    assert view.play_card(card.uid)
    assert view.pending_command == {"op": "play_card", "uid": card.uid, "choice": 0}
    assert view.legal_targets == [Ref(player=1, shikigami=0)]
    assert view.choose_target(Ref(player=1, shikigami=0))
    settle(view)
    assert card in view.game.current.zones["exiled"]


def test_drag_reinforce_targets_use_selected_subcard(qapp, db, view, monkeypatch):
    main_id, shiki_id, player_id = 10010121, 10010151, 10010152
    db.cards[shiki_id] = F.card(
        shiki_id, token=True, target=F.T(kind="choose", pool="enemy_shikigami"))
    db.cards[player_id] = F.card(
        player_id, token=True, target=F.T(kind="choose", pool="enemy_player"))
    db.cards[main_id] = F.card(
        main_id, card_type="reinforce", shikigami2=100102,
        options=[shiki_id, player_id])
    start(view, mulligan=False)
    scene = view.battle_scene
    commands = []
    real_apply = view.game.apply

    def record_apply(command):
        commands.append(dict(command))
        return real_apply(command)

    monkeypatch.setattr(view.game, "apply", record_apply)
    card = F.give(view.game, 0, main_id)
    view.game.current.orb = 1
    view.refresh()
    settle(view)
    hand = scene.cards[("hand", card.uid)]
    assert hand.target_required
    assert hand.legal_targets == [Ref(player=1, shikigami=0), Ref(player=1)]
    enemy_player = scene.cards[("player", 1)]
    scene.drag_controller.press(hand, hand.scenePos())
    scene.drag_controller.move(enemy_player.scenePos() + QPointF(20, 20))
    scene.drag_controller.release(enemy_player.scenePos() + QPointF(20, 20))
    view.usage_dialog.option_view.select("choice:1")
    view.usage_dialog.option_view.confirm()
    qapp.processEvents()
    settle(view)
    assert commands == [{"op": "play_card", "uid": card.uid,
                         "choice": 1, "target": Ref(player=1)}]

    card = F.give(view.game, 0, main_id)
    view.game.current.orb = 1
    view.refresh()
    settle(view)
    hand = scene.cards[("hand", card.uid)]
    scene.drag_controller.press(hand, hand.scenePos())
    scene.drag_controller.move(QPointF(20, 450))
    scene.drag_controller.release(QPointF(20, 450))
    assert len(commands) == 1 and card in view.game.current.hand
    assert view.pending_command is None


def test_target2_only_card_does_not_become_drag_primary_target(qapp, db, view):
    card_id = 10010151
    db.cards[card_id] = F.card(
        card_id, token=True, target2=F.T(kind="choose", pool="enemy_shikigami"))
    start(view, mulligan=False)
    scene = view.battle_scene
    card = F.give(view.game, 0, card_id)
    view.refresh()
    settle(view)
    hand = scene.cards[("hand", card.uid)]
    assert not hand.target_required and hand.legal_targets == []
    enemy = scene.cards[("shiki", 1, 0)]
    drop = enemy.scenePos() + QPointF(20, 20)
    scene.drag_controller.press(hand, hand.scenePos())
    scene.drag_controller.move(drop)
    scene.drag_controller.release(drop)
    assert view.pending_command == {"op": "play_card", "uid": card.uid}
    assert [key for key, _spec in view.target_specs] == ["target2"]
    assert card in view.game.current.hand
    view.cancel_targeting()


def test_scene_controls_show_public_counts_and_round_end_turn(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    outer = view.battle_page.layout()
    assert outer.itemAt(0).widget() is view.battle_view
    assert scene.end_turn_item.widget() is view.end_turn_button
    assert not scene.menu_item.isVisible()
    assert view.end_turn_button.minimumWidth() == view.end_turn_button.maximumWidth()
    assert view.end_turn_button.minimumHeight() == view.end_turn_button.maximumHeight()
    assert view.end_turn_button.minimumWidth() == view.end_turn_button.minimumHeight()
    assert view.end_turn_button.minimumWidth() >= 88
    assert view.enemy_hand_label.text() == (
        f"敌方手牌\n{len(view.game.state.players[1].hand)} 张")
    assert view.enemy_deck_label.text() == f"敌方牌库\n{len(view.game.state.players[1].deck)} 张"
    assert view.own_deck_label.text() == f"己方牌库\n{len(view.game.state.players[0].deck)} 张"
    assert view.own_hand_label.text() == f"己方手牌\n{len(view.game.current.hand)}/12 张"


def test_preparation_spread_aligns_combat_and_own_hand_label_positions(qapp, view):
    from PySide6.QtCore import QRectF
    from client.gui.battle_scene import SHIKI_SIZE, layout_positions

    start(view, mulligan=False)
    positions = layout_positions(view.game, view.viewer)
    own_x = [positions[("shiki", 0, index)].x() for index in range(4)]
    assert own_x[0] < 400
    assert own_x[2] - own_x[1] > own_x[1] - own_x[0]
    ready_center = (own_x[0] + own_x[-1] + SHIKI_SIZE.width()) / 2
    view.game.state.players[0].combat_index = 0
    combat_positions = layout_positions(view.game, view.viewer)
    combat_center = combat_positions[("shiki", 0, 0)].x() + SHIKI_SIZE.width() / 2
    assert ready_center == combat_center == 720
    enemy = positions[("enemy_hand_label",)]
    own = positions[("own_hand_label",)]
    assert enemy == QPointF(1350, 156)
    assert own == QPointF(1350, 680)
    for label in (view.enemy_hand_label, view.own_hand_label):
        assert (label.width(), label.height()) == (68, 64)
    enemy_rect = QRectF(enemy.x(), enemy.y(), 68, 64)
    own_rect = QRectF(own.x(), own.y(), 68, 64)
    enemy_deck = positions[("enemy_deck",)]
    own_deck = positions[("own_deck",)]
    enemy_deck_rect = QRectF(enemy_deck.x(), enemy_deck.y(), 68, 64)
    own_deck_rect = QRectF(own_deck.x(), own_deck.y(), 68, 64)
    assert enemy_deck_rect.top() - enemy_rect.bottom() == 48
    assert own_rect.top() - own_deck_rect.bottom() == 44
    assert not enemy_rect.intersects(enemy_deck_rect)
    assert not own_rect.intersects(own_deck_rect)


def test_deck_back_reference_geometry_mirrors_about_end_turn_button(qapp):
    from client.gui.battle_scene import (
        DECK_BACK_SIZE, END_TURN_SIZE, deck_back_layout, layout_positions,
    )

    expected = (
        (1508.885429, 196.179688, -65, 22),
        (1540.885429, 177.179688, -50, 21),
        (1562.885429, 164.179688, -45, 20),
    )
    button_center = layout_positions()[("end_turn",)] + QPointF(
        END_TURN_SIZE / 2, END_TURN_SIZE / 2)
    for index, (x, y, rotation, z_value) in enumerate(expected):
        position, actual_rotation, actual_z = deck_back_layout(1, index, 0)
        assert position.x() == pytest.approx(x)
        assert position.y() == pytest.approx(y)
        assert actual_rotation == pytest.approx(rotation) and actual_z == z_value
        enemy_center = position + QPointF(
            DECK_BACK_SIZE.width() / 2, DECK_BACK_SIZE.height() / 2)

        own_position, own_rotation, own_z = deck_back_layout(0, 2 - index, 0)
        own_center = own_position + QPointF(
            DECK_BACK_SIZE.width() / 2, DECK_BACK_SIZE.height() / 2)
        assert own_center.x() == pytest.approx(enemy_center.x())
        assert own_center.y() + enemy_center.y() == pytest.approx(2 * button_center.y())
        assert own_rotation == pytest.approx(-rotation) and own_z == z_value


def test_deck_count_labels_clear_rotated_deck_backs(qapp, view):
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QTransform
    from client.gui.battle_scene import (
        DECK_BACK_SIZE, SCENE_WIDTH, deck_back_layout, layout_positions,
    )

    start(view, mulligan=False)
    for scene_width in (SCENE_WIDTH, 1800):
        positions = layout_positions(
            view.game, view.viewer, scene_width=scene_width)
        for player, key, expected_y in (
                (0, "own_deck", 572), (1, "enemy_deck", 268)):
            label_rect = QRectF(positions[(key,)].x(), positions[(key,)].y(), 68, 64)
            for index in range(3):
                position, rotation, _ = deck_back_layout(
                    player, index, view.viewer, scene_width)
                center = position + QPointF(
                    DECK_BACK_SIZE.width() / 2, DECK_BACK_SIZE.height() / 2)
                back_rect = QTransform().rotate(rotation).mapRect(QRectF(
                    -DECK_BACK_SIZE.width() / 2, -DECK_BACK_SIZE.height() / 2,
                    DECK_BACK_SIZE.width(), DECK_BACK_SIZE.height()))
                back_rect.translate(center)
                assert not label_rect.intersects(back_rect)
            assert positions[(key,)] == QPointF(scene_width - 250, expected_y)
            assert label_rect.center().y() == expected_y + 32


def test_hotseat_new_games_use_random_seeds(qapp, view, monkeypatch):
    from types import SimpleNamespace
    import client.gui.battle as battle_module

    seeds = iter((42, 43))
    monkeypatch.setattr(battle_module, "secrets", SimpleNamespace(
        randbits=lambda _bits: next(seeds)), raising=False)
    seen = []
    original = battle_module.new_game

    def record_seed(*args, **kwargs):
        seen.append(kwargs["seed"])
        return original(*args, **kwargs)

    monkeypatch.setattr(battle_module, "new_game", record_seed)
    openings = []
    for _ in range(2):
        view.start_game(player_tuple("玩家A"), player_tuple("玩家B"),
                        first=0, shuffle_team=False)
        openings.append([card.id for card in view.game.state.players[0].hand])
        settle(view)
    assert seen == [42, 43]
    assert openings[0] != openings[1]


def test_new_mulligan_replaces_previous_game_scene(qapp, view):
    """新对局首次调度即绑定新游戏与新场况，不保留上一场终局数值。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    previous = view.game
    previous.state.players[0].health = 0
    previous.current.shikigami[0].health = 0
    previous.state.winner = 1
    view.refresh()
    assert scene.cards[("player", 0)].health == 0
    assert "生命 0/" in scene.cards[("shiki", 0, 0)].shiki_text

    start(view)
    assert view.game is not previous
    assert scene.game is view.game
    assert scene.cards[("player", 0)].health == 30
    shiki = view.game.current.shikigami[0]
    assert f"生命 {shiki.health}/{shiki.max_health}" in scene.cards[("shiki", 0, 0)].shiki_text


def test_deck_top_overlay_drag_plays_level_one_without_orb(qapp, view):
    from core.model import FieldState

    start(view, mulligan=False)
    game = view.game
    player = game.current
    cid = 10010151
    view.db.cards[cid] = F.card(cid, shikigami=100101, token=True, steps=[])
    top = CardInstance(uid=990001, id=cid)
    player.deck.insert(0, top)
    view.db.cards[10010152] = F.card(
        10010152, shikigami=100101, card_type="field", intensity=10, token=True)
    player.fields.append(FieldState(
        card=CardInstance(uid=990002, id=10010152), intensity=10,
        keywords=["deck_top_play"]))
    player.orb = 0
    player.shield = 0
    player.shikigami[0].level = 3
    health = player.health
    view.refresh()
    settle(view)

    scene = view.battle_scene
    item = scene.cards[("deck_top", 0)]
    assert item.payload is top and item.playable
    assert item.border_color == "blue"
    assert ("deck_top", 1) not in scene.cards
    scene.drag_controller.item = item
    scene.drag_controller.dragged = True
    scene.drag_controller.release(QPointF(0, 0))

    assert top in player.graveyard
    assert player.orb == 0
    assert player.health == health - 2
    assert ("deck_top", 0) not in scene.cards or scene.cards[("deck_top", 0)].payload is not top


def test_deck_top_overlay_refreshes_during_deck_changes(qapp, view):
    from core.model import FieldState

    start(view, mulligan=False)
    game = view.game
    player = game.current
    for cid in (10010151, 10010154):
        view.db.cards[cid] = F.card(cid, shikigami=100101, token=True, steps=[])
    first = CardInstance(uid=990001, id=10010151)
    second = CardInstance(uid=990003, id=10010154)
    player.deck.insert(0, first)
    view.db.cards[10010152] = F.card(
        10010152, shikigami=100101, card_type="field", intensity=10, token=True)
    player.fields.append(FieldState(
        card=CardInstance(uid=990002, id=10010152), intensity=10,
        keywords=["deck_top_play"]))
    player.shikigami[0].level = 3
    view.refresh()
    settle(view)
    scene = view.battle_scene
    item = scene.cards[("deck_top", 0)]
    old_art = item.pixmap.cacheKey()

    player.deck.insert(0, second)
    scene.sync_state(game, view.viewer, {}, True,
                     pending_entries=[{"v": "stat", "p": 0, "s": 0, "r": {}}],
                     play_pending=False)

    assert item.payload is second
    assert item.pixmap.cacheKey() != old_art
    assert item.rotation() == 0
    scene.focus_for_drag(item)
    assert not scene.focus_overlay.isVisible()


def assert_deck_count_layout(scene, own_count, enemy_count):
    from client.gui.battle_scene import layout_positions
    from client.gui.ui_assets import cardback_pixmap

    own_keys = ([("deck_back", 0, index)
                 for index in range(3 - min(3, own_count), 3)] if own_count else [])
    enemy_keys = [("deck_back", 1, index) for index in range(min(3, enemy_count))]
    if own_count == 0:
        own_keys = [("deck_back", 0, 2)]
    if enemy_count == 0:
        enemy_keys = [("deck_back", 1, 0)]
    assert sorted(key for key in scene.deck_backs if key[1] == 0) == own_keys
    assert sorted(key for key in scene.deck_backs if key[1] == 1) == enemy_keys

    positions = layout_positions(scene.game, scene.viewer,
                                 scene_width=scene.layout_width)
    for player, count in ((0, own_count), (1, enemy_count)):
        for index in range(3):
            key = ("deck_back", player, index)
            if key not in scene.deck_backs:
                continue
            item = scene.deck_backs[key]
            side = "own" if player == scene.viewer else "enemy"
            if count == 0:
                from client.gui.ui_assets import empty_deck_pixmap
                light = scene.game.state.players[player].ext.get("deck_out_burn") is not None
                expected = empty_deck_pixmap(light)
            else:
                expected = cardback_pixmap(side).copy(6, 0, 264, 512)
            assert item.pixmap.toImage() == expected.toImage()
            assert item.pos() == positions[key]
            expected_rotations = ((45, 50, 65) if player == scene.viewer
                                  else (-65, -50, -45))
            assert item.rotation() == pytest.approx(expected_rotations[index])
            assert item.zValue() == (20 + index if player == scene.viewer else 22 - index)


@pytest.mark.parametrize("burn_value", (0, 1))
@pytest.mark.parametrize("own_count", (3, 2, 1, 0))
@pytest.mark.parametrize("enemy_count", (3, 2, 1, 0))
def test_deck_count_empty_deck_settings_and_resize_share_layout(
        qapp, view, own_count, enemy_count, burn_value):
    start(view, mulligan=False)
    scene = view.battle_scene
    for player, count in enumerate((own_count, enemy_count)):
        state = view.game.state.players[player]
        state.deck[:] = state.deck[:count]
        if player == 0:
            state.ext["deck_out_burn"] = burn_value
        else:
            state.ext.pop("deck_out_burn", None)
    view.refresh()
    settle(view)
    assert_deck_count_layout(scene, own_count, enemy_count)

    scene.refresh_cardbacks()
    assert_deck_count_layout(scene, own_count, enemy_count)
    scene.set_viewport_size(2000, 900)
    assert_deck_count_layout(scene, own_count, enemy_count)


def test_shiki_normal_status_only_shows_core_fields(qapp, db, view):
    form_id = 10010151
    db.cards[form_id] = F.card(form_id, name="测试形态", card_type="form")
    start(view, mulligan=False)
    shiki = view.game.state.players[0].shikigami[0]
    shiki.energy = 3
    shiki.shield = 4
    shiki.countdown = 2
    shiki.form = CardInstance(uid=10000, id=form_id)
    shiki.keywords.append("critical")
    shiki.invocations.append({"name": "测试灵咒"})
    view.refresh()
    item = view.battle_scene.cards[("shiki", 0, 0)]
    assert db.shikigami[shiki.id].name in item.shiki_text
    assert f"等级 {shiki.level}" in item.shiki_text
    assert f"力量 {shiki.eff_power}　生命 {shiki.health}/{shiki.max_health}" in item.shiki_text
    assert "护甲/破甲 4　倒计时 2" in item.shiki_text
    assert all(text not in item.shiki_text for text in ("能量", "形态", "贯通", "灵咒"))


def test_card_detail_hides_runtime_summary(qapp, db):
    cdef = F.card(10010151, name="运行时详情卡")
    runtime = {
        "cost": 0, "stats": "力量 +2　护甲 +1", "keywords": ["瞬发", "贯通"],
        "enhance": 2, "quest": "委托：已 1/2", "playable": False,
        "usage": [{"label": "常规", "ok": False, "reason": "条件未满足"}],
    }
    dialog = CardDetailDialog(cdef, db, runtime=runtime)
    assert not hasattr(dialog, "runtime_label")
    labels = [label.text() for label in dialog.findChildren(QLabel)]
    assert all(not text.startswith(("所属式神：", "子类型：", "当前状态"))
               for text in labels)
    assert dialog.mechanism_panel is not None
    dialog.close()

    static = CardDetailDialog(cdef, db)
    assert not hasattr(static, "runtime_label")
    static.close()


def test_card_detail_uses_only_matching_hand_info(qapp, view, monkeypatch):
    start(view, mulligan=False)
    card = view.game.state.players[0].hand[0]
    seen = []

    def capture_exec(dialog):
        seen.append(dialog)
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    monkeypatch.setattr(view, "hand_info", lambda: {
        card.uid: {"cost": 0, "stats": "手牌唯一运行时标记", "keywords": [],
                   "enhance": 0, "quest": None, "playable": True, "usage": []},
    })
    view.show_card_detail(card)
    assert not hasattr(seen[-1], "runtime_label")

    monkeypatch.setattr(view, "hand_info", lambda: {})
    view.show_card_detail(card)
    assert not hasattr(seen[-1], "runtime_label")


def test_card_detail_passes_structured_render_stats(qapp, db, monkeypatch):
    from client.gui import widgets

    cdef = db.cards[10010101]
    seen = {}

    def capture_pixmap(card_def, database, *, display=None, level_color=None, height=None):
        seen.update(card_def=card_def, database=database, display=display,
                    level_color=level_color)
        return None

    monkeypatch.setattr(widgets, "card_pixmap", capture_pixmap)
    dialog = CardDetailDialog(cdef, db, runtime={"render": {"power+": 1, "health+": -2}})
    assert seen == {"card_def": cdef, "database": db,
                    "display": {"power+": 1, "health+": -2}, "level_color": None}
    dialog.close()


def test_battle_card_detail_hides_environment_switch(qapp, view, monkeypatch):
    """对局详情只显示当前版本，构筑详情仍可切换数据环境。"""
    start(view, mulligan=False)
    card = F.give(view.game, 0, 10010101)
    view.db.raw_cards[card.id] = {
        "versions": {"history": [{"date": 20200101}, {"date": 20260720}]}}
    seen = {}
    monkeypatch.setattr(QDialog, "exec", lambda dialog: seen.setdefault("dialog", dialog))
    view.show_card_detail(card)
    assert seen["dialog"].version_combo is None
    builder_dialog = CardDetailDialog(view.db.cards[card.id], view.db)
    assert builder_dialog.version_combo is not None
    builder_dialog.close()


def test_card_detail_appends_only_enhance_missing_from_badges(qapp, db, view, monkeypatch):
    spell_id, combat_id = 10010151, 10010152
    db.cards[spell_id] = F.card(spell_id, token=True, steps=[
        F.Step(op="damage", amount={"enhance": True, "base": 5},
               target=F.T(kind="all", pool="projectile"))])
    db.cards[combat_id] = F.card(combat_id, token=True, card_type="combat", steps=[
        F.Step(op="buff_power", amount={"enhance": True, "base": 1},
               target=F.T(kind="self"))])
    start(view, mulligan=False)
    spell = F.give(view.game, 0, spell_id)
    combat = F.give(view.game, 0, combat_id)
    view.game.current.card_mods[spell_id] = {"enhance": 2}
    view.game.current.card_mods[combat_id] = {"enhance": 2}
    suffixes = {}

    def capture_pixmap(cdef, _db, **kwargs):
        suffixes[cdef.id] = kwargs.get("description_suffix")
        return QPixmap(263, 512)

    monkeypatch.setattr("client.gui.widgets.card_pixmap", capture_pixmap)
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.Rejected)
    view.show_card_detail(spell)
    view.show_card_detail(combat)
    assert suffixes[spell_id] == "（伤害+2）"
    assert suffixes[combat_id] is None


def test_awaken_detail_separates_permanent_and_form_base(qapp, view, monkeypatch):
    start(view, mulligan=False)
    shiki = view.game.state.players[0].shikigami[0]
    definition = view.db.shikigami[shiki.id]
    awaken = F.card(10010909, shikigami=shiki.id, subtype="awaken",
                    awaken_power=2, awaken_health=2)
    form = F.card(10010910, shikigami=shiki.id, card_type="form",
                  form_power=2, form_health=6)
    view.db.cards[awaken.id] = awaken
    view.db.cards[form.id] = form
    shiki.awakened = awaken.id
    shiki.form = CardInstance(uid=9999, id=form.id)
    shiki.perm_power = 3
    shiki.perm_health = 4
    shiki.temp_power = 9
    seen = {}

    def capture(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture)
    view.show_shiki_detail(Ref(player=0, shikigami=0))
    dialog = seen["dialog"]
    assert f"力量 {definition.power + 3}" in dialog.main_card_text
    assert f"生命 {definition.health + 4}" in dialog.main_card_text
    assert "力量 12" not in dialog.main_card_text
    assert "觉醒" in dialog.main_card_text
    assert form.form_power == 2
    assert form.form_health == 6
    assert dialog.form_art_label.size() == dialog.main_art_label.size()

    awaken.name = "觉醒·巫蛊师"
    view.show_shiki_detail(Ref(player=0, shikigami=0))
    assert "觉醒·巫蛊师" in seen["dialog"].main_card_text
    assert "觉醒·觉醒·" not in seen["dialog"].main_card_text

    shiki.awakened = None
    view.show_shiki_detail(Ref(player=0, shikigami=0))
    assert f"力量 {definition.power}" in seen["dialog"].main_card_text
    assert f"生命 {definition.health}" in seen["dialog"].main_card_text


def test_revealed_enemy_hand_detail_is_static(qapp, view, monkeypatch):
    start(view, mulligan=False)
    card = view.game.state.players[1].hand[0]
    card.mods["revealed"] = True
    seen = {}

    def capture(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture)
    monkeypatch.setattr(view, "hand_info", lambda: {
        card.uid: {"cost": 0, "stats": "不得展示敌方运行时", "keywords": [],
                   "enhance": 0, "quest": None, "playable": True, "usage": []},
    })
    view.show_card_detail(card)
    assert not hasattr(seen["dialog"], "runtime_label")


def test_hidden_enemy_hand_has_no_detail_signal(qapp, view):
    from PySide6.QtWidgets import QGraphicsSceneMouseEvent

    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.state.players[1].hand[0]
    item = scene.cards[("hand", card.uid)]
    details = []
    scene.read_detail_requested.connect(lambda kind, payload: details.append((kind, payload)))
    event = QGraphicsSceneMouseEvent(QEvent.GraphicsSceneMouseRelease)
    event.setButton(Qt.RightButton)
    event.setScenePos(item.scenePos())
    item.mouseReleaseEvent(event)
    assert item.cdef is None
    assert details == []


def test_shiki_runtime_details_cover_registered_state(qapp, db, view, monkeypatch):
    form_id = 10010151
    awaken_id = 10010152
    db.cards[form_id] = F.card(form_id, name="测试形态", card_type="form",
                               text="[唯一]。形态原文")
    db.cards[awaken_id] = F.card(awaken_id, name="测试觉醒", text="觉醒原文")
    db.invocations["测试灵咒"] = InvocationDef(name="测试灵咒", text="灵咒原文")
    start(view, mulligan=False)
    shiki = view.game.state.players[0].shikigami[0]
    shiki.energy = 3
    shiki.shield = 4
    shiki.faction = "青岚"
    shiki.perm_power = 1
    shiki.temp_power = 2
    shiki.combat_power = 3
    shiki.perm_health = 4
    shiki.temp_health = 5
    shiki.keywords.append("piercing")
    shiki.one_shot_keywords.append("barrier")
    shiki.perm_keywords.append("haste")
    shiki.immunities.append({"kind": "combat_damage"})
    shiki.stuns.append({"kind": "normal"})
    shiki.defeated = True
    shiki.revive_countdown = 2
    shiki.countdown = 2
    shiki.countdown_initial = 3
    shiki.countdown_once = True
    shiki.countdown_source = shiki.id
    shiki.countdown_block = F.block(countdown=3)
    shiki.form = CardInstance(uid=10000, id=form_id)
    shiki.awakened = awaken_id
    shiki.delayed.append({"block": F.block(when="on_battle_end"),
                          "chosen": Ref(player=1, shikigami=0), "uses": 2,
                          "origin": None})
    shiki.invocations.append({
        "name": "测试灵咒", "player": 1, "source": Ref(player=1, shikigami=1),
        "power": 1, "health": -1, "bonus": 2, "mod_power": 3, "mod_health": -2,
    })
    shiki.attack_buffs.append({"power": 2, "keywords": [("piercing", "keywords")]})
    shiki.keep_shield = True
    shiki.keep_fragile = True
    shiki.dying = True
    shiki.despawned = True
    shiki.ext.update({"dyn_power": 3, "dyn_health": -2, "power_zero": True,
                      "recorded_card": "其他扩展不得导出"})
    seen = {}

    def capture_exec(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    view.show_shiki_detail(Ref(player=0, shikigami=0))
    dialog = seen["dialog"]
    assert dialog.column_names == ["main", "form", "status", "mechanisms"]
    assert dialog.form_card.size() == dialog.main_art_label.size()
    assert dialog.status_panel.maximumHeight() == 512
    assert dialog.mechanism_panel.maximumHeight() == 512
    assert not hasattr(dialog, "status_label")
    text = "\n".join(item["text"] for item in dialog.status_mechanisms)
    assert f"力量 {shiki.eff_power}" not in text
    assert f"生命 {shiki.health}/{shiki.max_health}" not in text
    assert "派系 青岚" not in text
    assert "延迟能力" in text and "on_battle_end" in text and "次数 2" in text
    assert "玩家B" in text and db.shikigami[view.game.state.players[1].shikigami[0].id].name in text
    assert any(item["name"] == "测试灵咒" and "灵咒原文" in item["text"]
               for item in dialog.status_mechanisms)
    assert "类型：normal" in text
    keyword_names = {"贯通", "屏障", "迅捷"}
    assert keyword_names <= {item["name"] for item in dialog.status_mechanisms}
    runtime_text = "\n".join(item["text"] for item in dialog.status_mechanisms
                             if item["name"] not in keyword_names)
    assert all(word not in runtime_text for word in (
        "护甲/破甲", "能量", "永久修正", "临时修正", "动态光环合计", "力量覆写",
        "免疫", "气绝", "倒计时", "基础 力量", "增强 +2", "修饰 力量", "攻击后到期强化",
        "保留护甲", "保留破甲", "濒死", "已离场"))
    assert "inv_mod" not in runtime_text and "'block'" not in runtime_text
    assert "其他扩展不得导出" not in runtime_text
    assert all(key not in runtime_text for key in
               ("transform_origin", "switch_origin", "coffin_origin"))

    normal_text = view.battle_scene.cards[("shiki", 0, 0)].shiki_text
    assert all(word not in normal_text for word in
               ("能量", "形态", "觉醒", "贯通", "延迟能力", "测试灵咒",
                "攻击后到期", "动态光环", "濒死", "保留护甲"))


@pytest.mark.parametrize("empty_column", ["form", "status", "mechanisms"])
def test_shiki_detail_omits_empty_optional_columns(qapp, view, monkeypatch, empty_column):
    from client.gui.details import ShikigamiDetailDialog

    start(view, mulligan=False)
    if empty_column == "status":
        monkeypatch.setattr("client.gui.details.shiki_status_mechanisms", lambda *_args: [])
    if empty_column == "mechanisms":
        monkeypatch.setattr("client.gui.details.shikigami_mechanisms", lambda *_args, **_kwargs: [])
    dialog = ShikigamiDetailDialog(view.game, Ref(player=0, shikigami=0), 0, view)
    assert empty_column not in dialog.column_names
    dialog.close()


def test_shikigami_mechanisms_include_extra_status_keywords_in_order(qapp, view):
    from client.gui.mechanisms import shikigami_mechanisms

    start(view, mulligan=False)
    shiki = view.game.state.players[0].shikigami[0]
    shiki.keywords.append("critical")
    ref = Ref(player=0, shikigami=0)
    names = [item["name"] for item in shikigami_mechanisms(
        view.game, ref, status_texts=["获得[吸血]与[暴击]"])]
    assert names[-2:] == ["吸血", "暴击"]
    assert names.count("暴击") == 1


def test_secret_delayed_target_follows_holder_perspective(qapp, view, monkeypatch):
    start(view, mulligan=False)
    shiki = view.game.state.players[0].shikigami[0]
    delayed = {"block": F.block(when="on_battle_end"),
               "chosen": Ref(player=1, shikigami=0), "uses": 1,
               "secret": True, "origin": None}
    shiki.delayed.append(delayed)
    seen = []

    def capture_exec(dialog):
        seen.append("\n".join(item["text"] for item in dialog.status_mechanisms))
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    ref = Ref(player=0, shikigami=0)
    view.viewer = 1
    view.show_shiki_detail(ref)
    assert "延迟能力" in seen[-1] and "目标" not in seen[-1]

    view.viewer = 0
    view.show_shiki_detail(ref)
    assert "目标 玩家B" in seen[-1]

    delayed["secret"] = False
    view.viewer = 1
    view.show_shiki_detail(ref)
    assert "目标 玩家B" in seen[-1]


def test_log_button_is_a_scene_control_on_the_left(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    assert scene.log_item.widget() is view.log_button
    assert scene.log_item.x() == 12
    assert scene.log_item.y() == 422
    assert view.log_button.width() == view.log_button.height() == 40
    assert view.log_button.text() == "对局\n记录"
    view.apply_theme("light", THEMES["light"])
    metrics = QFontMetrics(view.log_button.font())
    assert metrics.lineSpacing() * 2 < view.log_button.height() - 2
    style = view.log_button.styleSheet()
    assert "border-radius: 20px" in style
    assert f"background: {THEMES['light']['panel']}" in style
    assert f"color: {THEMES['light']['text']}" in style
    assert f"border: 1px solid {THEMES['light']['gold']}" in style
    assert view._phase_lines()[0] == "玩家A 回合1"
    phase_proxy = next(item for item in scene.items()
                       if hasattr(item, "widget") and item.widget() is view.phase_label)
    assert phase_proxy.x() > scene.log_item.x()
    assert phase_proxy.y() == scene.log_item.y()
    assert view.order_label.isHidden()
    assert scene.sceneRect().contains(
        scene.log_item.sceneBoundingRect())


def test_log_dialog_is_nonmodal_reused_and_preserves_timeline(qapp, view):
    assert view.log_dialog.isHidden()
    assert not view.log_dialog.isModal()
    assert view.log_dialog.isAncestorOf(view.log_list)
    box = view.log_dialog.findChild(QDialogButtonBox)
    close = box.button(QDialogButtonBox.Close)
    assert close.text() == "关闭"
    assert close.minimumWidth() == 76 and close.minimumHeight() == 30
    layout = view.log_dialog.layout()
    assert layout.itemAt(layout.count() - 1).widget() is box
    assert layout.itemAt(layout.count() - 1).alignment() == Qt.AlignRight
    view.show_log()
    assert not view.log_dialog.isHidden()
    first = view.log_dialog
    view.show_log()
    assert view.log_dialog is first
    before_close = list(view.played_timeline)
    view.log_dialog.close()
    assert view.played_timeline == before_close
    view.show_log()
    view.close_log()
    assert view.log_dialog.isHidden()
    assert view.log_dialog is first


def test_player_detail_uses_silent_standard_dialog(qapp, view, monkeypatch):
    from client.gui.player_details import PlayerDetailDialog

    start(view, mulligan=False)
    view.game.state.players[0].auras.append({
        "block": F.block(when="on_draw"), "once_key": None, "scope": "game",
    })
    seen = {}

    def capture_exec(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    assert view.show_player_detail(0) is None
    dialog = seen["dialog"]
    assert type(dialog) is PlayerDetailDialog
    assert dialog.windowTitle() == "玩家A"
    assert not hasattr(dialog, "summary_label")
    box = dialog.findChild(QDialogButtonBox)
    close = box.button(QDialogButtonBox.Close)
    assert close.text() == "关闭"
    assert close.minimumWidth() == 76 and close.minimumHeight() == 30
    layout = dialog.layout()
    assert layout.itemAt(layout.count() - 1).widget() is box
    assert layout.itemAt(layout.count() - 1).alignment() == Qt.AlignRight
    dialog.close()


def test_player_detail_requires_content_and_single_field_is_compact(qapp, view, monkeypatch):
    from core.model import FieldState

    start(view, mulligan=False)
    opened = []
    monkeypatch.setattr(QDialog, "exec", lambda dialog: opened.append(dialog))
    view.show_player_detail(0)
    assert opened == []

    view.db.cards[10010151] = F.card(
        10010151, name="单幻境", card_type="field", intensity=3, token=True)
    view.game.state.players[0].fields.append(
        FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101))
    view.show_player_detail(0)
    assert len(opened) == 1
    dialog = opened[0]
    assert len(dialog.field_widgets) == 1 and dialog.ability_panel is None
    assert dialog.width() == dialog.field_widgets[0].width() + 48
    assert dialog.width() < 520
    assert not hasattr(dialog, "summary_label")
    dialog.close()


def test_player_detail_fields_abilities_scroll_and_card_click(qapp, view, monkeypatch):
    from client.gui.player_details import PlayerDetailDialog
    from core.model import FieldState

    start(view, mulligan=False)
    db = view.game.db
    for cid, name in ((10010151, "幻境甲"), (10010152, "幻境乙")):
        db.cards[cid] = F.card(cid, name=name, card_type="field", intensity=9,
                               text=f"{name}原文。", token=True)
    db.cards[10010153] = F.card(10010153, name="能力原牌", text="能力原文。", token=True)
    player = view.game.state.players[0]
    player.fields.extend([
        FieldState(card=CardInstance(uid=10010151, id=10010151), intensity=3, shikigami=100101),
        FieldState(card=CardInstance(uid=10010152, id=10010152), intensity=7, shikigami=100101),
    ])
    player.auras.append({
        "block": F.block(when="on_draw"), "once_key": None, "scope": "game",
        "origin": 10010151, "source_name": "光环来源", "text": "牌手光环原文。",
    })
    player.ability_displays.append({
        "key": "test", "origin": 10010153, "source_name": "能力原牌",
        "text": "能力原文。", "stackable": False, "count": 1, "seq": 20,
    })
    player.delayed.extend([
        {"block": F.block(when="on_draw"), "chosen": None, "uses": 1,
         "secret": False, "scope": "turn", "origin": 10010151,
         "source_name": "延迟来源", "text": "牌手延迟原文。"},
        {"block": F.block(when="on_draw"), "chosen": None, "uses": 1,
         "secret": True, "scope": "turn", "origin": 10010152,
         "source_name": "秘密来源", "text": "秘密延迟原文。"},
    ])
    player.ext["stuns"] = [{"kind": "normal"}]
    dialog = PlayerDetailDialog(view.game, 0, 0)
    assert [widget.cdef.id for widget in dialog.field_widgets] == [
        10010151, 10010152, 10010153]
    assert [widget._art_options["display"]["durability"]
            for widget in dialog.field_widgets[:2]] == [3, 7]
    assert all(widget._art_height == 512 for widget in dialog.field_widgets)
    assert [(item["name"], item["text"]) for item in dialog.ability_mechanisms] == [
        ("延迟来源", "牌手延迟原文。"),
        ("秘密来源", "秘密延迟原文。"),
        ("眩晕", "normal"),
    ]

    seen = []

    class Detail:
        def __init__(self, cdef, db, parent, **_kwargs):
            seen.append((cdef, db, parent))

        def exec(self):
            return QDialog.Rejected

    monkeypatch.setattr("client.gui.player_details.CardDetailDialog", Detail)
    dialog.field_widgets[1].detail_clicked.emit(dialog.field_widgets[1].cdef)
    assert seen == [(db.cards[10010152], db, dialog)]

    dialog.show()
    qapp.processEvents()
    assert dialog.scroll_area.horizontalScrollBar().maximum() == 0
    dialog.resize(640, 700)
    qapp.processEvents()
    assert dialog.scroll_area.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    assert dialog.scroll_area.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    assert dialog.scroll_area.horizontalScrollBar().maximum() > 0
    dialog.close()

    enemy = PlayerDetailDialog(view.game, 0, 1)
    assert [(item["name"], item["text"]) for item in enemy.ability_mechanisms] == [
        ("延迟来源", "牌手延迟原文。"),
        ("眩晕", "normal"),
    ]
    enemy.close()


def test_player_detail_empty_fields_and_legacy_ability_have_no_placeholder(qapp, view):
    from client.gui.player_details import PlayerDetailDialog

    start(view, mulligan=False)
    view.game.state.players[0].auras.append({
        "block": F.block(when="on_draw"), "once_key": None, "scope": "turn",
    })
    dialog = PlayerDetailDialog(view.game, 0, 0)
    assert dialog.field_widgets == []
    assert [item["name"] for item in dialog.ability_mechanisms] == ["牌手能力"]
    assert dialog.content_layout.count() == 2  # 能力栏 + 右侧留白，无空占位栏
    assert dialog.content_layout.itemAt(0).widget() is dialog.ability_panel
    dialog.close()


def test_player_left_click_only_selects_legal_target(qapp, view, monkeypatch):
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    assert all(("player_detail", pi) not in layout_positions() for pi in (0, 1))
    assert not [item for item in scene.items()
                if hasattr(item, "widget") and item.widget() is not None
                and hasattr(item.widget(), "text")
                and item.widget().text() == "牌手详情"]

    item = scene.cards[("player", 0)]
    details, targets = [], []
    monkeypatch.setattr(view, "show_player_detail", details.append)
    monkeypatch.setattr(view, "choose_target", targets.append)
    inside = item.scenePos() + QPointF(50, 50)
    outside = item.scenePos() + QPointF(150, 50)

    scene.drag_controller.press(item, inside)
    scene.drag_controller.release(inside)
    assert details == [] and targets == []
    scene.drag_controller.press(item, outside)
    scene.drag_controller.release(outside)
    assert details == [] and targets == []

    scene.legal_targets = view.legal_targets = [item.payload]
    item.targetable = True
    scene.drag_controller.press(item, outside)
    scene.drag_controller.release(outside)
    assert details == [] and targets == [item.payload]


def test_turn_start_log_lines_use_viewer_side_colors(qapp, view):
    """回合开始记录按当前查看方显示己方蓝、敌方红。"""
    start(view, mulligan=False)
    items = [view.log_list.item(index) for index in range(view.log_list.count())
             if "回合开始阶段" in view.log_list.item(index).text()]
    assert items
    own_color = items[0].foreground().color()
    assert own_color.blue() > own_color.red()

    view.viewer = 1
    view._render_log()
    items = [view.log_list.item(index) for index in range(view.log_list.count())
             if "回合开始阶段" in view.log_list.item(index).text()]
    enemy_color = items[0].foreground().color()
    assert enemy_color.red() > enemy_color.blue()


def test_log_dialog_closes_on_new_game_and_return(qapp, view):
    start(view, mulligan=False)
    view.show_log()
    start(view, mulligan=False)
    assert view.log_dialog.isHidden()
    view.show_log()
    view.return_to_menu()
    assert view.log_dialog.isHidden()


def test_upgrade_assault_and_end_turn(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    game = view.game
    assert view._phase_lines()[0] == "玩家A 回合1"
    assert not view.upgrade_label.isHidden()
    assert view.battle_scene.cards[("shiki", 0, 1)].playable
    view.upgrade(1)
    settle(view)
    assert game.state.players[0].shikigami[1].level == 1
    assert game.state.phase == "battle"
    view.assault(0)
    settle(view)
    assert game.state.players[0].assaults_left == 0
    assert game.state.players[0].combat_index == 0
    view.end_turn()
    settle(view)
    assert game.state.active == 1
    assert view.viewer == 1


def test_newly_upgraded_action_legality(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    game = view.game
    card = F.give(game, 0, 10010201)
    view.refresh()
    settle(view)
    view.upgrade(1)
    settle(view)
    assert game.current.shikigami[1].level == 1
    assert view.battle_scene.cards[("shiki", 0, 1)].playable
    assert not view.battle_scene.cards[("shiki", 0, 2)].playable
    assert game.assault_error(0, 1) is None
    assert "未在场" in game.assault_error(0, 2)
    assert view.battle_scene.cards[("hand", card.uid)].playable
    game.current.orb = 2
    view.play_card(card.uid)
    settle(view)
    assert card not in game.current.hand
    view.assault(1)
    settle(view)
    assert game.current.combat_index == 1


def test_extra_upgrade_blocks_actions_until_complete(qapp, view):
    start(view, mulligan=False,
          config=GameConfig(auto_skip_upgrade=False, extra_upgrade_turns=(1, 3)))
    game = view.game
    assert game.current.upgrades == 2
    view.upgrade(1)
    settle(view)
    assert game.state.phase == "upgrade"
    assert not view.battle_scene.cards[("shiki", 0, 1)].playable
    assert view.battle_scene.cards[("shiki", 0, 2)].playable
    assert all(not item.playable for item in scene_items(view, "hand", player=0))
    view.upgrade(2)
    settle(view)
    assert game.state.phase == "battle"
    assert view.battle_scene.cards[("shiki", 0, 1)].playable


def test_upgrade_with_defeated_shikigami_keeps_hand_usable(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    game = view.game
    game.current.shikigami[0].defeated = True
    card = F.give(game, 0, 10010201)
    view.upgrade(1)
    settle(view)
    assert game.state.phase == "battle"
    assert "气绝" in game.assault_error(0, 0)
    assert view.battle_scene.cards[("hand", card.uid)].playable


def test_battle_timeline_not_duplicated_in_application_log(qapp, view, caplog):
    import logging

    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    with caplog.at_level(logging.INFO, logger="bwpro.battle"):
        view.upgrade(1)
        settle(view)
    assert not any(record.message.startswith("HotseatView")
                   and "升至 1 级" in record.message for record in caplog.records)


def test_hunt_click_target_completes_optional_assault(qapp, view):
    start(view, mulligan=False)
    game = view.game
    game.current.shikigami[0].keywords.append("hunt")
    view.refresh()
    settle(view)

    assert view.assault(0) is True
    assert view.pending_command == {"op": "assault", "index": 0}
    target = Ref(player=1, shikigami=0)
    assert target in view.legal_targets
    assert view.choose_target(target) is True
    settle(view)
    assert game.current.combat_index == 0
    assert view.pending_command is None


def test_play_card_with_target_mode(qapp, db, view):
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True,
                           target=F.T(kind="choose", pool="enemy_character"),
                           steps=[F.dmg(2)])
    start(view, mulligan=False)
    game = view.game
    card = F.give(game, 0, cid)
    view.refresh()
    settle(view)
    view.play_card(card.uid)
    assert view.pending_command["uid"] == card.uid
    assert Ref(player=1) in view.legal_targets
    assert view.battle_scene.cards[("shiki", 1, 0)].targetable is True
    view.choose_target(Ref(player=1))
    settle(view)
    assert card not in game.state.players[0].hand
    assert game.state.players[1].shield == 3
    assert view.pending_command is None


def test_pending_choice_answer(qapp, db, view):
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.Step(op="deck_top_pick", count=2, times=1)])
    start(view, mulligan=False)
    game = view.game
    card = F.give(game, 0, cid)
    view.refresh()
    settle(view)
    view.play_card(card.uid)
    settle(view)
    pending = game.state.pending_choice
    assert pending["kind"] == "deck_top_pick"
    assert view.choice_dialog is not None
    view.choice_dialog.reject()
    assert not view.choice_dialog.isHidden()
    uid = pending["options"][0]
    view.answer_pending(uid)
    settle(view)
    assert game.state.pending_choice is None
    assert any(card.uid == uid for card in game.state.players[0].hand)


def test_pending_choice_minimize_suspends_and_restores_same_dialog(qapp, db, view, monkeypatch):
    """关闭动作禁用；最小化挂起必答选择，恢复同一实例前禁止其他对局操作。"""
    from PySide6.QtGui import QCloseEvent
    from PySide6.QtWidgets import QGraphicsSceneMouseEvent

    cid = 10010151
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.Step(op="deck_top_pick", count=2, times=1)])
    start(view, mulligan=False)
    card = F.give(view.game, 0, cid)
    view.refresh()
    settle(view)
    view.play_card(card.uid)
    settle(view)
    dialog = view.choice_dialog
    event = QCloseEvent()
    dialog.closeEvent(event)

    assert event.isAccepted() is False
    assert not dialog.isHidden()
    assert view._suspended_dialog is None
    assert not dialog.windowFlags() & Qt.WindowCloseButtonHint
    assert dialog.windowFlags() & Qt.WindowMinimizeButtonHint

    dialog.showMinimized()
    qapp.processEvents()
    assert dialog.isHidden()
    assert view._suspended_dialog is dialog
    assert view.return_dialog_button.isVisible()
    assert not view._inputs_open()
    assert not view.end_turn()
    return_item = view.battle_scene.return_dialog_item
    end_item = view.battle_scene.end_turn_item
    assert return_item.pos().x() + return_item.size().width() < end_item.pos().x()
    assert (return_item.pos().y() + return_item.size().height() / 2
            == end_item.pos().y() + end_item.size().height() / 2)

    details = []
    monkeypatch.setattr(view, "show_shiki_detail", details.append)
    item = view.battle_scene.cards[("shiki", 0, 0)]
    right_click = QGraphicsSceneMouseEvent(QEvent.GraphicsSceneMouseRelease)
    right_click.setButton(Qt.RightButton)
    right_click.setScenePos(item.scenePos())
    item.mouseReleaseEvent(right_click)
    assert details == [Ref(player=0, shikigami=0)]

    view.return_dialog_button.click()
    assert view.choice_dialog is dialog
    assert not dialog.isHidden()
    assert view._suspended_dialog is None
    assert not view.return_dialog_button.isVisible()


def test_mulligan_update_does_not_leave_visible_dialog_suspended(qapp, view):
    """同类调度候选更新并重新显示时，必须同步解除旧的挂起锁。"""
    start(view, mulligan=False)
    pending = {
        "kind": "mulligan_pick", "player": 0, "remaining": 1,
        "options": [card.uid for card in view.game.current.hand],
    }
    view.game.state.pending_choice = pending
    view._sync_pending_choice()
    dialog = view.choice_dialog
    dialog.showMinimized()
    qapp.processEvents()
    assert view._suspended_dialog is dialog

    pending["options"].reverse()
    view._sync_pending_choice()
    assert view.choice_dialog is dialog
    assert not dialog.isHidden()
    assert view._suspended_dialog is None
    assert not view.return_dialog_button.isVisible()


def test_start_game_discards_suspended_choice_before_opening(qapp, view):
    """直接重开时旧弹窗不得跨开局动画残留或被恢复按钮重新打开。"""
    start(view, mulligan=False)
    view.game.state.pending_choice = {
        "kind": "deck_top_pick", "player": 0, "remaining": 1,
        "options": [card.uid for card in view.game.current.deck[:2]],
    }
    view._sync_pending_choice()
    dialog = view.choice_dialog
    dialog.showMinimized()
    qapp.processEvents()
    assert view._suspended_dialog is dialog

    start(view, finish_opening=False)
    assert view.choice_dialog is not dialog
    assert dialog.isHidden()
    assert view._suspended_dialog is None
    assert not view.return_dialog_button.isVisible()


def test_battle_mulligan_choice_dialog_lists_and_replaces_hand(qapp, db, view):
    """云游与初始调度一致：列出当前手牌，选牌替换后刷新候选，可主动结束。"""
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="mulligan_hand", times=2, shuffle=True)])
    start(view, mulligan=False)
    game = view.game
    card = F.give(game, 0, cid)
    view.refresh()
    settle(view)
    view.play_card(card.uid)
    settle(view)
    pending = game.state.pending_choice
    assert pending["kind"] == "mulligan_pick"
    hand_uids = [owned.uid for owned in game.state.players[0].hand]
    assert pending["options"] == hand_uids
    dialog = view.choice_dialog
    assert set(dialog.option_view.option_buttons) == set(hand_uids)
    assert len(dialog.findChildren(CardWidget)) == len(hand_uids)

    replaced = hand_uids[0]
    QTest.mouseClick(dialog.option_view.option_widgets[0], Qt.LeftButton)
    QTest.mouseClick(dialog.option_view.option_buttons[replaced], Qt.LeftButton)
    qapp.processEvents()
    settle(view)
    assert replaced not in [owned.uid for owned in game.state.players[0].hand]
    assert game.state.pending_choice["remaining"] == 1
    assert game.state.pending_choice["options"] == [
        owned.uid for owned in game.state.players[0].hand]
    assert view.choice_dialog is dialog
    assert dialog.isEnabled()
    done = next(button for button in view.choice_dialog.findChildren(QPushButton)
                if button.text() == "结束调度")
    done.click()
    qapp.processEvents()
    assert game.state.pending_choice is None


def test_search_deck_choice_dialog_single_option(qapp, db, view):
    """牌库选择检索仅一个候选也显示共用选择窗，作答后原实例入手。"""
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101,
                                card_type="field", intensity=3)
    cid = 10010151
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="search_deck", shikigami="self", card_type="field",
               pick="choose", intensity_boost=5)])
    start(view, mulligan=False)
    game = view.game
    target = F.CardInstance(uid=9001, id=field_id)
    game.state.players[0].deck.insert(0, target)
    card = F.give(game, 0, cid)
    view.refresh()
    settle(view)
    view.play_card(card.uid)
    settle(view)
    assert game.state.pending_choice["kind"] == "search_deck_pick"
    assert view.choice_dialog is not None
    view.answer_pending(9001)
    settle(view)
    assert target in game.state.players[0].hand
    assert target.mods["intensity_boost"] == 5
    info = view.hand_info()[target.uid]
    assert info["render"]["durability"] == 8
    assert info["stats"] == "耐久8"
    assert game.state.pending_choice is None


def test_despawned_shiki_item_survives_until_defeat_animation_finishes(qapp, db, view):
    """召唤物离场后仍保留图元到气绝/回位动画结束，再按终态清理。"""
    summon_id = 900001
    db.shikigami[summon_id] = F.shiki(summon_id, kind="summon")
    start(view, mulligan=False)
    enemy = view.game.state.players[1]
    enemy.shikigami.append(enemy.shikigami[0].model_copy(
        update={"id": summon_id, "kind": "summon", "home_slot": None}))
    enemy.combat_index = 4
    view.refresh()
    key = ("shiki", 1, 4)
    assert key in view.battle_scene.cards

    enemy.shikigami[4].health = 0
    view.game.check_defeated(Ref(player=1, shikigami=4), reason="测试")
    view.game._drain_queue()
    view.refresh()
    assert key in view.battle_scene.cards
    scene = view.battle_scene
    scene.play_visual_event(next(entry for entry in reversed(view.game.state.timeline)
                                if entry.get("v") == "defeated"))
    scene.sync_state(view.game, view.viewer, {}, True, pending_entries=[], play_pending=False)
    assert key in view.battle_scene.cards

    settle(view)
    assert key not in view.battle_scene.cards


def test_despawned_move_event_uses_combat_fallback_position(qapp, db, view):
    """召唤物已离场时不再按布局字典取座次，回位动画不得抛 KeyError 卡死。"""
    summon_id = 900001
    db.shikigami[summon_id] = F.shiki(summon_id, kind="summon")
    start(view, mulligan=False)
    enemy = view.game.state.players[1]
    enemy.shikigami.append(enemy.shikigami[0].model_copy(
        update={"id": summon_id, "kind": "summon", "home_slot": None}))
    enemy.combat_index = 4
    view.refresh()
    key = ("shiki", 1, 4)
    assert key in view.battle_scene.cards

    enemy.shikigami[4].health = 0
    view.game.check_defeated(Ref(player=1, shikigami=4), reason="测试")
    view.game._drain_queue()
    view.refresh()
    scene = view.battle_scene
    scene._start_visual_event({"v": "move", "p": 1, "s": 4, "zone": "ready"})
    assert key in scene.cards


def test_summon_item_removed_immediately_after_defeat_visual(qapp, db, view):
    """召唤物在气绝动画结束即移除，不依赖后续全量同步，也不显示无限气绝。"""
    summon_id = 900001
    db.shikigami[summon_id] = F.shiki(summon_id, kind="summon")
    start(view, mulligan=False)
    enemy = view.game.state.players[1]
    enemy.shikigami.append(enemy.shikigami[0].model_copy(
        update={"id": summon_id, "kind": "summon", "home_slot": None}))
    enemy.combat_index = 4
    view.refresh()
    key = ("shiki", 1, 4)
    assert key in view.battle_scene.cards

    enemy.shikigami[4].health = 0
    view.game.check_defeated(Ref(player=1, shikigami=4), reason="测试")
    view.game._drain_queue()
    view.refresh()
    scene = view.battle_scene
    scene.animations_settled.disconnect()
    scene.play_visual_event(next(entry for entry in reversed(view.game.state.timeline)
                                if entry.get("v") == "defeated"))
    advance_visual_animations(scene)
    assert key not in scene.cards


def test_field_summon_choice_dialog_horizontal_cards_click_closes(qapp, db, view, monkeypatch):
    """残阳无影候选使用共用卡图横滚视图；真实点击后作答并销毁旧窗。"""
    option_ids = [10010161 + index for index in range(6)]
    for cid in option_ids:
        db.cards[cid] = F.card(cid, shikigami=100101, card_type="field", intensity=3)
    start(view, mulligan=False)
    game = view.game
    game._open_field_summon_pick(0, option_ids)
    view.refresh()
    dialog = view.choice_dialog
    cards = dialog.findChildren(CardWidget)
    assert len(cards) == len(option_ids)
    scroll = dialog.findChild(QScrollArea)
    assert scroll is not None
    dialog.resize(560, 460)
    qapp.processEvents()
    assert scroll.widget().sizeHint().width() > scroll.viewport().width()
    assert scroll.horizontalScrollBar().maximum() > 0
    assert scroll.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff

    choice = dialog.option_view
    for option_id in option_ids:
        choice.select(option_id)
        choice.ensureWidgetVisible(choice._wrappers[option_id])
        qapp.processEvents()
        button = choice.option_buttons[option_id]
        button_rect = button.rect()
        button_rect.moveTo(button.mapTo(choice.viewport(), button.rect().topLeft()))
        assert not button.isHidden()
        assert choice.viewport().rect().contains(button_rect)

    choice.select(option_ids[0])
    qapp.processEvents()
    selected_card = choice.option_widgets[0]
    selected_button = choice.option_buttons[option_ids[0]]
    content_layout = choice.widget().layout()
    content_margins = content_layout.contentsMargins()
    column_layout = choice._wrappers[option_ids[0]].layout()
    assert content_margins.top() == 10  # 可拖动区域保留上下留白
    assert column_layout.spacing() == 0
    scrollbar = choice.horizontalScrollBar()
    assert scrollbar.maximum() > 0
    required_view_height = (
        selected_card.height() + selected_button.height() + column_layout.spacing()
        + content_margins.top() + content_margins.bottom()
        + 2 * choice.frameWidth()
    )
    assert choice.minimumHeight() >= required_view_height
    dialog_layout = dialog.layout()
    dialog_margins = dialog_layout.contentsMargins()
    title = dialog.findChild(QLabel)
    required_dialog_height = (
        title.sizeHint().height() + required_view_height + dialog_layout.spacing()
        + dialog_margins.top() + dialog_margins.bottom()
    )
    assert dialog.sizeHint().height() >= required_dialog_height
    dialog.reject()
    assert not dialog.isHidden()

    answers = []
    real_answer = view.answer_pending

    def record_answer(value):
        answers.append(value)
        return real_answer(value)

    monkeypatch.setattr(view, "answer_pending", record_answer)
    destroyed = []
    dialog.destroyed.connect(lambda: destroyed.append(True))
    chosen_id = option_ids[2]
    assert cards[2].cdef.id == chosen_id
    QTest.mouseClick(cards[2], Qt.LeftButton)
    QTest.mouseClick(dialog.option_view.option_buttons[chosen_id], Qt.LeftButton)
    assert dialog.isHidden()
    assert not dialog.isEnabled()
    assert answers == []
    assert game.state.pending_choice is not None

    dialog.option_view.confirm(chosen_id)
    qapp.processEvents()
    assert answers == [chosen_id]
    assert [field.card.id for field in game.current.fields] == [chosen_id]
    assert game.state.pending_choice is None
    assert dialog.isHidden()
    assert view.choice_dialog is None
    assert view._choice_key is None
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()
    assert destroyed == [True]


def test_real_yaml_discard_pick_click_draws_three_and_closes(qapp, gdb, view):
    """真实余辉完成弃牌与抽三后，pending 与旧选择窗均关闭。"""
    view.db = view.battle_scene.db = gdb
    team = [100304, 100101, 100102, 100103]
    view.start_game(
        ("玩家A", team, F.deck_of(*team)),
        ("玩家B", team, F.deck_of(*team)),
        seed=7, first=0, shuffle_team=False, mulligan=False, check_deck=False,
        config=GameConfig(auto_skip_upgrade=True),
    )
    settle(view)
    game = view.game
    pa, _ = F.battle_setup(game, {0: 2})
    fld = F.give(game, 0, 10030401)
    card = F.give(game, 0, 10030403)
    hand_before = len(pa.hand)
    view.refresh()
    settle(view)
    assert view.play_card(card.uid)
    settle(view)
    pending = game.state.pending_choice
    assert pending["kind"] == "discard_pick"
    dialog = view.choice_dialog
    cards = dialog.findChildren(CardWidget)
    assert len(cards) == len(pending["options"])
    chosen_index = pending["options"].index(fld.uid)
    assert cards[chosen_index].cdef.id == 10030401
    destroyed = []
    dialog.destroyed.connect(lambda: destroyed.append(True))

    QTest.mouseClick(cards[chosen_index], Qt.LeftButton)
    QTest.mouseClick(dialog.option_view.option_buttons[fld.uid], Qt.LeftButton)
    qapp.processEvents()
    settle(view)
    assert fld in pa.graveyard
    assert len(pa.hand) == hand_before + 1           # 使用 1、弃 1 后抽 3
    assert game.state.pending_choice is None
    assert dialog.isHidden()
    assert view.choice_dialog is None
    assert view._choice_key is None
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()
    assert destroyed == [True]


def test_discard_pick_choice_dialog_click_maps_uid_and_renews_dialog(qapp, db, view):
    """余辉型连续弃牌保留 uid 映射，下一 pending 使用新窗而不复用旧选项。"""
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    start(view, mulligan=False)
    game = view.game
    first = F.give(game, 0, field_id)
    second = F.give(game, 0, field_id)
    game._open_discard_pick(0, 2, card_type="field")
    view.refresh()
    settle(view)
    first_dialog = view.choice_dialog
    first_cards = first_dialog.findChildren(CardWidget)
    assert len(first_cards) == 2
    destroyed = []
    first_dialog.destroyed.connect(lambda: destroyed.append(True))

    before_size = first_cards[0].size()
    QTest.mouseClick(first_cards[0], Qt.LeftButton)
    choice = first_dialog.option_view
    assert choice.selected == first.uid
    assert choice.option_buttons[first.uid].isVisible()
    assert choice.option_buttons[first.uid].width() == 96
    assert first_cards[0].size() == before_size
    assert first_cards[0].geometry().center().x() == choice._wrappers[first.uid].rect().center().x()
    assert choice._wrappers[first.uid].graphicsEffect() is None
    assert first.uid not in [card.uid for card in game.current.graveyard]
    QTest.mouseClick(choice.option_buttons[first.uid], Qt.LeftButton)
    qapp.processEvents()
    settle(view)
    assert first.uid in [card.uid for card in game.current.graveyard]
    assert game.state.pending_choice["options"] == [second.uid]
    assert first_dialog.isHidden()
    second_dialog = view.choice_dialog
    assert second_dialog is not None and second_dialog is not first_dialog
    assert not second_dialog.isHidden()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()
    assert destroyed == [True]

    second_cards = second_dialog.findChildren(CardWidget)
    assert len(second_cards) == 1
    QTest.mouseClick(second_cards[0], Qt.LeftButton)
    QTest.mouseClick(second_dialog.option_view.option_buttons[second.uid], Qt.LeftButton)
    qapp.processEvents()
    assert second.uid in [card.uid for card in game.current.graveyard]
    assert game.state.pending_choice is None
    assert second_dialog.isHidden()
    assert view.choice_dialog is None
    assert view._choice_key is None


def test_hotseat_exit_requires_confirmation(qapp, view, monkeypatch):
    returned = []
    answers = iter((QMessageBox.No, QMessageBox.Yes))
    monkeypatch.setattr("client.gui.battle.ask_confirmation",
                        lambda *_args: next(answers))
    view.on_back = lambda: returned.append(True)
    start(view, mulligan=False)
    assert not view.return_to_menu()
    assert returned == []
    assert view.return_to_menu()
    assert returned == [True]
    assert view.game is None
    assert view.stack.currentWidget() is view.setup_page


def test_effect_revive_refreshes_awaken_haste_and_card_art(qapp, gdb, tmp_path):
    """效果复活重新授予觉醒迅捷，并同步刷新式神小卡蓝框。"""
    from client.gui.battle import HotseatView

    view = HotseatView(gdb, store_path=tmp_path / "decks.json")
    teams = [100119, 100509, 100101, 100102]
    players = [("玩家A", teams, F.deck_of(*teams)), ("玩家B", teams, F.deck_of(*teams))]
    view.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                    check_deck=False, config=GameConfig(auto_skip_upgrade=True))
    game = view.game
    F.set_level(game, 0, 0, 3)
    F.set_level(game, 0, 1, 2)
    awaken = F.give(game, 0, 10050905)
    assert view.play_card(awaken.uid)
    settle(view)
    spirit = game.state.players[0].shikigami[1]
    spirit.one_shot_keywords.clear()  # 模拟觉醒迅捷已在气绝前消耗
    game.deal_to_shikigami(Ref(player=0, shikigami=1), 99, None)
    game._drain_queue()
    view.refresh()
    settle(view)
    assert spirit.defeated

    revive = F.give(game, 0, 10011907)
    view.refresh()
    assert view.play_card(revive.uid)
    settle(view)
    item = view.battle_scene.cards[("shiki", 0, 1)]
    assert not spirit.defeated
    assert spirit.one_shot_keywords.count("haste") == 1
    assert "haste" in item.keywords
    assert item.border_color == "blue"
    view.close()
    view.deleteLater()
    qapp.processEvents()


def test_hotseat_result_waits_only_for_lethal_player_damage(qapp, view):
    """终局止于牌手受伤动画，随后直接显示胜负且不再播放气绝。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    enemy = view.game.state.players[1]
    view.game.deal_to_player(1, enemy.health + enemy.shield, None)
    view.game._drain_queue()
    assert view.game.state.winner == 0
    view.game.state.timeline.extend([
        {"k": "v", "v": "defeated", "p": 1, "s": 0},
        {"k": "v", "v": "move", "p": 1, "s": 0, "zone": "ready"},
    ])
    started = []
    original = scene._start_traced_visual

    def track(event):
        started.append(event["v"])
        original(event)

    scene._start_traced_visual = track
    view.refresh()
    assert scene.visual_busy
    assert view.result_banner.isHidden()

    while scene.visual_busy:
        advance_visual_animations(scene)
    assert started and started[-1] == "damage"
    assert "defeated" not in started and "move" not in started
    assert not view.result_banner.isHidden()
    assert not view.result_back.isHidden()


def test_game_over_is_immediate_and_right_click_details_remain_available(qapp, view, monkeypatch):
    from PySide6.QtWidgets import QGraphicsSceneMouseEvent

    start(view, mulligan=False)
    view.timeline_queue[:] = [(0, "尚未播放")]
    view.game.state.winner = 0
    view.refresh()
    assert not view.result_banner.isHidden()
    assert not view._inputs_open()
    assert view.battle_scene.result_item.zValue() > 110
    assert view.battle_scene.result_back_item.zValue() > 110
    uid = view.game.current.hand[0].uid
    assert not view.upgrade(0)
    assert not view.assault(0)
    assert not view.play_card(uid)
    assert not view.end_turn()

    scene = view.battle_scene

    def right_click(item, pos):
        event = QGraphicsSceneMouseEvent(QEvent.GraphicsSceneMouseRelease)
        event.setButton(Qt.RightButton)
        event.setScenePos(pos)
        item.mouseReleaseEvent(event)

    seen = []
    monkeypatch.setattr(view, "show_shiki_detail", seen.append)
    item = scene.cards[("shiki", 0, 0)]
    right_click(item, item.scenePos())
    assert seen == [item.payload]

    player_details = []
    monkeypatch.setattr(view, "show_player_detail", player_details.append)
    player = scene.cards[("player", 0)]
    right_click(player, player.scenePos() + QPointF(50, 50))
    assert player_details == [0]

    card_details = []
    monkeypatch.setattr(view, "show_card_detail", card_details.append)
    hand = next(item for key, item in scene.cards.items()
                if key[0] == "hand" and item.player == view.viewer)
    assert hand.revealed
    right_click(hand, hand.scenePos())
    assert card_details == [hand.payload]
    hidden_hand = next(item for key, item in scene.cards.items()
                       if key[0] == "hand" and item.player != view.viewer and not item.revealed)
    right_click(hidden_hand, hidden_hand.scenePos())
    assert card_details == [hand.payload]

    actions = []
    scene.action_requested.connect(actions.append)
    origin = item.scenePos()
    scene.drag_controller.press(item, origin)
    scene.drag_controller.move(origin + QPointF(180, 0))
    assert scene.drag_controller.item is None
    assert not scene.drag_controller.dragged
    assert scene.drag_controller.drag_ghost is None
    scene.drag_controller.release(origin + QPointF(180, 0))
    assert actions == []
    view.show_log()
    assert not view.log_dialog.isHidden()


def test_game_over_banner_returns_to_menu(qapp, view):
    returned = []
    view.on_back = lambda: returned.append(True)
    start(view, mulligan=False)
    view.game.state.winner = 0
    view.refresh()
    settle(view)
    assert not view.result_banner.isHidden()
    assert view.result_banner.pixmap() is not None
    assert not view.result_banner.pixmap().isNull()
    view.result_back.click()
    assert returned == [True]


def test_main_window_hotseat_page_and_theme(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    assert isinstance(win.pages["hotseat"], HotseatView)
    win.go("hotseat")
    assert win.stack.currentWidget() is win.pages["hotseat"]
    assert win.game_menu_button.isHidden()
    hotseat = win.pages["hotseat"]
    hotseat.stack.setCurrentWidget(hotseat.battle_page)
    assert not win.game_menu_button.isHidden()
    assert win.game_menu_button.text() == "游戏设置"
    assert win.back_button.text() == "退出对局"
    assert not hotseat.battle_scene.menu_item.isVisible()
    win.toggle_theme()
    assert win.pages["hotseat"].theme == "dark"
    start(hotseat, mulligan=False)
    hotseat.game.state.winner = 0
    hotseat.refresh()
    assert win.back_button.text() == "返回主菜单"
    win.pages["hotseat"].timeline_timer.start()
    win.back_button.click()
    assert win.stack.currentIndex() == 0
    assert win.game_menu_button.isHidden()
    assert not win.pages["hotseat"].timeline_timer.isActive()
    win.close()


def test_play_method_and_second_target(qapp, db, view):
    burst_id = 10010151
    db.cards[burst_id] = F.card(burst_id, token=True,
                                methods=[F.method("burst", energy_cost=1)])
    double_id = 10010152
    choose = F.T(kind="choose", pool="enemy_character")
    db.cards[double_id] = F.card(double_id, token=True, target=choose, target2=choose)
    start(view, mulligan=False)
    game = view.game
    game.current.shikigami[0].energy = 2
    burst = F.give(game, 0, burst_id)
    double = F.give(game, 0, double_id)
    view.refresh()
    settle(view)
    assert view.play_card(burst.uid, usage_id="burst")
    settle(view)
    assert burst not in game.current.hand
    assert game.current.shikigami[0].energy == 1

    game.current.orb = 1
    view.play_card(double.uid)
    first = Ref(player=1)
    second = Ref(player=1, shikigami=0)
    view.choose_target(first)
    assert view.pending_command["target"] == first
    view.choose_target(second)
    settle(view)
    assert double not in game.current.hand
    assert view.pending_command is None


def _subcard_choice_definitions(db):
    normal_id, burst_id = 10010153, 10010154
    db.cards[normal_id] = F.card(normal_id, token=True, name="法术", cost=0, level=0)
    db.cards[burst_id] = F.card(
        burst_id, token=True, name="箭", card_type="combat", cost=0, level=0,
        methods=[F.method("burst", energy_cost=3, required=True)])
    db.cards[10010151] = F.card(
        10010151, token=True, options=[normal_id, burst_id],
        options_when={"energy_ge": 3})
    return 10010151, normal_id, burst_id


def test_card_option_preserves_hand_identity_and_runtime_art(qapp, view, monkeypatch):
    from client.gui.battle import ChoiceDialog

    start(view, mulligan=False)
    card = view.game.current.hand[0]
    runtime = {"render": {"power+": 7}, "description_suffix": "（动态展示）", "usage": []}
    monkeypatch.setattr(view, "hand_info", lambda: {card.uid: runtime})
    pending = {"kind": "mulligan", "player": 0, "options": [card.uid]}

    dialog = ChoiceDialog(view, pending)
    option = dialog.option_view.options[0]
    assert option.answer == card.uid
    assert option.instance is card
    assert option.cdef is view.db.cards[card.id]
    assert option.art_options["display"] == {"power+": 7}
    assert option.art_options["description_suffix"] == "（动态展示）"
    dialog.hide()
    dialog.deleteLater()


def test_card_option_resolves_field_form_and_virtual_render_overrides(qapp, db, view):
    from client.gui.card_options import resolve_card_option
    from core.model import FieldState

    start(view, mulligan=False)
    form = CardInstance(uid=880001, id=10010101)
    view.game.current.shikigami[0].form = form
    field_card = CardInstance(uid=880002, id=10010102)
    view.game.current.fields.append(FieldState(card=field_card, intensity=3))
    for instance in (form, field_card):
        pending = {"kind": "future_instance_pick", "player": 0, "options": [instance.uid]}
        option = resolve_card_option(view.game, 0, pending, instance.uid)
        assert option.instance is instance
        assert option.cdef is db.cards[instance.id]

    db.cards[10010153] = F.card(10010153, token=True)
    pending = {"kind": "pick_generate", "player": 0, "options": [10010153]}
    preview = {"card_id": 10010153, "burst": 3, "frame_variant": "black",
               "level_color": "#abcdef", "display": {"shield+": 2},
               "description_suffix": "（预览）"}
    option = resolve_card_option(view.game, 0, pending, 10010153, preview)
    assert option.instance is None
    assert option.cdef is db.cards[10010153]
    assert option.art_options == {"burst": 3, "frame_variant": "black",
                                  "level_color": "#abcdef", "display": {"shield+": 2},
                                  "description_suffix": "（预览）"}


def test_field_pick_labels_owner_and_intensity(qapp, view):
    from client.gui.battle import ChoiceDialog
    from core.model import FieldState

    start(view, mulligan=False)
    for player, uid, intensity in ((0, 880011, 3), (1, 880012, 4)):
        view.game.state.players[player].fields.append(
            FieldState(card=CardInstance(uid=uid, id=10010102), intensity=intensity))
    pending = {
        "kind": "field_pick", "player": 0, "options": ["0:880011", "1:880012"],
        "previews": [
            {"choice": "0:880011", "card_id": 10010102, "player": 0, "intensity": 3},
            {"choice": "1:880012", "card_id": 10010102, "player": 1, "intensity": 4},
        ],
    }

    dialog = ChoiceDialog(view, pending)
    assert "选择一个幻境" in dialog.title_label.text()
    assert [option.label for option in dialog.option_view.options] == [
        "己方 · 耐久3", "对方 · 耐久4"]
    dialog.hide()
    dialog.deleteLater()


def test_subcard_single_option_skips_choice_dialog(qapp, db, view):
    main_id, _normal_id, _burst_id = _subcard_choice_definitions(db)
    start(view, mulligan=False)
    view.game.current.shikigami[0].energy = 2
    card = F.give(view.game, 0, main_id)
    view.refresh()
    settle(view)

    assert len(view.hand_info()[card.uid]["usage"]) == 1
    assert view.play_card(card.uid)
    settle(view)
    assert view.usage_dialog is None
    assert card in view.game.current.zones["exiled"]


def test_subcard_choices_use_derived_cards_and_actual_burst(qapp, db, view, monkeypatch):
    main_id, normal_id, burst_id = _subcard_choice_definitions(db)
    start(view, mulligan=False)
    view.game.current.shikigami[0].energy = 3
    card = F.give(view.game, 0, main_id)
    view.refresh()
    settle(view)
    seen = []

    def capture(cdef, _db, **kwargs):
        if cdef.id in (normal_id, burst_id):
            seen.append((cdef.id, kwargs.get("burst")))
        return None

    monkeypatch.setattr("client.gui.widgets.card_pixmap", capture)
    assert view.play_card(card.uid)
    dialog = view.usage_dialog
    assert dialog is not None
    assert [option.answer for option in dialog.option_view.options] == ["choice:0", "choice:1"]
    assert [option.cdef.id for option in dialog.option_view.options] == [normal_id, burst_id]
    assert all(option.instance is None for option in dialog.option_view.options)
    assert seen == [(normal_id, None), (burst_id, -3)]


def test_burst_choice_aligns_card_axes_and_cancel_has_no_animation(qapp, db, view):
    main_id, _normal_id, _burst_id = _subcard_choice_definitions(db)
    start(view, mulligan=False)
    view.game.current.shikigami[0].energy = 3
    card = F.give(view.game, 0, main_id)
    instance = card
    assert view.play_card(card.uid)
    dialog = view.usage_dialog
    qapp.processEvents()
    view_option = dialog.option_view
    assert view_option.column_width >= 194
    for card in view_option.option_widgets:
        margins = card.layout().contentsMargins()
        axis_x = margins.left() + (card.art_width or 180) * card.frame_axis_ratio
        assert axis_x == pytest.approx(view_option.column_width / 2, abs=1)
    assert len({card.art_label.height() for card in view_option.option_widgets}) == 1

    def card_axes():
        return [
            card.mapTo(view_option.widget(), card.rect().topLeft()).x()
            + card.layout().contentsMargins().left()
            + (card.art_width or 180) * card.frame_axis_ratio
            for card in view_option.option_widgets
        ]

    before_axes = card_axes()
    before_sizes = [card.size() for card in view_option.option_widgets]
    view_option.select("choice:1")
    qapp.processEvents()
    assert [card.size() for card in view_option.option_widgets] == before_sizes
    assert card_axes() == pytest.approx(before_axes, abs=1)
    assert dialog.cancel_button is not None
    before = len(view.game.state.timeline)
    dialog.cancel_button.click()
    qapp.processEvents()
    assert view.usage_dialog is None
    assert instance in view.game.current.hand
    assert not any(entry.get("k") == "a" for entry in view.game.state.timeline[before:])


def test_faction_usage_options_render_inline_icons(qapp, db, view, monkeypatch):
    methods = [F.method(code, text=f"变为#{code}派系", required=True)
               for code in ("hl", "zy", "ql", "cy")]
    db.cards[10010151] = F.card(10010151, token=True, methods=methods)
    start(view, mulligan=False)
    card = F.give(view.game, 0, 10010151)
    seen = []

    def capture(_cdef, _db, **kwargs):
        seen.append(kwargs.get("description_override"))
        return None

    monkeypatch.setattr("client.gui.widgets.card_pixmap", capture)
    assert view.play_card(card.uid)
    options = view.usage_dialog.option_view.options
    labels = [f"变为#{code}派系" for code in ("hl", "zy", "ql", "cy")]
    assert [option.answer for option in options] == ["hl", "zy", "ql", "cy"]
    assert seen == labels
    assert [widget.text_label.text()
            for widget in view.usage_dialog.option_view.option_widgets] == labels
    view.cancel_targeting()


def test_usage_option_keeps_main_instance_and_live_burst(qapp, view):
    from client.gui.card_options import usage_card_option

    start(view, mulligan=False)
    game = view.game
    card = next(card for card in game.current.hand
                if view.db.cards[card.id].shikigami == 100101)
    game.current.shikigami[0].energy = 4
    usage = {"id": "burst", "card_id": card.id, "energy": "X", "is_burst": True,
             "ok": True, "reason": None}
    option = usage_card_option(
        game, 0, card, usage,
        {"render": {"power+": 5}, "description_suffix": "（动态）"})
    assert option.instance is card
    assert option.cdef is view.db.cards[card.id]
    assert option.art_options["burst"] == -4
    assert option.art_options["display"] == {"power+": 5}

    usage.update(energy=0)
    assert usage_card_option(game, 0, card, usage).art_options["burst"] == 0


def test_usage_option_burst_x_uses_replacement_owner_energy(qapp, db, view):
    from client.gui.card_options import usage_card_option

    card_id = 10010151
    db.cards[card_id] = F.card(
        card_id, token=True, methods=[F.method("burst", energy_cost="all")])
    db.shikigami[199901] = F.shiki(199901, kind="replace")
    start(view, mulligan=False)
    game = view.game
    replacement = game.current.shikigami[0]
    replacement.id = 199901
    replacement.ext["replace_owner"] = 100101
    replacement.energy = 4
    card = F.give(game, 0, card_id)
    usage = next(option for option in game.usage_options(0, card)
                 if option["id"] == "burst")

    option = usage_card_option(game, 0, card, usage)
    assert option.art_options["burst"] == -4
    assert option.enabled
    assert view.play_card(card.uid, usage_id="burst")
    settle(view)
    assert replacement.energy == 0


def test_card_widget_text_fallback_applies_art_description_suffix(qapp):
    widget = CardWidget(
        F.card(10010151, token=True, text="基础文本"), db=None,
        art_options={"description_suffix": "（追加文本）"})
    assert widget.text_label.text() == "基础文本（追加文本）"
    widget.deleteLater()


def test_card_choice_view_text_options_wrap_without_layout_jump(qapp):
    from client.gui.widgets import CardChoiceView

    long_label = "随机两个己方未气绝式神气绝"
    choice = CardChoiceView([
        ("灵咒", None, "灵咒\n效果文本"),
        ("defeat_two", None, long_label),
    ])
    choice.show()
    qapp.processEvents()
    assert choice.options[0].answer == "灵咒"
    assert choice.options[0].cdef is None
    assert choice.option_widgets[0].text() == "灵咒\n效果文本"

    card = choice.option_widgets[1]
    assert card.text().replace("\n", "") == long_label
    assert all(card.fontMetrics().horizontalAdvance(line) <= 156
               for line in card.text().split("\n"))
    before = card.mapTo(choice.widget(), card.rect().topLeft())
    choice.select("defeat_two")
    qapp.processEvents()
    after = card.mapTo(choice.widget(), card.rect().topLeft())

    assert before == after
    assert choice.option_buttons["defeat_two"].isVisible()
    choice.close()
    choice.deleteLater()


def test_usage_options_show_all_cards_reasons_and_cancel(qapp, db, view):
    free_option, gated_option = 10010153, 10010154
    db.cards[free_option] = F.card(free_option, token=True, cost=0, level=0)
    db.cards[gated_option] = F.card(gated_option, token=True, cost=1, level=3)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[free_option, gated_option])
    start(view, mulligan=False)
    card = F.give(view.game, 0, 10010161)
    view.refresh()
    settle(view)
    assert view.play_card(card.uid)

    dialog = view.usage_dialog
    options = dialog.option_view.options
    assert [option.answer for option in options] == ["choice:0", "choice:1"]
    assert [option.enabled for option in options] == [True, False]
    assert "等级不足" in dialog.option_view.reason_labels["choice:1"].text()
    assert "达到" not in dialog.option_view.reason_labels["choice:1"].text()
    assert not view._inputs_open()

    view.cancel_targeting()
    assert view.usage_dialog is None
    assert card in view.game.current.hand
    assert view.play_card(card.uid)
    view.usage_dialog.option_view.select("choice:0")
    view.usage_dialog.option_view.confirm()
    qapp.processEvents()
    settle(view)
    assert view.usage_dialog is None
    assert card not in view.game.current.hand


def test_usage_dialog_minimize_suspends_without_cancelling_selection(qapp, db, view):
    """多择牌最小化不等于取消；恢复后保留已选方式并可继续出牌。"""
    db.cards[10010153] = F.card(10010153, token=True, cost=0, level=0)
    db.cards[10010154] = F.card(10010154, token=True, cost=0, level=0)
    db.cards[10010161] = F.card(
        10010161, token=True, card_type="reinforce", shikigami2=100102,
        options=[10010153, 10010154])
    start(view, mulligan=False)
    card = F.give(view.game, 0, 10010161)
    view.refresh()
    settle(view)
    assert view.play_card(card.uid)
    dialog = view.usage_dialog
    dialog.option_view.select("choice:1")

    dialog.showMinimized()
    qapp.processEvents()
    assert dialog.isHidden()
    assert view.usage_dialog is dialog
    assert view._usage_pending is not None
    assert view.return_dialog_button.isVisible()
    assert card in view.game.current.hand
    assert not view.end_turn()

    view.return_dialog_button.click()
    assert view.usage_dialog is dialog
    assert not dialog.isHidden()
    dialog.option_view.confirm()
    qapp.processEvents()
    settle(view)
    assert view.usage_dialog is None
    assert card not in view.game.current.hand


def test_actions_remain_available_during_timeline(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    view.upgrade(1)
    assert view.timeline_queue
    assert view._inputs_open()
    assert view.end_turn_button.isEnabled()
    assert view.end_turn()
    assert view.game.state.active == 1


def test_shiki_position_animation_reaches_layout_target(qapp, view):
    from PySide6.QtCore import QEasingCurve
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    key = ("shiki", 0, 0)
    item = scene.cards[key]
    old_pos = QPointF(item.pos())
    assert not scene._move_animations

    view.game.current.combat_index = 0
    view.refresh()
    animation = scene._move_animations[item]
    target = layout_positions(view.game, view.viewer)[key]
    assert animation.startValue() == old_pos
    assert animation.endValue() == target
    assert animation.easingCurve().type() == QEasingCurve.Linear

    item.setPos(target)
    view.game.current.combat_index = None
    view.refresh()
    assert scene._move_animations[item] is animation
    assert not any(event.get("v") == "_move" for event in scene._visual_queue)
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    replacement = scene._move_animations[item]
    assert replacement is not animation
    target = layout_positions(view.game, view.viewer)[key]
    replacement.setCurrentTime(replacement.duration())
    qapp.processEvents()
    assert item.pos() == target
    assert item not in scene._move_animations


def test_drag_stops_shiki_position_animation(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.current.combat_index = 0
    view.refresh()
    item = scene.cards[("shiki", 0, 0)]
    animation = scene._move_animations[item]
    origin = item.scenePos()
    assert scene.drag_controller.press(item, origin)
    scene.drag_controller.move(origin + QPointF(160, -80))
    assert scene.drag_controller.dragged
    assert animation.state() == animation.State.Stopped
    assert item not in scene._move_animations


def test_drag_defers_following_animation_settlement_until_release(qapp, view):
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.current.combat_index = 0
    view.refresh()
    key = ("shiki", 0, 0)
    item = scene.cards[key]
    scene.play_visual_event({"v": "damage", "p": 0, "s": 1, "amount": 1})
    assert [event["v"] for event in scene._visual_queue] == ["damage"]

    origin = item.scenePos()
    assert scene.drag_controller.press(item, origin)
    scene.drag_controller.move(origin + QPointF(160, -80))
    assert scene.drag_controller.dragged
    assert item not in scene._move_animations
    damage = scene._visual_animations[0]
    assert scene._visual_events[damage]["v"] == "damage"
    damage.setCurrentTime(damage.duration())
    qapp.processEvents()
    assert scene.drag_controller.dragged
    assert item not in scene._move_animations

    scene.drag_controller.cancel()
    assert not scene.drag_controller.dragged
    replacement = scene._move_animations[item]
    replacement.setCurrentTime(replacement.duration())
    qapp.processEvents()
    assert item.pos() == layout_positions(view.game, view.viewer)[key]
    assert item not in scene._move_animations


def test_card_use_animation_for_both_players_is_nonblocking_and_cleans_up(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    played_before = list(view.played_timeline)
    cards = [view.game.state.players[pi].hand[0] for pi in (0, 1)]
    old_positions = {card.uid: QPointF(scene.cards[("hand", card.uid)].pos())
                     for card in cards}
    view.game.state.timeline.extend(
        {"k": "a", "u": card.uid, "c": card.id, "p": pi}
        for pi, card in enumerate(cards))
    view._enqueue_timeline()

    assert not view.timeline_queue
    assert view._inputs_open()
    assert len(scene._card_use_animations) == 1
    first = scene._card_use_animations[0]
    assert scene._card_use_items[first].cdef.id == cards[0].id
    assert scene._card_use_items[first].player == 0
    assert scene._card_use_items[first].pos() == old_positions[cards[0].uid]
    first.setCurrentTime(first.duration())
    qapp.processEvents()
    assert len(scene._card_use_animations) == 1
    second = scene._card_use_animations[0]
    assert scene._card_use_items[second].player == 1
    assert scene._card_use_items[second].pos() == old_positions[cards[1].uid]
    second.setCurrentTime(second.duration())
    qapp.processEvents()
    assert not scene._card_use_animations
    assert not scene._card_use_items
    assert view.played_timeline == played_before


def test_card_use_animation_without_cache_uses_hand_layout_anchor(qapp, view):
    from client.gui.battle_scene import ENEMY_HAND_Y, HAND_SIZE, OWN_HAND_Y

    start(view, mulligan=False)
    scene = view.battle_scene
    scene._hand_animation_cache.clear()
    cards = [view.game.state.players[pi].hand[0] for pi in (0, 1)]
    source_x = scene.layout_width - HAND_SIZE.width() - 1
    for pi, card in enumerate(cards):
        scene.animate_card_use(card.uid, card.id, pi)
    assert [item.pos() for item in scene._card_use_items.values()] == [
        QPointF(source_x, OWN_HAND_Y)]
    animation = scene._card_use_animations[0]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert [item.pos() for item in scene._card_use_items.values()] == [
        QPointF(source_x, ENEMY_HAND_Y)]


def test_enemy_card_use_animation_paints_card_back_before_flip(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.state.players[1].hand[0]
    assert not scene.cards[("hand", card.uid)].pixmap.isNull()
    view.game.state.timeline.append({"k": "a", "u": card.uid, "c": card.id, "p": 1})
    view._enqueue_timeline()
    animation = scene._card_use_animations[0]
    item = scene._card_use_items[animation]
    animation.setCurrentTime(int(animation.duration() * 0.1))

    image = QImage(item.size.toSize(), QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    item.paint(painter, None)
    painter.end()
    assert any(image.pixelColor(x, y).alpha() > 0
               for x in range(image.width()) for y in range(image.height()))
    assert not item.revealed
    animation.setCurrentTime(int(animation.duration() * 0.5))
    assert item.revealed
    animation.setCurrentTime(animation.duration())


def test_card_use_animation_uses_integer_height_and_keeps_fallback_art(
        qapp, view, monkeypatch):
    from PySide6.QtGui import QPixmap

    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.state.players[0].hand[0]
    heights = []
    monkeypatch.setattr(
        "client.gui.battle_scene.card_pixmap",
        lambda *_args, **kwargs: heights.append(kwargs["height"]) or None)
    scene.animate_card_use(card.uid, card.id, 0)
    animation = scene._card_use_animations[0]
    item = scene._card_use_items[animation]
    fallback = QPixmap(20, 20)
    item.set_art(fallback)
    animation.setCurrentTime(int(animation.duration() * 0.2))
    assert heights == [312]
    assert type(heights[0]) is int
    assert not item.pixmap.isNull()


@pytest.mark.parametrize("player,top_index", ((0, 2), (1, 0)))
def test_hand_animation_draw_moves_deck_to_center_then_hand(qapp, view,
                                                            player, top_index):
    from client.gui.battle_scene import CENTER_HAND_SIZE, SHIKI_SIZE, combat_position

    start(view, mulligan=False)
    scene = view.battle_scene
    owner = view.game.state.players[player]
    source_key = ("deck_back", player, top_index)
    before = len(view.game.state.timeline)
    card = owner.deck[0]
    owner.deck[:] = [card]
    view.game.draw_cards(player, 1)
    entries = view.game.state.timeline[before:]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    source = QPointF(scene.deck_backs[source_key].pos())
    item = scene.cards[("hand", card.uid)]
    target = QPointF(item.pos())

    assert not item.isVisible()
    event = next(entry for entry in entries if entry.get("v") == "hand")
    scene.play_visual_event(event)
    animation = scene._move_animations[item]
    assert item.isVisible()
    assert item.pos() == source
    assert item.default_size == CENTER_HAND_SIZE
    assert animation.duration() == 2000
    visual = scene._visual_events[animation]
    assert visual["_target"] == target
    top = combat_position(scene.layout_width, True)
    bottom = combat_position(scene.layout_width, False)
    expected = QPointF(
        top.x() + (SHIKI_SIZE.width() - CENTER_HAND_SIZE.width()) / 2,
        (top.y() + bottom.y() + SHIKI_SIZE.height() - CENTER_HAND_SIZE.height()) / 2)
    assert visual["_center"] == expected

    animation.setCurrentTime(500)
    qapp.processEvents()
    assert item.pos() == visual["_center"]
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.pos() == visual["_center"]
    animation.setCurrentTime(2000)
    qapp.processEvents()
    assert item.pos() == target
    assert item.default_size.width() == 180
    assert item not in scene._move_animations


def test_hand_animation_resync_does_not_hide_active_item(qapp, view):
    """抽牌动画中收到同一原始事件的状态同步，不得隐藏活动图元。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    owner = view.game.current
    card = owner.deck[0]
    owner.deck[:] = [card]
    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    event = next(entry for entry in view.game.state.timeline[before:]
                 if entry.get("v") == "hand")
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[event], play_pending=False)
    item = scene.cards[("hand", card.uid)]
    scene.play_visual_event(event)
    animation = scene._move_animations[item]
    assert item.isVisible()

    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[dict(event)], play_pending=False)
    assert item.isVisible()
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert item.isVisible()
    assert item.pixmap is not None and not item.pixmap.isNull()


def test_deck_animation_retains_invocation_snapshot(qapp, view):
    """结附灵咒的手牌公开置库时，中央原牌与入手动画使用同一状态快照。"""
    from client.gui.battle_scene import hand_card_status
    from client.gui.cardart import card_pixmap

    start(view, mulligan=False)
    scene = view.battle_scene
    owner = view.game.current
    card = owner.hand[0]
    view.db.invocations["缘结"] = InvocationDef(name="缘结", draw_trigger=F.block())
    view.game.attach_invocation("缘结", player=view.viewer, card=card)
    view.game.move_card(owner, card, "deck", shuffle=True)
    event = next(entry for entry in reversed(view.game.state.timeline)
                 if entry.get("v") == "deck")
    assert event["inv"] == ["缘结"]

    scene.play_visual_event(event)
    item = next(iter(scene._move_animations))
    expected = card_pixmap(
        view.db.cards[card.id], view.db, height=312,
        status=hand_card_status(card, invocation_names=event["inv"]),
        appearance_source=card.appearance_source or card.origin_id)
    assert item.pixmap.toImage() == expected.toImage()


@pytest.mark.parametrize("burst", [False, True])
def test_hand_animation_front_uses_invocation_snapshot(qapp, view, burst):
    """敌方公开入手与己方爆牌的中央正面同样绘制入手时灵咒快照。"""
    from client.gui.battle_scene import hand_card_status
    from client.gui.cardart import card_pixmap

    start(view, mulligan=False)
    scene = view.battle_scene
    view.db.invocations["缘结"] = InvocationDef(name="缘结", draw_trigger=F.block())
    player = view.viewer if burst else 1 - view.viewer
    owner = view.game.state.players[player]
    if burst:
        owner.hand[:] = [card.model_copy(update={"uid": 9000 + index})
                         for index, card in enumerate(owner.hand[:1] * 12)]
        card = owner.deck[0]
        view.game.attach_invocation("缘结", player=player, card=card)
        view.game.draw_cards(player, 1)
    else:
        card = CardInstance(uid=view.game.state.next_uid, id=owner.hand[0].id)
        view.game.state.next_uid += 1
        view.game.attach_invocation("缘结", player=player, card=card)
        view.game.move_card(owner, card, "hand", reason="generate", public=True)
    event = next(entry for entry in reversed(view.game.state.timeline)
                 if entry.get("v") == "hand")
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[event], play_pending=False)
    scene.play_visual_event(event)
    item = scene.cards[("hand", card.uid)]
    expected = card_pixmap(
        view.db.cards[card.id], view.db, height=256 if burst else 312,
        status=hand_card_status(card, invocation_names=event["inv"]),
        appearance_source=card.appearance_source or card.origin_id)
    assert item.pixmap.toImage() == expected.toImage()


def test_hand_animation_generate_uses_center_and_enemy_cardback(qapp, view):
    from client.gui.ui_assets import cardback_pixmap

    start(view, mulligan=False)
    scene = view.battle_scene
    player = 1 - view.viewer
    owner = view.game.state.players[player]
    card = CardInstance(uid=view.game.state.next_uid, id=owner.hand[0].id)
    view.game.state.next_uid += 1
    view.game.move_card(owner, card, "hand", reason="generate")
    event = view.game.state.timeline[-1]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[event], play_pending=False)
    item = scene.cards[("hand", card.uid)]

    assert not item.isVisible()
    assert not item.revealed
    assert item.pixmap.cacheKey() == cardback_pixmap("enemy").cacheKey()
    scene.play_visual_event(event)
    animation = scene._move_animations[item]
    visual = scene._visual_events[animation]
    assert item.pos() == visual["_center"]
    assert animation.duration() == 1000  # 非公开生成：渐现后直接进入手牌，不停留
    animation.setCurrentTime(500)
    qapp.processEvents()
    assert item.opacity() == 1
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.pos() == visual["_target"]
    assert not item.revealed


def test_hand_animation_public_generate_holds_front_then_returns_to_back(qapp, view):
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    player = 1 - view.viewer
    owner = view.game.state.players[player]
    card = CardInstance(uid=view.game.state.next_uid, id=owner.hand[0].id)
    view.game.state.next_uid += 1
    view.game.move_card(owner, card, "hand", reason="generate", public=True)
    event = view.game.state.timeline[-1]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[event], play_pending=False)
    item = scene.cards[("hand", card.uid)]
    scene.play_visual_event(event)
    animation = scene._move_animations[item]
    visual = scene._visual_events[animation]

    assert animation.duration() == 2000
    assert item.pixmap.cacheKey() != scene._cardback_pixmap(player).cacheKey()
    animation.setCurrentTime(500)
    qapp.processEvents()
    assert item.opacity() == 1
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.pos() == visual["_center"]
    animation.setCurrentTime(2000)
    qapp.processEvents()
    assert item.pos() == visual["_target"]
    assert not item.revealed
    positions = layout_positions(view.game, view.viewer, scene_width=scene.layout_width)
    enemy_last_x = max(position.x() for key, position in positions.items()
                       if key[0] == "hand" and any(
                           owned.uid == key[1] for owned in owner.hand))
    expected_last_x = enemy_last_x + item.default_size.width() - item.size.width()
    assert visual["_target"].x() == expected_last_x


def test_hand_animation_burst_fades_without_joining_hand(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    owner = view.game.current
    owner.hand[:] = [owner.hand[0].model_copy(
        update={"uid": 9000 + index, "hand_seq": index + 1}) for index in range(12)]
    burst = owner.deck[0]
    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    event = next(entry for entry in view.game.state.timeline[before:]
                 if entry.get("v") == "hand")
    assert event["burst"] and burst in owner.graveyard
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[event], play_pending=False)
    assert ("hand", burst.uid) not in scene.cards

    scene.play_visual_event(event)
    item = scene.cards[("hand", burst.uid)]
    animation = scene._move_animations[item]
    visual = scene._visual_events[animation]
    assert animation.duration() == 2000
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.pos() == visual["_center"]
    animation.setCurrentTime(2000)
    qapp.processEvents()
    assert item.scene() is None
    assert ("hand", burst.uid) not in scene.cards


def test_deck_animation_private_move_uses_back_without_hold(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    player = 1 - view.viewer
    owner = view.game.state.players[player]
    card = owner.hand[0]
    view.game.move_card(owner, card, "deck")
    event = next(entry for entry in reversed(view.game.state.timeline)
                 if entry.get("v") == "deck")
    assert not event["pub"]

    scene.play_visual_event(event)
    item, animation = next(iter(scene._move_animations.items()))
    visual = scene._visual_events[animation]
    assert animation.duration() == 1000
    assert not item.revealed
    assert item.pos() == visual["_center"]
    animation.setCurrentTime(500)
    qapp.processEvents()
    assert item.opacity() == 1
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.scene() is None


def test_deck_animation_public_generate_holds_front(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    player = 1 - view.viewer
    owner = view.game.state.players[player]
    card = CardInstance(uid=view.game.state.next_uid, id=owner.hand[0].id)
    view.game.state.next_uid += 1
    view.game.move_card(owner, card, "deck", reason="generate", public=True)
    event = next(entry for entry in reversed(view.game.state.timeline)
                 if entry.get("v") == "deck")
    assert event["pub"]

    scene.play_visual_event(event)
    item, animation = next(iter(scene._move_animations.items()))
    visual = scene._visual_events[animation]
    assert animation.duration() == 2000
    assert item.revealed
    animation.setCurrentTime(500)
    qapp.processEvents()
    assert item.opacity() == 1
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.pos() == visual["_center"]
    animation.setCurrentTime(2000)
    qapp.processEvents()
    assert item.scene() is None


def test_pending_choice_waits_for_prior_combat_visuals(qapp, gdb, tmp_path):
    """般若出击致伤触发占卜：移动与牌手伤害动画完成后才显示弹窗。"""
    from client.gui.battle import HotseatView

    view = HotseatView(gdb, store_path=tmp_path / "decks.json")
    teams = [100507, 100101, 100102, 100103]
    players = [("玩家A", teams, F.deck_of(*teams)), ("玩家B", teams, F.deck_of(*teams))]
    view.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                    check_deck=False, config=GameConfig(auto_skip_upgrade=True))
    view.game.state.players[1].combat_index = None
    view.game.state.players[1].shield = 0

    assert view.assault(0)
    assert view.game.state.pending_choice["kind"] == "divine"
    assert view.battle_scene.visual_busy
    assert view.choice_dialog is None

    settle_visuals(view)
    assert not view.battle_scene.visual_busy
    assert view.choice_dialog is not None
    assert not view.choice_dialog.isHidden()
    view.close()
    view.deleteLater()
    qapp.processEvents()


def test_turn_start_divine_bottom_confirm_closes_and_allows_actions(qapp, gdb, tmp_path):
    from client.gui.battle import HotseatView

    view = HotseatView(gdb, store_path=tmp_path / "decks.json")
    teams = [100508, 100112, 100118, 100107]
    players = [("玩家A", teams, F.deck_of(*teams)), ("玩家B", teams, F.deck_of(*teams))]
    view.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                    check_deck=False, config=GameConfig(auto_skip_upgrade=True))
    game = view.game
    F.set_level(game, 0, 0, 2)
    game._attach_form(game.state.players[0], 0, CardInstance(uid=9001, id=10050805),
                      gdb.cards[10050805])
    F.set_level(game, 1, 0)
    assert view.end_turn()
    settle_visuals(view)
    settle(view)
    assert view.viewer == 1
    hand_before = len(game.state.players[0].hand)
    timeline_before = len(game.state.timeline)
    assert view.end_turn()

    assert game.state.pending_choice["kind"] == "divine"
    assert len(game.state.players[0].hand) == hand_before
    assert not any(entry.get("v") == "hand" and entry.get("reason") == "draw"
                   for entry in game.state.timeline[timeline_before:])
    assert view.choice_dialog is None
    view.confirm_handoff()
    dialog = view.choice_dialog
    assert dialog is not None and dialog.isVisible()
    card = dialog.top_cards[0]
    dialog.begin_drag(card)
    dialog.update_drag(card, dialog.bottom_center_global())
    dialog.finish_drag(card, dialog.bottom_center_global())
    assert game.state.pending_choice["placements"] == [
        {"uid": card.option.answer, "zone": "bottom"}]
    dialog.done_button.click()
    qapp.processEvents()

    assert game.state.pending_choice is None
    assert view.choice_dialog is None
    assert view._inputs_open(), (game.state.phase, view._handoff_pending,
                                 view._handoff_waiting, view.pending_command,
                                 view._usage_pending, game.state.winner)
    assert len(game.current.hand) == hand_before + 1
    view.close()
    view.deleteLater()
    qapp.processEvents()


def test_nested_draw_animations_keep_center_and_spacing(qapp, gdb, tmp_path):
    from client.gui.battle import HotseatView

    view = HotseatView(gdb, store_path=tmp_path / "decks.json")
    teams = [100508, 100107, 100118, 100112]
    players = [("玩家A", teams, F.deck_of(*teams)), ("玩家B", teams, F.deck_of(*teams))]
    view.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                    check_deck=False, config=GameConfig(auto_skip_upgrade=True))
    view.game.current.shikigami[0].level = 2
    view.game.current.orb = 3
    card = F.give(view.game, 0, 10050803)
    before = len(view.game.state.timeline)
    assert view.play_card(card.uid)
    view.timeline_timer.stop()
    scene = view.battle_scene
    event = next(entry for entry in view.game.state.timeline[before:]
                 if entry.get("v") == "hand" and entry.get("reason") == "draw")
    scene.play_visual_event(event)
    item = scene.cards[("hand", event["u"])]
    for _ in range(20):
        if item in scene._move_animations:
            break
        advance_visual_animations(scene)
    animation = scene._move_animations[item]
    center = scene._visual_events[animation]["_center"]
    animation.setCurrentTime(500)
    qapp.processEvents()
    assert item.pos() == center
    for _ in range(30):
        if not scene.visual_busy:
            break
        advance_visual_animations(scene)
    positions = sorted(item.x() for item in scene.cards.values()
                       if item.key[0] == "hand" and item.player == 0 and item.isVisible())
    assert len(positions) == len(set(positions))
    view.close()
    view.deleteLater()
    qapp.processEvents()


def test_hand_animation_hides_existing_item_on_return(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    card = view.game.current.hand[0]
    item = scene.cards[("hand", card.uid)]
    assert item.isVisible()
    view.game.move_card(view.game.current, card, "graveyard")
    view.game.move_card(view.game.current, card, "hand")
    event = next(entry for entry in reversed(view.game.state.timeline)
                 if entry.get("v") == "hand" and entry.get("u") == card.uid)

    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=[event], play_pending=False)
    assert scene.cards[("hand", card.uid)] is item
    assert not item.isVisible()

    scene.play_visual_event(event)
    assert item.isVisible()
    assert item in scene._move_animations


def test_hand_animation_multiple_draws_are_fifo_and_leave_single_items(qapp, view):
    from client.gui.battle_scene import OWN_HAND_Y, display_hand, layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    owner = view.game.current
    owner.deck[1].id = owner.deck[0].id  # 同名牌按入手序相邻，便于检查空位
    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 2)
    entries = view.game.state.timeline[before:]
    events = [entry for entry in entries if entry.get("v") == "hand"]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    first, second = [scene.cards[("hand", event["u"])] for event in events]
    assert not first.isVisible() and not second.isVisible()
    ordered = display_hand(view.game, view.viewer, view.viewer)
    assert ordered.index(next(card for card in ordered if card.uid == first.uid)) + 1 == \
        ordered.index(next(card for card in ordered if card.uid == second.uid))
    final_first = layout_positions(view.game, view.viewer,
                                   scene_width=scene.layout_width)[("hand", first.uid)]
    expected_x = final_first.x() + 70 + first.default_size.width() - first.size.width()
    assert first.pos() == QPointF(expected_x, OWN_HAND_Y)

    for event in events:
        scene.play_visual_event(event)
    assert list(scene._move_animations) == [first]
    assert first.isVisible() and not second.isVisible()
    assert [event["u"] for event in scene._visual_queue] == [second.uid]

    next(iter(scene._move_animations.values())).setCurrentTime(2000)
    qapp.processEvents()
    assert second in scene._move_animations  # 第二张仅在第一张完成后开始
    assert second.isVisible()
    for _ in range(10):
        if not scene.visual_busy:
            break
        advance_visual_animations(scene)
    assert not scene.visual_busy
    for item in (first, second):
        assert item.isVisible()
        assert sum(getattr(candidate, "key", None) == item.key
                   for candidate in scene.items()) == 1


def test_hand_reflow_starts_with_each_draw(qapp, view):
    """每张抽牌开始时，已有手牌立即重排到包含该牌、但不含后续牌的位置。"""
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    player = 1 - view.viewer  # 敌方按入手序排列，新牌必定使已有手牌移位
    existing = view.game.state.players[player].hand[0]
    existing_item = scene.cards[("hand", existing.uid)]
    before = len(view.game.state.timeline)
    view.game.draw_cards(player, 2)
    entries = view.game.state.timeline[before:]
    events = [entry for entry in entries if entry.get("v") == "hand"]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    first, second = [scene.cards[("hand", event["u"])] for event in events]
    for event in events:
        scene.play_visual_event(event)

    first_reflow = scene._move_animations.get(existing_item)
    assert first_reflow is not None
    intermediate = layout_positions(
        view.game, view.viewer, scene_width=scene.layout_width,
        excluded_hand={second.uid})[("hand", existing.uid)]
    intermediate += QPointF(
        existing_item.default_size.width() - existing_item.size.width(), 0)
    assert first_reflow.endValue() == intermediate
    first_reflow.setCurrentTime(first_reflow.duration())
    qapp.processEvents()
    assert existing_item.pos() == intermediate
    first_animation = scene._move_animations[first]
    for animation in list(scene._visual_animations):
        if animation is not first_animation:
            animation.setCurrentTime(animation.duration())
    qapp.processEvents()

    first_animation.setCurrentTime(2000)
    qapp.processEvents()
    assert second in scene._move_animations
    second_reflow = scene._move_animations.get(existing_item)
    assert second_reflow is not None
    final = layout_positions(
        view.game, view.viewer, scene_width=scene.layout_width)[("hand", existing.uid)]
    final += QPointF(existing_item.default_size.width() - existing_item.size.width(), 0)
    assert second_reflow.endValue() == final


def test_hand_move_animation_defers_next_draw_layout(qapp, view):
    """第一张仍在移动时抽到第二张：第一张目标不变，第二张稍后才占用手牌位置。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    entries = view.game.state.timeline[before:]
    event = next(entry for entry in entries if entry.get("v") == "hand")
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    item = scene.cards[("hand", event["u"])]
    scene.play_visual_event(event)
    animation = scene._move_animations[item]
    expected = QPointF(scene._visual_events[animation]["_target"])

    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    entries = view.game.state.timeline[before:]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    assert scene._visual_events[animation]["_target"] == expected
    assert animation.endValue() == 1.0  # 中央动画仍是进度插值，不能改写为坐标终点
    animation.setCurrentTime(1000)
    qapp.processEvents()
    assert item.pos() == scene._visual_events[animation]["_center"]
    animation.setCurrentTime(2000)
    qapp.processEvents()
    assert item.pos() == expected


def test_hand_animation_reset_and_handoff_leave_no_hidden_items(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    entries = view.game.state.timeline[before:]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    assert any(not item.isVisible() for item in scene_items(view, "hand"))

    scene.reset_animations()
    assert all(item.isVisible() for item in scene_items(view, "hand"))

    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    entries = view.game.state.timeline[before:]
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    old_items = scene_items(view, "hand")
    assert any(not item.isVisible() for item in old_items)
    view._begin_handoff()
    assert not scene_items(view, "hand")
    assert all(item.scene() is None for item in old_items)


def test_hand_animation_skips_card_that_already_left(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    before = len(view.game.state.timeline)
    view.game.draw_cards(view.viewer, 1)
    entries = view.game.state.timeline[before:]
    event = next(entry for entry in entries if entry.get("v") == "hand")
    scene.sync_state(view.game, view.viewer, {}, True,
                     pending_entries=entries, play_pending=False)
    item = scene.cards[("hand", event["u"])]
    view.game.move_card(view.game.current, item.payload, "graveyard")

    scene.play_visual_event(event)
    assert not scene._move_animations
    assert not item.isVisible()
    scene.sync_state(view.game, view.viewer, {}, True, pending_entries=[])
    assert ("hand", item.uid) not in scene.cards


def test_viewer_handoff_and_restart_clear_animations(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.current.combat_index = 0
    view.refresh()
    assert scene._move_animations

    card = view.game.state.players[0].hand[0]
    view.game.state.timeline.append({"k": "a", "u": card.uid, "c": card.id, "p": 0})
    view.game.state.active = 1
    view.refresh()
    assert view._handoff_pending
    assert not scene._move_animations
    assert not scene._card_use_animations
    view.confirm_handoff()
    view.confirm_handoff()
    assert not scene._move_animations

    card = view.game.state.players[1].hand[0]
    view.game.state.timeline.append({"k": "a", "u": card.uid, "c": card.id, "p": 1})
    view._enqueue_timeline()
    assert scene._card_use_animations
    start(view, mulligan=False)
    assert not scene._move_animations
    assert not scene._card_use_animations
    assert not scene._card_use_items


def test_private_timeline_entries_follow_current_viewer(qapp, view):
    start(view, mulligan=False)
    view.game.state.timeline.append({"k": "l", "m": "仅先手可见", "o": 0})
    view.refresh()
    settle(view)
    assert any(view.log_list.item(i).text() == "仅先手可见"
               for i in range(view.log_list.count()))
    view.game.state.active = 1
    view.refresh()
    settle(view)
    assert all(view.log_list.item(i).text() != "仅先手可见"
               for i in range(view.log_list.count()))


def test_viewer_handoff_freezes_commands_hands_choices_and_timeline(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    assert not view._handoff_pending
    view.refresh()
    assert not view._handoff_pending
    assert scene.cards[("player", 0)].y() > scene.cards[("player", 1)].y()

    old_hand_items = scene_items(view, "hand")
    assert old_hand_items
    assert view.end_turn()
    assert view._handoff_pending
    assert view._handoff_stage == "transfer"
    assert all(item.scene() is None for item in old_hand_items)
    assert view.handoff_dialog is None
    assert scene.handoff_item.isVisible()
    assert scene.handoff_item.x() < scene.end_turn_item.x()
    assert (scene.handoff_item.y() + scene.handoff_item.size().height() / 2
            == scene.end_turn_item.y() + scene.end_turn_item.size().height() / 2)
    assert view.handoff_button.text() == "切换玩家"
    assert not scene_items(view, "hand")
    assert view.choice_dialog is None
    assert scene.cards[("player", 0)].y() > scene.cards[("player", 1)].y()
    before = list(view.timeline_queue)
    assert before
    assert not view.apply_command({"op": "end_turn"})
    view.play_next_timeline()
    assert view.timeline_queue == before

    view.handoff_button.click()  # 回合结束交接只需一次点击
    assert not view._handoff_pending
    assert not scene.handoff_item.isVisible()
    assert scene.cards[("player", 1)].y() > scene.cards[("player", 0)].y()
    assert scene_items(view, "hand", player=1)
    assert view.timeline_queue == before
    settle(view)


def test_handoff_clears_drag_and_reveals_only_new_viewer_hand(qapp, view):
    start(view, mulligan=False)
    view.resize(1600, 900)
    view.show()
    qapp.processEvents()
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    origin = item.scenePos()
    scene.drag_controller.press(item, origin)
    scene.drag_controller.move(origin + QPointF(160, -80))
    assert scene.drag_controller.drag_ghost is not None
    view.game.state.active = 1
    view.refresh()
    assert view._handoff_pending
    assert scene.drag_controller.drag_ghost is None
    assert scene.drag_controller.drag_arrow is None
    assert not any(key[0] == "hand" for key in scene.cards)
    view.confirm_handoff()
    expected = {card.uid for player in view.game.state.players for card in player.hand}
    hand_items = {key[1]: item for key, item in scene.cards.items() if key[0] == "hand"}
    assert set(hand_items) == expected
    assert {card.uid for card in view.game.state.players[1].hand} == {
        uid for uid, item in hand_items.items() if item.revealed}


def test_scene_visual_review(qapp, view):
    if os.environ.get("BWP_VISUAL_REVIEW") != "1":
        pytest.skip("仅在人工实图复核时运行")
    from pathlib import Path
    from PySide6.QtGui import QFontDatabase
    from client.gui.details import ShikigamiDetailDialog

    QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
    output = Path(".pytest_cache/gui-review")
    output.mkdir(parents=True, exist_ok=True)
    start(view, mulligan=False)
    view.resize(1600, 900)
    view.show()
    qapp.processEvents()
    assert view.grab().save(str(output / "battle.png"))

    view.game.state.phase = "upgrade"
    view.refresh()
    settle(view)
    qapp.processEvents()
    assert view.grab().save(str(output / "upgrade.png"))
    view.game.state.phase = "battle"
    view.refresh()
    settle(view)

    player = view.game.state.players[0]
    player.hand[:] = [card.model_copy(update={"uid": 2000 + i, "hand_seq": i + 1})
                      for i, card in enumerate((player.hand * 3)[:12])]
    view.refresh()
    settle(view)
    qapp.processEvents()
    assert view.grab().save(str(output / "hand-12.png"))

    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    scene.drag_controller.press(item, item.scenePos())
    scene.drag_controller.move(item.scenePos() + QPointF(180, -90))
    qapp.processEvents()
    assert view.grab().save(str(output / "drag.png"))
    scene.drag_controller.cancel()

    shiki = view.game.state.players[0].shikigami[0]
    awaken = F.card(10010909, shikigami=shiki.id, subtype="awaken",
                    awaken_power=2, awaken_health=2)
    form = F.card(10010910, shikigami=shiki.id, card_type="form",
                  form_power=2, form_health=6)
    view.db.cards[awaken.id] = awaken
    view.db.cards[form.id] = form
    shiki.awakened = awaken.id
    shiki.form = CardInstance(uid=9999, id=form.id)
    shiki.perm_power = 2
    shiki.perm_health = 2
    dialog = ShikigamiDetailDialog(view.game, Ref(player=0, shikigami=0), 0, view)
    dialog.resize(1000, 700)
    dialog.show()
    qapp.processEvents()
    assert dialog.grab().save(str(output / "detail.png"))
    dialog.close()


def test_cross_player_pending_choice_hands_off_on_entry_and_return(qapp, view):
    start(view, mulligan=False)
    game = view.game
    game.state.pending_choice = {
        "kind": "deck_top_pick", "player": 1, "count": 2,
        "options": [card.uid for card in game.state.players[1].deck[:2]],
        "remaining": 1,
    }
    view.refresh()
    assert view.viewer == 1
    assert view._handoff_pending
    assert view.choice_dialog is None
    assert not scene_items(view, "hand")

    view.confirm_handoff()
    assert view.choice_dialog is not None
    assert not view.choice_dialog.isHidden()
    assert view.answer_pending(game.state.pending_choice["options"][0])
    assert game.state.pending_choice is None
    assert view.viewer == 0
    assert view._handoff_pending
    assert view.choice_dialog is None
    assert not scene_items(view, "hand")
    view.confirm_handoff()
    assert scene_items(view, "hand", player=0)
    settle(view)


def test_handoff_skips_game_over_and_cleans_up_on_restart_and_return(qapp, view):
    start(view, mulligan=False)
    view.game.state.active = 1
    view.game.state.winner = 0
    view.refresh()
    assert view.viewer == 1
    assert not view._handoff_pending
    assert view.handoff_dialog is None

    start(view, mulligan=False)
    assert view.end_turn()
    assert view._handoff_pending
    start(view, mulligan=False)
    assert not view._handoff_pending
    assert view.handoff_dialog is None
    assert not view.battle_scene.handoff_item.isVisible()
    assert view.end_turn()
    view.return_to_menu()
    assert not view._handoff_pending
    assert view.handoff_dialog is None
    assert not view.battle_scene.handoff_item.isVisible()
    assert view.game is None
    assert view.stack.currentWidget() is view.setup_page


def test_right_click_opens_public_details_without_actions(qapp, view, monkeypatch):
    monkeypatch.setattr(QDialog, "exec", lambda _dialog: QDialog.Rejected)
    start(view, mulligan=False)
    view.resize(1600, 900)
    view.show()
    qapp.processEvents()
    scene = view.battle_scene
    scene.inputs_open = False
    calls = []
    scene.read_detail_requested.connect(lambda kind, _payload: calls.append(kind))
    actions = []
    scene.action_requested.connect(actions.append)

    def right_click(item, offset):
        pos = view.battle_view.mapFromScene(item.scenePos() + offset)
        QTest.mouseClick(view.battle_view.viewport(), Qt.RightButton, pos=pos)

    hand = scene.cards[("hand", view.game.current.hand[0].uid)]
    point = next(QPointF(x, y) for y in range(256) for x in range(180)
                 if hand.shape().contains(QPointF(x, y)))
    right_click(hand, point)
    shiki = scene.cards[("shiki", 0, 0)]
    right_click(shiki, QPointF(74, 105))
    player = scene.cards[("player", 0)]
    right_click(player, QPointF(48, 48))
    assert calls == ["hand", "shiki", "player"]
    assert actions == []

    hidden = scene.cards[("hand", view.game.state.players[1].hand[0].uid)]
    right_click(hidden, QPointF(55, 100))
    assert calls == ["hand", "shiki", "player"]


def test_battle_controls_keep_hand_padding_and_turn_position(qapp, view):
    from client.gui.battle_scene import HAND_SIZE, SCENE_WIDTH, display_hand, layout_positions

    start(view, mulligan=False)
    positions = layout_positions(view.game, view.viewer)
    assert positions[("player", 0)].x() == 12
    assert positions[("player", 1)].x() == 12
    assert positions[("log",)].x() == 12
    assert positions[("end_turn",)] == QPointF(1432, 348)
    ordered = display_hand(view.game, view.viewer, view.viewer)
    hand = positions[("hand", ordered[-1].uid)]
    assert hand.x() + HAND_SIZE.width() == SCENE_WIDTH - 12


def test_battle_view_uses_extra_width_instead_of_side_letterbox(qapp, view):
    from client.gui.battle_scene import SCENE_HEIGHT

    start(view, mulligan=False)
    view.resize(1800, 900)
    view.show()
    qapp.processEvents()
    scene = view.battle_scene
    viewport = view.battle_view.viewport()
    expected_width = SCENE_HEIGHT * viewport.width() / viewport.height()
    assert scene.layout_width == pytest.approx(expected_width)
    assert scene.sceneRect().width() == pytest.approx(expected_width)
    left = view.battle_view.mapFromScene(QPointF(0, 0)).x()
    right = view.battle_view.mapFromScene(QPointF(scene.sceneRect().width(), 0)).x()
    assert left == pytest.approx(0, abs=5)
    assert right == pytest.approx(viewport.width(), abs=5)


def test_battle_uses_configured_cardbacks_and_word_art_controls(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    assert all(item.pixmap is not None and not item.pixmap.isNull()
               for item in scene.deck_backs.values())
    hidden_hand = next(item for key, item in scene.cards.items()
                       if key[0] == "hand" and item.player != view.viewer)
    assert hidden_hand.pixmap is not None and not hidden_hand.pixmap.isNull()
    assert view.end_turn_button.text() == ""
    assert view.end_turn_button.isFlat()
    assert not view.end_turn_button.icon().isNull()
    assert view.end_turn_button.property("assetName") == "end_turn_button"

    view.game.state.active = 1 - view.viewer
    view._render_state()
    assert view.end_turn_button.property("assetName") == "opponent_turn_button"


def test_hotseat_game_settings_refresh_cardbacks_immediately(qapp, view, monkeypatch):
    from client.gui.settings import SettingsView
    from client.gui.ui_assets import cardback_pixmap, load_gui_settings, unnamed_misc_images

    start(view, mulligan=False)
    seen = {}

    def capture_exec(dialog):
        seen["dialog"] = dialog
        return QDialog.Rejected

    class Preview:
        selected = "三途花境"

        def __init__(self, *_args, **_kwargs):
            pass

        def exec(self):
            return QDialog.Accepted

    monkeypatch.setattr(QDialog, "exec", capture_exec)
    monkeypatch.setattr("client.gui.settings.CardbackPreviewDialog", Preview)
    view.open_settings()
    settings = seen["dialog"].findChild(SettingsView)
    settings.choose_cardback("own_cardback")
    deck = view.battle_scene.deck_backs[("deck_back", view.viewer, 0)]
    expected = cardback_pixmap("own").copy(6, 0, 264, 512)
    assert deck.pixmap.toImage() == expected.toImage()
    assert settings.cardback_buttons["own_cardback"].text() == "三途花境"

    default_icon = view.end_turn_button.icon().pixmap(208, 208).toImage()
    Preview.selected = unnamed_misc_images()[0]
    settings.choose_end_turn_background()
    assert load_gui_settings()["turn_background"] == Preview.selected
    assert view.end_turn_button.icon().pixmap(208, 208).toImage() != default_icon
    Preview.selected = "无"
    settings.choose_end_turn_background()
    assert load_gui_settings()["turn_background"] == ""
    assert view.end_turn_button.icon().pixmap(208, 208).toImage() == default_icon

    Preview.selected = unnamed_misc_images()[1]
    settings.choose_visual_option("opponent_turn_background")
    assert load_gui_settings()["opponent_turn_background"] == Preview.selected
    Preview.selected = "red"
    settings.choose_visual_option("defeated_variant")
    assert load_gui_settings()["defeated_variant"] == "red"
    Preview.selected = "purple"
    settings.choose_visual_option("upgrade_variant")
    assert load_gui_settings()["upgrade_variant"] == "purple"
    Preview.selected = "blue"
    settings.choose_visual_option("end_turn_variant")
    assert load_gui_settings()["end_turn_variant"] == "blue"
    Preview.selected = "silver"
    settings.choose_visual_option("opponent_turn_variant")
    assert load_gui_settings()["opponent_turn_variant"] == "silver"


def test_result_and_turn_banners_use_word_art(qapp, view):
    start(view, mulligan=False)
    view.game.state.winner = view.viewer
    view._render_state()
    assert view.result_banner.text() == ""
    assert view.result_banner.pixmap() is not None
    assert not view.result_banner.pixmap().isNull()
    assert view.result_banner.pixmap().width() >= 360
    assert view.result_banner.pixmap().height() >= 360
    assert view.battle_scene.result_item.sceneBoundingRect().center() == (
        view.battle_scene.sceneRect().center())
    assert view.battle_scene.result_back_item.y() >= (
        view.battle_scene.result_item.y() + view.result_banner.height())

    view.battle_scene.show_turn_banner(True)
    assert view.battle_scene.banner_pixmap_item.isVisible()
    assert view.battle_scene.banner_pixmap_item.property("assetName") == "your_turn_dark"


def test_timeline_refresh_interval_is_200ms(qapp, db, tmp_path):
    widget = HotseatView(db, store_path=tmp_path / "decks.json")
    assert widget.timeline_timer.interval() == 200
    widget.close()


def test_visual_events_are_nonblocking_and_not_added_to_text_log(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.state.timeline.append(
        {"k": "v", "v": "luck", "p": view.viewer, "s": 0, "dice": 6, "success": True})
    view._enqueue_timeline()
    assert not view.timeline_queue
    assert scene._visual_animations
    assert view.end_turn_button.isEnabled()
    animation = scene._visual_animations[0]
    assert animation.duration() <= 700
    assert scene._visual_events[animation]["v"] == "luck_dice"
    dice, offset = scene._visual_items[animation].layers[0]
    assert offset == QPointF(-dice.width() / 2, -dice.height() / 2)
    assert scene._visual_items[animation].pos() == scene.cards[("shiki", view.viewer, 0)].sceneBoundingRect().center()
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    result_animation = scene._visual_animations[0]
    assert scene._visual_events[result_animation]["v"] == "luck_result"
    result, offset = scene._visual_items[result_animation].layers[0]
    assert offset == QPointF(-result.width() / 2, -result.height() / 2 - 12)
    result_animation.setCurrentTime(result_animation.duration())
    qapp.processEvents()
    assert not scene._visual_animations


def test_visual_trace_links_timeline_queue_and_finish(qapp, view, caplog):
    start(view, mulligan=False)
    scene = view.battle_scene
    caplog.set_level("DEBUG", logger="bwpro.animation")
    index = len(view.game.state.timeline)
    view.game.state.timeline.append(
        {"k": "v", "v": "damage", "p": view.viewer, "s": 0, "amount": 2})
    view.refresh()
    first = scene._visual_animations[0]
    first_event = scene._visual_events[first]
    assert first_event["_t"] == index
    first_trace = first_event["_trace"]

    scene.play_visual_event({"v": "heal", "p": view.viewer, "s": 0,
                             "amount": 1, "_t": index + 1})
    queued = scene._visual_queue[0]
    queued_trace = queued["_trace"]
    first.setCurrentTime(first.duration())
    qapp.processEvents()
    second = scene._visual_animations[0]
    second.setCurrentTime(second.duration())
    qapp.processEvents()

    messages = [record.getMessage() for record in caplog.records
                if record.name == "bwpro.animation"]
    assert any(f"id={first_trace} stage=start timeline={index} kind=damage" in message
               for message in messages)
    assert any(f"id={queued_trace} stage=wait timeline={index + 1} kind=heal" in message
               for message in messages)
    assert any(f"id={first_trace} stage=finish timeline={index} kind=damage" in message
               for message in messages)
    assert any(f"id={queued_trace} stage=start timeline={index + 1} kind=heal" in message
               for message in messages)
    assert any(f"id={queued_trace} stage=finish timeline={index + 1} kind=heal" in message
               for message in messages)


def test_luck_visuals_play_sequentially(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "luck", "p": view.viewer, "s": 0, "dice": 1,
                             "success": False, "on_fail": True})
    scene.play_visual_event({"v": "luck_reroll", "p": view.viewer, "s": 0,
                             "dice": 6, "previous_dice": 1})
    assert len(scene._visual_animations) == 1
    first = scene._visual_animations[0]
    first.setCurrentTime(first.duration())
    qapp.processEvents()
    result = scene._visual_animations[0]
    assert scene._visual_events[result]["v"] == "luck_result"
    result.setCurrentTime(result.duration())
    qapp.processEvents()
    animation = scene._visual_animations[0]
    assert scene._visual_events[animation]["v"] == "luck_reroll"
    word, offset = scene._visual_items[animation].layers[0]
    assert offset == QPointF(-word.width() / 2, -word.height() / 2 - 12)


def test_granular_luck_visuals_play_directly(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "luck_dice", "p": view.viewer, "s": 0, "dice": 1})
    scene.play_visual_event({"v": "luck_result", "p": view.viewer, "s": 0,
                             "dice": 1, "success": False, "on_fail": True})
    animation = scene._visual_animations[0]
    assert scene._visual_events[animation]["v"] == "luck_dice"
    assert [event["v"] for event in scene._visual_queue] == ["luck_result"]


@pytest.mark.parametrize("success,on_fail,visible", [
    (True, False, True), (False, False, False),
    (False, True, True), (True, True, False),
])
def test_luck_result_visual_only_for_effect_branch(qapp, view, success, on_fail, visible):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "luck_result", "p": view.viewer, "s": 0,
                             "dice": 6 if success else 1, "success": success,
                             "on_fail": on_fail})
    assert bool(scene._visual_animations) is visible
    assert bool(scene._visual_queue) is False
    if visible:
        animation = scene._visual_animations[0]
        word, offset = scene._visual_items[animation].layers[0]
        assert offset == QPointF(-word.width() / 2, -word.height() / 2 - 12)


def test_visuals_on_different_targets_play_in_parallel(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "luck", "p": 0, "s": None, "dice": 4, "success": True, "g": 1})
    scene.play_visual_event({"v": "luck", "p": 1, "s": None, "dice": 2,
                             "success": False, "on_fail": True, "g": 1})
    assert len(scene._visual_animations) == 2
    positions = {scene._visual_events[animation]["p"]: item.pos()
                 for animation, item in scene._visual_items.items()}
    assert positions[0] == scene.cards[("player", 0)].sceneBoundingRect().center()
    assert positions[1] == scene.cards[("player", 1)].sceneBoundingRect().center()

    scene.play_visual_event({"v": "luck_reroll", "p": 0, "s": None,
                             "dice": 6, "previous_dice": 4, "g": 1})
    assert len(scene._visual_queue) == 3
    first = next(animation for animation, event in scene._visual_events.items()
                 if event["p"] == 0 and event["v"] == "luck_dice")
    first.setCurrentTime(first.duration())
    qapp.processEvents()
    assert len(scene._visual_animations) == 2
    assert len(scene._visual_queue) == 2


def test_heal_visual_uses_signed_number_at_target_center(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    target = scene.cards[("shiki", view.viewer, 0)]
    scene.play_visual_event({"v": "heal", "p": view.viewer, "s": 0, "amount": 12})
    animation = scene._visual_animations[0]
    item = scene._visual_items[animation]
    number, offset = item.layers[0]
    assert not number.isNull() and number.width() > 70
    assert offset == QPointF(-number.width() / 2, -number.height() / 2)
    assert item.pos() == target.sceneBoundingRect().center()


def test_damage_visual_centers_scaled_ink_and_signed_number(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    target = scene.cards[("shiki", view.viewer, 0)]
    scene.play_visual_event({"v": "damage", "p": view.viewer, "s": 0, "amount": 123})
    animation = scene._visual_animations[0]
    item = scene._visual_items[animation]
    assert len(item.layers) == 2
    background, number = item.layers[0][0], item.layers[1][0]
    assert not background.isNull() and not number.isNull()
    assert background.width() <= 180
    assert number.width() <= round(background.width() * 0.85)
    for layer, offset in item.layers:
        assert offset == QPointF(-layer.width() / 2, -layer.height() / 2)
    assert item.pos() == target.sceneBoundingRect().center()


def test_defeat_visual_is_centered_slightly_above_shiki(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    target = scene.cards[("shiki", view.viewer, 0)]
    scene.play_visual_event({"v": "defeated", "p": view.viewer, "s": 0})
    animation = scene._visual_animations[0]
    item = scene._visual_items[animation]
    word, offset = item.layers[0]
    assert offset == QPointF(-word.width() / 2, -word.height() / 2 - 12)
    assert item.pos() == target.sceneBoundingRect().center()


def test_immune_response_and_upgrade_visual_layouts(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "immune", "p": 0, "s": 0})
    assert len(scene._visual_animations) == 1
    animation = scene._visual_animations[0]
    word, offset = scene._visual_items[animation].layers[0]
    assert offset == QPointF(-word.width() / 2, -word.height() / 2)
    assert scene._visual_items[animation].pos() == scene.cards[("shiki", 0, 0)].sceneBoundingRect().center()
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()

    scene.play_visual_event({"v": "upgrade", "p": 0, "s": 1})
    animation = scene._visual_animations[0]
    word, offset = scene._visual_items[animation].layers[0]
    target = scene.cards[("shiki", 0, 1)]
    assert offset.y() == -target.size.height() / 2 - word.height() - 8
    assert scene._visual_items[animation].pos() == target.sceneBoundingRect().center()
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()

    scene.play_visual_event({"v": "response", "p": 1})
    animation = scene._visual_animations[0]
    layers = scene._visual_items[animation].layers
    assert len(layers) == 2
    assert layers[0][1].x() == -layers[0][0].width()
    assert layers[1][1].x() == 0
    assert scene._visual_items[animation].pos() == scene.sceneRect().center()
    scene.play_visual_event({"v": "response", "p": view.viewer})
    assert len(scene._visual_animations) == 1  # 己方响应不显示中央提示


def test_turn_start_visuals_survive_hotseat_handoff(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    view._handoff_pending = True
    view._handoff_stage = "transfer"
    view.game.state.timeline.append(
        {"k": "v", "v": "luck", "p": view.viewer, "s": 0, "dice": 4, "success": True})
    view._enqueue_timeline()
    assert not scene._visual_animations
    view.confirm_handoff()
    assert scene._visual_animations
    assert scene._visual_events[scene._visual_animations[0]]["dice"] == 4


def test_handoff_visual_queue_preserves_old_player_turn_end(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.state.players[1].combat_index = 0
    view.refresh()
    settle(view)
    card = view.game.state.players[0].hand[0]
    view.game.state.timeline.extend([
        {"k": "a", "u": card.uid, "c": card.id, "p": 0},
        {"k": "v", "v": "damage", "p": 0, "s": 1, "amount": 2},
    ])

    assert view.end_turn()
    assert scene.viewer == 0
    assert scene._visual_animations
    assert not scene.handoff_item.isVisible()
    first = scene._visual_animations[0]
    assert scene._visual_events[first]["v"] == "_card_use"
    first.setCurrentTime(first.duration())
    qapp.processEvents()
    assert scene._visual_animations
    assert not scene.handoff_item.isVisible()

    second = scene._visual_animations[0]
    assert scene._visual_events[second]["v"] == "damage"
    second.setCurrentTime(second.duration())
    qapp.processEvents()
    assert view._handoff_pending
    assert scene.handoff_item.isVisible()
    assert view._deferred_visuals[0]["v"] == "turn_start"
    assert any(entry.get("v") == "move" for entry in view._deferred_visuals)


def test_handoff_old_turn_animation_does_not_preview_enemy_countdown(qapp, view, monkeypatch):
    """旧方动画收尾不得用对方回合开始后的倒计时状态刷新小卡。"""
    from client.gui import battle_scene

    start(view, mulligan=False)
    scene = view.battle_scene
    enemy = view.game.state.players[1].shikigami[0]
    enemy.countdown = 2
    enemy.countdown_initial = 2
    enemy.countdown_block = F.block()
    enemy.countdown_source = enemy.id
    view.refresh()
    settle(view)
    calls = []
    original = battle_scene.entity_pixmap

    def record(shiki, *args, **kwargs):
        calls.append((shiki.countdown, kwargs.get("snapshot")))
        return original(shiki, *args, **kwargs)

    monkeypatch.setattr(battle_scene, "entity_pixmap", record)
    view.game.state.timeline.append(
        {"k": "v", "v": "damage", "p": 0, "s": 0, "amount": 1})
    assert view.end_turn()
    animation = scene._visual_animations[0]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()

    assert view._handoff_pending
    assert calls == []

    view.confirm_handoff()
    settle_visuals(view)
    assert any(countdown == 1 for countdown, _snapshot in calls)


def test_turn_start_enemy_generation_finishes_before_normal_draw(qapp, gdb, tmp_path):
    from client.gui.battle import HotseatView

    own = [100508, 100107, 100118, 100112]
    enemy = [100112, 100107, 100118, 100508]
    players = [("玩家A", own, F.deck_of(*own)), ("玩家B", enemy, F.deck_of(*enemy))]
    view = HotseatView(gdb, store_path=tmp_path / "decks.json")
    try:
        view.start_game(*players, seed=7, first=0, shuffle_team=False, mulligan=False,
                        check_deck=False, config=GameConfig(auto_skip_upgrade=True))
        settle(view)
        view.game.state.players[1].shikigami[0].level = 1
        assert view.end_turn()
        settle(view)
        before = len(view.game.state.timeline)
        assert view.end_turn()
        assert view._handoff_pending
        scene = view.battle_scene
        starts = []
        original_start = scene._start_traced_visual

        def record_start(event):
            if event.get("v") == "hand":
                starts.append((event["p"], event["reason"]))
            return original_start(event)

        scene._start_traced_visual = record_start
        view.confirm_handoff()
        view.timeline_timer.stop()
        events = [entry for entry in view.game.state.timeline[before:]
                  if entry.get("v") == "hand"]
        assert [(entry["p"], entry["reason"]) for entry in events] == [
            (1, "generate"), (0, "draw")]
        active = [event for event in scene._visual_events.values()
                  if event.get("v") == "hand"]
        assert [(event["p"], event["reason"]) for event in active] == [(1, "generate")]
        assert [(event["p"], event["reason"]) for event in scene._visual_queue
                if event.get("v") == "hand"] == [(0, "draw")]

        settle_visuals(view)
        assert starts == [(1, "generate"), (0, "draw")]
    finally:
        view.timeline_timer.stop()
        view.close()
        view.deleteLater()
        qapp.processEvents()


def test_handoff_old_viewer_builds_and_plays_turn_end_draw(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    before = len(view.game.state.timeline)
    view.game.draw_cards(0, 1)
    draw_event = next(entry for entry in view.game.state.timeline[before:]
                      if entry.get("v") == "hand")

    assert view.end_turn()
    assert scene.viewer == 0
    assert view._handoff_waiting
    assert not view._handoff_pending
    item = scene.cards.get(("hand", draw_event["u"]))
    assert item is not None
    assert item.player == 0 and item.revealed
    assert item.isVisible()
    assert item in scene._move_animations
    assert view._deferred_visuals[0]["v"] == "turn_start"
    assert all(not card.revealed for card in scene_items(view, "hand", player=1))

    animation = scene._move_animations[item]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert view._handoff_pending
    assert not scene_items(view, "hand")

    view.confirm_handoff()
    assert scene.viewer == 1
    assert all(card.revealed for card in scene_items(view, "hand", player=1))


def test_handoff_visual_confirmation_replays_retreat_and_turn_banner(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.state.players[1].combat_index = 0
    view.refresh()
    settle(view)
    card = view.game.state.players[0].hand[0]
    view.game.state.timeline.append({"k": "a", "u": card.uid, "c": card.id, "p": 0})
    banners = []
    monkeypatch.setattr(scene, "show_turn_banner", lambda own: banners.append(own))

    assert view.end_turn()
    assert banners == []
    while not view._handoff_pending:
        assert scene.visual_busy
        advance_visual_animations(scene)
    assert banners == []
    assert not scene._move_animations

    view.confirm_handoff()
    assert banners == [True]
    assert not view._deferred_visuals
    assert scene._move_animations
    retreat = next(iter(scene._move_animations.values()))
    assert retreat.endValue() != retreat.startValue()
    retreat.setCurrentTime(retreat.duration())
    qapp.processEvents()


def test_handoff_visual_turn_banner_waits_for_old_player_choice(qapp, view):
    start(view, mulligan=False)
    old_turn_key = view._last_turn_key
    view.game.state.active = 1
    view.game.state.turn += 1
    view.game.state.pending_choice = {
        "kind": "choose", "player": 0, "options": ["继续"],
    }
    view.refresh()

    assert view.viewer == 0
    assert view._last_turn_key == old_turn_key
    view.game.state.pending_choice = None
    view.refresh()
    view.confirm_handoff()
    assert view.battle_scene.banner_pixmap_item.property("assetName") == "your_turn_dark"


def test_handoff_visual_queue_defers_events_during_old_player_choice(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    view.game.state.active = 1
    view.game.state.turn += 1
    choice_uid = view.game.state.players[0].deck[0].uid
    view.game.state.pending_choice = {
        "kind": "deck_top_pick", "player": 0, "options": [choice_uid],
        "count": 1, "remaining": 1,
    }
    view.game.state.timeline.extend([
        {"k": "v", "v": "damage", "p": 0, "s": 0, "amount": 1},
        {"k": "v", "v": "turn_start", "p": 1},
        {"k": "v", "v": "luck_dice", "p": 1, "s": 0, "dice": 4},
    ])
    view.refresh()

    assert view.viewer == 0
    assert view._handoff_waiting
    assert view.choice_dialog is None  # 先等待旧方受伤动画收尾
    assert not view._handoff_pending
    assert [entry["v"] for entry in view._deferred_visuals] == ["turn_start", "luck_dice"]
    animation = scene._visual_animations[0]
    assert scene._visual_events[animation]["v"] == "damage"
    assert not scene._visual_queue

    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert view._handoff_waiting
    assert not view._handoff_pending
    assert view.choice_dialog is not None
    assert not view.end_turn()
    assert not view.apply_command({"op": "choose", "player": 1, "uid": choice_uid})
    assert view.game.state.pending_choice is not None

    assert view.answer_pending(choice_uid)
    assert view.game.state.pending_choice is None
    assert any(card.uid == choice_uid for card in view.game.state.players[0].hand)
    assert view._deferred_visuals[-1]["v"] == "hand"
    assert view._handoff_pending
    assert scene.viewer == 0
    assert not scene._visual_animations
    view.confirm_handoff()
    assert scene.viewer == 1
    assert not view._deferred_visuals
    animation = scene._visual_animations[0]
    assert scene._visual_events[animation]["v"] == "luck_dice"
    assert scene._visual_events[animation]["p"] == 1


def test_handoff_choice_result_skips_handoff_and_shows_result(qapp, view):
    """回合交接等待中作答致死：不再进入下一次切换玩家，直接终止并显示胜负。"""
    start(view, mulligan=False)
    view.game.state.active = 1
    view.game.state.turn += 1
    choice_uid = view.game.state.players[0].deck[0].uid
    view.game.state.pending_choice = {
        "kind": "deck_top_pick", "player": 0, "options": [choice_uid],
        "count": 1, "remaining": 1,
    }
    view.game.state.timeline.append({"k": "v", "v": "turn_start", "p": 1})
    view.refresh()
    assert view._handoff_waiting
    real_apply = view.game.apply

    def lethal_answer(command):
        real_apply(command)
        view.game.state.winner = 0

    view.game.apply = lethal_answer
    assert view.answer_pending(choice_uid)
    assert view.game.state.winner == 0
    assert not view._handoff_waiting
    assert not view._handoff_pending
    assert not view.battle_scene.visual_busy
    assert not view.result_banner.isHidden()
    assert not view.result_back.isHidden()


def test_upgrade_visual_busy_locks_inputs_and_focus(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    scene = view.battle_scene
    view.game.state.timeline.append(
        {"k": "v", "v": "luck_dice", "p": 0, "s": 0, "dice": 4})
    view._enqueue_timeline()

    assert not view._inputs_open()
    assert scene.visual_busy
    assert not scene.focus_overlay.isVisible()
    assert not scene.upgrade_badges
    assert not view.upgrade(1)

    animation = scene._visual_animations[0]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert not scene.visual_busy
    assert view._inputs_open()
    assert scene.focus_overlay.isVisible()
    assert scene.upgrade_badges
    assert view.upgrade(1)


def test_upgrade_visual_busy_does_not_wait_for_text_log(qapp, view):
    start(view, mulligan=False, config=GameConfig(auto_skip_upgrade=False))
    view.game.state.timeline.append({"k": "l", "m": "升级阶段文字记录", "o": 0})
    view._enqueue_timeline()
    assert view.timeline_queue
    assert view._inputs_open()
    assert view.upgrade(1)


def test_consecutive_upgrade_focus_refreshes_after_visual(qapp, view):
    start(view, mulligan=False, config=GameConfig(
        auto_skip_upgrade=False, upgrade_rule="free", max_level=1))
    scene = view.battle_scene
    view.game.current.upgrades = 2
    view.refresh()
    item = scene.cards[("shiki", 0, 1)]
    original_art = item.pixmap.cacheKey()
    second = next(index for index in view.game.legal_upgrade_indices(0) if index != 1)

    assert view.upgrade(1)
    assert scene.visual_busy
    assert not view.upgrade(second)
    animation = scene._visual_animations[0]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()

    assert item.pixmap.cacheKey() != original_art
    assert 1 not in scene.upgrade_badges
    assert not item.playable
    assert scene.focus_overlay.isVisible()
    assert scene.focus_overlay.path().contains(item.sceneBoundingRect().center())
    assert view.upgrade(second)


def test_defeat_word_art_precedes_revive_countdown(qapp, view, monkeypatch):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"k": "v", "v": "defeated", "p": view.viewer, "s": 0})
    assert scene.defeat_countdown_hidden(view.viewer, 0)
    animation = scene._visual_animations[0]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert not scene.defeat_countdown_hidden(view.viewer, 0)


def test_animation_groups_only_parallelize_same_effect(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "luck", "p": 0, "s": None, "dice": 4, "success": True, "g": 7})
    scene.play_visual_event({"v": "luck", "p": 1, "s": None, "dice": 2, "success": False, "g": 7})
    scene.play_visual_event({"v": "damage", "p": 0, "s": 0, "amount": 3})
    assert len(scene._visual_animations) == 2
    while scene._visual_animations and all(
            event["v"] != "damage" for event in scene._visual_events.values()):
        advance_visual_animations(scene)
    assert len(scene._visual_animations) == 1
    assert scene._visual_events[scene._visual_animations[0]]["v"] == "damage"


def test_movement_damage_defeat_and_return_share_linear_queue(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    scene._animate_position(item, QPointF(646, 460))
    scene.play_visual_event({"v": "damage", "p": 0, "s": 1, "amount": 3, "g": 9})
    scene.play_visual_event({"v": "damage", "p": 1, "s": 1, "amount": 2, "g": 9})
    scene.play_visual_event({"v": "defeated", "p": 0, "s": 0})
    scene._animate_position(item, QPointF(196, 570))
    assert len(scene._move_animations) == 1
    assert len(scene._visual_animations) == 1
    assert scene._visual_events[scene._visual_animations[0]]["v"] == "_move"

    first_move = next(iter(scene._move_animations.values()))
    first_move.setCurrentTime(first_move.duration())
    qapp.processEvents()
    assert len(scene._visual_animations) == 2
    advance_visual_animations(scene)
    assert len(scene._visual_animations) == 1
    assert scene._visual_events[scene._visual_animations[0]]["v"] == "defeated"
    scene._visual_animations[0].setCurrentTime(scene._visual_animations[0].duration())
    qapp.processEvents()
    assert len(scene._move_animations) == 1


def test_deck_reveal_displays_public_card_at_center(qapp, view):
    from client.gui.battle_scene import HAND_FADE_DURATION, center_hand_position

    start(view, mulligan=False)
    scene = view.battle_scene
    top = view.game.current.deck[0]
    scene.play_visual_event({
        "k": "v", "v": "reveal", "p": view.viewer, "u": top.uid,
        "c": top.id, "pub": True})

    assert len(scene._visual_animations) == 1
    animation = scene._visual_animations[0]
    item = next(item for item, current in scene._move_animations.items()
                if current is animation)
    assert item.revealed and item.cdef.id == top.id
    animation.setCurrentTime(HAND_FADE_DURATION)
    qapp.processEvents()
    assert item.pos() == center_hand_position(scene.layout_width)
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert item.scene() is None


def test_field_destroyed_item_waits_for_pending_visual(qapp, db, view, monkeypatch):
    """幻境归零事件未播放时保留旧图元，避免终态同步提前移除。"""
    from client.gui import battle_scene
    from core.model import FieldState

    def fake_field_pixmap(_field, _db, *, height=None, **_kwargs):
        pixmap = QPixmap(height, height)
        pixmap.fill(QColor("#735a91"))
        return pixmap

    monkeypatch.setattr(battle_scene, "field_pixmap", fake_field_pixmap)
    db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=6)
    start(view, mulligan=False)
    field = FieldState(card=CardInstance(uid=901, id=10010151), intensity=6)
    view.game.current.fields.append(field)
    view.refresh()
    settle(view)
    scene = view.battle_scene
    key = ("field", 0, 0)
    item = scene.cards[key]
    position = QPointF(item.pos())
    view.game.current.fields.clear()

    scene.sync_state(view.game, 0, {}, True, play_pending=False, pending_entries=[
        {"k": "v", "v": "field", "p": 0, "u": 901, "old": 6, "new": 0}])
    assert scene.cards[key] is item
    assert item.pos() == position
    assert item.field_intensity == 6

    scene.sync_state(view.game, 0, {}, True, pending_entries=[])
    assert key not in scene.cards


def test_enemy_field_destroy_is_hidden_until_hotseat_handoff(qapp, db, view, monkeypatch):
    """荒的敌方自毁幻境在交接前保持可见，确认后才播放归零和移除。"""
    from client.gui import battle_scene

    def fake_field_pixmap(_field, _db, *, height=None, **_kwargs):
        pixmap = QPixmap(height, height)
        pixmap.fill(QColor("#735a91"))
        return pixmap

    monkeypatch.setattr(battle_scene, "field_pixmap", fake_field_pixmap)
    db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=6,
        abilities=[F.block(F.Step(op="field_op", pick="self_field", action="destroy"),
                           when="on_turn_start", condition={"active": "self"})])
    start(view, mulligan=False)
    card = CardInstance(uid=901, id=10010151)
    view.game._summon_field(1, card, db.cards[10010151], Ref(player=1, shikigami=0))
    view.refresh()
    settle(view)
    key = ("field", 1, 0)
    assert key in view.battle_scene.cards

    assert view.end_turn()
    assert view._handoff_pending
    assert key in view.battle_scene.cards
    view.confirm_handoff()
    settle_visuals(view)
    assert key not in view.battle_scene.cards


def test_field_art_waits_for_combat_damage_animation(qapp, db, view, monkeypatch):
    from client.gui import battle_scene
    from core.model import FieldState

    field_id = 10010151
    db.cards[field_id] = F.card(
        field_id, card_type="field", token=True, intensity=6)
    db.shikigami[100101].abilities = [F.block(
        F.Step(op="field_op", side="self", pick="all", amount=1),
        when="on_damage", condition={"source_shikigami": "self", "kind": "combat"})]
    calls = []

    def fake_field_pixmap(field, _db, *, height=None, **_kwargs):
        calls.append(field.intensity)
        pixmap = QPixmap(height, height)
        pixmap.fill(QColor("#735a91"))
        return pixmap

    monkeypatch.setattr(battle_scene, "field_pixmap", fake_field_pixmap)
    start(view, mulligan=False)
    field = FieldState(
        card=CardInstance(uid=901, id=field_id), intensity=6, shikigami=100101)
    view.game.current.fields.append(field)
    view.refresh()
    settle(view)
    assert calls == [6]

    view.game.deal_to_shikigami(
        Ref(player=1, shikigami=0), 1, Ref(player=0, shikigami=0), kind="combat")
    view.game._drain_queue()
    view.refresh()
    assert field.intensity == 7
    assert calls == [6]
    events = [entry for entry in view.game.state.timeline if entry.get("v") == "field"]
    assert len(events) == 1
    assert events[0]["u"] == field.card.uid
    assert (events[0]["old"], events[0]["new"]) == (6, 7)
    assert view.battle_scene.visual_busy

    settle_visuals(view)
    assert calls[-1] == 7


def test_entity_art_waits_for_damage_animation(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    original = item.pixmap.cacheKey()
    view.game.deal_to_shikigami(Ref(player=0, shikigami=0), 1, Ref(player=1, shikigami=0))
    view.refresh()
    assert item.pixmap.cacheKey() == original
    animation = scene._visual_animations[0]
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    assert item.pixmap.cacheKey() != original


def test_player_health_color_tracks_missing_and_bonus_cap(qapp, view):
    start(view, mulligan=False)
    player = view.game.current
    player.health = 20
    view.refresh()
    item = view.battle_scene.cards[("player", view.viewer)]
    assert item.health_color == "red"
    player.max_health = 35
    player.health = 35
    view.refresh()
    assert item.health_color == "green"
    player.max_health = player.health = 30
    view.refresh()
    assert item.health_color == "white"


def test_assault_and_response_animations_use_viewer_sides_and_order(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.play_visual_event({"v": "assault", "p": 1})
    animation = scene._visual_animations[0]
    assert animation.duration() == 900
    assert scene._visual_items[animation].pos().x() > scene.sceneRect().center().x()
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()

    card = view.game.state.players[1].hand[0]
    scene.animate_card_use(card.uid, card.id, 1, response=True)
    assert scene._visual_events[scene._visual_animations[0]]["v"] == "response"
    response_animation = scene._visual_animations[0]
    response_animation.setCurrentTime(response_animation.duration())
    qapp.processEvents()
    card_animation = scene._card_use_animations[0]
    assert scene._card_use_sources[card_animation]["big_pos"].x() > scene.sceneRect().center().x()


def test_awaken_stats_refresh_together_before_card_effect(qapp, db, view, monkeypatch):
    awaken_id = 10010153
    db.cards[awaken_id] = F.card(
        awaken_id, token=True, subtype="awaken", level=2,
        awaken_power=1, awaken_health=1,
        abilities=[F.block(
            F.Step(op="damage", amount=1, target=F.T(kind="all", pool="enemy_player")),
            when="on_card_played")])
    start(view, mulligan=False)
    view.game.current.shikigami[0].level = 2
    card = F.give(view.game, 0, awaken_id)
    played = []
    original = view.battle_scene.play_visual_event

    def capture(event):
        played.append(dict(event))
        return original(event)

    monkeypatch.setattr(view.battle_scene, "play_visual_event", capture)
    assert view.play_card(card.uid)
    view.timeline_timer.stop()
    stats = [entry for entry in played if entry.get("v") == "stat"
             and (entry.get("p"), entry.get("s")) == (0, 0)]
    damage = next(entry for entry in played if entry.get("v") == "damage")
    assert len(stats) == 1, played
    assert played.index(stats[0]) < played.index(damage)
    assert stats[0]["r"]["power"] == 4
    assert stats[0]["r"]["health"] == stats[0]["r"]["max_health"] == 5


def test_combat_card_stats_refresh_between_card_and_move(qapp, db, view, monkeypatch):
    """战斗牌力量是本次战斗的临时力量，不用战力小图标；用牌→加成→卡面
    效果→移入战斗区→并行战斗伤害→数值刷新严格按此时点排列。"""
    cid = 10010154
    db.cards[cid] = F.card(cid, card_type="combat", token=True, steps=[
        F.Step(op="buff_power", amount=2, target=F.T(kind="self")),
        F.Step(op="gain_shield", amount=2, target=F.T(kind="self")),
        F.Step(op="damage", amount=1, target=F.T(kind="all", pool="enemy_player")),
    ])
    start(view, mulligan=False)
    seen = []
    original = view.game._apply_combat_stats

    def capture(ref, shiki, power, shield, *, battle_scoped):
        original(ref, shiki, power, shield, battle_scoped=battle_scoped)
        seen.append((shiki.temp_power, shiki.combat_power))

    monkeypatch.setattr(view.game, "_apply_combat_stats", capture)
    view.game.state.players[1].shield = 0  # 让卡面效果伤害实际扣血，产生完整时点序列
    card = F.give(view.game, 0, cid)
    view.play_card(card.uid)
    assert seen == [(2, 0)]
    entries = [entry for entry in view.game.state.timeline
               if entry.get("k") == "a" or (entry.get("k") == "v"
               and (entry.get("r") or {}).get("reason") != "orb_spend")]
    kinds = [entry.get("v", "card_use") for entry in entries]
    assert kinds.index("card_use") < kinds.index("stat")
    assert kinds.index("stat") < kinds.index("damage") < kinds.index("move")
    combat_damage = [entry for entry in entries if entry.get("v") == "damage"
                     and entry.get("amount") != 1]
    assert len(combat_damage) == 1  # 敌方战斗区为空，仅攻击牌手
    assert view.game.state.players[0].shikigami[0].temp_power == 0


def test_form_art_refreshes_after_card_use(qapp, db, view):
    form_id = 10010155
    db.cards[form_id] = F.card(form_id, token=True, card_type="form",
                               form_power=2, form_health=6)
    start(view, mulligan=False)
    item = view.battle_scene.cards[("shiki", 0, 0)]
    original = item.pixmap.cacheKey()
    card = F.give(view.game, 0, form_id)
    view.play_card(card.uid)
    settle(view)
    assert item.cdef.id == form_id
    assert item.pixmap.cacheKey() != original


def test_snapshot_missing_form_uses_live_form_but_explicit_none_does_not(
        qapp, db, view, monkeypatch):
    """旧快照缺 form 键时兼容实时形态；显式 None 必须固定为无形态。"""
    from client.gui import battle_scene

    form_id = 10010155
    db.cards[form_id] = F.card(form_id, token=True, card_type="form",
                               form_power=2, form_health=6)
    start(view, mulligan=False)
    scene = view.battle_scene
    shiki = view.game.current.shikigami[0]
    shiki.form = CardInstance(uid=10000, id=form_id)
    view.refresh()
    settle(view)
    snapshot = view.game._stat_event(Ref(player=0, shikigami=0))["r"]
    legacy_snapshot = dict(snapshot)
    legacy_snapshot.pop("form")

    rendered = []
    original = battle_scene.entity_pixmap

    def capture(*args, **kwargs):
        form = kwargs.get("form")
        rendered.append(form.id if form is not None else None)
        return original(*args, **kwargs)

    monkeypatch.setattr(battle_scene, "entity_pixmap", capture)
    scene._refresh_defeated_entity(0, 0, snapshot=legacy_snapshot)
    assert rendered[-1] == form_id
    scene._refresh_defeated_entity(0, 0, snapshot=dict(snapshot, form=None))
    assert rendered[-1] is None


def test_form_art_waits_for_card_use_and_preserves_pre_form_stat(
        qapp, db, view, monkeypatch):
    """出击动画未完即使用形态时，旧数值帧仍显示原式神，进场帧才换形态。"""
    from client.gui import battle_scene

    form_id = 10010155
    db.cards[form_id] = F.card(form_id, token=True, card_type="form",
                               form_power=2, form_health=6)
    start(view, mulligan=False)
    scene = view.battle_scene
    shiki = view.game.current.shikigami[0]
    shiki.level = 2
    view.game.current.orb = 2
    view.game.state.players[1].shikigami[0].level = 1
    view.game.state.players[1].combat_index = 0
    view.refresh()
    settle(view)

    rendered = []
    original = battle_scene.entity_pixmap

    def capture(*args, **kwargs):
        form = kwargs.get("form")
        rendered.append((args[0], form.id if form is not None else None,
                         kwargs.get("snapshot")))
        return original(*args, **kwargs)

    monkeypatch.setattr(battle_scene, "entity_pixmap", capture)
    assert view.assault(0)
    view.timeline_timer.stop()
    old_stat = next(entry for entry in reversed(view.game.state.timeline)
                    if entry.get("v") == "stat"
                    and (entry.get("p"), entry.get("s")) == (0, 0))
    assert not any(event.get("r") is old_stat["r"]
                   for event in scene._visual_events.values())

    card = F.give(view.game, 0, form_id)
    assert view.play_card(card.uid, usage_id=None)
    assert view._usage_pending is None and view.pending_command is None
    assert shiki.form is not None and shiki.form.id == form_id
    view.timeline_timer.stop()
    entries = view.game.state.timeline
    card_use_index = next(index for index, entry in enumerate(entries)
                          if entry.get("k") == "a" and entry.get("u") == card.uid)
    assert entries.index(old_stat) < card_use_index

    def finish_until(snapshot=None, card_uid=None):
        def started():
            return any(event.get("r") is snapshot if snapshot is not None
                       else event.get("u") == card_uid
                       for event in scene._visual_events.values())

        while not started():
            animations = list(scene._visual_animations)
            assert animations or scene._visual_queue
            advance_visual_animations(scene, animations)

    finish_until(snapshot=old_stat["r"])
    assert [form for current, form, snapshot in rendered
            if snapshot is old_stat["r"]] == [None], rendered

    finish_until(card_uid=card.uid)
    assert not [form for current, form, snapshot in rendered
                if current is shiki and snapshot is not old_stat["r"] and form == form_id]
    settle(view)
    target_renders = [form for current, form, _snapshot in rendered if current is shiki]
    assert target_renders[-1] == form_id, (target_renders, scene._visual_animations,
                                           scene._visual_queue, scene._move_animations)
    assert scene.cards[("shiki", 0, 0)].cdef.id == form_id


def test_form_attach_refresh_precedes_on_play_effect(qapp, db, view):
    form_id = 10010155
    db.cards[form_id] = F.card(
        form_id, token=True, card_type="form", form_power=2, form_health=6,
        steps=[F.Step(op="damage", amount=1, target={"kind": "all", "pool": "enemy_player"})])
    start(view, mulligan=False)
    view.game.current.shikigami[0].level = 3
    view.game.current.orb = 3
    card = F.give(view.game, 0, form_id)
    assert view.play_card(card.uid, usage_id=None)
    entries = view.game.state.timeline
    stat_index = next(index for index, entry in enumerate(entries)
                      if entry.get("v") == "stat" and (entry.get("r") or {}).get("form") == form_id)
    damage_index = next(index for index, entry in enumerate(entries)
                        if entry.get("v") == "damage")
    assert stat_index < damage_index


def test_form_effect_keyword_refresh_uses_later_snapshot(qapp, db, view):
    form_id = 10010155
    db.cards[form_id] = F.card(
        form_id, token=True, card_type="form", form_power=2, form_health=6,
        steps=[F.Step(op="grant_keyword", keyword="haste", target={"kind": "self"})])
    start(view, mulligan=False)
    view.game.current.shikigami[0].level = 3
    view.game.current.orb = 3
    card = F.give(view.game, 0, form_id)
    assert view.play_card(card.uid, usage_id=None)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    assert item.border_color == "yellow"  # 形态帧尚不应显示效果授予的迅捷蓝框
    stats = [entry for entry in view.game.state.timeline
             if entry.get("v") == "stat" and (entry.get("r") or {}).get("form") == form_id]
    assert len(stats) == 2
    assert "haste" not in stats[0]["r"]["keywords"]
    assert "haste" in stats[1]["r"]["keywords"]
    scene._refresh_defeated_entity(0, 0, snapshot=stats[0]["r"])
    assert item.border_color == "yellow"
    scene._refresh_defeated_entity(0, 0, snapshot=stats[1]["r"])
    assert item.border_color == "blue"


def test_form_summon_waits_for_retreat_before_appearing(qapp, db, view):
    from client.gui.battle_scene import combat_position

    form_id = 10010155
    db.cards[form_id] = F.card(
        form_id, token=True, card_type="form", form_power=2, form_health=6,
        steps=[F.Step(op="summon", shikigami=10020499, inherit_stats=True, energy_ratio=0.5)])
    db.shikigami[10020499] = F.shiki(10020499, kind="summon")
    start(view, mulligan=False)
    game = view.game
    game.current.shikigami[0].level = 3
    game.current.orb = 3
    game.current.combat_index = 0
    card = F.give(game, 0, form_id)
    assert view.play_card(card.uid, usage_id=None)
    view.timeline_timer.stop()
    scene = view.battle_scene
    entries = game.state.timeline
    stat = next(entry for entry in entries if entry.get("v") == "stat"
                and (entry.get("r") or {}).get("form") == form_id)
    retreat = next(entry for entry in entries if entry.get("v") == "move"
                   and entry.get("zone") == "ready")
    combat = next(entry for entry in entries if entry.get("v") == "move"
                  and entry.get("zone") == "combat")
    assert entries.index(stat) < entries.index(retreat) < entries.index(combat)
    summoned = scene.cards[("shiki", 0, 4)]
    assert not summoned.isVisible()

    scene.play_visual_event(stat)
    advance_visual_animations(scene)
    assert not summoned.isVisible()
    scene.play_visual_event(retreat)
    advance_visual_animations(scene)
    assert not summoned.isVisible()
    scene.play_visual_event(combat)
    for _ in range(20):
        if any(event.get("v") == "move" and event.get("zone") == "combat"
               for event in scene._visual_events.values()):
            break
        advance_visual_animations(scene)
    assert summoned.isVisible()
    advance_visual_animations(scene)
    assert summoned.pos() == combat_position(scene.layout_width, False)


def test_choice_view_transparent_background_and_compact_layout(qapp, db, view):
    field_id = 10010161
    db.cards[field_id] = F.card(field_id, shikigami=100101, card_type="field", intensity=3)
    start(view, mulligan=False)
    first = F.give(view.game, 0, field_id)
    view.game._open_discard_pick(0, 1, card_type="field")
    view.refresh()
    settle(view)
    dialog = view.choice_dialog
    assert "background: transparent" in dialog.option_view.styleSheet()
    assert dialog.option_view._wrappers[first.uid].layout().spacing() == 0
    assert dialog.width() <= 720


def test_deck_back_layout_and_pixmap_orientation(qapp, view):
    from client.gui.battle_scene import (
        DECK_BACK_SIZE, END_TURN_SIZE, SCENE_WIDTH, deck_back_layout, layout_positions,
    )
    from client.gui.ui_assets import cardback_pixmap

    scale = 900 / 1280
    reference = {
        (1, 0): (1566, 302, -65, 22),
        (1, 1): (1598, 283, -50, 21),
        (1, 2): (1620, 270, -45, 20),
        (0, 0): (1620, 634, 45, 20),
        (0, 1): (1598, 621, 50, 21),
        (0, 2): (1566, 602, 65, 22),
    }
    for scene_width in (SCENE_WIDTH, 1800):
        button_center = layout_positions(scene_width=scene_width)[("end_turn",)] + QPointF(
            END_TURN_SIZE / 2, END_TURN_SIZE / 2)
        for (player, index), (x, y, direction, z_value) in reference.items():
            position, rotation, actual_z = deck_back_layout(
                player, index, 0, scene_width)
            expected_center = QPointF(x + scene_width - SCENE_WIDTH, y)
            center = position + QPointF(
                DECK_BACK_SIZE.width() / 2, DECK_BACK_SIZE.height() / 2)
            assert center.x() == pytest.approx(expected_center.x())
            assert center.y() == pytest.approx(expected_center.y())
            if player == 0:
                assert center.y() + reference[1, 2 - index][1] == pytest.approx(
                    2 * button_center.y())
            assert rotation == pytest.approx(direction)
            assert actual_z == z_value

    start(view, mulligan=False)
    assert DECK_BACK_SIZE.width() == pytest.approx(math.hypot(67, 148) * scale)
    assert DECK_BACK_SIZE.height() == pytest.approx(301 * scale)
    for player in (0, 1):
        side = "own" if player == view.viewer else "enemy"
        original = cardback_pixmap(side)
        expected = original.copy(6, 0, 264, 512)  # 去掉原图外框在两侧留下的黑边
        for index in range(3):
            item = view.battle_scene.deck_backs[("deck_back", player, index)]
            assert item.pixmap.toImage() == expected.toImage()


def test_move_visual_uses_event_zone_instead_of_final_state(qapp, view):
    from client.gui.battle_scene import layout_positions

    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    view.game.state.players[0].combat_index = 0
    expected = layout_positions(view.game, view.viewer,
                                scene_width=scene.layout_width)[("shiki", 0, 0)]
    scene.play_visual_event({"v": "move", "p": 0, "s": 0, "zone": "combat"})
    animation = scene._move_animations[item]
    assert animation.endValue() == expected
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()
    view.game.state.players[0].combat_index = None
    scene.play_visual_event({"v": "move", "p": 0, "s": 0, "zone": "ready"})
    animation = scene._move_animations[item]
    assert animation.endValue() == QPointF(196, 520)


def test_move_events_preserve_ready_between_repeated_attacks(qapp, view):
    """连续攻击的换位不得丢弃中间的准备区回位。"""
    from client.gui.battle_scene import combat_position

    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    scene.play_visual_event({"v": "move", "p": 0, "s": 0, "zone": "combat"})
    scene.play_visual_event({"v": "move", "p": 0, "s": 0, "zone": "ready"})
    scene.play_visual_event({"v": "move", "p": 0, "s": 0, "zone": "combat"})

    assert [event["zone"] for event in scene._visual_queue
            if event.get("v") == "move"] == ["ready", "combat"]
    for zone in ("combat", "ready", "combat"):
        animation = scene._move_animations[item]
        assert animation.endValue() == (
            combat_position(scene.layout_width, False) if zone == "combat"
            else QPointF(196, 520))
        animation.setCurrentTime(animation.duration())
        qapp.processEvents()


def test_faction_change_visual_uses_current_shiki_center(qapp, view):
    """派系变更图标在小卡中心按 0.5/1/0.5 秒渐现、保持、渐隐。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    scene.play_visual_event({"v": "faction", "p": 0, "s": 0, "new": "青岚"})
    animation = scene._visual_animations[0]
    visual = scene._visual_items[animation]
    assert animation.duration() == 2000
    assert visual.property("assetName") == "faction_blue_2"
    assert visual.pos() == item.sceneBoundingRect().center()
    animation.setCurrentTime(250)
    assert visual.opacity() == pytest.approx(0.5)
    animation.setCurrentTime(1000)
    assert visual.opacity() == 1
    animation.setCurrentTime(1750)
    assert visual.opacity() == pytest.approx(0.5)
    animation.setCurrentTime(2000)
    qapp.processEvents()
    assert visual.scene() is None


def test_opening_upgrade_waits_for_opening_sequence(qapp, view):
    """开局升级动画必须等 opening 遮罩结束后再播放。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    scene.show_opening_sequence(view.game, view.viewer)
    scene.play_visual_event({"v": "upgrade", "p": 0, "s": 0})
    assert scene._visual_queue
    scene.hide_opening()
    assert scene._visual_animations


def test_combat_damage_defeat_and_return_are_parallel_phases(qapp, view):
    start(view, mulligan=False)
    pa, pb = view.game.state.players
    pa.shikigami[0].level = pb.shikigami[0].level = 1
    pa.shikigami[0].health = pb.shikigami[0].health = 3
    pb.combat_index = 0
    view.assault(0)
    entries = [entry for entry in view.game.state.timeline if entry.get("k") == "v"]
    damage = [entry for entry in entries if entry["v"] == "damage"]
    stats = [entry for entry in entries if entry["v"] == "stat"
             and entry.get("s") is not None]  # 排除消耗点的牌手即时快照
    defeats = [entry for entry in entries if entry["v"] == "defeated"]
    returns = [entry for entry in entries
               if entry["v"] == "move" and entry.get("zone") == "ready"]
    assert len(damage) == len(stats) == len(defeats) == len(returns) == 2
    for wave in (damage, stats, defeats, returns):
        assert len({entry.get("g") for entry in wave}) == 1
        assert wave[0].get("g") is not None
    assert len({damage[0]["g"], stats[0]["g"], defeats[0]["g"], returns[0]["g"]}) == 4
    kinds = [entry["v"] for entry in entries]
    damage_indices = [i for i, entry in enumerate(entries) if entry["v"] == "damage"]
    return_indices = [i for i, entry in enumerate(entries)
                      if entry["v"] == "move" and entry.get("zone") == "ready"]
    stat_indices = [i for i, entry in enumerate(entries)
                    if entry["v"] == "stat" and entry.get("s") is not None]
    assert max(damage_indices) < min(stat_indices) < kinds.index("defeated") \
        < min(return_indices)


def test_combat_visual_defeat_snapshot(qapp, view, monkeypatch):
    import json
    from client.gui import battle_scene, cardart
    from client.gui.battle_scene import combat_position, layout_positions

    rendered = []
    visible = []
    original = cardart._cached_entity_pixmap
    original_entity = battle_scene.entity_pixmap

    def capture(*args):
        state = json.loads(args[2])
        state["_defeated"] = json.loads(args[1])["_defeated"]
        rendered.append(state)
        return original(*args)

    def capture_visible(*args, **kwargs):
        pixmap = original_entity(*args, **kwargs)
        if kwargs.get("snapshot") is not None:
            state = dict(rendered[-1])
            state["_key"] = next((pi, index) for pi, player in enumerate(
                view.game.state.players) for index, shiki in enumerate(player.shikigami)
                                 if shiki is args[0])
            visible.append(state)
        return pixmap

    monkeypatch.setattr(cardart, "_cached_entity_pixmap", capture)
    monkeypatch.setattr(battle_scene, "entity_pixmap", capture_visible)
    start(view, mulligan=False)
    scene = view.battle_scene
    pa, pb = view.game.state.players
    pa.shikigami[0].level = pb.shikigami[0].level = 1
    pa.shikigami[0].health = pb.shikigami[0].health = 3
    pb.combat_index = 0
    view.refresh()
    settle(view)
    keys = [(0, 0), (1, 0)]
    items = {key: scene.cards[("shiki", *key)] for key in keys}
    assert items[(1, 0)].pos() == combat_position(scene.layout_width, True)

    view.assault(0)
    view.timeline_timer.stop()
    assert [event["v"] for event in scene._visual_events.values()] == ["stat"]
    advance_visual_animations(scene)  # 先播消耗点的牌手快照，再进入出击动画
    assert [event["v"] for event in scene._visual_events.values()] == ["assault"]
    assert not scene._move_animations
    assert not scene._defeat_visuals
    view._render_state()
    assert not any(event.get("v") == "_move" for event in scene._visual_queue)

    defeats = [entry for entry in view.game.state.timeline if entry.get("v") == "defeated"]
    returns = [entry for entry in view.game.state.timeline
               if entry.get("v") == "move" and entry.get("zone") == "ready"]
    assert len(defeats) == len(returns) == 2
    for defeat in defeats:
        assert defeat["r"]["defeated"] is True
        assert defeat["r"]["revive_countdown"] == 3
        returning = next(entry for entry in returns
                         if (entry["p"], entry["s"]) == (defeat["p"], defeat["s"]))
        assert returning["r"] == defeat["r"]
    for player in (pa, pb):
        player.shikigami[0].revive_countdown = 9

    def finish(kind):
        animations = [animation for animation, event in scene._visual_events.items()
                      if event.get("v") == kind]
        assert animations
        advance_visual_animations(scene, animations)

    finish("assault")
    assert [event["v"] for event in scene._visual_events.values()] == ["_move"]
    assert not scene._defeat_visuals
    view._render_state()
    assert not any(event.get("v") == "_move" for event in scene._visual_queue)

    finish("_move")
    assert [event["v"] for event in scene._visual_events.values()] == ["damage"] * 2
    assert not scene._defeat_visuals
    view._render_state()
    assert not any(event.get("v") == "_move" for event in scene._visual_queue)

    finish("damage")
    assert [event["v"] for event in scene._visual_events.values()] == ["stat"] * 2
    assert not scene._defeat_visuals
    assert [(state["_defeated"], state["defeated_countdown"], state["health"])
            for state in visible[-2:]] == [(False, None, 0), (False, None, 0)]
    view._render_state()

    finish("stat")
    assert [event["v"] for event in scene._visual_events.values()] == ["defeated"] * 2
    assert scene._defeat_visuals == set(keys)
    assert all(state["defeated_countdown"] is None for state in visible[-2:])
    view._render_state()

    finish("defeated")
    assert [event["v"] for event in scene._visual_events.values()] == ["_move"] * 2
    assert not scene._defeat_visuals
    for key in keys:
        latest = next(state for state in reversed(visible) if state["_key"] == key)
        assert latest["defeated_countdown"] == 3
    view._render_state()

    finish("_move")
    assert not scene._visual_animations and not scene._visual_queue
    positions = layout_positions(view.game, view.viewer, scene_width=scene.layout_width)
    for key, item in items.items():
        assert item.pos() == positions[("shiki", *key)]
        assert view.game.state.players[key[0]].shikigami[key[1]].defeated
    view._render_state()
    assert not scene._move_animations


def test_revive_zero_render_animation_chain(qapp, view):
    """真实回合队列的倒计时归零到复活始终使用 200ms 小卡过渡帧。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    item = scene.cards[("shiki", 0, 0)]
    expected_size = item.size
    shiki = view.game.current.shikigami[0]
    shiki.defeated = True
    shiki.health = 0
    shiki.revive_countdown = 1
    assert view.end_turn()
    settle(view)
    assert view.end_turn()
    assert view._handoff_pending
    view.confirm_handoff()

    played = []
    while scene._visual_queue or scene._visual_animations:
        for animation in list(scene._visual_animations):
            if animation not in scene._visual_animations:
                continue
            event = scene._visual_events[animation]
            target_event = (event.get("v") in ("countdown", "revive")
                            and (event.get("p"), event.get("s")) == (0, 0))
            if target_event:
                if not played:
                    assert any(queued.get("v") == "revive"
                               for queued in scene._visual_queue)
                played.append(event)
                assert animation.duration() == 200
                assert item.pixmap is not None and not item.pixmap.isNull()
                assert item.size == expected_size
            if animation not in scene._visual_animations:
                continue
            animation.setCurrentTime(animation.duration())
            qapp.processEvents()
            if target_event:
                assert item.pixmap is not None and not item.pixmap.isNull()
                assert item.size == expected_size

    assert [event["v"] for event in played] == ["countdown", "revive"]
    zero, revived = (event["r"] for event in played)
    assert (zero["defeated"], zero["revive_countdown"], zero["revive_pending"]) \
        == (True, 0, True)
    assert (revived["defeated"], revived["revive_countdown"], revived["revive_pending"]) \
        == (False, 0, False)
    settle(view)


def test_parallel_heal_has_following_parallel_refresh_phase(qapp, db, view):
    cid = 10010156
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="heal", amount=2, parallel=True,
               target=F.T(kind="all", pool="friendly_character"))])
    start(view, mulligan=False)
    player = view.game.current
    player.health = 27
    player.shikigami[0].level = player.shikigami[1].level = 1
    player.shikigami[0].health = 2
    player.shikigami[1].health = 3
    card = F.give(view.game, 0, cid)
    view.play_card(card.uid)
    entries = [entry for entry in view.game.state.timeline
               if entry.get("v") in ("heal", "stat")
               and (entry.get("r") or {}).get("reason") != "orb_spend"]
    heals = [entry for entry in entries if entry["v"] == "heal"]
    stats = [entry for entry in entries if entry["v"] == "stat"]
    assert len(heals) == len(stats) == 3
    assert [entry["v"] for entry in entries] == ["heal"] * 3 + ["stat"] * 3
    assert len({entry["g"] for entry in heals}) == 1
    assert len({entry["g"] for entry in stats}) == 1
    assert heals[0]["g"] != stats[0]["g"]


def test_parallel_damage_shield_refresh_is_a_preceding_phase(qapp, db, view):
    cid = 10010157
    db.cards[cid] = F.card(cid, token=True, steps=[
        F.Step(op="damage", amount=2, parallel=True,
               target=F.T(kind="all", pool="enemy_shikigami"))])
    start(view, mulligan=False)
    enemy = view.game.state.players[1]
    enemy.shikigami[0].level = enemy.shikigami[1].level = 1
    enemy.shikigami[0].shield = enemy.shikigami[1].shield = 1
    card = F.give(view.game, 0, cid)
    view.play_card(card.uid)
    entries = [entry for entry in view.game.state.timeline
               if entry.get("v") in ("damage", "stat")
               and (entry.get("r") or {}).get("reason") != "orb_spend"]
    assert [entry["v"] for entry in entries] == ["stat"] * 2 + ["damage"] * 2 + ["stat"] * 2
    for wave in (entries[:2], entries[2:4], entries[4:]):
        assert len({entry["g"] for entry in wave}) == 1 and wave[0]["g"] is not None
    assert len({entries[0]["g"], entries[2]["g"], entries[4]["g"]}) == 3


def test_piercing_overflow_damage_and_stat_waves_play_in_parallel(qapp, view):
    start(view, mulligan=False)
    scene = view.battle_scene
    enemy = view.game.state.players[1]
    enemy.shield = 0
    enemy.shikigami[0].health = 2
    view.game.state.timeline.clear()
    scene.reset_animations()
    scene.game = view.game

    view.game.deal_to_shikigami(
        Ref(player=1, shikigami=0), 5, Ref(player=0, shikigami=0), piercing=True)
    entries = [entry for entry in view.game.state.timeline
               if entry.get("v") in ("damage", "stat")
               and (entry.get("r") or {}).get("reason") != "orb_spend"]
    for entry in entries:
        if entry["v"] == "damage":
            scene.play_visual_event(entry)

    assert [event["v"] for event in scene._visual_events.values()] == ["damage", "damage"]
    assert len({event["g"] for event in scene._visual_events.values()}) == 1
    group = next(iter(scene._visual_events.values()))["g"]
    advance_visual_animations(scene)
    for entry in entries:
        if entry["v"] == "stat" and entry.get("g") == f"{group}:stat":
            scene.play_visual_event(entry)
    assert [event["v"] for event in scene._visual_events.values()] == ["stat", "stat"]
    assert len({event["g"] for event in scene._visual_events.values()}) == 1


def test_zero_damage_visual_has_centered_signed_zero(qapp, view):
    """damage(amount=0) 直接播放为居中的 -0 数字与墨色背景。"""
    start(view, mulligan=False)
    scene = view.battle_scene
    target = scene.cards[("shiki", view.viewer, 0)]
    scene.play_visual_event({"v": "damage", "p": view.viewer, "s": 0, "amount": 0})
    animation = scene._visual_animations[0]
    item = scene._visual_items[animation]
    assert len(item.layers) == 2
    number = item.layers[1][0]
    assert not number.isNull() and number.width() > 0
    for layer, offset in item.layers:
        assert offset == QPointF(-layer.width() / 2, -layer.height() / 2)
    assert item.pos() == target.sceneBoundingRect().center()


def test_runtime_enemy_cardback_covers_backs_hands_and_use_animation(qapp, view):
    from client.gui.ui_assets import (
        DEFAULT_CARDBACK, cardback_pixmap, named_cardbacks,
    )

    remote = next(name for name in named_cardbacks() if name != DEFAULT_CARDBACK)
    start(view, mulligan=False)
    scene = view.battle_scene
    own_before = scene.deck_backs[("deck_back", view.viewer, 0)].pixmap.toImage()
    scene.enemy_cardback = remote
    scene.refresh_cardbacks()
    expected = cardback_pixmap("enemy", name=remote)
    expected_deck = cardback_pixmap("enemy", name=remote).copy(6, 0, 264, 512)
    enemy = 1 - view.viewer
    assert scene.deck_backs[("deck_back", enemy, 0)].pixmap.toImage() == expected_deck.toImage()
    assert scene.deck_backs[("deck_back", view.viewer, 0)].pixmap.toImage() == own_before
    hidden = next(item for key, item in scene.cards.items()
                  if key[0] == "hand" and item.player == enemy and not item.revealed)
    assert hidden.pixmap.cacheKey() == expected.cacheKey()

    card = view.game.state.players[enemy].hand[0]
    scene._hand_animation_cache.clear()
    scene.animate_card_use(card.uid, card.id, enemy)
    animation = scene._card_use_animations[-1]
    assert scene._card_use_items[animation].pixmap.cacheKey() == expected.cacheKey()
    animation.setCurrentTime(animation.duration())
    qapp.processEvents()


def test_assault_any_target_offers_other_characters(qapp, view):
    """任意目标出击的 GUI 与引擎同池：排除自身、含双方牌手，敌方帷幕过滤。"""
    start(view, mulligan=False)
    game = view.game
    for player in game.state.players:
        for shiki in player.shikigami:
            shiki.level = 1
    game.current.shikigami[0].keywords.append("assault_any_target")
    game.state.players[1].shikigami[0].keywords.append("veil")
    assert view.assault(0)
    legal = view.legal_targets
    assert Ref(player=0, shikigami=0) not in legal
    assert Ref(player=0) in legal and Ref(player=1) in legal
    assert Ref(player=0, shikigami=1) in legal
    assert Ref(player=1, shikigami=0) not in legal
    assert Ref(player=1, shikigami=1) in legal
    assert not hasattr(view, "default_target_button")
    assert view.battle_scene.focus_overlay.isVisible()


def test_early_attack_replaces_combat_zone_in_visual_order(qapp, view, monkeypatch):
    """回合开始等早期攻击：先播原战斗区退回，再播攻击者进入战斗区。"""
    from client.gui.battle_scene import combat_position

    start(view, mulligan=False)
    game = view.game
    for player in game.state.players:
        for shiki in player.shikigami:
            shiki.level = 1
    F.move(game, 0, 1)
    view.refresh()
    settle(view)
    attacker = game.current.shikigami[0]
    attacker.countdown = 0
    attacker.countdown_initial = 3
    attacker.countdown_source = attacker.id
    attacker.countdown_block = F.block(F.Step(op="launch_attack", shikigami="self"))
    game._countdown_zero(0, 0)
    calls = []
    original = view.battle_scene._animate_position

    def record(item, target, **kwargs):
        calls.append((item.payload, target))
        return original(item, target, **kwargs)

    monkeypatch.setattr(view.battle_scene, "_animate_position", record)
    view.refresh()
    settle(view)
    moves = [(ref, target) for ref, target in calls if ref.shikigami in (0, 1)]
    assert [ref.shikigami for ref, _target in moves[:2]] == [1, 0]
    assert moves[0][1] != combat_position(view.battle_scene.layout_width, False)
    assert moves[1][1] == combat_position(view.battle_scene.layout_width, False)


def test_deck_invocation_summary_dialog_for_both_players(qapp, view, monkeypatch):
    from client.gui.battle import DeckInvocationDialog

    start(view, mulligan=False)
    for pi, count in ((0, 2), (1, 1)):
        for card in view.game.state.players[pi].deck[:count]:
            card.invocations.append({"name": "梦魇"})
    opened = []
    monkeypatch.setattr(QDialog, "exec", lambda dialog: opened.append(dialog))
    for pi in (0, 1):
        view._scene_read_detail("deck_back", ("deck_back", pi, 0))
        assert view.battle_scene.deck_backs[("deck_back", pi, 0)].acceptedMouseButtons() & Qt.RightButton
    assert len(opened) == 2
    assert all(type(dialog) is DeckInvocationDialog for dialog in opened)
    assert [[label.text() for label in dialog.invocation_labels]
            for dialog in opened] == [["梦魇 × 2"], ["梦魇 × 1"]]

    opened.clear()
    for card in view.game.state.players[0].deck:
        card.invocations.clear()
    view._scene_read_detail("deck_back", ("deck_back", 0, 0))
    assert opened == []
