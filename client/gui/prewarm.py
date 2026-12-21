"""启动卡图预热：复用有效缓存并记录配置与图片的最新内容指纹。"""
from __future__ import annotations

import hashlib
import json
import logging
import multiprocessing
import os
import shutil
import threading
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from queue import Empty, Queue
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from client.gui import cardart, portrait
from client.gui.card_appearance import definition_appearance
from client.gui.cardart import card_pixmap, entity_pixmap

MANIFEST_NAME = "manifest.json"

_active_pool = None
_active_token = None
_active_pool_lock = threading.Lock()
_process_db = None
_process_library_dir = None
_process_cache_dir = None
_process_art_context = None


def _art_sha256(config: dict, path: Path, name: str) -> str:
    try:
        art, _style = portrait._artwork_from_config(config, path, name)
        if art is None:
            return ""
        return hashlib.sha256(Path(art["path"]).read_bytes()).hexdigest()
    except (OSError, TypeError, ValueError):
        return ""


def _definition_sha256(definition) -> str:
    payload = json.dumps(definition.model_dump(mode="json"), ensure_ascii=False,
                         sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


logger = logging.getLogger(__name__)


def _write_manifest(cache_dir: Path, manifest: dict) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = cache_dir / MANIFEST_NAME
    temporary_path = manifest_path.with_suffix(".json.tmp")
    try:
        temporary_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary_path.replace(manifest_path)
    finally:
        temporary_path.unlink(missing_ok=True)


def _manifest_current(cache_dir: Path, manifest: dict) -> bool:
    try:
        current = json.loads((cache_dir / MANIFEST_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return False
    return (not current.get("failures")
            and all(current.get(key) == manifest[key]
                    for key in ("version", "renderer_resources",
                                "entity_renderer_resources", "entries")))


def _prewarm_workers() -> int:
    """限制资源占用，避免批量预热与 GUI 争夺全部核心。"""
    return min(4, max(1, (os.cpu_count() or 2) // 2))


def _render_definition(item, db, library_dir: Path, cache_dir: Path,
                       art_context: dict) -> tuple[dict, dict | None]:
    (kind, definition), entry = item
    failure = {"kind": kind, "id": definition.id, "version": definition.version}
    try:
        context = dict(art_context)
        pixmaps = [card_pixmap(
            definition, db, library_dir=library_dir, cache_dir=cache_dir,
            cache_context=context, image_only=True)]
        if kind == "shikigami":
            shiki = SimpleNamespace(
                id=definition.id, awakened=None, level=0,
                eff_power=definition.power, combat_power=0,
                health=definition.health, shield=0, ext={})
            pixmaps.append(entity_pixmap(
                shiki, db, height=210, library_dir=library_dir, cache_dir=cache_dir,
                cache_context=context, disk_cache=True, image_only=True))
    except Exception:
        logger.exception("卡图预热异常：%s %s", kind, definition.id)
        return entry, {**failure, "reason": "渲染异常（详见日志）"}
    if all(pixmap is not None and not pixmap.isNull() for pixmap in pixmaps):
        return entry, None
    logger.error("卡图预热失败：%s %s", kind, definition.id)
    return entry, {**failure, "reason": "渲染返回空图"}


def _process_init(db, library_dir, cache_dir, art_context) -> None:
    global _process_db, _process_library_dir, _process_cache_dir, _process_art_context
    _process_db = db
    _process_library_dir = library_dir
    _process_cache_dir = cache_dir
    _process_art_context = art_context


def _process_render(item) -> tuple[dict, dict | None]:
    return _render_definition(
        item, _process_db, _process_library_dir, _process_cache_dir, _process_art_context)


def _terminate_pool(pool) -> None:
    pool.terminate_workers()
    pool.shutdown(wait=False, cancel_futures=True)


def create_prewarm_token():
    global _active_token
    token = threading.Event()
    with _active_pool_lock:
        _active_token = token
    return token


def cancel_active_prewarm() -> None:
    global _active_pool
    with _active_pool_lock:
        token = _active_token
        pool = _active_pool
        if token is not None:
            token.set()
        _active_pool = None
    if pool is not None:
        _terminate_pool(pool)


def _detach_active_pool(pool) -> None:
    global _active_pool
    with _active_pool_lock:
        if _active_pool is pool:
            _active_pool = None


def _thread_results(pending, db, library_dir: Path, cache_dir: Path,
                    art_context: dict, workers: int, cancel_token=None
                    ) -> Iterator[tuple[dict, dict | None]]:
    """有界守护线程池；主窗口退出时不需要等待尚未完成的合成。"""
    token = cancel_token or threading.Event()
    if workers <= 1:
        for item in pending:
            if token.is_set():
                return
            result = _render_definition(item, db, library_dir, cache_dir, art_context)
            if token.is_set():
                return
            yield result
        return
    items = iter(pending)
    item_lock = threading.Lock()
    results = Queue()

    def run():
        while not token.is_set():
            with item_lock:
                item = next(items, None)
            if item is None or token.is_set():
                return
            result = _render_definition(item, db, library_dir, cache_dir, art_context)
            if token.is_set():
                return
            results.put(result)

    for index in range(workers):
        threading.Thread(target=run, name=f"bwpro-cardart-{index + 1}", daemon=True).start()
    for _ in pending:
        while not token.is_set():
            try:
                result = results.get(timeout=0.05)
            except Empty:
                continue
            if token.is_set():
                return
            yield result
            break
        if token.is_set():
            return


def _parallel_results(pending, db, library_dir: Path, cache_dir: Path,
                      art_context: dict, workers: int, cancel_token=None
                      ) -> Iterator[tuple[dict, dict | None]]:
    global _active_pool
    token = cancel_token or threading.Event()
    items = list(pending)
    if token.is_set():
        return
    if workers <= 1:
        yield from _thread_results(
            items, db, library_dir, cache_dir, art_context, workers, token)
        return
    pool = None
    stopped = False
    next_index = 0
    try:
        if token.is_set():
            return
        pool = ProcessPoolExecutor(
            max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
            initializer=_process_init,
            initargs=(db, library_dir, cache_dir, art_context))
        with _active_pool_lock:
            if token.is_set():
                published = False
            else:
                _active_pool = pool
                published = True
        if not published:
            _terminate_pool(pool)
            stopped = True
            return
        futures = []
        for item in items:
            if token.is_set():
                return
            futures.append(pool.submit(_process_render, item))
        for future in futures:
            result = future.result()
            if token.is_set():
                return
            yield result
            next_index += 1
    except Exception:
        if token.is_set():
            return
        logger.exception("卡图进程池预热异常，回退线程池")
        if pool is not None:
            _detach_active_pool(pool)
            _terminate_pool(pool)
            stopped = True
        yield from _thread_results(
            items[next_index:], db, library_dir, cache_dir, art_context, workers, token)
    finally:
        _detach_active_pool(pool)
        if pool is not None and not stopped and not token.is_set():
            pool.shutdown(wait=False, cancel_futures=True)


def prewarm_iter(db, library_dir: Path | None = None, cache_dir: Path | None = None,
                 clear: bool = False, cancel_token=None) -> Iterator[tuple[int, int]]:
    """内容未变化时直接复用磁盘缓存，否则增量重建全部静态卡图。"""
    global _active_token, _active_pool
    token = cancel_token or threading.Event()
    with _active_pool_lock:
        _active_token = token
    try:
        return (yield from _prewarm_iter(db, library_dir, cache_dir, clear, token))
    finally:
        pool = None
        with _active_pool_lock:
            if _active_token is token:
                _active_token = None
                pool = _active_pool
                _active_pool = None
        if pool is not None:
            _terminate_pool(pool)


def _prewarm_iter(db, library_dir: Path | None, cache_dir: Path | None,
                  clear: bool, cancel_token) -> Iterator[tuple[int, int]]:
    if cancel_token.is_set():
        return []
    library_dir = library_dir or portrait.library_root()
    cache_dir = cache_dir if cache_dir is not None else cardart.default_cache_dir()
    if clear:
        clear_cardart_cache(cache_dir)
    definitions = [
        (kind, definition)
        for kind, values in (("cards", db.cards), ("shikigami", db.shikigami))
        for definition in values.values()
        if not getattr(definition, "unreleased", False) and not getattr(definition, "wip", False)
    ]
    definition_entries = []
    art_context = {}
    config_fingerprint = portrait._config_fingerprint(library_dir)
    art_context["portrait_config_fingerprint"] = config_fingerprint
    root_text = str(portrait.bwpdiy_root().resolve())
    assets, _library, _render = cardart._renderer(root_text)
    renderer_resources = cardart._card_renderer_resources(assets, art_context)
    entity_renderer_resources = cardart._entity_renderer_resources(assets, art_context)
    for kind, definition in definitions:
        config, path = portrait._project_config(
            library_dir, kind, definition.id, definition.name, definition.version,
            fingerprint=config_fingerprint)
        config = config or {}
        definition_entries.append({
            "id": definition.id,
            "kind": kind,
            "version": definition.version,
            "appearance": definition_appearance(definition),
            "definition_sha256": _definition_sha256(definition),
            "config_sha256": (hashlib.sha256(path.read_bytes()).hexdigest()
                              if config and path is not None else ""),
            "art_sha256": (_art_sha256(config, path, definition.name)
                           if config and path is not None else ""),
            "prewarm": bool(config),
        })
    entries = sorted(definition_entries,
                     key=lambda entry: (entry["kind"], entry["id"], entry["version"]))
    pending = [(definition, entry) for definition, entry in zip(definitions, definition_entries)
               if entry["prewarm"]]
    manifest = {
        "version": 6,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "renderer_resources": renderer_resources,
        "entity_renderer_resources": entity_renderer_resources,
        "entries": entries,
    }
    if cancel_token.is_set():
        return []
    if not clear and _manifest_current(cache_dir, manifest):
        manifest["stats"] = {
            "total": len(pending),
            "succeeded": len(pending),
            "failed": 0,
            "skipped": len(pending),
            "deferred": len(definitions) - len(pending),
        }
        _write_manifest(cache_dir, manifest)
        yield len(pending), len(pending)
        return entries
    successful_entries = []
    failures = []
    results = _parallel_results(
        pending, db, library_dir, cache_dir, art_context,
        workers=min(_prewarm_workers(), len(pending)),
        cancel_token=cancel_token) if pending else ()
    for index, (entry, failure) in enumerate(results, 1):
        if cancel_token.is_set():
            return []
        if failure is None:
            successful_entries.append(entry)
        else:
            failures.append(failure)
        yield index, len(pending)
    if cancel_token.is_set():
        return []
    successful_entries.sort(key=lambda entry: (entry["kind"], entry["id"], entry["version"]))
    failures.sort(key=lambda entry: (entry["kind"], entry["id"], entry["version"]))
    # 全成功时保留全部定义（含无需预热项），否则下次会与完整清单失配；
    # 有失败时沿用仅成功条目 + failures 的重试语义。
    manifest["entries"] = entries if not failures else successful_entries
    manifest["failures"] = failures
    manifest["stats"] = {
        "total": len(pending),
        "succeeded": len(successful_entries),
        "failed": len(failures),
        "skipped": 0,
        "deferred": len(definitions) - len(pending),
    }
    _write_manifest(cache_dir, manifest)
    return successful_entries


def prewarm_all(db, library_dir: Path | None = None, cache_dir: Path | None = None,
                on_progress=None, clear: bool = False, cancel_token=None) -> list[dict]:
    iterator = prewarm_iter(
        db, library_dir, cache_dir, clear=clear, cancel_token=cancel_token)
    while True:
        try:
            current, total = next(iterator)
        except StopIteration as stop:
            return stop.value
        if on_progress is not None:
            on_progress(current, total)


def clear_cardart_cache(cache_dir: Path) -> None:
    """清空专用缓存目录，包括旧版本留下的嵌套文件与非 PNG 索引。"""
    cardart.clear_cardart_caches()
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
