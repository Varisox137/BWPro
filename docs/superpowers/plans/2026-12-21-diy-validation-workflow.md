# DIY Validation Workflow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 DIY 制作者提供机器可读能力目录、统一 doctor 命令和不污染当前进程的隔离校验。

**Architecture:** `diy/catalog.py` 直接从运行时注册表与 Pydantic 模型生成目录；`diy/doctor.py` 以当前 Python 启动子进程，在子进程中注册可信自有扩展并合并数据库。协议包导入复用同一隔离校验，成功后才落盘。

**Tech Stack:** Python 3.14、Pydantic 2、PyYAML、标准库 subprocess/json/pathlib、pytest。

## Global Constraints

- 不新增第三方依赖；Windows Git Bash 使用 `./.venv/Scripts/python.exe`。
- 不传输或执行下载包中的 Python；只有可信本地目录可在隔离子进程中执行 `mechanisms.py`。
- 保持现有内容哈希、id 唯一性、环境日期和存储布局不变。
- 不修改 `card_data_raw.md`，不为具体式神/卡牌增加专用分支。
- 测试按主题归入 `tests/test_diy_tooling.py`，迭代期只跑相关测试。

---

### Task 1: 能力目录与 JSON Schema

**Files:**
- Create: `diy/catalog.py`
- Create: `tests/test_diy_tooling.py`
- Modify: `diy/README.md`

**Interfaces:**
- Produces: `build_catalog() -> dict`；`write_catalog(path: Path) -> None`；`check_catalog(path: Path) -> bool`。
- CLI: `python -m diy.catalog --output <path>` 写入 UTF-8 JSON；`--check <path>` 在内容过时时返回非零。

- [ ] **Step 1: 写失败测试**

```python
def test_catalog_tracks_runtime_registries():
    from core.actions import ACTIONS
    from core.events import CORE_EVENTS
    from diy.catalog import build_catalog
    catalog = build_catalog()
    assert set(catalog["actions"]) == set(ACTIONS)
    assert set(catalog["events"]) == set(CORE_EVENTS)
    assert catalog["trigger_scopes"] == ["game", "hand", "deck"]
    assert "trigger_scope" in catalog["models"]["EffectBlock"]["properties"]
```

另测 `write_catalog` 后再 `check_catalog` 为真，修改 JSON 中一个动作名后为假。

- [ ] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_diy_tooling.py`
Expected: 因 `diy.catalog` 不存在而失败。

- [ ] **Step 3: 实现目录生成**

目录至少包含 `engine_version`、排序后的 `actions`、`events`、`pools`、`conditions`、`condition_keys`、`conditional_keyword_keys`、`target_extra_keys`、`dynamic_value_keys`、`count_value_keys`、`stat_auras`、`trigger_scopes`、带宿主和清除时机的 `ext_keys`，以及 `TargetSpec`、`Step`、`EffectBlock`、`PlayMethod`、`CardDef`、`ShikigamiDef`、`InvocationDef` 的 `model_json_schema()`。所有运行时集合在函数调用时读取，不保存静态副本。

- [ ] **Step 4: 验证并更新 README**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_diy_tooling.py`
Expected: 全部通过。README 增加生成和检查命令，说明目录由代码生成，不手工维护。

### Task 2: 子进程隔离的 doctor 与导入校验

**Files:**
- Create: `diy/doctor.py`
- Modify: `diy/store.py:86-103`
- Modify: `tests/test_diy_tooling.py`

**Interfaces:**
- Consumes: `diy.sync.read_package/validate_capabilities/database_from_package`、`diy.runtime._register_extensions/_merge`、`db.loader.CardDatabase.load`。
- Produces: `validate_path_isolated(path: Path) -> dict`；`validate_package_isolated(package: dict) -> dict`。
- CLI: `python -m diy.doctor <包目录>`；成功打印包 id、式神数和卡牌数，失败打印具体错误并非零退出。

- [ ] **Step 1: 写失败测试**

使用临时包目录和一张合法 DIY 卡，断言 `validate_path_isolated` 返回正确计数。再用一个会注册新事件的非法包验证：

```python
with pytest.raises(ValueError):
    validate_path_isolated(pack_dir)
assert "diy_doctor_probe" not in EVENT_TIMING
```

协议包路径另测合法包通过、非法 schema 抛出 `ValueError`；父进程始终不注册该包事件或机制。

- [ ] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_diy_tooling.py`
Expected: 因 `diy.doctor` 不存在而失败。

- [ ] **Step 3: 实现子进程协议**

父进程用 `subprocess.run([sys.executable, "-m", "diy.doctor", "--worker"], input=<JSON>, capture_output=True, text=True, timeout=60)`，禁止 shell。worker 请求支持两种负载：`{"path": "..."}` 或 `{"package": {...}}`。

路径模式只加载目标目录：在 worker 内调用 `_register_extensions(path)`，将 `CardDatabase.load(path)` 与官方库 `_merge`；协议模式调用 `validate_capabilities`、`database_from_package` 后 `_merge`。worker 输出单个 JSON 结果，至少含 `pack_id`、`shikigami`、`cards`；异常转为带错误文本的非零结果，父进程抛 `ValueError`。导入在 `save_download` 前调用 `validate_package_isolated`，不在父进程调用 `_merge`。

- [ ] **Step 4: 运行测试**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_diy_tooling.py tests/test_diy.py tests/test_diy_sync.py`
Expected: 全部通过，非法包的扩展在父进程中不可见。

### Task 3: 未来规划记录

**Files:**
- Modify: `diy/扩展架构设计.md`

- [ ] **Step 1: 增加“未来规划”章节**

记录但不实现：包级启停与版本差异、规则集/能力目录兼容性摘要、可选美术资源包、只编译到既有原语的 DSL。增加“测试模式”：对局控制台指令，以及生成卡牌、抽牌、伤害等常用调试指令的 GUI 入口；测试模式不得进入正式联机协议或影响正常对局。

- [ ] **Step 2: 文档复核**

确认这些条目不描述为已实现，不改变现有默认行为，并保留“不同步 Python 机制代码”的安全边界。
