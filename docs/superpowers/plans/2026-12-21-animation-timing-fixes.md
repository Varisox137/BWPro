# Animation Timing Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修正荒自毁幻境的伤害/消灭顺序，避免热坐交接前泄漏敌方幻境终态，并消除卡牌位移期间的冷缓存渲染停帧。

**Architecture:** 幻境卡继续由 timeline 驱动；场景在存在未播放的归零事件时保留旧队列快照，直到播放完成后才采用终态。卡图缩放复用已缓存的 native QImage，仅真正改变运行时数值的卡牌使用内存变体缓存。

**Tech Stack:** PySide6、QPropertyAnimation/QVariantAnimation、QImage、pytest。

## Global Constraints

- 不改变引擎实际消灭时点，只调整视觉快照和月坠的步骤顺序。
- 热坐交接前不得泄露敌方回合开始阶段的幻境移除。
- 不动画外提前改写卡图；后台线程不得操作 QPixmap。
- 测试使用 offscreen、隔离 HOME 和 `setCurrentTime()`；另用真实计时器探针比较停帧。

### Task 1: 自毁顺序与热坐快照

**Files:**
- Modify: `db/03_yueyehuanxiang/04_huang/10030407.yaml`
- Modify: `client/gui/battle_scene.py:2206-2350`
- Test: `tests/test_mechanics.py`、`tests/test_gui_battle.py`

- [ ] 月坠测试断言 timeline 中伤害早于幻境归零；先将 YAML 改为伤害→自毁并跑真实数据用例。
- [ ] 场景测试先显示一个幻境，再以 `pending_entries=[{"k":"v","v":"field","p":0,"u":uid,"old":5,"new":0}]` 同步已移除的终态；断言原图元、位置和旧耐久仍保留。无待播事件的后续同步才移除。
- [ ] 热坐集成用例在敌方回合开始自毁时，断言交接确认前图元仍存在；确认并播放归零后才移除。

### Task 2: 位移期间的缓存复用

**Files:**
- Modify: `client/gui/cardart.py:828-1071`
- Test: `tests/test_gui_builder.py`

- [ ] 新测试先请求 native 静态卡图，再请求同卡 `height=256`，断言底层渲染只执行一次且返回高度为 256。
- [ ] 静态卡图增加可选 native 缓存路径；目标高度缓存缺失时读取 native 并用 `Qt.SmoothTransformation` 缩放，不重复执行 BWPDIY 渲染，不在后台线程转换 QPixmap。
- [ ] 运行时显示值与定义原值完全一致时复用静态缓存；只有实际数值变化才走 `_cached_runtime_card_pixmap`。
- [ ] 更新既有尺寸缓存测试以区分“native 渲染”和“QImage 缩放”，并保留尺寸、缓存失效和占位命中测试。
- [ ] 重跑 `tests/test_gui_builder.py` 与动画相关用例，再运行 `build/gui-probes/probe_movement_realtime.py` 对比真实停帧。

### Task 3: 设置页 DIY 指南入口

**Files:**
- Modify: `client/gui/settings.py`
- Modify: `scripts/build_exe.py`
- Test: `tests/test_gui_prewarm.py`、`tests/test_build_exe.py`

- [ ] 测试点击 `diy_guide_button` 后 `QDesktopServices.openUrl` 收到 `resource_root()/diy/DIY指南.md` 的本地 URL。
- [ ] 在“操作说明”旁增加“DIY 制作指南”小按钮；打包白名单加入该文件，保证源码与 onedir 均可打开。
- [ ] 同步 `docs/gui-design.md`，运行设置与构建相关测试。
