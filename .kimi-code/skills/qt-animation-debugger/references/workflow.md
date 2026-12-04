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
