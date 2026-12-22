# 幻境队列与牌手永久能力实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 实现动态幻境/牌手能力队列、逐级详情和出击消耗即时刷新，并同步 BWPDIY 新素材。

**Architecture:** 引擎只新增展示注册表与快照字段；GUI 用统一序列驱动队列和详情。复用 `render_field_portrait`，不复制 BWPDIY 渲染逻辑。

**Tech Stack:** Python 3.14、Pydantic、PySide6、Pillow、pytest、BWPDIY。

## Global Constraints

- 不修改 `card_data_raw.md`，不修改 BWPDIY 工作区。
- 未经用户明确要求不执行 commit；最终全量测试与 db.validate 由主上下文运行。
- GUI 测试使用 `QT_QPA_PLATFORM=offscreen`，动画用 `setCurrentTime()` 推进。

---

### Task 1: 永久能力展示注册表

**Files:**
- Modify: `core/model.py`、`core/engine.py`、`core/actions.py`
- Test: `tests/test_mechanics.py`

**Interfaces:**
- Produces: `PlayerState.ability_displays: list[dict]`。
- Produces: `Game._register_ability_display(player, key, ctx, stackable)`，条目含 `key/origin/source_name/text/stackable/count/seq`。

- [x] **Step 1: 写注册、叠加与排除测试**

```python
def test_player_ability_display_order_and_stack_count(db, make_game):
    db.cards[10010191] = F.card(10010191, token=True, steps=[
        F.Step(op="card_aura", tag="test", damage_boost=1, scope="game")])
    game = make_game()
    F.play(game, 0, 10010191)
    F.play(game, 0, 10010191)
    entries = game.current.ability_displays
    assert [(entry["origin"], entry["count"]) for entry in entries] == [(10010191, 2)]
    assert entries[0]["stackable"] is True
```

- [x] **Step 2: 运行并确认缺少 `ability_displays`**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_mechanics.py -k ability_display`

- [x] **Step 3: 实现注册表及实际登记点**

```python
def _register_ability_display(self, player, key, ctx, stackable):
    existing = next((e for e in player.ability_displays if e["key"] == key), None)
    if existing is not None:
        if stackable:
            existing["count"] += 1
        return
    origin = ctx.card.id if ctx.card is not None else ctx.card_id
    cdef = self.db.cards.get(origin) if origin is not None else None
    player.ability_displays.append({
        "key": key, "origin": origin,
        "source_name": cdef.name if cdef is not None else None,
        "text": cdef.text if cdef is not None else None,
        "stackable": bool(stackable), "count": 1,
        "seq": self.state.next_ability_seq(),
    })
```

实际实现直接在 `Game` 内生成来源元数据，不导入 actions。`player_aura/card_aura` 仅 scope=game；`stat_aura` 仅 ids 类型且 scope=game；专用永久动作按设计登记，friendly_faction 与被排除觉醒不登记。

- [x] **Step 4: 复跑注册表与相关机制测试**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_mechanics.py -k "ability_display or player_aura or card_aura"`

### Task 2: portrait 参数、素材与动态队列

**Files:**
- Modify: `client/gui/cardart.py`、`client/gui/battle_scene.py`
- Create: `assets/portraits/` 当前五张素材
- Delete: `assets/duo/`、`assets/portraits/field_highlight_low.png`
- Test: `tests/test_gui_appearance.py`、`tests/test_gui_battle.py`

**Interfaces:**
- `field_pixmap(..., with_icon=True, with_number=True, glow=True)` 新增仅影响临时绘制的参数。
- 队列条目使用 `("field", player, index)`；能力载荷为来源 `CardInstance`，并带 `ability_display=True`。

- [x] **Step 1: 写泛光、坐标、层级和合计溢出失败测试**

```python
assert field_queue_layout(0, 0, 0, 128, 128).x() == 2
assert field_queue_layout(0, 0, 1, 88, 88).x() == 70
# 第2位 z 高于第1/3位；四个幻境加一个能力时第五位为 FieldOverflowItem。
# 移除队首后，新队首的 field_pixmap 收到 glow=True，其余为 False。
```

- [x] **Step 2: 运行并确认旧坐标/参数不满足**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k "field_queue or field_glow or ability_display"`

- [x] **Step 3: 实现绘制参数和统一序列**

```python
image = portrait_render.render_field_portrait(
    library, elements["duo_frame"], art, durability,
    elements["durability"], with_frame=with_frame,
    with_icon=with_icon, with_number=with_number, glow=glow, **options)
```

`FIELD_ROW_SHIFT=48`、`FIELD_ITEM_RISE=31`，偶数索引中心 x=66、奇数索引 x=114；第 2/4 位 z 高于邻位。`display_fields` 与能力在每次同步重新组成序列，合计 >5 时第五位为省略号。

- [x] **Step 4: 同步素材并复跑**

复制 BWPDIY 当前五张 portrait 与更新的 R/SR/SSR 彩色稀有度素材，删除 duo 与 field_highlight_low。复跑 Task 2 测试。

### Task 3: 小图与完整牌手详情

**Files:**
- Modify: `client/gui/battle_scene.py`、`client/gui/battle.py`、`client/gui/details.py`、`client/gui/player_details.py`
- Test: `tests/test_gui_battle.py`、`tests/test_gui_mechanisms.py`

- [x] **Step 1: 写右键与完整队列测试**

```python
right_click(field_item, field_item.scenePos())
assert captured == ("field", field_item.payload)
right_click(ability_item, ability_item.scenePos())
assert captured == ("player_ability", ability_item.payload)
right_click(overflow_item, overflow_item.scenePos())
assert captured == ("player", Ref(player=overflow_item.player))
```

牌手详情测试断言 `field_widgets` 依次包含全部幻境及能力来源 id，临时 delayed/stun 仍在 `ability_mechanisms`，永久能力不重复。

- [x] **Step 2: 运行并确认旧图元不可右键/详情缺少原牌**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k "player_detail or field_detail"`

- [x] **Step 3: 实现详情分派与原牌列**

幻境右键调用 `show_card_detail(field.card, art_options={"display": {"durability": field.intensity}})`；能力右键以来源实例走同一入口。`FieldOverflowItem` 右键发牌手详情。`PlayerDetailDialog` 在 fields 后追加 `ability_displays` 来源 `CardWidget`，机制框只保留非永久能力。

- [x] **Step 4: 复跑详情测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py tests/test_gui_mechanisms.py -k "player_detail or field_detail or permanent_card_aura"`

### Task 4: 出击消耗即时刷新

**Files:**
- Modify: `core/engine.py`、`client/gui/battle_scene.py`
- Test: `tests/test_gui_battle.py`

- [x] **Step 1: 写消耗点快照测试**

```python
scene.sync_state(game, 0, view.hand_info(), True,
                 pending_entries=game.state.timeline[before:], play_pending=False)
player_stat = next(e for e in game.state.timeline[before:]
                   if e.get("v") == "stat" and e.get("p") == 0 and e.get("s") is None)
assault_index = next(i for i, e in enumerate(game.state.timeline[before:])
                     if e.get("v") == "assault")
assert game.state.timeline[before:].index(player_stat) < assault_index
assert player_stat["r"]["assaults_left"] == 0
assert player_stat["r"]["inspire_power"] == 0
```

- [x] **Step 2: 运行并确认当前无即时牌手快照**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k assault_consumption_refresh`

- [x] **Step 3: 实现快照与 GUI 应用**

`_consume_assault_boosts` 无加成时也发牌手 `_visual_stat(Ref(player=...))`；牌手快照写入出击字段，`_start_visual_event` 在对应帧赋值并 `update()`。不知火不消耗与战斗牌消耗均复用该点。

- [x] **Step 4: 复跑出击与动画测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k "assault or hand_animation"`

### Task 5: 文档与验证

**Files:**
- Modify: `docs/gui-design.md`、`docs/rules.md`、`docs/terminology.md`

- [x] **Step 1: 更新设计文档和术语登记**

记录 `ability_displays` 为纯展示数据、队列合计溢出和详情规则、新版 glow 布尔参数及出击消耗快照。

- [x] **Step 2: 全量验证**

```bash
PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate
```

- [x] **Step 3: 检查工作区与 diff**

运行 `git diff --check` 和 `git status --short`，不擅自提交。
