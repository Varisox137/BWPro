# 吉运缘结末批与互动修正实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现般若、缘结神、鬼使黑/白全部卡牌，修复吉运缘结及旧卡互动，并同步原版机制与牌库信息界面。

**Architecture:** 优先扩展现有 op、事件、目标池与变形快照，不为单卡另建旁路。牌库知识按观察者脱敏；GUI 热坐与联机共用分组展示，复杂规则先失败测试再实现。

**Tech Stack:** Python 3.14、Pydantic、PySide6、PyYAML、pytest/pytest-xdist。

## Global Constraints

- 设计：`docs/superpowers/specs/2026-12-02-jiyunyuan-final-design.md`。
- 不改 `card_data_raw.md`；YAML 的 text 逐字等于 raw；09 日期为 20210207，07/08 为 20201224，10 不进数据。
- 新 op/条件/ext 先登记 `core/registry.py`，新机制先写失败测试；测试命令固定为 `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q`。
- 每轮只跑受影响测试，最终由主上下文跑全量 pytest 与 `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`。
- commit 用中文 conventional 格式并 push；不提交 `.codebase-memory/`、`diy_trial/` 或本地 DIY 内容。

---

### Task 1: 吉运缘结互动修复

**Files:**
- Modify: `core/engine.py`, `core/actions.py`, `core/targets.py`, `core/registry.py`
- Test: `tests/test_pack05_interactions.py`

**Interfaces:**
- `battle_retarget(..., include_original=False, immediate=False)`：immediate 在登记时随机并保存目标。
- `divine` 仅 `ctx.controller == game.state.active` 时执行。
- 幽魂继续使用 `defeated_actionable`，但合法目标池与战斗区阻挡单独过滤。

- [ ] **Step 1: 写互动失败测试**

覆盖：幽魂可用原牌/投射打牌手/不可被一般选目标/觉醒不可复活；爆牌诅咒；宵月置入不触发且免费使用也消费；引路人替换时新卡不当次增强；残月敌方回合不占卜；追猎飘零之舞不能选敌方牌手但可选己方角色；乱流两名幻境各判定并依次改随机目标。

```python
def test_divine_not_opened_outside_controller_turn(real_game):
    game, player, _ = _game(real_game, [100506, *SUPPORT])
    game.state.active = 1
    game.state.players[0].shikigami[0].form = _give_form(game, 10050608)
    game.check_defeated(Ref(player=0, shikigami=0))
    game._drain_queue()
    assert game.state.pending_choice is None
```

- [ ] **Step 2: 运行新测试确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_interactions.py`
Expected: 占卜仍在敌方回合挂起、幽魂目标/出击行为或乱流目标选择不符合上述断言。

- [ ] **Step 3: 最小修复**

在占卜入口提前返回；保持爆牌前 `_proc_invocations_on_move`；目标池排除一般幽魂但保留其主动用牌/出击例外；`battle_retarget(immediate=True)` 保存每次即时随机结果；引路人仅由装配点应用修饰。所有新键登记。

- [ ] **Step 4: 回归验证**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_interactions.py tests/test_pack05_new_cards.py tests/test_pack05_coin_deck_luck.py tests/test_divination.py tests/test_combat.py`
Expected: 全绿。

### Task 2: 般若与缘结神机制

**Files:**
- Modify: `core/actions.py`, `core/engine.py`, `core/events.py`, `core/registry.py`
- Test: `tests/test_pack05_deck_play_and_bond.py`

**Interfaces:**
- `auto_use_deck_top(card_id: int)`：顶牌 id 匹配则展示、离库并免费使用。
- `attach_deck_invocation(..., field_bonus: str | None = None)`：每个同名幻境额外结附一张。
- `PlayerState.ext["bond_effect_times"]`：缘结抽牌及效果执行次数；`divine_count_turn` 记录本回合占卜。

- [ ] **Step 1: 写牌库顶与缘结失败测试**

验证鬼袭/恶戏免费自动使用、怨海唤声占卜回合瞬发、基础/觉醒缘结双倍、神赐对未气绝者也加身材、绯色花月只增幅牌库结附且同名叠加、都要在一起不增幅。

```python
def test_bond_effect_repeats_after_source_defeated(real_game):
    game, player, _ = _game(real_game, [100508, *SUPPORT])
    _play(game, 10050808)
    game.state.players[0].shikigami[0].defeated = True
    _attach_named_to_deck_top(game, "缘结")
    game.draw_cards(0, 1)
    game._drain_queue()
    assert player.shikigami[0].health == player.shikigami[0].max_health
    assert player.ext["bond_effect_times"] == 2
```

- [ ] **Step 2: 运行测试确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_deck_play_and_bond.py`
Expected: 牌库顶自动使用 op 不存在、缘结只生效一次或幻境加成范围错误。

- [ ] **Step 3: 实现最小通用机制**

牌库顶使用复用正常 spell/combat 管线；缘结倍率驱动 `on_invocation_drawn` 与 draw_trigger 重复，保留形态每回合一次限制；结附加成仅显式声明 `field_bonus="绯色花月"` 的步骤读取。

- [ ] **Step 4: 回归验证**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_deck_play_and_bond.py tests/test_pack05_mechanisms.py tests/test_invocation_assault.py`
Expected: 全绿。

### Task 3: 鬼使黑/白双向切换

**Files:**
- Modify: `core/engine.py`, `core/actions.py`, `core/model.py`, `core/registry.py`
- Test: `tests/test_pack05_switch_shikigami.py`

**Interfaces:**
- `switch_shikigami(into: int, reason: str)`：支持 `energy_defeat`、`countdown`、`effect`、`defeated`。
- `PlayerState.ext["switch_back_count"]`：仅倒计时白→黑递增，供索命复制。
- 黑白共享 `stuns` 与 `invocations`；倒计时白→黑恢复快照，黑→白仅保留白永久效果。

- [ ] **Step 1: 写切换失败测试**

覆盖黑气绝能量足/不足、气绝计杀、白气绝保持气绝、倒计时恢复形态与增减益、共享灵咒眩晕、白仅能用指定牌、索命首次 +0/+0 且复制只计倒计时、夺命宣判双方回合结束给甲。

```python
def test_switch_back_restores_black_snapshot_and_counts_once(real_game):
    game, player, _ = _game(real_game, [100509, *SUPPORT])
    black = player.shikigami[0]
    black.form = _give_form(game, 10050903)
    black.temp_power = 2
    _switch(game, 10050999, reason="effect")
    _switch(game, 100509, reason="countdown")
    assert black.form.id == 10050903
    assert player.ext["switch_back_count"] == 1
```

- [ ] **Step 2: 运行测试确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_switch_shikigami.py`
Expected: 切换 op 不存在或原变形框架错误恢复/计数。

- [ ] **Step 3: 实现双向快照与使用限制**

黑白使用独立快照策略，不改普通 transform/untransform；气绝切换走击杀账本，白气绝不复活；兄弟之忆/冥界领路人/魂狩加入白专用放行，幽魂例外不扩散。

- [ ] **Step 4: 回归验证**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_switch_shikigami.py tests/test_defeated_actionable_form.py tests/test_combat_reuse_on_defeat.py tests/test_pack04_mech.py`
Expected: 全绿。

### Task 4: 三式神数据与原版机制说明

**Files:**
- Create: `db/05_jiyunyuanjie/07_bore/`, `db/05_jiyunyuanjie/08_yuanjieshen/`, `db/05_jiyunyuanjie/09_guishibai/`
- Modify: `library/mechanisms/*.yaml`, `db/envs.py`（仅在自动日期解析不足时）
- Test: `tests/test_pack05_final_data.py`

**Interfaces:**
- 使用 Task 2/3 的 op；不新增未注册 op。
- 09 实体 10050999 为 `kind=transform` 的鬼使白；10050951/52 为衍生牌。

- [ ] **Step 1: 脚手架与静态数据**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100507 --name 般若 --slug bore --faction blue --power 3 --health 4 --with-cards
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100508 --name 缘结神 --slug yuanjieshen --faction purple --power 1 --health 5 --with-cards
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold shikigami --id 100509 --name 鬼使黑 --slug guishibai --faction red --power 3 --health 4 --with-cards
```

补齐全部卡静态字段、text、衍生牌和灵咒；逐卡映射 Task 2/3 op。library 机制文本按 raw 通用机制节同步，保留现有版本变体命名。

- [ ] **Step 2: 数据硬校验**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`
Expected: 通过；新增定义 text/角标与 raw 一致。

- [ ] **Step 3: 真实数据行为测试**

为 24 张构筑卡、冥界领路人、魂狩、缘结各写至少一个行为用例；09 环境解析为 20210207，早于该日期不存在。

- [ ] **Step 4: 运行真实数据与相关旧测试**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_pack05_final_data.py tests/test_data.py tests/test_db.py`
Expected: 全绿。

### Task 5: 占卜知识与牌库详情弹窗

**Files:**
- Modify: `core/engine.py`, `core/actions.py`, `server/room.py`
- Create: `client/gui/deck_info.py`
- Modify: `client/gui/battle.py`, `client/gui/online.py`
- Test: `tests/test_deck_info.py`, `tests/test_gui_deck_info.py`

**Interfaces:**
- `Game.deck_info(viewer: int, target: int) -> list[dict]`：返回 `{kind:"card", card, position}` 或 `{kind:"backs", first, last}`。
- 洗牌统一调用 `Game.shuffle_deck(player)` 清除该牌库所有观察者知识。
- `DeckInfoDialog(groups, invocation_counts)`：已知卡图+序号、未知连续卡背区间，左下角灵咒计数。

- [ ] **Step 1: 写知识与脱敏失败测试**

```python
def test_deck_info_groups_unknown_ranges_and_hides_ids(real_game):
    game, player, _ = _game(real_game, [100502, *SUPPORT])
    _divine_and_move(game, count=2, first="top", second="bottom")
    groups = game.deck_info(0, 0)
    assert [g["kind"] for g in groups] == ["card", "backs", "card"]
    assert groups[1]["first"] == 2 and groups[1]["last"] == len(player.deck) - 1
    assert "id" not in _sanitized_opponent_backs(groups[1])
```

补洗牌失效、为敌方占卜时知识归观察者、联机不泄露未知 id、左下灵咒数量。

- [ ] **Step 2: 运行测试确认失败**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_deck_info.py tests/test_gui_deck_info.py`
Expected: `deck_info` 不存在或联机仍泄露/无法分组。

- [ ] **Step 3: 实现知识记录与统一洗牌**

占卜按观察者记录 uid；现有 `rng.shuffle(p.deck)` 调用改为 `Game.shuffle_deck(p)`；服务端只发送分组后的公开信息。GUI 使用大卡图与卡背，左下角复用现有灵咒计数。

- [ ] **Step 4: 运行界面与联机回归**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q tests/test_deck_info.py tests/test_gui_deck_info.py tests/test_gui_online.py tests/test_server.py`
Expected: 全绿。

### Task 6: 文档、精简与最终验收

**Files:**
- Modify: `docs/rules.md`, `docs/terminology.md`, `docs/card-status.md`, `README.md`, `AGENTS.md`, `questions.md`

- [ ] **Step 1: 同步文档与 thoughts 结论**

逐项写明 15 条是修复还是既有行为验证；登记新 op/事件/ext、牌库顶使用、双向切换、占卜知识与界面。更新进度为 68 式神、605 卡（以最终 db.validate 为准）。

- [ ] **Step 2: 精简复查**

检查新增 op 是否有消费者、能否复用参数、测试是否跨层重复；修复子代理过度设计与陈旧注释，不删除校验/安全代码。

- [ ] **Step 3: 主上下文全量验证**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate
git diff --check
```

Expected: 全绿；记录实际数字，不采信子代理自报。

- [ ] **Step 4: 提交并推送**

```bash
git add core db client server tests docs README.md AGENTS.md questions.md
git commit -m "feat(吉运缘结): 实现末批式神并修复全包互动"
git push
```
