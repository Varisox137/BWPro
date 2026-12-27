"""启动预热、加载遮罩与设置页重建测试。"""
import json
import os
from pathlib import Path

import pytest
from PIL import Image

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6")

from PySide6.QtCore import QEvent
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from client.gui.app import MainWindow
from client.gui.builder import DeckBuilderView
from client.gui.prewarm import prewarm_all


def test_main_window_uses_application_icon(qapp, db, tmp_path):
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    assert not win.windowIcon().isNull()
    win.close()
from client.gui.settings import SettingsView
from tests import factories as F


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app
    QApplication.sendPostedEvents(None, QEvent.DeferredDelete)
    app.processEvents()


def test_cardart_cache_injection_and_default_home(tmp_path, monkeypatch):
    from client.gui import cardart

    shared = tmp_path / "shared-cardart"
    monkeypatch.setattr(cardart, "default_cache_dir", lambda: shared)
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "case-home"))
    assert cardart.default_cache_dir() == shared

    monkeypatch.undo()
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "case-home"))
    monkeypatch.setenv("BWP_CARDART_CACHE", str(tmp_path / "production-override"))
    assert cardart.default_cache_dir() == tmp_path / "case-home" / ".bwpro" / "cardart"


def test_main_window_loads_official_database_once(qapp, monkeypatch, tmp_path):
    from db.loader import CardDatabase

    calls = []
    original = CardDatabase.load

    def tracked(cls, root=None, strict=True):
        calls.append((root, strict))
        return original(root, strict)

    monkeypatch.setattr(CardDatabase, "load", classmethod(tracked))
    win = MainWindow(store_path=tmp_path / "decks.json")
    assert len(calls) == 1
    assert win.official_db is win.db
    assert win.db.diy_packs == {}
    win.close()


def _configs(root):
    shiki_dir = root / "library" / "项目" / "shikigami"
    cards_dir = root / "library" / "项目" / "cards"
    images_dir = root / "library" / "项目" / "images"
    shiki_dir.mkdir(parents=True)
    cards_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)
    (shiki_dir / "base.yaml").write_text(
        "id: 100101\nname: 基础\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n", encoding="utf-8")
    (cards_dir / "card.yaml").write_text(
        "id: 10010101\nname: 法术\nversion_date: 20260720\n"
        "artwork:\n  images:\n    - path: art.png\n", encoding="utf-8")
    Image.new("RGBA", (2, 2), "#336699").save(images_dir / "art.png")


def test_cancel_active_prewarm_terminates_without_waiting():
    from client.gui import prewarm

    calls = []

    class FakePool:
        def terminate_workers(self):
            calls.append("terminate")

        def shutdown(self, *, wait, cancel_futures):
            calls.append((wait, cancel_futures))

    prewarm._active_pool = FakePool()
    try:
        prewarm.cancel_active_prewarm()
        assert calls == ["terminate", (False, True)]
    finally:
        prewarm._active_pool = None


def test_prewarm_spawn_workers_write_real_pngs(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 2)
    monkeypatch.setattr(
        prewarm, "_thread_results",
        lambda *_args, **_kwargs: pytest.fail("真实 spawn 用例不得回退线程池"))
    cache_dir = tmp_path / "cache"

    entries = prewarm_all(db, tmp_path / "library", cache_dir, clear=True)

    assert len(entries) == 2
    pngs = list(cache_dir.glob("*.png"))
    assert len(pngs) == 3
    assert all(path.stat().st_size > 0 for path in pngs)
    manifest = json.loads((cache_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["stats"]["failed"] == 0


def test_process_pool_failure_falls_back_to_threads(tmp_path, monkeypatch):
    from client.gui import prewarm

    db = F.db_of([], [F.card(10010101), F.card(10010102)])
    items = [
        (("cards", db.cards[card_id]), {"id": card_id})
        for card_id in (10010101, 10010102)
    ]
    calls = []
    fallback_pending = []

    class FakeFuture:
        def __init__(self, value):
            self.value = value

        def result(self):
            if isinstance(self.value, Exception):
                raise self.value
            return self.value

    class FakePool:
        def __init__(self, *_args, **_kwargs):
            self.submitted = 0

        def submit(self, _function, item):
            self.submitted += 1
            value = ((item[1], None) if self.submitted == 1
                     else RuntimeError("进程管道中断"))
            return FakeFuture(value)

        def terminate_workers(self):
            calls.append("terminate")

        def shutdown(self, *, wait, cancel_futures):
            calls.append((wait, cancel_futures))

    def thread_results(pending, *_args, **_kwargs):
        fallback_pending.extend(pending)
        return iter([(item[1], None) for item in pending])

    monkeypatch.setattr(prewarm, "ProcessPoolExecutor", FakePool)
    monkeypatch.setattr(prewarm, "_thread_results", thread_results)

    results = list(prewarm._parallel_results(
        items, db, tmp_path / "library", tmp_path / "cache", {}, workers=2))

    assert results == [(item[1], None) for item in items]
    assert fallback_pending == items[1:]
    assert calls == ["terminate", (False, True)]
    assert prewarm._active_pool is None


@pytest.mark.parametrize("stage", ["pool_publication", "future_result"])
def test_explicit_cancel_stops_pool_without_fallback_or_manifest(
        qapp, tmp_path, monkeypatch, stage):
    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 2)
    stop_calls = []
    submit_calls = []
    fallback_calls = []

    class FakeFuture:
        def __init__(self, item):
            self.item = item

        def result(self):
            if stage == "future_result" and self.item[0][0] == "shikigami":
                prewarm.cancel_active_prewarm()
                raise RuntimeError("主动取消导致管道中断")
            return self.item[1], None

    class FakePool:
        def __init__(self, *_args, **_kwargs):
            if stage == "pool_publication":
                prewarm.cancel_active_prewarm()

        def submit(self, _function, item):
            submit_calls.append(item)
            return FakeFuture(item)

        def terminate_workers(self):
            stop_calls.append("terminate")

        def shutdown(self, *, wait, cancel_futures):
            stop_calls.append((wait, cancel_futures))

    def thread_results(pending, *_args, **_kwargs):
        fallback_calls.extend(pending)
        return iter(())

    monkeypatch.setattr(prewarm, "ProcessPoolExecutor", FakePool)
    monkeypatch.setattr(prewarm, "_thread_results", thread_results)

    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")

    assert entries == []
    assert fallback_calls == []
    assert stop_calls == ["terminate", (False, True)]
    assert len(submit_calls) == (2 if stage == "future_result" else 0)
    assert prewarm._active_pool is None
    assert not (tmp_path / "cache" / "manifest.json").exists()


def test_cancel_stops_single_worker_before_next_item(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 1)
    calls = []

    def render_card(*_args, **_kwargs):
        calls.append("card")
        prewarm.cancel_active_prewarm()
        return QImage(2, 2, QImage.Format_ARGB32)

    monkeypatch.setattr(prewarm, "card_pixmap", render_card)
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda *_args, **_kwargs: calls.append("entity") or QImage(
                            2, 2, QImage.Format_ARGB32))

    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")

    assert entries == []
    assert calls == ["card"]
    assert not (tmp_path / "cache" / "manifest.json").exists()


def test_cancel_stops_thread_fallback_before_next_item(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 2)
    calls = []

    class FakeFuture:
        def result(self):
            raise RuntimeError("意外进程管道故障")

    class FakePool:
        def __init__(self, *_args, **_kwargs):
            pass

        def submit(self, *_args):
            return FakeFuture()

        def terminate_workers(self):
            pass

        def shutdown(self, *, wait, cancel_futures):
            pass

    def render_card(*_args, **_kwargs):
        calls.append("card")
        prewarm.cancel_active_prewarm()
        return QImage(2, 2, QImage.Format_ARGB32)

    real_thread_results = prewarm._thread_results

    def thread_fallback(pending, db_arg, library_arg, cache_arg, art_arg, _workers, token):
        return real_thread_results(
            pending, db_arg, library_arg, cache_arg, art_arg, 1, token)

    monkeypatch.setattr(prewarm, "ProcessPoolExecutor", FakePool)
    monkeypatch.setattr(prewarm, "_thread_results", thread_fallback)
    monkeypatch.setattr(prewarm, "card_pixmap", render_card)
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda *_args, **_kwargs: calls.append("entity") or QImage(
                            2, 2, QImage.Format_ARGB32))

    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")

    assert entries == []
    assert calls == ["card"]
    assert not (tmp_path / "cache" / "manifest.json").exists()


def test_prewarm_writes_manifest_and_tracks_changes(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 1)
    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    calls = []
    monkeypatch.setattr(prewarm, "card_pixmap",
                        lambda cdef, _db, **kwargs: calls.append(("card", cdef.id, kwargs)) or QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda shiki, _db, **kwargs: calls.append(("entity", shiki.id, kwargs)) or QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "shikigami_portrait",
                        lambda definition, **kwargs: calls.append(("portrait", definition.id, kwargs)) or QImage(2, 2, QImage.Format_ARGB32),
                        raising=False)
    fingerprints = []
    original_fingerprint = prewarm.portrait._config_fingerprint

    def track_fingerprint(root):
        fingerprints.append(root)
        return original_fingerprint(root)

    monkeypatch.setattr(prewarm.portrait, "_config_fingerprint", track_fingerprint)
    progress = []
    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache",
                          on_progress=lambda current, total: progress.append((current, total)))
    assert len(entries) == 2
    assert {call[0] for call in calls} == {"card", "entity"}
    assert len(fingerprints) == 1
    big_cards = [call for call in calls if call[0] == "card"]
    assert len(big_cards) == 2
    assert all("height" not in call[2] for call in big_cards)
    small_cards = [call for call in calls if call[0] == "entity"]
    assert all(call[2]["disk_cache"] for call in small_cards)
    assert all(call[2]["image_only"] for call in calls)
    contexts = [call[2]["cache_context"] for call in calls]
    assert len({id(context) for context in contexts}) == 2  # 每个定义独立，大小卡共享
    assert all("portrait_config_fingerprint" in context for context in contexts)
    assert progress[-1] == (2, 2)
    manifest = json.loads((tmp_path / "cache" / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["entries"]) == 2
    assert all(entry["config_sha256"] and entry["art_sha256"] for entry in manifest["entries"])
    assert all(entry["definition_sha256"] for entry in manifest["entries"])
    assert "renderer_version" not in manifest
    assert manifest["renderer_resources"]
    assert manifest["entity_renderer_resources"]

    config = tmp_path / "library" / "项目" / "cards" / "card.yaml"
    config.write_text(config.read_text(encoding="utf-8") + "\n# updated\n", encoding="utf-8")
    updated = prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    assert updated[0]["config_sha256"] != entries[0]["config_sha256"]


def test_prewarm_stats_record_unchanged_manifest_skip(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101), F.card(10010102)])
    calls = []
    monkeypatch.setattr(prewarm, "card_pixmap",
                        lambda *_args, **_kwargs: calls.append("card") or QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda *_args, **_kwargs: calls.append("entity") or QImage(2, 2, QImage.Format_ARGB32))
    prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    calls.clear()
    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    assert len(entries) == 3
    assert calls == []
    manifest = json.loads((tmp_path / "cache" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["stats"] == {
        "total": 2, "succeeded": 2, "failed": 0, "skipped": 2, "deferred": 1,
    }


def test_prewarm_reuses_manifest_and_pngs_across_unpack_roots(qapp, tmp_path, monkeypatch):
    from pathlib import Path
    from client.gui import cardart, prewarm

    roots = [tmp_path / "_MEI-a", tmp_path / "_MEI-b"]
    for root in roots:
        _configs(root)
        resource = root / "assets" / "frames" / "frame.png"
        resource.parent.mkdir(parents=True)
        resource.write_bytes(b"frame")
        source = root / "bwpdiy" / "render" / "pipeline.py"
        source.parent.mkdir(parents=True)
        source.write_bytes(b"render")
    original_renderer = cardart._renderer
    original_renderer(str(prewarm.portrait.bwpdiy_root().resolve()))
    current_root = roots[0]
    cache_dir = tmp_path / "cache"
    renders = []
    monkeypatch.setattr(prewarm.portrait, "bwpdiy_root", lambda: current_root)

    def renderer(root):
        return Path(root) / "assets", None, None

    renderer.cache_clear = original_renderer.cache_clear
    monkeypatch.setattr(cardart, "_renderer", renderer)

    def render(kind):
        def render_png(*_args, cache_path):
            renders.append(kind)
            return cardart._write_pil_png_atomic(Image.new("RGBA", (2, 2)), cache_path)
        return render_png

    monkeypatch.setattr(cardart, "_render_card_pixmap", render("card"))
    monkeypatch.setattr(cardart, "_render_entity_pixmap", render("entity"))
    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 1)
    cardart.clear_cardart_caches()
    try:
        db = F.db_of([F.shiki(100101)], [F.card(10010101)])
        prewarm_all(db, roots[0] / "library", cache_dir)
        first_pngs = set(cache_dir.glob("*.png"))
        assert len(first_pngs) == 3
        assert len(renders) == 3

        current_root = roots[1]
        prewarm_all(db, roots[1] / "library", cache_dir)
        assert set(cache_dir.glob("*.png")) == first_pngs
        assert len(renders) == 3
        manifest = json.loads((cache_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["stats"] == {
            "total": 2, "succeeded": 2, "failed": 0, "skipped": 2, "deferred": 0,
        }
    finally:
        cardart.clear_cardart_caches()


@pytest.mark.parametrize("unchanged", [False, True])
def test_prewarm_manifest_replace_failure_preserves_old_and_cleans_temp(
        qapp, tmp_path, monkeypatch, unchanged):
    """重建与跳过渲染两分支：replace 失败保留旧 manifest，且不残留临时文件。"""
    from pathlib import Path

    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    monkeypatch.setattr(prewarm, "card_pixmap", lambda *_args, **_kwargs: QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap", lambda *_args, **_kwargs: QImage(2, 2, QImage.Format_ARGB32))
    cache_dir = tmp_path / "cache"
    prewarm_all(db, tmp_path / "library", cache_dir)
    manifest_path = cache_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["sentinel"] = "保留旧文件"
    old_text = json.dumps(manifest, ensure_ascii=False, indent=2)
    manifest_path.write_text(old_text, encoding="utf-8")
    if not unchanged:
        config = tmp_path / "library" / "项目" / "cards" / "card.yaml"
        config.write_text(config.read_text(encoding="utf-8") + "\n# 强制重建\n",
                          encoding="utf-8")

    original_replace = Path.replace

    def fail_manifest_replace(self, target):
        if self.parent == cache_dir and self.suffix == ".tmp" \
                and Path(target) == manifest_path:
            raise OSError("注入 replace 失败")
        return original_replace(self, target)

    monkeypatch.setattr(Path, "replace", fail_manifest_replace)
    with pytest.raises(OSError, match="注入 replace 失败"):
        prewarm_all(db, tmp_path / "library", cache_dir)
    assert manifest_path.read_text(encoding="utf-8") == old_text
    assert list(cache_dir.glob("*.tmp")) == []


def test_prewarm_version_bump_does_not_invalidate_manifest(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    calls = []
    monkeypatch.setattr(prewarm, "card_pixmap",
                        lambda *_args, **_kwargs: calls.append("card") or QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda *_args, **_kwargs: calls.append("entity") or QImage(2, 2, QImage.Format_ARGB32))
    prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    manifest_path = tmp_path / "cache" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["renderer_version"] = "0.0.0"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    calls.clear()
    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    assert len(entries) == 2
    assert calls == []


@pytest.mark.parametrize("null_pixmap", [False, True])
def test_prewarm_failure_summary_is_not_a_success_manifest(qapp, tmp_path, monkeypatch, null_pixmap):
    from client.gui import prewarm

    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 1)
    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    failed = {10010101}
    calls = []

    def render_card(cdef, _db, **kwargs):
        calls.append(("card", cdef.id, kwargs))
        if cdef.id in failed:
            return QImage() if null_pixmap else None
        return QImage(2, 2, QImage.Format_ARGB32)

    monkeypatch.setattr(prewarm, "card_pixmap", render_card)
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda shiki, _db, **kwargs: calls.append(("entity", shiki.id, kwargs)) or QImage(2, 2, QImage.Format_ARGB32))
    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    assert [entry["id"] for entry in entries] == [100101]
    manifest_path = tmp_path / "cache" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert [entry["id"] for entry in manifest["entries"]] == [100101]
    assert manifest["failures"] == [{
        "kind": "cards", "id": 10010101, "version": 20260720, "reason": "渲染返回空图",
    }]
    assert manifest["stats"] == {
        "total": 2, "succeeded": 1, "failed": 1, "skipped": 0, "deferred": 0,
    }

    calls.clear()
    failed.clear()
    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    assert len(entries) == 2
    assert any(call[:2] == ("card", 10010101) for call in calls)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["failures"] == []


def test_prewarm_retries_failed_real_cache_entries(qapp, tmp_path, monkeypatch):
    from client.gui import cardart

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [])
    calls = []

    def fail_once(kind):
        def render(*_args, cache_path):
            calls.append(kind)
            if calls.count(kind) == 1:
                return None
            return cardart._write_pil_png_atomic(Image.new("RGBA", (2, 2)), cache_path)
        return render

    monkeypatch.setattr(cardart, "_render_card_pixmap", fail_once("card"))
    monkeypatch.setattr(cardart, "_render_entity_pixmap", fail_once("entity"))
    assert prewarm_all(db, tmp_path / "library", tmp_path / "cache") == []
    entries = prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    assert calls == ["card", "entity", "card", "entity"]
    assert len(entries) == 1


def test_prewarm_forwards_explicit_paths(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    calls = []
    monkeypatch.setattr(prewarm, "card_pixmap",
                        lambda cdef, _db, **kwargs: calls.append(("card", cdef.id, kwargs)) or QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda shiki, _db, **kwargs: calls.append(("entity", shiki.id, kwargs)) or QImage(2, 2, QImage.Format_ARGB32))
    prewarm_all(db, tmp_path / "library", tmp_path / "cache")
    for call in calls:
        kwargs = call[2]
        assert kwargs["library_dir"] == tmp_path / "library"
        assert kwargs["cache_dir"] == tmp_path / "cache"


def test_prewarm_iter_yields_progress_and_returns_entries(qapp, tmp_path, monkeypatch):
    from client.gui import prewarm

    from tests.test_gui_builder import _cardart_config

    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    library_dir = tmp_path / "library"
    _cardart_config(library_dir, 100101, 20260720, "#336699")
    _cardart_config(library_dir, 10010101, 20260720, "#336699")
    import yaml
    shiki_dir = library_dir / "项目" / "shikigami"
    shiki_dir.mkdir(parents=True, exist_ok=True)
    data = yaml.safe_load((library_dir / "项目" / "cards" / "100101@20260720.yaml")
                          .read_text(encoding="utf-8"))
    data["type"] = "式神"
    (shiki_dir / "100101@20260720.yaml").write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    monkeypatch.setattr(prewarm, "card_pixmap", lambda *_args, **_kwargs: QImage(2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap", lambda *_args, **_kwargs: QImage(2, 2, QImage.Format_ARGB32))
    iterator = prewarm.prewarm_iter(db, library_dir, tmp_path / "cache")
    assert next(iterator) == (1, 2)
    assert next(iterator) == (2, 2)
    with pytest.raises(StopIteration) as stopped:
        next(iterator)
    assert [entry["id"] for entry in stopped.value.value] == [10010101, 100101]


def test_prewarm_skips_unconfigured_placeholders(qapp, tmp_path):
    from client.gui import prewarm

    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    iterator = prewarm.prewarm_iter(db, tmp_path / "library", tmp_path / "cache")
    with pytest.raises(StopIteration) as stopped:
        next(iterator)
    assert stopped.value.value == []


def test_cardback_preview_dialog_pages_and_selection(qapp):
    from client.gui import settings

    dialog_class = getattr(settings, "CardbackPreviewDialog", None)
    assert dialog_class is not None
    names = settings.named_cardbacks()
    assert len(names) > 5
    dialog = dialog_class(names, names[0])
    assert len(dialog.card_buttons) == 5
    assert dialog.selected == names[0]
    dialog.next_button.click()
    assert len(dialog.card_buttons) == 5
    dialog.card_buttons[0].click()
    assert dialog.selected == names[5]
    dialog.accept()
    assert dialog.selected == names[5]
    dialog.deleteLater()


def test_settings_option_rows_are_compact(qapp, db):
    view = SettingsView(db)
    view.show()
    qapp.processEvents()
    assert set(view.cardback_buttons) == {"own_cardback"}
    turn_keys = ("turn_background", "end_turn_variant", "opponent_turn_variant")
    assert len({view.option_buttons[key].y() for key in turn_keys}) == 1
    assert view.option_buttons["upgrade_variant"].y() == view.option_buttons["defeated_variant"].y()
    assert all(button.width() <= 150 for button in view.option_buttons.values())
    view.close()


def test_settings_action_buttons_are_compact_and_left_aligned(qapp, db):
    view = SettingsView(db)
    view.show()
    qapp.processEvents()
    assert view.recruitment_button.text() == "测试招募"
    buttons = (view.rebuild_button, view.import_diy_button, view.clear_diy_button)
    assert all(button.width() <= 360 for button in buttons)
    assert len({button.x() for button in buttons}) == 1
    view.close()


def test_settings_diy_guide_opens_bundled_document(qapp, db, monkeypatch):
    from PySide6.QtGui import QDesktopServices
    from client.gui.portrait import resource_root

    view = SettingsView(db)
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl",
                        lambda url: opened.append(url.toLocalFile()) or True)
    view.diy_guide_button.click()
    expected = resource_root() / "diy" / "DIY指南.md"
    assert [Path(path) for path in opened] == [expected]
    assert expected.is_file()
    view.close()


def test_preview_page_change_hides_old_buttons_immediately(qapp):
    from client.gui.settings import CardbackPreviewDialog
    from client.gui.ui_assets import named_cardbacks
    dialog = CardbackPreviewDialog(named_cardbacks()[:6], named_cardbacks()[0])
    previous = list(dialog.card_buttons)
    dialog.turn_page(1)
    assert all(button.isHidden() for button in previous)
    dialog.close()


def test_settings_player_name_editor_normalizes_and_persists(qapp, db, tmp_path, monkeypatch):
    from client.gui import ui_assets

    path = tmp_path / "gui.json"
    monkeypatch.setattr(ui_assets, "gui_settings_path", lambda: path)
    view = SettingsView(db)
    assert view.player_name_edit.text() == "玩家"
    assert view.player_name_edit.maxLength() == 32
    view.player_name_edit.setText("  设置页玩家  ")
    view.player_name_edit.editingFinished.emit()
    assert ui_assets.load_gui_settings(path)["player_name"] == "设置页玩家"
    view.player_name_edit.setText("   ")
    view.player_name_edit.editingFinished.emit()
    assert view.player_name_edit.text() == "玩家"
    assert ui_assets.load_gui_settings(path)["player_name"] == "玩家"
    view.close()


def test_animation_style_previews_and_option_rows_left_alignment(qapp, db):
    from client.gui.settings import CardbackPreviewDialog

    view = SettingsView(db)
    assert hasattr(view, "option_rows")
    for row in view.option_rows:
        assert row.count() >= 2
        assert sum(row.itemAt(index).spacerItem() is not None for index in range(row.count())) == 1
    for prefix, current in (("up_", "yellow"), ("defeat_", "white")):
        dialog = CardbackPreviewDialog(
            [current], current, asset_dir="animations", asset_prefix=prefix)
        assert not dialog.card_buttons[0].icon().isNull()
        dialog.deleteLater()
    view.close()


def test_upgrade_preview_uses_up_assets(qapp, db, monkeypatch):
    from client.gui.ui_assets import animation_variants

    seen = {}

    class Preview:
        def __init__(self, names, _current, _parent, **kwargs):
            seen.update(names=names, **kwargs)

        def exec(self):
            return 0

    monkeypatch.setattr("client.gui.settings.CardbackPreviewDialog", Preview)
    view = SettingsView(db)
    view.choose_visual_option("upgrade_variant")
    assert seen["names"] and seen["names"] == animation_variants("up")
    assert seen["asset_dir"] == "animations"
    assert seen["asset_prefix"] == "up_"
    view.close()


def test_preview_dialog_recenters_after_page_shrink(qapp):
    from client.gui.settings import CardbackPreviewDialog

    from client.gui.ui_assets import named_cardbacks
    dialog = CardbackPreviewDialog(named_cardbacks()[:6], named_cardbacks()[0])
    dialog.show()
    qapp.processEvents()
    dialog.next_button.click()
    qapp.processEvents()
    available = dialog.screen().availableGeometry().center()
    assert (dialog.geometry().center() - available).manhattanLength() <= 2
    dialog.close()


def test_settings_status_displays_failure_stats(qapp, db, tmp_path):
    view = SettingsView(db)
    view.cache_dir = tmp_path
    failures = [{
        "kind": "cards", "id": 10010101 + offset,
        "version": 20260720, "reason": "渲染返回空图",
    } for offset in range(4)]
    (tmp_path / "manifest.json").write_text(json.dumps({
        "updated_at": "now",
        "entries": [{"id": 100101}, {"id": 100102}],
        "stats": {"total": 6, "succeeded": 2, "failed": 4, "skipped": 0},
        "failures": failures,
    }), encoding="utf-8")
    view.refresh_status()
    text = view.status_label.text()
    assert "成功 2 项" in text
    assert "失败 4 项" in text
    assert "跳过 0 项" in text
    assert "10010101" in text
    assert str(tmp_path / "manifest.json") in text
    assert text.count("渲染返回空图") == 3
    assert "10010104" not in text
    (tmp_path / "manifest.json").write_text(json.dumps({
        "updated_at": "old", "entries": [{"id": 100101}, {"id": 100102}],
    }), encoding="utf-8")
    view.refresh_status()
    assert view.status_label.text() == (
        f"卡图缓存：2 项\n最近合成：old\nManifest：{tmp_path / 'manifest.json'}")
    view.close()


def test_builder_loading_covers_only_card_area(qapp, db, tmp_path, monkeypatch):
    view = DeckBuilderView(db, store_path=tmp_path / "decks.json")
    events = []
    original_start = view._start_loading
    original_finish = view._finish_loading
    monkeypatch.setattr(
        view, "_start_loading",
        lambda *args: original_start(*args) or events.append(
            ("start", view.stack.isHidden(),
             view.loading_label.geometry() == view.card_area.geometry())))
    monkeypatch.setattr(view, "_finish_loading",
                        lambda: original_finish() or events.append(("finish", view.stack.isHidden())))
    view.new_deck()
    view.add_shikigami(F.TEAM[0])
    assert events[0] == ("start", False, True)
    assert events[-1] == ("finish", False)
    assert view.loading_label.isHidden()
    texts = []
    view.loading.on_text = texts.append
    view._render_cards()
    assert any("（1/" in text for text in texts)
    view.close()


def test_loading_blocks_user_input_and_overlay_tracks_parent_resize(qapp, monkeypatch):
    from PySide6.QtCore import QEventLoop
    from PySide6.QtWidgets import QWidget
    from client.gui.loading import LoadingIndicator, LoadingOverlay

    seen = []
    process_events = QApplication.processEvents
    monkeypatch.setattr(QApplication, "processEvents",
                        lambda flags=QEventLoop.AllEvents: seen.append(flags))
    indicator = LoadingIndicator("加载", lambda _text: None)
    indicator._running = True
    indicator.tick()
    assert seen == [QEventLoop.ExcludeUserInputEvents]

    parent = QWidget()
    parent.resize(500, 400)
    parent.show()
    overlay = LoadingOverlay(parent)
    overlay.show()
    parent.resize(640, 480)
    process_events()
    assert overlay.size() == parent.size()
    parent.close()


def test_battle_loading_has_fullscreen_background(qapp, db, tmp_path):
    from client.gui.battle import HotseatView

    view = HotseatView(db, store_path=tmp_path / "decks.json")
    scene = view.battle_scene
    scene.show_loading("正在准备对局")
    assert scene.loading_background.isVisible()
    assert scene.loading_item.isVisible()
    scene.hide_loading()
    assert not scene.loading_background.isVisible()
    assert not scene.loading_item.isVisible()


def test_startup_prewarm_runs_in_background_without_blocking(qapp, db, tmp_path, monkeypatch):
    import threading
    import time
    from client.gui import app

    started = threading.Event()
    release = threading.Event()
    calls = []
    warnings = []

    def fake_prewarm(db_arg, on_progress, clear=False, cancel_token=None):
        assert db_arg is db
        calls.append("started")
        started.set()
        on_progress(1, 3)
        assert release.wait(2)
        on_progress(2, 3)
        on_progress(3, 3)
        return ["done"]

    def pump_until(condition):
        deadline = time.monotonic() + 3
        while not condition() and time.monotonic() < deadline:
            qapp.processEvents()
        assert condition()

    monkeypatch.setattr(app, "prewarm_all", fake_prewarm)
    monkeypatch.setattr(app, "show_warning", lambda *args: warnings.append(args))
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.show()
    win.prewarm_resources()
    assert started.wait(2)
    pump_until(lambda: win.statusBar().currentMessage() == "卡图后台同步 1/3")
    assert win._prewarm_running
    win.prewarm_resources()
    assert calls == ["started"]
    menu_button = next(button for button in win.stack.widget(0).findChildren(QPushButton)
                       if button.text().startswith("式神录\n"))
    menu_button.click()
    assert win.stack.currentWidget() is win.pages["codex"]
    win.go_menu()
    for key in ("hotseat", "online"):
        win.go(key)
        assert win.stack.currentIndex() == 0
    assert len(warnings) == 2
    release.set()
    pump_until(lambda: not win._prewarm_running)
    assert win.statusBar().currentMessage() == ""
    win.go("hotseat")
    assert win.stack.currentWidget() is win.pages["hotseat"]
    win.close()


def test_background_prewarm_blocks_manual_rebuild(qapp, db, tmp_path, monkeypatch):
    import threading
    from client.gui import settings

    started = threading.Event()
    release = threading.Event()

    def fake_prewarm(*_args, **_kwargs):
        started.set()
        release.wait(2)

    monkeypatch.setattr("client.gui.app.prewarm_all", fake_prewarm)
    calls = []
    monkeypatch.setattr(settings, "prewarm_all",
                        lambda *args, **kwargs: calls.append((args, kwargs)) or [])
    monkeypatch.setattr(settings, "ask_confirmation",
                        lambda *_args: pytest.fail("后台预热时不应询问全量重建"))
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.prewarm_resources()
    assert started.wait(2)
    win.go("settings")
    page = win.pages["settings"]
    page.rebuild()
    assert calls == []
    assert "后台预热进行中" in page.status_label.text()
    assert win._prewarm_running
    win.close()
    release.set()


def test_background_prewarm_close_invalidates_worker(qapp, db, tmp_path, monkeypatch):
    import threading
    from client.gui import app

    started = threading.Event()
    release = threading.Event()
    cancellations = []

    def fake_prewarm(*_args, **_kwargs):
        started.set()
        release.wait(2)

    monkeypatch.setattr("client.gui.app.prewarm_all", fake_prewarm)
    monkeypatch.setattr(app, "cancel_active_prewarm",
                        lambda: cancellations.append("cancel"), raising=False)
    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.prewarm_resources()
    assert started.wait(2)
    assert win._prewarm_running
    win.close()
    assert not win._prewarm_running
    assert cancellations == ["cancel"]
    release.set()


def test_close_before_background_worker_entry_cancels_actual_prewarm(
        qapp, tmp_path, monkeypatch):
    import threading
    from types import SimpleNamespace
    from client.gui import app, prewarm

    _configs(tmp_path)
    db = F.db_of([F.shiki(100101)], [F.card(10010101)])
    real_prewarm_all = prewarm.prewarm_all
    threads = []
    pool_calls = []
    render_calls = []

    class HeldThread:
        def __init__(self, target, **_kwargs):
            self.target = target

        def start(self):
            threads.append(self)

    def run_real_prewarm(db_arg, on_progress, clear=False, cancel_token=None):
        kwargs = dict(
            library_dir=tmp_path / "library", cache_dir=tmp_path / "cache",
            on_progress=on_progress, clear=clear)
        if cancel_token is not None:
            kwargs["cancel_token"] = cancel_token
        return real_prewarm_all(db_arg, **kwargs)

    def unexpected_pool(*_args, **_kwargs):
        pool_calls.append("create")
        raise RuntimeError("已取消时不应建池")

    monkeypatch.setattr(app, "prewarm_all", run_real_prewarm)
    monkeypatch.setattr(app, "threading",
                        SimpleNamespace(Thread=HeldThread, Event=threading.Event))
    monkeypatch.setattr(prewarm, "_prewarm_workers", lambda: 2)
    monkeypatch.setattr(prewarm, "ProcessPoolExecutor", unexpected_pool)
    monkeypatch.setattr(prewarm, "card_pixmap",
                        lambda *_args, **_kwargs: render_calls.append("card") or QImage(
                            2, 2, QImage.Format_ARGB32))
    monkeypatch.setattr(prewarm, "entity_pixmap",
                        lambda *_args, **_kwargs: render_calls.append("entity") or QImage(
                            2, 2, QImage.Format_ARGB32))

    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.prewarm_resources()
    assert len(threads) == 1
    win.close()
    threads[0].target()
    qapp.processEvents()

    assert pool_calls == []
    assert render_calls == []
    assert not (tmp_path / "cache" / "manifest.json").exists()


def test_settings_rebuild_when_background_idle(qapp, db, tmp_path, monkeypatch):
    from client.gui import settings

    win = MainWindow(db=db, store_path=tmp_path / "decks.json")
    win.go("settings")
    page = win.pages["settings"]
    assert isinstance(page, SettingsView)
    calls = []
    monkeypatch.setattr(win, "prewarm_resources",
                        lambda clear=False: calls.append(clear))
    monkeypatch.setattr(settings, "prewarm_all",
                        lambda *args, **kwargs: pytest.fail("重建不得阻塞主线程"))
    monkeypatch.setattr(settings, "ask_confirmation", lambda *_args: QMessageBox.Yes)
    page.rebuild()
    assert calls == [True]
    win.close()


def test_cardart_clear_removes_all_nested_cache_files(qapp, tmp_path):
    from client.gui.prewarm import clear_cardart_cache

    nested = tmp_path / "cardart" / "old-version"
    nested.mkdir(parents=True)
    (tmp_path / "cardart" / "old.png").write_bytes(b"old")
    (nested / "obsolete.json").write_text("old", encoding="utf-8")
    clear_cardart_cache(tmp_path / "cardart")
    assert not (tmp_path / "cardart").exists()


def test_windows_application_id_is_set_for_taskbar_icon(qapp, monkeypatch):
    from types import SimpleNamespace
    from client.gui import app

    calls = []
    monkeypatch.setattr(app.sys, "platform", "win32")
    monkeypatch.setattr(app.ctypes, "windll", SimpleNamespace(
        shell32=SimpleNamespace(SetCurrentProcessExplicitAppUserModelID=calls.append)))
    app._set_windows_application_id()
    assert calls == ["Varisox137.BWPro.Desktop"]


def test_frozen_exe_uses_window_icon_without_fixed_application_id(qapp, monkeypatch):
    from types import SimpleNamespace
    from client.gui import app

    calls = []
    monkeypatch.setattr(app.sys, "platform", "win32")
    monkeypatch.setattr(app.sys, "_MEIPASS", "frozen", raising=False)
    monkeypatch.setattr(app.ctypes, "windll", SimpleNamespace(
        shell32=SimpleNamespace(SetCurrentProcessExplicitAppUserModelID=calls.append)))
    app._set_windows_application_id()
    assert calls == []


def test_settings_clear_only_downloaded_diy_with_count_and_size(
        qapp, db, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    from diy.store import save_download
    from tests.test_diy_sync import make_package, write_package

    root = tmp_path / "downloads"
    package = make_package(201)
    save_download(package, root=root)
    own = write_package(tmp_path / "own", make_package(202))
    confirmations = []
    monkeypatch.setattr("client.gui.settings.ask_confirmation",
                        lambda _parent, title, text: confirmations.append((title, text))
                        or QMessageBox.Yes)
    refreshed = []
    view = SettingsView(db, download_root=root, on_diy_clear=lambda: refreshed.append(True))
    view.clear_diy_button.click()
    assert "1" in confirmations[0][1] and "字节" in confirmations[0][1]
    assert not list(root.rglob("pack.yaml"))
    assert (own / "pack.yaml").exists()
    assert refreshed == [True]
    view.close()


def test_settings_import_shared_diy_package_refreshes_views(qapp, db, tmp_path, monkeypatch):
    from tests.test_diy_sync import make_package

    package = make_package(203)
    source = tmp_path / "shared.json"
    source.write_text(json.dumps(package, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr("client.gui.settings.QFileDialog.getOpenFileName",
                        lambda *args: (str(source), "DIY 内容包 (*.json *.zip)"))
    refreshed = []
    view = SettingsView(db, download_root=tmp_path / "downloads",
                        on_diy_clear=lambda: refreshed.append(True))
    view.import_diy_button.click()
    assert refreshed == [True]
    assert list((tmp_path / "downloads").rglob("pack.yaml"))
    assert "已导入" in view.status_label.text()
    view.close()


def test_settings_download_cleanup_blocked_by_active_room(qapp, db, tmp_path, monkeypatch):
    from diy.store import save_download
    from tests.test_diy_sync import make_package

    root = tmp_path / "downloads"
    package = make_package(201)
    save_download(package, root=root)
    confirmations = []
    monkeypatch.setattr("client.gui.settings.ask_confirmation",
                        lambda *args: confirmations.append(args))
    view = SettingsView(db, download_root=root,
                        active_downloads=lambda: {(201, package["content_hash"])})
    view.clear_diy_button.click()
    assert not confirmations
    assert "离开" in view.status_label.text()
    assert list(root.rglob("pack.yaml"))
    view.close()


def test_prewarm_thread_fallback_uses_bounded_parallel_workers(tmp_path, monkeypatch):
    import threading
    from PySide6.QtGui import QImage
    from client.gui import prewarm

    db = F.db_of([], [F.card(10010101), F.card(10010102)])
    items = [
        (("cards", db.cards[card_id]), {"id": card_id})
        for card_id in (10010101, 10010102)
    ]
    barrier = threading.Barrier(2)
    lock = threading.Lock()
    active = 0
    max_active = 0
    daemon_states = []

    def render(*_args, **_kwargs):
        nonlocal active, max_active
        with lock:
            active += 1
            max_active = max(max_active, active)
            daemon_states.append(threading.current_thread().daemon)
        try:
            barrier.wait(timeout=2)
            image = QImage(2, 2, QImage.Format_ARGB32)
            image.fill(0)
            return image
        finally:
            with lock:
                active -= 1

    monkeypatch.setattr(prewarm, "card_pixmap", render)
    results = list(prewarm._thread_results(
        items, db, tmp_path / "library", tmp_path / "cache", {}, workers=2))
    assert max_active == 2
    assert all(daemon_states)  # 关闭主窗口后不得由预热工作线程阻止进程退出
    assert {entry["id"] for entry, failure in results if failure is None} == {
        10010101, 10010102,
    }


def test_placeholder_artwork_serializes_native_font_loading(monkeypatch):
    """占位合成可并行排队，但原生字体加载必须串行；探针替代 FreeType 防止测试崩解释器。"""
    from concurrent.futures import ThreadPoolExecutor
    import threading
    from PIL import Image, ImageFont
    from client.gui import cardart

    rendezvous = threading.Barrier(2)
    state_lock = threading.Lock()
    default_font = ImageFont.load_default()
    active = 0
    max_active = 0

    def font_load_probe(*_args, **_kwargs):
        nonlocal active, max_active
        with state_lock:
            active += 1
            max_active = max(max_active, active)
        try:
            try:
                rendezvous.wait(timeout=0.2)
            except threading.BrokenBarrierError:
                pass
            return default_font
        finally:
            with state_lock:
                active -= 1

    monkeypatch.setattr(cardart.ImageFont, "truetype", font_load_probe)
    with ThreadPoolExecutor(max_workers=2) as pool:
        images = list(pool.map(
            lambda entity: cardart._placeholder_artwork({"name": "测试"}, entity=entity),
            [False, True],
        ))

    assert max_active == 1
    assert all(isinstance(image, Image.Image) and image.getbbox() is not None
               for image in images)


def test_font_cache_does_not_share_freetype_objects_across_threads(monkeypatch):
    """共享缓存不得让两个线程拿到同一原生字体对象；原生创建仍由专用锁串行化。"""
    from concurrent.futures import ThreadPoolExecutor
    import threading
    from client.gui import cardart

    cardart._install_render_compat()
    from bwpdiy.render import assets
    state_lock = threading.Lock()
    active = 0
    max_active = 0

    def font_probe(*_args, **_kwargs):
        nonlocal active, max_active
        with state_lock:
            active += 1
            max_active = max(max_active, active)
        try:
            return object()
        finally:
            with state_lock:
                active -= 1

    monkeypatch.setattr(assets.ImageFont, "truetype", font_probe)
    rendezvous = threading.Barrier(2)

    def load_on_worker(_):
        rendezvous.wait(timeout=2)
        return assets._load_font("thread-probe.ttf", 987)

    with ThreadPoolExecutor(max_workers=2) as pool:
        fonts = list(pool.map(load_on_worker, range(2)))

    assert len({id(font) for font in fonts}) == 2
    assert max_active == 1
