"""桌面 GUI 卡组构筑测试（QT_QPA_PLATFORM=offscreen）。"""
import os
from types import SimpleNamespace

import pytest
from PIL import Image

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QLabel, QMessageBox, QPushButton

from client.gui import portrait
from client.gui.app import THEMES, MainWindow
from client.gui.builder import DeckBuilderView, DeckCodeDialog, ShikigamiDialog
from db import deckcode, deckstore
from tests import factories
from bwpdiy.render import pipeline as _DIY_PIPELINE

_REFERENCE_BUILD_ART_CLIP_CONTOUR = _DIY_PIPELINE._build_art_clip_contour


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


def test_fast_contour_matches_upstream_on_real_frames(qapp):
    from PIL import Image
    from client.gui import cardart
    from client.gui.portrait import bwpdiy_root

    paths = sorted((bwpdiy_root() / "assets" / "frames").rglob("*.png"))
    assert paths
    step = max(1, len(paths) // 4)
    for path in paths[::step][:4]:
        with Image.open(path) as source:
            frame = source.convert("RGBA")
        expected = _REFERENCE_BUILD_ART_CLIP_CONTOUR(frame, 2)
        actual = cardart._build_art_clip_contour_fast(frame, 2)
        assert actual.size == expected.size
        assert actual.tobytes() == expected.tobytes()


@pytest.fixture
def view(qapp, db, tmp_path):
    widget = DeckBuilderView(db, store_path=tmp_path / "decks.json")
    yield widget
    widget.close()
    widget.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    qapp.processEvents()


def legal_groups(db):
    return deckcode.group_deck(db, factories.TEAM, factories.deck_of(*factories.TEAM))


def test_store_round_trip_and_standard_style(qapp, db, tmp_path, view):
    store = tmp_path / "decks.json"
    deckstore.save_decks(db, [{"name": "主力", "groups": legal_groups(db), "env": None}], store)
    view.reload_decks()
    assert view.decks[0]["standard"] is True
    assert view.deck_frames[0].property("standard") is True
    assert view.export_code(0) == deckcode.encode_deck(legal_groups(db))

    reloaded = DeckBuilderView(db, store_path=store)
    assert reloaded.decks[0]["name"] == "主力"
    assert reloaded.decks[0]["groups"] == [list(group) for group in legal_groups(db)]
    reloaded.close()


def test_editor_menu_controls_align_to_their_labels(qapp, view):
    """编辑菜单左对齐，规则显示为标准/无限，保存按钮位于最右。"""
    view.new_deck()
    view.resize(1200, 800)
    view.show()
    qapp.processEvents()
    top = view.editor_page.layout().itemAt(0).layout()
    labels = {label.text(): label for label in view.editor_page.findChildren(QLabel)}
    assert top.alignment() & Qt.AlignLeft
    for text, combo in (("数据环境", view.env_combo), ("卡组规则", view.rules_combo)):
        label = labels[text]
        assert label.contentsMargins().left() == 12
        assert combo.x() == label.x() + label.width() + top.spacing()
    assert [view.rules_combo.itemText(index)
            for index in range(view.rules_combo.count())] == ["标准", "无限"]
    view.rules_combo.setCurrentIndex(1)
    assert view.rules_hint.text().startswith("无限规则：")
    save_button = next(button for button in view.editor_page.findChildren(QPushButton)
                       if button.text() == "保存")
    assert (save_button.x() + save_button.width()
            == view.editor_page.width() - top.contentsMargins().right())


def test_new_edit_save_rename_delete_flow(qapp, db, view):
    view.new_deck()
    old, new = factories.TEAM[:2]
    view.add_shikigami(old)
    cid = old * 100 + 1
    view.change_card(cid, 1)
    view.replace_shikigami(0, new)
    assert view.team == [new]
    assert view.picks.get(old, {}) == {}
    assert view.picks.get(new, {}) == {}

    view.new_deck()
    view.name_edit.setText("测试卡组")
    sid = factories.TEAM[0]
    reinforce = factories.card(10010221, shikigami=factories.TEAM[1], name="协战",
                               card_type="reinforce", shikigami2=sid)
    db.cards[reinforce.id] = reinforce
    view.add_shikigami(sid)
    view.select_shikigami(sid)
    assert view.page_count == 2
    assert len(view.card_widgets) == 5
    assert view.card_widgets[0].cdef.id == sid
    assert view.card_widgets[0].plus_button is None
    assert view.card_widgets[0].count_label.text().strip() == ""
    assert [w.cdef.id for w in view.card_widgets[1:]] == list(range(sid * 100 + 1, sid * 100 + 5))
    view.next_card_page()
    assert len(view.card_widgets) == 5
    assert view.card_widgets[-1].cdef.id == reinforce.id
    view.next_card_page()
    assert view.page_index == 1
    view.previous_card_page()
    assert view.page_index == 0

    for sid in factories.TEAM[1:]:
        view.add_shikigami(sid)
    for sid in factories.TEAM:
        view.select_shikigami(sid)
        for cid in factories.deck_of(sid):
            view.change_card(cid, 1)
    assert view.save_editor() is True
    assert len(view.decks) == 1
    assert view.decks[0]["standard"] is True
    assert view.store_path.exists()

    view.edit_deck(0)
    first = factories.TEAM[0] * 100 + 1
    view.change_card(first, -1)
    assert view.save_editor() is True
    assert view.decks[0]["standard"] is False
    assert view.deck_frames[0].property("standard") is False

    view.rename_deck(0, "新名称")
    assert view.decks[0]["name"] == "新名称"
    assert deckstore.load_decks(db, view.store_path)[0]["name"] == "新名称"
    view.delete_deck(0, confirmed=True)
    assert view.decks == []
    assert deckstore.load_decks(db, view.store_path) == []


def test_editor_preloads_shikigami_cards_for_page_turns(qapp, view):
    view.new_deck()
    view.add_shikigami(factories.TEAM[0])
    first_page = list(view.card_widgets)
    assert len(first_page) == 5
    view.next_card_page()
    assert len(view.card_widgets) == 4
    assert all(widget not in first_page for widget in view.card_widgets)
    view.previous_card_page()
    assert view.card_widgets == first_page


def test_replaced_editor_cards_hide_before_deferred_deletion(qapp, view):
    view.new_deck()
    view.add_shikigami(factories.TEAM[0])
    previous = list(view._all_card_widgets)
    view.select_shikigami(factories.TEAM[1])
    assert previous
    assert all(widget.isHidden() for widget in previous)


def test_deck_code_import_export(qapp, db, view):
    code = deckcode.encode_deck(legal_groups(db))
    view.import_code(code, name="导入")
    assert view.decks[0]["name"] == "导入"
    assert view.export_code(0) == code
    with pytest.raises(ValueError):
        view.import_code("不是卡组码")
    assert len(view.decks) == 1


def test_deck_frame_full_actions_and_portraits(qapp, db, tmp_path, view):
    long_name = "一个很长的卡组名称" * 8
    deckstore.save_decks(db, [{"name": long_name, "groups": legal_groups(db), "env": None}],
                         tmp_path / "decks.json")
    view.resize(1200, 800)
    view.show()
    view.reload_decks()
    qapp.processEvents()
    frame = view.deck_frames[0]
    assert frame.maximumWidth() <= 300
    deck_name = frame.findChild(QLabel, "cardName")
    two_lines = deck_name.fontMetrics().lineSpacing() * 2
    required_height = deck_name.heightForWidth(deck_name.width())
    assert deck_name.minimumHeight() == two_lines
    assert required_height > two_lines
    assert deck_name.height() == two_lines
    assert deck_name.alignment() & Qt.AlignTop
    assert [label.text() for label in frame.findChildren(QLabel, "deckShikiName")] == [
        db.shikigami[sid].name for sid in factories.TEAM]
    portraits = frame.findChildren(QLabel, "shikiPortrait")
    assert len(portraits) == 4
    assert all(label.width() == label.height() == 96 for label in portraits)
    assert all(not label.pixmap().isNull() for label in portraits)
    texts = [button.text() for button in frame.findChildren(QPushButton)]
    assert all(text in texts for text in ("编辑", "查看卡组码", "重命名", "删除"))


def test_deck_short_name_reserves_second_line(qapp, db, tmp_path, view):
    deckstore.save_decks(db, [{"name": "短名", "groups": legal_groups(db), "env": None}],
                         tmp_path / "decks.json")
    view.resize(1200, 800)
    view.show()
    view.reload_decks()
    qapp.processEvents()
    deck_name = view.deck_frames[0].findChild(QLabel, "cardName")
    two_lines = deck_name.fontMetrics().lineSpacing() * 2
    assert deck_name.height() == two_lines
    assert deck_name.alignment() & Qt.AlignTop


def test_editor_remove_and_replace_buttons(qapp, view):
    view.new_deck()
    first, second = factories.TEAM[:2]
    view.add_shikigami(first)
    row = view.shiki_list.itemWidget(view.shiki_list.item(0))
    buttons = [child for child in row.children() if hasattr(child, "clicked")]
    buttons = [child for child in row.children() if hasattr(child, "clicked")]
    assert len(buttons) == 2
    replace_button, remove_button = buttons
    assert replace_button.text() == "更换" and remove_button.text() == "移除"
    assert replace_button.width() >= 48 and remove_button.width() >= 48
    view.replace_shikigami(0, second)
    view.remove_shikigami(0)
    assert view.team == []
    assert view.selected_sid is None


def test_editor_remove_buttons_use_their_own_shikigami_index(qapp, view):
    view.new_deck()
    for sid in factories.TEAM[:3]:
        view.add_shikigami(sid)

    def remove_at(index):
        row = view.shiki_list.itemWidget(view.shiki_list.item(index))
        buttons = [child for child in row.children() if hasattr(child, "clicked")]
        remove = next(button for button in buttons if button.text() == "移除")
        remove.click()
        qapp.processEvents()

    remove_at(1)
    assert view.team == [factories.TEAM[0], factories.TEAM[2]]
    remove_at(0)
    assert view.team == [factories.TEAM[2]]


def test_environment_options_are_unique(qapp, view):
    view.new_deck()
    texts = [view.env_combo.itemText(i) for i in range(view.env_combo.count())]
    dates = [view.env_combo.itemData(i) for i in range(view.env_combo.count())]
    assert len(texts) == len(set(texts))
    assert len(dates) == len(set(dates))


def test_deck_rules_are_independent_of_data_environment(qapp, view):
    assert view.rules_combo.currentData() == "standard"
    view.rules_combo.setCurrentIndex(view.rules_combo.findData("free"))
    view.new_deck()
    view.add_shikigami(100101)
    assert view.current_rules() is None
    assert view.standard_label.text().startswith("✓")


def test_editor_standard_rules_follow_data_environment(qapp, view):
    view.new_deck()
    view._set_env(20210329)
    assert view.current_rules().max_factions is None
    view._change_rules()
    assert "派系" not in view.rules_hint.text()
    view._set_env(20210330)
    assert view.current_rules().max_factions == 2
    view._change_rules()
    assert "派系至多 2 个" in view.rules_hint.text()


def test_invalid_environment_restores_last_valid_value(qapp, view, monkeypatch):
    warnings = []
    monkeypatch.setattr("client.gui.builder.show_warning",
                        lambda _parent, title, text: warnings.append((title, text)))
    view.new_deck()
    view._set_env(20260720)
    view.env_combo.setEditText("not-a-date")
    view.change_environment()
    assert view.current_env() == 20260720
    assert "20260720" in view.env_combo.currentText()
    assert warnings
    assert view.add_shikigami(factories.TEAM[0])


def test_editor_detail_uses_current_environment_database(qapp, view, monkeypatch):
    seen = {}

    class Detail:
        def __init__(self, _cdef, db, _parent):
            seen["db"] = db

        def exec(self):
            return 0

    monkeypatch.setattr("client.gui.builder.CardDetailDialog", Detail)
    view.new_deck()
    view._set_env(20260720)
    view.add_shikigami(factories.TEAM[0])
    view.show_card_detail(view._current_cards()[0])
    assert seen["db"] is not view.db
    assert seen["db"].shikigami[factories.TEAM[0]].version == 20260720


def test_card_detail_switches_version_in_place(qapp, gdb):
    """多版本卡在详情底部左侧切换快照；单版本卡不占位。"""
    from client.gui.widgets import CardDetailDialog
    from PySide6.QtWidgets import QDialogButtonBox

    db = gdb.at_date(20210422)
    dialog = CardDetailDialog(db.cards[10060405], db)
    dialog.show()
    qapp.processEvents()
    assert dialog.isVisible()
    assert dialog.version_combo is not None
    assert dialog.card_widget.cdef.version == 20210422
    original = dialog.card_widget
    dialog.version_combo.setCurrentIndex(0)
    qapp.processEvents()
    assert dialog.card_widget is not original
    assert original.isHidden()
    assert dialog.card_widget.cdef.version == 20210330
    assert dialog.isVisible()
    assert dialog.version_combo.parentWidget() is dialog
    buttons = dialog.findChild(QDialogButtonBox)
    assert buttons is not None and dialog.version_combo.x() < buttons.x()
    dialog.close()

    single = CardDetailDialog(gdb.cards[10010101], gdb)
    assert single.version_combo is None
    single.close()


def test_shikigami_dialog_filters_stack_with_descriptions(qapp, gdb):
    """构筑选择器与式神录共用包/派系/全名/描述（可正则）叠加筛选。"""
    from client.gui.builder import ShikigamiDialog

    dialog = ShikigamiDialog(gdb)
    dialog.pack_combo.setCurrentIndex(dialog.pack_combo.findData("006"))
    dialog.faction_combo.setCurrentText("苍叶")
    dialog.search_edit.setText("九命猫")
    dialog.description_edit.setText("将她任何区域的专属牌移出游戏")
    assert dialog.tree.topLevelItemCount() == 1
    assert dialog.tree.topLevelItem(0).childCount() == 1
    assert dialog.tree.topLevelItem(0).child(0).data(0, Qt.UserRole) == 100602

    dialog.regex_checkbox.setChecked(True)
    dialog.description_edit.setText("不能被效果移除.*五个或以上")
    assert dialog.tree.topLevelItemCount() == 1
    dialog.description_edit.setText("[")
    assert dialog.tree.topLevelItemCount() == 1  # 无效正则保留当前结果
    assert "正则无效" in dialog.description_edit.toolTip()
    dialog.description_edit.setText("不存在的描述文本")
    assert dialog.tree.topLevelItemCount() == 0
    dialog.close()


def test_shikigami_selection_matches_codex_theme(qapp, view):
    view.apply_theme("light", THEMES["light"])
    style = view.styleSheet()
    assert "QListWidget::item:selected" in style
    assert "#cfe5f7" in style
    assert "#17344d" in style
    assert "border: none;" in style
    assert "outline: none;" in style
    view.apply_theme("dark", THEMES["dark"])
    assert "#294c68" in view.styleSheet()


def test_cancel_add_restores_shikigami_selection(qapp, view, monkeypatch):
    view.new_deck()
    view.add_shikigami(factories.TEAM[0])
    monkeypatch.setattr("client.gui.builder.ShikigamiDialog.exec", lambda _self: 0)
    view.shiki_list.setCurrentRow(len(view.team))
    assert view.shiki_list.currentRow() == 0
    assert view.selected_sid == factories.TEAM[0]


def test_editor_loading_feedback_runs_during_card_render(qapp, db, view, monkeypatch):
    view.import_code(deckcode.encode_deck(legal_groups(db)))
    assert hasattr(view, "loading_label")
    events = []
    original_start = view._start_loading
    original_tick = view._loading_tick
    original_finish = view._finish_loading
    monkeypatch.setattr(view, "_start_loading",
                        lambda *args: events.append("start") or original_start(*args))
    monkeypatch.setattr(view, "_loading_tick", lambda: events.append("tick") or original_tick())
    monkeypatch.setattr(view, "_finish_loading", lambda: events.append("finish") or original_finish())
    view.edit_deck(0)
    assert events[0] == "start" and events[-1] == "finish"
    assert events.count("tick") >= 5
    assert view.loading_label.isHidden()


def test_open_deck_goes_straight_to_editor(qapp, db, view, monkeypatch):
    view.import_code(deckcode.encode_deck(legal_groups(db)))

    def unexpected_exec(_dialog):
        raise AssertionError("编辑前不应再弹卡组码")

    monkeypatch.setattr("client.gui.builder.DeckCodeDialog.exec", unexpected_exec)
    view.open_deck(0)
    assert view.stack.currentWidget() is view.editor_page


def test_shikigami_picker_name_column_is_wide(qapp, db):
    picker = ShikigamiDialog(db)
    assert picker.tree.headerItem().text(0) == "式神名"
    assert picker.tree.columnWidth(0) >= 300
    assert picker.tree.indentation() <= 12
    picker.close()


def test_shikigami_picker_lists_builtin_diy_pack(qapp):
    from diy.runtime import BUILTIN_CONTENT_ROOT, load_database

    db = load_database(content_roots=[BUILTIN_CONTENT_ROOT],
                       include_builtin=False, include_downloaded=False)
    picker = ShikigamiDialog(db)
    groups = {picker.tree.topLevelItem(i).text(0): picker.tree.topLevelItem(i)
              for i in range(picker.tree.topLevelItemCount())}
    assert "方舟百闻" in groups
    assert groups["方舟百闻"].child(0).data(0, Qt.UserRole) == 110101
    picker.close()


def test_editor_card_has_no_outer_frame_and_aligned_stepper(qapp, view):
    view.apply_theme("light", THEMES["light"])
    view.new_deck()
    view.add_shikigami(factories.TEAM[0])
    view.resize(1400, 800)
    view.show()
    qapp.processEvents()
    base, widget = view.card_widgets[:2]
    assert "QFrame#card { background: transparent; border: none; }" in view.styleSheet()
    footer = widget.layout().itemAt(widget.layout().count() - 1).layout()
    assert footer.itemAt(1).widget() is widget.minus_button
    assert footer.itemAt(3).widget() is widget.count_label
    assert footer.itemAt(5).widget() is widget.plus_button
    assert widget.count_label.alignment() & Qt.AlignHCenter
    assert base.art_label.height() == widget.art_label.height()


def test_editor_five_cards_fit_1200px_window_with_aligned_counts(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.resize(1200, 800)
    win.go("builder")
    page = win.pages["builder"]
    page.new_deck()
    page.add_shikigami(factories.TEAM[0])
    win.show()
    qapp.processEvents()
    assert win.width() == 1200
    assert len(page.card_widgets) == 5
    assert page.shiki_list.width() <= 240
    area = page.card_area
    assert all(widget.x() >= 0 and widget.x() + widget.width() <= area.width()
               for widget in page.card_widgets)
    assert all(widget.minimumWidth() == 0 for widget in page.card_widgets)
    widths = [widget.width() for widget in page.card_widgets]
    assert max(widths) - min(widths) <= 1
    margins = area.layout().contentsMargins()
    assert page.card_widgets[0].x() == margins.left()
    assert page.card_widgets[-1].x() + page.card_widgets[-1].width() == (
        area.width() - margins.right())
    for widget in page.card_widgets:
        pixmap = widget.art_label.pixmap()
        assert not pixmap.isNull()
        assert pixmap.width() <= widget.art_label.width() + 1
        assert pixmap.height() <= widget.art_label.height() + 1
    margins = win.centralWidget().layout().contentsMargins()
    assert (margins.left(), margins.top(), margins.right(), margins.bottom()) == (12, 12, 12, 12)
    row = page.shiki_list.itemWidget(page.shiki_list.item(0))
    assert row is not None
    count = row.findChildren(QLabel)[-1]
    assert count.text().endswith("/8") and count.alignment() & Qt.AlignRight
    page.dirty = False
    win.close()


def test_editor_card_batch_checks_art_resources_once(qapp, view, monkeypatch):
    from client.gui import cardart

    original_digest = cardart._renderer_resource_digest
    original_fingerprint = cardart._card_config_fingerprint
    digest_calls = []
    fingerprint_calls = []

    def counted_digest(*args):
        import traceback
        # 只统计大卡批量合成；上一场对局延迟结束的小卡刷新不属于本用例。
        if any(frame.name == "_card_renderer_resources"
               for frame in traceback.extract_stack()):
            digest_calls.append(args)
        return original_digest(*args)

    def counted_fingerprint(*args):
        fingerprint_calls.append(args)
        return original_fingerprint(*args)

    monkeypatch.setattr(cardart, "_renderer_resource_digest", counted_digest)
    monkeypatch.setattr(cardart, "_card_config_fingerprint", counted_fingerprint)
    view.new_deck()
    view.add_shikigami(factories.TEAM[0])
    assert len(view.card_widgets) == 5
    assert len(digest_calls) == 1
    assert len(fingerprint_calls) == 1


def test_deck_list_five_per_page_and_leave_preserves_page(qapp, db, view):
    entries = [{"name": f"卡组{index}", "groups": legal_groups(db), "env": None}
               for index in range(6)]
    deckstore.save_decks(db, entries, view.store_path)
    view.reload_decks()
    assert len(view.deck_frames) == 5
    view.turn_deck_page(1)
    assert len(view.deck_frames) == 1
    assert view.leave_to_menu() is True
    assert view.deck_page_index == 1
    assert len(view.deck_frames) == 1


def test_deck_list_shares_portrait_config_fingerprint_per_render(qapp, db, view, monkeypatch):
    """翻页与离开编辑器时，整页头像共享一次配置指纹，不逐头重读整库。"""
    entries = [{"name": f"卡组{index}", "groups": legal_groups(db), "env": None}
               for index in range(6)]
    deckstore.save_decks(db, entries, view.store_path)
    view.reload_decks()
    calls = 0
    original = portrait._config_fingerprint

    def counted(root):
        nonlocal calls
        calls += 1
        return original(root)

    monkeypatch.setattr(portrait, "_config_fingerprint", counted)
    view._render_decks()
    assert calls == 1
    view.turn_deck_page(1)
    assert calls == 2
    assert view.leave_to_menu() is True
    assert calls == 3


def test_builder_leave_discard_and_reenter_returns_list(qapp, db, tmp_path, monkeypatch):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.go("builder")
    page = win.pages["builder"]
    page.new_deck()
    page.add_shikigami(factories.TEAM[0])
    monkeypatch.setattr(QMessageBox, "exec", lambda _box: QMessageBox.Cancel)
    win.back()
    assert page.stack.currentWidget() is page.editor_page
    monkeypatch.setattr(QMessageBox, "exec", lambda _box: QMessageBox.Discard)
    win.back()
    assert win.stack.currentIndex() == 0
    win.go("builder")
    assert page.stack.currentWidget() is page.list_page
    win.close()


def test_builder_close_event_also_protects_unsaved_changes(qapp, db, tmp_path, monkeypatch):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.go("builder")
    page = win.pages["builder"]
    page.new_deck()
    page.add_shikigami(factories.TEAM[0])
    win.show()
    monkeypatch.setattr(QMessageBox, "exec", lambda _box: QMessageBox.Cancel)
    win.close()
    assert win.isVisible()
    monkeypatch.setattr(QMessageBox, "exec", lambda _box: QMessageBox.Discard)
    win.close()
    assert not win.isVisible()


def test_dialog_standard_buttons_are_chinese_and_compact(qapp, db, view):
    from PySide6.QtWidgets import QStyle, QStyleOptionButton
    from client.gui.app import qss
    from client.gui.widgets import polish_dialog_buttons

    def assert_text_fits(button):
        option = QStyleOptionButton()
        button.initStyleOption(option)
        contents = button.style().subElementRect(QStyle.SE_PushButtonContents, option, button)
        assert contents.width() >= button.fontMetrics().horizontalAdvance(button.text())
        assert contents.height() > 0

    view.setStyleSheet(qss("light"))
    dialog = DeckCodeDialog(editable=True, parent=view)
    box = dialog.findChild(QDialogButtonBox)
    assert box.button(QDialogButtonBox.Ok).text() == "确定"
    assert box.button(QDialogButtonBox.Cancel).text() == "取消"
    assert all(button.objectName() == "dialogButton" for button in box.buttons())
    for standard in (QDialogButtonBox.Ok, QDialogButtonBox.Cancel):
        assert box.button(standard).size().width() == 76
        assert box.button(standard).size().height() == 30
    dialog.show()
    qapp.processEvents()
    for button in box.buttons():
        assert_text_fits(button)
    dialog.close()

    message = QMessageBox(view)
    message.setStandardButtons(QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
    polish_dialog_buttons(message)
    message.show()
    qapp.processEvents()
    for button in message.buttons():
        assert button.size().width() == 76 and button.size().height() == 30
        assert_text_fits(button)
    message.close()
    picker = ShikigamiDialog(db, parent=view)
    picker_box = picker.findChild(QDialogButtonBox)
    assert picker_box.button(QDialogButtonBox.Ok).text() == "确定"
    assert picker_box.button(QDialogButtonBox.Cancel).text() == "取消"
    picker.close()


def test_rename_dialog_buttons_are_chinese(qapp, db, view, monkeypatch):
    view.import_code(deckcode.encode_deck(legal_groups(db)))
    seen = {}

    def fake_exec(dialog):
        box = dialog.findChild(QDialogButtonBox)
        seen["buttons"] = None if box is None else [button.text() for button in box.buttons()]
        return 0

    monkeypatch.setattr("client.gui.builder.QInputDialog.exec", fake_exec)
    view.ask_rename(0)
    assert seen["buttons"] == ["确定", "取消"]


def _external_library(root, yaml_text: str):
    shiki_dir = root / "library" / "项目" / "shikigami"
    images_dir = root / "library" / "项目" / "images"
    shiki_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)
    (shiki_dir / "test.yaml").write_text(yaml_text, encoding="utf-8")
    image_path = images_dir / "art.png"
    Image.new("RGBA", (2, 2), "#336699").save(image_path)
    return image_path


def test_entity_pixmap_uses_shikigami_art_config(qapp, tmp_path):
    from client.gui import cardart

    _external_library(
        tmp_path,
        "id: 100101\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n",
    )
    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=0, eff_power=3,
                            combat_power=0, health=4, shield=0, ext={})
    first = cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "library")
    empty = cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "empty")
    assert first is not None and empty is not None
    assert first.toImage() != empty.toImage()


def test_unyielding_entity_overlay_changes_art_and_cache_identity(qapp, tmp_path):
    from client.gui import cardart

    _external_library(
        tmp_path,
        "id: 100101\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n",
    )
    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    values = dict(id=100101, awakened=None, level=0, eff_power=3,
                  combat_power=0, health=4, shield=0, ext={})
    base = cardart.entity_pixmap(
        SimpleNamespace(**values), database, library_dir=tmp_path / "library")
    for field in ("keywords", "one_shot_keywords", "perm_keywords"):
        current = SimpleNamespace(**values, **{field: ["unyielding"]})
        changed = cardart.entity_pixmap(
            current, database, library_dir=tmp_path / "library")
        assert changed.toImage() != base.toImage()


def test_shikigami_pixmap_runtime_faction_changes_rendered_badge(qapp, tmp_path):
    """大卡派系标实际消费 card.faction；运行时改派系必须改变最终图像。"""
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4, faction="红莲")
    database = factories.db_of([definition], [])
    values = dict(id=100101, awakened=None, level=1, eff_power=3,
                  perm_power=0, perm_health=0, health=4)
    red = cardart.shikigami_pixmap(
        SimpleNamespace(**values, faction="红莲"), database,
        library_dir=tmp_path / "empty")
    blue = cardart.shikigami_pixmap(
        SimpleNamespace(**values, faction="青岚"), database,
        library_dir=tmp_path / "empty")
    assert red is not None and blue is not None
    assert red.toImage() != blue.toImage()


def test_shikigami_card_art_uses_shikigami_config(qapp, tmp_path):
    from client.gui import cardart

    _external_library(
        tmp_path,
        "id: 100101\nname: 式神100101\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n",
    )
    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    first = cardart.card_pixmap(definition, database, library_dir=tmp_path / "library")
    empty = cardart.card_pixmap(definition, database, library_dir=tmp_path / "empty")
    assert first is not None and empty is not None
    assert first.toImage() != empty.toImage()


def test_entity_art_scales_up_to_cover_window(qapp, tmp_path):
    from client.gui import cardart

    _external_library(
        tmp_path,
        "id: 100101\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n      scale: 0.5\n      offset_y: -20\n",
    )
    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=0, eff_power=3,
                            combat_power=0, health=4, shield=0, ext={})
    pixmap = cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "library")
    assert pixmap is not None
    image = pixmap.toImage()
    for point in ((48, 20), (48, 110)):
        assert image.pixelColor(*point).green() > 70


def test_entity_power_zero_does_not_subtract_combat_power(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=0, eff_power=0,
                            combat_power=3, health=4, shield=0, ext={"power_zero": True})
    seen = {}
    monkeypatch.setattr(cardart, "_cached_entity_pixmap",
                        lambda _key, _payload, state, _layout, _root:
                        seen.update(json.loads(state)))
    cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "empty")
    assert seen["level"] == 0
    assert seen["power"] == 0
    assert seen["combat_power"] == 3


def test_card_runtime_stat_colors_follow_original_values(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart
    from tests import factories

    definition = factories.card(
        10010151, card_type="form", form_power=2, form_health=5)
    database = factories.db_of([factories.shiki(100101)], [definition])
    seen = {}
    monkeypatch.setattr(
        cardart, "_cached_runtime_card_pixmap",
        lambda _key, payload, _layout, _root, *_args:
        seen.update(json.loads(payload)))
    for key, original in (("power", 2), ("health", 5)):
        # 原值不变的静态复用由 test_cardart_unchanged_display_stats_use_static_cache 覆盖。
        for delta, expected in ((-1, "red"), (1, "green")):
            cardart.card_pixmap(definition, database,
                                library_dir=tmp_path / "empty",
                                display={key: original + delta})
            assert seen[f"{key}_color"] == expected


def test_entity_stat_colors_follow_base_permanent_reference(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    form = factories.card(10010151, card_type="form", form_power=2, form_health=6)
    database = factories.db_of([definition], [])
    seen = {}
    monkeypatch.setattr(cardart, "_cached_entity_pixmap",
                        lambda _key, _payload, state, _layout, _root:
                        seen.update(json.loads(state)))

    def render(**values):
        form = values.pop("form", None)
        defaults = dict(id=100101, awakened=None, level=1, defeated=False,
                        perm_power=0, perm_health=0, eff_power=3, combat_power=0,
                        health=4, max_health=4, shield=2, ext={})
        defaults.update(values)
        cardart.entity_pixmap(SimpleNamespace(**defaults), database, form=form,
                              library_dir=tmp_path / "empty")
        return dict(seen)

    for eff_power, expected in ((2, "red"), (3, None), (4, "green")):
        state = render(eff_power=eff_power)
        assert state["power_color"] == expected
        assert state["combat_power_color"] is None
        assert state["shield_color"] is None
    for health, max_health, perm_health, expected in (
            (3, 4, 0, "red"), (4, 4, 0, None),
            (5, 5, 0, "green"), (5, 5, 1, None), (3, 3, 0, None)):
        state = render(health=health, max_health=max_health, perm_health=perm_health)
        assert state["health_color"] == expected
    state = render(defeated=True, perm_power=1, perm_health=2,
                   eff_power=9, health=0, max_health=0)
    assert state["power_color"] is None
    assert state["health_color"] is None

    database.cards[form.id] = form
    for eff_power, expected in ((2, "red"), (3, None), (4, "green")):
        state = render(form=form, perm_power=1, perm_health=2,
                       eff_power=eff_power, health=8, max_health=8)
        assert state["power_color"] == expected
    for max_health, expected in ((7, None), (8, None), (9, "green")):
        state = render(form=form, perm_power=1, perm_health=2,
                       health=max_health, max_health=max_health)
        assert state["health_color"] == expected
    state = render(form=form, perm_power=1, perm_health=2, health=7, max_health=8)
    assert state["health_color"] == "red"


def test_entity_counters_follow_charge_countdown_and_defeat(qapp, tmp_path, monkeypatch):
    """小卡状态组件：仅充能者显示能量（含 0），仅非气绝倒计时者显示普通倒计时；
    两者可共存，气绝保留能量并传入复活倒计时，无复活倒计时按永久气绝绘制。"""
    import json
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    seen = {}
    monkeypatch.setattr(cardart, "_cached_entity_pixmap",
                        lambda _key, _payload, state, _layout, _root:
                        seen.update(json.loads(state)))

    def render(**values):
        snapshot = values.pop("snapshot", None)
        defaults = dict(id=100101, awakened=None, level=1, defeated=False,
                        perm_power=0, perm_health=0, eff_power=3, combat_power=0,
                        health=4, max_health=4, shield=0, ext={}, energy=0,
                        countdown=None, revive_countdown=0,
                        keywords=[], one_shot_keywords=[], perm_keywords=[])
        defaults.update(values)
        seen.clear()
        cardart.entity_pixmap(SimpleNamespace(**defaults), database,
                              library_dir=tmp_path / "empty", snapshot=snapshot)
        return dict(seen)

    def snapshot(**values):
        result = dict(power=3, health=0, max_health=4, combat_power=0, shield=0,
                      defeated=True, countdown=None, revive_countdown=0,
                      revive_pending=False)
        result.update(values)
        return result

    state = render()
    assert state["energy"] is None and state["countdown"] is None
    assert state["defeated_countdown"] is None
    assert render(perm_keywords=["charge"])["energy"] == 0
    state = render(energy=3)
    assert state["energy"] is None and state["countdown"] is None
    state = render(countdown=2)
    assert state["energy"] is None and state["countdown"] == 2
    state = render(energy=3, countdown=2, perm_keywords=["charge"])
    assert state["energy"] == 3 and state["countdown"] == 2
    state = render(energy=3, countdown=2, defeated=True, revive_countdown=2,
                   perm_keywords=["charge"])
    assert state["energy"] == 3 and state["countdown"] is None
    assert state["defeated_countdown"] == 2
    assert render(defeated=True, revive_countdown=3, perm_keywords=["no_revive"])[
        "defeated_countdown"] == "infinity"
    assert render(defeated=True)["defeated_countdown"] == "infinity"
    assert render(defeated=True, snapshot=snapshot())["defeated_countdown"] == "infinity"
    assert render(defeated=True, snapshot=snapshot(revive_pending=True))[
        "defeated_countdown"] == 0
    assert render(countdown=9, snapshot=snapshot(defeated=False, countdown=2))[
        "countdown"] == 2
    assert render(countdown=9, snapshot=snapshot(defeated=False, countdown=None))[
        "countdown"] is None


def test_countdown_and_revive_visuals_refresh_snapshot(qapp, db, monkeypatch):
    """三类倒计时/复活事件与 stat 一样以 200ms 快照刷新小卡。"""
    from client.gui.battle_scene import BattleScene

    game = factories.mk_game(db)
    captured = []
    monkeypatch.setattr(
        "client.gui.battle_scene.entity_pixmap",
        lambda *_args, snapshot=None, **_kwargs: captured.append(snapshot))
    scene = BattleScene(db)
    scene.sync_state(game, 0, {}, True)
    captured.clear()
    for kind in ("countdown", "countdown_proc", "revive"):
        snapshot = {"defeated": kind != "revive", "countdown": 0,
                    "revive_countdown": 0, "revive_pending": kind == "countdown"}
        scene.play_visual_event({"k": "v", "v": kind, "p": 0, "s": 0, "r": snapshot})
        assert [event["v"] for event in scene._visual_events.values()] == [kind]
        animation = scene._visual_animations[0]
        assert animation.duration() == 200
        assert captured[-1] == snapshot
        animation.setCurrentTime(animation.duration())
        qapp.processEvents()
        assert not scene._visual_animations


def test_defeated_entity_uses_base_permanent_stats_and_grayscale_art(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(
        id=100101, awakened=None, level=0, defeated=True, perm_power=2, perm_health=3,
        eff_power=9, combat_power=4, health=0, shield=0, ext={})
    seen = {}
    monkeypatch.setattr(
        cardart, "_cached_entity_pixmap",
        lambda _key, payload, state, _layout, _root: seen.update(
            payload=json.loads(payload), state=json.loads(state)))
    cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "empty")
    assert seen["state"]["power"] == 5
    assert seen["state"]["health"] == 7
    assert seen["state"]["combat_power"] == 0
    assert seen["payload"]["_defeated"] is True
    artwork = Image.new("RGBA", (2, 2), (180, 40, 20, 127))
    gray = cardart._grayscale_artwork(artwork)
    red, green, blue, alpha = gray.getpixel((0, 0))
    assert red == green == blue and alpha == 127
    assert red > 40


def test_entity_pixmap_renders_combat_power_and_shield(qapp, tmp_path):
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    base = SimpleNamespace(id=100101, awakened=None, level=1, eff_power=3,
                           combat_power=0, health=4, shield=0, ext={})
    buffed = SimpleNamespace(id=100101, awakened=None, level=1, eff_power=6,
                             combat_power=3, health=4, shield=2, ext={})
    normal = cardart.entity_pixmap(base, database, library_dir=tmp_path / "empty")
    combat = cardart.entity_pixmap(buffed, database, library_dir=tmp_path / "empty")
    assert normal is not None and combat is not None
    assert normal.toImage() != combat.toImage()


@pytest.mark.parametrize(("field", "value"), (("health", -2), ("power", -1)))
def test_entity_negative_health_render(qapp, tmp_path, field, value):
    """动画快照的负数值只钳制显示，不回写事件快照。"""
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=1, eff_power=3,
                            combat_power=0, health=0, shield=0, ext={})
    snapshot = dict(power=3, health=0, max_health=4, combat_power=0, shield=0,
                    defeated=True, countdown=None, revive_countdown=3,
                    revive_pending=False)
    snapshot[field] = value
    original = dict(snapshot)
    pixmap = cardart.entity_pixmap(
        shiki, database, library_dir=tmp_path / "empty", snapshot=snapshot)
    assert pixmap is not None and not pixmap.isNull()
    assert snapshot == original


def test_entity_negative_power_render_clamped_to_zero(qapp, tmp_path, monkeypatch):
    """式神小卡的负力量只钳制渲染值，不回写运行时状态。"""
    import json
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=1, eff_power=-2,
                            combat_power=0, health=4, shield=0, ext={})
    seen = {}
    monkeypatch.setattr(
        cardart, "_cached_entity_pixmap",
        lambda _key, payload, state, _layout, _root: seen.update(
            payload=json.loads(payload), state=json.loads(state)))
    cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "empty")
    assert seen["state"]["power"] == 0
    assert shiki.eff_power == -2


def test_entity_revive_zero_render(qapp, tmp_path):
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=1, eff_power=3,
                            combat_power=0, health=0, shield=0, ext={})
    zero = cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "empty", snapshot={
        "power": 3, "health": 0, "max_health": 4, "combat_power": 0, "shield": 0,
        "defeated": True, "countdown": None, "revive_countdown": 0,
        "revive_pending": True,
    })
    assert zero is not None and not zero.isNull()


def test_shikigami_evolve_circle_render(qapp, tmp_path, monkeypatch):
    from pathlib import Path
    from client.gui import cardart
    from bwpdiy.render.assets import AssetLibrary

    circle = Path(__file__).resolve().parents[1] / "assets" / "levels" / "evolve_circle.png"
    assert circle.is_file()
    calls = []
    original_star = AssetLibrary.level_star
    original_circle = AssetLibrary.level_evolve_circle

    def level_star(self):
        calls.append("star")
        return original_star(self)

    def level_evolve_circle(self):
        calls.append("circle")
        return original_circle(self)

    monkeypatch.setattr(AssetLibrary, "level_star", level_star)
    monkeypatch.setattr(AssetLibrary, "level_evolve_circle", level_evolve_circle)
    definition = factories.shiki(100101, power=3, health=4)
    awaken = factories.card(10010107, subtype="awaken")
    database = factories.db_of([definition], [awaken])
    shiki = SimpleNamespace(id=100101, awakened=awaken.id, level=2, faction="苍叶",
                            perm_power=0, perm_health=0, eff_power=3, health=4)
    cardart.clear_cardart_caches()
    try:
        pixmap = cardart.shikigami_pixmap(
            shiki, database, seat=1, library_dir=tmp_path / "empty",
            cache_dir=tmp_path / "cache")
        assert pixmap is not None and not pixmap.isNull()
        assert "star" in calls and "circle" in calls
    finally:
        cardart.clear_cardart_caches()


def test_portrait_library_success_uses_renderer(qapp, tmp_path, monkeypatch):
    image_path = _external_library(
        tmp_path,
        "id: 987654\nname: 测试\nfaction_style: 3\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n"
        "portrait:\n  offset_x: 3\n  scale: 2\n  rotate: 0\n",
    )
    seen = {}

    class Library:
        def artwork(self, path, rotate=0):
            return (2, 2), Image.new("RGBA", (2, 2), "#336699")

    def render(_lib, _elem, art, faction, scale, faction_style, width=None, height=None):
        seen.update(art=art, faction=faction, scale=scale, faction_style=faction_style)
        return Image.new("RGBA", (4, 4), "#336699")

    monkeypatch.setattr(portrait, "_renderer",
                        lambda _root: (tmp_path, Library(), {"back_size": 56}, render))
    portrait._portrait_pixmap.cache_clear()
    pixmap = portrait.shikigami_portrait(
        SimpleNamespace(id=987654, name="测试", faction="苍叶", version=20260720),
        root=tmp_path, library_dir=tmp_path / "library")
    assert not pixmap.isNull()
    assert seen["art"]["path"] == str(image_path.resolve())
    assert seen["art"]["offset_x"] == 3 and seen["art"]["scale"] == 2
    assert seen["faction"] == "苍叶" and seen["faction_style"] == 3
    portrait._portrait_pixmap.cache_clear()


def test_portrait_external_data_resource_limits(qapp, tmp_path):
    image_path = _external_library(
        tmp_path / "clamp",
        "id: 987653\nname: 限幅\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n"
        "portrait:\n  offset_x: .inf\n  scale: 1000000\n  rotate: .nan\n",
    )
    ref, _style = portrait._artwork_ref(
        tmp_path / "clamp" / "library", 987653, "限幅", 20260720)
    assert ref["path"] == str(image_path.resolve())
    assert ref["scale"] == 16
    assert ref["offset_x"] == 0 and ref["rotate"] == 0

    oversized = tmp_path / "oversized"
    _external_library(
        oversized,
        "id: 987652\nname: 超大\nartwork:\n  images:\n    - path: art.png\n# "
        + "x" * (256 * 1024),
    )
    assert portrait._artwork_ref(oversized / "library", 987652, "超大") == (None, None)

    nonmapping = tmp_path / "nonmapping"
    _external_library(nonmapping, "- 不是映射\n")
    assert portrait._artwork_ref(nonmapping / "library", 987651, "任意") == (None, None)

    traversal = tmp_path / "traversal"
    _external_library(
        traversal,
        "id: 987650\nname: 越界\nartwork:\n  images:\n    - path: ../outside.png\n",
    )
    assert portrait._artwork_ref(traversal / "library", 987650, "越界") == (None, None)

    assert hasattr(portrait, "_preflight_artwork")

    class HugeLibrary:
        def artwork(self, _path, _rotate=0):
            image = SimpleNamespace(width=100000, height=100000)
            return (100, 100), image

    with pytest.raises(ValueError, match="像素"):
        portrait._preflight_artwork(
            HugeLibrary(), {"back_size": 56},
            {"path": "unused", "scale": 16, "rotate": 0},
        )


def _cardart_config(library_dir, cid, version_date, color, **extra):
    import yaml

    cards_dir = library_dir / "项目" / "cards"
    images_dir = library_dir / "项目" / "images"
    cards_dir.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)
    image_name = f"{cid}-{version_date}.png"
    Image.new("RGBA", (8, 8), color).save(images_dir / image_name)
    data = {
        "id": str(cid), "name": f"卡{cid}", "type": "法术", "level": 1,
        "rarity": "R", "description": "配置旧文本", "version_date": str(version_date),
        "artwork": {"images": [{"path": image_name}]}, **extra,
    }
    (cards_dir / f"{cid}@{version_date}.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


@pytest.fixture(autouse=True)
def isolated_cardart_home(tmp_path, monkeypatch):
    from pathlib import Path
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "home"))


@pytest.mark.parametrize("config_id, config_name", [
    (10011705, "异名卡"),
    (19999999, "戏谑套索"),
])
def test_card_config_requires_matching_id_and_name(
        tmp_path, config_id, config_name):
    from client.gui import cardart

    library_dir = tmp_path / "library"
    _cardart_config(library_dir, config_id, 20191212, "#336699", name=config_name)
    cdef = factories.card(10011705, name="戏谑套索").model_copy(
        update={"version": 20191212})
    assert cardart._card_config_snapshot(library_dir, cdef) == (None, None, None)


def test_card_config_reuses_other_version_artwork(tmp_path):
    from client.gui import cardart

    library_dir = tmp_path / "library"
    _cardart_config(library_dir, 10030508, 20200624, "#336699", name="彼岸归航")
    cdef = factories.card(10030508, name="彼岸归航").model_copy(
        update={"version": 20210330})
    config, path, _sha256 = cardart._card_config_snapshot(library_dir, cdef)
    assert config["version_date"] == "20200624"
    assert path is not None and path.exists()


def test_luck_form_hand_border_stays_paid(qapp, gdb, monkeypatch):
    from client import presentation as cli
    from client.gui.battle_scene import BattleScene

    mengji = next(cdef.id for cdef in gdb.cards.values() if cdef.name == "萌即正义")
    win = next(cdef.id for cdef in gdb.cards.values() if cdef.name == "这把算我赢")
    game = factories.mk_game(gdb, team=[100117, 100129, 100102, 100123])
    pa, _ = factories.battle_setup(game, {0: 3})
    pa.orb = 9
    factories.play(game, 0, mengji)
    cards = [factories.give(game, 0, win), factories.give(game, 0, win)]
    monkeypatch.setattr("client.gui.battle_scene.card_pixmap", lambda *_a, **_k: None)
    monkeypatch.setattr("client.gui.battle_scene.entity_pixmap", lambda *_a, **_k: None)
    scene = BattleScene(gdb)
    scene.sync_state(game, 0, cli.hand_cards_info(game, 0), True)
    assert all(scene.cards[("hand", card.uid)].border_color != "blue"
               for card in cards)


def test_builder_shared_card_art_and_frame_fallback(qapp, db, view, tmp_path, monkeypatch):
    from client.gui import cardart
    from client.gui.widgets import CardWidget

    cdef = db.cards[10010101]
    library_dir = tmp_path / "library"
    _cardart_config(library_dir, cdef.id, cdef.version, "#336699")
    monkeypatch.setattr(cardart, "library_root", lambda: library_dir)
    cardart.clear_cardart_caches()
    try:
        view.new_deck()
        view.add_shikigami(cdef.shikigami)
        widget = view.card_widgets[1]
        assert not widget.art_label.pixmap().isNull()
        assert all(label.isHidden() for label in (
            widget.name_label, widget.level_label, widget.type_label,
            widget.stats_label, widget.text_label,
        ))
        assert not widget.count_label.isHidden()
        assert not widget.minus_button.isHidden() and not widget.plus_button.isHidden()

        fallback = view.card_widgets[1]
        assert not fallback.art_label.pixmap().isNull()
        assert all(label.isHidden() for label in (
            fallback.name_label, fallback.level_label, fallback.type_label,
            fallback.stats_label, fallback.text_label,
        ))
        legacy = CardWidget(cdef, 2, True)
        assert legacy.copies == 2 and legacy.plus_button is not None
        assert legacy.art_label.isHidden() and not legacy.name_label.isHidden()
        legacy.close()
    finally:
        cardart.clear_cardart_caches()


def _require_real_cardart_resources():
    from client.gui import cardart

    renderer_root = portrait.bwpdiy_root()
    library_dir = cardart.library_root()
    required = (
        renderer_root / "bwpdiy" / "render",
        renderer_root / "assets" / "frames",
        renderer_root / "assets" / "fonts",
        library_dir / "经典" / "cards" / "起弓.yaml",
        library_dir / "经典" / "cards" / "尘刀.yaml",
        library_dir / "经典" / "shikigami" / "白狼.yaml",
        library_dir / "经典" / "shikigami" / "兵俑.yaml",
    )
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        pytest.skip(f"真实卡图集成资源缺失：{missing}")
    return renderer_root, library_dir


def test_cardart_library_root_and_default_project_portrait(monkeypatch):
    from pathlib import Path
    from client.gui import cardart

    monkeypatch.delenv("BWP_DIY_LIBRARY", raising=False)
    expected_root = Path(cardart.__file__).resolve().parents[2] / "library"
    assert cardart.library_root() == expected_root
    monkeypatch.setenv("BWP_DIY_LIBRARY", "D:/临时卡图库")
    assert cardart.library_root() == Path("D:/临时卡图库")
    monkeypatch.delenv("BWP_DIY_LIBRARY")


def test_cardart_pixmap_selects_version_and_falls_back(qapp, tmp_path):
    from client.gui import cardart

    library_dir = tmp_path / "library"
    cache_dir = tmp_path / "cache"
    cid = 10010101
    _cardart_config(library_dir, cid, 20191212, "#336699")
    _cardart_config(library_dir, cid, 20200101, "#993366")
    old = factories.card(cid, card_type="combat").model_copy(update={"version": 20191212})
    new = factories.card(cid, card_type="combat").model_copy(update={"version": 20200101})
    database = factories.db_of([factories.shiki(100101)], [old, new])

    cardart.clear_cardart_caches()
    old_pix = cardart.card_pixmap(old, database, library_dir=library_dir, cache_dir=cache_dir)
    new_pix = cardart.card_pixmap(new, database, library_dir=library_dir, cache_dir=cache_dir)
    assert old_pix is not None and not old_pix.isNull()
    assert new_pix is not None and not new_pix.isNull()
    assert old_pix.toImage() != new_pix.toImage()

    invalid = factories.card(10010102).model_copy(update={"version": 20200202})
    _cardart_config(library_dir, invalid.id, 20200230, "#336699")
    missing_image = factories.card(10010103).model_copy(update={"version": 20200202})
    _cardart_config(library_dir, missing_image.id, 20200202, "#336699",
                    artwork={"images": [{"path": "absent.png"}]})
    traversal = factories.card(10010104).model_copy(update={"version": 20200202})
    _cardart_config(library_dir, traversal.id, 20200202, "#336699",
                    artwork={"images": [{"path": "../outside.png"}]})
    cardart.clear_cardart_caches()
    missing = factories.card(10010105).model_copy(update={"version": 20200202})
    for definition in (invalid, missing_image, traversal, missing):
        pixmap = cardart.card_pixmap(definition, database, library_dir=library_dir)
        assert pixmap is not None and not pixmap.isNull()
    cardart.clear_cardart_caches()


def test_cardart_description_removes_paired_braces():
    from client.gui import cardart

    assert cardart._description("投射：{造成4点伤害}。[增强]：{若满足，此牌伤害翻倍}") == (
        "投射：造成4点伤害。[[增强]]：若满足，此牌伤害翻倍")


def test_description_highlights_complete_named_quotes():
    from types import SimpleNamespace
    from client.gui import cardart
    from db.schema import InvocationDef
    from tests import factories as F

    database = F.db_of(
        [F.shiki(100101)],
        [F.card(10010151, name="黄金羽", token=True),
         F.card(10010152, name="三目·线索", token=True)])
    database.shikigami[10040299] = SimpleNamespace(name="棺材", kind="replace")
    database.invocations["测试灵咒"] = InvocationDef(name="测试灵咒", text="")
    text = ("将『黄金羽』与「测试灵咒」置入手牌，获得‘线索’。"
            "『本回合气绝时，替换为「棺材」』。"
            "保留『整段能力文本』与[[眩晕]]。")
    assert cardart._description(text, database) == (
        "将「[[黄金羽]]」与「[[测试灵咒]]」置入手牌，获得「[[线索]]」。"
        "『本回合气绝时，替换为「[[棺材]]」』。"
        "保留「整段能力文本」与[[眩晕]]。")


def test_cardart_native_height_supports_stat_layout(qapp, gdb):
    from client.gui import cardart

    cardart.clear_cardart_caches()
    pixmap = cardart.card_pixmap(gdb.cards[10010103], gdb, height=255)
    assert pixmap is not None and not pixmap.isNull()
    assert pixmap.height() == 255


def test_cardart_image_only_render_avoids_gui_pixmap(qapp, gdb, tmp_path, monkeypatch):
    from PySide6.QtGui import QImage
    from client.gui import cardart

    def unexpected_pixmap(*_args):
        raise AssertionError("后台渲染不得创建 QPixmap")

    monkeypatch.setattr(cardart, "QPixmap", unexpected_pixmap)
    image = cardart.card_pixmap(
        gdb.cards[10010103], gdb, cache_dir=tmp_path / "cache", image_only=True)
    assert isinstance(image, QImage) and not image.isNull()


def test_cardart_scaled_size_reuses_native_render(qapp, tmp_path, monkeypatch):
    """静态卡图改变显示高度时缩放 native 缓存，不重新执行完整渲染。"""
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    calls = []
    original = cardart._render_card_pixmap

    def render(*args, **kwargs):
        calls.append(kwargs.get("height", args[3] if len(args) > 3 else None))
        return original(*args, **kwargs)

    monkeypatch.setattr(cardart, "_render_card_pixmap", render)
    native = cardart.card_pixmap(cdef, database, library_dir=library_dir,
                                 cache_dir=cache_dir)
    scaled = cardart.card_pixmap(cdef, database, library_dir=library_dir,
                                 cache_dir=cache_dir, height=256)
    assert native is not None and scaled is not None
    assert scaled.height() == 256
    assert len(calls) == 1
    cardart.clear_cardart_caches()


def test_cardart_unchanged_display_stats_use_static_cache(qapp, tmp_path, monkeypatch):
    """运行时数值等于定义原值时仍是静态卡面，可复用预热缓存。"""
    from pathlib import Path
    from client.gui import cardart

    cdef = factories.card(10010151, card_type="form", form_power=2, form_health=5)
    database = factories.db_of([factories.shiki(100101)], [cdef])
    calls = []
    original = cardart._cached_card_pixmap

    def static_cache(*args, **kwargs):
        calls.append(Path(args[0]))
        return original(*args, **kwargs)

    def unexpected_runtime(*_args, **_kwargs):
        raise AssertionError("未变化的数值不得进入运行时重绘")

    static_cache.cache_clear = original.cache_clear
    unexpected_runtime.cache_clear = cardart._cached_runtime_card_pixmap.cache_clear
    monkeypatch.setattr(cardart, "_cached_card_pixmap", static_cache)
    monkeypatch.setattr(cardart, "_cached_runtime_card_pixmap", unexpected_runtime)
    plain = cardart.card_pixmap(
        cdef, database, library_dir=tmp_path / "library", cache_dir=tmp_path / "cache")
    pixmap = cardart.card_pixmap(
        cdef, database, library_dir=tmp_path / "library", cache_dir=tmp_path / "cache",
        display={"power": 2, "health": 5})
    assert plain is not None and pixmap is not None and not pixmap.isNull()
    assert len(calls) == 2 and calls[0] == calls[1]
    cardart.clear_cardart_caches()


def test_cardart_native_height_and_size_cache(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    original_renderer = cardart._renderer
    assets, library, original_render = original_renderer(str(portrait.bwpdiy_root().resolve()))
    heights = []

    def render(payload, assets_dir, layout=None, height=None, **kwargs):
        heights.append(height)
        return original_render(payload, assets_dir, layout=layout, height=height, **kwargs)

    monkeypatch.setattr(cardart, "_renderer", lambda _root: (assets, library, render))
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir,
                                cache_dir=cache_dir, height=360)
    second = cardart.card_pixmap(cdef, database, library_dir=library_dir,
                                 cache_dir=cache_dir, height=720)
    shiki = SimpleNamespace(id=cdef.shikigami, awakened=None, level=1, faction="红莲",
                            perm_power=0, perm_health=0, eff_power=3, health=4)
    cardart.shikigami_pixmap(shiki, database, height=336)
    # 同内容的 360/720 共享 native；式神大卡内容不同，另取一份 native。
    assert heights == [None, None]
    assert (first.height(), second.height()) == (360, 720)
    assert first.width() / first.height() == pytest.approx(second.width() / second.height(), abs=0.002)
    assert len(list(cache_dir.glob("*.png"))) == 1
    monkeypatch.setattr(cardart, "_renderer", original_renderer)
    cardart.clear_cardart_caches()


def test_entity_native_height(qapp, tmp_path, monkeypatch):
    from client.gui import cardart
    cardart._renderer(str(cardart.portrait.bwpdiy_root().resolve()))
    from bwpdiy.render import entity

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=0, eff_power=3,
                            combat_power=0, health=4, shield=0, ext={})
    original = entity.render_entity
    heights = []

    def render(payload, state, assets_dir, layout=None, height=None, **kwargs):
        heights.append(height)
        return original(payload, state, assets_dir, layout=layout, height=height, **kwargs)

    monkeypatch.setattr(entity, "render_entity", render)
    pixmap = cardart.entity_pixmap(shiki, database, height=210)
    assert heights[0] == 210  # BWPDIY 内部测量调用不传 height
    assert pixmap is not None and pixmap.height() == 210


def test_entity_disk_cache_survives_memory_cache_clear(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=0, faction="红莲",
                            perm_power=0, perm_health=0, eff_power=3,
                            combat_power=0, health=4, shield=0, ext={})
    calls = []

    def render(*args, cache_path):
        calls.append(args)
        return cardart._write_pil_png_atomic(
            Image.new("RGBA", (20, 30), "#336699"), cache_path)

    monkeypatch.setattr(cardart, "_render_entity_pixmap", render)
    fingerprints = []
    original_fingerprint = cardart.portrait._config_fingerprint

    def track_fingerprint(root):
        fingerprints.append(root)
        return original_fingerprint(root)

    monkeypatch.setattr(cardart.portrait, "_config_fingerprint", track_fingerprint)
    cache_dir = tmp_path / "cache"
    art_context = {}
    first = cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "library",
                                  cache_dir=cache_dir, cache_context=art_context,
                                  height=210, disk_cache=True)
    cardart._cached_static_entity_pixmap.cache_clear()
    second = cardart.entity_pixmap(shiki, database, library_dir=tmp_path / "library",
                                   cache_dir=cache_dir, cache_context=art_context,
                                   height=210, disk_cache=True)
    assert len(fingerprints) == 1
    assert len(calls) == 1
    assert first.toImage() == second.toImage()
    assert len(list(cache_dir.glob("*.png"))) == 1


def test_portrait_native_size(qapp, tmp_path, monkeypatch):
    from client.gui import portrait

    _external_library(
        tmp_path,
        "id: 100101\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n",
    )
    seen = {}

    class Library:
        def artwork(self, path, rotate=0):
            return (2, 2), Image.new("RGBA", (2, 2), "#336699")

    def render(_lib, _elem, art, faction, scale, faction_style, width=None, height=None):
        seen.update(width=width, height=height)
        return Image.new("RGBA", (96, 96), "#336699")

    monkeypatch.setattr(portrait, "_renderer",
                        lambda _root: (tmp_path, Library(), {"back_size": 56}, render))
    portrait._portrait_pixmap.cache_clear()
    pixmap = portrait.shikigami_portrait(
        SimpleNamespace(id=100101, name="测试", faction="苍叶", version=20260720),
        root=tmp_path, library_dir=tmp_path / "library")
    assert seen == {"width": 96, "height": 96}
    assert pixmap.width() == pixmap.height() == 96
    portrait._portrait_pixmap.cache_clear()


def test_cardart_engine_payload_mapping(qapp):
    from client.gui import cardart

    primary = factories.shiki(100101, name="引擎主式神", faction="红莲")
    secondary = factories.shiki(100102, name="引擎副式神")
    combat = factories.card(
        10010101, name="引擎战斗", card_type="combat", level=3, rarity="SSR",
        text="[瞬发]获得1点力量、2护甲、3破甲、4能量、5耐久、6战力、7乏力、8赏金与9生命。",
        steps=[factories.Step(op="buff_power", amount=2),
               factories.Step(op="buff_power", amount=-1),
               factories.Step(op="buff_power", amount=5, perm=True),
               factories.Step(op="buff_power", amount=7, scope="turn"),
               factories.Step(op="buff_power", amount=4, condition={"unused": True}),
               factories.Step(op="buff_power", amount=5,
                              target=factories.T(kind="choose", pool="enemy_shikigami")),
               factories.Step(op="buff_power", amount=6, no_extract=True),
               factories.Step(op="gain_shield", amount=3),
               factories.Step(op="gain_shield", amount=4, condition={"unused": True})])
    database = factories.db_of([primary, secondary], [combat])
    config = {"name": "旧名", "description": "旧文本", "level": 1, "rarity": "R",
              "power+": 99, "shield+": 99, "faction": "紫岩", "faction_style": 3}
    data = cardart._card_data(combat, database, config)
    assert data["type"] == "战斗" and data["name"] == "引擎战斗"
    assert data["level"] == 3 and data["rarity"] == "SSR"
    assert data["shikigami"] == "引擎主式神" and data["faction"] == "红莲"
    assert data["power+"] == 1 and data["shield+"] == 3
    assert data["description"] == "旧文本"
    assert data["faction_style"] == 3
    for style in (True, 1.0, 0, 4, "2", None):
        assert "faction_style" not in cardart._card_data(
            combat, database, {"faction_style": style})

    form = factories.card(10010102, card_type="form", form_power=2, form_health=5)
    awaken = factories.card(10010103, card_type="spell", subtype="awaken",
                            awaken_power=2, awaken_health=-1)
    field = factories.card(10010104, card_type="field", intensity=6)
    reinforce = factories.card(10010105, card_type="reinforce", shikigami2=100102)
    assert cardart._card_data(form, database, {})["power"] == 2
    assert cardart._card_data(form, database, {})["health"] == 5
    awaken_data = cardart._card_data(awaken, database, {})
    assert awaken_data["evolve"] is True
    assert awaken_data["power+"] == 2 and awaken_data["health+"] == -1
    assert cardart._card_data(field, database, {})["type"] == "幻境"
    assert cardart._card_data(field, database, {})["durability"] == 6
    reinforce_data = cardart._card_data(reinforce, database, {})
    assert reinforce_data["type"] == "协战"
    assert reinforce_data["shikigami1"] == "引擎主式神"
    assert reinforce_data["shikigami2"] == "引擎副式神"
    shiki_data = cardart._card_data(primary, database, {})
    assert shiki_data["type"] == "式神"
    assert shiki_data["power"] == 3 and shiki_data["health"] == 4


def test_cardart_combat_power_color_compares_unconditional_baseline(
        qapp, gdb, tmp_path, monkeypatch):
    """猫爪未增强 +1 为白字，满足条件后的 +3 才显示绿色。"""
    from client.gui import cardart

    cardart.clear_cardart_caches()
    original_renderer = cardart._renderer
    assets, library, original_render = original_renderer(str(portrait.bwpdiy_root().resolve()))
    seen = []

    def render(payload, assets_dir, layout=None, **kwargs):
        seen.append((payload.get("power+"), payload.get("power+_color")))
        return original_render(payload, assets_dir, layout=layout, **kwargs)

    monkeypatch.setattr(cardart, "_renderer", lambda _root: (assets, library, render))
    cdef = gdb.cards[10060201]
    for power in (1, 3):
        cardart.card_pixmap(cdef, gdb, library_dir=tmp_path / "library",
                            cache_dir=tmp_path / "cache", display={"power+": power}, height=256)

    assert seen == [(1, None), (3, "green")]
    monkeypatch.setattr(cardart, "_renderer", original_renderer)
    cardart.clear_cardart_caches()


def test_shikigami_awaken_payload_has_level_star_and_permanent_stats(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    awaken = factories.card(10010107, subtype="awaken")
    database = factories.db_of([definition], [awaken])
    shiki = SimpleNamespace(id=100101, awakened=awaken.id, level=2, faction="苍叶",
                            perm_power=2, perm_health=3, eff_power=9, health=7)
    seen = {}

    def capture(_cdef, _db, _library_dir, _cache_dir, display, overrides, drop_keys, height=None):
        seen.update(display=display, overrides=overrides, drop_keys=drop_keys)

    monkeypatch.setattr(cardart, "_card_pixmap_impl", capture)
    cardart.shikigami_pixmap(shiki, database, seat=1,
                             library_dir=tmp_path, cache_dir=tmp_path)
    assert seen["overrides"]["evolve"] is True
    assert seen["overrides"]["level"] == 2
    assert seen["overrides"]["level_color"] == "cyan"
    assert "level" not in seen["drop_keys"]
    assert seen["overrides"]["power"] == 5 and seen["overrides"]["health"] == 7
    assert seen["display"] == {"power": 5, "health": 7}


def test_shikigami_base_payload_has_seat_level_and_color(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])
    shiki = SimpleNamespace(id=100101, awakened=None, level=1, faction="苍叶",
                            perm_power=0, perm_health=0, eff_power=3, health=4)
    seen = {}

    def capture(_cdef, _db, _library_dir, _cache_dir, display, overrides, drop_keys, height=None):
        seen.update(overrides=overrides)

    monkeypatch.setattr(cardart, "_card_pixmap_impl", capture)
    cardart.shikigami_pixmap(shiki, database, seat=3,
                             library_dir=tmp_path, cache_dir=tmp_path)
    assert seen["overrides"]["level"] == 1
    assert seen["overrides"]["level_color"] == "red"
    assert seen["overrides"]["evolve"] is False


def test_cardart_transparent_fallback_never_writes_disk(qapp, tmp_path, monkeypatch):
    from pathlib import Path
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)

    def fail_mkdir(*_args, **_kwargs):
        raise OSError("只读缓存目录")

    monkeypatch.setattr(Path, "mkdir", fail_mkdir)
    pixmap = cardart.card_pixmap(cdef, database, library_dir=tmp_path / "empty-library",
                                 cache_dir=cache_dir, display={"power+": 1})
    assert pixmap is not None and not pixmap.isNull()
    assert not cache_dir.exists()


def test_cardart_fallback_draws_name_with_theme_color(qapp):
    from client.gui import cardart

    assert hasattr(cardart, "_paint_placeholder_name")
    pixmap = QPixmap(240, 336)
    pixmap.fill(Qt.transparent)
    cardart._paint_placeholder_name(pixmap, "占位卡名", "#26221c", entity=False)
    image = pixmap.toImage()
    assert any(image.pixelColor(x, y).alpha()
               for x in range(image.width()) for y in range(image.height()))


def test_card_placeholder_name_centers_on_bottom_frame(qapp):
    """占位卡名对齐底部牌框的非透明宽度，不对齐含角标的整张卡。"""
    from PySide6.QtGui import QPainter
    from client.gui import cardart

    pixmap = QPixmap(500, 700)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.fillRect(80, 690, 300, 10, Qt.white)
    painter.end()
    cardart._paint_placeholder_name(pixmap, "占位卡名", "#ff0000", entity=False)
    image = pixmap.toImage()
    xs = [x for x in range(image.width()) for y in range(image.height())
          if image.pixelColor(x, y).red() > 200
          and image.pixelColor(x, y).green() < 50
          and image.pixelColor(x, y).blue() < 50]
    assert xs
    assert abs((min(xs) + max(xs)) / 2 - 229.5) <= 4  # 字体光栅化可有少量左右边距


def test_placeholder_name_is_artwork_below_components_without_background(
        qapp, tmp_path, monkeypatch):
    """占位卡名属于最底层插画，后绘制的派系等组件不得被其覆盖。"""
    from PIL import Image
    from client.gui import cardart

    def render(payload, _assets, layout, **_options):
        assert layout == {}
        _size, artwork = cardart._load_card_artwork_compat(None, payload, None)
        canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        canvas.alpha_composite(artwork.resize((512, 512)))
        canvas.alpha_composite(Image.new("RGBA", (96, 96), (255, 0, 0, 255)),
                               (208, 96))
        return canvas

    monkeypatch.setattr(cardart, "_renderer", lambda _root: (tmp_path, None, render))
    monkeypatch.setattr(cardart, "_asset_library", lambda _assets: None)
    monkeypatch.setattr(cardart, "_install_render_compat", lambda: None)
    payload = {
        "name": "占位卡名", "_placeholder_color": "#26221c",
        "artwork": {"images": [{"path": cardart._TRANSPARENT_ART}]},
    }
    import json
    output = cardart._render_card_pixmap(json.dumps(payload), "{}", str(tmp_path))

    assert output is not None
    component = output.pixelColor(256, 128)
    assert (component.red(), component.green(), component.blue(), component.alpha()) \
        == (255, 0, 0, 255)
    assert output.pixelColor(0, 0).alpha() == 0
    assert getattr(output, "placeholder", False)


def test_static_card_render_writes_verified_png_directly(qapp, tmp_path, monkeypatch):
    import json
    from PIL import Image
    from PySide6.QtGui import QImage
    from client.gui import cardart

    def render(_payload, _assets, layout, **_options):
        assert layout == {}
        return Image.new("RGBA", (512, 512), (1, 2, 3, 255))

    monkeypatch.setattr(cardart, "_renderer", lambda _root: (tmp_path, None, render))
    monkeypatch.setattr(cardart, "_asset_library", lambda _assets: None)
    monkeypatch.setattr(cardart, "_install_render_compat", lambda: None)
    payload = {
        "name": "直接缓存", "_placeholder_color": "#26221c",
        "artwork": {"images": [{"path": cardart._TRANSPARENT_ART}]},
    }
    target = tmp_path / "cache" / "card.png"
    image = cardart._render_card_pixmap(
        json.dumps(payload), "{}", str(tmp_path), cache_path=target)

    assert image is not None and not image.isNull()
    assert getattr(image, "placeholder", False) is True
    assert target.is_file()
    cached = QImage(str(target))
    assert not cached.isNull() and cached.size() == image.size()
    assert cached.pixelColor(20, 20).rgba() == image.pixelColor(20, 20).rgba()
    assert getattr(cached, "placeholder", False) is False


def test_card_widget_passes_level_color_and_requests_native_art(qapp, db, monkeypatch):
    from client.gui.widgets import CardWidget

    seen = {}

    def capture(_cdef, _db, **kwargs):
        seen.update(kwargs)

    monkeypatch.setattr("client.gui.widgets.card_pixmap", capture)
    CardWidget(db.cards[10010101], db=db, level_color="cyan")
    assert seen["level_color"] == "cyan"
    assert seen["height"] is None


def test_card_widget_detail_art_height_override_preserves_default(qapp, db, monkeypatch):
    from client.gui.widgets import CardWidget

    calls = []
    monkeypatch.setattr("client.gui.widgets.card_pixmap",
                        lambda *_args, **kwargs: calls.append(kwargs))
    default = CardWidget(db.cards[10010101], db=db)
    detail = CardWidget(db.cards[10010101], db=db, art_height=512)
    assert [call["height"] for call in calls] == [None, 512]
    default.close()
    detail.close()


def test_card_art_preserves_source_aspect_ratio(qapp, db, monkeypatch):
    from client.gui.widgets import CardWidget

    source = QPixmap(400, 240)
    monkeypatch.setattr("client.gui.widgets.card_pixmap", lambda *_args, **_kwargs: source)
    widget = CardWidget(db.cards[10010101], db=db)
    widget.art_label.resize(120, 200)
    widget._fit_art()
    displayed = widget.art_label.pixmap()
    assert widget._display_art.size() == source.size()
    assert displayed.width() / displayed.height() == pytest.approx(
        source.width() / source.height())
    widget.close()


def test_card_widget_resize_scales_from_native_source_without_rerender(qapp, db, monkeypatch):
    from client.gui.widgets import CardWidget

    calls = []
    monkeypatch.setattr("client.gui.widgets.card_pixmap",
                        lambda *_args, **kwargs: calls.append(kwargs) or QPixmap(263, 512))
    widget = CardWidget(db.cards[10010101], db=db)
    calls.clear()
    widget.art_label.resize(60, 100)
    widget._fit_art()
    assert calls == []
    assert (widget._display_art.width(), widget._display_art.height()) == (263, 512)
    assert widget.art_label.pixmap().height() == 100


def test_cardart_combat_amount_uses_static_base(qapp, gdb):
    from client.gui import cardart

    cdef = gdb.cards[10010204]
    data = cardart._card_data(cdef, gdb, {})
    assert cdef.name == "冲撞"
    assert data["power+"] == 2 and data["shield+"] == 2
    assert data["description"] == cardart._description(cdef.text)


def _cardart_cache_case(tmp_path):
    library_dir = tmp_path / "library"
    cache_dir = tmp_path / "cache"
    cdef = factories.card(10010101)
    _cardart_config(library_dir, cdef.id, cdef.version, "#336699")
    database = factories.db_of([factories.shiki(100101)], [cdef])
    return cdef, database, library_dir, cache_dir


def test_cardart_frame_variant_enters_payload_and_layout(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    cardart._renderer(str(cardart.portrait.bwpdiy_root().resolve()))
    from bwpdiy.render import layout as layout_module

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    config_path = library_dir / "项目" / "cards" / f"{cdef.id}@{cdef.version}.yaml"
    config = cardart.yaml.safe_load(config_path.read_bytes())
    config["frame_variant"] = "blue"
    config_path.write_text(cardart.yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    original = layout_module.get_type_layout
    variants = []
    seen = {}

    def get_type_layout(layouts, card_type, frame_variant="norm"):
        variants.append(frame_variant)
        selected = dict(original(layouts, card_type, frame_variant))
        selected["frame_variant"] = frame_variant
        return selected

    def capture(_key, payload, layout, _root, *_args, **_kwargs):
        seen.update(payload=json.loads(payload), layout=json.loads(layout))

    monkeypatch.setattr(layout_module, "get_type_layout", get_type_layout)
    monkeypatch.setattr(cardart, "_cached_card_pixmap", capture)
    cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert seen["payload"]["frame_variant"] == "blue"
    assert seen["payload"]["description"] == "配置旧文本"
    assert seen["layout"]["frame_variant"] == "blue"
    assert variants == ["blue"]


def test_entity_frame_variant_enters_payload(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    library_dir = tmp_path / "library"
    cache_dir = tmp_path / "cache"
    form = factories.card(10010151, card_type="form", form_power=2, form_health=5)
    _cardart_config(library_dir, form.id, form.version, "#336699")
    config_path = library_dir / "项目" / "cards" / f"{form.id}@{form.version}.yaml"
    config = cardart.yaml.safe_load(config_path.read_bytes())
    config["frame_variant"] = "blue"
    config_path.write_text(cardart.yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    database = factories.db_of([factories.shiki(100101)], [form])
    shiki = SimpleNamespace(
        id=100101, awakened=None, level=1, defeated=False, perm_power=0, perm_health=0,
        eff_power=3, combat_power=0, health=4, max_health=4, shield=0, ext={})
    seen = {}
    monkeypatch.setattr(
        cardart, "_cached_entity_pixmap",
        lambda _key, payload, state, _layout, _root, *_args:
        seen.update(payload=json.loads(payload), state=json.loads(state)))
    cardart.entity_pixmap(shiki, database, form=form,
                          library_dir=library_dir, cache_dir=cache_dir)
    assert seen["payload"]["frame_variant"] == "blue"
    assert seen["state"]["frame_variant"] == "blue"
    appearance = lambda definition: {"frame_variant": "red" if definition.id == 100101 else "blue",
                                     "art_index": 0}
    monkeypatch.setattr(cardart, "definition_appearance", appearance)
    monkeypatch.setattr(cardart, "entity_appearance",
                        lambda shiki, _db: appearance(shiki))
    cardart.entity_pixmap(shiki, database, library_dir=library_dir, cache_dir=cache_dir)
    assert seen["state"]["frame_variant"] == "red"
    cardart.entity_pixmap(shiki, database, form=form,
                          library_dir=library_dir, cache_dir=cache_dir)
    assert seen["state"]["frame_variant"] == "red"  # 形态配置不得覆盖式神录框色


def test_cardart_runtime_failure_retry_card(qapp, monkeypatch):
    from client.gui import cardart

    results = iter((None, QPixmap(2, 2)))
    calls = []
    monkeypatch.setattr(cardart, "_render_card_pixmap",
                        lambda *args: calls.append(args) or next(results))
    cardart._cached_runtime_card_pixmap.cache_clear()
    args = ("runtime-retry-card", "{}", "{}", "root")
    assert cardart._cached_runtime_card_pixmap(*args) is None
    assert cardart._cached_runtime_card_pixmap(*args) is not None
    assert len(calls) == 2
    cardart._cached_runtime_card_pixmap.cache_clear()


def test_cardart_runtime_failure_retry_entity(qapp, monkeypatch):
    from client.gui import cardart

    results = iter((None, QPixmap(2, 2)))
    calls = []
    monkeypatch.setattr(cardart, "_render_entity_pixmap",
                        lambda *args: calls.append(args) or next(results))
    cardart._cached_entity_pixmap.cache_clear()
    args = ("runtime-retry-entity", "{}", "{}", "{}", "root")
    assert cardart._cached_entity_pixmap(*args) is None
    assert cardart._cached_entity_pixmap(*args) is not None
    assert len(calls) == 2
    cardart._cached_entity_pixmap.cache_clear()


def test_cardart_layouts_load_once_across_cache_reads(qapp, tmp_path, monkeypatch):
    from pathlib import Path
    from client.gui import cardart

    cardart._renderer(str(cardart.portrait.bwpdiy_root().resolve()))
    from bwpdiy.render import layout

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    calls = []
    original = layout.load_layouts

    def track(config_root):
        calls.append(config_root)
        return original(config_root)

    monkeypatch.setattr(layout, "load_layouts", track)
    cardart.clear_cardart_caches()
    cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert calls == [Path.home() / ".bwpdiy"]
    cardart.clear_cardart_caches()


def test_cardart_real_library_renders(qapp, gdb, tmp_path):
    from client.gui import cardart

    _require_real_cardart_resources()
    cardart.clear_cardart_caches()
    for cid in (10010101, 10010201):
        pixmap = cardart.card_pixmap(
            gdb.cards[cid], gdb, cache_dir=tmp_path / "cardart-cache")
        assert pixmap is not None and not pixmap.isNull()
    for sid in (100101, 100102):
        pixmap = portrait.shikigami_portrait(gdb.shikigami[sid])
        empty = portrait.shikigami_portrait(
            gdb.shikigami[sid], library_dir=tmp_path / "empty-library")
        assert not pixmap.isNull() and pixmap.toImage() != empty.toImage()
    cardart.clear_cardart_caches()


def test_cardart_render_pixel_limit(qapp, tmp_path):
    from client.gui import cardart

    small_path = tmp_path / "small.png"
    Image.new("RGBA", (2, 2), "#336699").save(small_path)

    class HugeLibrary:
        def artwork(self, _path, _rotate=0):
            image = SimpleNamespace(width=100000, height=100000)
            return (100, 100), image

    with pytest.raises(ValueError, match="像素"):
        cardart._preflight_card_artwork(
            HugeLibrary(), {"path": str(small_path), "scale": 16, "rotate": 0})

    oversized_path = tmp_path / "oversized.png"
    Image.new("RGB", (4001, 4000), "#336699").save(oversized_path)

    class NoDecodeLibrary:
        def artwork(self, _path, _rotate=0):
            raise AssertionError("原图超限时不应进入 library.artwork")

    with pytest.raises(ValueError, match="像素"):
        cardart._preflight_card_artwork(
            NoDecodeLibrary(), {"path": str(oversized_path), "scale": 1, "rotate": 0})


def test_cardart_disk_cache_hit_and_memory_clear(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None and len(list(cache_dir.glob("*.png"))) == 1
    second = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert second is first and len(list(cache_dir.glob("*.png"))) == 1

    cardart.clear_cardart_caches()
    assert len(list(cache_dir.glob("*.png"))) == 1

    def unexpected_render(*_args):
        pytest.fail("有效磁盘缓存不应重新渲染")

    original_render = cardart._render_card_pixmap
    monkeypatch.setattr(cardart, "_render_card_pixmap", unexpected_render)
    third = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert third is not None and not third.isNull()
    assert len(list(cache_dir.glob("*.png"))) == 1
    assert not list(cache_dir.glob("*.tmp"))
    monkeypatch.setattr(cardart, "_render_card_pixmap", original_render)
    cardart.clear_cardart_caches()


def test_cardart_config_snapshot_reuse_and_invalidation(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    original_safe_load = cardart.yaml.safe_load
    parsed = []

    def counted_safe_load(contents):
        parsed.append(contents)
        return original_safe_load(contents)

    monkeypatch.setattr(cardart, "safe_load", counted_safe_load)
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    second = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None and second is first
    assert len(parsed) == 1

    config_path = library_dir / "项目" / "cards" / f"{cdef.id}@{cdef.version}.yaml"
    config = original_safe_load(config_path.read_bytes())
    config["layout"] = {"elements": {"name": {"pos": [1, 0]}}, "text_regions": {}}
    config_path.write_text(
        cardart.yaml.safe_dump(config, allow_unicode=True, sort_keys=False), encoding="utf-8")
    changed = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert changed is not None and changed.toImage() != first.toImage()
    assert len(parsed) == 2
    assert cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir) is changed
    assert len(parsed) == 2
    cardart.clear_cardart_caches()


def test_cardart_library_description_overrides_engine_text_in_cache(qapp, tmp_path):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    assert cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    changed = cdef.model_copy(update={"text": "引擎文本已变化"})
    assert cardart.card_pixmap(changed, database, library_dir=library_dir, cache_dir=cache_dir)
    assert len(list(cache_dir.glob("*.png"))) == 1
    cardart.clear_cardart_caches()


def test_cardart_display_values_use_memory_not_disk_cache(qapp, tmp_path):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cdef = cdef.model_copy(update={"subtype": "awaken"})
    database = factories.db_of([factories.shiki(100101)], [cdef])
    cardart.clear_cardart_caches()
    base = cardart.card_pixmap(cdef, database, library_dir=library_dir,
                               cache_dir=cache_dir,
                               display={"power+": 1, "health+": 2})
    boosted = cardart.card_pixmap(cdef, database, library_dir=library_dir,
                                  cache_dir=cache_dir,
                                  display={"power+": 1, "health+": 7})
    assert base is not None and boosted is not None
    assert base.toImage() != boosted.toImage()
    assert cardart.card_pixmap(
        cdef, database, library_dir=library_dir, cache_dir=cache_dir,
        display={"power+": 1, "health+": 2}) is base
    assert not list(cache_dir.glob("*.png"))
    cardart.clear_cardart_caches()


def test_cardart_artwork_and_layout_change_cache_key(qapp, tmp_path):
    import yaml
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None
    config_path = library_dir / "项目" / "cards" / f"{cdef.id}@{cdef.version}.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    Image.new("RGBA", (8, 8), "#993366").save(
        library_dir / "项目" / "images" / "replacement.png")
    config["artwork"]["images"][0]["path"] = "replacement.png"
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    artwork_changed = cardart.card_pixmap(
        cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert artwork_changed is not None
    assert artwork_changed.toImage() != first.toImage()
    assert len(list(cache_dir.glob("*.png"))) == 1

    config["layout"] = {"elements": {"name": {"pos": [0, 0]}}, "text_regions": {}}
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    layout_changed = cardart.card_pixmap(
        cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert layout_changed is not None
    assert layout_changed.toImage() != artwork_changed.toImage()
    assert len(list(cache_dir.glob("*.png"))) == 1
    config["layout"]["text_regions"]["unused"] = {"width": 300}
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    assert cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert len(list(cache_dir.glob("*.png"))) == 1
    cardart.clear_cardart_caches()


def test_cardart_explicit_native_height_reuses_disk_cache(qapp, tmp_path):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    native = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    explicit = cardart.card_pixmap(
        cdef, database, library_dir=library_dir, cache_dir=cache_dir, height=512)
    assert native is not None and explicit is not None
    assert native.size() == explicit.size()
    paths = list(cache_dir.glob("*.png"))
    assert len(paths) == 1 and "-hnative-" in paths[0].name
    cardart.clear_cardart_caches()


def test_cardart_semantic_cache_name_replaces_stale_image(qapp, tmp_path):
    import re
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None
    first_path = next(cache_dir.glob("*.png"))
    prefix = f"card-{cdef.id}@{cdef.version}-norm-hnative-"
    assert re.fullmatch(re.escape(prefix) + r"[0-9a-f]{64}\.png", first_path.name)
    image_path = library_dir / "项目" / "images" / f"{cdef.id}-{cdef.version}.png"
    Image.new("RGBA", (12, 8), "#993366").save(image_path)
    image_changed = cardart.card_pixmap(
        cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert image_changed is not None and image_changed.toImage() != first.toImage()
    paths = list(cache_dir.glob("*.png"))
    assert len(paths) == 1 and paths[0] != first_path
    assert paths[0].name.startswith(prefix)
    cardart.clear_cardart_caches()


def test_entity_cache_name_omits_balance_version(tmp_path):
    from types import SimpleNamespace
    from client.gui import cardart

    first = cardart._card_cache_path(
        tmp_path, "entity", SimpleNamespace(id=100101, version=20191212), {}, 210, "abc")
    second = cardart._card_cache_path(
        tmp_path, "entity", SimpleNamespace(id=100101, version=20200120), {}, 210, "abc")
    assert first == second
    assert first.name == "entity-100101-norm-h210-abc.png"


def test_cardart_same_mtime_image_change_does_not_reuse_artwork(qapp, tmp_path):
    from PySide6.QtGui import QPixmap
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None
    old_paths = set(cache_dir.glob("*.png"))
    image_path = library_dir / "项目" / "images" / f"{cdef.id}-{cdef.version}.png"
    original_stat = image_path.stat()
    Image.new("RGBA", (8, 8), "#993366").save(image_path)
    changed_stat = image_path.stat()
    assert changed_stat.st_size == original_stat.st_size
    os.utime(image_path, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
    assert image_path.stat().st_mtime_ns == original_stat.st_mtime_ns

    second = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert second is not None and second.toImage() != first.toImage()
    new_paths = set(cache_dir.glob("*.png")) - old_paths
    assert len(new_paths) == 1
    cached = QPixmap(str(new_paths.pop()))
    assert cached.toImage() == second.toImage()
    assert cached.toImage() != first.toImage()
    cardart.clear_cardart_caches()


def test_cardart_concurrent_render_isolates_thread_libraries(qapp, tmp_path, monkeypatch):
    import json
    import threading
    from client.gui import cardart

    cardart.clear_cardart_caches()
    original_renderer = cardart._renderer
    original_renderer(str(portrait.bwpdiy_root().resolve()))
    from bwpdiy.render import pipeline

    art_path = tmp_path / "art.png"
    Image.new("RGBA", (8, 8), "#336699").save(art_path)
    assets = {"A": tmp_path / "assets-a", "B": tmp_path / "assets-b"}
    expected = {"A": "#336699", "B": "#993366"}
    a_enter = threading.Event()
    b_enter = threading.Event()
    allow_a_return = threading.Event()
    allow_b_return = threading.Event()
    results = {}

    def render(_payload, assets_dir, layout):
        del layout
        key = "A" if assets_dir == assets["A"] else "B"
        if key == "A":
            a_enter.set()
            allow_a_return.wait()
        else:
            b_enter.set()
            allow_b_return.wait()
        library = pipeline.get_library(assets_dir)
        color = expected["A"] if library.root == assets["A"] else expected["B"]
        return Image.new("RGBA", (16, 16), color)

    monkeypatch.setattr(cardart, "_renderer",
                        lambda root: (assets[root], None, render))
    payload_json = json.dumps({"artwork": {"images": [{"path": str(art_path)}]}})

    def run(key):
        results[key] = cardart._render_card_pixmap(payload_json, "{}", key)

    first = threading.Thread(target=run, args=("A",))
    second = threading.Thread(target=run, args=("B",))
    try:
        first.start()
        assert a_enter.wait(2)
        second.start()
        assert b_enter.wait(1), "两个独立渲染上下文应能并行进入渲染"
        allow_a_return.set()
        first.join(2)
        allow_b_return.set()
        second.join(2)
        assert not first.is_alive() and not second.is_alive()
        assert results["A"] is not None and results["B"] is not None
        assert results["A"].pixelColor(8, 8).name() == expected["A"]
        assert results["B"].pixelColor(8, 8).name() == expected["B"]
        # 上下文外仍回退 BWPDIY 自身的共享资源库。
        assert pipeline.get_library(assets["A"]).root == assets["A"]
    finally:
        allow_a_return.set()
        allow_b_return.set()
        first.join(2)
        second.join(2)
        monkeypatch.setattr(cardart, "_renderer", original_renderer)
        cardart.clear_cardart_caches()


def test_cardart_cache_key_ignores_temporary_unpack_paths(tmp_path):
    import json
    from client.gui import cardart

    keys = []
    for name in ("_MEI-a", "_MEI-b"):
        root = tmp_path / name
        root.mkdir()
        art_path = root / "a.png"
        art_path.write_bytes(b"same image")
        payload = {
            "_base_dir": str(root),
            "artwork": {"images": [{"path": str(art_path), "scale": 1.0}]},
        }
        keys.append(cardart._card_cache_key(
            json.dumps(payload, sort_keys=True), "{}", "config", str(art_path),
            "resources", str(root), height=256))
    assert keys[0] == keys[1]


def test_renderer_digests_ignore_root_and_mtime(tmp_path):
    from client.gui import cardart

    roots = [tmp_path / "_MEI-a", tmp_path / "_MEI-b"]
    for index, root in enumerate(roots):
        resource = root / "assets" / "frames" / "nested" / "frame.png"
        resource.parent.mkdir(parents=True)
        resource.write_bytes(b"frame")
        source = root / "bwpdiy" / "render" / "pipeline.py"
        source.parent.mkdir(parents=True)
        source.write_bytes(b"render")
        timestamp = 1_700_000_000_000_000_000 + index * 1_000_000
        os.utime(resource, ns=(timestamp, timestamp))
        os.utime(source, ns=(timestamp, timestamp))

    first_resources = cardart._renderer_resources(roots[0] / "assets")
    first_source = cardart._renderer_source_digest(roots[0] / "assets")
    assert cardart._renderer_resources(roots[1] / "assets") == first_resources
    assert cardart._renderer_source_digest(roots[1] / "assets") == first_source

    changed = roots[1] / "assets" / "frames" / "nested" / "frame.png"
    changed.write_bytes(b"framE")
    assert cardart._renderer_resources(roots[1] / "assets") != first_resources


def test_cardart_cache_key_ignores_renderer_version(tmp_path, monkeypatch):
    from client.gui import cardart

    cardart._renderer(str(cardart.portrait.bwpdiy_root().resolve()))
    import bwpdiy

    art_path = tmp_path / "art.png"
    art_path.write_bytes(b"art")
    monkeypatch.setattr(bwpdiy, "__version__", "test-v1")
    first = cardart._card_cache_key(
        "{}", "{}", "config", str(art_path), "resources", "root", {}, 256)
    monkeypatch.setattr(bwpdiy, "__version__", "test-v2")
    second = cardart._card_cache_key(
        "{}", "{}", "config", str(art_path), "resources", "root", {}, 256)
    assert first == second


def test_cardart_card_renderer_resources_change_cache_key(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    resources = iter(("resources-a", "resources-b"))
    monkeypatch.setattr(cardart, "_card_renderer_resources",
                        lambda *_args, **_kwargs: next(resources), raising=False)
    keys = []
    monkeypatch.setattr(cardart, "_cached_card_pixmap",
                        lambda key, *_args, **_kwargs: keys.append(key))
    for _ in range(2):
        cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert len(keys) == 2 and keys[0] != keys[1]


def test_cardart_source_digest_tracks_render_python_only(tmp_path):
    from client.gui import cardart

    assets = tmp_path / "assets"
    pipeline = assets.parent / "bwpdiy" / "render" / "pipeline.py"
    pipeline.parent.mkdir(parents=True)
    editor = assets / "editor.html"
    assets.mkdir()
    pipeline.write_text("A", encoding="utf-8")
    editor.write_text("A", encoding="utf-8")
    first = cardart._renderer_source_digest(assets)
    pipeline.write_text("B", encoding="utf-8")
    second = cardart._renderer_source_digest(assets)
    assert second != first
    editor.write_text("B", encoding="utf-8")
    assert cardart._renderer_source_digest(assets) == second


def test_cardart_global_layout_content_changes_cache_key(qapp, tmp_path, monkeypatch):
    import json
    from pathlib import Path
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    root_text = str(portrait.bwpdiy_root().resolve())
    original_renderer = cardart._renderer
    real_assets, library, _render = original_renderer(root_text)
    from bwpdiy.render.layout import load_layouts

    assets = tmp_path / "renderer-assets"
    assets.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "home"))
    global_layout = tmp_path / "home" / ".bwpdiy" / "layout.json"
    global_layout.parent.mkdir(parents=True)
    layouts = load_layouts(real_assets)
    contents = json.dumps(layouts, ensure_ascii=False)
    (assets / "layout.json").write_text(contents, encoding="utf-8")
    global_layout.write_text(contents, encoding="utf-8")
    original_x = layouts["法术"]["elements"]["name"]["pos"][0]

    def render(payload, assets_dir, layout):
        if layout is None:
            layout = load_layouts(assets_dir)[payload["type"]]
        current_x = layout["elements"]["name"]["pos"][0]
        color = "#336699" if current_x == original_x else "#993366"
        return Image.new("RGBA", (16, 16), color)

    monkeypatch.setattr(cardart, "_renderer", lambda _root: (assets, library, render))
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None
    layouts["法术"]["elements"]["name"]["pos"][0] = original_x + 1
    global_layout.write_text(json.dumps(layouts, ensure_ascii=False), encoding="utf-8")
    second = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert second is not None and second.toImage() != first.toImage()
    assert len(list(cache_dir.glob("*.png"))) == 1
    monkeypatch.setattr(cardart, "_renderer", original_renderer)
    cardart.clear_cardart_caches()


def test_cardart_truncated_disk_png_is_regenerated(qapp, tmp_path):
    from PySide6.QtGui import QPixmap
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    assert cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    png_path = next(cache_dir.glob("*.png"))
    contents = png_path.read_bytes()
    png_path.write_bytes(contents[:len(contents) // 2])
    cardart.clear_cardart_caches()
    regenerated = cardart.card_pixmap(
        cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert regenerated is not None and not regenerated.isNull()
    assert not QPixmap(str(png_path)).isNull()
    assert len(list(cache_dir.glob("*.png"))) == 1
    assert not list(cache_dir.glob("*.tmp"))
    cardart.clear_cardart_caches()


def test_entity_source_only_invalidates_entity_cache(qapp, tmp_path):
    from client.gui import cardart

    assets = tmp_path / "assets"
    source = assets.parent / "bwpdiy" / "render" / "entity.py"
    source.parent.mkdir(parents=True)
    source.write_text("A", encoding="utf-8")
    first = cardart._renderer_resources(assets)
    first_entity = cardart._entity_renderer_resources(assets)
    source.write_text("B", encoding="utf-8")
    assert cardart._renderer_resources(assets) == first
    assert cardart._entity_renderer_resources(assets) != first_entity


def test_renderer_resources_track_bitmap_numbers_and_badges(tmp_path):
    from pathlib import Path
    from client.gui import cardart

    assets = tmp_path / "assets"
    for relative in ("numbers/white_0.png", "badges/已展示.png"):
        path = assets / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(relative.encode("utf-8"))
    tracked = {Path(item[0]).relative_to(assets).as_posix()
               for item in cardart._renderer_resource_fingerprint(assets)}
    assert {"numbers/white_0.png", "badges/已展示.png"} <= tracked


def test_card_pixmap_passes_burst_to_render_payload(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    seen = {}
    monkeypatch.setattr(
        cardart, "_cached_card_pixmap",
        lambda _key, payload, _layout, _root, *_args, **_kwargs:
        seen.update(json.loads(payload)))
    cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir,
                        burst=2)
    assert seen["burst"] == 2


def test_unleveled_entity_art_ignores_all_stat_badges(qapp, tmp_path):
    from client.gui import cardart

    _external_library(
        tmp_path,
        "id: 100101\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n",
    )
    definition = factories.shiki(100101, power=3, health=4)
    database = factories.db_of([definition], [])

    def render(**stats):
        values = dict(id=100101, awakened=None, level=0, eff_power=3,
                      combat_power=0, health=4, shield=0, ext={})
        values.update(stats)
        pixmap = cardart.entity_pixmap(
            SimpleNamespace(**values), database, library_dir=tmp_path / "library")
        assert pixmap is not None
        return pixmap.toImage()

    assert render() == render(eff_power=99, combat_power=7, health=88, shield=6)


def test_cardart_renderer_resources_change_cache_key(qapp, tmp_path, monkeypatch):
    from pathlib import Path
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    root_text = str(portrait.bwpdiy_root().resolve())
    original_renderer = cardart._renderer
    real_assets, library, _render = original_renderer(root_text)
    assets = tmp_path / "resource-assets"
    resource = assets / "frames" / "test.txt"
    resource.parent.mkdir(parents=True)
    resource.write_text("A", encoding="utf-8")

    def render(_payload, assets_dir, layout):
        del layout
        contents = (assets_dir / "frames" / "test.txt").read_text(encoding="utf-8")
        return Image.new("RGBA", (16, 16), "#336699" if contents == "A" else "#993366")

    monkeypatch.setattr(cardart, "_renderer", lambda _root: (assets, library, render))
    original_read_bytes = Path.read_bytes
    resource_reads = []

    def counted_read_bytes(path):
        if path == resource:
            resource_reads.append(path)
        return original_read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", counted_read_bytes)
    first = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert first is not None
    assert cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir) is first
    assert len(resource_reads) == 2  # 每次调用重新校验内容，防止同元数据陈旧缓存
    resource.write_text("B", encoding="utf-8")
    second = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert second is not None and second.toImage() != first.toImage()
    assert len(resource_reads) == 3
    assert cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir) is second
    assert len(resource_reads) == 4
    assert len(list(cache_dir.glob("*.png"))) == 1
    monkeypatch.setattr(cardart, "_renderer", original_renderer)
    cardart.clear_cardart_caches()


@pytest.mark.parametrize("layout", [
    {"elements": {f"extra_{i}": {} for i in range(65)}},
    {"elements": {"faction": {"size": 513}}},
    {"elements": {"faction": {"size": [513, 32]}}},
], ids=["element-count", "scalar-size", "list-size"])
def test_cardart_layout_has_render_resource_budget(layout):
    from client.gui import cardart

    with pytest.raises(ValueError):
        cardart._validate_layout(layout)


@pytest.mark.parametrize("layout", [
    {"elements": {"name": {"font_size": 0}}},
    {"text_regions": {"desc": {"font_range": [300, 10]}}},
    {"text_regions": {"desc": {"font_range": [10, 20]}}},
    {"text_regions": {"desc": {"icon_scale": 17}}},
    {"elements": {"name": {"pos": [5000, 0]}}},
    {"elements": {"name": {"pos": [float("inf"), 0]}}},
], ids=["font-size", "font-range-limit", "font-range-order", "icon-scale", "size", "finite"])
def test_cardart_rejects_unsafe_layout(qapp, tmp_path, monkeypatch, layout):
    import yaml
    from client.gui import cardart

    cdef, database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cardart.clear_cardart_caches()
    root_text = str(portrait.bwpdiy_root().resolve())
    original_renderer = cardart._renderer
    real_assets, library, _render = original_renderer(root_text)

    def render(_payload, _assets, layout):
        del layout
        return Image.new("RGBA", (16, 16), "#336699")

    monkeypatch.setattr(cardart, "_renderer",
                        lambda _root: (real_assets, library, render))
    config_path = library_dir / "项目" / "cards" / f"{cdef.id}@{cdef.version}.yaml"
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["layout"] = layout
    config_path.write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    pixmap = cardart.card_pixmap(cdef, database, library_dir=library_dir, cache_dir=cache_dir)
    assert pixmap is not None and not pixmap.isNull()
    assert not list(cache_dir.glob("*.png"))
    monkeypatch.setattr(cardart, "_renderer", original_renderer)
    cardart.clear_cardart_caches()


def test_portrait_snapshot_changes_and_failure_are_not_cached(qapp, tmp_path, monkeypatch):
    library_dir = tmp_path / "library"
    definition = SimpleNamespace(id=987654, name="测试", faction="苍叶", version=20260720)
    seen = []

    class Library:
        def artwork(self, path, rotate=0):
            with Image.open(path) as image:
                return image.size, image.convert("RGBA")

    def render(_lib, _elem, art, faction, scale, faction_style, width=None, height=None):
        del scale, faction, faction_style
        if art is None:
            seen.append(None)
            return Image.new("RGBA", (4, 4), "#112233")
        seen.append(art["offset_x"])
        if art["offset_x"]:
            return Image.new("RGBA", (4, 4), "#993366")
        with Image.open(art["path"]) as image:
            return image.convert("RGBA").resize((4, 4))

    monkeypatch.setattr(portrait, "_renderer",
                        lambda _root: (tmp_path, Library(), {"back_size": 8}, render))
    portrait._portrait_pixmap.cache_clear()
    empty = portrait.shikigami_portrait(definition, size=4, root=tmp_path, library_dir=library_dir)
    assert empty.toImage().pixelColor(1, 1).name() == "#112233"
    assert seen[0] is None
    _external_library(
        tmp_path,
        "id: 987654\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n"
        "portrait:\n  offset_x: 0\n  scale: 1\n  rotate: 0\n",
    )
    first = portrait.shikigami_portrait(definition, size=4, root=tmp_path, library_dir=library_dir)
    assert first.toImage() != empty.toImage()

    config_path = library_dir / "项目" / "shikigami" / "test.yaml"
    config_path.write_text(
        "id: 987654\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n"
        "portrait:\n  offset_x: 1\n  scale: 1\n  rotate: 0\n",
        encoding="utf-8")
    second = portrait.shikigami_portrait(definition, size=4, root=tmp_path, library_dir=library_dir)
    assert second.toImage() != first.toImage()
    assert seen[-1] == 1

    config_path.write_text(
        "id: 987654\nname: 测试\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n"
        "portrait:\n  offset_x: 0\n  scale: 1\n  rotate: 0\n",
        encoding="utf-8")
    Image.new("RGBA", (3, 3), "#229955").save(library_dir / "项目" / "images" / "art.png")
    third = portrait.shikigami_portrait(definition, size=4, root=tmp_path, library_dir=library_dir)
    assert third.toImage() != second.toImage()
    assert third.toImage().pixelColor(1, 1).name() == "#229955"
    portrait._portrait_pixmap.cache_clear()


def test_frozen_onedir_resources_use_meipass_internal_root(tmp_path, monkeypatch):
    internal = tmp_path / "BWPro-v0.4.1" / "_internal"
    (internal / "assets" / "frames").mkdir(parents=True)
    (internal / "library").mkdir()
    monkeypatch.setattr(portrait.sys, "_MEIPASS", str(internal), raising=False)
    monkeypatch.delenv("BWP_DIY_ROOT", raising=False)
    monkeypatch.delenv("BWP_DIY_LIBRARY", raising=False)

    assert portrait.resource_root() == internal
    assert portrait.bwpdiy_root() == internal
    assert portrait.library_root() == internal / "library"


def test_bwpdiy_project_assets_precede_sibling_checkout(tmp_path, monkeypatch):
    project = tmp_path / "BWPro"
    source = project / "client" / "gui" / "portrait.py"
    source.parent.mkdir(parents=True)
    (project / "assets" / "frames").mkdir(parents=True)
    sibling = tmp_path / "BWPDIY"
    (sibling / "assets").mkdir(parents=True)
    monkeypatch.setattr(portrait, "__file__", str(source))
    monkeypatch.delenv("BWP_DIY_ROOT", raising=False)

    assert portrait.bwpdiy_root() == project


def test_bwpdiy_worktree_root_and_environment_priority(tmp_path, monkeypatch):
    source = (tmp_path / "BWPro" / ".worktrees" / "feature" /
              "client" / "gui" / "portrait.py")
    source.parent.mkdir(parents=True)
    diy_root = tmp_path / "BWPDIY"
    (diy_root / "assets").mkdir(parents=True)
    monkeypatch.setattr(portrait, "__file__", str(source))
    monkeypatch.delenv("BWP_DIY_ROOT", raising=False)
    assert portrait.bwpdiy_root() == diy_root

    configured = tmp_path / "configured-diy"
    monkeypatch.setenv("BWP_DIY_ROOT", str(configured))
    assert portrait.bwpdiy_root() == configured


def test_cardart_render_failure_log_skips_transparent_placeholder(
        qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    cdef, database, _library_dir, cache_dir = _cardart_cache_case(tmp_path)
    calls = []
    monkeypatch.setattr(cardart, "log_render_failure",
                        lambda *args, **kwargs: calls.append((args, kwargs)), raising=False)
    cardart.clear_cardart_caches()
    pixmap = cardart.card_pixmap(
        cdef, database, library_dir=tmp_path / "empty-library", cache_dir=cache_dir)
    assert pixmap is not None and not pixmap.isNull()
    assert calls == []
    cardart.clear_cardart_caches()


def test_cardart_render_failure_log_malformed_yaml_has_config_path(tmp_path, caplog):
    import logging
    from client.gui import cardart
    from client.gui.renderlog import clear_render_log_dedup

    library_dir = tmp_path / "library"
    config_path = library_dir / "项目" / "cards" / "broken.yaml"
    config_path.parent.mkdir(parents=True)
    config_path.write_text("invalid: [", encoding="utf-8")
    clear_render_log_dedup()
    try:
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            entries = cardart._card_config_index(
                str(library_dir), ((str(config_path), 0, 10, "unused"),))
        assert entries == ()
        assert str(config_path) in caplog.text
    finally:
        clear_render_log_dedup()


@pytest.mark.parametrize("cache_kind", ["card", "entity"])
def test_cardart_cache_io_failure_log_has_direction_and_context(
        qapp, tmp_path, monkeypatch, caplog, cache_kind):
    import json
    import logging
    from pathlib import Path
    from client.gui import cardart

    cdef, _database, library_dir, cache_dir = _cardart_cache_case(tmp_path)
    cache_path = cache_dir / f"{cache_kind}-write-failure.png"
    root_text = str(portrait.bwpdiy_root().resolve())
    original_renderer = cardart._renderer
    original_renderer(root_text)
    from bwpdiy.render import entity as entity_renderer
    renders = []

    def render_card(_payload, _assets, layout, **_options):
        assert layout == {}
        renders.append("card")
        return Image.new("RGBA", (8, 8), "white")

    def render_entity(_payload, _state, _assets, layout=None, **_options):
        assert layout == {}
        renders.append("entity")
        return Image.new("RGBA", (8, 8), "white")

    real_qimage = cardart.QImage

    def fail_cache_read(*args, **kwargs):
        if args and args[0] == str(cache_path):
            raise PermissionError("cache denied")
        return real_qimage(*args, **kwargs)

    def fail_replace(source, target):
        source = Path(source)
        assert source.parent == cache_dir and source.suffix == ".tmp"
        assert Path(target) == cache_path
        raise OSError("cache denied")

    def renderer(_root):
        return tmp_path, None, render_card

    renderer.cache_clear = original_renderer.cache_clear
    monkeypatch.setattr(cardart, "_renderer", renderer)
    monkeypatch.setattr(cardart, "_asset_library", lambda _assets: None)
    monkeypatch.setattr(cardart, "_install_render_compat", lambda: None)
    monkeypatch.setattr(entity_renderer, "render_entity", render_entity)
    monkeypatch.setattr(cardart, "QImage", fail_cache_read)
    monkeypatch.setattr(cardart.os, "replace", fail_replace)
    cardart.clear_cardart_caches()
    payload = {
        "name": "写失败", "_placeholder_color": "#26221c",
        "artwork": {"images": [{"path": cardart._TRANSPARENT_ART}]},
    }
    payload_json = json.dumps(payload)
    if cache_kind == "card":
        expected_id = cdef.id
        expected_config = str(library_dir / "项目" / "cards" /
                              f"{cdef.id}@{cdef.version}.yaml")
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            result = cardart._cached_card_pixmap(
                str(cache_path), payload_json, "{}", root_text,
                entity=expected_id, config_path=expected_config)
    else:
        expected_id = cdef.shikigami
        expected_config = "-"
        state_json = json.dumps({"level": 0, "art_scale": 1})
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            result = cardart._cached_static_entity_pixmap(
                str(cache_path), payload_json, state_json, "{}", root_text,
                entity=expected_id, config_path=expected_config)

    assert result is not None and not result.isNull()
    assert (result.width(), result.height()) == (8, 8)
    assert result.pixelColor(0, 0).alpha() == 255
    assert renders == [cache_kind]
    assert not cache_path.exists()
    assert not list(cache_dir.glob("*.tmp"))
    assert "渲染失败" not in caplog.text
    for expected in (
            "缓存失败", f"kind={cache_kind}-cache", f"id={expected_id}",
            f"root={root_text}", f"config={expected_config}",
            "direction=read", "direction=write"):
        assert expected in caplog.text
    cardart.clear_cardart_caches()


def test_cardart_null_pixmap_retry_with_same_cache_arguments(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    rendered = QPixmap(8, 8)
    rendered.fill(Qt.white)
    results = iter((QPixmap(), rendered))
    calls = []

    def render(*args):
        calls.append(args)
        return next(results)

    monkeypatch.setattr(cardart, "_render_card_pixmap", render)
    cardart._cached_runtime_card_pixmap.cache_clear()
    args = (str(tmp_path / "runtime-key"), "{}", "{}", str(tmp_path / "BWPDIY"))
    first = cardart._cached_runtime_card_pixmap(*args)
    second = cardart._cached_runtime_card_pixmap(*args)
    assert first is None
    assert second is rendered
    assert len(calls) == 2
    cardart._cached_runtime_card_pixmap.cache_clear()


def test_card_widget_right_click_has_independent_detail_signal(qapp):
    from PySide6.QtTest import QTest
    from client.gui.widgets import CardWidget
    from tests import factories as F

    widget = CardWidget(F.card(10010101))
    left, right = [], []
    widget.clicked.connect(left.append)
    widget.detail_clicked.connect(right.append)
    QTest.mouseClick(widget, Qt.RightButton)
    assert left == [] and right == [widget.cdef]
    QTest.mouseClick(widget, Qt.LeftButton)
    assert left == [widget.cdef] and len(right) == 1
    widget.close()
