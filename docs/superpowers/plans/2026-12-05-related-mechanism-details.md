# 详情关联机制框与式神录入口调整 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 移除式神录总览右键外观入口，并在三类详情中以文本机制框展示原描述引用的卡牌、实体与灵咒。

**Architecture:** 保留现有关键字提取和机制面板，只让文本扫描器可选接收当前环境数据库并解析引用。卡牌详情与对局式神详情传入各自数据库；不读取效果 op，不递归展开引用，不新增卡图列。

**Tech Stack:** Python 3.14、PySide6、pytest、Pillow/BWPDIY 机制框渲染。

## Global Constraints

- 设计依据：`docs/superpowers/specs/2026-12-05-related-mechanism-details-design.md`。
- 仅总览移除右键入口，列表内外观切换保留。
- 灵咒用 `frame="invocation"`，其余引用用 `frame="skill"`。
- 族名只展开 `token=true` 的 `族名·…` 卡牌；不展开普通构筑牌、不递归。
- 工作区已有其他未提交修改；本任务不自动 commit/push。

---

### Task 1: 式神录总览右键入口

**Files:**
- Modify: `client/gui/codex.py:276-293`
- Test: `tests/test_gui_appearance.py`

**Interfaces:**
- Consumes: `CardWidget.clicked`、`CardWidget.detail_clicked`。
- Produces: 总览仅连接左键；列表信号保持现状。

- [x] **Step 1: 写失败测试**

新增 `test_codex_overview_has_no_right_click_appearance`：构造 `ShikigamiCodexView`，保持总览页，分别发射 `overview_card.detail_clicked` 与 `clicked`；断言右键不调用 `CardAppearanceDialog`，左键后进入 `home_page`。

- [x] **Step 2: 验证失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_appearance.py -k overview`

Expected: 右键误调用外观弹窗或左键导航断言失败。

- [x] **Step 3: 最小实现**

删除 `select_shikigami()` 中这一行，其他连接不动：

```python
self.overview_card.detail_clicked.connect(self.show_card_appearance)
```

- [x] **Step 4: 验证通过**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_appearance.py -k codex`

Expected: 总览新用例与既有列表左键详情/右键外观用例均通过。

### Task 2: 原描述引用机制框

**Files:**
- Modify: `client/gui/mechanisms.py:59-163`
- Modify: `client/gui/widgets.py:478-484`
- Modify: `client/gui/details.py:147-163`
- Modify: `docs/gui-design.md`
- Test: `tests/test_gui_mechanisms.py`

**Interfaces:**
- Produces: `card_mechanisms(cdef, runtime=None, db=None) -> list[dict]`；新增可选 `db` 不改变旧调用。
- Consumes: 当前环境 `db.cards`、`db.shikigami`、`db.invocations`。

- [x] **Step 1: 写失败测试**

新增 `test_card_detail_renders_quoted_references_in_source_order`：构造含 `[瞬发]`、精确卡 `黄金羽`、灵咒 `梦魇` 的混合原文，断言顺序为 `瞬发/黄金羽/梦魇`，灵咒 frame 为 `invocation`，重复引用只出现一次，并检查 `CardDetailDialog` 实际生成对应标签。

新增 `test_card_references_expand_only_token_families_without_recursion`：构造 `委托·壹/贰` token 与普通同名前缀非 token，引用 `‘委托’` 和未知名称；断言仅两个 token 按 id 入列，关联卡自身引用不继续展开。

新增对局式神用例：基础主卡文本含精确灵咒引用，断言 `shikigami_mechanisms(game, ref)` 含对应灵咒框；形态存在时形态原文也走同一数据库。

- [x] **Step 2: 验证失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_mechanisms.py -k 'quoted_references or token_families'`

Expected: 旧实现缺少引用条目而失败。

- [x] **Step 3: 实现原文顺序扫描**

将 `_add_text` 改为接收可选 `db`，用单个正则扫描 `[…]`、`‘…’`、`「…」`、`『…』`：方括号继续 `_canonical_name`；引号先精确查灵咒，再查卡牌与非普通式神实体，最后按 id 展开匹配 `引用名 + "·"` 的 token 卡。条目文本分别使用 `InvocationDef.text`、卡牌/实体 `text`，空文本使用既有的中文占位说明；通过 `_add_mechanism` 去重。

`card_mechanisms()` 增加可选 `db` 并传给 `_add_text`。状态文本仍只扫描方括号机制，避免把当前状态说明误当原卡引用。

- [x] **Step 4: 接通所有详情**

`CardDetailDialog` 调用 `card_mechanisms(cdef, runtime, db)`；`shikigami_mechanisms()` 对主卡和形态分别调用 `card_mechanisms(..., db=game.db)`。其他运行时数值、状态列和关键字顺序不改。

- [x] **Step 5: 更新维护文档**

`docs/gui-design.md` 的详情说明补充：原描述高亮引用以机制框展示，灵咒用灵咒框，族名只展开 token，不递归；总览无右键外观入口。

- [x] **Step 6: 验证通过**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_mechanisms.py tests/test_gui_appearance.py tests/test_gui_battle.py tests/test_gui_builder.py tests/test_gui_codex.py`

Expected: 全部通过。

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q`

Expected: 全量通过；最后执行 `git diff --check`，不自动提交。
