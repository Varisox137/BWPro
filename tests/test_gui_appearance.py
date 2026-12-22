"""卡牌本机外观偏好、牌框切换与紧凑选择弹窗测试。"""
import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from client.gui.card_appearance import (
    card_appearance, load_card_appearances, save_card_appearance,
    save_shikigami_appearance, shikigami_appearance,
)


@pytest.fixture(scope="module")
def qapp():
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


def test_library_config_ids_match_engine_names(gdb):
    from pathlib import Path
    import yaml

    by_name = {}
    for definition in (*gdb.cards.values(), *gdb.shikigami.values()):
        by_name.setdefault(definition.name, set()).add(str(definition.id))
    for path in Path("library").glob("*/*/*.yaml"):
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(config, dict) and config.get("name") in by_name:
            assert str(config.get("id")) in by_name[config["name"]], path


def test_appearance_store_is_sparse_and_validated(tmp_path):
    path = tmp_path / "appearance.json"
    save_card_appearance(10010101, "blue", path=path)
    assert card_appearance(10010101, path) == {"frame_variant": "blue", "art_index": 0}
    assert json.loads(path.read_text(encoding="utf-8"))["cards"] == {
        "10010101": {"frame_variant": "blue", "art_index": 0},
    }
    save_card_appearance(10010101, "norm", path=path)
    assert load_card_appearances(path) == {}
    with pytest.raises(ValueError):
        save_card_appearance(10010101, "gold", path=path)
    with pytest.raises(ValueError):
        save_card_appearance(10010101, "blue", art_index=1, path=path)


def test_shikigami_appearance_shares_store_without_overwriting_cards(tmp_path):
    path = tmp_path / "appearance.json"
    save_card_appearance(10010101, "blue", path=path)
    save_shikigami_appearance(100101, "red", path=path)
    assert shikigami_appearance(100101, path) == {"frame_variant": "red", "art_index": 0}
    assert card_appearance(10010101, path)["frame_variant"] == "blue"
    save_shikigami_appearance(100101, "norm", path=path)
    assert shikigami_appearance(100101, path)["frame_variant"] == "norm"
    assert card_appearance(10010101, path)["frame_variant"] == "blue"


def test_appearance_store_ignores_corrupt_and_invalid_entries(tmp_path):
    path = tmp_path / "appearance.json"
    path.write_text("not json", encoding="utf-8")
    assert load_card_appearances(path) == {}
    path.write_text(json.dumps({"version": 1, "cards": {
        "10010101": {"frame_variant": "gold", "art_index": 0},
        "10010102": {"frame_variant": "red", "art_index": 1},
        "10010103": {"frame_variant": "black", "art_index": 0},
        "10010104": {"frame_variant": [], "art_index": 0},
    }}), encoding="utf-8")
    assert load_card_appearances(path) == {
        "10010103": {"frame_variant": "black", "art_index": 0},
    }
    assert card_appearance(10010101, path) == {"frame_variant": "norm", "art_index": 0}


def test_cardart_uses_current_appearance_for_payload_and_layout(
        qapp, tmp_path, monkeypatch):
    from PIL import Image
    import yaml
    from client.gui import cardart
    from tests import factories

    cdef = factories.card(10010101)
    database = factories.db_of([factories.shiki(100101)], [cdef])
    library_dir = tmp_path / "library"
    cards_dir = library_dir / "项目" / "cards"
    images_dir = library_dir / "项目" / "images"
    cards_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)
    Image.new("RGBA", (8, 8), "#336699").save(images_dir / "art.png")
    config_path = cards_dir / f"{cdef.id}@{cdef.version}.yaml"
    config_path.write_text(yaml.safe_dump({
        "id": str(cdef.id), "name": cdef.name, "version_date": str(cdef.version),
        "frame_variant": "norm", "artwork": {"images": [{"path": "art.png"}]},
    }), encoding="utf-8")
    monkeypatch.setattr(cardart, "definition_appearance",
                        lambda _definition: {"frame_variant": "black", "art_index": 0})
    seen = {}
    monkeypatch.setattr(cardart, "_cached_card_pixmap",
                        lambda _key, payload, layout, *_args, **_kwargs: seen.update(
                            payload=json.loads(payload), layout=json.loads(layout)))
    cardart.card_pixmap(cdef, database, library_dir=library_dir,
                        cache_dir=tmp_path / "cache")
    assert seen["payload"]["frame_variant"] == "black"
    assert "frame_variants" not in seen["layout"]
    cardart.card_pixmap(cdef, database, library_dir=library_dir,
                        cache_dir=tmp_path / "cache", frame_variant="red")
    assert seen["payload"]["frame_variant"] == "red"
    monkeypatch.setattr(
        cardart, "definition_appearance",
        lambda definition: {"frame_variant": "blue" if definition.id == 100101 else "black",
                            "art_index": 0})
    cardart.card_pixmap(cdef, database, library_dir=library_dir,
                        cache_dir=tmp_path / "cache", appearance_source=100101)
    assert seen["payload"]["frame_variant"] == "blue"
    cardart.card_pixmap(cdef, database, library_dir=library_dir,
                        cache_dir=tmp_path / "cache", description_override="变为#hl派系")
    assert seen["payload"]["description"] == "变为#hl派系"


def test_prewarm_tracks_only_selected_appearance(tmp_path, monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace
    from PIL import Image
    import yaml
    from client.gui import prewarm
    from tests import factories

    cdef = factories.card(10010101)
    database = factories.db_of([factories.shiki(100101)], [cdef])
    library_dir = tmp_path / "library"
    cards_dir = library_dir / "项目" / "cards"
    images_dir = library_dir / "项目" / "images"
    cards_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)
    Image.new("RGBA", (8, 8), "#336699").save(images_dir / "art.png")
    (cards_dir / f"{cdef.id}@{cdef.version}.yaml").write_text(yaml.safe_dump({
        "id": str(cdef.id), "name": cdef.name, "version_date": str(cdef.version),
        "artwork": {"images": [{"path": "art.png"}]},
    }), encoding="utf-8")
    monkeypatch.setattr(prewarm.cardart, "_renderer",
                        lambda root: (Path(root), None, None))
    monkeypatch.setattr(prewarm.cardart, "_card_renderer_resources", lambda *_args: "card")
    monkeypatch.setattr(prewarm.cardart, "_entity_renderer_resources", lambda *_args: "entity")
    monkeypatch.setattr(prewarm, "definition_appearance",
                        lambda _definition: {"frame_variant": "red", "art_index": 0})
    calls = []
    monkeypatch.setattr(prewarm, "card_pixmap",
                        lambda definition, *_args, **_kwargs: (
                            calls.append(definition.id) or SimpleNamespace(isNull=lambda: False)))
    cache_dir = tmp_path / "cache"
    list(prewarm.prewarm_iter(database, library_dir=library_dir, cache_dir=cache_dir))
    manifest = json.loads((cache_dir / prewarm.MANIFEST_NAME).read_text(encoding="utf-8"))
    assert calls == [cdef.id]
    assert manifest["entries"][0]["appearance"] == {"frame_variant": "red", "art_index": 0}


def test_card_widget_passes_frame_variant_override(qapp, db, monkeypatch):
    from client.gui.widgets import CardWidget

    seen = {}
    monkeypatch.setattr("client.gui.widgets.card_pixmap",
                        lambda *_args, **kwargs: seen.update(kwargs))
    widget = CardWidget(db.cards[10010101], db=db, frame_variant="red")
    assert seen["frame_variant"] == "red"
    widget.close()


def test_appearance_dialog_menu_frame_order_back_and_confirm(qapp, db, monkeypatch):
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QDialog
    from client.gui.appearance import CardAppearanceDialog

    monkeypatch.setattr("client.gui.widgets.card_pixmap",
                        lambda *_args, **_kwargs: QPixmap(263, 512))
    monkeypatch.setattr("client.gui.appearance.definition_appearance",
                        lambda _definition: {"frame_variant": "norm", "art_index": 0})
    saved = []
    monkeypatch.setattr("client.gui.appearance.save_card_appearance",
                        lambda *args, **kwargs: saved.append((args, kwargs)))
    dialog = CardAppearanceDialog(db.cards[10010101], db)
    assert dialog.selected_frame == "norm"
    assert dialog.mode_button.text() == "异画"
    assert dialog.frame_button.text() == "牌框"
    assert not dialog.frame_button.isHidden()
    assert dialog.choice_view is None
    assert not dialog.mode_button.isEnabled()  # 异画仅预留

    dialog.frame_button.click()
    assert dialog.mode_button.text() == "返回"
    assert dialog.mode_button.isEnabled()
    assert dialog.frame_button.isHidden()
    assert dialog.width() >= dialog.choice_view.widget().sizeHint().width()
    assert list(dialog.choice_view.option_buttons) == ["norm", "black", "blue", "red"]
    assert dialog.choice_view.option_widgets[2]._art_options["frame_variant"] == "blue"
    assert saved == []
    dialog.choice_view.select("blue")
    assert not dialog.choice_view.option_buttons["blue"].isHidden()
    assert dialog.choice_view.option_buttons["blue"].text() == "选择"
    assert dialog.choice_view.option_buttons["blue"].objectName() == "dialogButton"
    dialog.choice_view.confirm()
    assert saved == [((10010101, "blue"), {})]
    assert dialog.result() == QDialog.Accepted
    dialog.close()

    cancelled = CardAppearanceDialog(db.cards[10010101], db)
    cancelled.frame_button.click()
    cancelled.mode_button.click()
    assert cancelled.choice_view is None and cancelled.mode_button.text() == "异画"
    cancelled.frame_button.click()
    cancelled.choice_view.select("red")
    cancelled.reject()
    assert len(saved) == 1
    cancelled.close()


def test_codex_left_click_detail_and_right_click_appearance(qapp, db, monkeypatch):
    from PySide6.QtWidgets import QDialog
    from client.gui.codex import ShikigamiCodexView

    view = ShikigamiCodexView(db)
    view.show_shikigami_cards()
    opened = []

    class Appearance:
        def __init__(self, cdef, *_args):
            self.cdef = cdef

        def exec(self):
            opened.append(("appearance", self.cdef))
            return QDialog.Accepted

    class Detail:
        def __init__(self, cdef, *_args):
            self.cdef = cdef

        def exec(self):
            opened.append(("detail", self.cdef))
            return QDialog.Rejected

    monkeypatch.setattr("client.gui.codex.CardAppearanceDialog", Appearance)
    monkeypatch.setattr("client.gui.codex.CardDetailDialog", Detail)
    widget = view.card_widgets[0]
    widget.clicked.emit(widget.cdef)
    widget.detail_clicked.emit(widget.cdef)
    assert opened == [("detail", widget.cdef), ("appearance", widget.cdef)]
    view.close()


def test_codex_overview_has_no_right_click_appearance(qapp, db, monkeypatch):
    from client.gui.codex import ShikigamiCodexView

    view = ShikigamiCodexView(db)
    view.show()
    qapp.processEvents()
    opened = []

    class Appearance:
        def __init__(self, *_args):
            opened.append("appearance")

        def exec(self):
            return 0

    monkeypatch.setattr("client.gui.codex.CardAppearanceDialog", Appearance)
    view.overview_card.detail_clicked.emit(view.overview_card.cdef)
    assert opened == []
    view.overview_card.clicked.emit(view.overview_card.cdef)
    assert view.stack.currentWidget() is view.home_page
    view.close()


def test_choice_selection_preserves_size_without_yellow_glow(qapp, db, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect
    from client.gui.widgets import CardChoiceView

    monkeypatch.setattr("client.gui.widgets.card_pixmap",
                        lambda *_args, **_kwargs: QPixmap(263, 512))
    view = CardChoiceView([
        (0, db.cards[10010101], "一"), (1, db.cards[10010102], "二"),
    ], db=db)
    before_sizes = [card.size() for card in view.option_widgets]
    view.select(0)
    assert [card.size() for card in view.option_widgets] == before_sizes
    assert not view.option_buttons[0].isHidden()
    assert view.option_buttons[1].isHidden()
    assert not isinstance(view._wrappers[0].graphicsEffect(), QGraphicsDropShadowEffect)
    assert isinstance(view._wrappers[1].graphicsEffect(), QGraphicsOpacityEffect)
    assert view._wrappers[0].layout().spacing() <= 4
    assert view.minimumHeight() >= 475
    assert view.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    view.close()


def test_field_portrait_uses_runtime_durability(monkeypatch, gdb):
    from PIL import Image
    from bwpdiy.render import portrait as portrait_render
    from client.gui.cardart import field_pixmap
    from core.model import CardInstance, FieldState

    seen = {}

    def fake_render(lib, elem, art_ref, durability, durability_elem, **kwargs):
        seen.update(durability=durability, height=kwargs.get("height"))
        return Image.new("RGBA", (88, 88))

    monkeypatch.setattr(portrait_render, "render_field_portrait", fake_render)
    field = FieldState(card=CardInstance(uid=1, id=10030301), intensity=7)
    db = gdb.at_date(20200624)
    image = field_pixmap(field, db, height=88, image_only=True)
    assert image is not None and not image.isNull()
    assert seen == {"durability": 7, "height": 88}
    assert field_pixmap(field, db, height=88, image_only=True) is image

    field.intensity = 0
    zero = field_pixmap(field, db, height=88, image_only=True)
    assert zero is not None and not zero.isNull() and zero is not image
    assert seen == {"durability": 0, "height": 88}
    field.intensity = 7
    assert field_pixmap(field, db, height=88, image_only=True) is image


def test_field_portrait_component_options(monkeypatch, gdb):
    from PIL import Image
    from bwpdiy.render import portrait as portrait_render
    from client.gui.cardart import field_pixmap
    from core.model import CardInstance, FieldState

    seen = {}

    def fake_render(lib, elem, art_ref, durability, durability_elem, **kwargs):
        seen.update(glow=kwargs.get("glow"), with_icon=kwargs.get("with_icon"),
                    with_number=kwargs.get("with_number"))
        return Image.new("RGBA", (88, 88))

    monkeypatch.setattr(portrait_render, "render_field_portrait", fake_render)
    field = FieldState(card=CardInstance(uid=2, id=10030301), intensity=4)
    image = field_pixmap(field, gdb.at_date(20200624), height=88, image_only=True,
                         glow=False, with_icon=False, with_number=False)
    assert image is not None and not image.isNull()
    assert seen == {"glow": False, "with_icon": False, "with_number": False}



@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
def test_scrollbar_hover_uses_both_theme_palettes(qapp, theme, orientation):
    """全局滚动条在两种主题、两个方向都使用统一金色悬停反馈。"""
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QScrollBar
    from client.gui.app import THEMES, qss

    bar = QScrollBar(Qt.Horizontal if orientation == "horizontal" else Qt.Vertical)
    bar.setStyleSheet(qss(theme))
    bar.setRange(0, 100)
    bar.resize(120, 20) if orientation == "horizontal" else bar.resize(20, 120)
    bar.show()
    qapp.processEvents()
    point = QPoint(10, 10)
    QTest.mouseMove(bar, point)
    qapp.processEvents()
    image = bar.grab().toImage()
    expected = THEMES[theme]["gold"]
    assert any(image.pixelColor(x, y).name() == expected
               for x in range(image.width()) for y in range(image.height()))
    bar.close()



def test_saved_appearance_reaches_entity_renderers(qapp, gdb, monkeypatch):
    """衍生物回退基础式神框色，也可被自身及生成来源设置覆盖。"""
    import json
    from PySide6.QtGui import QImage
    from client.gui import cardart
    from client.gui.card_appearance import (
        save_card_appearance, save_shikigami_appearance,
    )
    from core.model import ShikigamiState

    seen = []

    def capture(_key, _payload, state, *_args, **_kwargs):
        seen.append(json.loads(state)["frame_variant"])
        return QImage(10, 10, QImage.Format_ARGB32)

    monkeypatch.setattr(cardart, "_cached_entity_pixmap", capture)
    derived = ShikigamiState(
        id=10011799, kind="transform", faction="无相", perm_faction="无相",
        level=1, home_slot=1, base_power=3, base_health=3, health=3,
        transform_owner=100117, ext={})
    save_shikigami_appearance(100117, "red")
    cardart.entity_pixmap(derived, gdb, image_only=True)
    assert seen[-1] == "red"  # 未单独设置时回退基础式神

    save_shikigami_appearance(10011799, "blue")
    cardart.entity_pixmap(derived, gdb, image_only=True)
    assert seen[-1] == "blue"  # 衍生物自身设置优先

    original = ShikigamiState(
        id=100101, kind="shikigami", faction="红莲", perm_faction="红莲",
        level=1, home_slot=1, base_power=3, base_health=4, health=4, ext={})
    save_card_appearance(10010101, "red")
    cardart.entity_pixmap(original, gdb, appearance_source=10010101, image_only=True)
    assert seen[-1] == "red"  # 生成来源进入小卡渲染负载
