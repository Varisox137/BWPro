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
