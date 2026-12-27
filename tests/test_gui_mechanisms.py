"""详情弹窗的关键字/机制框渲染测试（QT_QPA_PLATFORM=offscreen）。"""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QLabel

from client.gui.details import ShikigamiDetailDialog
from client.gui.widgets import CardDetailDialog
from core.model import Ref
from tests import factories as F


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


def test_shikigami_form_detail_uses_current_faction_text(qapp, real_game, monkeypatch):
    """轮回之面在派系变化后显示对应派系的完整形态文本。"""
    from core.model import CardInstance

    game = real_game([100607, 100101, 100103, 100115], check_deck=False)
    shiki = game.current.shikigami[0]
    shiki.form = CardInstance(uid=10060706, id=10060706)
    shiki.faction = "红莲"
    seen = {}

    def capture(_cdef, _db, **kwargs):
        seen.update(kwargs)
        return QPixmap(20, 20)

    monkeypatch.setattr("client.gui.details.card_pixmap", capture)
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    text = seen.get("description_override", "")
    assert "红莲派系" in text and "获得1力量" in text
    assert "随机变为另一派系" in text
    dialog.close()


def test_other_form_detail_does_not_use_mask_faction_text(qapp, real_game, monkeypatch):
    """其他形态不得被面灵气的派系文本误覆写。"""
    from core.model import CardInstance

    game = real_game([100607, 100101, 100103, 100115], check_deck=False)
    shiki = game.current.shikigami[0]
    shiki.form = CardInstance(uid=10010151, id=10010151)
    shiki.faction = "红莲"
    seen = {}

    def capture(_cdef, _db, **kwargs):
        seen.update(kwargs)
        return QPixmap(20, 20)

    monkeypatch.setattr("client.gui.details.card_pixmap", capture)
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    assert "description_override" not in seen
    dialog.close()


def test_card_detail_renders_keyword_mechanisms(qapp):
    from client.gui.mechanisms import card_mechanisms

    cdef = F.card(10010101, text="[瞬发]。可以选择[爆能2]使用。")
    db = F.db_of([F.shiki(100101)], [cdef])
    mechanisms = card_mechanisms(cdef, runtime={"keywords": ["瞬发"]})
    assert [mechanism["name"] for mechanism in mechanisms] == ["瞬发", "爆能"]
    dialog = CardDetailDialog(cdef, db, runtime={"keywords": ["瞬发"]})
    assert dialog.mechanism_panel is not None
    assert len(dialog.mechanism_labels) == 2
    assert all(not label.pixmap().isNull() for label in dialog.mechanism_labels)
    dialog.close()


def test_card_detail_renders_quoted_references_in_source_order(qapp):
    from types import SimpleNamespace
    from client.gui.mechanisms import card_mechanisms

    source = F.card(
        10010101, text="[瞬发]，获得‘黄金羽’并结附‘梦魇’，再次获得‘黄金羽’。")
    golden = F.card(10010151, name="黄金羽", token=True, text="黄金羽原文")
    db = F.db_of([F.shiki(100101)], [source, golden])
    db.invocations["梦魇"] = SimpleNamespace(text="梦魇原文")

    mechanisms = card_mechanisms(source, db=db)
    assert [item["name"] for item in mechanisms] == ["瞬发", "黄金羽", "梦魇"]
    assert [item["frame"] for item in mechanisms] == ["skill", "skill", "invocation"]
    assert mechanisms[1]["text"] == "黄金羽原文"
    assert mechanisms[2]["text"] == "梦魇原文"

    dialog = CardDetailDialog(source, db)
    assert dialog.mechanism_panel is not None
    assert len(dialog.mechanism_labels) == 3
    dialog.close()


def test_card_references_expand_only_token_families_without_recursion(qapp):
    from client.gui.mechanisms import card_mechanisms

    source = F.card(10010101, text="完成‘委托’，忽略‘未知’。")
    first = F.card(10010151, name="委托·壹", token=True, text="[迅捷]。委托一")
    second = F.card(10010152, name="委托·贰", token=True, text="委托二")
    normal = F.card(10010102, name="委托·普通", text="普通牌不参与族名展开")
    db = F.db_of([F.shiki(100101)], [source, normal, second, first])

    mechanisms = card_mechanisms(source, db=db)
    assert [item["name"] for item in mechanisms] == ["委托·壹", "委托·贰"]
    assert [item["text"] for item in mechanisms] == ["[迅捷]。委托一", "委托二"]


def test_shikigami_mechanisms_include_main_and_form_quoted_invocations(qapp):
    from types import SimpleNamespace
    from client.gui.mechanisms import shikigami_mechanisms
    from core.model import CardInstance

    db = F.base_db()
    game = F.mk_game(db)
    db.shikigami[100101].text = "结附‘主卡灵咒’。"
    for name in ("主卡灵咒", "形态灵咒"):
        db.invocations[name] = SimpleNamespace(text=f"{name}原文")
    form = F.card(10010151, card_type="form", token=True, form_power=1, form_health=1,
                  text="结附‘形态灵咒’。")
    db.cards[form.id] = form
    game.current.shikigami[0].form = CardInstance(uid=999, id=form.id)

    mechanisms = shikigami_mechanisms(game, Ref(player=0, shikigami=0))
    by_name = {item["name"]: item for item in mechanisms}
    assert by_name["主卡灵咒"]["frame"] == "invocation"
    assert by_name["形态灵咒"]["frame"] == "invocation"


def test_card_mechanisms_use_yaml_text_and_first_occurrence_order(qapp, monkeypatch):
    from client.gui.mechanisms import card_mechanisms

    cdef = F.card(10010101, text="[贯通][瞬发][贯通][连击]")
    db = F.db_of([F.shiki(100101)], [cdef])
    mechanisms = card_mechanisms(cdef, runtime={"keywords": ["瞬发"]})
    assert [item["name"] for item in mechanisms] == ["贯通", "瞬发", "连击"]
    assert mechanisms[1]["text"] == "每回合使用的第一张[[瞬发]]牌不消耗鬼火。"
    assert mechanisms[0]["frame"] == "skill"
    assert mechanisms[0]["badge"] is None
    assert mechanisms[0]["version_date"] == "20191212"

    rendered = []
    monkeypatch.setattr(
        "client.gui.mechanisms._mechanism_pixmap",
        lambda name, _frame, text, _root, chars_per_line=None, font_scale=1.0, badge=None:
        rendered.append((name, text)) or QPixmap(360, 220))
    dialog = CardDetailDialog(cdef, db, runtime={"keywords": ["瞬发"]})
    # 默认 12 字/行只渲染一次，显示时整体缩放，顺序保持不变。
    assert [name for name, _text in rendered] == ["贯通", "瞬发", "连击"]
    assert rendered[1][1] == "每回合使用的第一张[[瞬发]]牌不消耗鬼火。"
    dialog.show()
    qapp.processEvents()
    assert all(label.pixmap().width() <= dialog.mechanism_panel.viewport().width()
               for label in dialog.mechanism_labels)
    dialog.close()


def test_card_detail_uses_native_art_and_aligned_scrollable_mechanisms(qapp, monkeypatch):
    mechanism_args = []
    art_calls = []

    def fake_mechanism_pixmap(_name, _frame, _text, _root, chars_per_line=None,
                              font_scale=1.0, badge=None):
        mechanism_args.append((chars_per_line, font_scale))
        return QPixmap(360, 220)

    def fake_card_pixmap(_cdef, _db, **kwargs):
        art_calls.append(kwargs)
        return QPixmap(263, 512)

    monkeypatch.setattr("client.gui.mechanisms._mechanism_pixmap", fake_mechanism_pixmap)
    monkeypatch.setattr("client.gui.widgets.card_pixmap", fake_card_pixmap)
    cdef = F.card(10010101, text="[瞬发][爆能2][贯通][连击][暴击][吸血]")
    db = F.db_of([F.shiki(100101)], [cdef])
    dialog = CardDetailDialog(cdef, db)
    assert dialog.detail_top.itemAt(0).widget() is dialog.card_widget
    assert dialog.detail_top.itemAt(1).widget() is dialog.mechanism_panel
    assert dialog.detail_top.spacing() == 12
    assert dialog.sizeHint().width() <= 640
    assert art_calls and all(call["height"] == 512 for call in art_calls)
    assert mechanism_args and all(args[0] == 12 and 0 < args[1] <= 1.0 for args in mechanism_args)
    assert dialog.minimumHeight() == 0
    dialog.resize(1000, 800)
    dialog.show()
    qapp.processEvents()
    assert dialog.card_widget.height() >= 500
    assert dialog.card_widget.width() == dialog.mechanism_panel.width()
    assert dialog.card_widget.art_width == 263
    displayed = dialog.card_widget.art_label.pixmap()
    assert displayed.width() / displayed.height() == pytest.approx(263 / 512)
    assert dialog.mechanism_panel.maximumHeight() >= dialog.card_widget.height()
    assert dialog.mechanism_panel.height() == dialog.card_widget.height()  # 上下对齐
    assert dialog.mechanism_panel.alignment() == (Qt.AlignLeft | Qt.AlignTop)
    assert dialog.mechanism_panel.verticalScrollBarPolicy() == Qt.ScrollBarAsNeeded
    assert dialog.mechanism_panel.verticalScrollBar().maximum() > 0
    assert dialog.mechanism_panel.verticalScrollBar().value() == 0
    assert dialog.mechanism_panel.y() == dialog.card_widget.y()
    dialog.close()


def test_card_detail_without_mechanisms_has_no_forced_blank_space(qapp, monkeypatch):
    monkeypatch.setattr("client.gui.widgets.card_pixmap",
                        lambda *_args, **_kwargs: QPixmap(263, 512))
    cdef = F.card(10010101, text="普通效果。")
    db = F.db_of([F.shiki(100101)], [cdef])
    dialog = CardDetailDialog(cdef, db)
    dialog.show()
    qapp.processEvents()
    assert dialog.mechanism_panel is None
    margins = dialog.layout().contentsMargins()
    assert dialog.width() - (dialog.card_widget.x() + dialog.card_widget.width()) == margins.right()
    assert dialog.detail_top.geometry().height() == dialog.card_widget.height()
    dialog.close()


def test_shikigami_detail_separates_current_keywords_from_embedded_mechanisms(qapp):
    db = F.base_db()
    game = F.mk_game(db)
    shiki = game.current.shikigami[0]
    shiki.keywords.append("haste")
    shiki.invocations.extend([
        {"name": "测试灵咒", "source": None, "player": 0},
        {"name": "测试灵咒", "source": None, "player": 0},
    ])
    from types import SimpleNamespace
    db.invocations["测试灵咒"] = SimpleNamespace(text="[唯一]。测试灵咒说明。")
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    assert dialog.main_art_pixmap.height() == 512
    assert dialog.mechanism_panel is not None
    assert dialog.mechanism_panel.maximumHeight() == 512
    assert dialog.status_panel.maximumHeight() == 512
    assert [item["name"] for item in dialog.status_mechanisms] == ["测试灵咒×2", "迅捷"]
    assert len(dialog.mechanism_labels) == 1  # 仅灵咒文本引入的[唯一]，不重复[迅捷]
    dialog.close()


def test_shikigami_mechanism_columns_stay_top_aligned_and_scroll(qapp):
    from types import SimpleNamespace

    db = F.base_db()
    game = F.mk_game(db)
    shiki = game.current.shikigami[0]
    shiki.keywords.append("haste")
    for index in range(8):
        name = f"测试灵咒{index}"
        shiki.invocations.append({"name": name, "source": None, "player": 0})
        prefix = "[唯一]。" if index == 0 else ""
        db.invocations[name] = SimpleNamespace(text=prefix + "超长机制说明。" * 20)
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    dialog.show()
    qapp.processEvents()
    for panel in (dialog.status_panel, dialog.mechanism_panel):
        assert panel.alignment() == (Qt.AlignLeft | Qt.AlignTop)
        assert panel.y() == dialog.main_art_label.y()
        assert panel.height() <= 512
        assert panel.verticalScrollBar().value() == 0
        assert panel.widget().layout().alignment() == (Qt.AlignLeft | Qt.AlignTop)
    assert dialog.status_panel.verticalScrollBar().maximum() > 0
    dialog.close()


def test_shiki_detail_counter_suffixes(qapp):
    from client.gui.details import shiki_detail_suffix

    db = F.base_db()
    game = F.mk_game(db)
    ref = Ref(player=0, shikigami=0)
    game.current.shikigami[0].id = 100117
    assert shiki_detail_suffix(game, ref) == "（本局游戏已投出0次6点）"
    game.current.ext["dice_six_count"] = 3
    assert shiki_detail_suffix(game, ref) == "（本局游戏已投出3次6点）"
    game.current.shikigami[0].id = 100404
    assert shiki_detail_suffix(game, ref) == "（本局游戏已使用过0张牌）"
    game.current.quest_counts["quest_used"] = 2
    assert shiki_detail_suffix(game, ref) == "（本局游戏已使用过2张牌）"
    game.current.shikigami[0].id = 100128
    game.current.shikigami[0].awakened = 10012805
    game.current.shikigami[0].ext["zhen_proc"] = 4
    assert shiki_detail_suffix(game, ref) == "（效果+4）"
    game.current.shikigami[0].awakened = None
    assert shiki_detail_suffix(game, ref) == ""
    game.current.shikigami[0].id = 100101
    assert shiki_detail_suffix(game, ref) == ""


def test_shiki_detail_counter_suffix_passed_to_base_and_awakened_art(qapp, monkeypatch):
    art_calls = []

    def fake_shikigami_pixmap(_shiki, _db, **kwargs):
        art_calls.append(kwargs)
        return QPixmap(360, 512)

    monkeypatch.setattr("client.gui.details.shikigami_pixmap", fake_shikigami_pixmap)
    for shiki_id, counter_key, expected in (
        (100117, "dice_six_count", "（本局游戏已投出3次6点）"),
        (100404, "quest_used", "（本局游戏已使用过2张牌）"),
    ):
        db = F.base_db()
        db.shikigami[shiki_id] = F.shiki(shiki_id)
        awaken_id = shiki_id * 100 + 8
        db.cards[awaken_id] = F.card(awaken_id, shikigami=shiki_id, subtype="awaken")
        game = F.mk_game(db)
        shiki = game.current.shikigami[0]
        shiki.id = shiki_id
        if counter_key == "dice_six_count":
            game.current.ext[counter_key] = 3
        else:
            game.current.quest_counts[counter_key] = 2
        for awakened in (None, awaken_id):
            shiki.awakened = awakened
            dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
            assert art_calls[-1]["description_suffix"] == expected
            dialog.close()


def test_shikigami_counter_suffix_enters_payload_and_cache_key(qapp, tmp_path, monkeypatch):
    import json
    from client.gui import cardart

    db = F.base_db()
    game = F.mk_game(db)
    rendered = []

    def capture(cache_key, payload_json, _layout_json, _root, *_size_args):
        rendered.append((cache_key, json.loads(payload_json)))
        return QPixmap(10, 10)

    monkeypatch.setattr(cardart, "_cached_runtime_card_pixmap", capture)
    for suffix in ("（计数1）", "（计数2）"):
        cardart.shikigami_pixmap(
            game.current.shikigami[0], db, library_dir=tmp_path / "empty",
            cache_dir=tmp_path / "cache", description_suffix=suffix)
    assert [payload["description"] for _key, payload in rendered] == [
        "（计数1）", "（计数2）",
    ]
    assert rendered[0][0] != rendered[1][0]


def test_render_failure_log_dedup_clear_and_context(tmp_path, caplog):
    import logging
    from client.gui.renderlog import clear_render_log_dedup, log_render_failure

    root = tmp_path / "BWPDIY"
    config_path = tmp_path / "card.yaml"
    clear_render_log_dedup()
    try:
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            try:
                raise RuntimeError("render broke")
            except RuntimeError as error:
                assert log_render_failure("card", 10010101, root, error, config_path) is True
                assert log_render_failure("card", 10010101, root, error, config_path) is False
                assert log_render_failure("card", 10010102, root, error, config_path) is True
        assert len(caplog.records) == 2
        for expected in ("kind=card", "id=10010101", f"root={root}", f"config={config_path}"):
            assert expected in caplog.text

        clear_render_log_dedup()
        caplog.clear()
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            try:
                raise RuntimeError("render broke")
            except RuntimeError as error:
                assert log_render_failure("card", 10010101, root, error, config_path) is True
        assert len(caplog.records) == 1
    finally:
        clear_render_log_dedup()


def test_render_failure_log_dedup_is_bounded(tmp_path, caplog):
    import logging
    from client.gui.renderlog import clear_render_log_dedup, log_render_failure

    clear_render_log_dedup()
    try:
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            for entity in range(128):
                assert log_render_failure("card", entity, tmp_path, RuntimeError("bad")) is True
            assert log_render_failure("card", 0, tmp_path, RuntimeError("bad")) is False
            assert log_render_failure("card", 128, tmp_path, RuntimeError("bad")) is True
            assert log_render_failure("card", 0, tmp_path, RuntimeError("bad")) is True
        assert len(caplog.records) == 130
    finally:
        clear_render_log_dedup()


def test_mechanisms_render_failure_log_returns_none(tmp_path, caplog, monkeypatch):
    import logging
    from client.gui import mechanisms
    from client.gui.renderlog import clear_render_log_dedup

    def fail_renderer(_root):
        raise RuntimeError("renderer missing")

    root = tmp_path / "BWPDIY"
    monkeypatch.setattr(mechanisms, "_renderer", fail_renderer)
    clear_render_log_dedup()
    try:
        with caplog.at_level(logging.ERROR, logger="client.gui.renderlog"):
            assert mechanisms._mechanism_pixmap("测试", "skill", "说明", str(root)) is None
        assert f"kind=mechanism id=测试 root={root} config=-" in caplog.text
    finally:
        clear_render_log_dedup()


def test_mechanisms_badge_enters_render_and_lru(qapp, tmp_path, monkeypatch):
    from PIL import Image
    from client.gui import mechanisms
    mechanisms._renderer(str(mechanisms.bwpdiy_root()))  # 独立分片运行时先注册本地渲染包
    from bwpdiy.render import layout, mech

    seen = []
    monkeypatch.setattr(mechanisms, "_renderer", lambda _root: (tmp_path, None, None))
    monkeypatch.setattr(layout, "load_layouts", lambda _assets: {"机制": None})

    def render(mechanism, _assets, **_kwargs):
        seen.append(mechanism)
        return Image.new("RGBA", (16, 16), "#336699")

    monkeypatch.setattr(mech, "render_mechanism", render)
    mechanisms._mechanism_pixmap.cache_clear()
    args = ("测试", "skill", "说明", str(tmp_path))
    first = mechanisms._mechanism_pixmap(*args, badge="blue")
    second = mechanisms._mechanism_pixmap(*args, badge="gold")
    assert first is not None and not first.isNull()
    assert second is not None and not second.isNull()
    assert [mechanism["badge"] for mechanism in seen] == ["blue", "gold"]
    mechanisms._mechanism_pixmap.cache_clear()


def test_shikigami_detail_form_uses_main_art_height(qapp):
    from core.model import CardInstance

    db = F.base_db()
    game = F.mk_game(db)
    shiki = game.current.shikigami[0]
    shiki.form = CardInstance(uid=game.state.next_uid, id=10010102)
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    assert dialog.form_art_pixmap.height() == 512
    assert dialog.form_art_label.size() == dialog.main_art_label.size()
    dialog.close()


def test_player_detail_lists_permanent_card_aura(qapp):
    from client.gui.details import player_ability_mechanisms

    db = F.base_db()
    db.cards[10010191] = F.card(10010191, token=True, text="本局测试光环。", steps=[
        F.Step(op="card_aura", tag="test", damage_boost=1, scope="game")])
    game = F.mk_game(db)
    F.play(game, 0, 10010191)
    entries = player_ability_mechanisms(game.current, 0, 0)
    assert [(item["name"], item["text"]) for item in entries] == [
        ("卡10010191", "本局测试光环。")]


def test_form_detail_shows_dynamic_combat_aura(qapp):
    from client.gui.details import form_detail_suffix
    from core.model import CardInstance

    db = F.base_db()
    game = F.mk_game(db)
    shiki = game.current.shikigami[0]
    shiki.form = CardInstance(uid=game.state.next_uid, id=10011507)
    game.current.ext["lianmo_used_game"] = 3
    assert form_detail_suffix(game, Ref(player=0, shikigami=0)) == "（战斗牌额外+3/+3）"


def test_shikigami_detail_compact_layout_and_full_columns(qapp, monkeypatch):
    """主卡/形态同尺寸；长机制栏不被滚动条裁切；弹窗不强制留出底部空白。"""
    from core.model import CardInstance
    from types import SimpleNamespace

    monkeypatch.setattr("client.gui.details.shikigami_pixmap",
                        lambda *_args, **_kwargs: QPixmap(300, 512))
    monkeypatch.setattr("client.gui.details.card_pixmap",
                        lambda *_args, **_kwargs: QPixmap(260, 512), raising=False)
    db = F.base_db()
    game = F.mk_game(db)
    shiki = game.current.shikigami[0]
    shiki.form = CardInstance(uid=game.state.next_uid, id=10010102)
    for index in range(8):
        name = f"长灵咒{index}"
        shiki.invocations.append({"name": name, "source": None, "player": 0})
        db.invocations[name] = SimpleNamespace(text="完整机制文本。" * 20)
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    dialog.show()
    qapp.processEvents()
    assert dialog.form_art_pixmap.size() == dialog.main_art_pixmap.size()
    assert dialog.form_art_label.size() == dialog.main_art_label.size()
    assert dialog.sizeHint().height() <= 600
    for panel in (dialog.status_panel, dialog.mechanism_panel):
        if panel is None:
            continue
        for label in panel.widget().findChildren(QLabel):
            assert label.pixmap().width() <= panel.viewport().width()
    dialog.close()


def test_shikigami_detail_groups_stat_changes_by_source(qapp):
    """普通力量/生命增减在状态栏按来源合并显示，包含原文和永久/临时口径。"""
    db = F.base_db()
    db.cards[10010191] = F.card(10010191, token=True, text="测试身材来源。", steps=[
        F.Step(op="buff_power", amount=1, perm=True, target=F.T(kind="self")),
        F.Step(op="buff_health", amount=2, perm=True, target=F.T(kind="self")),
    ])
    game = F.mk_game(db)
    F.play(game, 0, 10010191)
    dialog = ShikigamiDetailDialog(game, Ref(player=0, shikigami=0), 0)
    entries = [entry for entry in dialog.status_mechanisms if entry["name"] == "卡10010191"]
    assert len(entries) == 1
    assert "永久" in entries[0]["text"]
    assert "力量 +1" in entries[0]["text"] and "生命上限 +2" in entries[0]["text"]
    assert "测试身材来源。" in entries[0]["text"]
    dialog.close()


def test_card_text_embeds_faction_icons():
    from client.gui.cardart import _description

    assert _description("红莲、紫岩、青岚、苍叶") == "#hl、#zy、#ql、#cy"


def test_pack06_mechanism_text_uses_raw_definitions():
    from client.gui.mechanisms import card_mechanisms

    cdef = F.card(10060103, text="[派系][激怒][关键词]")
    mechanisms = card_mechanisms(cdef)
    assert [(item["name"], item["version_date"]) for item in mechanisms] == [
        ("派系", "20210330"), ("激怒", "20210330"), ("关键词", "20210330")]
    assert mechanisms[1]["text"] == (
        "当你有可出击的[[激怒]]状态式神时，只能让[[激怒]]状态的式神出击。"
        "[[激怒]]状态将在攻击后清除。")
    assert mechanisms[2]["text"] == (
        "[[迅捷]]、[[贯通]]、[[连击]]、[[远程]]、[[先攻]]、[[直击]]、[[追猎]]、"
        "[[穿刺]]、[[不屈]]、[[暴击]]、[[必杀]]、[[吸血]]、[[帷幕]]、[[屏障]]")
    from client.gui.mechanisms import MECHANISM_TEXTS
    assert MECHANISM_TEXTS["激怒"] == (
        "有可出击的激怒式神时，其他未激怒式神不能常规出击；激怒在攻击后清除。")


def test_mechanism_text_uses_library_definitions():
    """机制说明优先读取 library 配置，而非客户端内置兜底文本。"""
    from client.gui.mechanisms import card_mechanisms

    cdef = F.card(10010101, text="[唯一][追猎][八尺琼曲玉]")
    mechanisms = card_mechanisms(cdef)
    assert [(item["name"], item["text"]) for item in mechanisms] == [
        ("唯一", "己方将结附具此能力的[[灵咒]]或[[幻境]]时，移除当前己方已结附的同名[[灵咒]]或[[幻境]]。"),
        ("追猎", "攻击时可以指定攻击任一敌方式神。"),
        ("八尺琼曲玉", "[[唯一]]。结附的式神获得1#ll。"),
    ]
