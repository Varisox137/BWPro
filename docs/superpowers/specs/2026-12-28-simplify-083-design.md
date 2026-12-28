# 0.8.3 精简设计

## 目标

在不改变结算与界面行为的前提下，精简近期重复辅助代码、测试装配和陈旧文档表述，并重新打包发布 0.8.3。此次不是全库重构，也不以删测试数量为目标。

## 盘点结论

- `core/actions.py` 仅有 4 个未直接被 YAML 引用的 op，均由引擎内部调用，不能按“无数据引用”删除。
- 静态 AST 检查未发现函数体完全相同的测试，不激进删测。
- 可确定的重复点：字体加载 helper 重复、占卜测试的动画推进循环重复、测试清单与本地进度数字滞后、少量文档仍用“幻境机制未实现”的旧表述。

## 方案比较

### A. 定向精简（推荐）

1. `client/gui/battle_scene.py` 复用 `description_font_family`，删除重复的私有字体加载器。
2. `tests/test_gui_divination.py` 抽取共用的视觉队列推进 helper，保留开局/自动升级推进逻辑。
3. 只修正文档中明确过时的幻境机制与进度表述；历史 specs/plans 不改，开放规则问题不删。
4. 重新生成测试清单，完整跑 pytest 与 `db.validate`，再构建发布。

优点：行为不变、风险小、 diff 易审查。缺点：精简幅度有限，不解决历史大文件的结构性复杂。

### B. 全库激进清理

删除未直接引用 op、合并相似测试、压缩规则文档与 GUI 大文件。

缺点：内部 op 与 DIY 扩展可能依赖现有接口，测试覆盖容易下降，规则文档易误删有效边界；不符合本次“可安全精简”的目标。

## 实施范围

- 代码：仅上述字体 helper 去重，不调整渲染与布局。
- 测试：仅抽取占卜测试装配，不删除任何测试行为或断言。
- 文档：同步 `docs/gui-design.md`、`docs/card-status.md`、`docs/test-inventory.md` 及本地 `AGENTS.md` 的进度数字；README 无卡名硬门禁不变。
- 验收：定向测试、全量 pytest、`db.validate`、打包冒烟与 GitHub Release 上传。

## 明确不做

- 不重写 `core/engine.py`、`core/actions.py`、`client/gui/battle.py` 等大型文件。
- 不删除“未直接使用”的 op、测试或规则边界。
- 不修改 `card_data_raw.md`，不改变任何卡牌文本、schema、结算顺序或界面布局。
