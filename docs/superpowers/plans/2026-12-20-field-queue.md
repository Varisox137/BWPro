# 幻境队列与日志码行为 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用 BWPDIY 原生幻境小图在双方牌手区域显示幻境队列，确认日志提取码不进入剪贴板，并清理已完成的历史设计文档。

**Architecture:** BWPro 增加 FieldState→BWPDIY 的薄渲染适配和场景图元同步；BWPDIY 不变。队列布局由纯函数计算，Qt 图元只负责显示。服务端现有终端输出路径保持不变。

**Tech Stack:** Python 3.14、PySide6、Pillow、BWPDIY、pytest、Qt offscreen。

## Global Constraints

- 不修改 BWPDIY、card_data_raw.md、library 或维护者本地工作笔记。
- 队首高度 128、后续 88；1–5 张显示实卡，超过 5 张仅前四张加第五位三点标记。
- 不增加幻境队列点击行为或动画。
- 日志提取码继续只写交互终端；无终端时只显示文件路径，不进入应用日志或剪贴板。
- 临时探针和截图仅放 `build/gui-probes/`。
- 提交前主上下文运行受影响测试、全量 pytest 与 db.validate，提交后 push。

---

### Task 1: BWPDIY 幻境小图适配器

**Files:**
- Modify: `client/gui/cardart.py`
- Test: `tests/test_gui_appearance.py`

**Interfaces:**
- Produces: `field_pixmap(field, db, *, library_dir=None, cache_dir=None, cache_context=None, height=None, image_only=False)`。
- Consumes: `FieldState.card`、`FieldState.intensity`、BWPDIY `render_field_portrait`。

- [ ] **Step 1: 写适配器失败测试**

构造 `CardInstance`、`FieldState` 和真实幻境定义，断言函数存在且返回非空图像；用 monkeypatch 记录 BWPDIY 收到的耐久与高度：

```python
def test_field_portrait_uses_runtime_durability(monkeypatch, gdb):
    from PIL import Image
    from bwpdiy.render import duo
    from core.model import CardInstance, FieldState

    seen = {}
    def fake_render(lib, elem, art_ref, durability, durability_elem, **kwargs):
        seen.update(durability=durability, height=kwargs.get("height"))
        return Image.new("RGBA", (88, 88))
    monkeypatch.setattr(duo, "render_field_portrait", fake_render)
    field = FieldState(card=CardInstance(uid=1, id=10030301), intensity=7)
    image = field_pixmap(field, gdb.at_date(20200624), height=88, image_only=True)
    assert image is not None and not image.isNull()
    assert seen == {"durability": 7, "height": 88}
```

- [ ] **Step 2: 确认失败并实施最小适配**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_appearance.py -k field_portrait`

复用 `_renderer`、`_asset_library`、`_layouts`、`_card_config_snapshot`、`portrait._artwork_from_config` 与 `_as_pixmap`。从独立 `幻境小图` 布局读取 `duo_frame/durability`，传入当前 `field.intensity`。缓存键覆盖卡 id、外观、卡图/布局指纹、耐久和高度。

- [ ] **Step 3: 复验**

同一命令应通过；增加耐久 0 与耐久变化后缓存身份不同的断言。

### Task 2: 双方幻境队列场景

**Files:**
- Modify: `client/gui/battle_scene.py`
- Test: `tests/test_gui_battle.py`
- Modify: `docs/gui-design.md`

**Interfaces:**
- Consumes: Task 1 的 `field_pixmap`。
- Produces: `field_queue_layout(player, viewer, index, width, height)` 返回队列图元左上角；场景键为 `("field", player, index)`；`FieldOverflowItem` 绘制第五位三点标记。

- [ ] **Step 1: 写布局与同步失败测试**

覆盖双方 0/1/5/6 张、队首移除后前移、耐久更新与外观复用。布局采用现有常量：牌手 x=12、宽 210、高 130，敌方顶 y=4、己方顶 y=766；右边 x=222，队列与牌手间距 8。己方队首底边=758并逐张向上，敌方队首顶边=142并逐张向下。

```python
def test_field_queue_direction_and_overflow(qapp, view):
    from client.gui.battle_scene import FieldOverflowItem
    from core.model import CardInstance, FieldState

    view.db.cards[10010151] = F.card(
        10010151, card_type="field", token=True, intensity=6)
    start(view)
    for pi, count in ((0, 6), (1, 1)):
        view.game.state.players[pi].fields = [
            FieldState(card=CardInstance(uid=pi * 10 + i + 1, id=10010151), intensity=6)
            for i in range(count)
        ]
    scene = view.battle_scene
    scene.sync_state(view.game, 0, {}, True)
    keys = [key for key in scene.cards if key[0] == "field" and key[1] == 0]
    assert sorted(key[2] for key in keys) == [0, 1, 2, 3, 4]
    assert isinstance(scene.cards[("field", 0, 4)], FieldOverflowItem)
    assert not isinstance(scene.cards[("field", 1, 0)], FieldOverflowItem)
    first = scene.cards[("field", 0, 0)]
    assert first.pos().y() + first.size.height() == 758
```

- [ ] **Step 2: 确认失败后实现布局与图元同步**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui_battle.py -k field_queue`

在 `layout_positions` 计算位置，在 `sync_state` 增量创建、复用和移除。超过五张时第五位用 `QGraphicsObject` 绘制菱形底和三个圆点，其余位调用 `field_pixmap`。保持既有手牌、牌库与式神层级不变。

- [ ] **Step 3: 离屏视觉复核**

在 `build/gui-probes/` 生成双方 1/5/6 张组合截图，用 ReadMediaFile 检查方向、间距、耐久、省略标记和遮挡；必要时只调整统一尺寸/间距常量并复验。

- [ ] **Step 4: 回归与文档**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py tests/test_gui_appearance.py`
在 gui-design.md 记录队列规则。

### Task 3: 日志码核验与历史文档清理

**Files:**
- Modify: `server/README.md`
- Modify: `tests/test_server_log_admin.py`（仅在需要明确防回归时）
- Delete: `docs/superpowers/plans/2026-11-22-separate-subdomain-diy-deployment.md`
- Delete: `docs/superpowers/plans/2026-11-23-codex-derived-card-pages.md`
- Delete: `docs/superpowers/plans/2026-12-02-jiyunyuan-final.md`
- Delete: `docs/superpowers/plans/2026-12-03-build-release-prune.md`
- Delete: `docs/superpowers/plans/2026-12-03-deck-status-entries.md`
- Delete: `docs/superpowers/plans/2026-12-03-divination-drag.md`
- Delete: `docs/superpowers/plans/2026-12-04-qt-agent-skills.md`
- Delete: `docs/superpowers/plans/2026-12-05-related-mechanism-details.md`
- Delete: `docs/superpowers/plans/2026-12-12-sixiangliuli-first-four.md`
- Delete: `docs/superpowers/plans/2026-12-19-sixiangliuli-remaining.md`
- Delete: `docs/superpowers/specs/2026-11-22-separate-subdomain-diy-deployment-design.md`
- Delete: `docs/superpowers/specs/2026-11-23-codex-derived-card-pages-design.md`
- Delete: `docs/superpowers/specs/2026-12-02-jiyunyuan-final-design.md`
- Delete: `docs/superpowers/specs/2026-12-03-build-release-prune-design.md`
- Delete: `docs/superpowers/specs/2026-12-03-deck-info-marks-design.md`
- Delete: `docs/superpowers/specs/2026-12-03-divination-drag-design.md`
- Delete: `docs/superpowers/specs/2026-12-04-qt-agent-skills-design.md`
- Delete: `docs/superpowers/specs/2026-12-05-related-mechanism-details-design.md`
- Delete: `docs/superpowers/specs/2026-12-12-sixiangliuli-first-four-design.md`
- Delete: `docs/superpowers/specs/2026-12-19-sixiangliuli-remaining-design.md`

**Interfaces:**
- Consumes: 当前 `server/log_admin.py` 与 `core/logging_config.py` 的终端输出实现。

- [ ] **Step 1: 核验日志码路径**

全源码搜索确认服务端没有 QApplication.clipboard、pyperclip、Set-Clipboard、xclip 等调用。保留 `write_terminal_secret` 和现有测试；server/README.md 明确“不自动复制到系统剪贴板”。若现状已经满足，不制造生产代码改动。

- [ ] **Step 2: 删除已实现文档**

仅删除上述已落地历史计划/设计，保留当前设计和本计划至本批完成。检查无活跃文档引用已删除文件。

- [ ] **Step 3: 最终验证**

Run: 受影响服务端测试、全量 pytest、db.validate、git diff --check。主上下文确认后提交 `feat(界面): 增加双方幻境队列显示` 并 push。
