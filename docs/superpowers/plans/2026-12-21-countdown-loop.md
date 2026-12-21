# 原版倒计时顺序与循环保护 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 倒计时归零按原版先重置并刷新小卡、再执行效果，同时让双生/乱流类确定性循环安全终止。

**Architecture:** 保留 `_countdown_zero` 的公开入口；在统一 `emit` 包装层记录当前递归事件深度，达到 `MAX_EVENT_CHAIN=64` 时截断当前分支并记录原因。纯队列循环继续使用 `MAX_QUEUE_ITERATIONS`，状态刷新不做迭代收敛。

**Tech Stack:** Python 3.14、pytest、现有 Qt 视觉快照。

## Global Constraints

- 原版顺序：倒计时 ≤0 → 重置为初值并立即刷新 → 执行归零效果。
- 不修改卡牌文本；不使用全局计数误伤其他倒计时能力。
- 不让 Python 递归或全局队列预算成为唯一保护；达到专限时不抛异常、不破坏对局。
- 测试命令使用 `./.venv/Scripts/python.exe`，测试按倒计时/循环机制归组。

### Task 1: 原版重置顺序

**Files:** `core/engine.py`、`tests/test_pack06_data.py`

- [ ] 新测试以双生为实卡，替换战斗函数并记录调用时的倒计时，断言归零效果入口已经恢复为 3；先确认当前“执行后重置”使测试失败。
- [ ] 将重置与 `_visual_countdown` 移到归零块 `_resolve_block` 之前；保留一次型灵咒先移除的例外和倒计时历史记账。
- [ ] 更新 `docs/rules.md` 的倒计时流程与代码注释，删除过时的“先执行后重置”修订说明。

### Task 2: 统一递归事件保护

**Files:** `core/engine.py`、`tests/test_pack06_data.py`、`tests/test_damage.py`

- [ ] 以双生 + 萌即正义 + 三个己方乱流构造真实循环；测试把 `MAX_EVENT_CHAIN` 临时改为 4，断言调用正常返回、攻击次数有限、最终倒计时为 3、队列无残留。
- [ ] 在 `emit` 外层记录递归深度，达到上限时跳过当前分支并记录，finally 恢复上一层深度；不以异常打断正常对局。
- [ ] 另以双方初版鬼使白、锁血与互相投射覆盖非倒计时递归；文档区分递归事件、队列和仅状态刷新三类保护。

### Task 3: 回归验证

- [ ] 运行双生、倒计时、乱流和全量测试；`db.validate` 与 `git diff --check` 必须通过。
- [ ] 热坐/GUI 继续使用同一 timeline 快照，不新增额外卡图刷新通道。
