# 构建产物清理调整 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 打包后仅保留本次 ZIP 与校验文件，并明确 GitHub 发布成功后删除本次校验文件。

**Architecture:** 将 `scripts/build_exe.py` 的多版本保留算法替换为以本次目标文件名为中心的精确清理；校验文件仍照常生成。发布后的删除属于现有手动 `gh` 流程，不新增自动发布脚本。

**Tech Stack:** Python 3.14、pathlib、pytest。

## Global Constraints

- 本次 `BWPro-v<当前版本>.zip` 和对应 `.zip.sha256` 必须保留。
- 其他版本 ZIP、旧式 EXE、其他 `.sha256` 均删除；无关文件不动。
- 清理仍在冒烟测试前执行，冒烟失败也不恢复旧产物。
- 不实际构建或发布，不删除当前真实 `releases/` 内容。

---

### Task 1: 精确清理与发布约定

**Files:**
- Modify: `scripts/build_exe.py:29-46,126-143`
- Modify: `tests/test_build_exe.py:124-183`
- Modify: `AGENTS.md:7`
- Modify: `docs/gui-design.md:70`

**Interfaces:**
- Produces: `_prune_releases(releases: Path, keep: Path) -> None`，其中 `keep` 是本次 ZIP 的完整路径。

- [x] **Step 1: 将旧清理测试改为新规则**

```python
def test_prune_releases_keeps_only_current_zip_and_checksum(tmp_path):
    build = importlib.import_module("scripts.build_exe")
    keep = tmp_path / "BWPro-v0.6.0.zip"
    keep.write_bytes(b"current")
    keep.with_name(keep.name + ".sha256").write_text("current", encoding="utf-8")
    for name in ("BWPro-v0.5.0.zip", "BWPro-v0.5.1.zip",
                 "BWPro-v0.6.0.exe", "BWPro-v0.4.1.exe"):
        (tmp_path / name).write_bytes(b"old")
    for name in ("BWPro-v0.5.0.zip.sha256", "BWPro-v0.6.0.exe.sha256",
                 "orphan.sha256"):
        (tmp_path / name).write_text("old", encoding="utf-8")
    unrelated = tmp_path / "notes.txt"
    unrelated.write_text("保留", encoding="utf-8")

    build._prune_releases(tmp_path, keep)

    assert {path.name for path in tmp_path.iterdir()} == {
        keep.name, keep.name + ".sha256", "notes.txt"}
```

同时把冒烟失败测试末尾的断言保留为“本次 ZIP 与本次 SHA-256 存在”，证明新规则不在冒烟失败时误删当前校验文件。

- [x] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_build_exe.py -k prune`
Expected: 新测试因旧函数仍保留多个版本且签名不同而失败。

- [x] **Step 3: 实现最小清理**

```python
def _prune_releases(releases: Path, keep: Path) -> None:
    """仅保留本次 ZIP 与校验；其他版本和游离 SHA-256 全部清理。"""
    checksum = keep.with_name(keep.name + ".sha256")
    for path in releases.iterdir():
        if path in (keep, checksum):
            continue
        if re.fullmatch(r"BWPro-v\d+\.\d+\.\d+\.(?:exe|zip)", path.name) \
                or path.suffix == ".sha256":
            path.unlink(missing_ok=True)
```

`main()` 改为 `_prune_releases(releases, destination)`，校验生成与打印保持原样。

- [x] **Step 4: 更新约定并运行测试**

`AGENTS.md` 与 `docs/gui-design.md` 写明：本地打包仅留本次 ZIP+SHA-256；GitHub Release 创建且全部资产上传成功后删除本地本次 SHA-256，失败保留。GitHub 每个二级版本只留最新三级 Release 的远端规则不变。

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_build_exe.py`
Expected: 全部通过；`git diff --check` 无错误。本任务不自动提交，是否提交由维护者另行指示。
