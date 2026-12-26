# 对局选择弹窗挂起与恢复 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 对局内所有选择弹窗的标题栏关闭操作只挂起界面，玩家可从回合按钮左侧恢复原弹窗并继续作答。

**Architecture:** 在 `HotseatView` 统一保存唯一的挂起弹窗引用，普通选择、占卜和使用方式弹窗仅负责把标题栏关闭事件转交视图。恢复时重新显示同一弹窗实例，不重建、不作答；挂起状态沿用现有 `_inputs_open()` 输入锁，右键详情信号保持可用。

**Tech Stack:** Python 3.14、PySide6、pytest、QTest。

## Global Constraints

- 版本统一更新为 `0.8.2`，同步 `core/version.py`、`pyproject.toml`、构建/更新测试和发布说明。
- 标题栏关闭不是取消、默认作答或确认；弹窗内部“取消”按钮继续执行原有取消逻辑。
- 保留弹窗当前选项、选择状态和占卜排列，恢复同一对象。
- 挂起时禁止回合、升级、出击和出牌等主动操作，但允许右键查看详情。
- 不修改用户已有的 `library/经典/cards/八叶镜的彼端.yaml` 删除改动。

---

### Task 1: 弹窗挂起、恢复与输入锁

**Files:**
- Modify: `client/gui/battle.py`
- Modify: `client/gui/divination.py`
- Modify: `client/gui/battle_scene.py`
- Test: `tests/test_gui_battle.py`

**Interfaces:**
- Produces: `HotseatView.suspend_choice_dialog(dialog) -> None`：记录并隐藏指定弹窗，显示“返回弹窗”按钮并刷新输入锁。
- Produces: `HotseatView.restore_choice_dialog() -> None`：清除挂起状态，隐藏恢复按钮并重新显示原弹窗。
- Consumes: `HotseatView.choice_dialog`、`HotseatView.usage_dialog`、`HotseatView._inputs_open()` 和 `BattleScene.add_control()`。

- [x] **Step 1: 写普通选择弹窗的失败回归测试**

在 `tests/test_gui_battle.py` 新增测试，创建真实 `deck_top_pick`，通过 `QCloseEvent` 触发标题栏关闭，断言原弹窗隐藏但未销毁、恢复按钮显示、主动操作被锁、恢复后同一实例重新显示：

```python
def test_pending_choice_close_suspends_and_restores_same_dialog(qapp, db, view):
    from PySide6.QtGui import QCloseEvent

    cid = 10010151
    db.cards[cid] = F.card(cid, token=True,
                           steps=[F.Step(op="deck_top_pick", count=2, times=1)])
    start(view, mulligan=False)
    card = F.give(view.game, 0, cid)
    view.refresh()
    settle(view)
    view.play_card(card.uid)
    settle(view)
    dialog = view.choice_dialog
    event = QCloseEvent()
    dialog.closeEvent(event)
    assert dialog.isHidden()
    assert view._suspended_dialog is dialog
    assert view.return_dialog_button.isVisible()
    assert not view._inputs_open()
    assert not view.end_turn()
    view.return_dialog_button.click()
    assert view.choice_dialog is dialog
    assert not dialog.isHidden()
    assert view._suspended_dialog is None
    assert not view.return_dialog_button.isVisible()
```

- [x] **Step 2: 运行测试并确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py::test_pending_choice_close_suspends_and_restores_same_dialog`
Expected: FAIL，当前没有挂起引用与恢复按钮。

- [x] **Step 3: 实现统一挂起与恢复**

在 `HotseatView` 增加 `_suspended_dialog = None`，创建 `return_dialog_button = QPushButton("返回弹窗")` 并通过 `("return_dialog",)` 加入场景；在 `layout_positions()` 将该按钮放在 `end_turn` 左侧并保持垂直居中。实现：

```python
def suspend_choice_dialog(self, dialog) -> None:
    if dialog is not self.choice_dialog and dialog is not self.usage_dialog:
        return
    self._suspended_dialog = dialog
    dialog.hide()
    self.battle_scene.return_dialog_item.show()
    self._update_input_widgets()

def restore_choice_dialog(self) -> None:
    dialog = self._suspended_dialog
    if dialog is None:
        return
    self._suspended_dialog = None
    self.battle_scene.return_dialog_item.hide()
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()
    self._update_input_widgets()
```

`_inputs_open()` 增加 `self._suspended_dialog is None`；`end_turn()` 增加输入锁检查；`_clear_usage()`、`_close_choice_dialog()`、`start_game()`、会话重置和返回主菜单时清除失效的挂起引用及按钮。`_sync_pending_choice()` 在相同弹窗已挂起时不得直接返回或重复显示。

- [x] **Step 4: 转发两类弹窗的标题栏关闭**

`ChoiceDialog.closeEvent()` 忽略默认 `reject()`，调用 `self.parent().suspend_choice_dialog(self)`；保留 `reject()` 给显式“取消”按钮。`DivineDialog.closeEvent()` 先释放拖拽鼠标，再忽略默认关闭并转交同一挂起方法，不调用 `super().closeEvent()`。

- [x] **Step 5: 运行普通选择测试并确认通过**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py::test_pending_choice_close_suspends_and_restores_same_dialog`
Expected: PASS。

### Task 2: 占卜、使用方式和联机回归

**Files:**
- Test: `tests/test_gui_battle.py`
- Test: `tests/test_gui_online.py`
- Modify: `client/gui/battle.py`（仅修复回归暴露的问题）

**Interfaces:**
- Consumes: Task 1 的 `suspend_choice_dialog()`、`restore_choice_dialog()`、`_suspended_dialog` 和 `return_dialog_button`。
- Produces: 可重复验证的占卜排列保留、使用方式恢复、联机状态刷新清理行为。

- [x] **Step 1: 添加占卜与使用方式回归测试**

占卜测试先把一张牌拖到底部，再关闭并恢复，断言 `top_cards`/`bottom_cards` 与 `placements()` 不变且没有发送确认。使用方式测试关闭弹窗后断言 `_usage_pending` 保留、不能结束回合，恢复后选择原选项可正常出牌。

- [x] **Step 2: 添加联机状态边界测试**

在 `tests/test_gui_online.py` 复用真实 pending state：挂起后 `reset_session()` 必须隐藏恢复按钮并清除 `_suspended_dialog`；再次 `set_state()` 创建新弹窗，不得恢复旧会话弹窗。

- [x] **Step 3: 运行新增测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k "suspend or restore" tests/test_gui_online.py -k "suspend or reset"`
Expected: 新增用例全部 PASS；若参数优先级导致文件未被全部选择，分别运行两个文件的关键字筛选。

- [x] **Step 4: 运行既有 GUI 回归**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py tests/test_gui_online.py`
Expected: PASS，无既有取消、作答、会话重置行为回归。

### Task 3: 版本与发布说明

**Files:**
- Modify: `core/version.py`
- Modify: `pyproject.toml`
- Modify: `client/gui/notices.py`
- Modify: `tests/test_build_exe.py`
- Modify: `tests/test_update.py`

**Interfaces:**
- Consumes: Task 1–2 已验证的行为。
- Produces: 应用、构建脚本与更新检查一致报告 `0.8.2`。

- [x] **Step 1: 更新版本与说明**

将三处版本常量/断言改为 `0.8.2`，在 `RELEASE_NOTES` 顶部增加：

```python
"0.8.2": """- 对局选择弹窗可通过标题栏暂时隐藏，并从回合按钮左侧恢复。
- 弹窗挂起期间保留当前选择与占卜排列，禁止主动操作但仍可右键查看详情。""",
```

- [x] **Step 2: 运行版本和发布说明测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_build_exe.py tests/test_update.py tests/test_gui_notices.py`
Expected: PASS。
