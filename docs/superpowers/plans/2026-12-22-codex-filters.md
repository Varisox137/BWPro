# 式神录筛选与单卡版本实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 保留详情环境栏，叠加全内容筛选，并在单卡详情中原地切换平衡性版本。

**Architecture:** 环境控件在总览与详情间复用；描述语料由当前环境数据库和既有机制提取器生成。详情持有当前定义及展示上下文，以局部重建完成版本切换。

**Tech Stack:** Python 3.14、PySide6、Pydantic、pytest。

## Global Constraints

- 保留当前未提交的召唤物显示修复，不覆盖既有工作。
- 未经用户明确要求不 commit。
- GUI 测试使用 `QT_QPA_PLATFORM=offscreen`。

---

### Task 1: 环境栏与全内容筛选

**Files:**
- Modify: `client/gui/codex.py`
- Test: `tests/test_gui_codex.py`

**Interfaces:**
- Produces: `ShikigamiCodexView._description_text(sid)` 与 `_matches_description(sid)`；结果仍由 `_render_shiki_list` 生成式神树。

- [ ] **Step 1: 写环境边界、控件往返和叠加筛选失败测试**

```python
def test_codex_filters_stack_and_description_includes_derived_mechanics(qapp, gdb):
    view = ShikigamiCodexView(gdb)
    view.search_edit.setText("书翁")
    view.description_edit.setText("衍生机制原文")
    assert view.selected_sid == 100118
    view.description_edit.setText("不存在于任何描述的文本")
    assert view.shiki_list.topLevelItemCount() == 0
```

另断言：详情中 `env_combo` 位于 `home_filters`，总览时位于 `overview_filters`；早于 selected 式神发布日期的 `change_environment` 不改变 `current_env()`；全名输入不启用正则。

- [ ] **Step 2: 运行并确认当前缺少行为**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_codex.py -k "filters_stack or environment"`

- [ ] **Step 3: 实现共享环境栏与筛选**

```python
def _matches_description(self, sid):
    query = self.description_edit.text()
    if not query:
        return True
    text = self._description_text(sid)
    if not self.regex_checkbox.isChecked():
        return query.casefold() in text.casefold()
    try:
        return re.search(query, text) is not None
    except re.error as error:
        self.description_edit.setToolTip(f"正则无效：{error}")
        return self._last_regex_valid
```

`_description_text` 汇总当前环境下式神、所属/协战卡、相关实体及 `card_mechanisms(..., db=self.edb)` 文本。`_render_shiki_list` 在筛选前清除旧 tooltip；合法正则更新 `_last_regex_valid`，无效输入保留当前树。

- [ ] **Step 4: 复跑筛选测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_codex.py`

### Task 2: 单卡版本原地切换

**Files:**
- Modify: `client/gui/widgets.py`
- Test: `tests/test_gui_builder.py`

**Interfaces:**
- Produces: `CardDetailDialog.version_combo: QComboBox | None` 与 `_change_version(date)`。

- [ ] **Step 1: 写单版本隐藏与多版本切换失败测试**

```python
def test_card_detail_switches_version_in_place(qapp, gdb):
    dialog = CardDetailDialog(gdb.cards[10060405], gdb)
    assert dialog.version_combo is not None
    original = dialog.card_widget
    dialog.version_combo.setCurrentIndex(0)
    assert dialog.card_widget.cdef.version == 20210330
    assert dialog.card_widget is not original
    assert dialog.isVisible()
```

另用仅一个版本的卡断言 `version_combo is None`，并检查版本框位于底部左侧、关闭按钮仍在右侧。

- [ ] **Step 2: 运行并确认当前无版本控件**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_builder.py -k version_in_place`

- [ ] **Step 3: 实现版本读取与原地重建**

```python
def _change_version(self, date):
    db = self._base_db.at_date(date)
    cdef = db.cards.get(self._cdef.id) or db.shikigami.get(self._cdef.id)
    if cdef is not None:
        self._set_cdef(cdef)
```

`_set_cdef` 更新窗口标题，并以原 runtime/art_options/level_color/status_entries 重建 card/status/mechanism 控件；旧控件先 hide 再 deleteLater，布局宽度按新 sizeHint 收束。

- [ ] **Step 4: 复跑详情测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_builder.py tests/test_gui_mechanisms.py -k "detail or version"`

### Task 3: 文档与验证

**Files:**
- Modify: `docs/gui-design.md`、`docs/superpowers/plans/2026-12-22-codex-filters.md`

- [ ] **Step 1: 同步设计文档**

记录共享环境控件、全内容叠加筛选、描述语料、无效正则行为及单卡版本原地切换。

- [ ] **Step 2: 离屏复核并全量验证**

检查总览搜索区、详情环境栏和版本弹窗；运行：

```bash
PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate
```

- [ ] **Step 3: 检查差异**

运行 `git diff --check` 与 `git status --short`，不擅自提交。
