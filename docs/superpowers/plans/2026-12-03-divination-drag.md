# 占卜双区拖拽弹窗 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 将占卜改为上下双区自由拖拽排序，并在“完成占卜”后通过一条指令原子提交结果。

**Architecture:** 新增独立的 `DivineDialog`，只管理 `CardOption` 的临时上下区顺序与拖拽显示；`HotseatView` 在占卜挂起时打开该弹窗。引擎的 `choose` 在保留逐张作答的同时接受完整 `placements`，统一校验并重排牌库，联机因此只等待一次服务端状态更新。

**Tech Stack:** Python 3.14、PySide6、现有 `CardWidget`/`CardOption`、pytest + pytest-xdist。

## Global Constraints

- 上方从左到右为牌库顶向下；下方从左到右为牌库底向上。
- 初始全部卡牌按 `pending["options"]` 顺序位于上方。
- 确认前不得移动牌库或触发效果；拖动落位仅以 `confirm=false` 镜像临时排列，确认后禁用输入且只结算一次。
- 拖动时源区域立即缩进，目标插入位置显示竖线；弹窗外松手恢复拖动前顺序。
- 占卜上下区及其他横向卡牌弹窗默认显示五张卡；超出后隐藏横向滚动条，以空白处左右拖动平移。
- 超时：普通选择随机、多择使用方式不使用、调度保留现状、占卜按最近镜像排列完成。
- 手牌与占卜卡图为原生高度 50%（256px）；出牌拖动残影为 25%（128px）。
- 不改原版卡面文本，不引入新依赖；编辑使用精准替换。
- 测试命令：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q`；本批只跑相关测试文件，不做无必要全量测试。

---

### Task 1: 引擎批量占卜作答

**Files:**
- Modify: `core/engine.py:1408,1541-1572`
- Test: `tests/test_divination.py`

**Interfaces:**
- Consumes: 现有 `{"op":"choose", "player":int, "uid":int, "zone":"top"|"bottom"}`。
- Produces: 新增 `placements=[{"uid":int,"zone":"top"|"bottom"}, ...]` 与 `confirm=bool`；`confirm=false` 只镜像完整排列，`confirm=true` 原子结算。内部 `_apply_divine_placements(pending, placements)` 共用结算。

- [x] **Step 1: 写批量顺序、镜像与校验的失败测试**

```python
def test_divine_batch_placements_match_sequential_order(db, make_game):
    _divine_card(db, count=4)
    game = make_game()
    game.state.players[0].orb = 3
    original = list(game.state.players[0].deck)
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    game.apply({"op": "choose", "player": 0, "confirm": True, "placements": [
        {"uid": original[2].uid, "zone": "top"},
        {"uid": original[0].uid, "zone": "top"},
        {"uid": original[1].uid, "zone": "bottom"},
        {"uid": original[3].uid, "zone": "bottom"},
    ]})
    assert game.state.players[0].deck == [
        original[2], original[0], *original[4:], original[1], original[3]]


def test_divine_mirror_does_not_move_cards(db, make_game):
    _divine_card(db, count=2)
    game = make_game()
    game.state.players[0].orb = 3
    original = list(game.state.players[0].deck)
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    placements = [{"uid": original[1].uid, "zone": "top"},
                  {"uid": original[0].uid, "zone": "bottom"}]
    game.apply({"op": "choose", "player": 0, "placements": placements, "confirm": False})
    assert game.state.players[0].deck == original
    assert game.state.pending_choice["placements"] == placements


def test_divine_batch_rejects_duplicate_without_mutating_deck(db, make_game):
    _divine_card(db, count=2)
    game = make_game()
    game.state.players[0].orb = 3
    original = list(game.state.players[0].deck)
    card = factories.give(game, 0, DIVINE_CARD)
    game.apply({"op": "play_card", "uid": card.uid})
    with pytest.raises(IllegalAction):
        game.apply({"op": "choose", "player": 0, "confirm": True, "placements": [
            {"uid": original[0].uid, "zone": "top"},
            {"uid": original[0].uid, "zone": "bottom"},
        ]})
    assert game.state.players[0].deck == original
```

- [x] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_divination.py -k "batch or mirror"`
Expected: 用例因 `placements`/`confirm` 尚未被完整处理而失败，且不是语法或夹具错误。

- [x] **Step 3: 提取共同结算并校验批量输入**

在 `_COMMAND_KEYS["choose"]` 加入 `placements`、`confirm`。`_cmd_divine_choose` 先验证作答方；完整批量结果必须长度等于 `options`、uid 集合相等且无重复、zone 合法。`confirm=false` 仅复制到 `pending["placements"]` 并返回；`confirm=true` 写逐张日志并调用共同结算。旧逐张路径保留，最后一张时调用共同结算：

```python
def _apply_divine_placements(self, pending: dict, placements: list[dict]) -> None:
    top = [item["uid"] for item in placements if item["zone"] == "top"]
    bottom = [item["uid"] for item in placements if item["zone"] == "bottom"]
    player = self.state.players[pending["target_player"]]
    selected = {card.uid: card for card in player.deck if card.uid in set(top + bottom)}
    rest = [card for card in player.deck if card.uid not in selected]
    player.deck[:] = ([selected[uid] for uid in top] + rest
                      + [selected[uid] for uid in bottom])
    src = pending.get("source")
    source = Ref(player=src[0], shikigami=src[1]) if src else None
    self.state.pending_choice = None
    self.emit("on_divine", player=pending["target_player"], source=source,
              source_player=pending["source_player"], count=pending["count"])
    self._resume_suspended()
```

任何校验失败都发生在修改 pending、写日志和重排牌库之前。

- [x] **Step 4: 运行整个占卜引擎测试文件**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_divination.py`
Expected: 全部通过，旧的逐张顺序和权限行为不变。

### Task 2: 五卡平移容器与双区拖拽弹窗

**Files:**
- Create: `client/gui/panning.py`
- Create: `client/gui/divination.py`
- Test: `tests/test_gui_divination.py`

**Interfaces:**
- Produces: `PanScrollArea` 隐藏水平滚动条，提供 `begin_pan(global_pos)`、`update_pan(global_pos)`、`end_pan()` 和内部滚动值；只有空白处按下才启动。
- Produces: `DivineDialog(view, options, pending)`；`placements() -> list[dict]`；`order_changed = Signal(list)`；`confirmed = Signal(list)`；`detail_clicked = Signal(object)`。

- [x] **Step 1: 写初始顺序、跨区拖动、五卡视口和提交映射的失败测试**

使用三个真实 `CardOption`，调用公开拖动入口，避免测试依赖操作系统级事件：

```python
def test_divine_dialog_drag_and_bottom_submission_order(qapp, hotseat):
    dialog = hotseat.choice_dialog
    assert [card.option.answer for card in dialog.top_cards] == [first.uid, second.uid, third.uid]
    dialog.begin_drag(dialog.top_cards[0])
    dialog.update_drag(dialog.top_cards[0], dialog.bottom_center_global())
    dialog.finish_drag(dialog.top_cards[0])
    assert [card.option.answer for card in dialog.top_cards] == [second.uid, third.uid]
    assert [card.option.answer for card in dialog.bottom_cards] == [first.uid]
    assert dialog.placements() == [
        {"uid": second.uid, "zone": "top"},
        {"uid": third.uid, "zone": "top"},
        {"uid": first.uid, "zone": "bottom"},
    ]
```

另加四牌用例：下方界面从左到右为 `[第四张, 第三张]` 时，提交底部顺序必须为 `[第三张, 第四张]`。六牌用例断言每区视口仍为五卡宽、水平条隐藏且范围大于零；调用 `begin_pan`/`update_pan` 后滚动值改变。拖动期间断言插入线可见且源区已缩进，弹窗外松手恢复顺序。

- [x] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_divination.py -k "drag or pan"`
Expected: 因 `PanScrollArea`/`DivineDialog` 尚不存在而失败。

- [x] **Step 3: 实现平移容器与拖拽状态**

`PanScrollArea` 将水平条设为 `ScrollBarAlwaysOff`，记录空白按下时的全局横坐标和滚动值，移动时设置 `horizontalScrollBar().setValue(start_value - delta_x)`，松开清除状态。卡牌子控件不启动平移。

`DivineDialog` 的上、下区各使用一个五卡宽 `PanScrollArea`，中间放置横线与区域标签；拖牌在弹窗顶层随全局指针移动，两个视口的空白拖动互不冲突。核心映射固定为：

```python
class DivineDialog(QDialog):
    order_changed = Signal(list)
    confirmed = Signal(list)
    detail_clicked = Signal(object)

    def placements(self) -> list[dict]:
        top = [{"uid": card.option.answer, "zone": "top"} for card in self.top_cards]
        bottom = [{"uid": card.option.answer, "zone": "bottom"}
                  for card in reversed(self.bottom_cards)]
        return top + bottom
```

`begin_drag` 保存 `[zone, index]` 并移出源列表；`update_drag` 选择目标区、计算插入索引并显示竖线；`finish_drag` 落位或恢复快照，重排后发出 `order_changed.emit(self.placements())`。右键只发详情信号；确认时禁用输入并发出 `confirmed`。

- [x] **Step 4: 运行拖拽/平移测试并离屏检查**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_divination.py -k "drag or pan or bottom_submission"`
Expected: 全部通过。读取临时离屏截图，确认五卡视口、上下方向、中央横线、插入线及按钮边距，随后清理截图。

### Task 3: 接入热坐/联机及所有横向卡牌弹窗

**Files:**
- Modify: `client/gui/battle.py:67-240,1114-1157`
- Modify: `client/gui/online.py:171-270`
- Modify: `client/gui/widgets.py:231-341`
- Modify: `client/gui/deck_info.py`
- Modify: `client/gui/player_details.py`
- Modify: `server/room.py:750-777`
- Test: `tests/test_gui_divination.py`, `tests/test_gui_deck_info.py`, `tests/test_gui_battle.py`
- Modify: `docs/gui-design.md`

**Interfaces:**
- Consumes: `DivineDialog.order_changed/confirmed/detail_clicked` 与 `PanScrollArea`。
- Produces: `HotseatView.answer_divination(placements: list[dict], confirm: bool = True) -> bool`；`choice_dialog` 可持有 `DivineDialog`，沿用现有关闭管理。

- [x] **Step 1: 写确认、镜像和通用平移的失败测试**

```python
def test_hotseat_divine_dialog_commits_only_on_confirmation(qapp, hotseat):
    dialog = hotseat.choice_dialog
    original = list(hotseat.game.state.players[0].deck)
    dialog.begin_drag(dialog.top_cards[0])
    dialog.update_drag(dialog.top_cards[0], dialog.bottom_center_global())
    dialog.finish_drag(dialog.top_cards[0])
    assert hotseat.game.state.players[0].deck == original
    assert hotseat.game.state.pending_choice["placements"] == dialog.placements()
    dialog.done_button.click()
    qapp.processEvents()
    assert hotseat.game.state.pending_choice is None
    assert hotseat.game.state.players[0].deck[-1] is original[0]
```

联机假视图断言：落位发送 `confirm=false` 且不进入 `_awaiting_state`；确认只发送一条 `confirm=true` 的最终指令，重复点击不增加。`CardChoiceView`、`DeckInfoDialog`、`PlayerDetailDialog` 的水平条均为 `ScrollBarAlwaysOff`，超宽时仍可通过 `PanScrollArea` 入口改变滚动值。牌库详情保留已知卡、连续未知卡背及位置序号，并以五卡视口展示。

- [x] **Step 2: 运行并确认旧实现失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_divination.py tests/test_gui_deck_info.py tests/test_gui_battle.py -k "confirmation or online or pan or horizontal"`
Expected: 旧弹窗缺少拖拽/镜像，或仍显示水平滚动条而失败。

- [x] **Step 3: 接入专用弹窗、镜像与共用平移容器**

`_sync_pending_choice` 为占卜创建 `DivineDialog`，连接 `order_changed` 到 `confirm=false`、`confirmed` 到 `confirm=true`：

```python
def answer_divination(self, placements: list[dict], confirm: bool = True) -> bool:
    pending = self.game.state.pending_choice if self.game is not None else None
    if pending is None or pending.get("kind") != "divine":
        return False
    return self.apply_command({
        "op": "choose", "player": pending["player"],
        "placements": placements, "confirm": confirm})
```

`OnlineBattleView` 的镜像分支通过现有 `send_command` 发送同一条指令，但不设置 `_awaiting_state`；最终确认仍走 `apply_command`。服务端 `_apply_and_broadcast` 在合法 `divine + confirm=false` 后直接返回，不广播无意义状态；非法镜像仍返回错误。只有确认后的新状态关闭弹窗，失败时恢复可用。

`CardChoiceView` 改为继承 `PanScrollArea`；`DeckInfoDialog` 和 `PlayerDetailDialog` 改用同类容器并隐藏水平条。删除 `ChoiceDialog.divine_zone` 与旧顶/底下拉框。牌库详情采用顶部说明、单排卡图/卡背和下方序号的参考布局。

- [x] **Step 4: 更新说明并运行相关测试**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_divination.py tests/test_gui_divination.py tests/test_gui_deck_info.py tests/test_gui_online.py tests/test_gui_battle.py`
Expected: 全部通过；`git diff --check` 无错误。

### Task 4: 服务端分类超时默认处理

**Files:**
- Modify: `server/room.py:905-954`
- Test: `tests/test_server.py`
- Test: `tests/test_divination.py`

**Interfaces:**
- Consumes: 当前 `pending_choice`、占卜最近镜像 `placements`、既有 `rng`。
- Produces: `_timeout_choice_command(pending) -> tuple[dict, str]` 返回一次默认作答及对应提示；调用方循环到挂起结束，再执行现有升级/结束回合。

- [x] **Step 1: 写分类超时失败测试**

在 `tests/test_server.py` 增加：
- `test_turn_timeout_divine_keeps_mirrored_order`：四张占卜牌镜像为顶 `[2,0]`、底 `[1,3]`，超时后牌库严格等于 `[2,0,*rest,1,3]`，无随机占卜日志。
- `test_turn_timeout_divine_without_mirror_keeps_original_top`：无镜像时牌库完全不变。
- `test_turn_timeout_battle_mulligan_finishes_without_extra_swap`：战中调度保留已换手牌，超时只发送无 uid 的 `choose` 并结束挂起。
- 保留普通 `deck_top_pick` 随机选择测试；增加多择使用方式打开但未作答时，超时未使用卡牌且正常结束回合。

- [x] **Step 2: 运行并确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_server.py -k "timeout and (divine or mulligan or usage)"`
Expected: 占卜仍随机置顶/置底、战中调度仍随机换牌，因此新用例失败。

- [x] **Step 3: 实现默认作答分派**

```python
def _timeout_choice_command(self, pending: dict) -> tuple[dict, str]:
    kind = pending.get("kind")
    cmd = {"op": "choose", "player": pending["player"]}
    if kind == "divine":
        placed = list(pending.get("placements", []))
        used = {item["uid"] for item in placed}
        placed += [{"uid": uid, "zone": "top"} for uid in pending["options"]
                   if uid not in used]
        cmd.update(placements=placed, confirm=True)
        return cmd, "占卜超时，按当前排列完成"
    if kind == "mulligan_pick":
        return cmd, "调度超时，保留当前手牌"
    if kind in ("card_name", "field_summon_pick", "pick_generate",
                "invocation_pick", "effect_pick"):
        cmd["choice"] = self.rng.choice(pending["options"])
    else:
        cmd["uid"] = self.rng.choice(pending["options"])
    return cmd, "交互选择超时，已随机选择"
```

`_on_timeout` 循环应用该函数并发送对应提示；占卜与战中调度不再随机。无 pending 的多择使用方式不发送使用指令，沿用既有结束回合即表示“不使用”。初始调度仍由现有 `ready` 分支完成。

- [x] **Step 4: 最终验证**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_server.py tests/test_divination.py tests/test_gui_divination.py tests/test_gui_deck_info.py tests/test_gui_online.py tests/test_gui_battle.py`
Expected: 全部通过；离屏视觉检查通过；临时截图和测试缓存已清理。提交信息使用 `feat(占卜): 重做双区拖拽与弹窗超时处理`，提交后执行 `git push`。
