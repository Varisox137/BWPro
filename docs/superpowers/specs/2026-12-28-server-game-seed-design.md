# 联机房间可复现 RNG seed 设计

## 目标

房间开局时生成并记录可复现的对局 RNG seed；管理员可在开局前显式指定 seed，开局后禁止修改。

## 方案

### 默认 seed

`Room.start_game` 在创建 `Game` 前计算 32 位无符号 seed：

1. 固定取 `conns[0]` 为房主、`conns[1]` 为另一名玩家，与随机先手映射无关。
2. 取服务器 `int(time.time())` 秒级时间。
3. 分别对双方玩家名 UTF-8 字节计算 SHA-256，使用十六进制摘要。
4. 将秒数、房主名字摘要、房主原始卡组码、另一方名字摘要、另一方原始卡组码按此顺序以 NUL（`\0`）分隔拼接。
5. 对拼接文本 UTF-8 字节计算 SHA-256，取摘要前 4 字节大端整数，传给 `new_game`。

使用稳定哈希而非 Python 内置 `hash()`，保证跨进程一致。`Room.game_seed` 保存实际使用的 seed；开局“对战开始”日志附带该值。

### 全局唯一随机序列

`Room.start_game` 以实际 seed 创建单个 `random.Random`，并用它替换房间的 `self.rng`。先手座位映射、双方式神位置、初始牌库与手牌、对局内效果及房间超时随机选择全部共用这一实例：

- `Game.__init__` 与 `core.setup.new_game` 增加可选 `rng` 参数；传入时不再另建随机源。
- Room 先以共享实例决定先手，再把同一实例传给 `new_game`，后者继续用于式神排序并交给 `Game` 持有。
- 不传 `rng` 的既有热坐/测试调用保持原来的随机序列，避免非服务端行为变化。
- 房间 ID 等开局前管理随机数不属于对局序列，不要求追溯。

### 开局前指定 seed

新增 admin 文本指令 `set_rng_seed <int>`，解析为 `{"op": "debug_set_rng_seed", "args": {"seed": value}}`。

- `Room.debug_apply` 在 `self.game is None` 时接受并保存到 `Room.game_seed_override`，打印房间日志；无需向客户端广播。
- 对局已经开始时拒绝该 op，不改变 `game.rng`。
- 其他 debug op 仍只在游戏创建后执行。
- 服务端控制台仅对 `set_rng_seed` 放行未开局房间；其余指令仍提示“对局未开始”。
- `start_game` 优先使用 override，否则使用默认联合计算值。显式 seed 只影响本局创建时的完整随机序列，不提供中途重置。

不在引擎 `DEBUG_COMMANDS` 增加中途生效的实现，避免绕过“仅未开始可接受”的限制。

## 测试

- 固定秒数、玩家名和卡组码时，默认 seed 与独立 SHA-256 计算结果一致，且开局日志包含该值。
- 开局前 `set_rng_seed` 能覆盖默认值并用于 `new_game`。
- 开局后同名 op 被拒绝且不改变 RNG 状态。
- Room、setup 与 Game 持有同一 RNG 实例，先手、式神排序、初始牌库和后续随机消费处于同一连续序列。
- 控制台解析返回正确 op/参数，非 int 输入报错。
- 受影响测试通过后运行全量 pytest 与 `db.validate`。
