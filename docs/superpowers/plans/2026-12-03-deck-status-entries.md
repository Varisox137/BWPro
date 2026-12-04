# 卡牌状态标记与详情 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为占卜已知卡提供安全的状态标记、可点击详情，并实现加护/蚀印离手移除。

**Architecture:** `client/presentation.py` 生成有序、脱敏的 `status_entries`。引擎仅负责加护/蚀印生命周期；服务端仅转发这些展示条目；牌库与单卡详情共用条目，但分别负责图标与机制框呈现。

**Tech Stack:** Python 3.14、PySide6、PyYAML、pytest。

## Global Constraints

- 状态类型顺序固定为：已展示、加护、蚀印、缘结、梦魇、诅咒。
- `mods.shelter` / `mods.etch` 是有序效果文本列表；离开手牌时删除，回手不恢复。
- 联机已知卡只增加 `status_entries`，不得下发原始 mods/invocations；未知牌不得含身份或状态。
- 单状态使用同名 badge，多状态使用 `assets/badges/多状态.png`；图片均保持比例。
- 不修改 `card_data_raw.md`；测试按机制命名。

---

### Task 1: 共享状态条目与离手生命周期

**Files:**
- Modify: `client/presentation.py`
- Modify: `core/engine.py`（`move_card` 的手牌迁出分支）
- Test: `tests/test_deck_info.py`

**Interfaces:**
- Produces: `card_status_entries(card, db) -> list[dict[str, str]]`，接受 CardInstance 或已序列化 dict，返回仅含 `name`/`text` 的有序列表。

- [ ] **Step 1: 写失败测试**

```python
def test_card_status_entries_are_ordered_and_remove_hand_only_effects(db, make_game):
    game = make_game()
    card = game.current.deck[0]
    card.mods.update({"revealed": True, "shelter": ["加护效果"], "etch": ["蚀印效果"]})
    card.invocations.extend([{"name": "梦魇"}, {"name": "梦魇"}])
    game.move_card(game.current, card, "hand")
    assert [e["name"] for e in card_status_entries(card, game.db)] == [
        "已展示", "加护", "蚀印", "梦魇"]
    game.move_card(game.current, card, "graveyard")
    assert "shelter" not in card.mods and "etch" not in card.mods
    assert card.mods["revealed"] is True
```

- [ ] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_deck_info.py -k card_status_entries -n 0`
Expected: 因 `card_status_entries` 不存在或离手字段未清除而失败。

- [ ] **Step 3: 最小实现**

在 `client/presentation.py` 增加读取对象/dict 的小辅助及 `card_status_entries`：先加已展示，再按 shelter、etch 逐项保留文本，再按固定灵咒顺序去重并读取 `db.invocations[name].text`。未知名称放在已知灵咒之后并保持首次出现顺序。在 `move_card` 确认原区域为 hand、目标区域不是 hand 时执行：

```python
for key in ("shelter", "etch"):
    card.mods.pop(key, None)
```

- [ ] **Step 4: 运行并确认通过**

Run: 同 Step 2，并补跑 `tests/test_reveal.py -n 0`。
Expected: 全部通过。

---

### Task 2: 联机脱敏状态条目

**Files:**
- Modify: `server/room.py`（`_online_deck_info`）
- Test: `tests/test_deck_info.py`

**Interfaces:**
- Consumes: `card_status_entries(card, game.db)`。
- Produces: 已知卡组条目中的 `card.status_entries`；不再遗漏当前可见状态。

- [ ] **Step 1: 扩展现有联机测试**

在 `test_online_deck_info_is_per_viewer_and_never_serializes_unknown_ids` 的已知卡上加入 `mods.shelter=["加护效果"]`，断言：

```python
assert source_groups[0]["card"]["status_entries"] == [
    {"name": "加护", "text": "加护效果"}, {"name": "梦魇", "text": game.db.invocations["梦魇"].text}]
assert "mods" not in source_groups[0]["card"]
assert "invocations" not in source_groups[0]["card"]
assert "status_entries" not in source_groups[1]
```

- [ ] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_deck_info.py::test_online_deck_info_is_per_viewer_and_never_serializes_unknown_ids -n 0`
Expected: 已知卡缺少 `status_entries` 而失败。

- [ ] **Step 3: 最小实现**

`_online_deck_info` 对已知卡仅输出 uid/id 与计算后的 status_entries：

```python
{**group, "card": {
    "uid": group["card"].get("uid"), "id": group["card"].get("id"),
    "status_entries": card_status_entries(group["card"], game.db),
}}
```

- [ ] **Step 4: 运行并确认通过**

Run: 同 Step 2；再跑整个 `tests/test_deck_info.py -n 0`。
Expected: 全部通过。

---

### Task 3: 牌库图标与已知卡点击

**Files:**
- Modify: `client/gui/deck_info.py`
- Test: `tests/test_gui_deck_info.py`

**Interfaces:**
- Consumes: `card_status_entries`；已知卡dict可自带 `status_entries`，热坐对象则由客户端计算。
- Produces: `DeckInfoDialog.detail_requested = Signal(object)`；`_DeckGroupWidget.status_entries` 与图标叠加。

- [ ] **Step 1: 写失败 GUI 测试**

构造含梦魇+缘结的已知卡与未知区间，记录 `ui_pixmap` 调用并模拟左键：

```python
assert [entry["name"] for entry in card_widget.status_entries] == ["缘结", "梦魇"]
assert used.count("badges/多状态.png") == 1
assert used.count("badges/梦魇.png") == 0
card_widget.clicked.emit()
assert opened == [card_widget.status_entries]
```

另加单梦魇用例，断言使用 `badges/梦魇.png` 且图片显示宽高相等。

- [ ] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_deck_info.py -k status -n 0`
Expected: 因状态条目、点击信号或图标叠加不存在而失败。

- [ ] **Step 3: 最小实现**

已知卡根据 `status_entries` 求不同 `name` 的类型集合，选择对应 badge 或多状态；使用 `ui_pixmap(...).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)`，在 `art_label` 上缘以透明背景叠加。`_DeckGroupWidget` 增加 `clicked = Signal()`，左键释放时发出；`DeckInfoDialog.detail_clicked` 转发携带该卡 status_entries 与 cdef 的对象。未知卡不启用点击。

- [ ] **Step 4: 运行并确认通过**

Run: 同 Step 2，再跑整个 `tests/test_gui_deck_info.py -n 0`。
Expected: 全部通过。

---

### Task 4: 单卡当前状态列与详情接线

**Files:**
- Modify: `client/gui/widgets.py`（`CardDetailDialog`）
- Modify: `client/gui/battle.py`、`client/gui/online.py`（牌库详情打开单卡）
- Modify: `docs/gui-design.md`
- Test: `tests/test_gui_deck_info.py`、`tests/test_gui_battle.py`

**Interfaces:**
- Consumes: Task 3 的已知卡点击事件和 `status_entries`。
- Produces: `CardDetailDialog(..., status_entries=[])`；`status_panel` 仅在非空时创建并位于大卡图与原机制列之间。

- [ ] **Step 1: 写失败测试**

打开含 shelter 文本与两种灵咒的详情，断言 `status_panel` 中的文本依次为加护效果、灵咒文本，且无状态时不存在空白状态列。点击牌库已知卡后断言打开详情的 `status_entries` 与点击卡一致。

- [ ] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_deck_info.py tests/test_gui_battle.py -k 'status_entries or deck_detail' -n 0`
Expected: 因详情参数/当前状态列未实现而失败。

- [ ] **Step 3: 最小实现**

`CardDetailDialog` 新增可选 `status_entries`，用现有 `mechanism_panel` 构造状态列并在大卡图之后、原机制列之前插入。牌库点击槽调用现有 `CardDetailDialog(cdef, db, parent, status_entries=entries)`；在线与热坐均使用弹窗内保存的 cdef 和脱敏条目。更新 `docs/gui-design.md` 的牌库与详情约定。

- [ ] **Step 4: 运行并确认通过**

Run: 上述测试及 `tests/test_gui_divination.py -n 0`。
Expected: 全部通过；`git diff --check` 无错误。
