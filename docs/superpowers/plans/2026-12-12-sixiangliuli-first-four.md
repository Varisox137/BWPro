# 四相琉璃前四式神 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 完整实现四相琉璃前四式神、32 张主牌及所需通用机制。

**Architecture:** 保持 YAML 效果块只组合原子 op；引擎补充通用派系账本、激怒状态、灵咒保护、伤害与战斗参数。GUI 仅增加派系图标映射，不改对局流程架构。

**Tech Stack:** Python 3.14、Pydantic、PySide6、PyYAML、pytest。

## Global Constraints

- 不修改 `card_data_raw.md`；首发版本日期固定 20210330。
- 新条件、动态数值与 ext 键先登记 `core/registry.py` 并同步 `docs/terminology.md`。
- 测试按机制归组，不以式神或卡牌名命名测试函数。
- 迭代期只跑受影响测试；主上下文收尾亲跑全量 pytest 与 `db.validate`。
- 未经用户明确要求不 commit；若后续获明确要求，commit 后 push。

### Task 1: 数据骨架与既有先例

- [ ] 用 `db.scaffold` 生成四式神及卡牌骨架，再校正名称、类型、稀有度、等级、身材与文本。
- [ ] 主上下文整理逐卡 op 映射及先例，确保机制卡与纯数据卡可分工。

### Task 2: 通用引擎机制

- [ ] 先写激怒、派系使用计数、九命保护/阈值、伤害转移与累计受伤、增强快照和连续攻击的失败测试并确认失败。
- [ ] 修改 `core/model.py`、`core/schema` 对应数据层、`core/registry.py`、`core/actions.py`、`core/engine.py` 和必要的目标/客户端协议层。
- [ ] 跑新增机制测试及相关 combat/damage/enhance/invocation 测试。

### Task 3: 四式神数据

- [ ] 纯数据卡使用既有 op 完成；新机制卡只调用 Task 2 已登记的接口。
- [ ] 添加九命灵咒定义与全部 32 张主牌文本，运行 loader 与数据测试。

### Task 4: 界面与文档

- [ ] 派系名称接入内嵌图标；必要时补充狐辞和激怒的显示。
- [ ] 同步 `docs/rules.md`、`docs/terminology.md`、`docs/card-status.md`、README 与各级 AGENTS。

### Task 5: 收尾验收

- [ ] 主上下文运行 `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q`。
- [ ] 主上下文运行 `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`。
- [ ] 精简无用 op、重复测试和过时注释，复查 diff 与工作区，汇报结果。
