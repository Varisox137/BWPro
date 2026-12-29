# 联机房间统一 RNG 与竹取物语上限修复 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让联机房间从先手到后续效果共用可复现的单一 RNG 序列，支持开局前 admin 指定 seed，并修正竹取物语最多降低 5 耐久的截断。

**Architecture:** Room 用联合 SHA-256 生成或接受一个 seed，再以同一个 `random.Random` 驱动座位映射、setup 和 Game。admin 的设种指令仅由 Room 在开局前处理；竹取物语通过通用 op 的可选参数实现，既有调用行为不变。

**Tech Stack:** Python 3.14、FastAPI/WebSocket、pytest、PySide6 offscreen 全量测试。

## Global Constraints

- 中文 conventional commit；每次 commit 后执行 `git push`。
- 先写失败测试并确认失败原因，再写最小实现。
- 不修改 `card_data_raw.md`；竹取物语 YAML 的 `text` 保持逐字不变。
- 默认热坐与测试不传共享 `rng` 时保持原随机序列，只有 Room 显式传入共享实例。
- 测试命令：`PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q`。

---

### Task 1: 修正竹取物语 5 点耐久截断

**Files:**
- Modify: `core/actions.py:2200-2265`
- Modify: `db/03_yueyehuanxiang/03_huiyeji/10030308.yaml:19-28`
- Modify: `docs/rules.md` 中竹取物语代伤说明
- Test: `tests/test_mechanics.py:3303-3317`

**Interfaces:**
- Consumes: 既有 `redirect_to_field(max_amount=5)`，默认仍保留超出部分。
- Produces: 新增 `zero_original: bool = False`；为 true 时原伤害始终归零，耐久代受量仍受 `max_amount` 截断。

- [ ] **Step 1: 先修改实卡测试以表达正确规则**

把 `test_field_redirect_uses_max_five_or_whole_damage` 改名为 `test_field_redirect_clamps_to_five`，并改为：

```python
def test_field_redirect_clamps_to_five(real_game):
    """竹取物语原伤害始终归零，幻境每次至多降低 5 耐久。"""
    game = real_game([100303, 100101, 100102, 100103], check_deck=False)
    player, _ = F.battle_setup(game, {0: 3})
    play(game, 0, 10030308)
    _place_field(game, 0, 10030301, 20)
    shiki = player.shikigami[0]

    game.deal_to_shikigami(Ref(player=0, shikigami=0), 8, Ref(player=1, shikigami=0))
    assert shiki.health == 5
    assert player.fields[0].intensity == 15
    player.fields[0].intensity = 20
    game.deal_to_shikigami(Ref(player=0, shikigami=0), 3, Ref(player=1, shikigami=0))
    assert shiki.health == 5
    assert player.fields[0].intensity == 17
```

- [ ] **Step 2: 运行测试确认旧数据失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_mechanics.py -k field_redirect_clamps_to_five`
Expected: 第一段耐久断言失败，旧实现把 8 点全部改降耐久，实际剩余耐久为 12 而非 15。

- [ ] **Step 3: 增加原伤害归零参数并修改 YAML**

`redirect_to_field` 增加 `zero_original: bool = False`。计算 `amt` 后：

```python
if zero_original:
    ev.amount = 0
else:
    ev.amount -= amt
```

无 `max_amount` 的原有路径保持不变。竹取物语能力步改为：

```yaml
- {op: redirect_to_field, field_shikigami: self, max_amount: 5, zero_original: true}
```

YAML 注释与 `docs/rules.md` 统一为“生成数值为 min(5,原伤害量) 的耐久降低事件，原辉夜姬受伤事件的伤害量改为 0”。

- [ ] **Step 4: 复跑测试**

Run: 同 Step 2，另跑 `tests/test_mechanics.py -k "redirect_to_field or field_redirect"`。
Expected: 全部通过，其他 `max_amount` 用例仍保留溢出伤害。

- [ ] **Step 5: 提交并推送**

```bash
git add core/actions.py db/03_yueyehuanxiang/03_huiyeji/10030308.yaml docs/rules.md tests/test_mechanics.py
git commit -m "fix(辉夜姬): 修正竹取物语耐久截断"
git push
```

---

### Task 2: 联合 seed、开局日志与共享 Random

**Files:**
- Modify: `server/room.py:11-17,203-229,720-740`
- Modify: `core/setup.py:65-106`
- Modify: `core/engine.py:207-213`
- Test: `tests/test_server.py`

**Interfaces:**
- Consumes: `random.Random`、双方 `Connection.name/deck_code`、`new_game(..., first=0)`。
- Produces: `Room.game_seed: int`、`Room.rng is Room.game.rng`、`new_game(..., rng: random.Random | None = None)`。

- [ ] **Step 1: 写默认 seed 与共享实例的失败测试**

在 `tests/test_server.py` 增加：

```python
def test_room_seed_composition_and_shared_rng(db, monkeypatch, capsys):
    async def go():
        import hashlib
        monkeypatch.setattr("server.room.time.time", lambda: 1700000000)
        room = mk_room(db)
        await room.join(0, "甲", FakeWS(), _deck_code(db))
        await room.join(1, "乙", FakeWS(), _deck_code(db))
        await room.start_game()
        host, guest = room.conns
        material = "\0".join((
            "1700000000",
            hashlib.sha256(host.name.encode("utf-8")).hexdigest(), host.deck_code,
            hashlib.sha256(guest.name.encode("utf-8")).hexdigest(), guest.deck_code,
        ))
        expected = int.from_bytes(
            hashlib.sha256(material.encode("utf-8")).digest()[:4], "big")
        assert room.game_seed == expected
        assert room.rng is room.game.rng
        assert f"RNG seed {expected}" in capsys.readouterr().out
    run(go())
```

- [ ] **Step 2: 运行测试确认缺少行为**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_server.py -k room_seed_composition_and_shared_rng`
Expected: `Room` 没有 `game_seed`，测试失败。

- [ ] **Step 3: 实现联合 seed 和共享 RNG**

`server/room.py` 导入 `hashlib`，新增：

```python
def _room_game_seed(host, guest, seconds: int) -> int:
    material = "\0".join((
        str(seconds),
        hashlib.sha256(host.name.encode("utf-8")).hexdigest(), host.deck_code,
        hashlib.sha256(guest.name.encode("utf-8")).hexdigest(), guest.deck_code,
    ))
    return int.from_bytes(hashlib.sha256(material.encode("utf-8")).digest()[:4], "big")
```

Room 初始化增加 `self.game_seed: int | None = None` 和 `self.game_seed_override: int | None = None`。`start_game` 先选实际 seed，再以同一个实例驱动先手与 `new_game`：

```python
self.game_seed = (self.game_seed_override if self.game_seed_override is not None
                  else _room_game_seed(self.conns[0], self.conns[1], int(time.time())))
self.rng = random.Random(self.game_seed)
first = self.rng.randint(0, 1)
self.seat_to_player = [0, 1] if first == 0 else [1, 0]
by_player = sorted(self.conns, key=lambda c: self.seat_to_player[c.seat])
# new_game(..., seed=self.game_seed, rng=self.rng, first=0)
self._log(f"对战开始{env_note}：{by_player[0].name}（先手） vs "
          f"{by_player[1].name}，RNG seed {self.game_seed}")
```

`core/setup.py` 的 `new_game` 末尾增加 `rng: random.Random | None = None`；局部 `rng = rng or random.Random(seed)`，并原样传给 `Game`。`Game.__init__` 增加同名可选参数，`self.rng = rng or random.Random(seed)`。不传时保持原行为。

- [ ] **Step 4: 复跑测试与既有房间开局回归**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_server.py -k "room_seed_composition_and_shared_rng or room_start or mulligan"`.

Expected: 全部通过。

- [ ] **Step 5: 提交并推送**

```bash
git add server/room.py core/setup.py core/engine.py tests/test_server.py
git commit -m "feat(联机): 记录并统一对局随机序列"
git push
```

---

### Task 3: 开局前 set_rng_seed admin 指令

**Files:**
- Modify: `core/debug.py:212-303`
- Modify: `server/main.py:452-483`
- Modify: `server/room.py:772-776`
- Modify: `server/README.md`
- Test: `tests/test_client.py:223-228`
- Test: `tests/test_server.py`

**Interfaces:**
- Consumes: Task 2 的 `Room.game_seed_override` 和共享 RNG。
- Produces: `run_debug(..., ["set_rng_seed", str(value)]) -> {"op": "debug_set_rng_seed", "args": {"seed": value}}`。

- [ ] **Step 1: 写解析和开局前/后边界测试**

在 `test_debug_console_parser` 追加：

```python
assert debug_commands.run_debug(game, ["set_rng_seed", "123"]) == {
    "op": "debug_set_rng_seed", "args": {"seed": 123}}
with pytest.raises(ValueError):
    debug_commands.run_debug(game, ["set_rng_seed", "abc"])
```

在 `tests/test_server.py` 增加：

```python
def test_room_seed_override_only_before_start(db):
    async def go():
        room = mk_room(db)
        await room.join(0, "甲", FakeWS(), _deck_code(db))
        await room.join(1, "乙", FakeWS(), _deck_code(db))
        await room.debug_apply({"op": "debug_set_rng_seed", "args": {"seed": 123}})
        await room.start_game()
        assert room.game_seed == 123
        assert room.rng is room.game.rng
        state = room.game.rng.getstate()
        await room.debug_apply({"op": "debug_set_rng_seed", "args": {"seed": 456}})
        assert room.game_seed == 123
        assert room.game.rng.getstate() == state
    run(go())
```

- [ ] **Step 2: 运行测试确认失败**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q tests/test_client.py -k debug_console_parser tests/test_server.py -k "debug_console_parser or room_seed_override_only_before_start"`
Expected: 解析报未知子命令；房间测试在实现解析后仍因缺少 override 失败。

- [ ] **Step 3: 实现 Room 限定与控制台放行**

`run_debug` 在其他分支前增加：

```python
if sub == "set_rng_seed":
    need(1)
    return {"op": "debug_set_rng_seed", "args": {"seed": int(rest[0])}}
```

帮助文本加入 `set_rng_seed`。`Room.debug_apply` 在其他逻辑前处理：

```python
if cmd.get("op") == "debug_set_rng_seed":
    seed = cmd.get("args", {}).get("seed")
    if self.game is not None or isinstance(seed, bool) or not isinstance(seed, int):
        self._log("仅在未开局时接受整数 RNG seed")
        return
    self.game_seed_override = seed
    self._log(f"已设置开局 RNG seed：{seed}")
    return
if self.game is None:
    return
await self._apply_and_broadcast(None, cmd)
```

`_debug_console` 在 `room is None` 时照常拒绝；`room.game is None` 时只允许 `parts[1:]` 的首项为 `set_rng_seed`，然后照常调用 `run_debug(room.game, parts[1:])`。

`server/README.md` 增补一行：开局日志包含实际 RNG seed；控制台 `set_rng_seed <int>` 仅在未开局房间接受，用于复现完整随机序列。

- [ ] **Step 4: 复跑定向测试**

Run: 同 Step 2，并跑 `tests/test_server.py -k "seed or debug"`。
Expected: 全部通过。

- [ ] **Step 5: 提交并推送**

```bash
git add core/debug.py server/main.py server/room.py server/README.md tests/test_client.py tests/test_server.py
git commit -m "feat(服务端): 支持开局前指定随机种子"
git push
```

---

### Task 4: 全量验证与测试清单

**Files:**
- Modify: `docs/test-inventory.md`

**Interfaces:**
- Consumes: Tasks 1–3 的全部实现和测试。

- [ ] **Step 1: 全量测试**

Run: `PYTHONIOENCODING=utf-8 QT_QPA_PLATFORM=offscreen ./.venv/Scripts/python.exe -m pytest -q -o faulthandler_timeout=120 --durations=10`
Expected: 全部通过，无新增警告或退出期递归。

- [ ] **Step 2: 数据校验**

Run: `PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`
Expected: 硬门禁通过；既有非阻塞 raw 警告不扩大。

- [ ] **Step 3: 重新生成并提交测试清单**

```bash
PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe scripts/test_inventory.py
git add docs/test-inventory.md
git commit -m "docs(测试): 更新随机序列与竹取物语测试清单"
git push
```
