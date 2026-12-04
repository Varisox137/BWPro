# BWPro 桌面 GUI Agent Skills Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在仓库内创建可长期维护的动画调试、视觉回归与 PySide6 控件实现技能。

**Architecture:** 三个独立技能仅包含触发说明、工作流与专项检查表，复用现有 pytest/QTest/离屏工具，不引入通用录制框架或额外依赖。设计依据为 `docs/superpowers/specs/2026-12-04-qt-agent-skills-design.md`。

**Tech Stack:** Markdown、Python 3.14、PyYAML、pytest、QTest、PySide6 offscreen。

## Global Constraints

- 技能只安装在 `.kimi-code/skills/`，不修改用户全局目录，不引入额外 Python 包。
- 不修改现有客户端、引擎、卡牌数据或生产测试行为。
- 临时探针与截图只允许写入 `build/gui-probes/`，不提交。
- 技能必须要求先复现、后修复、再验证，不得把检查表当作完成证明。
- commit 使用中文 conventional 格式，每次 commit 后执行 `git push`。

---

### Task 1: qt-animation-debugger

**Files:**
- Create: `.kimi-code/skills/qt-animation-debugger/SKILL.md`
- Create: `.kimi-code/skills/qt-animation-debugger/references/workflow.md`

**Interfaces:**
- Consumes: 设计文档中的三层取证流程，以及 `tests/test_gui_battle.py::test_initial_mulligan_keeps_background_scene_stable`。
- Produces: 动画调查入口和三层取证检查表，供后续动画修复任务调用。

- [ ] **Step 1: 创建技能入口**

```markdown
---
name: qt-animation-debugger
description: 调试 BWPro/PySide6 动画顺序、闪烁、热坐交接、并行播放和间接重绘。时间线、动画队列或实际画面不一致时使用。
---

# Qt Animation Debugger

先读 `docs/gui-design.md` 的动画章节及 `references/workflow.md`，按引擎时间线、动画队列、实际画面三层取证。未稳定复现前不修改生产代码。

1. 用确定性场景记录 `game.state.timeline`，不要先从中文日志推断顺序。
2. 记录 `_start_traced_visual`、`_animate_position` 和 `sync_state`，检查等待、插入、跳过、取消和并行组。
3. 停止真实计时器，以 `setCurrentTime()` 推进，断言完整生命周期中的位置、透明度、可见性、卡图签名与快照。
4. 闪烁同时检查日志收尾、动画收尾、交接等间接 `_render_state` 入口。
5. 真实输入使用 QTest；绘制事件中不得递归 `grab()`。
6. 临时轨迹写入 `build/gui-probes/`。最终先得到稳定失败的 pytest，再做最小修复并重新验证原症状。
```

- [ ] **Step 2: 编写三层取证检查表**

`references/workflow.md` 必须包含以下实际步骤，不扩展成通用框架：

```markdown
# 动画三层取证

## 引擎时间线
- 记录待查区间内的 `game.state.timeline`，核对 `k/v/u/p/s/g/reason`。
- 若是回合边界或热坐交接，另记录 `_deferred_visuals` 与查看方。

## 动画队列
- 包装 `_start_traced_visual` 记录实际开始顺序。
- 包装 `_animate_position` 记录图元、起点、终点；需要追溯时打印有限调用栈。
- 包装 `sync_state` 找出直接和间接重绘，特别检查日志播放结束与动画收尾。
- 检查 `_visual_queue`、`_visual_animations`、`_visual_events` 的等待和并行组。

## 实际画面
- 停止真实计时器，使用 `setCurrentTime()` 精确推进。
- 覆盖启动、暂留、位移、结束和后续事件，不只检查首个启动帧。
- 需要截图时在事件外抓取，禁止在 Paint 事件过滤器中递归截图。
- 临时文件写入 `build/gui-probes/`；稳定复现后转成 pytest，探针不入库。
```

- [ ] **Step 3: 用历史故障验证引用场景**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py::test_initial_mulligan_keeps_background_scene_stable`
Expected: PASS；该用例覆盖调度日志结束引发的间接 `_render_state`。

- [ ] **Step 4: 校验技能元数据**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -c "from pathlib import Path; import yaml; p=Path('.kimi-code/skills/qt-animation-debugger/SKILL.md'); d=yaml.safe_load(p.read_text(encoding='utf-8').split('---',2)[1]); assert d['name']==p.parent.name; assert d['description']"`
Expected: 命令退出码 0。

- [ ] **Step 5: Commit**

```bash
git add .kimi-code/skills/qt-animation-debugger
git commit -m "docs(技能): 新增Qt动画调试工作流"
git push
```

### Task 2: qt-visual-regression

**Files:**
- Create: `.kimi-code/skills/qt-visual-regression/SKILL.md`
- Create: `.kimi-code/skills/qt-visual-regression/references/review-checklist.md`

**Interfaces:**
- Consumes: 设计文档中的三级验证，以及 `tests/test_gui_divination.py::test_pan_scroll_area_uses_blank_drag_instead_of_horizontal_bar`。
- Produces: 视觉问题分级验证与离屏复核检查表。

- [ ] **Step 1: 创建技能入口**

```markdown
---
name: qt-visual-regression
description: 验证 BWPro/PySide6 圆角、轮廓、遮挡、闪烁、卡图比例、弹窗布局和牌库几何。用于视觉回归与离屏截图复核。
---

# Qt Visual Regression

先读 `docs/gui-design.md` 和 `references/review-checklist.md`。按几何与状态、局部图像、人工离屏复核三级验证，不默认建立全屏像素基准。

1. 固定随机种子、主题和 `QT_QPA_PLATFORM=offscreen`，HOME、卡图缓存和卡组目录使用测试临时目录。
2. 优先断言坐标、尺寸、旋转、层级、可见性与重绘次数。
3. 需要像素证据时只比较角点、透明轮廓和关键局部，使用媒体读取工具查看修复前后及放大图。
4. 闪烁检查中间帧或间接重绘入口，不以最终静态画面代替复现。
5. 输入问题使用 QTest；只覆盖与问题相关的窗口比例、双方视角和卡牌状态。
6. 临时截图写入 `build/gui-probes/`。先确认稳定失败，再最小修复并重跑原场景。
```

- [ ] **Step 2: 编写离屏复核检查表**

`references/review-checklist.md` 固定包含：

```markdown
# 视觉回归检查表

## 几何与状态
- 坐标、尺寸、旋转、z 值、透明度和可见性。
- 重绘、创建、删除、隐藏和布局更新次数。
- 圆角路径、alpha 命中轮廓、视口裁剪和弹窗边距。

## 局部图像
- 圆角和遮挡取四角，轮廓取边缘，卡图取框体中线与状态标。
- 必要时保存修复前后图并放大局部；不做跨平台全屏像素基准。

## 离屏环境
- 固定 seed、主题和 offscreen；隔离 HOME、卡图缓存与卡组目录。
- 真实输入使用 QTest；闪烁检查中间帧和重绘入口。
- 截图只写 `build/gui-probes/`，不提交。

## 完成条件
- 原症状的稳定失败用例转为通过。
- 相关既有用例无回归，文档与实际绘制一致。
```

- [ ] **Step 3: 用历史故障验证引用场景**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_divination.py::test_pan_scroll_area_uses_blank_drag_instead_of_horizontal_bar`
Expected: PASS；该用例检查圆角样式及内容面板透明背景。

- [ ] **Step 4: 校验技能元数据**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -c "from pathlib import Path; import yaml; p=Path('.kimi-code/skills/qt-visual-regression/SKILL.md'); d=yaml.safe_load(p.read_text(encoding='utf-8').split('---',2)[1]); assert d['name']==p.parent.name; assert d['description']"`
Expected: 命令退出码 0。

- [ ] **Step 5: Commit**

```bash
git add .kimi-code/skills/qt-visual-regression
git commit -m "docs(技能): 新增Qt视觉回归检查流程"
git push
```

### Task 3: pyside6-desktop-ui

**Files:**
- Create: `.kimi-code/skills/pyside6-desktop-ui/SKILL.md`
- Create: `.kimi-code/skills/pyside6-desktop-ui/references/project-conventions.md`

**Interfaces:**
- Consumes: 设计文档中的六组控件约束，以及 `tests/test_gui_battle.py::test_card_choice_view_text_options_wrap_without_layout_jump`。
- Produces: PySide6 控件实现与审查规范。

- [ ] **Step 1: 创建技能入口**

```markdown
---
name: pyside6-desktop-ui
description: 实现或审查 BWPro/PySide6 控件、弹窗、QSS、图元、拖拽、计时器及后台资源。用于桌面 UI 开发、布局修正与线程重入排查。
---

# PySide6 Desktop UI

先读 `docs/gui-design.md` 和 `references/project-conventions.md`，再查同类工作实现。不要套用网页 DOM/CSS 规范。

1. 修改前确定控件属于布局、QSS、图元、输入、计时器还是资源问题。
2. 按对应检查组审查隐藏占位、文本换行、透明背景、轮廓、鼠标抓取、重入与线程亲和性。
3. 优先复用项目现有控件和测试辅助，不新建平行框架。
4. 先补能证明原症状的失败测试，再做最小修改；真实输入使用 QTest。
5. 完成后同步 `docs/gui-design.md`，按影响范围运行相关测试，不凭代码审阅宣布完成。
```

- [ ] **Step 2: 编写项目控件检查规范**

`references/project-conventions.md` 固定分为六组：

```markdown
# BWPro 控件实现与审查规范

## 布局
- 检查 sizeConstraint、sizeHint、隐藏控件占位、居中、换行和完整弹窗宽高。
- 隐藏按钮使用 retainSizeWhenHidden，避免选中时瞬移。

## QSS 与背景
- 检查全局 QWidget 底色、透明内容面板、圆角、边框和主题对比度。
- 不用矩形背景遮盖圆角，不通过额外色块制造选中效果。

## 图形与命中
- 检查 alpha 轮廓、旋转中心、图元层级、遮挡和视口裁剪。
- 卡图缩放使用无状态标框高，透明重叠区让位给下方卡牌。

## 输入与弹窗
- 检查鼠标抓取、拖拽重挂载后的屏幕坐标、右键详情、取消与超时默认处理。
- 弹窗按钮文字完整、边距一致，关闭与交接路径不重复弹窗。

## 计时器与重入
- 检查日志收尾、动画收尾、交接、deleteLater 和重复刷新。
- 停止真实计时器后用 setCurrentTime 验证，不在 Paint 中递归截图。

## 线程与资源
- GUI 控件只在 GUI 线程操作；后台任务返回 QImage 后再转 QPixmap。
- 缓存身份覆盖版本、牌框、异画和状态；检查资源释放与 onedir 相对路径。
```

- [ ] **Step 3: 用历史故障验证引用场景**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py::test_card_choice_view_text_options_wrap_without_layout_jump`
Expected: PASS；该用例覆盖长文本换行、隐藏按钮占位和位置稳定性。

- [ ] **Step 4: 校验技能元数据**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -c "from pathlib import Path; import yaml; p=Path('.kimi-code/skills/pyside6-desktop-ui/SKILL.md'); d=yaml.safe_load(p.read_text(encoding='utf-8').split('---',2)[1]); assert d['name']==p.parent.name; assert d['description']"`
Expected: 命令退出码 0。

- [ ] **Step 5: Commit**

```bash
git add .kimi-code/skills/pyside6-desktop-ui
git commit -m "docs(技能): 新增PySide6控件实现规范"
git push
```

### Task 4: 技能目录与总验收

**Files:**
- Modify: `AGENTS.md:37-40`

**Interfaces:**
- Consumes: 前三个任务创建的技能。
- Produces: 项目技能目录及可重复执行的安装验收命令。

- [ ] **Step 1: 在 AGENTS.md 增加项目技能目录**

在“MCP 工具”前加入：

```markdown
## 项目技能

- `qt-animation-debugger`：动画时间线、队列和实际画面的三层取证；闪烁必须检查间接重绘。
- `qt-visual-regression`：几何/局部图像/人工离屏三级视觉验证，不默认使用全屏像素基准。
- `pyside6-desktop-ui`：布局、QSS、图元、输入、计时器和线程资源的控件实现规范。

临时探针与截图统一放 `build/gui-probes/`（不入库）。技能只指导调查与验收，实际修复仍须先复现、后修改、再验证。
```

- [ ] **Step 2: 校验全部技能 frontmatter 与目录**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -c "from pathlib import Path; import yaml; expected={'qt-animation-debugger','qt-visual-regression','pyside6-desktop-ui'}; root=Path('.kimi-code/skills'); assert {p.parent.name for p in root.glob('*/SKILL.md')}==expected; [(lambda p,d: (_ for _ in ()).throw(AssertionError(p)) if d['name']!=p.parent.name or not d['description'] else None)(p,yaml.safe_load(p.read_text(encoding='utf-8').split('---',2)[1])) for p in root.glob('*/SKILL.md')]"`
Expected: 命令退出码 0；三个目录与名称、描述完全一致。

- [ ] **Step 3: 运行三项历史故障验收**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_gui_battle.py::test_initial_mulligan_keeps_background_scene_stable tests/test_gui_divination.py::test_pan_scroll_area_uses_blank_drag_instead_of_horizontal_bar tests/test_gui_battle.py::test_card_choice_view_text_options_wrap_without_layout_jump`
Expected: 3 passed。

- [ ] **Step 4: 检查仓库范围与临时产物**

Run: `git diff --check && git status --short`
Expected: 只出现本计划涉及的技能文档与 `AGENTS.md`；没有 `build/gui-probes/`、绝对用户路径、客户端、引擎或卡牌数据改动。

- [ ] **Step 5: Commit**

```bash
git add AGENTS.md .kimi-code/skills docs/superpowers/plans/2026-12-04-qt-agent-skills.md
git commit -m "docs(技能): 登记桌面GUI技能目录与验收"
git push
```
