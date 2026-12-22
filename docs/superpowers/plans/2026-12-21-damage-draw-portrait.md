# 伤害结算、抽牌动画与 portrait 适配实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 修正伤害转移暴击与贯通并行口径，修复抽牌位移和灵咒快照，并适配 BWPDIY 新 portrait 模块。

**Architecture:** 保留现有伤害队列和 GUI 动画队列，只增加伤害事件执行状态及修正两个同步入口。BWPDIY 仅更换导入模块和资源目录，不在本项目复制渲染算法。

**Tech Stack:** Python 3.14、PySide6、Pillow、pytest、BWPDIY render API。

## Global Constraints

- 使用中文 conventional commit；完成后提交并 push。
- 不修改 `card_data_raw.md`，不修改 BWPDIY 工作区。
- 测试命令使用项目 `.venv/Scripts/python.exe`，GUI 测试使用 Qt offscreen。
- 保持现有数据 schema；本次只新增 `_DamageEvent` 运行时字段。

---

### Task 1: 伤害事件状态与转移暴击

**Files:**
- Modify: `core/engine.py` `_DamageEvent`、`_damage_double_modifiers`、`_damage_before_health_batches`、`_spawn_redirect`、贯通溢出构造处
- Test: `tests/test_damage.py`、`tests/test_combat.py`
- Docs: `docs/rules.md`、`docs/terminology.md`

**Interfaces:**
- Produces: `_DamageEvent.before_health_done: bool = False`；转移及贯通溢出继承该标记与适用的暴击事件属性。

- [x] **Step 1: 写转移暴击与贯通并行回归测试**

```python
def test_damage_redirect_preserves_pending_critical_once(db, make_game):
    db.shikigami[100102].ability = _redirect_self_block(100102)
    g, pa, pb = _game(make_game)
    F.set_level(g, 1, 0)
    F.set_level(g, 1, 1)
    pa.shikigami[0].keywords.append("critical")
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 2, Ref(player=0, shikigami=0))
    assert pb.shikigami[0].health == 4
    assert pb.shikigami[1].health == 2  # 6 - 2×2

def test_damage_redirect_after_piercing_does_not_double_critical_twice(db, make_game):
    db.shikigami[100102].ability = _redirect_self_block(100102)
    g, pa, pb = _game(make_game)
    F.set_level(g, 1, 0)
    F.set_level(g, 1, 1)
    pa.shikigami[0].keywords.extend(["critical", "piercing"])
    pb.shikigami[0].health = 6
    pb.shikigami[1].health = 12
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 3, Ref(player=0, shikigami=0))
    assert pb.shikigami[0].health == 6
    assert pb.shikigami[1].health == 6  # 只翻倍一次：12 - 3×2

def test_piercing_overflow_finishes_before_shikigami_defeat(db, make_game, monkeypatch):
    g, pa, pb = _game(make_game)
    pa.shikigami[0].keywords.append("piercing")
    pb.shikigami[0].health = 1
    observed = []
    original = g.check_defeated
    def record(ref, **kwargs):
        observed.append(pb.health)
        return original(ref, **kwargs)
    monkeypatch.setattr(g, "check_defeated", record)
    g.deal_to_shikigami(Ref(player=1, shikigami=0), 5, Ref(player=0, shikigami=0))
    assert observed[0] == 26  # 30 - 溢出4
```

- [x] **Step 2: 运行测试并确认暴击用例先失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_damage.py tests/test_combat.py`
Expected: 新增非贯通转移暴击断言失败；现有转移链测试保持通过。

- [x] **Step 3: 实现最小状态继承**

```python
before_health_done: bool = False

# _damage_before_health_batches：仅未完成时执行，完成后置 True。
# _damage_double_modifiers：不再用 start == "full" 代替执行状态。
# _spawn_redirect：继承 before_health_done 与 crit_pierce。
# 贯通溢出：继承 before_health_done=True。
```

- [x] **Step 4: 更新规则并复跑**

明确贯通溢出属于同一并行队列、队列完成后才气绝；转移保留暴击但已执行的翻倍不重复。复跑上述测试。

### Task 2: 抽牌位移动画二次同步

**Files:**
- Modify: `client/gui/battle_scene.py:2549-2560`
- Test: `tests/test_gui_battle.py` 抽牌动画测试组
- Docs: `docs/gui-design.md`

- [x] **Step 1: 强化现有二次同步测试**

```python
scene.sync_state(view.game, view.viewer, {}, True,
                 pending_entries=[], play_pending=False)
assert animation.endValue() == 1.0
animation.setCurrentTime(1000)
assert item.pos() == scene._visual_events[animation]["_center"]
animation.setCurrentTime(2000)
assert item.pos() == expected
```

- [x] **Step 2: 运行单测确认当前实现失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py::test_hand_move_animation_defers_next_draw_layout`

- [x] **Step 3: 区分进度动画与普通位移动画**

```python
if move_animation is not None:
    if not self._visual_events.get(move_animation, {}).get("_central"):
        move_animation.setEndValue(target_pos)
else:
    item.setPos(target_pos)
```

- [x] **Step 4: 复跑抽牌动画测试组**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k "hand_animation or hand_move or hand_reflow"`

### Task 3: 灵咒入手快照跨同步保留

**Files:**
- Modify: `client/gui/battle_scene.py` `sync_state` 的 `pending_hand`/手牌绘制段
- Test: `tests/test_gui_battle.py` 灵咒快照测试组
- Docs: `docs/gui-design.md`

**Interfaces:**
- Consumes: 活动 `_visual_events`、排队 `_visual_queue` 和当前增量 `pending_hand` 中的 `hand.inv`。
- Produces: 当前同步使用的每 uid 灵咒快照，直到 `invocation_clear` 或既有伤害完成入口清除。

- [x] **Step 1: 写后续效果同步保留标记的失败测试**

```python
scene.play_visual_event(hand_event)
scene.sync_state(view.game, 0, view.hand_info(), True,
                 pending_entries=[heal_event], play_pending=False)
assert item._render_signature[2] == "bond"
scene._start_visual_event({"v": "invocation_clear", "u": card.uid})
assert item._render_signature[2] is None
```

- [x] **Step 2: 运行并确认第二次同步时标记消失**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py -k "invocation"`

- [x] **Step 3: 合并活动/排队快照且不改写引擎状态**

```python
for visual in [*self._visual_queue, *self._visual_events.values()]:
    if visual.get("v") == "hand" and visual.get("inv"):
        pending_hand.setdefault(visual["u"], visual)
```

- [x] **Step 4: 复跑灵咒与抽牌测试**

确认入手、效果、清除顺序及原有多抽 FIFO 测试通过。

### Task 4: BWPDIY portrait API、资源与最终验证

**Files:**
- Modify: `client/gui/portrait.py`、`client/gui/cardart.py`、`scripts/build_exe.py`
- Create: `assets/portraits/` 六张 BWPDIY 当前素材
- Test: `tests/test_gui_appearance.py`、`tests/test_build_exe.py`
- Docs: `docs/gui-design.md`

- [x] **Step 1: 改测试引用新模块并增加打包断言**

```python
from bwpdiy.render import portrait as portrait_render
monkeypatch.setattr(portrait_render, "render_field_portrait", fake_render)
assert assets / "portraits" / "portrait_highlight.png" in sources
assert not any(assets / "duo" in path.parents for path in sources)
```

- [x] **Step 2: 确认旧 `duo` 导入失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_appearance.py::test_field_portrait_uses_runtime_durability`

- [x] **Step 3: 更换导入与资源目录并同步素材**

`render_portrait` 与 `render_field_portrait` 均从 `bwpdiy.render.portrait` 导入；`_RESOURCE_DIRS` 和 `_ASSET_DIRS` 使用 `portraits`。复制 BWPDIY 的 back、两种框线、头像高光及两种幻境高光，不改动其源文件。

- [x] **Step 4: 运行受影响测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_appearance.py tests/test_build_exe.py tests/test_gui_builder.py`

- [x] **Step 5: 全量验证并提交**

```bash
PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate
git add core client tests scripts assets docs
git commit -m "fix(结算): 修正伤害转移与抽牌动画并适配 portrait"
git push
```
