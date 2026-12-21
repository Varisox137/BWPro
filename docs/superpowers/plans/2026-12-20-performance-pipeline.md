# 启动、卡图合成与测试性能 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在不改变规则、卡面内容或测试覆盖语义的前提下，加速 EXE 启动、空缓存卡图合成和完整 pytest。

**Architecture:** 先共用 C YAML 与单次官方数据库加载，再把预热迁移到每进程只初始化一次的 spawn 进程池；静态缓存直接由 PIL 原子写 PNG。测试通过 worker 隔离端口后提高 xdist 并发。所有性能结论使用固定探针的实测 wall time。

**Tech Stack:** Python 3.14、PySide6、Pillow、PyYAML/libyaml、multiprocessing、ProcessPoolExecutor、pytest-xdist、PyInstaller onedir。

## Global Constraints

- 设计来源：`docs/superpowers/specs/2026-12-20-performance-pipeline-design.md`。
- 不修改 BWPDIY、`card_data_raw.md` 或维护者本地 DIY；不纳入现有 `library/`、版本号及其他未提交修改。
- 不改变规则结算、卡面内容、缓存身份、DIY 隔离、联机协议或更新包格式。
- 工作进程只执行纯渲染和 QImage 文件读写，不创建 GUI 控件或 QPixmap。
- 临时探针、截图和性能输出仅放 `build/gui-probes/`，不得提交。
- 每个任务先写并运行失败测试，再做最小实现；实现者不自行 commit，主上下文审查并运行覆盖测试后按项目约定提交、push。
- 最终由主上下文亲跑全量 pytest、`db.validate`、冻结 EXE 冒烟和性能对比，不采信子代理自报数字。

---

### Task 1: 共享安全 YAML 快速解析

**Files:**
- Create: `core/yamlio.py`
- Modify: `db/loader.py`、`client/gui/portrait.py`、`client/gui/cardart.py`、`client/gui/mechanisms.py`、`diy/runtime.py`、`diy/sync.py`、`server/room.py`
- Test: `tests/test_db.py`

**Interfaces:**
- Produces: `core.yamlio.safe_load(stream)`，返回现有 `yaml.safe_load` 的等价 Python 数据，解析错误仍为 `yaml.YAMLError`。
- Consumes: 仅 PyYAML 的 `CSafeLoader`/`SafeLoader`，不新增依赖。

- [ ] **Step 1: 写失败测试**

在 `tests/test_db.py` 增加：

```python
def test_fast_yaml_preserves_safe_nested_semantics():
    import yaml
    from core.yamlio import safe_load

    data = safe_load("root:\n  - id: 100101\n  - flags: [true, null]\n")
    assert data == {"root": [{"id": 100101}, {"flags": [True, None]}]}
    with pytest.raises(yaml.YAMLError):
        safe_load("root: [")
```

- [ ] **Step 2: 确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_db.py -k fast_yaml`
Expected: FAIL，原因是 `core.yamlio` 尚不存在。

- [ ] **Step 3: 实现并替换现有安全解析**

`core/yamlio.py`：

```python
"""项目内安全 YAML 解析；有 libyaml 时使用等价的 C 实现。"""
from __future__ import annotations

import yaml


def safe_load(stream):
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load(stream, Loader=loader)
```

把 Files 中现有 `yaml.safe_load(...)` 改为 `from core.yamlio import safe_load` 后调用 `safe_load(...)`；移除不再使用的 `import yaml`。不得替换测试专用构造器或非安全 YAML 反序列化。

- [ ] **Step 4: 复验**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_db.py tests/test_diy.py tests/test_diy_sync.py tests/test_gui_builder.py tests/test_gui_prewarm.py`
Expected: PASS。

### Task 2: 单次官方数据库加载与式神录首图延后

**Files:**
- Modify: `diy/runtime.py:109-165`、`client/gui/app.py:148-162,241-251`、`client/gui/codex.py:23-45`
- Test: `tests/test_gui_prewarm.py`、`tests/test_gui_codex.py`

**Interfaces:**
- `load_database(..., official_db: CardDatabase | None = None)`：传入时复用该正式库；没有加载任何 DIY 包时返回 `official_db` 本身并设 `diy_packs={}`。
- `ShikigamiCodexView.showEvent(event)`：首次显示时调用一次 `_render_shiki_list()`。

- [ ] **Step 1: 写失败测试**

新增到 `tests/test_gui_prewarm.py`：

```python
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
```

新增到 `tests/test_gui_codex.py`：

```python
def test_codex_defers_first_art_until_first_show(qapp, db):
    from client.gui.codex import ShikigamiCodexView

    view = ShikigamiCodexView(db)
    assert view.shiki_list.topLevelItemCount() == 0
    view.show()
    qapp.processEvents()
    assert view.shiki_list.topLevelItemCount() > 0
    view.close()
```

- [ ] **Step 2: 确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_prewarm.py -k official_database_once`
Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_codex.py -k defers_first_art`
Expected: 前者两次加载且 `official_db is not db`，后者构造后列表非空。

- [ ] **Step 3: 最小实现**

`diy/runtime.py` 增加关键字参数并替换正式库加载：

```python
def load_database(*, official_root=DB_ROOT, content_roots=None,
                  include_builtin=True, include_downloaded=True,
                  download_versions=None, at_date=None, official_db=None):
    # 其余现有参数语义不变
    databases = [official_db if official_db is not None
                 else CardDatabase.load(official_root)]
    # 继续现有 roots/add_pack 流程
    if len(databases) == 1:
        db = databases[0]
        db.diy_packs = {}
        return db.at_date(at_date) if at_date is not None else db
    # 否则沿用现有 _merge 与 at_date
```

`MainWindow.__init__` 在 `db is None` 时先执行一次 `official_db = CardDatabase.load()`，再执行 `db = load_database(official_db=official_db)`；删除其后的第二次 `CardDatabase.load()`。`refresh_diy_content()` 使用 `load_database(official_db=self.official_db)`，不再重新加载官方 YAML。

`ShikigamiCodexView.__init__` 在 `_build_ui()` 前设置：

```python
self._initial_render_pending = True
self._build_ui()
```

删除构造末尾的 `_render_shiki_list()`，新增：

```python
def showEvent(self, event):
    if self._initial_render_pending:
        self._initial_render_pending = False
        self._render_shiki_list()
    super().showEvent(event)
```

若既有 codex 测试依赖构造即填充，只在 fixture 中显式 `view.show()`，不改变生产行为来迁就测试。

- [ ] **Step 4: 复验与启动探针**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_prewarm.py tests/test_gui_codex.py tests/test_diy.py tests/test_diy_sync.py`
Expected: PASS。
Run: 对 `build/gui-probes/startup_dev_probe.py` 的 `base` 与最终模式分别测量；冻结版在最终任务复测。

### Task 3: 预热 spawn 进程池与关闭取消

**Files:**
- Modify: `client/gui/prewarm.py`、`client/gui/app.py:253-304`、`scripts/gui_launcher.py`
- Test: `tests/test_gui_prewarm.py`

**Interfaces:**
- Produces: `cancel_active_prewarm()`，对当前活跃进程池执行非等待取消；无活跃池时是 no-op。
- Worker 接口：`_process_init(db, library_dir, cache_dir, art_context)` 和 `_process_render(item)`；单项结果仍为 `(entry, failure)`。
- 默认 worker 数继续由 `_prewarm_workers()` 返回最多 4，不通过增加 worker 凑倍率。

- [ ] **Step 1: 写失败测试**

在 `tests/test_gui_prewarm.py` 增加：

```python
def test_cancel_active_prewarm_terminates_without_waiting():
    from client.gui import prewarm

    calls = []
    class FakePool:
        def terminate_workers(self):
            calls.append("terminate")
        def shutdown(self, *, wait, cancel_futures):
            calls.append((wait, cancel_futures))

    prewarm._active_pool = FakePool()
    prewarm.cancel_active_prewarm()
    assert calls == ["terminate", (False, True)]
    prewarm._active_pool = None
```

另用现有 `_configs(tmp_path)`、单式神/单卡真实小图和 `prewarm_all(..., clear=True)` 跑 2 个 spawn worker，断言磁盘 PNG 非空、manifest `failed == 0`；该用例在旧线程实现上可正常运行，因此作为迁移回归而非 RED 来源。

- [ ] **Step 2: 确认取消测试失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_prewarm.py -k cancel_active`
Expected: FAIL，`cancel_active_prewarm` 不存在。

- [ ] **Step 3: 实现进程初始化、受控回退和取消**

保留当前线程循环为 `_thread_results(...)`。新增模块级 `_active_pool = None`、锁、worker 全局上下文及以下接口：

```python
def cancel_active_prewarm() -> None:
    with _active_pool_lock:
        pool = _active_pool
    if pool is not None:
        pool.terminate_workers()
        pool.shutdown(wait=False, cancel_futures=True)
```

`_parallel_results` 在 `workers > 1` 时使用 `multiprocessing.get_context("spawn")` 创建 `ProcessPoolExecutor(max_workers=workers, mp_context=..., initializer=_process_init, initargs=(db, library_dir, cache_dir, art_context))`，逐项提交 `_process_render(item)` 并按提交顺序 yield `future.result()`。进程池创建、提交或进程管道整体失败时记录异常，取消活跃池并回退 `_thread_results`；`_render_definition` 原有的单项异常继续作为 failure 返回。

正常退出、异常退出和 `finally` 均清理模块级 `_active_pool`；不得让关闭路径等待全部 queued futures。`MainWindow._finish_prewarm()` 在现有失效回调逻辑旁调用 `cancel_active_prewarm()`。`scripts/gui_launcher.py` 的 `if __name__ == "__main__"` 在 `main()` 前调用 `multiprocessing.freeze_support()`。

- [ ] **Step 4: 复验**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_prewarm.py`
Expected: PASS，包括关闭后回调失效和真实 spawn 渲染。

### Task 4: 静态卡图直接原子写 PNG

**Files:**
- Modify: `client/gui/cardart.py:549-578,581-635,716-737,765-834`
- Test: `tests/test_gui_builder.py`

**Interfaces:**
- `_render_card_pixmap(payload_json, layout_json, root_text, height=None, *, cache_path: Path | None = None)`。
- `_render_entity_pixmap(payload_json, state_json, layout_json, root_text, height=None, *, cache_path: Path | None = None)`。
- `_write_pil_png_atomic(image: PIL.Image.Image, path: Path) -> QImage`：写临时文件、读取验证、原子替换并清理同语义旧指纹文件。

- [ ] **Step 1: 写失败测试**

在 `tests/test_gui_builder.py` 新增以下契约测试；只替换慢速渲染器，实际执行文件写入、读取验证和像素检查：

```python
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
    assert target.is_file()
    cached = QImage(str(target))
    assert not cached.isNull() and cached.size() == image.size()
    assert cached.pixelColor(20, 20).rgba() == image.pixelColor(20, 20).rgba()
```

运行旧代码应因意外 `cache_path` 参数失败。测试不得新增仅服务测试的生产函数。

- [ ] **Step 2: 确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_builder.py -k writes_verified_png_directly`
Expected: FAIL，旧函数不接受 `cache_path`。

- [ ] **Step 3: 实现单编码、单验证路径**

新增原子写入辅助，沿用现有 `mkstemp`、尺寸校验和旧指纹清理：

```python
def _write_pil_png_atomic(image, path: Path) -> QImage:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    os.close(descriptor)
    temp_path = Path(temp_name)
    try:
        image.save(str(temp_path), "PNG")
        verified = QImage(str(temp_path))
        if verified.isNull():
            raise ValueError("卡面临时 PNG 校验失败")
        os.replace(temp_path, path)
        family, separator, digest = path.stem.rpartition("-")
        if separator and len(digest) == 64:
            for old_path in path.parent.glob(f"{family}-*.png"):
                if old_path != path:
                    try:
                        old_path.unlink()
                    except OSError:
                        pass
        return verified
    finally:
        temp_path.unlink(missing_ok=True)
```

在两个 render 函数的 PIL `image` 完成后：`cache_path is not None` 时直接返回 `_write_pil_png_atomic(image, cache_path)`，否则保留内存 PNG→QImage 路径。`_cached_card_pixmap` 和 `_cached_static_entity_pixmap` 把当前磁盘 `cache_path` 传入 render，并删除其后重复的 `_write_card_png_atomic` 调用；运行时缓存不传路径。移除不再使用的旧 QImage 写入函数。

- [ ] **Step 4: 复验与像素一致性**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_builder.py tests/test_gui_appearance.py tests/test_gui_prewarm.py`
Expected: PASS；已有缓存命中、外观身份、占位图和失败重试用例均保持。
用同一输入分别读取改动前后 PNG，断言尺寸和像素一致；性能倍率只在最终真实预热中计算。

### Task 5: pytest 并发与 worker 端口隔离

**Files:**
- Modify: `pyproject.toml:29-32`、`tests/test_server.py:1-20,1185-1195`
- Test: `tests/test_server.py`

**Interfaces:**
- 默认 pytest 并发由 `-n 4` 改为 `-n 8`，命令行显式 `-n 0` 仍可覆盖。
- `_worker_port()` 在 `PYTEST_XDIST_WORKER=gw<N>` 时返回 `8377 + N`，无该变量时返回 8377；模块级 `PORT` 和 `URL` 继续供真实服务端及 WsClient 使用。

- [ ] **Step 1: 写失败测试**

在 `tests/test_server.py` 增加：

```python
def test_worker_port_isolated_by_xdist_worker(monkeypatch):
    from tests import test_server

    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    assert test_server._worker_port() == 8377
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw3")
    assert test_server._worker_port() == 8380
```

- [ ] **Step 2: 确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_server.py -k worker_port`
Expected: FAIL，`_worker_port` 不存在。

- [ ] **Step 3: 最小实现**

在 `tests/test_server.py` 导入 `os` 并定义：

```python
def _worker_port() -> int:
    worker = os.environ.get("PYTEST_XDIST_WORKER", "")
    suffix = worker.removeprefix("gw")
    return 8377 + int(suffix) if suffix.isdigit() else 8377


PORT = _worker_port()
URL = f"ws://127.0.0.1:{PORT}/ws"
```

把 `pyproject.toml` 的 `addopts = "-n 4"` 改为 `addopts = "-n 8"`。

- [ ] **Step 4: 复验与长尾记录**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_server.py`
Expected: PASS。
Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q --durations=50 > build/gui-probes/full-tests.txt 2>&1`
Expected: PASS；主上下文读取实际 wall time 和最慢用例，只合并能够指出同一生产变更由哪个现存用例捕获的重复准备/断言，不因“已实现”删测试。

### Task 5B: 等价连通域填充加速卡图轮廓

**Files:**
- Modify: `client/gui/cardart.py` 的 `_install_render_compat` 前置辅助
- Test: `tests/test_gui_builder.py`

**Interfaces:**
- Produces: `_build_art_clip_contour_fast(frame: PIL.Image.Image, erode: int) -> PIL.Image.Image`，与 BWPDIY `_build_art_clip_contour` 的尺寸、L 掩膜字节和腐蚀结果完全一致。
- 不修改 BWPDIY；在现有 `_install_render_compat()` 中只替换其 BWPro 调用入口。

- [ ] **Step 1: 写失败测试**

在 `tests/test_gui_builder.py` 的所有测试执行前保存上游原函数引用：

```python
from bwpdiy.render import pipeline as _DIY_PIPELINE
_REFERENCE_BUILD_ART_CLIP_CONTOUR = _DIY_PIPELINE._build_art_clip_contour
```

新增：

```python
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
```

- [ ] **Step 2: 确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_builder.py -k fast_contour`
Expected: FAIL，快速辅助不存在。

- [ ] **Step 3: 最小实现**

在 `client/gui/cardart.py` 新增：

```python
def _build_art_clip_contour_fast(frame, erode):
    from bwpdiy.render import pipeline

    mask = frame.getchannel("A").point(
        lambda value: 255 if value < pipeline.FRAME_CONTOUR_ALPHA else 0)
    width, height = mask.size
    values = bytearray(mask.tobytes())
    seeds = ([(x, 0) for x in range(width)]
             + [(x, height - 1) for x in range(width)]
             + [(0, y) for y in range(height)]
             + [(width - 1, y) for y in range(height)])
    total = width * height
    for x, y in seeds:
        start = y * width + x
        if values[start] != 255:
            continue
        values[start] = 128
        stack = [start]
        while stack:
            index = stack.pop()
            x = index % width
            neighbors = []
            if index >= width:
                neighbors.append(index - width)
            if index + width < total:
                neighbors.append(index + width)
            if x:
                neighbors.append(index - 1)
            if x + 1 < width:
                neighbors.append(index + 1)
            for neighbor in neighbors:
                if values[neighbor] == 255:
                    values[neighbor] = 128
                    stack.append(neighbor)
    filled = Image.frombytes("L", mask.size, bytes(values))
    shape = filled.point(lambda value: 0 if value == 128 else 255)
    if erode > 0:
        shape = shape.filter(ImageFilter.MinFilter(2 * erode + 1))
    return shape
```

在 `_install_render_compat()` 的既有幂等安装区执行 `pipeline._build_art_clip_contour = _build_art_clip_contour_fast`。该替换只使用局部内存，进程/线程均安全；保持上游 `_frame_geometry` 缓存键和腐蚀参数不变。

- [ ] **Step 4: 复验**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_builder.py tests/test_gui_prewarm.py tests/test_gui_battle.py`
Expected: PASS，包括占位图、卡面命中、真实 spawn 和外观回归。用相同真实 frame 对比单张上游/快速路径 wall time，并在最终全量测试和空缓存预热中记录实际收益。

### Task 5C: pytest worker 级静态卡图缓存

**Files:**
- Modify: `client/gui/cardart.py`、`client/gui/prewarm.py`、`client/gui/settings.py`、`tests/conftest.py`
- Test: `tests/test_gui_prewarm.py`

**Interfaces:**
- Produces: `client.gui.cardart.default_cache_dir() -> Path`；仅当 `BWP_CARDART_CACHE` 非空时返回该路径，否则保持 `~/.bwpro/cardart`。
- pytest 每个 xdist worker 通过 session 临时目录设置该变量；每个用例原有 `Path.home()` 临时目录仍独立。

- [ ] **Step 1: 写失败测试**

在 `tests/test_gui_prewarm.py` 新增：

```python
def test_cardart_cache_override_keeps_per_test_home(tmp_path, monkeypatch):
    from client.gui.cardart import default_cache_dir

    shared = tmp_path / "shared-cardart"
    monkeypatch.setenv("BWP_CARDART_CACHE", str(shared))
    monkeypatch.setattr(Path, "home", classmethod(lambda _cls: tmp_path / "case-home"))
    assert default_cache_dir() == shared
    monkeypatch.delenv("BWP_CARDART_CACHE")
    assert default_cache_dir() == tmp_path / "case-home" / ".bwpro" / "cardart"
```

`Path` 已在该测试文件可用或从 `pathlib` 导入。

- [ ] **Step 2: 确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_prewarm.py -k cache_override`
Expected: FAIL，`default_cache_dir` 不存在。

- [ ] **Step 3: 实现路径入口与 worker 隔离**

`client/gui/cardart.py`：

```python
def default_cache_dir() -> Path:
    override = os.environ.get("BWP_CARDART_CACHE")
    return Path(override) if override else Path.home() / ".bwpro" / "cardart"
```

把 `cardart.py`、`prewarm.py`、`settings.py` 中现有 `Path.home() / ".bwpro" / "cardart"` 默认路径统一改为该入口；显式 `cache_dir` 始终优先。

`tests/conftest.py` 新增 session fixture：

```python
@pytest.fixture(scope="session")
def shared_cardart_cache(tmp_path_factory):
    return tmp_path_factory.mktemp("cardart-cache")
```

让 autouse `isolated_home` 依赖该 fixture，并在现有 `Path.home` 打桩之外执行：

```python
monkeypatch.setenv("BWP_CARDART_CACHE", str(shared_cardart_cache))
```

这样同一 worker 的静态 PNG 可复用，不同 worker 不共享写入；用例自己的卡组、设置、DIY 与下载目录仍位于独立临时 HOME。

- [ ] **Step 4: 复验与性能测量**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_prewarm.py tests/test_gui_builder.py tests/test_gui_battle.py`
Expected: PASS，包含显式清空缓存、设置页重建和失败重试。
Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q --durations=50 > build/gui-probes/full-tests-shared-cache.txt 2>&1`
Expected: PASS；主上下文记录实际 wall time，未达到目标时不删除测试或隐瞒结果。

### Task 6: 文档、冻结冒烟与最终性能验收

**Files:**
- Modify: `docs/gui-design.md` 的渲染缓存、预热与测试说明
- Temporary only: `build/gui-probes/` 中既有探针和新增结果文本

- [ ] **Step 1: 同步实现文档**

记录共享 C YAML、官方库复用、首次显示式神录、4 个 spawn worker、直接 PNG 原子写入、关闭取消和默认 8 个 pytest worker。若实测与设计目标不同，只更新实际行为，不虚报倍率。

- [ ] **Step 2: 主上下文全量验证**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q`
Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`
Run: `git diff --check`
Expected: 全部通过。

- [ ] **Step 3: 构建并验证冻结路径**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe scripts/build_exe.py`
Expected: `releases/BWPro-v0.7.0.zip` 构建与离屏冒烟通过；确认冻结包加载 libyaml、spawn 预热正常、第二次预热全部 skipped，主窗口关闭无残留 worker。

- [ ] **Step 4: 同口径测量并清理探针**

- 启动：使用 `startup_probe.py` 对冻结 EXE 测量主窗口可见时间，对比 3.4–4.4 秒基线。
- 合成：使用空缓存和相同数据库运行最终 `prewarm_all`，对比 204.005 秒基线；目标 3–5 倍。
- 测试：对比约 470 秒基线，报告最终数字；未达到目标时保留安全改进并如实报告。
- 读取全部结果后删除 `build/gui-probes/` 中本轮生成的探针、截图、缓存和输出，不提交。

- [ ] **Step 5: 审查与提交**

核对 staged 清单不包含 `card_data_raw.md`、`library/`、本地 DIY、既有版本号修改或探针。使用中文 conventional commit；全绿后提交并 push，失败时报告而未提交的本地修改保持不动。
