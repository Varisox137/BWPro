# 术语表（中文 ↔ 代码标识）

代码与数据库中的命名以此表为准。状态：✅ 已统一 / 🔧 预留（数据可携带，机制未实现）。

## 核心概念

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 牌手 | `player` / `PlayerState` | 局内参战实体：有生命/护甲、可被指定为目标 | ✅ |
| 玩家（账号） | （Phase 2 服务端概念） | 参与对局的账号/连接，不进入 GameState | 🔧 |
| 式神（非召唤物） | `shikigami` | `ShikigamiDef.kind = "shikigami"` | ✅ |
| 召唤物 | `summon` | `kind = "summon"`；气绝即离场、不可升级、入场 1 级（暂定）、生成即进入战斗区 | ✅ |
| 变形物 | `kind = "transform"` | `ShikigamiDef.kind="transform"`：视同召唤物类不入构筑池/测试卡组；由 `transform` 动作变入（继承座位/等级，不继承增减益；变形/还原均为再进场——进场顺序排本队最后，见「进场顺序」行），`untransform`/气绝前2 按 `transform_origin` 快照还原（快照携带的剩余倒计时优先保留、不被能力进场重置初值）；保留"所属式神" `transform_owner`（无法使用原式神的牌）；"该式神的专属牌"判定口径 `Game._card_owner_sid`——变形物视为原式神（裁决(4)：读心 reveal/万象之书 generate friendly_others/忘忧的旋律 `_open_card_name_pick` 三读取点统一） | ✅ |
| 替换物 | `kind = "replace"` | `ShikigamiDef.kind="replace"`（规则评审⑤从 transform 拆出：替换无快照不还原，与变形语义互斥——loader 校验 transform/replace 两 op 各自只能指向对应 kind 的实体，引擎 `_replace_shikigami` 同口径守卫）：由 `replace` 动作换入（继承座次/等级；气绝即气绝、复活仍为替换物），`ext["replace_owner"]` 记原式神 id 放行其全部卡牌；派系=替换物 def faction（觉醒·番茄的"番茄"） | ✅ |
| 实体 | entity / `ShikigamiState` | 局内式神或召唤物；记录 `home_slot`（准备区编号 1-4，召唤物 None） | ✅ |
| 幻境 | `FieldState` / `PlayerState.fields` | 在场幻境实体（`card`/`intensity`/`shikigami`）：`card` 是使用或效果召唤时进入场上的原 `CardInstance`，所属牌手拥有其能力（能力块=幻境牌 def abilities，随队列存续生效）；每方一个幻境队列，进场入队尾（`field_front` 置队首）；牌手受伤减少生命后队首幻境减等量耐久（至多降为 0），耐久 0 消灭出队，同一原牌实例携带 mods 入墓；伤害来源=所属式神在场则该式神、否则无来源。机制见 rules.md 第三十一章 | ✅ |
| 气绝 | `defeated` | `ShikigamiState.defeated`；倒计时后复活 | ✅ |
| 濒死 | `dying` | 生命 ≤ 0 但气绝事件尚未结算（伤害流程扣减生命后先标记，气绝时清除）：不受伤害/治疗、不进随机与选择目标池、不能再次被消灭；能力照常（in_play 不变）、可以攻击 | ✅ |
| 离场 | `despawned` | 召唤物气绝或被移动即离场（不视为移动、非气绝、不进复活流程） | ✅ |
| 复活 | `revive` | `revive_countdown` 归零后满血回场 | ✅ |
| 升级 | `upgrade` | 指令；`PlayerState.upgrades` 为本回合剩余升级机会 | ✅ |
| 等级（勾玉） | `level` | 1 至 `config.max_level`；0 级 = 未在场 | ✅ |
| 鬼火 | `orb` | 出牌/出击费用；己方回合开始重置，回合间不清零 | ✅ |
| 能量 | `energy` | `ShikigamiState.energy`（不夜之火批次）：式神级资源，上限 10，气绝保留；**气绝式神回合开始不充能**（气绝无能力，`_turn_start_charge` 跳过；充能晚于倒计时减少，刚复活当回合即 +1——维护者定案）；[充能] 式神己方回合开始 +1（批次顺序：先倒计时后能量）；爆能/能量出击等支付走 `engine._gain_energy/_spend_energy/_can_pay_energy` 统一入口 | ✅ |
| 出击 | `assault` | 指令；耗 1 鬼火 + 每回合唯一出击次数（`assaults_left`），驻留战斗区 | ✅ |
| 移动 | `move` | 指令；入战斗区不攻击；战斗区召唤物被移动 = 直接离场 | ✅ |
| 战斗区 | combat zone / `combat_index` | 每方至多 1 式神驻留；己方回合开始退回准备区 | ✅ |
| 准备区 | bench | 非战斗区式神所在；编号见 `home_slot` | ✅ |
| 进场顺序 | `entry_order`（`ShikigamiState` 字段） | 牌手=0、初始式神从左到右 1-4；再进场排本队最后 = 本队 max+1——变形/还原、召唤物进场、式神替换均视同新进场（答复(2)(3)(6)）；**复活不是重新入场、不更新**（答复(1)）。读取点：回合开始倒计时批次（`_turn_start_countdown`）按 entry_order 升序**动态取序**（批次内变形/还原当轮生效——答复(5)；气绝式神的复活倒计时批次仍按座位从左到右——答复(4)）；护甲/破甲清除、眩晕移除等按角色进场顺序的批次同序 | ✅ |
| 能力进场顺序 | `TriggerEntry.seq` / `TriggerRegistry` / `GameState.next_ability_seq`；兼容字段 `ability_entry` / `TempGrant.seq` | 每条能力、响应或卡牌触发登记时由全局计数器分配 `seq`，追加到所属方注册表队尾；同一事件先收集当前回合方、再敌方，每方直接按注册表物理顺序跨来源排列，不再按来源分别排序后拼接。气绝后复活、觉醒换绑、变形/还原等重新进场取得新序号；同区域重排不换序号。`ability_entry`/`TempGrant.seq` 保留作兼容和调试信息，实际触发顺序以注册表为准 | ✅ |

## 区域与卡牌流转

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 牌库 | `deck` | 区域 | ✅ |
| 手牌 | `hand` | 区域 | ✅ |
| 墓地 | `graveyard` | 区域（UI 不可见） | ✅ |
| 除外区 | `exiled` | 标准区域之一（放逐/移出游戏；协战主牌使用后亦进入此区） | ✅ |
| 弃牌 | `discard` | `discard` 动作：弃掉手牌中谓词匹配的牌（所属式神/全部，可限张数），进入墓地 | ✅ |
| 移除 | `remove` | 移出游戏（入 exiled 区域），与弃牌区分——已落地：`remove_deck`（磨牌，牌库顶/底 N 张入 exiled，孟婆系）/`purge_copies`（同名牌手牌+牌库移除，奈何桥头）/`purge_named_card`（命名清除，忘忧的旋律）/`transform_hand_card`（转化原牌 exiled） | ✅ |
| 实际移除事件 | `on_target_removed` / `Game._note_target_removed` | 显式移除实际成功后发出的延时事件，payload `{player, source, target_kind, target, amount}`；控制者 ext `removal_counts_game` 按来源式神 id 记本局次数，动态数值与 repeat 次数均可用 `{"removal_count": "self"}` 读取。普通伤害消灭与空移除不触发；形态/幻境移除分别走完整离场/消灭链 | ✅ |

## 属性与修正

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 生命 | `health` | `base_health + perm_health` 为上限 | ✅ |
| 力量 | `power` | `base_power + perm_power + temp_power` = `eff_power` | ✅ |
| 护甲 | `shield` | 被伤害优先消耗；己方回合开始清除 | ✅ |
| 破甲 | `fragile`（shield 负值） | 与护甲合并为单一有符号 `shield`（>0 护甲 / <0 破甲）；变化事件以 kind 参数区分方向（rules.md 第六章）：减少只扣已有同向值、获得先抵消反向再盈余同向；受伤时每点破甲使伤害 +1（伤害流程批次 4，贯通修正跳过、穿刺不动）；回合开始双向清除（keep_shield 仅保正值） | ✅ |
| 战力 | `combat_power` | 后续大版本主题机制，尚未按独立卡面术语实装；在此之前**鼓舞/出击加成统一描述为“力量”**（持续窗口见「鼓舞/压制」）。战斗牌的“+力量”为临时力量，现与出击加成共用战斗终止点核销通道（响应插入经 `_battle_power` 挂账） | 🔧 |
| 乏力 | `weak` | 战力的负向对应 | 🔧 |
| 永久修正 | `perm_power` / `perm_health` | 气绝后复活保留 | ✅ |
| 永久正增益转移 | `transfer_positive_perm_bonus`（动作） | 目标须为其他未气绝式神，配合 `perm_gain_positive` 排除 0/0；力量与生命分别仅转移 `max(0, 永久修正)`，负修正保留，来源获得等量永久增益，每个实际目标只记一次移除 | ✅ |
| 临时修正 | `temp_power` | 气绝时清除（临时/永久的区分 = 复活能否保留）；光环类 Phase 5 | ✅ |
| 攻击后到期强化 | `attack_buffs` / `attack_buff`（动作） | 挂账式临时强化（临时力量 + 授予关键字）：自身作为攻击者的战斗终止点核销（rules.md 第四章战斗步骤"直到攻击后"）；气绝清空 | ✅ |
| 护甲保留 | `keep_shield` | `ShikigamiState.keep_shield`：护甲不再于己方回合开始移除（觉醒·兵俑） | ✅ |
| 破甲保留（式神级） | `keep_fragile` | `ShikigamiState.keep_fragile`：该式神的破甲不再于己方回合开始移除（keep_shield 对称机制；肿胀体质——形态结附期间经 `keep_fragile` 动作授予、形态离场解除；与敌方觉醒·清姬 `keep_enemy_fragile` tags 通道叠加判定） | ✅ |

## 卡牌数据

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 法术牌 | `spell` | card_type | ✅ |
| 战斗牌 | `combat` | card_type | ✅ |
| 形态牌 | `form` | card_type | ✅ |
| 幻境牌 | `field`（card_type） | card_type=field + `intensity`（耐久，必填正整数）/ `field_front`（进场置队首旗标，缺省队尾）：使用后原 `CardInstance` 由 `FieldState.card` 持有并留在场上，先召唤入队再执行进场效果；离场时同一对象入墓。效果直接召唤创建 `generated=True` 原牌。首批实卡已落地（03 月夜幻响第二批 20 张）；在场实体的关键字经 `field_keywords` 声明 | ✅ |
| 协战牌 | `reinforce` / `options` / `choice` | card_type=协战主牌（shikigami 主 + shikigami2 副双归属）；`options` = 两个子选项 token 卡 id（[0] 主侧 [1] 副侧）；打出时 cmd 带 `choice`（0/1）选择 → 合法性（出战/等级/鬼火/目标）按子卡 → 生成 token 入手并视作从手牌使用（完整使用事件流程）→ 主牌离手进 `exiled` 区（不进墓地）；[羁绊] 不进关键词表，实现为子卡普通 steps；**羁绊触发条件 = 使用此牌时对应式神在场（等级 ≥1 且未气绝）**——step 级 `condition: {shikigami_active: <式神id>}` 门控（generate 类），倒计时增减/发起攻击/形态进场类由 op 空操作语义隐式满足 | ✅ |
| 觉醒牌 | `subtype = "awaken"` | **不是主类型**：任意 card_type + subtype（rules.md 第二十二章）；法术觉醒使用事件流程：墓地 → `on_before_awaken`（觉醒前，即时）→ 替换式神能力 → 法术本身效果 → `on_awakened`（觉醒后，延时）→ 永久身材增益（`awaken_power`/`awaken_health`；普通式神插入气绝仍获得，黑/白双向切换均写回觉醒方快照，武士之灵由幽魂承接） | ✅ |
| 觉醒（状态） | `awakened` | `ShikigamiState.awakened` = 觉醒牌 id；能力改读该牌 `abilities` 块；气绝/复活保留（但气绝时能力不在场——觉醒门控类判定要求未气绝） | ✅ |
| 觉醒能力 | `abilities` | `CardDef.abilities`：觉醒牌携带的能力块（替换式神基础能力） | ✅ |
| 形态能力 | `abilities`（形态牌） | 形态牌携带的能力块：结附期间生效（与觉醒能力并存，觉醒替换不覆盖；如风符·瞬的回合结束自毁） | ✅ |
| 标签 | `tags` | 自由字符串标记（觉醒、式神专属标记等） | ✅ |
| 稀有度 | `rarity` | R/SR/SSR（良/优/极；抽卡/账号系统预留） | 🔧 |
| 卡包 | `cardpack` | 式神所属版本资料包，即 id 第 2–4 位的 vvv 段（式神 avvvss / 卡牌 avvvsscc；999 保留给中立牌） | ✅ |
| 异画 | alt art（id 的 a 位） | 所有式神、专属卡牌与中立牌 id 的第 1 位（1 = 默认卡面）；同一数据的不同卡面共享规则数据，为 GUI/美术资产预留；同一数据的不同卡面共享规则数据，为 GUI/美术资产预留 | 🔧 |
| 平衡性版本 | `versions` | yaml 顶层仅 id/name/versions（+可选 `unreleased` 标记，见「未加入」行），规则数据全部在 versions.history 的版本快照中（每条 = date + 完整数据，不按差量；首条 date = 发布日期）；`best` = 维护者标记的"历史最强"版本日期（仅元数据，解析不用）；加载/解析结果的 `version` = 所取快照 date；卡牌的 shikigami 由 id 推导注入、cost 默认 1，均不入数据；解析规则见 db/versioning.py。真实数据起点 = 20191212 公测开服（历史平衡性数据源见 card_data_raw.md「平衡性调整」节） | ✅ |
| 环境 | env_date / `CardDatabase.at_date` | 对局/构筑指定的平衡性日期：各 id 取不晚于该日期的最晚版本逐条合并，早于发布日期则该 id 不存在（不可构筑/使用）；联机房间分标准模式（固定最新，不可更改）与自由模式（create 带 env_date；房主在双方未准备时可 `env` 更改），卡组文件按卡组记录 env（v3），热坐与构筑均可选环境；环境输入/显示支持别名（经典/不夜之火/月夜幻响/沧海刀鸣/吉运缘结=20201224/四相琉璃=20210330 等）与 8/6 位日期，解析见 db/envs.py；**派系分界** `FACTION_MIN_DATE=20210330` + `show_faction(date)`（db/envs.py——此前隐藏派系，且 `standard_rules_for(date)` 生成的标准卡组规则不限制派系数量；当天及以后显示派系并限两派，无相不计；外来式神手牌按中立色） | ✅ |
| 派系 | `faction` / `FACTION_COLORS` / `core.yamlio.FACTION_CODE_TO_NAME` | 红莲 red / 紫岩 purple / 青岚 blue / 苍叶 green / 无相 white。YAML 文件中的非 `text`/`description` 值统一使用英文代码，`safe_load` 读取时集中映射为内部中文名；文本内容与注释不转换 | ✅ |
| 描述文本管线 | `text` / `db/rawtext.py` | yaml 各版本快照的 text 逐字 = card_data_raw.md 对应条目引号内原文（db.validate 硬门禁 `check_text_alignment`：按名匹配——[母卡]后缀与（未加入）标注剥离、"A/B"双名按分段配单名、重名按（号段,序号）配对；raw 仅调整说明无引号文本的日期沿用最近更早文本；yaml 版本日期未在 raw 登记 / 匹配不上降级为警告）；描述中的具名内容外层用『』、嵌套内层用「」；README 不出现具体式神/卡牌名（`check_readme_names` 硬门禁，单字名误报面大豁免） | ✅ |
| 同源 | `origin` | 原形/SP 共享 origin，不能同时出战 | ✅ |
| 衍生卡 | `token` | 对局中生成，不可入卡组（序号从 51 开始递增）；**不标稀有度**（原版衍生牌无稀有度，loader 校验 token 卡须缺省 rarity） | ✅ |
| 委托牌 | `subtype = "quest"` | 三目专属子类型（衍生号段 51-66：紧急委托 51-54 / 今日委托 55-61 / 线索 62-66）：专属子类型登记表 `db/schema.py EXCLUSIVE_SUBTYPES`（loader 校验只能出现在所属式神的牌上）；使用数由委托账本 `quest_used` 记账；机制见 rules.md 第三十三章 | ✅ |
| 衍生物 | （kind=summon 的衍生） | 序号从 99 开始递减；必须有从属式神 | ✅ |
| 数据 id | `id` | db 数据与局内对象的数据标识（CardInstance.id / ShikigamiState.id） | ✅ |
| 对象 id | `uid` | 局内对象引用标识（CardInstance.uid；生成物亦发 uid） | ✅ |
| 中立牌 | neutral（`shikigami=None`） | id a999xxxx（首位异画默认 1 + 保留版本包 999 + 4 位递增序号）、无等级、系统/效果生成 | ✅ |
| 使用位置 | `play_from` | play_card 参数，默认 hand，任意区域可扩展 | ✅ |
| 使用方式 | `play_method` / `PlayMethod` / `Game.usage_options` | 多择子选项；仅保留核心方式、参数可变（`param`，如爆能{2}）。扩展字段（不夜之火批次）：爆能英文=burst；`energy_cost`（int=爆能N 额外支付 N 能量 / "all"=爆能X 消耗全部能量、0 能量不可选；方式 `effects` 追加到基础 effects 后，多档独立支付累计）、`keywords`（以该方式使用时临时授予卡牌关键字——森之力爆能档得[瞬发]）。**方式收集合并语义（`_card_methods`，御馔津重构）**：卡牌自带 methods 为底，光环 grant_method 同 id 命中时键级合并（光环只覆盖显式键、text 作后缀追加），无自带同 id 方式时整段授予——逐条登记见「符咒 / 真实子牌」行。**手牌使用方式枚举（裁决(2)）**：`Game.usage_options(pi, card)` 返回该牌当前全部使用方式（常规/各 PlayMethod/协战子选项）+ 各自合法性/原因/鬼火与能量消耗（`_usage_method_error` 与出牌校验同口径、不变异状态）；GUI 手牌"使用方式"列统一渲染（`client/presentation.py hand_cards_info` 同源求值，调度阶段与敌方已展示手牌不渲染）；未来蓄力/赐能/起源等扩展方式在枚举侧追加条目 | ✅ |
| 气绝时可用 | `playable_when_defeated` | 卡牌字段；与是否响应牌无关 | ✅ |
| 仅气绝时可用 | `only_when_defeated` | 卡牌字段：硬门控——式神存活时主动使用报错，响应在 `_settle_response_card` 执行复查时判定不可用（心即归处）；需搭配 `playable_when_defeated` | ✅ |
| 半成品式神 | `wip`（ShikigamiDef） | 仅基础数据/卡牌未齐的式神（当前无）：不进构筑可选池（available_shikigami）与测试卡组（_pick_test_ids） | ✅ |
| 未加入 | `unreleased` | yaml 顶层第四键（可选，默认 false）：卡牌/式神"未加入游戏"——loader 照常加载、任何环境日期解析不到（resolve_at_date 默认排除，哨兵日期 20201224 仅为占位）、不进构筑池与 validate_deck（报"未加入游戏"）、忘忧的旋律牌名池排除。当前对象：00 新手包 2 式神 8 卡 + raw 标记“未加入”的协战主牌/子卡 36 张 | ✅ |
| 实例修饰 | `mods` | CardInstance 级差异（同名卡可不同），目前认识 `cost_delta`/`revealed`（已展示，见「结算与事件」） | ✅ |

## 关键词

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 瞬发 | `fast` | 每（半）回合双方各自第一张瞬发牌不消耗鬼火 | ✅ |
| 响应 | `trigger` | 敌方回合满足条件必发，其余要求照常 | ✅ |
| 疾速 | `swift` | 若有出击次数则改为消耗 1 次出击次数而不消耗鬼火 | 🔧 |
| 突袭 | `strike` | 使一个式神仅在下一次出击且与敌方式神战斗时获得增益 | 🔧 |
| 免疫 | `immune` | 免疫某类伤害/效果：战斗伤害免疫（带作用域的 `battle_immunity`，见本节末说明）、敌方非战斗伤害免疫（grant_immunity kind="effect"+from_side，觉醒·山童）、消耗式免疫（scope="once"，桃红簇簇）、牌手全伤害免疫（kind="all"，舍生）均已实现——全部伤害免疫判定挂点=伤害事件"护甲计算后"批次优先级 3（**只看最终受伤者**，修正定案：转移/改非伤害结算完后判定；屏障/护甲先于免疫参与计算）；通用免疫（免疫效果/指定）🔧 | ✅（伤害类） |
| 倒计时 | `countdown` | 式神级倒计时能力（一名式神至多 1 个，新注册替换旧的；不论基础/觉醒/形态来源）：三要素 `countdown_initial`（初值）/ `countdown_block`（归零效果块，`EffectBlock.countdown` 非 None 的能力块或形态牌 `countdown_effects`）/ `countdown_once`（一次型），另记来源 `countdown_source`（基础=式神 id / 觉醒=觉醒牌 id / 形态=形态牌 id）。注册时机：能力进场（对局开始/升至 1 级/复活）、觉醒替换、形态结附、`set_countdown` 动作；形态离场仅清除形态授予的，气绝清除。归零（rules.md ch12 修订版）：先即时插入结算（此时仍为 0，块内对自身 `countdown_delta` 修正为 -0）→ 记账 `countdown_history` → 循环型重置/一次型移除 | ✅ |
| 直击 | `direct` | 战斗事件"确定目标前1"：若本次战斗无目标，被攻击者改为敌方牌手（无视敌方战斗区式神）；追猎已选定目标时直击被覆盖 | ✅ |
| 迅捷 | `haste` | 一次性：出击的鬼火消耗处不消耗鬼火，随后失去一个一次性迅捷；仍消耗出击次数 | ✅ |
| 屏障 | `barrier` | 一次性：伤害事件"护甲计算前3"将伤害值改为 0 并移除一个实例 | ✅ |
| 不屈 | `unyielding` | 生命>1 且伤害≥当前生命时保留 1 点生命；一次性不屈触发后全部消耗，持续/永久不屈保留可再触发；生命=1 不触发 | ✅ |
| 眩晕 | `stuns` / `is_stunned` | 眩晕条目列表（式神 `ShikigamiState.stuns` / 牌手 `PlayerState.ext["stuns"]`）：普通 `{"kind":"normal","turn":n}`（己方回合结束批次移除非本回合施加者）、持续 `{"kind":"lasting",...}`（不夜之火批次落地——按来源结束时机解除：`until_event` 事件名列表 + `watch` 看护式神座次/watch_id，`engine._release_lasting_stuns`；条目级 `watch_keys={事件名: [payload 键]}` 主体限定（stun 动作参数写入条目；缺省事件沿用全键 attacker/victim/target/shikigami/source）——仅事件 payload 所指角色为来源式神本人时解除，其他式神用牌/来源式神被攻击不解除；`apply_seq`/`apply_uid` 记施加时点的事件序号/卡牌 uid 防自解除——英雄无畏 until=[on_before_card_play, on_before_battle_prep, on_shikigami_defeated]"直到鸦天狗使用牌、攻击或气绝"，气绝走现有清理）；眩晕=列表非空。门控：式神禁出击/主动/响应用牌、牌手全体禁出击；气绝清除（不算"解除"，不发 on_stun_released）。`stun` 动作施加；到期/until 解除发 `on_stun_released`（见「眩晕解除事件」行） | ✅ |
| 运势 | `luck` | 运势判定 = luck check：块级门控 `EffectBlock.luck`（int=成功才结算 / `{"x":X,"on":"fail"}`=失败才结算）+ 步骤级 `luck_roll` 动作（x/judge/then/force_x1_if）；六时机管线与并行同步推进见 rules.md 第二十七章 | ✅ |
| 增强 | `enhance` | 卡面[增强]话术，无统一机制（enhance-design.md 核心决策）：已多通道落地——`CardDef.triggers` 游离触发块（card_in_hand 门控，血怒/灵力）、`conditional_mods` 装配点动态实例修饰（牙牙我们走/汤盆冲撞）、`conditional_keywords` 读取时谓词求值（白刃/意外之喜）、实例修饰随牌转移 | ✅ |
| 鼓舞/压制 | `basic_boost` / `assault_boosts` | 出击加成：`basic_boost` 动作登记于牌手（`PlayerState.assault_boosts`），下一次出击全部消耗——**在“战力”作为后续大版本主题机制实装前，卡面统一描述为“力量”，并持续至整个出击流程结算完毕（含觉醒鸦天狗携带鼓舞出击时的相关结算）**；实现上力量挂攻击后到期强化、护甲获得后保留，战斗牌不消耗。卡牌关键字 `inspire` 为卡面[鼓舞]标记（效果以 basic_boost 结算——桃之夭夭）。**随机关键字槽**：basic_boost 参数 `keyword_random=[...]`——授予时均等随机一个存入玩家级槽 `ext["boost_keyword"]`（至多一个、后授予替换已有；消耗加成的攻击中临时授予攻击者、随加成消耗清除，no_consume 旗标下保留；consume_assault_boosts 同步转移、经 attack_buffs 随本次战斗移除——惊鸿之舞"和一个随机效果"）。压制（负值）🔧 | ✅（鼓舞） |
| 充能 | `charge` | 实体关键字（不夜之火批次）：己方回合开始时该式神能量 +1（上限 10，批次顺序先倒计时后能量；气绝者不充能、刚复活当回合即 +1——维护者定案；先天经 `ShikigamiDef.keywords` 入永久类别——小鹿男/烟烟罗/日和坊/镰鼬）；能量见「核心概念」能量行 | ✅ |
| 追猎 | `hunt` | 有目标的战斗：战斗牌持追猎主动使用时须选择 1 名合法敌方式神为战斗目标（不能选牌手；无合法目标则不能使用）；式神/形态持追猎主动出击可任选合法敌方式神为目标（不选 = 默认无目标战斗）；发起者无远程照常移入战斗区；`launch_attack` 类"使己方式神发起攻击"是无目标战斗，不吃追猎 | ✅ |
| 贯通 | `piercing` | 对式神的非反击伤害超过其当前生命时，溢出部分改对所属牌手造成。是"伤害原因"的属性：式神持有的贯通仅传导至其战斗伤害与基础/觉醒/形态能力（含形态倒计时、延迟"会"）伤害；卡牌效果伤害不继承，除非步骤显式声明 `piercing: true`（实现：`ExecContext.is_ability` + damage/random_damage 动作缺省继承）；与连击交互——连击第一段击杀被攻击者时贯通同样改打对方牌手（无贯通则第二段继续以原角色为目标，气绝拦截/倒计时转化照常；见「连击」） | ✅ |
| 穿刺 | `pierce` | 造成伤害前（伤害事件批次0，即时时机）移除受伤者所有护甲/屏障——与本次伤害是否最终生效（免疫/归零/屏障）无关；适用于任意来源伤害（含非战斗伤害） | ✅ |
| 穿刺（仅护甲变体） | `pierce_armor` | 保留伪关键字变体：与穿刺同点（伤害事件批次0）处理，仅清零受伤者正值护甲、不触屏障/不动破甲；正式碎岩已统一使用 `pierce`，本变体继续由通用机制与合成数据回归覆盖 | ✅ |
| 吸血 | `lifesteal` | 伤害流程"造成/受到伤害后"（延时，优先级 1 锚点）：来源式神持有则生成以其控制者牌手为执行者的恢复生命事件（治疗量 = 该次伤害值，走 `Game.heal` 管线；实现 `Game._queue_lifesteal` 合成 _Pending 入队） | ✅ |
| 投射 | `projectile`（目标池） | 优先敌方战斗区式神，战斗区为空则退回敌方牌手 | ✅ |
| 唯一 | `unique` | | 🔧 |
| 先攻 | `initiative` | 先攻阶段造成伤害、交战阶段不再造成（结构已实现，暂无卡牌持有） | ✅ |
| 必杀 | `lethal` | 不是伤害属性：伤害事件造成伤害后，来源持必杀则令受伤者在该次伤害事件后延时结算气绝（剩余生命 >0 不提前标濒死；与伤害本身导致的气绝并行结算——victims 队列追加"必杀"条目，`check_defeated` 幂等；伤害被免疫未造成则不触发） | ✅ |
| 帷幕 | `veil` | 不能成为敌方出击/用牌的合法目标：choose/出击目标过滤（`pool_refs(targeted=True)`）；已确定目标在效果结算时持帷幕则取消目标相关效果（`targets.resolve` 再校验，仅卡牌效果、能力不受）；有目标的出击发起前目标获帷幕则不发起战斗、有目标的非出击战斗则改为无目标战斗（`_battle_flow` 发起前再校验）；全体/随机效果不取对象不受影响 | ✅ |
| 远程 | `remote` | 不进入战斗区、不受先攻及交战阶段的反击伤害 | ✅ |
| 连击 | `combo` | 先攻阶段与交战阶段各造成一次战斗伤害，两段均执行；第一段击杀被攻击者时：攻击者有[贯通]→被攻击者改打对方牌手（第二段照常），无[贯通]→第二段继续以原角色为目标，气绝伤害拦截与气绝倒计时转化照常，不再提前终止战斗；被攻击者在重选求值点已复活→第二段打回原目标 | ✅ |
| 暴击 | `critical` | | 🔧 |
| 激怒 | `enraged` | 状态关键字：己方存在当前可常规出击的激怒式神时，只有激怒式神可常规出击；战斗牌与效果发起的攻击不受此限制。式神每次攻击后清除自身全部激怒实例，气绝时也清除全部实例 | ✅ |
| 弹回 | `rebound` | **卡牌级**关键字：使用后（效果/战斗结算完毕、牌在墓地时）移回手牌而非留墓（`_rebound_check`，主动与响应两路径同检；蛇行击）；**回手后该实例失去[弹回]**（全卡盘点(7)：回手前置位 `card.mods["rebound_lost"]`，mods 跨区保留故灵咒/已展示状态不丢，再次打出后正常入墓）；回手后可再次打出，持久修饰快照按实例去重不重复合并 | ✅ |
| 庇佑 | `blessing` | 一次性：抵消一次敌方来源的法术伤害（kind=spell——法术牌效果伤害；≠ 非战斗伤害——式神能力伤害不抵消，答复(7)），抵消后失去；判定在伤害流程护甲计算后、扣减生命前、不屈之前——被护甲完全吸收/屏障归零的伤害不消耗（森佑灵矢羁绊；灵咒抵消半侧随灵咒机制引入） | ✅ |
| 伤害转化（伪关键字） | `damage_to_fragile` | 卡面不出现的关键字通道（清姬先天，永久类别入列死亡不清）：来源式神持标记且受伤者当前无破甲时，其伤害在事件生成点全额转化为等量破甲（不再视为伤害；受伤者已有破甲正常造伤；与毒蚀转化同位置，converted 防循环） | ✅ |
| 额外鬼火（伪关键字） | `extra_orb_cost` | 引擎级伪关键字（跳跳妹妹先天，`ShikigamiDef.keywords` → perm_keywords）：该式神出击/使用其战斗牌需额外消耗 1 点鬼火（出击共 2 火）；[迅捷]出击、[瞬发]/[不消耗鬼火]用牌时全免（定案(11)） | ✅ |
| 不能攻击 | `no_attack`（ShikigamiDef 字段） | 仅召唤物/衍生物类：不能发动攻击（冰墙）——出击校验拦截、效果发起的攻击（launch_attack）为空操作 | ✅ |
| （引擎级） | `keep_attack_buffs` | 攻击后到期强化不因攻击移除（残心；卡面不出现此关键字） | ✅ |
| 能力伪关键字 | `power_if_field` / `power_per_field` / `power_if_shield` / `power_equal_shield` / `power_eq_health` / `heal_defeated_countdown` / `damage_defeated_countdown`（schema `ABILITY_PSEUDO_KEYWORDS`） | 属"式神能力"而非卡牌/实体关键字：写在式神基础能力 keywords 或觉醒牌 keywords 中，觉醒时引擎把基础式神的伪关键字移除、改为授予觉醒牌（perm 类别）——power_if_field 有幻境 +1 力量（泷夜叉姬）/ power_per_field 每幻境 +1 力量（觉醒·泷夜叉姬）/ power_if_shield 有护甲 +1 力量（久次良）/ power_equal_shield 力量=护甲（觉醒·久次良）/ power_eq_health 力量=当前生命（觉醒·人面树，基础力量覆写口径同 power_equal_shield；在其他 stat_aura 求值后读取光环结算后的生命并最终覆写力量，不再保留其他力量光环；一次性力量增减益如萤草闪烁/封魔符不影响，power_zero 时该替换同样失效但其他光环仍保留，定案(1)）/ heal_defeated_countdown 可对**己方**气绝式神恢复生命、改为气绝倒计时 -1（樱花妖基础/觉醒共用）/ damage_defeated_countdown 可对**敌方**气绝式神造成伤害、改为气绝倒计时 +1（觉醒·樱花妖）；两通道均按**结算时能力在场**判定（来源气绝/离场即不转化——维护者答复(3)）；身材类读取时求值（stat_aura 通道，实时光环动态跟随——定案(1)）、grant_keyword scope=turn 可临时授予（白骨之盾）；原 `field_stack`/`field_ability_stack` 作废删除（辉夜姬叠加改 field_merge 动作通道，定案(6)） | ✅ |
| 效果授予伪关键字 | `combat_base_health` / `assault_any_target` / `friendly_combat_heal`（schema KEYWORDS） | 引擎级伪关键字（卡面不出现），由卡牌效果授予或形态牌 keywords 携带：combat_base_health 以自身当前生命（而非力量）造成战斗伤害——攻击与反击同口径（神木庇佑）；assault_any_target 出击必须选择攻击者以外任一角色为目标（含己方式神/牌手，无默认战斗区选项，_cmd_assault 分支；飘零之舞）；friendly_combat_heal 攻击己方角色改为使其恢复等量于伤害的生命、且无反击（飘零之舞） | ✅ |
| 幻境实体关键字 | `field_keywords`（CardDef 字段） | 幻境牌声明进场实体持有关键字（不经 `keywords`，loader 不校验 KEYWORDS 子集；召唤时拷贝到 FieldState，离场失效）：health_floor_one 己方生命不降到 1 以下（铃鹿山的秘宝）/ deck_top_play 牌库顶视同手牌、等级 1 不耗火、以此法使用受 2 伤（彼岸归航——出牌管线 play_from=deck 通道）/ piercing 幻境能力伤害贯通（星轨——`_ability_piercing` 并入 ctx.field.keywords）/ veil 幻境[帷幕]（方圆之备 field_op grant_keyword veil——已实现，定案(11)：不能成为**敌方**效果的目标，field_op 取对象类 pick=first/max_intensity 在 side="enemy" 时排除；无目标效果与己方效果不受影响） | ✅ |

**关键字持久性三类**（每类均为可重复多重集，存于 `ShikigamiState`）：

| 类别 | 字段 | 语义 |
|---|---|---|
| 一次性 | `one_shot_keywords` | 触发后移除（迅捷/不屈/屏障/庇佑为天然一次性）；气绝时清除 |
| 持续性 | `keywords` | 触发后不移除（远程/贯通/连击/穿刺/先攻/连击等）；气绝时清除 |
| 永久 | `perm_keywords` | 气绝时不清除 = 复活后自动重新获得；永久是授予方式而非关键字属性 |

此外**战斗伤害免疫**不是关键字：带作用域的修饰（`ShikigamiState.immunities` 条目 + `battle_immunity` / `grant_immunity` 动作），只免疫 kind=combat 的伤害（反击已并入 combat——三类化合并，同受免疫），作用域由授予效果指定（仅本战斗 / 含嵌套战斗 / 本回合）。

## 预留机制（译名确认，规则 Phase 5+）

融合 `fusion`、昂扬 `exaltation`、坚毅 `tenacity`、占卜 `divine`、赐能 `blessing`、烹饪 `cook`、战技 `tactical`、蓄力 `charging`、起源 `origin`、戏法 `trick`、专注 `focus`、入夜 `nightfall`、剧毒 `poisonous`（剧毒伤害 poison damage / 中毒 poisoned）、连引 `link`、连锁 `chain`、替身 `substitute`、化身 `incarnate`（混沌化身 `chaos_incarnate`）、启悟 `enlightenment`、坚守 `stand_boost`、加护 `shelter`、蚀印 `etch`、羁绊 `bond`、堆叠 `stack`、商店赏金 `bounty`。（充能/爆能已于不夜之火批次落地——充能=`charge` 关键字、爆能=`PlayMethod.energy_cost`，见「核心概念」「结算与事件」；幻境/幻境耐久已于月夜幻响批次落地——card_type=field、耐久=`intensity`，见 rules.md 第三十一章与「核心概念」；灵咒 `invocation`（结附 `attach`）已于沧海刀鸣批次随实卡落地（式神级/牌库卡牌级，定义入库各包 invocations.yaml），见 rules.md 第三十二章与「结算与事件」；蓄力英文名 `charging` 为维护者定案预留，与充能 charge 区分。）

## 结算与事件

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 效果块 | `EffectBlock` | when/mode/timing/condition/steps/priority（伤害分层优先级：默认 1；约定 1=改非伤害/2=转移/3=伤害注入——伤害归零时后续 priority≥2 的待触发块跳过，见 rules.md 伤害管线） | ✅ |
| 动作 | `op` / Action | `core/actions.py` 注册表原语 | ✅ |
| 事件 | `event` | `core/events.py` ∪ `db/events.yaml` | ✅ |
| 即时时机 | （EVENT_TIMING=insert 的事件类别） | 有临时队列：同时机能力全部触发后依次执行（如"攻击时"） | ✅ |
| 延时时机 | （EVENT_TIMING=queue 的事件类别） | 无队列：触发的能力加入当前效果队列，其结算完后执行（如"造成伤害后"） | ✅ |
| 时机类别 | `EVENT_TIMING` | 各事件的默认时机（core/events.py）；EffectBlock.timing 可单卡覆盖 | ✅ |
| 插入结算 | `insert`（timing） | 立即插入当前结算 | ✅ |
| 队列结算 | `queue`（timing） | 入队延迟结算 | ✅ |
| 可中断 | `interleaved`（mode） | 步骤间允许其它效果结算 | ✅ |
| 不可中断 | `atomic`（mode） | 步骤连发 | ✅ |
| 统一触发队列 | `Game.triggers` / `TriggerRegistry` / `TriggerEntry` / `Game._collect` | 引擎内部按双方分侧保存能力、响应与卡牌触发器的登记队列；登记/注销随进场、离场、区域与动态资格变化。事件按当前回合方→敌方→各侧登记顺序生成 `_Pending` 快照；普通能力执行时不统一复查条件或持有者状态，响应在使用流程复查。注册表不进入公开 `GameState`，与 `Game.queue` 延时执行队列、即时时机临时执行队列相互独立 | ✅ |
| 结算次序总表 | （rules.md 第一章小节） | 一个能力"何时执行"的六旋钮判定链：事件默认类别 → 单卡 timing 覆盖 → priority 分层 → 统一登记顺序 → horizon 单元绑定 → 排水模式；通用次序规则的唯一出处，其余章节只写事件语义。timing 覆盖 / 非伤害管线 priority / horizon 为**特例机制**（受限使用，新卡先用先讨论并登记总表节；现状清单见该节） | ✅ |
| 延时单元绑定 | `_Pending.horizon` / `Game._drain_horizon` / `Game._horizon_stack` | 延时待结算项 emit 时记下当前结算单元 id，只在所属单元完成后冲刷、中途排水跳过；现用于觉醒·山风复制（on_countdown_reduced）、灵咒"抽到触发"挂起、抽牌事件移动挂起（draw_move）三处 | ✅ |
| 结算明细可见性 | `Game._log/_settle(owner=)` / `log_vis`/`settle_vis` / timeline `"o"` 键 / `Game._display_suppressed` | ① 持有式神不在场的卡牌触发器结算期间不产出日志/明细行（豁免 trigger_when_defeated/trigger_when_not_in_play、player_aura、幻境）；② owner 打标行仅所属方可见，联机增量广播/resync/负载内嵌全量均按 viewer 过滤；GUI 热坐全见，GUI 热坐按当前查看方过滤并隐藏对手调度张数（口径见 rules.md 二十五章"结算明细显示"） | ✅ |
| 视觉事件 | timeline `{"k": "v", "v": ...}` | 仅供 GUI 的公开呈现条目，不是 `emit()` 规则事件、不触发能力；完整清单见 rules.md「视觉事件与呈现快照」。`luck_dice/luck_result` 分拆每次骰面与最终结果，`hand` 表达非爆牌入手，`countdown/countdown_proc/revive` 表达倒计时变化/归零执行/复活，`immune` 继承伤害事件的并行组 `g`，`faction` 表达派系变更后的图标动画，`turn_start` 是热坐交接边界而非 `on_turn_start` 别名 | ✅ |
| 呈现快照 | timeline 视觉事件 `r` / `Game._stat_event` | 事件生成时的力量、生命、护甲、气绝、普通/复活倒计时等显示数值；GUI 到对应事件开始时才应用，避免后续实时状态提前泄露到动画。同效果同目标的相邻 `stat` 只保留最终快照，不同目标以 `g` 并行但不合并 | ✅ |
| 目标 | `target` / `Ref` | Ref(player, shikigami?) | ✅ |
| 随机生成 | `generate`（动作） | 从 db 按谓词（所属式神/主类型）随机生成卡牌置入区域（发 uid、可重复、池内不含衍生卡；杀念/觉醒·一目连） | ✅ |
| 直接消灭 | `destroy` / `destroy_form`（动作） | 非伤害消灭：生命归零走气绝流程 / 消灭当前结附的形态（直接消灭免疫为扩展锚点） | ✅ |
| 调度 | `mulligan` | 游戏开始阶段：返回 1 张起始手牌再随机抽 1，双方各 3 次 | ✅ |
| 半回合 | `turn` | GameState.turn，双方交替 +1 | ✅ |
| 延迟能力 | `delayed` / `delay_grant`（动作） | 绑定式神的一次性延迟能力（会）：条目 {block, chosen, uses, secret, scope, origin, watch}，事件匹配时先触发后执行、收集即消耗；`bind` 参数选持有者——bind=chosen 绑卡牌选择目标（麓鸣·轰）、bind=player 牌手级（魔音扰心）、bind=target 绑本步解析目标 targets[0]（初会之舞授予出击式神，全卡盘点）；气绝清除（变形离场保留）；scope="turn" 时己方回合开始清除（魔音扰心类）、scope="play" 时该次出牌结算结束清除（黑羽之刃类"本次使用期间"）、scope="battle" 时登记来源（watch）下一次作为攻击者的战斗结束即过期清除（麓鸣·轰"本次攻击后"，裁决(10)）；unique=True（魔音扰心[唯一]，全卡盘点(19)）：登记前移除持有者同 when 且同来源卡 id（origin）的旧条目——替换不叠加；secret=True 时选择目标对敌方保密（联机脱敏抹除对手视角的 chosen）。伤害口径（裁决(1)）：延时能力伤害同其他能力伤害——kind=effect（其他伤害——非 spell、不触发庇佑）、贯通经 `_ability_piercing` 继承来源式神、吸血读来源式神关键字；[暴击]限战斗伤害天然不适用（猩红之月型法术吸血光环亦不享用） | ✅ |
| 伤害上限 | `cap_damage`（动作） | 改写伤害事件中可变伤害对象的数值：to="shield" 时至多为受伤式神当前护甲（森罗之阵②，挂 on_pre_shield_1）；**to=<整数> 时面板值封顶该定值（雪融之时"每次至多只会受到3点伤害"——挂"扣减生命前"批次：护甲先吸收、余量再封顶，全卡盘点(13)）**；to="zero_pre_shield"=受伤式神当前有护甲则置位事件标记 pre_shield_zero（不改写数值），引擎在"护甲计算前1"锚点消费归零（森罗之阵①两段式，裁决(4)——贯通修正的额外护甲计算/提前扣减生命前均在该锚点之前，两段式使其不豁免）；须挂 on_damage_start 等含 damage payload 的时点批次 | ✅ |
| 战斗区锁定 | `combat_lock`（tags） | 尘缚之阵：携带者（兵俑）在战斗区且敌方战斗区有式神时，会使敌方战斗区式神被替换的效果无效且不能进行（不看发起者）——召唤召唤物无效、准备区式神不能发起无远程的战斗（出击/战斗牌）、响应战斗牌插入移入不可用、enter_combat / force_enter_combat 效果无效；退回准备区不受限；效果发起的战斗暂无来源 | ✅ |
| 免疫直接消灭 | `destroy_immune`（tags） | 结附带此标记形态的式神在战斗区时，`destroy` 动作对其无效（日志记"免疫了本次消灭"）；伤害消灭/形态消灭不受影响。（现无实卡携带——原携带者尘缚之阵 2026-08 起按开服 raw 移除；引擎机制与合成数据测试保留） | ✅ |
| 退回准备区 | `retreat`（动作） | 目标式神移回准备区（与 `enter_combat` 对称；仅战斗区式神有效，召唤物退回即离场） | ✅ |
| 强制进场 | `force_enter_combat`（动作） | 强制目标进入其战斗区（鬼之手"将敌方准备区式神移入战斗区"——裁决(6) 改为卡牌 choose enemy_bench 选取目标：有合法目标必选、空池可空发，不再随机）；移动语义同 enter_combat，尘缚锁定下（移入会替换被锁战斗区式神）静默无效；`random_pick`=候选中随机取 1 名（随机不取对象、不吃帷幕）；`if_combat_empty`=目标所属玩家战斗区非空则整体跳过（鬼之手空发） | ✅ |
| 牌手永久能力展示 | `PlayerState.ability_displays` / `Game._register_ability_display` | 纯展示注册表 {key, origin, source_name, text, stackable, count, seq}，不参与规则结算；game 级牌手监听/卡牌光环与指定永久规则在实际登记成功时写入。队列按“幻境→能力首次进场顺序”排列，合计计入省略号；可叠加来源聚合 count 且仅绘数值，不可叠加不绘耐久组件。四领主 friendly_faction、form/turn/ability 绑定、一次性延迟及纯账本不入列 | ✅ |
| 牌手级持久监听 | `player_aura`（动作）/ `PlayerState.auras` | "本局游戏"类能力附着于牌手（豪焰）：事件触发即结算块，不限次数、跨气绝保留；`scope="game"`（默认）本局有效 / `scope="turn"` 仅本回合（己方回合开始清除，鼓舞类），二者结算均无来源；仅 `scope="form"` 注入保存 Ref 供 `self`；`once_key` 防重复登记、缺省可叠加；登记到所属方统一 `TriggerRegistry`，与其它来源共用当前方→敌方→登记顺序 | ✅ |
| 灵咒 | `invocation` / `InvocationDef` | 结附于式神或卡牌上的具名效果实体（rules.md 第三十二章；04 沧海刀鸣批次落地实卡：迟钝/鸮之守护/八尺琼曲玉；06 四相琉璃前四新增九命）：**定义已 yaml 化**——来源式神目录 `invocations.yaml`（loader 特判收集，versions 快照同卡牌管线按日期解析，顶层无 id，name 全局唯一）；测试亦可直接注入（version=0 恒可用）。字段 name/unique/power/health（效果类身材增减益=**类光环层**：结附时刻快照入条目、eff_power/max_health 读取时实时合计，不借 temp 通道——reset_stats 清除后立即继续生效（评审④定案）、移除即失效无双重扣减）/abilities（能力类触发块，结附时登记到统一 `TriggerRegistry` 并另记 ability_seq；含倒计时块时注册持有者唯一倒计时（回合开始批次归灵咒车道、晚于非灵咒扣减——定案(6)），`once` 块归零时**先移除灵咒再结算归零块**（定案(1) 移除眩晕早于攻击）并移除全部同名条目（定案(9)）——迟钝）/keywords（结附期间授予持有者，移除按实例撤销；"stun" 特判为眩晕条目 kind="invocation"、不过期）/draw_trigger（结附卡牌的"抽到触发"块）/retain_on_defeat（气绝保留）/removal_protection="owner_cards"（仅持有者自身所属卡牌的效果可移除）/text；运行时条目 `ShikigamiState.invocations` / `CardInstance.invocations`（{"name","player"=来源所属牌手,"source","uid"=条目身份,"power","health","bonus"=数值增强层,"mod_power"/"mod_health"=inv_mod 修饰层,"ability_seq","keywords","cd_block"}） | ✅ |
| 结附（灵咒） | `attach_invocation`（动作）/ `Game.attach_invocation` | name 指定灵咒；targets=式神结附 / uid=卡牌结附（targets 忽略）；`grant_keywords` 对结附条目追加关键字（无尽剑狱"结附期间持续[眩晕]"）；流程：结附（快照/序号/keywords）→唯一性移除（bonus 继承）→倒计时注册→inv_mod 重算→`on_invocation_attached`（延时；先撤旧条目再注册，避免唯一性清理误删新倒计时）；气绝/离场经 `_detach_invocations` 移除（增强随之重置），retain_on_defeat 条目在气绝时保留。removal_protection="owner_cards" 同时约束效果移除与 `inv_count_mod` 负减量，只有持有者自身所属卡牌的效果可以移除 | ✅ |
| [唯一] / [式神唯一] | `unique` / `shikigami_unique`（InvocationDef.unique） | 灵咒唯一性（结附之后移除，新结附自身保留；同源=来源所属牌手相同）：unique=一方全场（式神+手牌/牌库中的卡牌）同源同名移除；shikigami_unique=仅该式神上同源同名移除（卡牌结附不生效）；none=不唯一。**分侧定案（2026-08 裁决）：两级均相对一方牌手，双方同名可共存（含同一式神）**；同源同名再结附时新条目**继承**旧条目 bonus（取较大者）；持有方 ext["inv_override"][名]["unique"] 可覆写级别（祈愿之翼） | ✅ |
| 抽到触发 | `draw_trigger`（InvocationDef）/ `_proc_invocations_on_move` | 结附卡牌的灵咒在抽牌动作入手（reason="draw"，deck→hand）时入队延时结算（控制者=来源所属牌手）并移除；非抽牌入手静默移除；爆牌先触发再转墓地；调度换出直接移除不生效；多张抽牌顺序 = **牌库顶向下**（先抽的牌先入手、hand_seq 更小——当前张移动与抽到触发结算完后才尾递归下一张） | ✅ |
| 抽牌前 | `on_before_draw`（事件） | 即时时机，每层抽牌事件一次，payload {player, count=当前层 X, reason}——"抽牌前"锚点（全卡盘点(13)：早期文档称"获得卡牌前"，统一改为"抽牌前"）；抽牌为尾递归结构（当前张移动事件与抽到触发结算完后才递归下一张，rules.md 第十九章）；"抽牌前"触发的终止（明心 `draw_cancel_once` 一次性旗标/觉醒·书翁牌手级 `deck_out_burn`/空库判负）在此挂点判定（`_draw_terminate`，绑定步骤之前，终止则整次 on_draw 不再发） | ✅ |
| 牌移动后 | `on_card_move` / `on_card_moved`（事件） | move_card 双锚点：即时 / 延时（灵咒挂点）；payload {player, uid, card, from_zone, to_zone, reason}——reason：draw/generate/search/pick/hand_cap/effect/None（rules.md 第十八章二节）；effect 用于需要牌移动日志的效果入墓 | ✅ |
| 牌移动日志 | `Game._log_card_move` / `move_card(public, shuffle)` | 抽牌、生成等确定移动及效果入墓按双方信息口径记录；常规使用法术/战斗牌及形态、幻境离场等生命周期入墓不重复记录。目标区域所属方见卡名，另一方仅公开实例见卡名，否则仅见匿名数量与目标区域；`shuffle` 仅分流“置入/洗入牌库”文案，实际洗牌仍由调用方执行 | ✅ |
| 灵咒结附后 | `on_invocation_attached`（事件） | 延时时机；payload {player=来源所属牌手, target: Ref\|None, **uid=灵咒条目 uid**（2026-08 语义变化：原为卡牌 uid/None）, invocation, source} | ✅ |
| 灵咒数值增强 | `bonus`（灵咒条目键）/ `inv_bonus_on_kill`（动作） | "效果+1"挂灵咒实体条目：灵咒层数值=快照+bonus+mod；同源同名再结附继承（取较大）、气绝/离场移除重置。inv_bonus_on_kill 登记牌手级击杀加成规则（ext["inv_bonus_on_kill"] 条目 {"inv","add"} 可叠加、CLEAR_NEVER——觉醒·大岳丸）：check_defeated 击杀账本段触发，击杀者身上该灵咒 bonus += add 并重算修饰层 | ✅ |
| 灵咒持有方修饰 | `inv_mod`（动作）/ ext["inv_mod"] / `_refresh_invocation_mods` | 牌手级灵咒数值修饰表：条目 {"name","shikigami"?=持有者限定,"add","mult"}，对持有方全部同名灵咒条目（不限结附来源敌我）eff=(快照+bonus)×mult+add；scope="ability" 条目随来源式神能力离场清除（`_clear_ability_card_auras`）、进场经 on_ability_enter 块重新登记（大岳丸基础/觉醒"结附于大岳丸时效果+1"） | ✅ |
| 灵咒结附覆写 | ext["inv_override"] | 持有方牌手覆写表 {灵咒名: {"unique"=级别覆写, "attach_all_friendly"=改己方全体在场式神结附}}，attach_invocation/唯一性判定读取（祈愿之翼"失去[唯一]但效果不能叠加+改为全体结附"；递归不再读覆写防循环） | ✅ |
| 伤害减免 | `reduce_damage`（动作） | 在伤害时点批次改写事件中可变伤害对象的数值 -amount（只减、下限 0——boost_damage 镜像；鸮之守护"受到伤害时减少1点"挂 on_before_health + {victim_shikigami: self}，护甲/破甲与暴击先结算） | ✅ |
| 伤害倍率 | `scale_damage`（动作）/ `on_pre_shield_0` / `on_before_health_3` | scale_damage{multiplier=1, divisor=1, rounding=ceil} 将事件伤害乘除缩放，默认除法向上取整；on_pre_shield_0 为护甲计算前 0（早于毒蚀/on_pre_shield_1），on_before_health_3 为暴击与基础减伤后的最终修正；普通与贯通提前结算共用此次序 | ✅ |
| 伤害事件终止 | `cancel_damage`（动作） | 伤害时点批次将事件中可变伤害对象归零并终止（全卡盘点(17) 同生共死重做——挂 on_after_shield 优先级 2：改非伤害 1 归零后本块被跳过、免疫判定概念优先级 3 免疫中仍触发；触发后无一次性免疫残留） | ✅ |
| 改为结附 | `replace_action:<灵咒名>`（能力伪关键字） | 携带者出击或使用战斗牌时改为结附指定灵咒（跳跳哥哥）：动作分派处短路（不进战斗流程），鬼火/瞬发/出击次数照常消耗；带冒号参数按前缀归入能力伪关键字换绑集合（`engine._replace_action_invocation`） | ✅ |
| 棺材 | `to_coffin` / `coffin_revive`（动作）/ `coffin_origin` / ext["coffin_on_defeat"] | 棺材占位实体（kind=transform，与变形框架隔离；coffin_origin=原式神"气绝结算完成后"快照=正常复活 baseline——占位+普通复活非还原）：进入通道=to_coffin op（目标须已气绝非召唤物；keep_combat 时按 ext["defeated_in_combat"] 记账进战斗区）与气绝旗标（ext["coffin_on_defeat"] 不弃/形态 tags `coffin_on_defeat:<id>` 罡身阵——旗标路径的替换在"气绝后"延时时机生成，裁决(9)）；持有 `no_revive` 的不能复活式神不能变为棺材；倒计时归零 coffin_revive 移除棺材走 `_revive`、跳跳家族（def 扩展字段 coffin_assault）立刻攻击且本次战斗[不屈]；20210330 起 `coffin_assault_immunity=True` 改为本次战斗免疫战斗伤害（next_battle_immunities 挂账）；**棺材被击杀（定案(8)）：还原原式神保持气绝、会有气绝事件且计入击杀账本**（含委托 enemy_defeat；入棺路径 to_coffin 维持原口径——其气绝事件/账本已按原式神结算过一次）；棺材被击破的气绝事件携带 `from_coffin=True` 判别字段（棺葬以 `from_coffin_not` 门控不再触发变棺） | ✅ |
| 攻击账本 | ext["last_attacker"] / context 目标 key `last_attacker` | 控制者本回合最后一个攻击（主动出击/战斗牌——_resolve_combat origin="assault"/"card" 单点记账，用牌与效果发起的攻击不记）的己方式神座次（CLEAR_OWN_TURN_START；攻击后才气绝账本仍保留，读取处 in_play 门控；薰基础能力/棺击账本读取） | ✅ |
| 灵咒禁伤 | ext["no_damage_vs_inv"] | 结附**己方牌手**的一回合效果（干扰投掷，定案(7)）：牌手 ext append 列表，条目 {"value": 灵咒名, "ref": [pi, 座次]} 限定被施 debuff 的式神——该式神气绝/复活不丢失，其对结附指定灵咒（不限来源）的式神造成的伤害无效（伤害管线早期终止、一切伤害类型；bump_ext host=controller+append+with_ref 写入，CLEAR_ANY_TURN_START） | ✅ |
| 灵咒光环 | stat_aura `kind="friendly_invocation"` / ext["inv_aura_kw"] | 己方在场且结附指定灵咒（name 参数，不限来源）的式神 +power/+health（鸮之利爪）；`holder="self"` 收窄为光环持有者本人（大快朵颐）；keywords 参数部分经 `_reconcile_invocation_aura_keywords` 读取时求值持续授予（多退少补，inv_aura_kw 按 {keyword, cls, index} 记录实际实例，与派系/回合来源共用 `_remove_keyword_at` 和序号核销；continuous 类授予不随迅捷/不屈消耗，灵咒移除即撤销） | ✅ |
| 灵咒条件键 | `invocation_on_field` / `holder_has_invocation` / `victim_has_invocation` / `attacker_has_invocation`（`_has_invocation` 后缀）/ `shikigami_countdown_free`（条件运算符） | invocation_on_field=场上有己方式神结附该灵咒（麓鸣·袭[增强]，conditional_keywords 同名算子=其条件[瞬发]）；holder_has_invocation=能力持有者结附（棺击"持有'迟钝'期间"门控）；_has_invocation 通用后缀=事件中该前缀 Ref 所指式神结附（干扰投掷响应 victim_ 实例；attacker_has_invocation=攻击者本人结附——鸮鸣"己方具'鸮之守护'的式神发起攻击"、琼玉镇海牌手级监听）；shikigami_countdown_free=控制者式神（按 id）无[倒计时]（觉醒·跳跳哥哥 play_condition，未出战/气绝视为可用） | ✅ |
| 灵咒目标过滤 | `has_invocation`（TargetSpec 扩展键） | 结附指定灵咒的式神（牌手目标被滤除）；值=灵咒名或 {"name","same_source": true}（同源限定=结附来源所属牌手为控制者——决意"你结附'鸮之守护'的式神"） | ✅ |
| 符咒 / 真实子牌 | `subtype: talisman` / `options` / `options_when` / `PlayMethod.required` / `origin_id` | 三张符咒构筑主牌均为引导牌：`options` 指向法术/箭衍生牌，爆能实际可支付时展开多择，否则自动选法术；响应/自动使用也默认法术。主牌进 `exiled`，子牌走完整使用事件。箭牌以 `required=True` 的爆能方式强制支付并承接觉醒免疫；破魔箭 @20201015 +3/+1→+1/+1。子牌 `origin_id` 记录主牌类型。`options_when` 条件键由 loader 白名单校验。普通爆能仍走主牌自身 PlayMethod，不进入本子牌通道 | ✅ |
| 符咒账本 | ext["talisman_ledger"] / `cast_ledger`（动作） | 牌手级 CLEAR_NEVER：按 `origin_id or cdef.id` 记录三种符咒**首次使用顺序**，去重、至多三种；箭牌也归并到对应主牌。cast_ledger 按账本顺序自动生成并使用对应**法术衍生牌**（奉祝之愿出击对被攻击式神），不按等级排序、不重复记账；保留目标无形态也照常使用驱魔符及继承目标帷幕裁决 | ✅ |
| 爆能消耗折扣 | `burst_discount`（幻境实体关键字） | 你的所有[爆能]消耗 -1/个（狐狩界；可叠加——裁决(11)，能量消耗读取处按在场幻境数求和）；符咒多择开启、预览和支付同源 | ✅ |
| 暴击 | `critical`（关键字）/ ext["crit_pierce_mark"] / `_DamageEvent.crit_pierce` / ext["defeat_on_damage"] | [暴击]：携带暴击属性的伤害事件 ×2，固有/其他来源暴击的伤害类型不限、反击同享；多来源不叠加，贯通按翻倍后口径分配。crit_pierce_mark（破魔符/破魔箭，式神宿主半回合，再贴幂等）：仅**来源式神的非反击战斗攻击伤害**命中带标记者时获得[暴击][贯通]；效果伤害与反击不因该标记获得。defeat_on_damage（驱魔符，式神宿主半回合）：本回合"受到伤害时使其气绝"（伤害管线扣减生命后入气绝队列，同必杀通道） | ✅ |
| 蛊蚀 / 结附增幅 / 存量增减 | `invocations.yaml` 蛊蚀 / `inv_attach_bonus` / `inv_count_mod`（动作）/ ext["inv_attach_bonus"] | 蛊蚀=unique=none 可叠加灵咒（power/health -1/-1，一次性赋予的持续性光环减益、来源可为双方——裁决(12)）；**致死检查** `_invocation_lethality`：结附/存量增减改变生命上限后立即检查，上限（含 inv_mod 修饰层）≤0 即气绝（上限降低先钳当前生命、不发事件）。inv_attach_bonus 登记牌手级结附增幅规则表（条目 {"name","add"} 可叠加、CLEAR_NEVER——觉醒·巫蛊师）：attach_invocation 按来源牌手读取叠加，仅'结附'动作触发（裁决(13)）。inv_count_mod=灵咒存量增减（增殖）：按条目追加/移除，不发结附事件、不吃增幅、不做唯一性移除（限 unique=none），变化后重算修饰层并致死检查 | ✅ |
| 气绝灵咒快照 / 魔蛊毒爆转移 / 伤害改结附 | `victim_invocations`（on_shikigami_defeated payload）/ `victim_invocation`（条件键）/ `victim_invocation_count`（动态数值键）/ `inv_transfer_on_defeat` / `redirect_to_invocation`（动作）/ ext["inv_transfer_on_defeat"] | victim_invocations=气绝移除前灵咒名快照（按条目重复——灵咒随气绝先移除，活体读不到）：条件键 victim_invocation 存在性（无尽蛊）、动态数值 {"victim_invocation_count": 名, "per": n} 计数（食魂蛊"其上每有一个'蛊蚀'"）。inv_transfer_on_defeat 登记牌手级半回合转移（{"victim","inv"}，CLEAR_ANY_TURN_START——魔蛊毒爆，裁决13/14）：视作赋予登记目标敌方式神的一次性能力——其本回合气绝时由该敌方式神侧触发（来源牌手=气绝者所属方，不吃登记方 inv_attach_bonus 增幅、严格等量），将其上等量（移除前快照计数、不论来源敌我）灵咒一次性结附于随机另一名在场敌方式神（非选择目标、帷幕可结附、一次性消耗）。redirect_to_invocation（缚蝶蛊狱挂 on_after_shield）：伤害改为结附等量灵咒并终止伤害事件（裁决(15)，双方式神受影响） | ✅ |
| 力量等值过滤 | `power_eq`（TargetSpec 扩展键） | 力量恰等于 n（缚蝶蛊狱"消灭所有力量为0的式神"；牌手目标被滤除） | ✅ |
| 牌库灵咒（梦魇） | `attach_deck_invocation` / `redirect_deck_invocation`（动作）/ `on_invocation_drawn`（事件）/ ext["drew_invocation_turn"] / `enemy_drew_invocation`（条件键+conditional_keywords 算子）/ `{"deck_invocation_count": {"name","side"}}`（动态数值键）/ stat_aura `kind="enemy_deck_invocation"` | 灵咒结附于牌库中的牌（食梦貘'梦魇'，unique=none 多张共存、不重复标记同一张）：抽到触发（draw_trigger）结算时记惊梦账本（牌手宿主、任一回合开始清除）并发 on_invocation_drawn（延时，{player=抽牌者, card, invocation, source_player}——梦中低语/永眠之梦监听挂点）；非入手离库静默移除（move_card 通道）、回库保留。enemy_drew_invocation=对方本回合抽到过结附该灵咒的牌（惊梦[瞬发]）。deck_invocation_count=指定侧牌库标记牌计数（安魂回血，配 base/per）；enemy_deck_invocation 光环=敌方牌库每有一张标记牌持有者 +1/+1（支配者，读取时求值）；redirect_deck_invocation（支配者挂 on_after_shield priority 1）=受伤归零终止、随机移除敌方牌库 min(伤害,cap=3) 张标记牌入墓地（伤害>3 按 3、不足全移除、光环降身材致死检查），无标记牌空操作 | ✅ |
| 鬼斩 / 灵咒触发宣告 | `on_invocation_trigger`（事件，insert）/ `announce_invocation` / `choose_invocation` / `detach_invocation`（动作）/ `holder_in_combat`（条件键）/ `card_shikigami`（context 目标键）/ launch_attack `at="event"/"targets"` + `keywords`/`ignore_veil` 参数 / `virtual_combat` / `inv_trigger_echo` / `power_on_enemy_turn:N`（伪关键字） | 鬼切三鬼斩（髭切/友切/狮子之子，shikigami_unique 同名替换、不同名共存）：announce_invocation 发 on_invocation_trigger（即时时机——响应挂点，payload {player=持有者方, invocation, holder: Ref, target: Ref\|None}）；choose_invocation 选择结附（剔除已结附候选，>1 挂起 pending invocation_pick 作答 choice=灵咒名）；detach_invocation 逐条移除（鬼切"敌方回合结束时移除所有鬼斩"）；holder_in_combat=持有者方战斗区座次==持有者或持 virtual_combat（复仇之刃准备区视同）；card_shikigami=事件所携牌所属式神在事件 player 方的在场座次（友切目标，未出战/中立牌为空）；友切定案(4)=任意方式任意位置使用的法术专属牌均触发（"使用前"统一发点 `_emit_before_card_play`：主动/响应/自动使用同事件），且攻击可无视帷幕（launch_attack ignore_veil——灵咒效果不受帷幕限制）；launch_attack at=event 取事件 shikigami 字段为战斗目标（髭切 insert 先攻）、at=targets 取本步解析目标、keywords 经 next_battle_keywords 挂账（影杀[直击]）；inv_trigger_echo=灵咒能力块收集两份（刀鸣之刃"额外复制一次"，响应名额按窗口+事件名去重不双响应）；power_on_enemy_turn:N=敌方回合 +N 力量（散华之刃，_refresh_stat_auras 伪关键字段前缀扫描） | ✅ |
| 响应覆盖块分派 / 反制 | `cdef.response` 分派改动（`_settle_response_card`）/ `counter_on_kill`（动作）/ `_counter_watches` / `_active_play_marker` | 非空 response 覆盖块落墓地走覆盖块 steps、不走战斗/形态分派（鬼斩响应战斗牌的攻击由覆盖块组合表达）；空响应战斗牌块仅声明时机，照常走战斗分派并装配条件增强（惊梦）。counter_on_kill 登记反制挂账 {"attacker": Ref}——check_defeated 钩子：击杀者匹配且有进行中的出牌时置 nullified，条目消耗、战斗终止点清除残留 | ✅ |
| 响应执行前检查 / 濒死响应门控 | `EffectBlock.exec_condition`（响应覆盖块声明字段）/ `CardDef.response_when_defeated` / `_pending_from_response` / `_settle_response_card` | exec_condition（裁决(7) 生死无常）：声明后响应**触发条件只在收集时判定**，结算时不再复查，改为支付/占用名额/on_trigger 之后、效果执行前检查——不满足则牌已使用（入墓地）但效果不结算；response_when_defeated（裁决(9) 舍生）：响应结算复查时所属式神已气绝仍放行；收集只检查响应资格、时机与响应条件，不按气绝等使用合法性筛除；濒死（dying）式神由 `_settle_response_card` 执行复查禁止响应使用其卡牌——例外：响应事件受伤者即自身（自身气绝时机链，射怪鸟事）仍放行 | ✅ |
| 交互检索 | search_deck `choose=True` / pending `search_pick` | ❌ 已废弃（觉醒·鬼切定案为"选择并凭空生成"，改走 pick_generate 通道；search_pick 通道已拆除） | ❌ |
| 双选择目标 | `target2`（CardDef）/ `chosen_index`（TargetSpec 扩展键）/ `at_index`（launch_attack 参数） | 第二 choose 目标（麓鸣·灭）：出牌指令 cmd["target2"] 校验后 ctx.chosen=[主目标, 第二目标]；step 目标 {kind: choose, chosen_index: n} 按序取；launch_attack at=chosen + at_index 按序取攻击目标；热坐/联机 GUI 依次提示两目标（`client/gui` 共用，联机 dict 透传、服务端校验）。**战斗牌效果 ctx 携带 chosen**（`_resolve_combat_card`——麓鸣·轰 delay_grant bind=chosen 通道） | ✅ |
| 选择目标排除 | `exclude_chosen`（TargetSpec 扩展键） | 排除卡牌选择目标（增殖"使其他结附'蛊蚀'的敌方式神"——主目标不重复结算）；原 exclude_self（来源个体排除）随樱吹雪 0928 改敌/己分池删除 | ✅ |
| 非召唤物过滤 | `not_summon`（TargetSpec 扩展键） | 仅非召唤物式神（定案(12)：选择目标合法性即排除召唤物——不弃"使一个非召唤物式神"；牌手目标被滤除） | ✅ |
| 战斗结束追加攻击 | `followup_attack`（动作）/ `_battle_followups` | 登记战斗结束后的追加攻击（地狱之手类）：整场战斗终止点核销后先结算积累的延时能力（登记在其中），再依次结算——目标为生命最低敌方式神（平手随机、帷幕不可选；无合法目标改无目标战斗），不享受原战斗牌战力/关键字；可多次登记链式排队；按触发事件 battle payload 登记（气绝后延时能力在战斗弹栈后结算） | ✅ |
| 战斗准备前 | `on_before_battle_prep`（事件，延时时机） | `_battle_flow` 战斗准备步骤移动攻击者之前发点，payload {attacker, origin, battle}——origin=发起方式（assault/card 等，条件键 `origin` 等值）；英雄无畏持续眩晕解除挂点、初会之舞"当你出击时"延迟能力授予挂点 | ✅ |
| 战斗结束后 | `on_battle_end`（事件，延时队列时机） | 战斗正常完成（走完"战斗后"时机且未被替换）才由 `_resolve_combat` 收尾发出（裁决(10)，rules.md 第二章三节）：取消/过早终止（攻击者气绝/鸦羽疾走/攻击替换）不发；发点时本战斗攻击增益已核销——挂此时机的延时打击不继承增益（裁决(2) 影杀次序；麓鸣·轰"本次攻击后"挂点） | ✅ |
| 倒计时增减 | `countdown_delta` / `set_countdown`（动作） | `countdown_delta`：倒计时 ±（无能力/为 0 修正 -0，≤0 走归零流程）；`set_countdown`：注册新倒计时能力（initial/steps/once，替换旧的；record=True 记录事件所用卡牌到式神 `ext["recorded_card"]`） | ✅ |
| 凭空自动使用 | `recast_recorded` / `auto_use`（动作） | 凭空生成 `ext["recorded_card"]` 记录卡 id 的同名牌并免费自动使用（不耗鬼火、非从手牌、无主动目标；大天狗倒计时）；**auto_use{card_id}：凭空生成指定法术牌/战斗牌自动使用，`inherit_target=True` 目标继承本效果的卡牌选择目标（流霰——豁免结算时帷幕再校验，使用后目标再获[帷幕]也照打，全卡盘点(8)；`ExecContext.chosen_ignore_veil` 通道）；战斗牌分支以来源式神发起完整战斗牌事件流程（胧月无眠/转运），用后进墓地**；**`delayed=True`（全卡盘点(6) 转运"生成延时的'转运'使用事件"）：运势管线栈非空时不立即执行，追加到 `engine._deferred_luck_stack` 当前层，`_run_luck_events` 收尾深度优先逐一执行（同层先生成者的整条递归链先于后生成兄弟；凭空新实例不继承原牌已展示/灵咒），栈空兜底立即执行**；`gain_orb`：获得鬼火 | ✅ |
| Step 级条件 | `Step.condition` | 结算时以条件迷你语言求值，不满足则跳过该 step（op 自身声明 condition 参数者——如 delay_grant——仍作 op 参数传递） | ✅ |
| 扩展数据 | `ext` | 少数卡专用的运行时数据（`ShikigamiState.ext` / `PlayerState.ext`，约定键见下表） | ✅ |
| 治疗（恢复生命） | `Game.heal` / `heal`（动作） | 治疗事件流程：on_before_heal（即时，payload 带可变量 box `heal`——能力可改写治疗量，法界唯心治疗反转在此置 0 并延时生成等量伤害，见「治疗反转」行）→ 实际治疗量 = min(治疗量, 已损失生命) → 增加生命 → on_heal（延时，**实际恢复 0 也触发**，amount=0）→ on_after_heal（延时，**仅实际恢复 > 0 触发**）；濒死/气绝者不受治疗。挂点口径："过量治疗转化"（海坊主）挂 on_heal；"为牌手恢复生命时"（灵能，裁决(1)：须为**己方**牌手）与"你恢复生命时"= 己方任一角色（含牌手）实际恢复（青坊主基础/禅心/觉醒、吸血姬基础/血怒/觉醒·吸血姬——维护者答复(1)：0 治疗不触发）挂 on_after_heal | ✅ |
| 过量治疗 | `overheal`（on_heal payload 键） | max(0, 治疗量 − 实际治疗量)；海坊主"过量治疗转化护甲"通道——能力块挂 on_heal 以 {overheal_ge: 1} 门控，转化量取 payload overheal（满血治疗 overheal=全额，照常转化） | ✅ |
| 治疗反转 | `convert_heal_to_damage`（动作）/ `Game._queue_heal_reversal_damage` / `_HEAL_REVERSAL_BLOCK` | 法界唯心（裁决(10)）：形态能力块挂 on_before_heal（即时）{source_side: friendly, target_side: enemy}——op 把事件可变量 box `heal["amount"]` 置 0（0 量治疗：on_heal 照常触发、on_after_heal 不触发），并按原治疗量延时入队同来源伤害事件（目标=事件 target，kind=effect——转化伤害本身不携带暴击属性不翻倍；若来源式神另持 critical/受伤者带 crit_pierce_mark，按 2026-08"暴击属性与类型解耦"裁决照常翻倍）；对己方目标恢复不受影响。原 tags 标记 `heal_reversal` 通道（引擎 heal() 前置短路、`_field_form_has_tag` 扫描）已拆除 | ✅ |
| 护甲获得增益标记 | `shield_gain_boost`（tags） | 欢愉之音：其控制者在场形态含此标记时，**其控制者方**角色获得护甲量 +1、**其敌方**角色获得破甲量 +1（gain_shield 结算流程内判定，`_field_form_has_tag` 扫描在场形态 tags） | ✅ |
| 破甲转化锚点 | `fragile_to_damage` / `fragile_to_damage_if`（形态 tags） | 碧羽散华（全卡盘点(9) 修正）：获得破甲时，仅当破甲**来源**为在场且结附该形态（CardDef.tags 含此锚点）的鸩时，变化量归 0、以该鸩为来源插入等量伤害（`Game._change_shield` 源侧读取，`converted=True` 防与毒蚀循环；`_change_shield` source 参数穿线 gain_shield/transfer_fragile/consolidate_shields/伤害转化/蚀刃毒羽 echo）；`fragile_to_damage_if`=20191212 版追加要求受害者本次获得前已带破甲（old<0），`fragile_to_damage`=20200120 版无条件；其他来源的破甲获得正常获得不转化 | ✅ |
| 气绝前 1 / 气绝前 2 / 气绝后 | `on_before_defeat` / （`check_defeated` 内联）/ `on_shikigami_defeated` | 气绝事件时机分层（裁决(9)，rules.md 第七章）：**气绝前1**=即时时机 `on_before_defeat`（check_defeated 开头 emit）——大部分能力/响应挂此时机（射怪鸟事/破碎之音/不灭之火/不祥之刃/判官能力/英雄无畏后续等）；**气绝前2**=仅解除变形（check_defeated 内联快照还原）+ 替身（未引入）；**气绝后**=延时时机 `on_shikigami_defeated`，不再按优先度细分——跳跳哥哥"将气绝时变为棺材"（不弃/罡身阵/棺封/棺葬）= 气绝前1 触发、气绝后延时生成变形事件（check_defeated 捕获旗标/形态 tag 后把 to_coffin 追加为该气绝事件队列收尾待结算项）；棺击增益挂此时机 | ✅ |
| 使用手牌前 | `on_before_hand_play` / `on_before_card_play` / `nullify_card_play`（动作） | 双即时时机（全卡盘点(19)）：手牌来源的使用（主动/响应/from_hand 自动使用）先发 `on_before_hand_play`（魔音扰心响应挂点），再发 `on_before_card_play`（任意方式均发；payload 另带 `already_nullified`/`play_from`）；两事件共享同一可变标记，`nullify_card_play` 置位 `nullified` 终止该次使用（牌入墓地、跳过效果与 on_card_played）；"一次性无效化"能力用 `delay_grant(scope="turn", unique=True)` 表达（魔音扰心，[唯一]替换不叠加 + already_nullified 门控不重复消耗） | ✅ |
| 变为（卡牌） | `transformed`（card_mods/mods 键） | 同名牌视为新牌：打出装配改读 `alt_effects`、关键字减 `alt_remove_keywords`（正义之必胜类"本局每……变为"用 triggers + add_mod(to=persistent, key=transformed) 表达） | ✅ |
| 动态免费 | `cost_zero_if`（CardDef） | 满足条件时不耗鬼火：`{"ext": key}` 读 `PlayerState.ext`（黄金羽"本回合首次"用）；`{"level_ge": n}` 卡牌所属式神当前等级 ≥ n（心身炼磨"犬神 3 级不耗鬼火"，未出战不满足） | ✅ |
| 黄金羽计数 | `golden_feather`（tags） | 出牌统一记账：tags 含此标记的牌使用时 `PlayerState.ext["feather_used_game"/"feather_used_turn"]` +1（回合开始清 turn 键）；on_card_played payload 携带 `golden_feather` 供触发条件判等（风之舞/不可饶恕/流浪之羽） | ✅ |
| 块内暂存 | `memo` / `last_damage_victims` | ExecContext 块内步骤间暂存（_resolve_block 初始化）：damage 动作记录本步受伤者，后续 step 以 context 目标引用；另记 `last_damage_total`（本步实际伤害合计，巨浪 X）、`last_heal_targets`（heal 动作本步治疗目标，佛光池 side_of_last_heal）；revive 可用 `memo=<key>` 在复活清倒计时前记录原气绝倒计时（未气绝为 0，破渊用） | ✅ |
| 受影响者 | `affected_refs`（on_card_played payload） | 该次出牌效果实际伤害过的敌方式神列表（出牌/响应/自动使用结算期间由伤害管线记录；答复(7)：只计敌方式神、去重，牌手与己方式神不计）；on_card_played payload 同时携带 card_type/subtype/shikigami 供条件匹配（暴风之主、大天狗基础能力） | ✅ |
| 条件写入 | `require`（add_mod 参数） | {"key": k, "ge": n}：同一 store 中键 k ≥ n 才执行写入（吾即正义"使用过 10 次法术则变为"：先计数再置位 transformed） | ✅ |
| ext 计数 | `bump_ext`（动作） | 目标式神/牌手 ext[key] 累加：倒计时能力的"每触发一次 +1"以块内 step 表达（鸩 x=zhen_proc）；ext 不随气绝清除。参数扩展：value=直接写入旗标/名值；host="controller" 写入控制者牌手 ext（"结附己方牌手"类，干扰投掷定案(7)）；append=True 同键列表追加；with_ref=True 追加条目记 {"value", "ref": [player, 座次]}（牌手结附但限定具体式神身份） | ✅ |
| 每回合合计一次 | `turn_mark` / `turn_mark_not` / `turn_count_eq` | 标记存 `PlayerState.ext["turn_marks"]`，任一回合开始双方清除；能力条件以 {turn_mark_not: key} 求值（寂寥心象；标记须先于分支步骤，连锁事件被门控挡）。turn_mark count=True：按次累加为 int（"本回合第 N 次触发"计数通道——鸮鸣），以 {turn_count_eq: {key, count}} 恰等求值（收集阶段求值——同事件先结算的计数步对同批后匹配块不可见） | ✅ |
| 伤害→破甲转化 | `convert_damage`（动作） | 战斗作用域（毒蚀"双方造成的伤害转化为等量破甲"）：全卡盘点(6)——转化锚点改"护甲计算前1"（`on_pre_shield_1` 事件发出之前；原答复(5)"伤害事件生成点"口径作废）：`_battle_convert` 记账本战斗的鸩 Ref（bid→Ref），仅战斗伤害且来源或受伤者为该鸩时全额转化（转化后破甲获得的来源沿用伤害来源；护甲/屏障先吸收的非转化部分不再转化——锚点之后正常结算），战斗终止点清除；已转化的伤害（converted）不再转化，防与获得破甲→伤害转化循环 | ✅ |
| 战斗条件授予 | `defender_has_fragile`（条件运算符） | 战斗牌效果块中的 grant_keyword / battle_immunity step 由战斗流程提取为战斗作用域授予，Step.condition 在**确定战斗目标后**求值（响应结算与被攻击者重读之后；`_battle_cond_pending` 挂账延迟——全卡盘点(4)(7)，原"战斗开始时"求值作废）以 {"defender": 被攻击者} 求值（鸩羽/致命诱惑"若攻击有破甲的角色"） | ✅ |
| 玩家扩展条件 | `player_ext`（条件运算符） | {player_ext: key}：控制者 `PlayerState.ext[key]` 为真值（"本回合若使用过黄金羽"= feather_used_turn；千羽风之舞 step 级条件用） | ✅ |
| 战斗/非战斗伤害免疫 | `grant_immunity`（动作） | scope="turn"：目标式神免疫战斗伤害到当前回合结束——以回合号记账（immunities 条目 {"turn": n}），过期条目于回合开始清理（`_start_turn` 双方过滤，防显示残留——不可饶恕用）；scope="perm"：持续在场期间有效（气绝清除、复活重新授予）；scope="battle"：仅式神目标、仅当前战斗（在战斗牌前置效果中则绑定紧随其后的本次战斗），不含嵌套战斗，战斗终止点清除——立直；scope="once"：消耗式——命中匹配类别即免疫一次并移除，kind="all" 覆盖任意类别（桃红簇簇），kind="combat_damage" 只覆盖战斗伤害（山之石雪之雫）；伤害时点临时授予者绑定当前伤害事件，屏障等提前终止导致未消耗时于事件末清理；kind="effect" + from_side="enemy"：非战斗伤害免疫、只免疫敌方来源（无来源或己方来源不免疫——觉醒·山童，`_effect_immune`；法术与其他伤害均属"非战斗伤害"一并免疫——三类化口径）；kind="all"：免疫全部伤害——牌手目标条目存 `PlayerState.immunities`、按 turn 回合号记账+回合开始清理，`_player_immune`（舍生）；式神目标搭配 scope="once"（桃红簇簇，`_combat_immune`/`_effect_immune` 匹配 kind 扩 "all"）；kind="fragile_source"：免疫当前持有破甲的**敌方式神**造成的任意种类伤害（牌手来源不免疫——"有破甲的敌方式神"明文，维护者定案确认；伤害类别不限；`_fragile_source_immune`；scope="form" 随形态离场清除——霸主）。**全部免疫判定挂点=伤害事件"护甲计算后"批次优先级 3**（2026-08 修正定案"免疫只看最终受伤者"：改非伤害/伤害转移结算完、伤害未终止后对最终受伤者判定；屏障/护甲计算/贯通修正先于免疫参与计算；原"伤害开始时"挂点作废） | ✅ |
| 下次战斗作用域授予 | `scope="next_battle"`（grant_keyword / grant_immunity 参数） | 战斗外授予、绑定目标下一次作为**攻击者**发起的战斗——挂账 `ext["next_battle_keywords"]` / `ext["next_battle_immunities"]`，战斗开始经 `_resolve_combat` 消费（关键字授予/免疫条目绑定该战斗 id、走战斗终止点移除；气绝清除）。倒计时能力块内无战斗上下文，"本次战斗获得/免疫"类用此（山风基础能力[不屈]/斩[必杀]/觉醒·山风免疫战斗伤害——维护者定案(6)(8)）。斩/觉醒·山风范围经维护者**改判**统一：持续到该次战斗事件结束后、**含期间插入的嵌套战斗**——原 grant_keyword 的 lethal 特判通道（仅限该次战斗本身记账、不带入嵌套）已删除，统一走实例授予（覆盖答复(10) 前半） | ✅ |
| 弃牌计数暂存 | `discarded_count`（memo 键） | discard 动作结算后把实际弃牌数写入块内暂存 `ctx.memo["discarded_count"]`；draw 的 count 支持 {"memo": key} 读取（射怪鸟事"弃多少抽多少"两步组合） | ✅ |
| 使用方式觉醒门控 | `requires_awaken`（PlayMethod 扩展字段） | 选择该使用方式时所属式神须已觉醒且未气绝/离场（气绝时觉醒能力不在场——答复(11)），否则 IllegalAction（黄金羽觉醒后"以敌方角色为目标"方式） | ✅ |
| 使用方式顶替常规 | `replaces_base`（PlayMethod extra 键） | 该方式的合法性条件满足时（如 requires_awaken 已觉醒），常规（无方式）使用被拒（`_base_method_replaced`；黄金羽——觉醒能力在场时"无目标打敌方牌手"的常规用法不可用，须以指定目标方式使用，全卡盘点(1)） | ✅ |
| 响应效果覆盖 | `response`（CardDef） | 响应牌的效果块覆盖：主动使用效果与响应效果结构不同时（魔音扰心：主动=登记延迟无效化，响应=直接无效化当前用牌），响应收集/复查/结算改读本块；缺省用 effects | ✅ |
| 倒计时重放 | `replay_countdown`（动作）/ `_countdown_block_for` | 依次执行来源属于目标式神的倒计时能力块（每种至多一次；基础=式神 id、觉醒=觉醒牌 id、形态=形态牌 id 找回对应块；`skip_forms` 跳过形态来源——答复(8) 大合奏用，风韵雅乐不过滤）；顺序：默认按 `countdown_history` 首次出现顺序，`fixed_order=True`（大合奏，全卡盘点(17)）固定按来源 id 升序（基础→入阵歌→神乐歌→镇魂歌） | ✅ |
| 破甲回赋登记 | `fragile_echo`（动作）/ `_battle_echo` | "攻击时"记录目标当前破甲量，本次战斗结束后一次性赋予等量破甲（蚀刃毒羽，答复(2)；战斗中止丢弃） | ✅ |
| 法术强化力量再授予 | `reapply_attack_buff_power`（动作） | 目标当前 attack_buffs 挂账（起弓/离/无我）的力量部分合计，作为一条新的攻击后到期强化再次授予（仅力量，关键字不重复；灵矢贯虹，答复(3)） | ✅ |
| 形态进场再触发 | `trigger_form_enter`（动作） | 指定控制者式神（shikigami 参数）当前形态的进场时效果块（form effects）再执行一次；未结附形态空操作（灵矢贯虹羁绊 1） | ✅ |
| 形态倒计时即时触发 | `trigger_form_countdown`（动作） | 触发事件中形态牌的倒计时效果块：结附中形态读式神 countdown_block（倒计时框架注册的块），已离场形态回退读卡牌数据 countdown_effects；只结算效果本身——不改倒计时值、不重置/移除；无倒计时效果空操作（一目连基础/觉醒能力"形态离场时触发其倒计时"） | ✅ |
| 形态变化标记 | `form_changed`（on_form_attached payload） | 无当前形态或新旧形态 id 不同为 true（萤草"使用与当前形态不同的形态牌时"条件） | ✅ |
| 手牌修饰写入 | `mod_hand`（动作） | 按谓词（tags / token）选手牌实例写入 mods（once_key 防叠加）；读取点：`playable_when_defeated`（主动出牌/响应执行复查）、`damage_boost`（damage 动作加值）、`revive_haste`（使用牌后指定式神复活倒计时 -1，≤0 复活）——鎏金幻羽用 | ✅ |
| 倒计时干预扩展 | `countdown_delta`（shikigami / revive / include_revive 参数） | shikigami：按式神 id 指定控制者式神（忽略 targets）；revive=True：改气绝倒计时，≤0 走 `_revive` 复活——targets 非空时只作用于这些目标（按 ref.player，可跨阵营，豪焰"该式神气绝倒计时+1"），targets 为空时扫控制者全队（幻音绝弦）；include_revive=True（觉醒·神乐歌"倒计时-1 含气绝倒计时"，全卡盘点(18)）：气绝目标（未离场、等级 ≥1）改减 revive_countdown（≤0 立即复活，不发 on_countdown_reduced），未气绝目标照常走倒计时通道（目标池须以 include_defeated 纳入气绝者） | ✅ |
| 倒计时事件 | `on_countdown_proc` / `on_countdown_reduced`（事件） | proc=倒计时能力归零生效时（**即时**时机、先于归零块结算——烈/刚/斩类监听授予的增益/关键字赶上归零块发起的攻击；payload {shikigami: Ref, source, once}）；reduced=倒计时每次减少（**即时**时机——定案"倒计时减少触发效果都是即时时机"，觉醒·山风复制为特例、单卡覆盖 timing=queue 延时执行；payload {shikigami: Ref, original 原始减少量 / actual 实际=修正到剩余 / by_card 是否卡牌效果 / natural 是否回合开始批次自然减少}——势按 original 取值（定案(5)）；觉醒·山风共享 2026-08 二轮定案：范围=任何己方减少倒计时效果（含能力来源，`natural_not` 门控、自然减少不共享），无倒计时能力的未气绝式神被减少也发事件（actual=0、original=减少量、状态不变），复制延时界=引起该次减少的结算单元（`_Pending.horizon` + `Game._drain_horizon`，能力块完即复制、卡牌完才复制）；原始-实际之差累计写入块内暂存 `countdown_overkill`——突"过量效果"动态数值 {"memo": "countdown_overkill"}） | ✅ |
| 鼓舞吸收 | `consume_assault_boosts`（动作） | 鼓舞力量/护甲转为本次结算力量/护甲并清空鼓舞（灵矢贯虹"消耗所有鼓舞"用）；**鼓舞随机关键字槽（`ext["boost_keyword"]`，惊鸿之舞）同步转移**——临时授予来源式神、经 attack_buffs 随本次战斗结束移除 | ✅ |
| 破甲消耗记账 | `_DamageEvent.fragile` | 伤害批次实际消耗（增伤）的破甲量记账，进 on_damage payload `fragile` 键——本引擎破甲受伤即消耗（蚀刃毒羽已改用 fragile_echo，payload 键保留备用） | ✅ |
| 伤害分类 | `_DamageEvent.kind` / `is_counter` / 条件键 `kind`·`kind_not` | 三类（2026-08 裁决）：**combat**=战斗伤害（攻击与反击——反击无独立 kind，另以 `is_counter` 布尔区分：贯通修正门控读取；[暴击]/义道翻倍不豁免反击——2026-08 二轮裁决）；**spell**=法术伤害（法术牌效果伤害，`Game._spell_damage` 判定——式神能力/延迟能力伤害不算，构造经 `spell=True` 便捷标记折叠进 kind）；**effect**=其他伤害（式神能力/灵咒/幻境等；战斗牌效果伤害暂定此类，待确认）。"受到/造成战斗伤害"= kind: combat（攻击、反击均触发；"攻击时"类走独立事件时机）；"非战斗伤害"= kind_not: combat（法术+其他：非战斗伤害免疫/焚羽增幅/委托 effect_damage 账本/新月之哀代受同口径）；法术专属读取点（庇佑/猩红之月[吸血]光环）按 kind: spell 精确匹配。旧三类前的 "counter" kind 已删除 | ✅ |
| 生成子类型过滤 | `subtype`（generate 参数） | 生成候选池限式神 + 子类型（妖琴师觉醒法术池：100124 spell/awaken） | ✅ |
| 法术回响 | `spell_echo` / `spell_echo_recast`（动作）/ `TriggerEntry.kind="spell_echo"` | 来源式神 `ext["spell_echo"]` 保存"本回合"序列，同时在统一注册表独立登记回响条目，按来源式神取得序列时的登记位置参与分派：持有者以外的式神（含敌方）从手牌使用法术时（同式神法术每回合至多触发一次），依次凭空免费使用 sequence 下一张（每张至多一次；不耗鬼火、play_from=void、triggered=auto、choose 目标随机合法、用后入墓地；照常 emit on_card_played 触发持有者"使用法术牌时"能力，但回响自身不自连锁）；`once_key` 防叠加；己方回合开始同时清除 ext 与登记条目（涅槃业火） | ✅ |
| 效果发起攻击 | `launch_attack`（动作） | 令指定式神发起一次额外攻击：不耗鬼火/出击次数、准备区自动进战斗区、走正常战斗流程（含反击，无战斗牌加成）；气绝/未在场空操作；shikigami="self" 取来源式神，**"target" 取卡牌选择目标所指式神（可为敌方——来打我呀"使一个敌方式神立刻发动攻击"）**，否则按数据 id 定位（鲁莽、刃影叠岚羁绊）；**`at="chosen"` 定向攻击**：战斗目标取本效果的卡牌选择目标（冰封[羁绊]"雪童子对其发动一次攻击"）；**`at="other_enemy"`**：战斗目标 = 随机另一个敌方角色（enemy_character 池排除事件攻击者，rng.choice——声东击西响应重做"对另一个敌方角色发动攻击"，全卡盘点(15)）；**`random_order=True`**：已解析目标集合作为攻击者随机排序并逐个攻击，攻击者池由 target 决定（净琉璃用 friendly_others 排除本牌来源），轮到已气绝/离场者时跳过；`no_attack` 召唤物（冰墙）为空操作 | ✅ |
| 反击贯通 | `counter_piercing`（动作） | 登记到当前战斗上下文（`_battle_counter_piercing`）：该战斗被攻击方的反击伤害具有贯通（rules.md 第五章步骤3 贯通修正批次的反击例外；战斗终止点清除；主动使用由战斗牌流程提取绑定，响应插入使用作为普通动作登记——伺机） | ✅ |
| 条件暴击 | `grant_keyword(keyword=critical)` + `defender_has_fragile` / `defender_kind` | 战斗牌在确定实际交战目标后按防守方状态授予本次战斗[暴击]；义道限定防守方为持破甲的式神，牌手不触发；暴击多来源不叠加 | ✅ |
| 力量覆写 | `power_override`（动作） | on=True 时目标式神力量视为 0（覆盖基础+永久+临时+战力层，`eff_power` 覆写层，标记存 `ext["power_zero"]`；**不覆盖 dyn_power 光环类"读取时求值"层**——光环照常加成，全卡盘点(3)）；on=False 解除；形态离场/气绝自动清除（笨拙） | ✅ |
| 伤害增幅 | `boost_damage`（动作） | 在伤害时点批次改写事件中可变伤害对象的数值 +amount（只增；须挂 on_damage_start 等 payload 含 damage 的批次，配合 {source_shikigami: self, kind_not: combat} 类条件——焚羽"非战斗伤害+1"，三类化后法术/其他均命中） | ✅ |
| 鬼火条件 | `orb_ge`（条件运算符） | {orb_ge: n}：控制者当前鬼火 ≥ n（青行灯"若你有剩余鬼火"） | ✅ |
| 字段不等 | `{字段_not: 值}`（条件运算符） | 事件字段 ≠ 给定值；{shikigami_not: null} = 所用牌为专属牌（非中立牌）——觉醒·凤凰火"己方式神使用法术牌" | ✅ |
| 消灭者牌手 | `victim_player`（语境目标） | 气绝/伤害插入帧语境目标（TargetSpec kind="context"）：被消灭/受伤式神所属牌手，敌己两向（引燃"若消灭则再对它的牌手造成 2 点伤害"——裁决(9) 改经伤害插入帧） | ✅ |
| 伤害插入帧 | damage 动作 `insert={condition, steps}` 参数 / `on_pre_shield_1`（事件，insert）/ `_deferred_defeats`（引擎字段） | 裁决(7)(9)：帧在 damage 步结算期间压栈，每个伤害事件在"造成/受到伤害后"挂点（扣减生命后、on_damage/on_player_damaged 延时批次发出前）逐事件判定帧 condition 并立即插入执行 steps（帧上下文携带来源/卡牌/选择目标——context 目标键 victim/victim_player、条件键 victim_kind/victim_is_chosen/victim_dying、payload 键 piercing 可用）；帧生效期间该伤害队列的气绝事件记入 `_deferred_defeats` 延后——插入效果（移动/牌手伤害）触发的延时能力（含其多步块全链，如觉醒·鸦天狗移回→授予远程→额外攻击）结算完后，由**最外层** `_drain_queue`（`_drain_depth`==1，嵌套排水不处理）统一生成气绝事件。on_pre_shield_1=伤害时点"护甲计算前1"批次事件（即时时机，payload 含 damage/piercing——森罗之阵②挂点；同锚点先消费 pre_shield_zero 标记归零）。实卡：风神一扇（受伤则移回准备区）、引燃（消灭追加牌手 2 伤） | ✅ |
| 敌方准备区 | `enemy_bench`（目标池） | 敌方全部准备区式神（与 enemy_combat 对应——崩山准备区段） | ✅ |
| 基础关键字 | `keywords`（ShikigamiDef） | 式神先天关键字：`build_player` 初始化时入 `perm_keywords`（永久类别：气绝不清除、复活自动重新获得——山童先天[贯通]） | ✅ |
| 生命下限钳制 | `min_health_turn`（ext 键，bump_ext 置位） | "本回合生命不会降到 1 以下"（狂啸）：伤害批次"扣减生命"步骤**后**生命 < 1 则置为 1（裁决(5) 后置定案——伤害事件 ev.dealt 仍锁全额，吸血/记账等按全额读；仅对伤害有效，上限削减等非伤害通道仍可击杀）；半回合作用域——任一回合开始双方清除（`_start_turn`）；[响应]经 `response` 覆盖块挂 on_damage_start，先于钳制置位 | ✅ |
| 战斗区空置条件 | `combat_empty`（条件运算符） | {combat_empty: friendly\|enemy}：指定方战斗区没有式神（friendly=控制者方 / enemy=对方——取值统一，原 self/opponent 死分支已删；偷袭 20200423"敌方回合结束时战斗区没有式神"响应、霜风"若敌方战斗区没有式神"step 条件） | ✅ |
| 回合结束响应排序 | `_suppress_responses`（引擎标志） | 回合结束：on_turn_end 即时能力照常触发，但手牌响应收集被抑制——当前回合方的回合结束延时效果（队列）先结算完，再以合成 on_turn_end 事件收集对方手牌响应（答复3；现无实卡使用，机制保留）；延时效果改变局面（如战斗区变得非空）则响应条件复查不再满足 | ✅ |
| 响应窗口 / 空闲点 | `_response_window` / `_response_used`（引擎字段） | 原版"每个空闲点限一张响应牌"落地（规则评审⑨）：窗口=两次玩家动作之间的完整结算（apply 的 play_card/assault/upgrade/end_turn 指令开启新窗口，end_turn 级联的对方回合开始同属本窗口；choose 续答/debug 不开）；窗口内**同一时机**（事件名）每名玩家至多成功结算一张响应牌（`_response_used` 记玩家→(窗口, 事件名) 名额，复查失败不占）；不同时机=不同空闲点可各一张；**并行事件同时机响应合并**——同名事件的多次 emit 共享名额只触发一次（rules.md 第二章） | ✅ |
| 响应战斗牌新战斗 | （`_settle_response_card` 分支） | 无当前战斗、或**非"（被）攻击时"时机**触发的响应战斗牌（偷袭"当敌方战斗区式神气绝时"，挂 on_shikigami_defeated + in_combat payload）不插入当前战斗，按完整战斗事件流程发起一次新战斗（正常反击；战斗中触发即嵌套战斗）；攻击方按卡牌所属玩家解析（atk_ref 不取 state.active——响应方可能非当前回合方）；**此类响应战斗牌不消耗出击加成**（`_resolve_combat_card` from_response=True 跳过 `_consume_assault_boosts`——不夜之舞 boost_on_combat_card 全卡盘点修复） | ✅ |
| 有目标战斗扩展 | `target` 扩展键 `battle` / `optional` | battle=true：非追猎战斗牌的 choose 目标作为战斗目标（同追猎的有目标战斗管线、帷幕不可选——天翔鹤斩"改为攻击一个敌方准备区式神"）；optional=true：合法目标池为空时可不带目标使用（退化为无目标普通战斗） | ✅ |
| 精确等级生成 | `level` / `max_level` / `exclude_self`（generate 参数） | level：int 或 "shikigami"：后者按 shikigami 参数所指式神当前等级精确匹配生成（醉酒当歌羁绊"获得一张茨木童子当前等级的战斗牌"；所指式神未出战/未在场空操作）；max_level="source"：生成牌等级 ≤ 来源式神当前等级（吾即正义 20200423"不大于自身等级"）；exclude_self=True：候选池排除与来源同 id 的牌（"其他法术牌"） | ✅ |
| 战斗牌数值不提取 | `no_extract`（step 参数） | 战斗牌的 buff_power/gain_shield(self) step 缺省提取为战力/一次性护甲在效果步之前结算；标 no_extract 则不提取、按步骤顺序执行（醉酒当歌"先自伤 3 再获得等量护甲"——前置结算会被自己的自伤消耗） | ✅ |
| 鬼火上限 / 储存 | `orb_cap` / `orb_store`（tags） | 双方鬼火统一上限 4 点，回合开始与 `gain_orb` 等临时获得均封顶（`GameConfig.orb_cap` 默认 4；GUI 不显示超上限 ×N）。觉醒·青行灯：己方在场有已觉醒且觉醒牌含 `orb_store` 的式神时，回合开始鬼火不清零、改为累加并同样封顶 4 点（`_orb_stored` 扫在场式神觉醒牌 tags；结算见 rules.md 回合流程步骤 5 注记） | ✅ |
| 结算中交互选择 | `pending_choice` / `choose`（指令） / `deck_top_pick`（动作） | 效果结算中挂起等待玩家作答：deck_top_pick 检视牌库顶 count 张选 1 入手再洗牌、重复 times 次（times 可为 {"orb": true} = **1 + 效果结算时剩余鬼火**，0 火仍执行基础 1 次——维护者答复；青灯夜谈——**clear_orb=True 时先清火再执行，次数按清空前取值**，全卡盘点(1)）；挂起点存 `_suspended` 续点（内存态，随服务端房间的 Game 实例存活——客户端断线不丢，重连 resync 全量 state 带 pending_choice 可续答）、`GameState.pending_choice` 记 {kind, options, remaining}；pending 期间 apply() 只接受 choose 指令；触发式（triggered）块不挂起、空发即弃；联机 sanitize 对非选择方把 options 脱敏为等长占位（room.py），GUI 以卡图选择视图作答；`field_summon_pick`（残阳无影"选择召唤一个幻境"：候选=读牌者场上幻境牌，>1 只挂起、单只自动，作答键 choice=卡牌数据 id，GUI 各有交互分支，超时随机作答并结束回合）；回合超时先随机作答到底再走常规超时流程（否则回合无法收尾、计时器不重启——room._on_timeout） | ✅ |
| 重复执行 | `repeat`（动作） | 子步骤组重复 count 次，X 必须参数化而非按数值另造 op。mode="atomic"（默认）=整体重复，整组期间不排水；mode="interleaved"=多个独立效果，每轮子步骤组后排水再进入下一轮，与 EffectBlock 同名语义一致。count 为 int 或 {"orb": true} = **1 + 效果结算时控制者剩余鬼火**（基础 1 次 + 每点剩余鬼火重复 1 次，0 火仍执行基础 1 次——维护者答复；吸魂灯）；**或 {"ext": key, "base": n} = base + 控制者 `PlayerState.ext[key]` 计数**——流霰"本局每从手牌使用过一张'雪球'额外重复一次"，读 snowball_used_game；另支持 {"memo": key, "base": n} = base + 块内暂存计数（破渊读复活前倒计时）；repeat/deck_top_pick/generate 次数形式共用 `_orb_count`。同块上下文共享 ctx.memo；clear_orb=True **先一次性清空控制者鬼火再执行**（全卡盘点(1)：次数按清空前剩余鬼火取值，2→0 不经过 1；青灯夜谈/吸魂灯"重复，清空你的鬼火"= 失去所有剩余 X 点鬼火、执行 X+1 次） | ✅ |
| 鬼火消耗/清空 | `consume_orb` / `clear_orb`（动作） | consume_orb：扣控制者鬼火 amount（不灭之火；不视作使用牌）；clear_orb：一次性清空一方鬼火（side="self"/"opponent"，月食类"清空敌方的鬼火"——月食卡不入数据，机制可用）；均 emit on_orb_changed（old→new 单事件，清空不经过中间值） | ✅ |
| 鬼火变化事件 | `on_orb_changed` / `_pay_orb` | 即时时机（insert），payload {player, old, new, reason}；每处变化点发出：回合开始获得、使用牌/出击/响应付费（付费点先于效果结算，响应可插入效果前）、gain_orb/consume_orb/clear_orb/清空。条件通道示例："当敌方鬼火变为 1 时" = {player: opponent, new: 1}（月食类响应，合成卡测试） | ✅ |
| 生命设置 | `set_health`（动作） | 目标牌手生命直接设为 amount、钳制 [1, max_health]（轮回"生命变为 10"——X=0 按原文仍可使用；非治疗非伤害、不触发对应事件） | ✅ |
| 直接升级 | `level_up`（动作） | 目标式神等级 +amount（不走升级次数/不受升级阶段限制、封顶 3；百闻一得）；overflow_draw=True 时已 3 级改为抽 1；0 级未进场/已离场/濒死空操作，气绝与变形不影响目标资格或升级；实际升级后 emit `on_upgrade`（与指令升级同事件——犬神"升级时"类触发两来源均生效；on_upgrade payload 含 `target`=Ref 供 {target_shikigami: self} 匹配） | ✅ |
| 复活（动作） | `revive`（动作） | 复活目标气绝式神（走 `Game._revive` 完整复活流程；不灭之火"返回场上"前置步骤）；`memo=<key>` 在复活前快照气绝倒计时，未气绝写 0 | ✅ |
| 形态重新结附 | `reattach_form`（动作） | on_form_destroyed 事件中被消灭的形态**同一实例**从墓地找回重新结附（不灭之火；实例不在墓地/来源离场或气绝空操作，配合 revive 使用） | ✅ |
| 弃牌指定 | `card_id`（discard 参数） | 按数据 id 定向弃手牌（百闻一得"弃一张明灯"——无明灯不弃但后续升级仍执行，维护者答复） | ✅ |
| 延迟能力绑定选择目标 | `bind="chosen"` / `bind="player"`（delay_grant 参数） | 延迟能力改登记到本次选择目标式神上（默认登记在来源式神；沧海之盾"使一个己方式神获得……当他造成伤害时"）；bind="player"=登记到控制者牌手（`PlayerState.delayed`，魔音扰心"己方牌手获得"，裁决③）——来源式神气绝/离场不清除，收集时 holder=None（条件不得含 self 基准键），scope="turn" 己方回合开始同口径清除 | ✅ |
| 数值下限条件 | `{字段_ge: n}`（条件运算符） | 事件数值字段 ≥ n 的通用形式（overheal_ge: 1 = 存在过量治疗，海坊主转化门控；与 orb_ge 控制者鬼火专用键语义不同）；**事件无该字段时回退读控制者 `PlayerState.ext[key]`**（on_play 步 ctx.event 为空——修复狂风刃卷 yaohu_damage_count_ge 恒不触发的存量 bug） | ✅ |
| 惊鸿分支条件键 | `friendly_defeated_exists` / `player_health_le` / `player_missing_health_ge` / `combat_occupied`（条件运算符） | 控制者有可复活的气绝式神（直接以 friendly_defeated 池非空求值——复活项前置）/ 控制者牌手当前生命 ≤ n（牌手护甲项前置）/ 控制者牌手已损生命 ≥ n（牌手治疗项前置）/ 一方战斗区有式神（friendly\|enemy，combat_empty 的反向——战斗区增益项前置）；均惊鸿之舞分支触发前置。**全卡盘点补齐**：`enemy_alive_exists`=对方有未气绝式神（敌方减益/伤害项前置）、`enemy_power_ge: n`=对方有力量 ≥n 的未气绝式神（读 eff_power——眩晕项前置）；各分支另按 raw 括注补 `active: self/opponent` 回合侧门控（己方/敌方回合触发项） | ✅ |
| 月夜幻响条件键 | `hand_lacks` / `enemy_deck_le` / `friendly_armor_ge` / `player_health_ge`（条件运算符/conditional_keywords 算子） | {hand_lacks: <卡牌id>}=控制者手牌中没有该数据 id 的牌（天井下"若你手牌中没有'妖怪屋·灵力'"——on_turn_start/on_turn_end 双块 generate；觉醒·天井下之泉版同构）；{enemy_deck_le: n}=敌方牌库张数 ≤ n（本包条件[增强]共用：意外之喜 conditional_keywords [瞬发]、牙牙我们走/汤盆冲撞 conditional_mods）；{friendly_armor_ge: n}=控制者有在场式神护甲 ≥ n（焕然之音抽牌门控）；conditional_keywords 算子 player_health_ge=己方牌手当前生命 ≥ n（血香"若你生命值为30"——按 ≥ 判定）；20200928 起同键亦入条件迷你语言（match_condition/Step.condition——血香免疫战斗伤害增强，battle_immunity step 带 condition {player_health_ge: 30}，鸩羽条件免疫先例；与 player_health_le 对称）。事件字段条件值可为列表=任一命中（如 kind: [combat, spell] 这类多分类并集写法仍支持；战斗伤害含反击直接写 kind: combat——三类化合并，答复(9) 定案） | ✅ |
| 全卡盘点条件键 | `hand_count_ge` / `deck_ge` / `memo_ge`（条件运算符） | {hand_count_ge: n}=控制者当前手牌数 ≥ n（转运"若手牌>=2"外/内层判定，全卡盘点(6)）；{deck_ge: n}=控制者牌库张数 ≥ n（明心"若己方牌库有牌"触发门控，全卡盘点(13)）；{memo_ge: {key, ge}}=步级执行器专用键（同 field_intensity_ge 通道，engine._run_step 消费）：本块 ctx.memo[key] 计数 ≥ ge（百闻一得"弃牌成功才升级"——discard 步无条件写 memo.discarded_count，全卡盘点(2)）；{origin: <方式>}=战斗/出牌事件发起方式等值（on_before_battle_prep payload——assault/card 等，初会之舞"当你出击时"门控，全卡盘点）；{pre_pierce_amount_ge: n}=伤害事件贯通分配**前**原始伤害值 ≥n（on_damage/on_player_damaged payload 恒带 pre_pierce_amount、无贯通时回退 amount——光影单事件触发新口径，贯通截断不误触发，全卡盘点） | ✅ |
| 致命伤害条件 | `{victim_lethal: true}` / `{crit_lethal: true}` / `{damage_lethal: true}` / `{any_of: [...]}`（条件运算符） | victim_lethal：事件 victim 当前生命 ≤ 事件伤害值 amount（"将受到致命伤害"——舍生响应门控）；crit_lethal（裁决(9) 暴击预判）：伤害事件具[暴击]（事件属性 crit_pierce 或来源式神持 critical）且不具[贯通]，且 伤害值×2 ≥ victim 当前生命（暴击翻倍在"扣减生命前"尚未结算，提前预判）；damage_lethal（全卡盘点(17)）：读事件可变伤害对象**护甲计算后现值** ≥ 受伤者当前生命——同生共死挂"护甲计算后"批次专用（victim_lethal 面板口径不动，两键并存）；any_of=子条件列表析取（任一命中即通过，递归走 match_condition） | ✅ |
| 战斗区受害者条件 | `{victim_in_combat: true\|false}`（条件运算符） | 事件 victim 是否其控制者战斗区式神（true="战斗区式神被攻击时"——沧海之盾响应门控；false=准备区式神——桃红簇簇"准备区式神受到致命伤害"） | ✅ |
| 角色目标池 | friendly_character / friendly_others_character / any_character / friendly_lowest_level / side_of_last_heal | 含牌手的"角色"池：己方角色（祝福之水）/ 己方其他角色（蹈海）/ 任一角色（治愈之水、佛光）/ 己方等级最低式神（并列全入池，气绝/变形不影响资格，百闻一得）/ 上一步 heal 目标所属方全部角色（佛光，仅 kind=all，读 memo last_heal_targets） | ✅ |
| 半数护甲数值 | `{half_shield_of: "self"\|"source"}`（动态数值） | 取所指式神当前护甲一半（向下取整；沧海之盾"获得等同于其护甲一半的生命"类）；`_step_amount` 同时支持 `{memo: key}` 读取块内暂存数值（巨浪 X = last_damage_total） | ✅ |
| 检索牌库 | `search_deck`（动作） | 从控制者牌库随机检索一张指定式神的牌置入手牌，然后洗牌库（花信风；shikigami="target" 缺省按卡牌选择目标所指式神，"self"=来源式神，或数据 id；仅实际检索到才洗牌，未命中不洗——维护者定案）；`card_id` 按数据 id 精确检索（鸿运当头羁绊检索指定卡） | ✅ |
| 进出战斗区事件 | `on_enter_combat` / `on_leave_combat` | 式神进入/离开战斗区（延时时机，payload {player, shikigami: Ref}）：`_enter_combat`/`_retreat` 发出（被换下的驻留者经 _retreat 发 leave）；**气绝移动不经 _retreat 不发 leave**；桃红簇簇"进入或离开战斗区时恢复2生命"挂点 | ✅ |
| 气绝触发能力 | `trigger_when_defeated`（EffectBlock）/ `{holder_defeated: bool}`（条件运算符） | 能力收集门控：离场（despawned）恒跳过；气绝者仅带此标记的能力块放行收集（觉醒·犬神"气绝时也能触发"）；0 级未在场仍走 trigger_when_not_in_play。holder_defeated 判能力持有者当前是否气绝（配合前者做"仅气绝时触发"——存活不触发） | ✅ |
| 动态关键字 | `conditional_keywords`（CardDef） | 满足条件的条目把 keyword 加入实际关键字（读取点 `_card_keywords`，对手中/生成的一切副本生效）：`level_ge`=所属式神当前等级 ≥ n（心身炼磨"犬神 2 级获得[瞬发]"）；`if_alive`=所属式神在场未气绝（桃华灼灼"若桃花妖未气绝，此牌得[瞬发]"）；**`enemy_stunned_nonempty`=场上有[眩晕]的敌方角色（霜舞型条件瞬发，活局面判定——统一读取 `_enemy_stunned_count`）**；**`enemy_hand_all_revealed`=敌方有手牌且全部已展示（"若敌方手牌全部已展示，此牌得[瞬发]"——心灵迷宫）**；**`enemy_fragile_ge2`=敌方场上存在破甲 ≥2 的角色（白刃"若敌方式神有 2 点以上破甲，此牌得[瞬发]"）**；式神未出战条件不满足 | ✅ |
| 状态目标池 | `friendly_injured` / `friendly_defeated`（目标池） | 己方在场且已受伤（生命 < 上限）的式神（丰实/盛开"己方受伤式神"）/ 己方已气绝式神（未离场、等级 ≥1；桃华灼灼/桃语春风复活池）；`TargetSpec` 扩展键 `{"random": n}`：kind=all 解析结果中随机取 n 个（rng.sample，不足取全部；配合 repeat 每轮重解析重随机——盛开"再重复2次"） | ✅ |
| 炼磨计数 | `lianmo`（tags）/ `lianmo_used_game` | 出牌记账：tags 含 lianmo 的牌（心身炼磨）使用时 `PlayerState.ext["lianmo_used_game"]` +1（本局累计不清；**记账时机 = 卡牌使用事件"预使用"小步骤 `_emit_before_card_play`**（全卡盘点(8)——无效化不计；形态在场后动态光环继续增强），心技一体 card_aura power_ext/shield_ext 数值通道读取 | ✅ |
| 动态身材光环 | `stat_aura`（动作）/ `stat_auras`（`PlayerState.ext` 注册表） | 连续型"读取时求值"修饰：不写死数值，`Game._refresh_stat_auras` 在手牌数变化（move_card）/事件发出（emit）/战斗快照前等读取点全量重算缓存（`ext["dyn_power"]/["dyn_health"]`，eff_power/max_health 读取时叠加）；kind="self_hand_count"（持有者每有一张其他手牌 +1/+1——闻世）/"enemy_fragile_power"（敌方有破甲式神降等量力量——火吻之蛇）/**"enemy_stunned_exists"（场上有[眩晕]的敌方角色时持有者 +power/+health——雪国之子；活局面判定）/"ext_power"（持有者 +力量 = 控制者 ext[ext] 计数 × power 倍率——雪融之时[增强]，计数引擎记账读取时求值）**/"ids_power"（控制者在场实体中数据 id ∈ ids 者 +power 永久力量光环；scope="game" 结附牌手、本局有效不清除、跨召唤保留——坐下"番茄永久+1力量"，对番茄召唤物与变形番茄同生效，可叠加；ids_power 条目无 holder 不被重算跳过——存量 bug 修复）**；scope="form" 绑定来源式神当前形态、形态离场移除（`_destroy_form` 同路径）；scope=form 登记时持有者当前生命按新上限回满；动态上限增加时当前生命同步增加本轮净增量（直改而非治疗，稳定刷新不重复增加），降低时钳当前生命（不触发事件） | ✅ |
| 抽牌替换 | `draw_cancel_once`（PlayerState.ext）/ `deck_top_pick`（动作） | 明心（全卡盘点(13)）：在场形态能力于己方回合开始（on_turn_start、条件 deck_ge:1）**先**授予牌手一次性旗标 `ext["draw_cancel_once"]`（己方回合开始清除）**再**检视牌库顶 3 张选 1 置入手牌（choose 作答后洗牌库；牌库不足 3 张全部检视）；同回合"回合开始抽牌"在 `_draw_terminate` 被旗标终止并 pop 消费（终止在打空调判负之前；旗标授予成功即生效，无论抽牌时点牌库是否有牌） | ✅ |
| 战中调度 | `mulligan_hand`（动作）/ `mulligan_pick`（pending kind） | 调度控制者手牌至多 times 次：经 pending_choice 挂起，choose 作答（uid=手牌换该张——`_swap_hand_card` 核心与开局调度共用；uid 缺省/次数用尽提前结束并洗牌库、续跑挂起块）；`shuffle: false` 结束不洗牌（云游）；**强索通道 `auto=True`**：无交互——对 `target_side`（self/opponent）手牌按入手顺序（hand_seq 升序）取前 times 张候选自动逐张调度（`only_revealed=True` 仅"已展示"牌为候选），有实际调度才洗牌库 | ✅ |
| 空库燃烧 | `deck_out_burn`（觉醒牌 tags / PlayerState.ext） | 觉醒·书翁（全卡盘点(16)）：觉醒落点按觉醒牌 tags 把书翁座次写入牌手级永久旗标 `ext["deck_out_burn"]`（CLEAR_NEVER；唯一）。空库抽牌在 `_draw_terminate` 改为对敌方牌手造成 10 点伤害并终止该次抽牌事件，自己不判负；多抽空库整链只触发一次；伤害来源 = 书翁在场则书翁（只看式神是否在场）、否则无来源（被变形/永久替换/气绝照烧） | ✅ |
| 破甲保留 | `keep_enemy_fragile`（tags） | 觉醒·清姬：对方在场已觉醒且觉醒牌含此标记时，己方角色的破甲不在回合开始清除（护甲照常；`_fragile_kept_by_enemy`，扫描模式同 orb_store） | ✅ |
| 爆牌 | `hand_cap`（move_card 统一路径） | 移入手牌后超出手牌上限时该牌转而置入墓地——抽牌/生成/调度等所有进手路径共用（维护者定案） | ✅ |
| 先攻快照时机 | （`_battle_flow` 攻击时后重读） | 攻击方战斗关键字快照与动态身材缓存在"（被）攻击时"结算后重读——"攻击时获得[先攻]/[贯通]"类授予赶上本场战斗判定（原携带者火吻之蛇 2026-08 随 20191212 回退去先攻块，现无实卡携带，机制保留） | ✅ |
| 装配快照去重 | `_mat`（实例 mods 键） | `_materialize` 持久修饰快照记账上次合并值：同名卡回手/再次装配只补差值、不重复合并；快照键扩至 form_power_delta/form_health_delta，生成点统一快照（弹回配套） | ✅ |
| 半回合力量覆写 | `power_zero_turn`（ext 键，power_override scope="turn"） | 力量覆写半回合作用域：任一回合开始双方清除（min_health_turn 先例） | ✅ |
| 检索扩展 | `card_type` / `max_level` / `direct_play_power_ge` / `shuffle`（search_deck 参数） | card_type 限定卡牌主类型；max_level="target"：卡牌等级 ≤ 选择目标式神当前等级（"不高于该式神等级"）；direct_play_power_ge=n：选择目标式神存活且力量 ≥ n 时改为直接使用（不耗鬼火、play_from=deck、triggered=auto；目前仅支持形态牌直接结附给选择目标——森佑灵引"若该式神力量≥4且存活，改为直接使用"；置入手牌/直接使用前按生成点统一快照 _materialize）；shuffle=false 命中也不洗牌库（森佑灵引——raw 无"然后洗牌库"句，区别于花信风，维护者定案） | ✅ |
| 生成友方其他式神 | `shikigami="friendly_others"`（generate 参数） | 逐各其他己方式神（出战队列中除来源外，含 0 级/气绝——万象之书"其他己方式神"按出战队列全体取池，维护者定案）各随机生成一张其卡牌；generate `_spawn` 重构统一生成路径 | ✅ |
| 目标池与过滤扩展 | `friendly_combat` / `enemy_fragile_or_combat`（池）/ `power_le` / `has_fragile` / `highest_power`（TargetSpec 过滤键） | friendly_combat=己方战斗区式神；enemy_fragile_or_combat=敌方有破甲的在场式神或敌方战斗区式神（或关系——无往）；power_le=n 过滤力量 ≤ n、has_fragile 过滤持破甲者（spec_pool_refs 统一校验/展示——判官夺命/勾魂索）；highest_power=true 按力量最高过滤（读 eff_power，并列全保留交由 random 键均等取——惊鸿之舞"力量最高"项）；exclude_shikigami=<式神 id> 从池中排除指定式神（白骨之盾"其他友方式神"排除久次良本人）；prefer_alive=true=random 取样优先未气绝式神、不足再补气绝者（惊鸿之舞"优先赋予未气绝的己方式神"——在 resolve() 随机取样点实现，不收窄过滤池以保留回补，全卡盘点） | ✅ |
| 随机取样复用 / 气绝纳入 | `memo` / `include_defeated` / `include_defeated_kw`（TargetSpec 键） | memo=<key>：kind=all+random:n+memo 时同块后续步骤复用首次取样 refs（惊鸿之舞分支 13 力量与[贯通]落同一式神、分支 14 力量与生命落同一组——维护者定案）；include_defeated=true：friendly/enemy/any_shikigami 池纳入未离场气绝式神（惊鸿之舞分支 14"随机两名己方式神无论是否气绝"等无条件口径）；include_defeated_kw=true：樱花妖气绝入池门控（定案(2)——己方气绝 iff 在场 heal_defeated_countdown、敌方气绝 iff 在场 damage_defeated_countdown，choose 校验与 all/随机解析同口径、随机池每次重算；适用池另含 friendly_character/enemy_character/any_character）；`include_player`=true：friendly_injured 池追加受伤的己方牌手（"己方受伤角色"含牌手——答复(4)，落英缤纷羁绊） | ✅ |
| 任意状态目标池 | `any_state`（TargetSpec 扩展键） | friendly/enemy/any_shikigami 池放宽为"未离场即入池"——含气绝/未升级/濒死式神（裁决(4) 读心"选择一个敌方式神"不受升级/气绝限制）；在 refs 求值后、include_defeated 之前整体替换 | ✅ |
| 护甲/破甲目标过滤 | `shield_nonzero` / `strippable` / `perm_gain_positive`（TargetSpec 过滤键） | shield_nonzero=true：仅持有护甲或破甲的角色可选（骚声"移除一个角色上的护甲或破甲"）；strippable=true：醒转目标口径——己方持护甲**或**敌方持破甲的角色可选（妖怪屋的醒转"移除一个己方角色上的护甲或敌方角色上的破甲"）；perm_gain_positive=true：仅永久力量或生命修正至少一项严格为正的式神 | ✅ |
| 条件算子扩展 | `shikigami_has_form` / `card_transformed` / `combat_nonempty` | {shikigami_has_form: <式神id>}=控制者的式神（按数据 id）结附着形态；{card_transformed: <卡牌id>}=控制者持久 store 中该同名卡已"变为"；combat_nonempty 为 conditional_keywords 判定键（己方战斗区有人时获得关键字——闪烁"战斗区有式神时得[瞬发]"，engine:284 行，式神未出战不满足） | ✅ |
| 语境目标扩展 | `damaged_player`（TargetSpec context 键） | 事件中受到伤害的牌手（on_player_damaged payload 的 player 下标 → Ref；夺命"消灭受到判官战斗伤害的角色"的牌手分支） | ✅ |
| 数值键扩展 | `{"hand_count_half": "controller"}`（动态数值） | 效果归属玩家当前手牌数的一半（**向上取整**，全卡盘点(14)：墨染——执行时此牌已离手不计入，范围 0-12 对应伤害 0-6；判官"手牌数的一半"类 X） | ✅ |
| 牌手直接消灭 | destroy 动作 targets 可为牌手 Ref | 消灭牌手 = 直接获胜：牌手气绝、对局进入待结束（夺命增强变后"消灭受到判官战斗伤害的角色"的牌手分支；维护者定案） | ✅ |
| 延迟能力次数 | `uses`（delay_grant 参数） | 延迟能力可触发次数（默认 1；uses=99 表示回合内不限次） | ✅ |
| 生命增益钳制 | buff_health 负值 | 上限下调（负值，墨笔夺魂"降低生命"）：同步钳当前生命到新上限；上限降至 ≤0 时目标气绝（维护者定案） | ✅ |
| 战斗绑定临时触发 | `battle`（on_player_damaged payload 键） | 牌手伤害事件补战斗上下文键——战斗牌绑定注册的 temp_grants（uses 递减）对牌手伤害也生效 | ✅ |
| 幻境定向 op 组 | `field_op` / `summon_field` / `redirect_to_field` / `boost_change` / `field_rebound` / `draw_until` / `field_merge`（动作） | field_op：对幻境增减耐久/消灭/授关键字——side=self/enemy/any 可覆盖双方队列，pick=first/others/all/random/max_intensity/self_field/choose（choose 挂起 `field_pick` 交互，按幻境实例作答），action=destroy/grant_keyword（残阳无影/星轨自毁/方圆之备授帷幕）；summon_field：效果直接召唤幻境——shikigami 限定、pick=random/all（按幻境牌**数据 id 升序**依次召唤，定案(15)）/choose（玩家交互选择——pending_choice kind="field_summon_pick"，选项>1 才挂起，作答键 choice=数据 id，残阳无影定案(2)）、intensity 覆写入场耐久（耐久取值链：指定值>卡牌标注值+实例 intensity_boost）；redirect_to_field：伤害改由幻境承受（"护甲计算后"批次**优先级 1**=改非伤害类，定案(7)）——无 max_amount 时完整伤害改为等量耐久降低、耐久不足也无溢出；**首个同名代受**（同名多个只由队列首个代受，定案(10)）、field_shikigami 定位控制者首个该式神幻境（竹取物语代受=首个她的幻境，定案(14)）、field_card 限定首个指定牌 id 幻境（永劫轮回②按伤害类别分代：新月非战斗/日轮战斗）、max_amount 上限、min_amount 代受量下限、zero_original（上限截断仍令原伤害归零——竹取物语生成 min(5,原伤害量) 的耐久降低事件）；boost_change：on_before_field_intensity 可变 change 改量（月坠"获得耐久效果+2"）；field_rebound：幻境消灭前回手并失去该能力（荒海）；draw_until：抽至所抽牌等级总和 ≥n（血华散 level_sum_ge；20201126 版新参数 damage_per_draw=每抽一张对己方牌手造 N 伤、haste_per_draw=抽牌对应式神本回合获[迅捷]，均逐张随抽结算）；field_merge：辉夜姬叠加合并（定案(6)——挂 on_summon_field/on_ability_enter 能力块，保留队列最后一个她的幻境、耐久设置为总和、merge_abilities=true 时按幻境牌 id 去重合并能力块；合并后全部能力（含自身）固定按 10030301→10030304→10030305 登记，再消灭其余） | ✅ |
| 幻境配套参数 | `intensity_boost`（search_deck）/ `card_type`（discard_pick）/ `field_intensity`（repeat count/动态数值）/ `field_count`（动态数值） | search_deck pick=choose 经 pending_choice kind=search_deck_pick 按 uid 交互检索（单候选也挂起、无候选空过），intensity_boost 写 mods 耐久 +n 并显示在手牌卡图（五道难题）；discard_pick 按卡牌类型过滤交互弃牌候选，空候选不挂起并续跑（余辉）；动态数值 {"field_intensity": "self"}=来源幻境当前耐久（星轨投射、星陨重复次数）、{"field_count": "controller"}=控制者幻境数（鲸骨·开、stat_aura field_count_stats——星辰之境每幻境 +1/+1） | ✅ |
| 己方伤害口径 | `source_side: friendly` + 自伤 source=己方牌手自身 | 火照之路/彼岸归航/觉醒·彼岸花效果等对己方牌手的自伤以己方牌手自身为伤害来源（非 None），计入"己方式神/卡牌/牌手效果造成的伤害"链；ext `self_damage_taken` 记账——conditional_mods 算子 `self_damage_taken_ge` 打出装配时求值（死亡之花[增强]）；牌手受伤挂 `on_player_damaged`（payload player=下标）与式神受伤 `on_damage`（victim=Ref）区分 | ✅ |
| 幻境条件键 | `friendly_field` / `friendly_field_intensity_ge` / `hand_card_type` / `field_summon_distinct_ge` / `_le`（通用后缀） | {friendly_field: true}=控制者有任一在场幻境（曜断/鱼鳞之备门控、conditional_keywords 算子同名）；{friendly_field_intensity_ge: n 或 {ge, shikigami:"self"\|id}}=存在耐久 ≥n 的幻境（shikigami 限定所属式神——竹取物语"若辉夜姬的幻境耐久>=20"，定案(14)）；{hand_card_type: <主类型>}=手牌中有该主类型的牌（余辉 play_condition 使用前提，定案(9)）；{field_summon_distinct_ge: n 或 {count, shikigami:"self"\|id}}=本局召唤过的不同名幻境数（ext `field_summon_ids` 记账——觉醒·辉夜姬五幻境增强）；`_le` 后缀=事件 payload/控制者 ext 值 ≤n（黄泉花境 amount_le: -1"耐久降低时"，与既有 `_ge` 对偶）；幻境能力专用条件键 `field_self`（该幻境自身）/ `field_intensity_ge`（耐久 ≥n 才生效——"若此牌耐久>=10"系）；**步级专用键 `field_intensity_ge`**（执行器消费：读触发来源幻境 ctx.field 当前耐久，同块内多次判定共享首次判定快照（ctx.memo）——月坠"然后若耐久>=30"收窄判定，定案(13)）；conditional_keywords 算子 `deck_field_distinct_ge`=牌库不同名幻境牌数 ≥n（五道难题[瞬发]） | ✅ |
| 四相琉璃机制键 | `faction` / `friendly_all_faction` / `friendly_stat_max` / `faction_stats` / `card_faction` / `faction_use_count` / `source_faction` / `victim_faction` / `faction_relation` / `card_not_belongs_to` / `card_owner_has_keyword` / `damage_taken_game_ge` / `damage_taken_game_le` / `invocation_count_ge` / `transformed` / `transformed_not` / `assault_boosts_nonzero` | faction=TargetSpec 当前派系过滤（牌手滤除）；friendly_all_faction=己方全部未离场式神（含气绝/未升级）均为指定派系；friendly_stat_max={stat: power\|health}=己方未气绝者在双方未气绝式神中并列最大；faction_stats={faction=指定派系\|self（来源当前派系）, scope=friendly\|friendly_others\|any（双方）, alive?, include_defeated?, value=count\|power\|health}=派系统计；card_faction/faction_use_count=使用事件载荷与同名条件，表示所属式神当前派系/本回合第几张该派系牌；source_faction/victim_faction=事件来源/受伤者式神的当前派系；faction_relation={left, right, relation=same\|different}=两个事件 Ref 的派系关系，任一端非式神则不成立；战斗牌延迟条件事件提供 attacker/defender；card_not_belongs_to=事件牌不属于 self/指定式神；card_owner_has_keyword=所属式神实际座次持指定关键词；damage_taken_game_ge/le=持有者本局实际受伤阈值；invocation_count_ge={name, count}=持有者具名灵咒数量；transformed/transformed_not=气绝事件是否变形；assault_boosts_nonzero=出击加成力量/护甲 >0 或有关键词 | ✅ |
| 派系变更事件 | `change_faction` / `on_faction_changed` | change_faction{faction, random_other, permanent} 改变当前派系，permanent 同时改写永久派系；random_other 从四种有色派系中排除旧派系。仅实际改变发 insert 事件 {target, old, new, source}；同当前派系时 permanent 仍更新永久派系，形态进场本身不补发 | ✅ |
| 派系种数 | `{"faction_count": {"scope": "any"\|"friendly"}}` | 双方/己方未离场、已进场且未气绝式神的当前派系去重种数；支持伤害等 amount、draw.count 与 repeat.count，可配 base/per | ✅ |
| 四相琉璃通用动作 | `pre_battle_attack` / `remove_exclusive_cards` / `remove_keyword` / `pierce_damage` | pre_battle_attack=战斗牌在原战斗前发起独立攻击，可配置原目标气绝跳过原战斗、攻击者气绝继续时无牌力量；remove_exclusive_cards=将目标全区域专属牌移出游戏，except_ids 保留指定 id；remove_keyword=按类别移除一个同名关键词，all=true 清除全部类别全部实例；pierce_damage=令当前伤害事件获得[贯通] | ✅ |

**ext 约定键登记表**（少数卡专用数据不进 State 底层字段，统一收纳于 `ext`）。
键的**宿主与清除时机集中登记于 `core/registry.py` `EXT_KEYS`**（唯一事实来源；
引擎在己方/任一方回合开始、己方回合结束、气绝、形态离场等边界按登记表统一
自动清除（`Game._clear_ext`），有副作用的键挂清除钩子 `_ext_clear_<key>`；
新 ext 键必须先登记）：

| 键 | 载体 | 说明 |
|---|---|---|
| `countdown_history` | `PlayerState.ext` | 本局倒计时能力生效序列（归零生效后追加来源 id：基础=式神 id / 觉醒=觉醒牌 id / 形态=形态牌 id；大合奏、风韵雅乐用） |
| `recorded_card` | `ShikigamiState.ext` | 大天狗记录的法术牌数据 id（`set_countdown(record=True)` 写入；气绝丢失） |
| `feather_used_game` / `feather_used_turn` | `PlayerState.ext` | 黄金羽（tags 标记）牌使用计数：本局累计 / 本回合（己方回合开始清除；黄金羽动态免费与计数触发用） |
| `zhen_proc` | `ShikigamiState.ext` | 鸩 x：基础+觉醒倒计时能力生效合计（倒计时块内 bump_ext step 累加；气绝不清、跨气绝保留，觉醒后继续累加） |
| `turn_marks` | `PlayerState.ext` | "每回合合计一次"标记表（turn_mark 写入，任一回合开始双方清除；寂寥心象用） |
| `power_zero` | `ShikigamiState.ext` | 力量覆写标记（power_override 写入/解除；eff_power 覆写层——力量视为 0；形态离场/气绝清除；笨拙用） |
| `spell_echo` | `ShikigamiState.ext` | 法术回响序列登记（{sequence, cursor, triggered, once_key}；spell_echo 动作写入，己方回合开始清除；涅槃业火用） |
| `max_power` | `ShikigamiState.ext` | 本局历史最高力量（基础+永久+临时，不含战力；只增不减，跨气绝保留不重置——断臂"本局最高力量-当前力量"用；`Game._record_max_power` 在力量变化点更新，初始 = 基础力量） |
| `turn_power` | `ShikigamiState.ext` | 本回合临时力量增减记账（buff_power scope="turn" 累加写入；己方回合开始从 temp_power 扣减并清零；气绝时随临时修正直接清账，避免负增益复活后反向返还——武士之笛/鼓舞/梦中低语类） |
| `min_health_turn` | `ShikigamiState.ext` | 生命下限钳制标记（狂啸 bump_ext 置位；伤害"扣减生命"批次把生命保持在 ≥1；任一回合开始双方清除——半回合作用域） |
| `damage_taken_turn` | `ShikigamiState.ext` | 本回合所受伤害之和（伤害"扣减生命"处按实际伤害值累加；任一回合开始双方清除——百鬼夜行 X 用） |
| `damage_taken_game` | `ShikigamiState.ext` | 本局实际受伤累计（伤害"扣减生命"处按实际伤害值累加；跨气绝保留、本局不清除——怒目金刚增强阈值用） |
| `faction_card_use_turn` | `PlayerState.ext` | 按卡牌所属式神当前派系记录本回合使用数（使用前记账；任一回合开始双方清除——火取魔基础/觉醒能力用） |
| `faction_keyword_grants` | `ShikigamiState.ext` | 派系来源关键词账本：条目 {uid, keyword, cls, index}，uid 为来源当前形态实例，index 为同类别同名实例序号；实际切换或形态离场仅移除同 uid 对应实例，所有移除/消耗路径同步核销同一实际实例的来源记录 |
| `removal_counts_game` | `PlayerState.ext` | 本局实际移除账本：以来源式神当前数据 id 为键累计次数，跨气绝、座次变化与形态替换保留；`_note_target_removed` 唯一写入点，`{"removal_count": "self"}` 读取 |
| `lianmo_used_game` | `PlayerState.ext` | 本局'心身炼磨'（tags lianmo）使用计数（记账时机 = 预使用小步骤 `_emit_before_card_play`，全卡盘点(8)，无效化不计；心技一体 card_aura power_ext/shield_ext 数值通道读取） |
| `draw_cancel_once` | `PlayerState.ext` | 明心一次性终止旗标（全卡盘点(13)：形态能力 on_turn_start 授予；`_draw_terminate` 对回合开始抽牌 pop 消费并终止该次抽牌；己方回合开始清除） |
| `deck_out_burn` | `PlayerState.ext` | 觉醒·书翁牌手级永久旗标（全卡盘点(16)：值=书翁座次，觉醒落点按觉醒牌 tags 写入；空库抽牌改为对敌方牌手 10 点伤害并终止，书翁不在场则无来源照烧；CLEAR_NEVER 不清除） |
| `stat_auras` | `PlayerState.ext` | 动态身材光环注册表（stat_aura 动作登记，元素 {"kind", "scope", "holder"}；`_refresh_stat_auras` 读取点全量重算；scope="form" 条目形态离场移除——闻世/火吻之蛇；friendly_faction + scope="game" 条目以 source_id 定位来源，来源气绝暂停/复活恢复，只作用于其他在场同派系式神，once_key 按来源独立去重——四领主觉醒） |
| `dyn_power` / `dyn_health` | `ShikigamiState.ext` | 动态身材光环缓存通道（`_refresh_stat_auras` 重算写入；eff_power/max_health 读取时叠加——model.ShikigamiState；动态上限增加时当前生命同步增加本轮净增量，降低时钳当前生命；上限不大于 0 走气绝检查并抑制刷新重入） |
| `_aura_read_power` / `_aura_read_health` | `ShikigamiState.ext` | 不动点迭代期间的上一轮读取快照：本轮 dyn 从基础值重算时，条件经 overlay 读取上一轮结果；收敛、检出状态环或迭代耗尽即移除，不作为长期状态 |
| `power_zero_turn` | `ShikigamiState.ext` | 半回合力量覆写标记（power_override scope="turn" 置位；任一回合开始双方清除——min_health_turn 先例） |
| `dice_history` | `PlayerState.ext` | 骰子历史（list[int]，只记**最终有效骰点**——被重投覆盖的首投不计入；确定结果时追加；九莲宝灯去重数/增强算子读数） |
| `dice_six_count` | `PlayerState.ext` | 本局投出 6 次数（确定结果时同步维护；dice_six_ge 增强/萌即正义身材/这把算我赢增强读数） |
| `luck_success_game` / `luck_success_turn` | `PlayerState.ext` | 本局运势判定成功次数（按"一次判定"计；福满乾坤 play_condition 合计口径）/ 最近一次判定成功的回合号（青蛙瓷器光环读取：== 当前回合号则在场的青蛙瓷器 +2 力量） |
| `dice_force_six` / `dice_force_six_holder` | `PlayerState.ext` | 萌即正义：判定者级必 6 光环（set_dice_modifier mode=six 写；形态进场 on/离场 off）/ 持有者座次 [player, shikigami]（形态离场通道一并解除） |
| `dice_force_six_once` | `ShikigamiState.ext` | 来源级一次性必 6：下次以其为来源的判定首投必 6 并消耗（set_dice_modifier mode=six_once 写，投掷骰子时机 pop；机制保留，当前正式卡池无携带者） |
| `awaken_rebound` | `ShikigamiState.ext` | 变形期间实际发生觉醒换绑的标记（值为觉醒牌 id）：`_awaken_rebind` 写入变形物而非原快照；还原时消费并据其重绑倒计时，未标记的已觉醒普通还原仍恢复快照剩余倒计时 |
| `cost_mods` | `PlayerState.ext` | 手牌费用修正条目（cost_delta_player 登记 {"amount","turn","scope"}，回合号过期；`_effective_cost` 读取——幸运兔兔"敌方下回合手牌鬼火+1"） |
| `stuns` | `PlayerState.ext`（牌手） | 牌手眩晕条目（同 `ShikigamiState.stuns` 结构；式神眩晕为 State 字段非 ext；眩晕牌手不能使己方式神出击） |
| `yaohu_damage_count` | `PlayerState.ext` | 妖狐伤害计数：伤害流程按来源=妖狐时每次伤害事件 +1（`_account_yaohu_damage`；狂风刃卷增强 {yaohu_damage_count>=20} 读数） |
| `yaohu_dmg_bonus` | `ShikigamiState.ext` | 聚气：妖狐能力伤害永久 +1（bump_ext 写入，跨气绝保留、觉醒后继续累计；amount_ext + amount_ext_source="shikigami" 读取） |
| `transform_origin` / `transform_owner` | `ShikigamiState`（字段，非 ext） | 变形还原式神快照（State dump，不含本字段；被变形时写入，原式神该值非空则继承——连续变形还原到最初；解除时按快照还原当时状态）/ 变形物"所属式神" = 原式神 id（变形物不能使用原式神的任何牌——出牌校验拒绝；万象之书类按原式神取牌的挂读处） |
| 永久派系 | `perm_faction`（`ShikigamiState` 字段） | 式神进场时记录的永久派系（`faction` 属性=当前派系）；召唤物/变形物进场派系=来源式神 perm_faction（engine summon/_transform_shikigami） |
| `gen_replace` | `PlayerState.ext` | 生成替换钩子（{shikigami, to_type}；gen_replace 动作登记、generate 单点读取、重复登记覆盖——觉醒·番茄"她的非战斗牌改为随机战斗牌"） |
| `snowball_used_game` | `PlayerState.ext` | 本局从手牌使用'雪球'（tags snowball）计数（出牌统一记账 `_account_card_played`；流霰 repeat {"ext": ...} 读数） |
| `enemy_stunned_game` | `PlayerState.ext` | 本局敌方角色被[眩晕]累计次数（stun 动作每次实际施加时按受害者对方记账，不分眩晕来源、先于 on_stun 事件；雪融之时[增强] stat_aura kind=ext_power 读数） |
| `dealt_damage_turn` | `ShikigamiState.ext` | 本回合造成过伤害标记（伤害结算点 `_mark_dealt_damage_turn` 按来源式神记账；任一回合开始清除——半回合作用域；记仇 TargetSpec 过滤键同名读取） |
| `boost_flags` | `PlayerState.ext` | 鼓舞扩展旗标列表（条目 {kind: combat_card/no_consume/inspire_bonus, holder?, power?, shield?}；三 op 经 `_add_boost_flag` 登记；scope="form" 条目记 holder、形态离场经 `_destroy_form` 移除；不夜之舞/离殇之舞/觉醒·不知火） |
| `energy_assault` | `PlayerState.ext` | 能量出击旗标（{holder, cost}；energy_assault 动作登记，觉醒·镰鼬）：鬼火与出击次数都为 0 时持有者可耗能量出击（`_cmd_assault` 分支读取） |
| `energy_free_turn` | `PlayerState.ext` | 觉醒·日和坊免单名额：True 时下一次己方式神耗能量效果免单（`_spend_energy` 入口判定并消耗；每半回合重置——不分敌我回合） |
| `energy_life_substitute` | `ShikigamiState.ext` | 能量生命代偿提供者标记（引擎另硬编码日和坊 id 100205 基础能力）：**仅日和坊本人**支付能量不足时以其生命 1:1 代偿差额（直扣非伤害、代偿后须余 ≥1 生命；全卡盘点(12)收窄——其他己方角色不再代偿） |
| `move_count_turn` | `ShikigamiState.ext` | 本回合 [移动] 次数（`_enter_combat`/`_retreat` 进出各计一次；召唤物进场算、气绝离场不算；任一回合开始清除——半回合作用域；正义必胜 {ext: move_count_turn} 读取） |
| `form_death_play` | `PlayerState.ext` | 形态牌气绝使用旗标（{holder, energy}；form_death_play 动作登记，觉醒·小鹿男）：持有者气绝时其形态牌可用——耗 energy 能量、先复活再结附（觉醒常驻、跨气绝保留） |
| `burst_x` | `CardInstance.mods` | 爆能X 能量快照（energy_cost="all" 出牌时写入当前能量；步骤数值 {"burst_x": true} 读取，memo 同名键优先；本次结算后清除，弹回回手不残留） |
| `self_damage_taken` | `PlayerState.ext` | 本局受到过己方来源伤害标记/计数（己方来源对己方牌手造成伤害时引擎记账——含自伤 source=牌手自身；死亡之花 conditional_mods self_damage_taken_ge 读取） |
| `self_damage_taken_turn` | `PlayerState.ext` | 本回合受到过己方来源伤害标记（与上键同一记账点；任一回合开始双方清除；浴血条件[瞬发]读取） |
| `field_summon_ids` | `PlayerState.ext` | 本局召唤过的幻境数据 id 列表（_summon_field 记账；条件键 field_summon_distinct_ge 按去重数/所属式神读取——觉醒·辉夜姬"召唤五个不同幻境"） |
| `quest_clues_seen` | `PlayerState.ext` | 本局已获得过的'线索'数据 id 列表（pick_generate unique_ext 记账/剔除——觉醒·三目"（不可重复）"；CLEAR_NEVER 跨回合不清） |
| `drew_invocation_turn` | `PlayerState.ext` | 惊梦账本：本回合抽到过结附灵咒的牌的灵咒名列表（_proc_invocations_on_move 抽到触发时记账；任一回合开始清除——半回合作用域；enemy_drew_invocation 条件键/conditional_keywords 算子读取） |
| `intensity_boost` | `CardInstance.mods` | 检索入手的幻境耐久增量（search_deck intensity_boost 写入；召唤入场时加到初始耐久——五道难题 +5） |
| `disabled_abilities` / `extra_abilities` | `FieldState`（字段） | 幻境能力叠加合并：field_ability_stack 同名再召唤时新能力并入已有实体 extra_abilities、重复能力记入 disabled_abilities 去重（觉醒·辉夜姬"能力和耐久会叠加"；单实体结算口径暂定见 questions.md） |

## 增强与修饰（设计已定，部分已实现；见 `docs/enhance-design.md`）

| 中文 | 代码标识 | 说明 | 状态 |
|---|---|---|---|
| 卡牌触发器 | `triggers`（CardDef） | 卡面"增强"等的实现机制之一：游离触发块（when/condition/steps）；按作用域登记为 `TriggerEntry.kind="card_trigger"`，与其它来源共用统一登记顺序；事件只读取已登记条目，不扫描全库 | ✅ |
| 卡牌触发器作用域 | `trigger_scope`（EffectBlock） | `game`（默认）：首个游戏事件前按当前环境数据库每方、每卡 id、每块登记一次，同名牌共享 persistent 历史；`hand`/`deck`：按实际卡牌实例在进入对应区域时登记、离开时注销，同区重排不换序号，执行上下文 `ctx.card` 指向来源实例 | ✅ |
| 实时监测 | `monitors` / Monitor | 卡面"增强"等的实现机制之一：状态谓词 + 修饰，读取/打出装配时求值，不存储。主通道已落地——读取时谓词求值由 `conditional_keywords`（白刃得[瞬发]）承担、打出装配注入修饰由 `conditional_mods`（牙牙我们走/汤盆冲撞）承担；enhance-design.md 草案的 monitors 字段本体（amount_mult/pre_grants/temp_grants 通道）未采用/未实现 | ✅（主通道） |
| 即时装配 | `_materialize` | 打出时由"定义块 ⊕ 活跃修饰"装配本次实际效果（persistent 快照入实例 mods），用完即弃 | ✅ |
| 修饰 | `mods` | 实例级（`CardInstance.mods`：enhance 数值/keywords_add/cost_delta，mod_hand 写入的 playable_when_defeated/damage_boost/revive_haste，conditional_mods 可写入的 effect_piercing（该卡牌效果伤害显式贯通），及 random_enhance 写入的 form_power_delta/form_health_delta（`_attach_form` 结附时叠加形态身材）/revive_on_play（气绝中使用该形态先复活来源式神，`_play_form_card` 读取）/enhance_got（实例已获强化 key 去重表）等读取点键）与 (玩家, card_id) 级持久 store（`PlayerState.card_mods`，"本局游戏每……"类计数） | ✅ |
| 卡牌光环 | `card_auras` | 谓词匹配的卡牌获得关键词/不耗鬼火/数值加成（读取时求值，覆盖已有与新生成的牌）；scope 决定失效时机（"turn"=所属回合结束清除；**"form"=绑定来源式神当前形态、形态离场移除**——心技一体/心剑乱舞，气绝经 _destroy_form 同路径；连续型/属性型光环为扩展锚点）。谓词通道：shikigami（必）/ card_type / **card_id**（"此牌"自指——伺机）/ **turn**（"self"/"opponent" 限定回合方——伺机"敌方回合时此牌+2力量"）；**数值通道 power/shield 为战斗牌战力/一次性护甲加值，可叠加**（多次授予累加，与 keywords 的集合语义不同——刃影叠岚；combat_card_stats 读取时叠加）；**power_ext/shield_ext 数值改读 `PlayerState.ext[key]`**（心技一体"本局每使用过一张'心身炼磨'+1/+1"——出牌记账 lianmo_used_game，读取时求值；手牌数值显示已含光环 ext 通道——刃影叠岚同解）；**tag 谓词**（仅命中 tags 含该标记的牌——寒冬之心"你所有'雪球'"）；**damage_boost 卡牌效果伤害 +N 通道**（damage 动作读取时叠加，可叠加；爱意绵绵的 spell_damage 存量通道落地并统一参数名为 damage_boost）；**scope="game"** 本局游戏有效、不清除（寒冬之心类） | ✅ |
| 追加块 | `pre_grants` / `grants` | 可被监测/触发器按索引注入结算的候选效果块（前置/后置） | 🔧 |
| 临时触发 | `temp_grants` / `TempGrant` | 按 `controller` 登记到所属方统一注册表的临时触发；`uses` 默认 1，成功收集时递减并注销归零项，`null`/`None` 为不限次数、不递减；战斗牌携带者绑定该次战斗，战斗终止仍清除残留（如不祥之刃击杀抽牌） | ✅ |
| 写入目标 | `to`（hand/persistent/instance/turn） | 写入原语（add_mod）的修饰存储目标：手牌实例 / 持久 store / 来源实例自身（实例计数器，如风符·龙的目标数）/ 回合 store（turn 未实现，"本回合"类由 card_auras 覆盖） | ✅ |
| 数值叠加 | `{"enhance": true, "base": n}` | 步骤 amount 参数形式：base + 实例已装配 enhance（战斗牌战力/护甲提取处解析） | ✅ |
| 动态数值 | `{"shield_of"/"power_of"/"perm_power"/"ext"/"event"/"half_health_of"/"max_power_gap"/"fragile_of": ...}` | 步骤 amount 参数形式：以来源式神当前护甲 / eff_power / **使用时永久力量快照（{"perm_power": "self", "base": n}——崩山增强，山童的贯通不传导法术伤害）** / ext 计数（鸩 x）、事件 payload 数值（寂寥心象"等量"）、事件角色当前生命一半（毒之华，向下取整）、**历史峰值力量差值（{"max_power_gap": "self"} = max(0, ext["max_power"] - eff_power)——断臂"力量变为本局最大值"）**、**当前破甲量（{"fragile_of": "self"\|"source"} = 负 shield 绝对值——僵硬扑击"获得等同于自己破甲的力量"）**求值；**事件引用修饰（{"event": key, "cap": n} = min(事件值, n) 封顶——觉醒·铃鹿御前"等量的破甲（最大为3）"；"half": true = 事件值减半向下取整——光影"获得等同于一半伤害的生命"；cap 先截后减）**——尘刀按打出瞬间护甲快照战力（本次战斗中不变）、古尘之壁按护甲强化、援护按白狼力量造伤 | ✅ |
| 随机强化 | `random_enhance`（动作） | 默认 `selection="hand_same_id", dedupe="history", max_count=3`：控制者手牌同名卡各实例随机强化一次，按 `enhance_got` 独立计数与历史去重，tiers 支持 min/max 档位。`selection="current_card"` 只强化当前实例；`dedupe="own_keyword_history"` 只排除自身历史上已获得的强化，不看外来/当前关键词；`dedupe="current_keywords"` 按当前实际关键词去重且不设次数上限，池空只跳过随机项。写入 mods：keywords_add 集合并入 / form_power_delta/form_health_delta 累加 / 其余键直写（playable_when_defeated、revive_on_play 等开关）；当前实例已作为来源形态在场时，新关键词同步按形态授予记录授予持有者，离场照常撤销 | ✅ |
| 随机牌手监听 | `random_aura`（动作） | 从 options 随机赋予一项牌手级监听（豪焰四选一）：各项以 `{once_prefix}_{key}` 为 once_key 去重（全项都有空操作），rng.choice 后转调 player_aura | ✅ |
| 本回合增益通道 | `scope="turn"`（buff_power 参数）/ `turn_power`（ext 键） | 临时力量增益记账到 `ShikigamiState.ext["turn_power"]`，己方回合开始统一从 temp_power 扣减并清零（武士之笛/鼓舞类"本回合"；与 perm 互斥） | ✅ |
| 半回合增益通道 | `scope="half_turn"`（buff_power 参数）/ `turn_power_any`（ext 键） | 临时力量增益记账到 `ShikigamiState.ext["turn_power_any"]`，任一方下一回合开始统一从 temp_power 扣减并清零（净琉璃御前基础/觉醒"本回合"，双方各自回合独立计算） | ✅ |
| 本次战斗增减益通道 | `scope="battle"`（buff_power 参数）/ `_battle_temp_power`（引擎私有记账） | 一次性力量增减益按战斗 id 记账（bid→[(Ref, 数值)]），本次战斗终止点从 temp_power 反向核销（和气满满"攻击者减少等同此时力量的力量"——全卡盘点(12)；amount 支持动态数值 dict 逐目标求值，{power_of: "target"}=目标式神当前 eff_power） | ✅ |
| 身材修正来源账本 | `ShikigamiState.stat_mods` | 普通 buff_power/buff_health 的来源名称、原文、力量/生命数值与 perm/scope；只供详情展示，不参与数值计算。临时条目随气绝、reset_stats、回合或战斗作用域清除；详情按来源与作用域合并，攻击后到期强化复用 attack_buffs 的来源字段另列 | ✅ |
| 气绝事件扩展 | `in_combat` / `summon`（on_shikigami_defeated payload） | in_combat：气绝时是否在战斗区（清除 combat_index 前捕获；迁怒/罗生门"消灭敌方战斗区式神"条件）；summon：气绝者是否召唤物（罗生门"基础式神"= summon false 条件），均走条件迷你语言等值兜底 | ✅ |
| 指定式神过滤 | `shikigami`（TargetSpec kind=all 扩展键） | all 分支统一按数据 id 过滤式神（豪焰固定项 buff 茨木、羁绊伤酒吞类"指定式神"；池先取、id 后滤） | ✅ |
| 运势判定 | `luck_roll` / `luck_reroll`（动作） | `luck_roll`：步骤级 [运势X]（x 阈值；judge=self/opponent/both——both 双方各生成事件、当前回合玩家先、各自以自己视角结算 then；then 成功子步骤；force_x1_if 条件满足时阈值视为 1——立直，骰子照投照计）；骰点写 `ctx.memo["luck_dice"]` 供 amount_ctx 读取。`luck_reroll`：判定时（on_luck_judge）改写运势事件当前骰点，同一判定中每个来源能力至多一次、同样吃必 6 修饰（座敷童子） | ✅ |
| 运势门控 | `luck`（EffectBlock） | 触发式块的运势判定门控：`luck: X`（int）= 判定成功才结算块 steps；`luck: {"x": X, "on": "fail"}` = 判定失败才结算（家内安全/和气满满）；判定者默认控制者；并行入队/同步推进由引擎 `_run_luck_events` 负责 | ✅ |
| 运势事件 | `on_luck_judge` / `on_luck_success` / `on_luck_effect_after` | 判定时（即时，payload 含可变运势事件 dict luck——重投改写其骰点）/ 判定后（默认延时，成功才发；觉醒·妖狐用 `timing: insert` 插入；翻倍标记下各 handler 追加一次，排除翻倍提供者自身能力与响应/临时触发）/ 生效后（延时，预留）。视觉 `luck_result` 带 `on_fail`：成功生效只显示大吉、失败生效只显示大凶；同批重投动画按首骰→重投→第二骰连续排列。时机序列见 rules.md 第二十七章 | ✅ |
| 直接获胜 | `win_game`（动作） | 目标牌手获得本局游戏胜利（target=self=控制者胜）：`_set_pending_end(loser=对方)` 走待结束流程，非气绝判负（这把算我赢增强变后） | ✅ |
| 逐次随机伤害 | `repeat_random_damage`（动作） | 逐次在 pool 随机 1 名造成 amount 点伤害、插入结算、每次重新求值目标池（无羁风弹；pool="all_other_shikigami"=双方未气绝式神中**仅豁免施放者妖狐**（按来源座次）——敌方妖狐可被选中，施放者在事件中被变形后新实体 id 非妖狐、回到目标池，全卡盘点(14) 修正）：停止条件其一——满 max 次 / 有角色（牌手）生命≤0 / stop_on_defeat=True 时任一式神气绝（**含延时气绝**：濒死/生命≤0 标记在伤害落地时即置位、气绝事件延后生成的情形同样命中）；多次重复是一段连续效果，触发式能力由事件队列在整牌结算完后统一排水 | ✅ |
| 再次使用本牌 | `reuse_card`（动作） | 法术→凭空自动使用管线同目标重结算（实例标记 `_reused` 防自循环，恰好两次——叠风斩）；照常 emit on_card_played（triggered=auto，可再触发"使用牌时"能力）。（转运的延时复用已改走 auto_use delayed 通道，见「凭空自动使用」行） | ✅ |
| 复仇复制 | `echo_event_card`（动作） | 读事件中被用的卡牌，以**监听控制者**身份凭空复制使用（不耗火、不做等级/目标合法性/[条件]检查；目标强制=施法者自身在场式神，中立牌/施法者离场/无 choose 目标则无目标使用）；用后进墓地，照常 emit on_card_played（play_from=void、triggered=auto、带 chosen 载荷）；帷幕再校验与一切卡牌使用一致（记仇；on_card_played payload 新增 `chosen` 字段配套） | ✅ |
| 条件回手 | `bounce_self`（动作） | 此牌结算完毕在墓地时移回手牌（与 rebound 同走 move_card 统一路径，超上限按爆牌转墓地）；配 step 级条件即"条件回手" | ✅ |
| 单元末延迟步骤与实例复制 | `defer_steps` / `generate(copy_instance, damage_boost)` | defer_steps 在登记时求值 Step 条件，并把 steps 延后到当前结算单元完成后执行；上下文快照目标/事件等输入，但保留原 CardInstance 引用，允许延迟强化并回手“此牌”。generate(copy_instance=true) 深复制来源 CardInstance（新 uid、保留 mods），damage_boost 在复制实例上累加。旧版蛇行击在破甲条件登记、整牌结算完成后令原实例伤害+1并回手，不生成复制 | ✅ |
| 选择目标归属/破甲条件 | `chosen_side` / `chosen_has_fragile`（条件键） | {chosen_side: friendly\|enemy\|any}=唯一选择目标为式神且归属匹配：事件条件读 on_card_played payload（记仇），Step 级条件读 ctx.chosen（灵力/樱落按敌我分派效果，无需拆多择）；{chosen_has_fragile: bool}=Step 级条件：卡牌选择目标中角色有/无破甲（chosen_stunned 先例） | ✅ |
| 牌手费用修正 | `cost_delta_player`（动作）/ `cost_mods`（ext 键） | 目标牌手的手牌费用 +amount（scope="next_turn"=下个回合，按回合号记账过期，仿 immunities；`_effective_cost` 读取——[不消耗鬼火]与回合内首张[瞬发]已归零不受影响，非手牌使用不走费用求值不受影响；幸运兔兔）；**`side="opponent"` 改作用于敌方牌手、`card_flag`（如 "revealed"）仅命中带对应实例标志的手牌、`scope="form"` 绑定来源形态、形态离场移除（心灵迷宫"敌方使用已展示的手牌额外耗 1 火"，仍在 cost>0 门内——瞬发/不耗火全免）** | ✅ |
| 倒计时力量复合 | `countdown_power_boost`（动作） | 山兔能力原子语义"倒计时-1 并 +1 力量"同段效果：气绝者只减复活倒计时（被本次归零复活者不追加力量）；存活者（含无倒计时能力的）倒计时 -1（归零走 `_countdown_zero`）并 +1 力量（perm=False 默认临时） | ✅ |
| 随机使用形态 | `random_play_form`（动作） | 目标各随机使用 1 张等级 ≤ 其当前等级的专属形态牌（凭空自动使用：`_play_form_card` + on_card_played(triggered=auto)，play_condition 同检）；无可用形态/气绝者跳过（鸿运当头） | ✅ |
| 骰子修饰 | `set_dice_modifier`（动作） | mode="six"：判定者级光环必 6，写控制者牌手 ext `dice_force_six`（记持有者座次 `dice_force_six_holder`，形态进场 on/离场 off——萌即正义）；mode="six_once"：来源级一次性修饰，写来源式神 ext `dice_force_six_once`，下次以其为来源的判定首投必 6 并消耗（当前正式卡池无携带者） | ✅ |
| 随机弃牌 | `discard_random`（动作） | 随机弃目标牌手 count 张手牌（rng.sample；targets 缺省回退控制者——转运）。与 `discard` 的顺序/谓词弃牌语义不同，故独立 op | ✅ |
| 眩晕施加 | `stun`（动作） | 目标角色获得眩晕条目（kind 默认 normal，记控制者回合号；lasting 持续眩晕已落地——`lasting`/`until_event` 参数见「持续眩晕施加」行）；式神条目存 `ShikigamiState.stuns`、牌手存 `PlayerState.ext["stuns"]`；门控与解除见 rules.md 第二十八章 | ✅ |
| 眩晕事件 | `on_stun` | 角色被眩晕后发出（即时时机 insert，payload {victim, source}；stun 施加点发出，同 on_shield_changed 变化点位置）——雪女"每回合一次，当你[眩晕]敌方式神时"挂点（每回合一次配 turn_mark 门控） | ✅ |
| 眩晕解除事件 | `on_stun_released` | 角色眩晕实际解除后发出（即时时机 insert，payload {target}）：普通眩晕己方回合结束批次移除、持续眩晕 until 解除两处发点（先全部移除再统一发点）；**气绝清除不算"解除"**不发点（全卡盘点(16)）——烟烟罗的分身同步眩晕挂点（summon inherit_stats 分身获得 until_event=[on_stun_released]、watch=来源式神的持续眩晕条目） | ✅ |
| 破甲转移 | `transfer_fragile`（动作） | 来源（式神或牌手，targets 缺省回退来源）当前破甲清零、目标获得等量破甲；目标可为敌方全体角色（每名全量——毒气喷泉）；腐坏直拳"确定攻击目标后转移"以战斗牌效果步表达 | ✅ |
| 破甲保留授予 | `keep_fragile`（动作） | 目标式神获得 `keep_fragile`（形态结附期间其破甲在己方回合开始不清除——肿胀体质；形态离场解除；见「属性与修正」破甲保留行） | ✅ |
| 眩晕条件算子 | `{字段_stunned}` / `chosen_stunned` / `combat_opponent_stunned` | {字段_stunned: bool}=事件中 Ref 所指角色（式神或牌手）是否眩晕；{chosen_stunned: bool}=卡牌选择目标（chosen）中有/无眩晕角色；{combat_opponent_stunned: bool}=能力持有者参与事件中的战斗且交战对方眩晕（双向——攻击方看被攻击者、被攻击方看攻击方，雪童子"与[眩晕]的敌方角色交战"类） | ✅ |
| 眩晕目标过滤 | `stunned`（TargetSpec 过滤键） | spec_pool_refs 按是否眩晕过滤角色目标（式神与牌手均可；崩雪"消灭一个[眩晕]的式神"类池）；**`exclude_victim`（过滤键）：kind=all 解析结果排除触发事件的 victim（胧月雪华斩"所有其他[眩晕]的敌方角色"，与 random_damage 同名参数同语义）** | ✅ |
| 眩晕存在性/计数读取 | `_enemy_stunned_count` / `{"enemy_stunned_count": true}`（动态数值键） | 敌方当前眩晕角色数（在场眩晕式神 + 眩晕牌手）的统一读取点——活局面量、眩晕解除即减：conditional_keywords 的 enemy_stunned_nonempty / stat_aura 的 enemy_stunned_exists / _step_amount 的 {"enemy_stunned_count": true}（霜天之织[增强]"每有一个便+1力量"，战力提取经 combat_card_stats 同源求值）共用 | ✅ |
| 临时触发次数 | `uses`（EffectBlock / TempGrant；temp_grants 块扩展键） | 临时触发可用次数：缺省 1=一次；`null`（Python `None`）=不限次数，不扣减也不因次数注销，仍受战斗结束等既有边界清除。成功收集时消耗次数，已生成的待执行快照不受注销影响；主动战斗与响应插入两路径同读 | ✅ |
| 式神 id 列表匹配 | `{字段_shikigami: [id, ...]}`（条件运算符） | 事件中 Ref 所指式神数据 id ∈ 列表（番茄召唤物/变形物双 id 共享的牌手光环条件；单 id int 与 "self" 形式沿用） | ✅ |
| 战斗作用域关键字授予 | `scope="battle"` / `scope="turn"`（grant_keyword 参数） | scope="battle"=战斗作用域条件授予：绑定当前战斗上下文，战斗终止点按实例移除（觉醒·雪童子"交战时获得[连击]"——效果步中的授予同样吃战斗作用域）；scope="turn"=授予方当回合结束移除（条目存玩家 `ext["turn_keyword_grants"]`，按授予时回合号比对——惊鸿之舞"所有己方式神本回合获得[帷幕]和[不屈]"；一次性关键字[不屈]被正常消耗后不到回合结束） | ✅ |
| 最终交战目标效果步 | `after_target=True`（主动战斗牌 Step 调度键） | 标记步不在使用前结算，而在响应、被攻击者重读与最终改换目标后执行；上下文以实际交战目标为 chosen、事件含 attacker/defender，同组步共享 memo（生食先剥实际目标护甲再获得等量护甲）；牌手交战可用 defender_kind 条件排除 | ✅ |
| 换牌 | `replace_cards` / `gen_replace`（动作） | replace_cards：把控制者 zones（默认手牌+牌库）中该式神的所有非 exclude_type 牌各随机替换为一张该式神的 to_type 牌（原牌入墓地、替换牌生成到原区域并统一快照，牌库有替换则洗一次牌库——觉醒·番茄③）；gen_replace：牌手永久生成替换钩子（登记 `PlayerState.ext["gen_replace"]` {shikigami, to_type}，generate 单点读取——之后生成该式神的非 to_type 牌时改为随机一张 to_type 牌，重复登记后者覆盖前者——觉醒·番茄④）；shikigami="self" 时变形物取其 transform_owner 原式神 id | ✅ |
| 雪球记账 | `snowball`（tags）/ `snowball_used_game` | 出牌统一记账：tags 含 snowball 的牌从手牌使用时 `PlayerState.ext["snowball_used_game"]` +1（本局累计不清；流霰 repeat {"ext": ...} 读数；寒冬之心 card_aura tag 谓词同用此标记） | ✅ |
| 变形 | `transform` / `untransform`（动作） | transform{into}：目标式神灵变为 kind=transform 变形物（原式神快照存 `transform_origin`，连续变形继承最初快照；未在场/濒死空操作）；untransform：按快照还原原式神当时状态（纸人/小纸人能力：己方回合结束变回）；`permanent`/`owner_combat` 永久变形通道已删——觉醒·番茄 10013108 迁移至「式神替换」replace（见下条） | ✅ |
| 式神替换 | `replace`（动作）/ `replace_owner`（ext 键）/ `kind="replace"` | replace{into}：目标式神被 kind=replace 替换物取代——继承座次/等级，无快照不还原（替换物气绝即气绝、复活仍为替换物）；`ext["replace_owner"]` 放行原式神全部卡牌（出牌校验）；派系=替换物 def faction；与原式神（召唤物）可同时在场（觉醒·番茄 10013108——维护者定案 4 点）。kind=replace 为评审⑤从 transform 拆出的独立实体类别（见「替换物」行） | ✅ |
| 击杀账本 | `kill_total` / `kill_by`（`PlayerState` 字段） | 规则评审⑩落地的全局击杀计数：`Game.check_defeated` 单点记账（气绝与消灭同口径、仅统计有来源的消灭）——`kill_total`=本局以己方角色为来源消灭的式神总数（含伤害转移等消灭己方式神，计入来源方）；`kill_by`=按来源式神**当前数据 id** 分桶的消灭数。读取通道：动态数值 `{"kill_count": {"shikigami": id}\|{"scope": "player"}, "per": n, "base": m}`（打出装配快照入 `card.mods["_kill"]`，禁锢之刀"每消灭过一个…+2力量"）与条件键 `{kill_count_ge: n}`（夺命门控）；`per` = 动态项总和倍率（base 不受倍率），通用叠加于任意动态数值形式 | ✅ |
| 委托条件账本 | `quest_counts` / `quest_progress` / `quest_count_ge` / `deck_names` | 三目委托机制（rules.md 第三十三章）：牌手级 12 种 kind 全局计数供日常委托与能力使用，跨区域有效；**紧急委托改用各手牌实例 `mods["quest_progress"]`，仅在手牌时累计、多张同步、不追溯**。{quest_count_ge: {kind, count}} 按上述归属读取；play 不限主动/响应/自动；offdeck_play=同名牌不在本局卡组（deck_names）；round=己方回合开始 +1；**多事多忙**（tags `quest_enemy`）把行为类敌方计数并入己方对应账本与紧急委托手牌实例，归属类不扩域 | ✅ |
| 委托视为达成 | `quest_done`（mods 键）/ `quest_complete`（动作）/ `quest_complete_pick`（pending_choice kind） | quest_complete{mode=choose\|random}：手牌中 tags 含 `urgent_quest` 且未标记的实例置 `mods["quest_done"]`——`_play_condition_met` 读取，[条件]使用前提视为满足（委托整理 choose 多张挂起交互 uid 作答 / 休暇 random；空候选空操作） | ✅ |
| 线索选择生成 | `pick_generate`（动作）/ `pick_generate`（pending_choice kind）/ `quest_clues_seen`（ext 键） | pick_generate{pool, unique_ext, zone}：从牌池选一张生成入手（generated=True）；unique_ext 剔除并记账控制者 ext 已见 id（觉醒·三目"（不可重复）"，CLEAR_NEVER）；多候选挂起交互（choice 作答数据 id），单候选直接生成，空候选空操作 | ✅ |
| 多段攻击 | `multi_strike`（动作）/ `_battle_strikes` | 二帚流"攻击5次"：战斗牌提取步 times 参数（响应插入使用路径作普通 step 登记当前战斗），交战阶段后追加 times-1 段依次单独结算（反击只一段与首段并行）；攻击者气绝/被攻击者气绝无贯通则后续段终止，贯通改打对方牌手；战斗终止点清除 | ✅ |
| 伤害覆写 | `override_damage`（动作） | 把伤害时点批次事件的伤害值直接改写为定值 to（二帚流"伤害改为1"；区别于 cap_damage 封顶不比较原值）；须挂 on_damage_start 等含 damage payload 的时点批次（该批次 payload 带 battle 键供战斗绑定 temp_grants 过滤） | ✅ |
| 战斗免疫全类别 | `kind`（battle_immunity 参数） | 缺省 combat_damage；kind=all = 免疫所有伤害（含效果伤害）仍限战斗作用域——`_effect_immune` 对携带 battle 键的条目按战斗 id 比对（nested 覆盖嵌套战斗），战斗外不免疫（二帚流） | ✅ |
| 今日委托每日替换 | `gen_weekday_quest`（tags）/ `WEEKDAY_GEN_REPLACE`（db/schema.py） | 日常委托本体不进入对局：构筑进牌库（setup.build_player）与 generate 生成（_spawn 钩子）时按当日星期替换为对应今日委托牌（周一=10040455…周日=10040461），替换产物 generated=True | ✅ |
| 气绝复活形态 | `revive_on_defeat`（tags） | 结附带此标记形态的式神气绝结算（含气绝后时机）完成后经 `_revive` 复活（平和猫又屋；形态已正常消灭） | ✅ |
| 光环子类型限定 | `subtype`（card_aura 参数） | 光环仅命中该子类型的牌（`_match_auras` 过滤；觉醒·三目"你的委托牌不消耗鬼火"= subtype: quest + cost_zero + scope=ability） | ✅ |
| 使用前提 | `play_condition`（CardDef）/ [条件]（卡面） | [条件] 使用前提：不满足则任何方式都不能使用——主动（`_cmd_play_card`）、响应（`_settle_response_card` 执行复查）、自动使用统一以条件迷你语言对控制者求值（事件载荷为空，用 dice_six_ge/luck_success_total_ge 等控制者 ext 算子；福满乾坤）；holder 键以卡牌所属式神当前座次为基准（回味 `holder_has_invocation`）；GUI 可用性置灰。[条件] 为卡面标记（text 内），不进 KEYWORDS 表 | ✅ |
| 运势条件算子 | `dice_six_ge` / `dice_distinct_ge` / `luck_success_total_ge` / `dice_below_x` | {dice_six_ge: n}=控制者投出 6 次数（ext dice_six_count）≥ n（送祝福/快来保护我增强）；{dice_distinct_ge: n}=dice_history 去重数 ≥ n（九莲宝灯动态身材同读数）；{luck_success_total_ge: n}=双方 luck_success_game 合计 ≥ n（福满乾坤 play_condition）；{dice_below_x: true}=运势判定时事件当前骰点 < 所需 X（"将失败"重投门控——觉醒座敷） | ✅ |
| 运势数值扩展 | `amount_ctx` / `amount_ext` / `amount_ext_source` / `amount_sign` | 伤害类（damage/random_damage/distribute_damage）与 buff 类（buff_power/buff_health）数值扩展：amount_ctx 累加效果上下文变量（luck_dice——骰子炸弹）；amount_ext 累加 ext 计数——默认读来源式神所属牌手 ext（谁还不听话 dice_six_count），amount_ext_source="shikigami" 改读来源式神 ext（聚气 yaohu_dmg_bonus）；amount_sign=-1 转 debuff（来打我呀减力量） | ✅ |
| 逐次随机分配 | `sequential`（random_damage 参数） | sequential=True：每次独立随机（有放回）、插入结算——逐次单独伤害队列（狂风刃卷）；默认保持并行无放回语义 | ✅ |
| 随机分支 | `random_branch`（动作） | branches=[{condition, steps}]：逐项求值 condition（复用条件迷你语言、事件上下文为触发事件、缺省/null 恒真），从通过者中均等随机一项执行其 steps；无满足分支空操作（惊鸿之舞"每个回合开始时，随机触发一个效果"——on_turn_start 无 condition，双方回合开始均触发） | ✅ |
| 磨牌 | `remove_deck`（动作） | 指定方牌库顶/底 N 张移入 exiled（移除游戏、不进墓地）：position=bottom（缺省）/top，count 支持 {"memo": key}；side=self/opponent（缺省 opponent），有选择目标时按 targets[0].player（孟婆基础能力/孟婆汤/天降之物/觉醒·孟婆）；memo="removed_card_type" 时每次调用先覆盖为 None，再写实际牌实例主类型，步级条件 `memo_card_type` 匹配该值，`memo_card_type_not=[...]` 要求实际类型不在列表且非空库 None（回味“其他”分支） | ✅ |
| 同名牌移除 | `purge_copies` / `purge_named_card`（动作） | purge_copies：指定数据 id 同名牌在指定方手牌+牌库的全部复制移入 exiled（card_id 缺省读事件 on_card_played 的 card_id——刚使用的那张已离手不在范围，side=event_player/opponent；在场同名实体不受影响——奈何桥头）；purge_named_card：忘忧的旋律两级交互（pending_choice kind="card_name"：先选敌方式神、再选其可构筑牌池中的一张牌名，作答键 choice）后移除 | ✅ |
| 交互弃牌 | `discard_pick`（动作） | 结算中交互弃牌（pending_choice kind="discard_pick"）：控制者从手牌选 count 张弃置；card_type 可按主类型过滤候选，连续选择沿用同一过滤；无候选不挂起并续跑后续步骤（意外之喜"弃一张牌"、余辉"弃一张幻境牌"） | ✅ |
| 伤害转移（转移链） | `grant_redirect` / `redirect_damage_to_self`（动作）/ `_DamageEvent.start` / `_DamageEvent.redirect_chain` / `ExecContext.ability_uid` | 2026-12 复核「转移链」统一语义：原伤害值 >0 时把原事件伤害改为 0，生成等量、同来源、同原因、同属性（**无[贯通]**，保留[吸血][暴击]等）的新伤害事件，跳过早期步骤从"护甲计算前0"（on_pre_shield_0 批次）开始，新事件结算后原事件因 0 终止（`start="pre_shield_0"`——穿刺/on_damage_start/贯通修正/double_damage 均不判定；`before_health_done` 继承扣减生命前执行状态，非贯通转移前未执行的暴击可翻倍一次，贯通已提前执行则不重复；免疫判定后移至护甲计算后优先级 3，新事件对最终受伤者照常判定（修正定案"免疫只看最终受伤者"）；事件生成点的伤害转化与气绝/濒死保护仍先行）。**转移链**：`redirect_chain` 记录本链已触发的转移能力实例身份（`ability_uid`：式神基础/觉醒/形态能力="shk:{pi}:{si}:{id(block)}"、TempGrant="grant:{seq}"、幻境能力块="field:{pi}:{下标}:{id(block)}"，其余通道按块对象身份兜底），每个转移能力在同一链上只执行一次、每次只单个触发（op 归零原事件→归零断点跳过后续 priority≥2 块）、新事件继承并延长链、并行伤害各自独立成链；转移新目标已濒死（延时气绝未结算）时原事件仍终止、新事件入口拦截不造成实际伤害。grant_redirect：授予"下一次将受到的伤害改由其牌手承受"，挂账 `ext["damage_redirects"]`（每层独立、多张可叠加，气绝清除），消耗式天然有界、不占链身份（血蝠之盾；式神自身屏障/免疫不随转移消耗，牌手护甲/破甲照常参与）。redirect_damage_to_self：挂 on_after_shield 批次**优先级 2**（「伤害目标转移」类）的式神能力块——"改由本能力持有者承受"（金刚经/无欲则刚已落地；受伤者匹配由能力 condition 负责） | ✅ |
| 护甲/破甲整值移除与归集 | `strip_shield` / `consolidate_shields`（动作） | strip_shield：目标角色（式神或牌手）护甲/破甲整值清零（按失去流程走 _change_shield 发 on_shield_changed），only="shield"/"fragile" 可限定方向；实际移除量合计写入块内暂存 `stripped_shield`，每个实际目标另计一次 `on_target_removed`（骚声/妖怪屋的醒转共用）；consolidate_shields：目标以外双方所有角色（在场式神+双方牌手）的护甲/破甲逐一清零、代数和加算到目标式神（正=护甲/负=破甲；目标自身原值不经移除——汇聚，维护者定案） | ✅ |
| 手牌转化 | `transform_hand_card`（动作） | 控制者手牌中所有 from_id 实例移入 exiled（原牌去向暂定——questions.md (11)），各生成一张 into_id 新实例入手并复制原实例修饰（shield_boost 等实例增强随牌转移；_mat 装配记账键不复制——觉醒·天井下口径） | ✅ |
| 卡牌触发器扩展 | `card_in_hand` / `card_position`（条件键）/ `shield_boost`（实例修饰键） | card_in_hand=true：CardDef.triggers 游离触发块门控——控制者手牌中须有本卡实例才触发（血怒/灵力[增强]；收集时剥除该键再求值其余条件）；`card_position: top`：`trigger_scope=deck` 的来源实例须为控制者当前实际牌库顶，按 uid 判定，非顶牌不进入执行队列；shield_boost：gain_shield 结算读取的卡牌实例增强（灵力/灵力之泉[增强]"此牌效果+1"——on_shield_changed reason="turn_start_clear" + gained=false + kind/target_side 定向双块记账，骚声按 stripped_shield memo 量写入两 id 手牌实例） | ✅ |
| 召唤身材覆写 | `stats_memo`（summon 参数） | 召唤物基础力量/生命覆写为块内暂存 ctx.memo[key] 的数值（妖怪屋的醒转"使其力量和生命等同于被移除的护甲或破甲"——基础值口径：复活后按该基础值保留、非一次性增益，维护者定案） | ✅ |
| 动态实例修饰 | `conditional_mods`（CardDef 字段）/ `exclusive_group` / `snapshot_form` / `_snapshot_form` | 装配点（打出付费后/效果结算前、生成入手——engine._materialize）按条目条件把 mods 键写入该实例：{"mods": {键: 值}, 条件键...}（条件迷你语言、控制者视角空事件求值）——牙牙我们走[增强] form_power_delta/form_health_delta 形态身材、汤盆冲撞[增强] double_damage（伤害结算"护甲计算前1"翻倍）、启示 effect_piercing（该次效果伤害显式贯通）。同 `exclusive_group` 条目每次装配互斥重选，先移除旧档再写入新档；`snapshot_form` 在形态结附前固化实时身材/关键词，`_snapshot_form` 记录上次写入值，默认每次使用先撤销旧快照再覆盖，`accumulate=True` 时力量/生命不回撤旧快照而累加 | ✅ |
| 月夜幻响动态数值 | `max_shield_or_fragile` / `countdown_holders` / `countdown_sum` / `negate`（_step_amount / repeat 键） | {"max_shield_or_fragile": true}=双方所有角色（在场式神+牌手）\|shield\| 最大值（遮雨"等同于场上最大护甲或破甲"）；{"countdown_holders": "friendly_others"}=控制者在场未气绝、当前持有倒计时能力的式神数（排除来源式神——突[增强]）；{"countdown_sum": true}=repeat count 动态——全队当前倒计时总和（岚"X为你所有式神当前[倒计时]总和"）；negate: true 与任意动态数值形式叠加、最终取负（突 {base: 2, countdown_holders, negate} / 觉醒·山风共享 {event: original, negate: true}） | ✅ |
| 击杀破甲判定前移 | `on_before_defeat` + `victim_has_fragile` / `source_side`（破碎之音用法） | 形态能力挂气绝前即时钩子（非响应牌）：伤害致死会先消耗破甲（天然不满足），仅直接消灭/气绝时仍持破甲者触发（破碎之音"每当你击杀有破甲的式神时，对其牌手造成3点伤害"——victim_has_fragile 判 victim 仍持破甲、source_side=friendly 判击杀来源为己方；引擎代理已验证两路径） | ✅ |
| 抽牌扩展 | `hand_to` / `side`（draw 参数） | count={"hand_to": n}：抽至手牌 n 张（福满乾坤"抽手牌直至十张"）；side="self"/"opponent"：改由指定方抽牌（依次对双方生效类） | ✅ |
| 鬼火获得扩展 | `side`（gain_orb 参数） | side="self"/"opponent"：改由指定方获得（福满乾坤依次对双方 +3 鬼火）；缺省控制者 | ✅ |
| 已展示 | `revealed`（mods 键）/ `reveal`（动作）/ `on_card_enter_hand`（事件） | 卡牌实例级状态（`CardInstance.mods["revealed"]`，本局保持、随实例——回库/墓地不清除；调度传递：换入牌失去、换出牌获得，`_swap_hand_card`）。reveal 四档（targets 忽略，作用于敌方手牌）：random=随机一张未展示 / shikigami=指定式神专属牌全部（协战归属 `_card_belongs_to` 口径；`shikigami="chosen"`=选择目标所指式神）/ all=全部 / event=触发事件 payload 的那张牌（入手被动挂点）。入手统一钩子 `_enter_hand`（抽牌/生成/检索/检视/调度换入一切路径）发 `on_card_enter_hand`（延时时机 queue，payload {player, uid, card}；起始手牌静默、爆牌转墓地不发）。可见性：GUI 按 hand_seq 列出敌方已展示手牌；GUI 敌方及调度手牌按 hand_seq 排列，常态己方仅显示按所属座次/等级/id/hand_seq 排序且不改写底层记录，已展示牌在原位置显示正面；联机 sanitize 对已展示卡放行真实内容，暗手牌仅保留稳定 uid/hand_seq 且 id=0、mods={}。机制细则见 rules.md 第二十九章 | ✅ |
| 使用已展示牌载荷 | `card_revealed`（on_card_played payload 键） | 被使用的牌在使用点是否具有"已展示"（读实例 mods）——{card_revealed: true} 匹配"使用已展示的手牌时"类触发（灵视/觉醒·觉） | ✅ |
| 本回合伤害过滤 | `dealt_damage_turn`（TargetSpec 过滤键 / ext 键） | 本回合造成过伤害的角色过滤（记仇"本回合造成过伤害的敌方式神"）：伤害结算点 `_mark_dealt_damage_turn` 按来源式神记账 `ShikigamiState.ext["dealt_damage_turn"]`，任一回合开始清除（半回合作用域）；spec_pool_refs 统一校验 | ✅ |
| 已展示计数 | `enemy_revealed_count`（动态数值键） | 敌方手牌中已展示牌计数（`_enemy_revealed_count`，引擎读取、活局面量）：三口径——`spell`=法术牌数（模仿+护甲）/ `other`=其他牌数（模仿+力量）/ `shikigami_of_chosen`=选择目标所指式神专属牌数（棒球炸弹增伤，协战归属同 _card_belongs_to）；`_step_amount` 签名加 chosen | ✅ |
| 能力进场事件 | `on_ability_enter` | 式神能力进场统一钩子（延时时机 queue，payload {player, shikigami, target: Ref}）：对局开始/升 1 级/复活/觉醒替换/变形与还原均经 `_register_ability_countdown` 发出——萤草"当你使用法术牌时…"改为能力光环前置门控 | ✅ |
| 幻境事件 | `on_summon_field` / `on_before_field_intensity` / `on_field_intensity_changed` / `on_before_field_destroy` / `on_field_destroyed` | 召唤幻境后（延时 {player, field（队列下标）, card_id, source, reason}——辉夜姬能力/[融合]挂点预留）/ 耐久变化前（即时，payload 含可变 change dict，监听者可改 change["amount"]——荒"月坠"）/ 耐久变化后（延时 {old, new, amount（实际变化量带符号）}，负量 clamp——黄泉花境）/ 消灭前（延时，触发时幻境仍在队列——不见岳各幻境）/ 消灭后（延时，发出时已出队，预留；报备口径：排在耐久变化后之后）。流程见 rules.md 第三十一章（英文键映射定稿：幻境=field、耐久=intensity、队首=field_front、内部 op=field_destroy；原 phantom/durability 命名均作废） | ✅ |
| 能力光环 | `scope="ability"` / `shikigami="any"`（card_aura 参数） | scope="ability"：光环挂能力持有者（同 form 作用域机制），气绝/变形/还原/消失/觉醒替换前经 `_clear_ability_card_auras` 统一清理；shikigami="any"：光环匹配任意所属式神的牌（存 None，`_match_auras` 通配——爱意绵绵全式神手牌通道） | ✅ |
| 倒计时复原 | `reset`（countdown_delta 参数） | 复原倒计时初值（countdown_initial）、不触发归零结算、无能力者空操作——疯魔琴心"使敌方式神的倒计时复原" | ✅ |
| 卡牌变换 | `transform_card`（动作） | 手牌按 card_id 原位变换为 into 指定新卡（count=1；无匹配空操作；新 uid + `_materialize` 快照，继承 mods 中实例标志） | ✅ |
| 召唤内嵌费用 | `orb_cost`（summon 参数） | 效果内嵌鬼火费用（坐下 20200227"额外消耗1点鬼火，召唤'番茄'"）：控制者剩余鬼火不足则本步空过（召唤失败，其余步骤照常）；足够则先支付（发 on_orb_changed，reason=summon_orb_cost）再召唤 | ✅ |
| 能量充能/支付 | `gain_energy` / `spend_energy`（动作） | gain_energy：目标式神能量 +amount（封顶 10；`emit_event=False` 抑制事件防自连锁——烟烟罗基础/觉醒"获得能量时再获得"）；spend_energy：目标式神支付 amount 能量，`gate: true` 时支付不足中止当前效果块（AbortBlock——祈晴/滋养/晴雨/同生共死"消耗X能量，……"门控）；均走 `engine._gain_energy`/`_spend_energy` 统一入口（日和坊本人生命代偿、觉醒·日和坊免单同通道） | ✅ |
| 能量获得事件 | `on_energy_gained` | 延时时机（queue），payload {player, target, old, new, amount}；每次获得能量即发出——已达上限照常发出、amount=0（体系只有"时"时机、无"后"时机，维护者定案）；`engine._gain_energy` 统一发出（回合开始充能/卡牌效果同路径） | ✅ |
| 爆能X 快照 | `burst_x`（card.mods 键 / 动态数值键） | 爆能X（`energy_cost: "all"`，消耗全部能量、0 能量不可选）出牌时把当前能量快照写入 `card.mods["burst_x"]`，步骤数值 `{"burst_x": true}` 读取（`memo["burst_x"]` 优先，供触发块转写）；本次结算后清除（弹回回手不残留） | ✅ |
| 移动（动作） | `move`（动作） | [移动]：目标式神战斗区↔准备区 toggle（复用 `_enter_combat`/`_retreat`；气绝/离场不行、眩晕不拦、召唤物退回即离场、尘缚锁定下移入静默无效）；`force=True` 可强制敌方式神入战斗区（羽迹），非强制敌方目标静默跳过；进出各计一次（`ext["move_count_turn"]`，半回合清除；召唤物进场算、气绝离场不算）；机制见 rules.md 第三十章 | ✅ |
| 鼓舞旗标 | `boost_on_combat_card` / `boost_no_consume` / `inspire_bonus`（动作）/ `boost_flags`（ext 键） | 玩家级出击加成旗标（`PlayerState.ext["boost_flags"]` 条目 {kind, holder?}，三 op 共用 `_add_boost_flag`）：combat_card=战斗牌攻击也获得并消耗出击加成（不夜之舞）；no_consume=出击加成不因攻击消耗（离殇之舞）；inspire_bonus{power,shield}=basic_boost 数值额外加算、可叠加（觉醒·不知火）；`scope="form"` 绑定来源形态、离场清除（`_destroy_form` 同路径），缺省永久 | ✅ |
| 出击/加成/身材重置 | `reset_assaults` / `clear_boosts` / `reset_stats`（动作） | reset_assaults：控制者出击次数恢复为 1（变化时 emit on_assaults_changed——真意之歌）；clear_boosts：清除目标牌手全部出击加成——**显式选牌手才生效、选式神空操作、无目标才回退控制者**（日出有曜 B，维护者定案单目标语义）；reset_stats：目标式神力量/生命变为基础值（清临时修正/攻击挂账/turn_power/战力，清护甲破甲，生命直设为变更后上限——非伤害/治疗事件；动态光环不动——日出有曜 A，牌手目标空操作） | ✅ |
| 能量出击 | `energy_assault`（动作）/ `energy_assault`（ext 键） | 登记玩家级旗标（{holder, cost}——觉醒·镰鼬 on_awakened）：该玩家鬼火与出击次数都为 0 时旗标持有者可消耗 cost 能量出击（`_cmd_assault` 支付管线分支，消耗经 `_spend_energy`——免单/代偿同通道） | ✅ |
| 形态气绝使用 | `form_death_play`（动作）/ `form_death_play`（ext 键） | 登记玩家级旗标（{holder, energy}——觉醒·小鹿男）：旗标持有者的形态牌在其气绝时可用，使用时消耗 energy 能量并**先复活**持有者再正常结附（`_cmd_play_card` 合法性/支付/复活管线；觉醒常驻玩家级旗标、跨气绝保留） | ✅ |
| 取消攻击 | `cancel_attack`（动作） | on_before_assault 响应时置事件 `cancel` 旗标，战斗流程在响应结算后检查并终止整场战斗（鸦羽疾走）；已支付鬼火/出击次数不退还（维护者定案）；非该时机静默跳过 | ✅ |
| 攻击替换 | `attack_replace`（动作） | on_before_assault 响应时置事件 `attack_replace` 旗标，战斗流程以"对两个随机不重复敌方角色的效果伤害（X=力量+战力含乏力）"替换先攻/交战阶段——无交战、不受反击，on_after_assault 照常发出（烬染不夜）；目标池可含牌手、伤害为**非战斗伤害**（能力造成、非法术——kind=effect，不触发[吸血]；均维护者定案） | ✅ |
| 交战改向 | `battle_retarget`（动作） | 登记到当前战斗上下文（`_battle_retarget`）：目标角色的交战伤害改向随机敌方角色（可含牌手）。默认延迟随机且排除原交战目标（声东击西）；`include_original=True` 包含原目标，`immediate=True` 在登记时按当时合法池随机并保存，多项按登记顺序应用（乱流同名叠加） | ✅ |
| 复制使用 | `use_card_copy`（动作） | 凭空生成指定牌复制并自动使用（爆能"{额外使用'三太郎之斧'}"类）：不耗鬼火/瞬发名额/出击次数（维护者定案）；法术按基础方式效果结算（`_auto_cast_copy` 共用助手）、战斗牌按基础方式走完整战斗流程（来源式神须在场）；用后入墓地、照常 emit on_card_played（void/auto）；链式"再额外使用"=并列多个 step | ✅ |
| 分身复制法术 | `mirror_spell`（动作） | 挂 on_card_played：复制持有者使用的法术牌并自动使用一次——**按原牌相同使用方式**（PlayMethod 透传，爆能方式复制照常支付/免单，爆能X时 X 按分身自身当前能量读、口径待裁决 questions.md）+ 继承原牌实例 mods/灵咒（`_auto_cast_copy` method/inherit_inst 参数）+ **觉醒牌可复制**（`_awaken_rebind` 完整换绑 + on_awakened + 属性队列；数据侧 subtype_not 排除已删，全卡盘点(9)(10)）；**主动/响应/自动使用均触发**（维护者定案；引擎 `mirror_copy` 标记防递归，复制自身不连锁）；choose 目标沿用原选（仍合法）否则随机重选（烟烟罗的分身） | ✅ |
| 召唤继承 | `inherit_stats` / `energy_ratio`（summon 参数） | inherit_stats：召唤物复制来源**全部当前身材**（eff_power/max_health/health 快照为静态永久修正——含持续性/光环增益与受伤不满生命，不进 dyn 缓存；**来源已气绝时改用基础+永久修正口径、满生命进场**——气绝不进墓地复活类口径，全卡盘点(16)；并照搬来源当前护甲 `shield`；来源带眩晕时分身获得 until_event=[on_stun_released]、watch=来源式神的持续眩晕条目——来源解除同步解除、气绝清除不同步；维护者定案，烟烟罗的分身）；energy_ratio：召唤物能量 = floor（来源能量 × 比例）（0.5） | ✅ |
| 治疗参数 | `full` / `overheal_power` / `overheal_shield`（heal 参数） | full=True：恢复至生命上限（走 Game.heal 管线，实际治疗量按损失计）；overheal_power / overheal_shield 把过量治疗按对应数值转化为力量/护甲，仍走既有治疗事件 | ✅ |
| 持续眩晕施加 | `lasting` / `until_event`（stun 参数） | lasting=True：持续眩晕条目（不随回合结束移除）；until_event=事件名列表：事件涉及看护式神（施加时来源，条目记 watch/watch_id）即经 `_release_lasting_stuns` 解除；`apply_seq`/`apply_uid` 记施加时点（emit_seq/卡牌 uid）防施加牌自身事件自解除（英雄无畏"直到鸦天狗使用牌、攻击或气绝"；气绝走现有清理）；条目结构见「关键词」眩晕行 | ✅ |
| 能量光环 | `energy_power` / `ids_energy_power`（stat_aura kind） | energy_power{divisor}：持有者每有 divisor 点能量 +1 力量（人多势众"镰鼬每有2能量便获得1力量"，scope=form）；ids_energy_power{ids,divisor}：ids 匹配实体每有 divisor 点能量 +1 力量（烟雾缭绕对分身，scope=form）；连续型读取时求值，同 stat_aura 既有通道 | ✅ |
| 形态要求光环 | `require_holder_form`（card_aura 参数） | 额外要求来源式神当前结附形态光环才生效（`_match_auras` 读取时动态判定——萤草 20200327"若萤草上有形态"）；scope=form/ability 清理同路径 | ✅ |
| 关键字目标过滤 | `keyword`（TargetSpec 过滤键） | 按是否持有指定关键字过滤式神目标（三类关键字列表多重集任一含即算——沐浴阳光/冬日暖阳"己方的[充能]式神"）；spec_pool_refs 统一校验 | ✅ |
| 无形态目标过滤 | `no_form`（TargetSpec 过滤键） | 仅未结附形态的式神（牌手滤除——今日委托·伍"消灭一个没有形态的式神"）；`_spec_filtered` 统一应用 | ✅ |
| 能量/形态条件键 | `holder_has_form` / `energy_ge` / `energy_free_available` / `pre_play_form`（条件运算符） | {holder_has_form: bool}=能力持有者当前是否结附形态（萤草 20200327）；{energy_ge: n}=能力持有者当前能量 ≥ n（阳炎响应"额外消耗3能量"门控）；{energy_free_available: bool}=持有者方本回合觉醒·日和坊免单名额未用（`Game._energy_free_available`——同生共死 any_of 析取"能量≥3 或免单名额在"，全卡盘点(17)）；{pre_play_form: bool}=on_card_played 新 payload——该牌使用前所属式神是否已结附形态（打出前快照：形态牌先结附后发事件，收集时求值的 holder_has_form 对该牌恒真）；同键亦可作形态牌**效果块 step 级条件**（`_play_form_card` 把打出前快照放进 ExecContext event——福寿双全抽牌步"若你结附着形态"只在使用时检查，全卡盘点(11)） | ✅ |
| 出击次数条件 | `assaults_left_ge` / `assaults_left_le`（条件运算符） | {assaults_left_ge: n} / {assaults_left_le: n}：控制者剩余出击次数 ≥/≤ n（真意之歌 20200423"若你出击次数大于0……否则……"两段 step 分流门控） | ✅ |
| 置入牌库位置 | `position`（generate 参数） | position="random"：生成牌随机插入牌库、**不洗牌**（"置入牌库"原版语义，维护者定案——同心协力"将一张此牌的复制置入你的牌库"）；缺省按 zone 既有语义（deck=库底） | ✅ |
| 幻境消灭 | `field_destroy`（动作） | **内部 op，数据不可用**：耐久 0 消灭流的待结算项——将幻境从所属牌手队列移除（能力同时失效）并发 `on_field_destroyed`（rules.md 第三十一章第四节） | ✅ |
| 形态切换 | `switch_form`（动作） | `into=<形态牌 id>`：目标式神旧形态走 _destroy_form 消灭流程（入墓、发离场事件），新形态凭空实例走 _attach_form 结附流程（身材覆盖、生命回满、发结附事件）——神木诅咒"使一个形态变成…"（配 TargetSpec `has_form` 过滤）与落英缤纷/晚樱之意"切换为…"（target=self）共用；目标未在场/无形态空操作 | ✅ |
| 结附期派系覆写 | `faction_override:<派系>`（形态牌 tags） | 结附期间 `ShikigamiState.faction` 临时改写（perm_faction 不动），形态离场经 _destroy_form 还原（诅咒之木"临时变为紫岩派系"）；_attach_form/_destroy_form 单点读写 | ✅ |
| 扎根 | `no_retreat`（形态牌 tags） | 己方回合开始时战斗区该式神不移回准备区（`_turn_start_schedule_retreat` 不登记移回；扎根） | ✅ |
| 气绝转化参数 | `allow_defeated` / `repeat_on_kill` / `repeat_on_revive`（damage/heal 参数） | allow_defeated：气绝（未离场、等级≥1）式神目标放行并转化——heal 改为气绝倒计时 -1（减到 ≤0 立即复活）、damage 改为 +1（均不再视为治疗/伤害、不发事件）；卡牌文本自带"（无论是否气绝）"授权通道（不分侧向），与来源伪关键字 heal_defeated_countdown（仅己方目标）/damage_defeated_countdown（仅敌方目标）并存——伪关键字通道按结算时能力在场判定（答复(3)）；气绝目标不进伤害/治疗管线（未授权拦截空过）且不计 repeat 新击杀；repeat_on_kill/repeat_on_revive：次数参数（int）——本步造成新气绝/引发复活即对原目标列表整体重复，至多 n 次（樱吹雪"重复此效果一次"=1；0928 起伤害池=enemy_shikigami、治疗池=friendly_shikigami 分侧向，伤害段全部重复完才进治疗段；上限 10 次防死循环） | ✅ |
| 逐目标动态数值 | `{"health_of"/"half_health_of": "target"}`（amount 通道） | _run_step 不做预解析、原样传字典由 damage op 逐目标求值（`_target_amount`）：按每个目标角色自身当前生命（一半向下取整——凋零之森"对他所有角色造成等同于他自身一半生命的伤害"）；`{"health_of": "self"}` 仍走 _step_amount 以来源式神当前生命求值（灾厄之花）；`{"orb": true}` amount 通道 = 控制者当前鬼火（汲取养分，与次数通道 orb 同义） | ✅ |
| 回合方目标池 | `active_character`（目标池） | 当前行动玩家的所有角色（在场式神+牌手）——目标侧随回合方而非效果控制者（凋零之森） | ✅ |
| 有形态目标过滤 | `has_form`（TargetSpec 过滤键） | 仅结附着形态的式神（牌手滤除——神木诅咒取对象口径）；`prefer_wounded`：候选中存在受伤（生命<上限）或气绝式神时收窄到该子集再交 random 均等取（晚樱之意"优先受伤或气绝式神"，气绝者入池需配 include_defeated_kw）；include_defeated/include_defeated_kw 同步纳入 choose 校验池（spec_pool_refs） | ✅ |
| 事件基础力量次数 | `{"event_base_power": key}`（repeat count 通道） | 触发事件 key 所指式神的当前基础力量（落英缤纷/晚樱之意"重复该式神基础力量的次数"，"该式神"= 复活/气绝事件角色；开始时一次性取值） | ✅ |

| 气绝可行动变形 | `defeat_into` / `defeat_origin` / `defeated_actionable` / `cannot_block` / `no_revive` / `permanent_haste` | 气绝后变指定 transform 实体，保留气绝倒计时并允许其出击/用牌；归零或效果复活统一还原。不能阻挡者被无目标攻击越过；禁止复活在还原前判定；永久迅捷不被消耗 | ✅ |
| 条件战斗关键字移除 | `conditional_remove_keywords` / `Game.card_target` | 条件命中时从战斗牌关键字集合移除，并在目标判定中抑制攻击者对应固有关键字（幽魂失去直击）；条件 hunt 动态生成 choose enemy_shikigami，主动出牌、usage_options 与 GUI 同源 | ✅ |
| 战斗气绝复用与历史条件 | `reuse_card(on_defeat=true)` / `_battle_defeated` / `battle_defeated` | 仅本次战斗实际发生新气绝才复用，起始气绝不计、复活不撤销；同实例重新结算战力/效果/使用事件，第二次不连锁。气绝时同步清理该角色临时力量挂账，避免终止点二次扣减。条件 `battle_defeated: self` 读取本战斗气绝历史，不受事件结算前已复活影响 | ✅ |
| 占卜 | `divine` / `on_divine` / `divine_bonus` / pending `divine` | 仅在来源方为当前行动玩家时打开；来源方检视目标牌库顶 N 张并逐张决定顶/底及同侧顺序，最终=置顶组+余牌+置底组。为敌方占卜仍来源方操作且仅其可见，实际检视实例记入该观察者的牌库知识。事件 count=实际数量，洞察之眼只增幅己方式神发动的占卜 | ✅ |
| 不重复效果选择 | `choose_once_effect` / `curse_used` / pending `effect_pick` / `set_max_health` | 由指定作答方从本局尚未选过的选项中选择；账本按玩家+选项 id 去重，全部用过后不挂起。生命上限设置只钳当前生命、不治疗；弃一半沿用向上取整 | ✅ |
| 卡牌区域效果 | `return_to_deck` / `hand_to_deck` / `destroy_deck_top_owner` / pending `hand_deck_pick` | 原牌回库并可洗牌及累积同名牌本局修饰；选择手牌置顶（空手跳过）；展示指定方顶牌并消灭其对应在场未气绝式神 | ✅ |
| 宵月灵咒 | `zero_orb_fast` / `consume_on_play` / `override_invocation` / `assault_invocation:<名>` | 0 火时持有者的牌瞬发、使用后移除；觉醒覆写可扩至己方全部式神牌。形态标记允许次数 0 时移除指定灵咒进行不耗火/次数的额外出击 | ✅ |
| 气绝快照结算 | `turn_start_defeated` / `prev_turn_start_defeated` / `reconcile_defeated_snapshot` | 每半回合开始、复活批次前轮换双方座次气绝快照；按上一快照消灭当时气绝者、复活当时未气绝者，0 级与离场除外；`destroy_side`/`revive_side` 支持 any/friendly/enemy，20210204 版月盈则亏分别为 enemy/friendly | ✅ |
| 耗火清空 | `clear_orb_on_spend`（幻境 tags） | 任一方场上有标记幻境时，任一牌手实际支付鬼火 >0 后清空付费方鬼火；0 火不触发，清空事件只发一次 | ✅ |
| 吉运缘结动态键 | `friendly_defeated_count` / `source_level` / `card_belongs_to` / `new` | 分别读取己方气绝式神数、来源式神等级（可配 per）、事件卡牌所属式神、事件新值等值条件（月食 new=1） | ✅ |
| 卡牌使用账本 | `card_use_turn` / `card_use_ge` / `card_use_count` / `turn_use_limit` | 按 id/tag 记录本回合实际使用次数，供条件、动态数值与每回合前 N 张卡牌光环；幸运钱币、天降横财与觉醒铁鼠共用 | ✅ |
| 限张自动使用 | `auto_use(limit, after_each)` / `bounce_self` | 从手牌按序自动使用至多 N 张并逐张执行后续步；硬币运势成功后由原实例从墓地回手 | ✅ |
| 实例限定卡牌光环 | `instance=True` / `card_uid`（card_aura） | 在既有光环谓词上进一步只命中登记时 `ctx.card` 的 uid，供手牌等作用域逐实例生效；要求来源卡牌实例存在，光环条目保存 `card_uid` | ✅ |
| 卡牌光环响应 | `card_aura(response=...)` | 向匹配手牌动态授予响应块；资格变化时同步登记/注销统一注册表条目，响应收集、复查、付火、空闲点名额与使用效果共用正常响应管线；来源离场即失效 | ✅ |
| 骰点修正与累计 | `set_dice_modifier(add_turn)` / `dice_bonus_turn` / `dice_total_ge` | 本回合最终骰点可叠加修正并封顶 6；累计只读取最终有效 `dice_history` 之和 | ✅ |
| 随机交战改向 | `battle_retarget(include_original,immediate)` | 当前战斗改随机攻击敌方角色；`include_original=true` 包含原目标，`immediate=true` 登记时立即随机并保存（乱流同名叠加依次应用），缺省延迟随机且排除原目标（声东击西） | ✅ |
| 牌库顶归属与展示 | `deck_top_(not_)belongs_to` / `move_deck_top` / `reveal_deck_top` | 判断顶牌是否属于指定式神（空库不成立）、顶牌置底、展示顶牌并把等级写入 memo | ✅ |
| 抽牌实例标记 | `drawn_turn` / `draw_index` / `last_drawn_belongs_to` / `last_drawn_card` | 记录实例抽到回合、当回合抽牌序号与最近实际抽牌归属，驱动抽到回合关键字、首抽攻击和抽后联动 | ✅ |

| 牌库顶自动使用 | `auto_use_deck_top(card_id)` | 仅顶牌 id 匹配时保留并展示原实例，移出牌库后免费使用法术/战斗牌；不耗鬼火、瞬发名额或出击次数，事件为 `play_from=deck`、`triggered=auto`。攻击时战斗牌插入当前战斗并可连续叠加；攻击后战斗牌待当前战斗终止后追加，不继承前段增益；伤害后交互完成后补发攻击后/战斗结束 | ✅ |
| 占卜回合瞬发 | `divine_count_turn` / `conditional_keywords(player_ext)` | 有效占卜按来源牌手记录本回合次数，任一回合开始清除；条件关键字可读控制者 `PlayerState.ext`，怨海唤声在有效占卜后本回合获得[瞬发]；占卜仅在控制者行动回合打开 | ✅ |
| 缘结双倍 | `bond_effect_times` / `card_target` | 牌手级本局倍率（默认 1，觉醒为 2），重复灵咒 `draw_trigger`、`on_invocation_drawn` 与形态联动，不重复物理抽牌/离库移除；事件上下文 `card_target` 指向所抽牌对应式神，允许气绝目标并识别变形/替换/气绝快照的原座次 | ✅ |
| 牌库结附增幅与灵咒抽牌 | `attach_deck_invocation(field_bonus)` / `draw(invocation)` | 显式牌库结附按每个同名在场幻境额外结附，手牌路径不读加成；抽牌 op 可从结附指定灵咒的牌中随机抽取，无候选不判空库 | ✅ |
| 手牌灵咒回库 | `attach_invocation(zone="hand",count)` / `return_to_deck(from_hand_invocation)` | 记录本次新结附的手牌 uid，回库只移动这些仍在手牌的原实例，避免误伤既有灵咒牌；最后统一洗牌 | ✅ |
| 双向式神切换 | `switch_shikigami` / `switch_origin` / `switch_back_count` | `reason=energy_defeat/countdown/effect/defeated`，支持能量气绝切白、倒计时恢复快照、效果切黑与白气绝还原；独立于普通变形快照，仅倒计时切回计数，双方共享眩晕/灵咒/等级/能量 | ✅ |
| 本局使用与复制 | `card_use_game` / `card_use_game_count` / `reuse_card(count)` / `energy_of` | 使用前记录全部主动/响应/自动使用，动态数值读取当前实例先前次数；复制次数可读 ext 并逐段检查攻击者气绝/对局结束；`energy_of` 读取来源式神当前能量 | ✅ |
| 整局卡牌转化 | `transform_card(game_wide=True)` / `card_transforms` | 本局同名卡覆盖当前所有区域及后续移动/生成/复制，保留 uid 与实例修饰；当前使用事件仍按原卡定义完成 | ✅ |
| 形态牌手光环 | `player_aura(scope="form")` | 保留来源 Ref 并随当前形态最终离场清除；黑白切换保留，效果切黑丢弃形态快照时同步清理；配 `once_key` 可防重复结附叠加 | ✅ |
| 事件继承自动使用 | `auto_use(inherit_event=True)` | 凭空生成牌的效果上下文继承触发事件，可由 `{event: amount}` 读取本次伤害等数值 | ✅ |
| 牌库知识 | `Game._deck_knowledge` / `Game.deck_info(viewer,target)` / `Game.shuffle_deck` | 按观察者记录实际占卜检视的实例 uid；分组按当前牌库顺序返回已知卡位置与纯卡背区间，非洗牌移动保留、统一洗牌清除全部观察者知识；不进入公开 GameState | ✅ |
| 牌库详情弹窗 | `DeckInfoDialog` / 服务端 `deck_info` | 热坐/联机右键牌库共用：已知大卡图与实际序号、连续未知区间卡背、左下灵咒计数；联机广播与重连按接收者生成，未知牌不泄露 id/uid，已知卡也只下发 `{uid,id}` 而不泄露实例修饰 | ✅ |

## DIY 本地扩展注册

| 术语 | 键 / API | 含义 |
|---|---|---|
| DIY 运行时 | `diy.runtime.load_database` / `discover_extensions` | 自动发现包级/式神级可信机制与事件，分别加载后合并正式/DIY 数据并跨来源查重；默认含 `~/.bwpro/diy/own/` 自有内容，支持额外可信工作区与环境日期；EXE 不内置 DIY 数据 |
| 制作元数据 | `ShikigamiDef.author` / 顶层 `author` | 可选作者标识，不参与结算、不进入版本快照；最新与指定日期解析均保留 |
| 扩展注册 | `register_action` / `register_pool` / `register_condition` / `register_stat_aura` / `register_event` | 同一实现重复注册幂等；同名不同实现或事件时机冲突报错。条件名同步进入 `CONDITION_KEYS`，事件默认时机进入 `EVENT_TIMING` |
| 攻击目标改写 | `victim_override`（on_before_assault 可变标记） | 在（被）攻击时把本次战斗的被攻击者改为指定 Ref；改写后按有目标战斗处理，不再随战斗区重读原目标 |
| 形态作用域关键字 | `grant_keyword(scope="form", cls=...)` | 授予目标当前形态期间的关键字，可覆盖天然持久性类别；形态离场按实例移除 |
| 派系来源关键字 | `grant_keyword(scope="faction")` | 来源须为目标当前形态；按形态 uid 记录授予实例，实际切换或形态离场只撤销该来源旧关键词，不影响其他来源同名实例；一次性消耗同步清账 |
| 块内计数重复 | `repeat(count={"memo": key})` | 按当前效果块 `ctx.memo[key]` 的实际计数重复子步骤，缺省 0 |
| 战斗区条件关键字 | `conditional_keywords` 的 `shikigami_in_combat` | 控制者指定数据 id 的式神当前在战斗区时授予对应卡牌关键字，与条件迷你语言同名算子同义 |
