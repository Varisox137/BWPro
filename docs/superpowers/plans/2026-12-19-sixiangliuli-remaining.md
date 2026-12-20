# 四相琉璃其余式神与同期平衡性 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实装四相琉璃其余五式神及衍生牌，录入 20210422/20210520/20210605 平衡性，修正指定旧卡面与四领主觉醒光环。

**Architecture:** 继续使用 CardInstance、事件总线和原子 op 注册表。伤害时点、派系变更、实际移除账本集中在引擎与通用动作中实现，正式卡牌只组合 YAML；测试分为合成机制测试与真实 YAML 接线测试。

追加范围：20210605 共三项完整快照——御先狐 3/6、自欺改为派系种数 +2、黑暗之子 2/6且每回合一次；御先狐首发同步修正为 4/7。前两项随 Task 7 验证，黑暗之子随 Task 9 验证。

**Tech Stack:** Python 3.14、Pydantic、PyYAML、pytest、PySide6（仅状态刷新回归）、Windows Git Bash、项目 `.venv`。

## Global Constraints

- 唯一卡牌事实来源是 `card_data_raw.md`；任何代理不得编辑它。保留维护者在 raw、library 的未提交修改，不用 git 清理或覆盖。
- YAML 文本与各版本角标逐字对齐 raw；机制未实现不进数据；schema 字段只增不改。
- 新卡一律先运行 `db.scaffold`，再用 Edit 补效果块；不手写整份骨架。
- 新条件、目标过滤、动态数值、次数参数和 ext 键先登记 `core/registry.py`。
- 测试按机制命名与归组，不按式神名单独建文件。
- 每次提交前主上下文亲跑全量测试与数据校验；提交后执行 `git push`。
- 固定测试命令：`PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q`。
- 固定校验命令：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`。
- 设计细节以 `docs/superpowers/specs/2026-12-19-sixiangliuli-remaining-design.md` 为准。

---

### Task 1: 平衡性快照与旧卡面修正

**Files:**
- Modify: `db/01_jingdian/04_datiangou/10010407.yaml`、`10010408.yaml`
- Modify: `db/01_jingdian/09_jiutuntongzi/10010903.yaml`、`10010906.yaml`
- Modify: `db/01_jingdian/11_qingfangzhu/10011102.yaml`、`10011104.yaml`
- Modify: `db/02_buyezhihuo/05_rihefang/10020502.yaml`、`10020505.yaml`
- Modify: `db/02_buyezhihuo/06_lianyou/10020603.yaml`、`10020604.yaml`
- Modify: `db/03_yueyehuanxiang/07_shanfeng/10030702.yaml`
- Modify: `db/05_jiyunyuanjie/02_baimugui/10050206.yaml`
- Modify: `db/06_sixiangliuli/02_jiumingmao/10060205.yaml`、`10060206.yaml`
- Modify: `db/06_sixiangliuli/04_yuanjiulanghu/10060405.yaml`
- Test: `tests/test_balance_2021_stats.py`、`tests/test_balance_2021_effects.py`

**Interfaces:**
- Consumes: `CardDatabase.load().at_date(date)`、`tests.factories`。
- Produces: 15 条新 history 快照；滋养 20200327 与迅 20200624 的修正快照。

- [ ] **Step 1: 写版本解析与行为失败测试**

在 `test_balance_2021_stats.py` 增加参数化版本断言，覆盖全部日期、等级、身材和耗能：

```python
@pytest.mark.parametrize(
    ("card_id", "date", "level"),
    [(10011102, 20210422, 2), (10011104, 20210422, 1),
     (10020603, 20210422, 2), (10020604, 20210422, 1)],
)
def test_20210422_card_levels(balance_db, card_id, date, level):
    assert _card_at(balance_db, card_id, date).level == level
```

在效果测试中明确鬼眸空库无效果，而非仍按鬼眸自身等级造成伤害：

```python
def test_reveal_top_scales_damage_and_empty_deck_is_noop(gdb):
    game, own, enemy = _game(gdb, 100502, 20210422, level=2)
    own.deck.clear()
    play(game, 0, 10050206, target=Ref(player=1, shikigami=1))
    assert enemy.shikigami[1].health == 6
```

- [ ] **Step 2: 运行目标测试并确认因新快照缺失而失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_balance_2021_stats.py tests/test_balance_2021_effects.py`

- [ ] **Step 3: 添加完整快照并修正旧版**

逐卡复制上一快照后按设计第一节修改。鬼眸使用 `reveal_deck_top(memo="deck_top_level")`，伤害用 `{"memo": "deck_top_level", "per": 2}`；空库 memo 必须为 0。声东击西主动与响应路径都提供本次战斗 +2 力量。迅新版响应改挂 `on_enter_combat`，条件为敌方入场且山风在战斗区。

- [ ] **Step 4: 验证并提交**

Run: 两个平衡性测试文件、全量 pytest、`db.validate`。
Commit: `fix(平衡性): 录入四相琉璃同期调整并修正旧卡面`，随后 `git push`。

### Task 2: 四领主觉醒持续身材光环

**Files:**
- Modify: `core/actions.py:928-1035`、`core/engine.py:415-611`
- Modify: `db/06_sixiangliuli/03_huoqumo/10060306.yaml`
- Modify: `db/06_sixiangliuli/04_yuanjiulanghu/10060406.yaml`
- Test: `tests/test_pack06_data.py`、`tests/test_pack06_mechanics.py`

**Interfaces:**
- Produces: `stat_aura(kind="friendly_faction", scope="game", faction=<派系>, power=1, health=1, once_key="awaken_faction")`；光环按来源式神 id 找当前实体，只作用于其他同派系式神。

- [ ] **Step 1: 写光环持续性失败测试**

真实 YAML 用例须证明觉醒时、复活后和派系变化后均正确增减，而非一次性写 `perm_power/perm_health`：

```python
def test_awakened_faction_aura_follows_revive_and_faction(pack06_db):
    game = _game(pack06_db, FIRE_TEAM)
    own, _ = F.battle_setup(game, {0: 2})
    F.play(game, 0, 10060306)
    other = own.shikigami[1]
    assert other.perm_power == 0
    assert other.ext["dyn_power"] == 1
    other.faction = "紫岩"
    game._refresh_stat_auras()
    assert other.ext["dyn_power"] == 0
```

- [ ] **Step 2: 运行并确认旧实现失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_pack06_data.py -k faction_aura`

- [ ] **Step 3: 实现通用派系光环并替换永久增益**

扩展 `stat_aura` 的 game 作用域与 `once_key`，在 `_refresh_stat_auras` 中按来源 id、其他式神和当前派系重算 `dyn_power/dyn_health`。觉醒 YAML 的触发部分保持与基础能力逐字同构，只把其他同派系式神的一次性永久 buff 改成上述光环。

- [ ] **Step 4: 验证并提交**

Run: `tests/test_pack06_data.py tests/test_pack06_mechanics.py`、全量 pytest、`db.validate`。
Commit: `fix(四相琉璃): 将领主觉醒身材改为持续光环`，随后 `git push`。

### Task 3: 面灵气伤害时点与事件派系条件

**Files:**
- Modify: `core/events.py`、`core/engine.py` 伤害管线、`core/actions.py`、`core/registry.py`
- Test: `tests/test_damage.py`、`tests/test_pack06_mechanics.py`

**Interfaces:**
- Produces: `on_pre_shield_0`、`on_before_health_3`，均为 insert 事件。
- Produces: `scale_damage(multiplier=1, divisor=1, rounding="ceil")`，修改 `ctx.event["damage"].amount`。
- Produces: 条件 `source_faction`、`victim_faction`、`faction_relation={left,right,relation}`。

- [ ] **Step 1: 写伤害顺序失败测试**

覆盖 4 点同派系伤害经鸮之守护变 3、再由觉醒面灵气减半为 2；不同派系反击经翻倍后仍由毒蚀改为 0；基础减伤位于暴击之后。另用合成监听记录事件顺序：

```python
assert events == ["on_pre_shield_0", "on_pre_shield_1", "on_before_health_3"]
```

- [ ] **Step 2: 运行并确认事件或动作不存在**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_damage.py tests/test_pack06_mechanics.py -k "pre_shield_0 or before_health_3 or faction_relation"`

- [ ] **Step 3: 实现事件、倍率动作与条件**

核心倍率逻辑保持原子化：

```python
ev = (ctx.event or {}).get("damage")
if ev is not None:
    value = ev.amount * multiplier
    ev.amount = (value + divisor - 1) // divisor if rounding == "ceil" else value // divisor
```

普通伤害和贯通提前扣血路径都接入 `on_before_health_3`；转移新事件从护甲计算前0进入的既有规则不变。派系条件任一端不是式神时返回 False。

- [ ] **Step 4: 验证并提交**

Run: 受影响测试、全量 pytest、`db.validate`。
Commit: `feat(引擎): 增加派系伤害时点与倍率修正`，随后 `git push`。

### Task 4: 派系变更、来源关键词与派系种数

**Files:**
- Modify: `core/events.py`、`core/actions.py`、`core/engine.py`、`core/targets.py`、`core/registry.py`
- Test: `tests/test_pack06_mechanics.py`

**Interfaces:**
- Produces: `change_faction(faction=None, random_other=False, permanent=False)`。
- Produces: `on_faction_changed {target, old, new, source}`，insert 时机。
- Produces: `grant_keyword(scope="faction")`；`ShikigamiState.ext["faction_keyword_grants"]` 记录来源 uid、关键词和类别。
- Produces: 动态数值 `{"faction_count": {"scope": "any"|"friendly"}}`，可供伤害、抽牌和重复次数读取。

- [ ] **Step 1: 写派系变化失败测试**

测试实际改变才发事件、永久与临时字段差异、随机结果不等于旧派系、形态进场不补发、切换只移除该形态旧关键词，以及其他来源同名关键词和一次性消耗不被误删。测试自欺与禁断之面的动态种数。

- [ ] **Step 2: 运行确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_pack06_mechanics.py -k "faction_change or faction_keyword or faction_count"`

- [ ] **Step 3: 实现最小通用机制**

`change_faction` 只更新目标状态并发事件；永久时同时写 `faction/perm_faction`。来源关键词记录采用字典列表，形态离场和下一次变更先移除同来源旧实例。动态数值统一遍历未气绝式神并取 `faction` 集合长度。

- [ ] **Step 4: 验证并提交**

Run: 受影响测试、全量 pytest、`db.validate`。
Commit: `feat(引擎): 支持派系变更与来源关键词`，随后 `git push`。

### Task 5: 实际移除事件与饿鬼通用动作

**Files:**
- Modify: `core/events.py`、`core/engine.py`、`core/actions.py`、`core/targets.py`、`core/registry.py`
- Test: `tests/test_pack06_mechanics.py`

**Interfaces:**
- Produces: `Game._note_target_removed(source, controller, target_kind, target, amount=1)` 与 queue 事件 `on_target_removed`。
- Produces: 牌手 ext `removal_counts_game`，以来源式神 id 为键累计实际移除次数；动态数值 `{"removal_count": "self"}` 读取当前来源式神计数。
- Produces: `strip_shield(only="shield")`、永久增益过滤 `perm_gain_positive`、`transfer_positive_perm_bonus()`。
- Produces: `remove_deck(memo="removed_card_type")` 写入本次实例主类型；条件键 `memo_card_type` 匹配该值，空库覆盖为 `None`。

- [ ] **Step 1: 写实际移除账本失败测试**

逐项断言：0 护甲、无形态、0/0 永久修正和空库均不触发；正护甲、实际形态、合法幻境、正永久增益与实际牌库顶牌各计一次。幻境完整触发 `on_before_field_destroy/on_field_destroyed`，形态完整触发离场能力。混合永久 +2/-1 转移后目标为 0/-1、饿鬼为 +2/+0。

- [ ] **Step 2: 运行确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_pack06_mechanics.py -k "removal or positive_perm"`

- [ ] **Step 3: 集中接线**

只在实际操作成功后记账；不要让普通伤害消灭自动等同于移除。`transfer_positive_perm_bonus` 分别计算 `max(0, perm_power)` 与 `max(0, perm_health)`，只清零正值并给来源饿鬼等量永久增益。合法目标要求其他未气绝式神且两项至少一项严格大于 0。

- [ ] **Step 4: 验证并提交**

Run: 受影响测试、全量 pytest、`db.validate`。
Commit: `feat(引擎): 统一实际移除事件与增益转移`，随后 `git push`。

### Task 6: 净琉璃御前与樱雪姬数据

**Files:**
- Create: `db/06_sixiangliuli/05_jingliuliyuqian/` 式神、8 主牌
- Create: `db/06_sixiangliuli/06_yingxueji/` 式神、8 主牌、51 衍生牌
- Modify: `core/actions.py` 的 `random_enhance`、`launch_attack` 与动态数值通用参数
- Test: `tests/test_pack06_data.py`、`tests/test_pack06_mechanics.py`

**Interfaces:**
- Consumes: Task 3 的派系事件条件、Task 4 的动态数值。
- Produces: `random_enhance(selection="hand_same_id", dedupe="history", max_count=3)` 保持既有默认；新增 `selection="current_card"`、`dedupe="current_keywords"|"own_keyword_history"`，分别供明澈与吞天复用。
- Produces: `snapshot_form(accumulate=True)` 使用动态 power/health 累加实例修饰，而非覆盖上次快照。
- Produces: `launch_attack(random_order=True)` 可遍历已解析集合并随机排序。

- [ ] **Step 1: 用脚手架生成骨架**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100605 --name 净琉璃御前 --slug jingliuliyuqian --faction green --power 2 --health 5 --with-cards
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100606 --name 樱雪姬 --slug yingxueji --faction blue --power 2 --health 5 --with-cards
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold card --shikigami 100606 --seq 51 --name 俱利伽罗丸 --type spell --level 1 --token
```

- [ ] **Step 2: 写手牌关键词与群体攻击失败测试**

明澈测试须覆盖两张同名牌独立、已有外来关键词导致该项不重复、关键词池满仍加力量。净琉璃测试固定 RNG 顺序，确认所有苍叶目标各攻击一次且本牌随后进入正常战斗。樱雪姬测试使用前投射/充能/抽牌、形态离场能量继承和双方回合红染之樱。

- [ ] **Step 3: 实现通用参数并填写全部 YAML**

按设计第三节逐卡组合 op。明澈每次先 `add_mod(to=hand,key=enhance,amount=1)`，再以 14 项关键词池执行当前关键词去重。琉璃光境不限伤害类型且覆盖双方牌手。暗羽授予持续直击。山之石雪之雫以连续伤害事件能力覆盖当前青岚式神及牌手眩晕。

- [ ] **Step 4: 验证并提交**

Run: `tests/test_pack06_data.py tests/test_pack06_mechanics.py`、全量 pytest、`db.validate`。
Commit: `feat(四相琉璃): 实装净琉璃御前与樱雪姬`，随后 `git push`。

### Task 7: 面灵气数据

**Files:**
- Create: `db/06_sixiangliuli/07_mianlingqi/` 式神与 8 主牌
- Test: `tests/test_pack06_data.py`、`tests/test_damage.py`

**Interfaces:**
- Consumes: Task 3 伤害时点、Task 4 派系变更和动态数值。

- [ ] **Step 1: 脚手架**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100607 --name 面灵气 --slug mianlingqi --faction blue --power 2 --health 5 --with-cards
```

- [ ] **Step 2: 写真实 YAML 交互失败测试**

覆盖四个使用方式文本与目标顺序、响应换人后心生七面判断、髭切准备步骤不被免疫、轮回之面进场不触发、妒心三轮重新求值且中途不排水、觉醒翻倍与向上取整。

- [ ] **Step 3: 填写全部 YAML**

新生双面、幻化万象和觉醒使用 `PlayMethod` 四个派系选项；轮回之面四个 `on_faction_changed` 块分别授予来源关键词并执行对应效果。妒心使用一个 `repeat(count=3)`，每轮投射后随机切换，以来源在场门控停止后续轮次。

- [ ] **Step 4: 验证并提交**

Run: 受影响测试、全量 pytest、`db.validate`。
Commit: `feat(四相琉璃): 实装面灵气派系切换`，随后 `git push`。

### Task 8: 饿鬼数据与灵咒

**Files:**
- Create: `db/06_sixiangliuli/08_egui/` 式神、8 主牌、`invocations.yaml`
- Test: `tests/test_pack06_data.py`、`tests/test_pack06_mechanics.py`

**Interfaces:**
- Consumes: Task 5 的移除账本、`removal_count`、永久增益转移和移除实例 memo；Task 6 的 `random_enhance(selection="current_card", dedupe="own_keyword_history")` 与 `snapshot_form(accumulate=True)`。

- [ ] **Step 1: 脚手架**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100608 --name 饿鬼 --slug egui --faction red --power 1 --health 6 --with-cards
```

- [ ] **Step 2: 写真实 YAML 失败测试**

覆盖饱腹唯一与倒计时、大快朵颐连续迅捷和其他来源迅捷隔离、无目标饥不择食、鲸吞离场后伤害、觉醒正负修正、回味三次类型分支、吞天跨区累加与自身历史去重。

- [ ] **Step 3: 填写灵咒和全部 YAML**

饱腹设置唯一、力量 +2、倒计时2及归零移除。大快朵颐复用连续灵咒关键词光环。觉醒目标使用 `perm_gain_positive` 且可选为空。回味每轮先覆盖本次移除 memo，再按本次实例主类型执行鼓舞、治疗或抽牌。吞天先用 `snapshot_form(accumulate=True)` 按 `removal_count` 累加身材，再以相同次数重复 `random_enhance(selection="current_card", dedupe="own_keyword_history", max_count=14)`；十四次后只不再获得关键词，身材仍按每次进场的当前总次数累加。

- [ ] **Step 4: 验证并提交**

Run: 受影响测试、全量 pytest、`db.validate`。
Commit: `feat(四相琉璃): 实装饿鬼移除与饱腹机制`，随后 `git push`。

### Task 9: 阿修罗数据

**Files:**
- Create: `db/06_sixiangliuli/09_axiuluo/` 式神与 8 主牌
- Modify: `core/actions.py`、`core/engine.py`、`core/registry.py`
- Test: `tests/test_pack06_data.py`、`tests/test_damage.py`

**Interfaces:**
- Produces: 牌手 ext `self_damage_taken_turn`，任一回合开始清除。
- Produces: `revive` 可写复活前倒计时 memo；`repeat.count` 支持 `{"base": 1, "memo": <key>}`。

- [ ] **Step 1: 脚手架**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100609 --name 阿修罗 --slug axiuluo --faction red --power 2 --health 5 --with-cards
```

- [ ] **Step 2: 写失败测试**

覆盖浴血只读本回合、无生炼狱治疗双方己方角色、征伐保留战斗来源与类型、破渊未气绝基础一次及气绝倒计时追加、觉醒每回合一次并产生非战斗己方伤害、无尽业火并行命中所有角色。

- [ ] **Step 3: 实现账本、快照并填写 YAML**

在既有己方伤害记账点同步设置半回合标记。破渊在复活前写 memo，复活后重复伤害。征伐使用护甲计算后的伤害转移；觉醒使用取消原事件后以阿修罗为来源另造等量 effect 伤害。

- [ ] **Step 4: 验证并提交**

Run: 受影响测试、全量 pytest、`db.validate`。
Commit: `feat(四相琉璃): 实装阿修罗己方伤害体系`，随后 `git push`。

### Task 10: 界面状态、文档、精简与最终验收

**Files:**
- Modify: `docs/rules.md`、`docs/terminology.md`、`docs/card-status.md`
- Modify: `README.md`、根目录及用户级 `AGENTS.md` 的进度说明
- Modify: `questions.md` 归档本轮已确认裁决
- Modify: 必要的 `client/gui/` 状态映射与 `tests/test_gui*.py`
- Modify: `library/mechanisms/` 仅当新增机制需要展示资源

**Interfaces:**
- Consumes: 前九任务全部事件、条件、op 与正式数据。
- Produces: `repeat(count=..., mode="atomic"|"interleaved")`；atomic 默认保持整体重复，interleaved 每轮后排水。盛开与狂风刃卷使用参数化 interleaved，不为不同 X 新增 op。

- [ ] **Step 1: 检查界面与文档完整性**

确认四派系方式选项显示内嵌图标，派系/关键词/动态身材变化刷新小卡和手牌合法性；新机制若有角标或专门展示需求，主动告知维护者。将新事件、op 参数、ext 清除时机、移除账本与伤害次序同步文档。

- [ ] **Step 2: 运行 GUI 与数据目标回归**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -n 0 tests/test_gui*.py tests/test_pack06_data.py tests/test_pack06_mechanics.py tests/test_damage.py`

- [ ] **Step 3: 删除清单式精简复查**

逐块审查本轮 diff：删除未使用 op 和重复测试，合并可参数化分支；不得削弱 text 门禁、schema 校验、时序断言与安全检查。大批量代码变化后重建 codebase-memory full 索引。

- [ ] **Step 4: 主上下文最终全量验收**

Run: 全量 pytest 与 `db.validate`，记录实际通过数和警告；任何失败先修复再重跑，不采信子代理自报数字。

- [ ] **Step 5: 最终提交**

仅 add 本任务实际修改的文件，不纳入 `.codebase-memory/`、`diy_trial/` 或维护者未要求提交的本地内容。
Commit: `docs(四相琉璃): 同步全卡机制与版本进度`，随后 `git push`。
