# BWPro 原版动画引入实施计划

日期：2026-12-30

## 1. 目标与边界

将 BWPExtractor 已恢复的官方动画引入 BWPro，覆盖：

- 觉醒卡的 cut-in 动画；
- 形态牌、基础卡异画、觉醒卡异画的在场循环动画；
- 战斗区式神小卡的 `art_window` 固定视窗绘制；
- 用户显式确认的原版资源 ID → BWPro 式神/卡牌 ID 映射。

不自动猜测 ID、名称或卡牌类型，不把动画成功播放等同于资源内容匹配正确，不修改规则结算与现有动画时序。

## 2. 已确认现状

- BWPro 当前 `client/gui/cardart.py` 仅消费静态 `artwork.images[0].path`，没有通用动画资源加载器。
- 觉醒卡目前只有通用出牌动画，没有专用 cut-in 播放入口。
- 原版数字资源 ID 主要呈现“前三位式神 + 后两位资源类型”的结构：4–5 位 `00` 多为式神卡，其他编号多为专属牌，6–7 位多为异画，另有少量 8–9 位扩展形式。不得仅凭位数强制推断具体卡牌。
- BWPro 的 `100xxx` 式神 ID 与八位卡牌 ID 属于另一套编号，必须由用户通过映射文件确认。
- BWPExtractor 已生成 `output/bwpro-animations/`，其中包含 WebM、每项 `animation.json`、全局 `animations.js`、`index.html`、`id-map.json` 和 `reports/export.json`。`index.html` 可直接双击播放，不依赖本地服务器。

## 3. 资源与 ID 映射

### 3.1 资源目录

每个数字资源 ID 对应一个目录：

```text
bwpro-animations/
  index.html
  animations.js
  id-map.json
  28105/
    animation.json
    cutin.webm
    field.webm
```

`animation.json` 保存 `archive/atlas/skeleton/candidate/status`、track 名称、loop、fps 和 `source_rect`。`field` 另含 `target=art_window` 与 `fit=cover`。

后续由 BWPExtractor 在同目录增加 sprite sheet，BWPro 不需要视频解码依赖。视频继续用于人工预览，sprite sheet 用于正式播放。

### 3.2 用户映射文件

`id-map.json` 是用户配置，不是官方事实来源，不覆盖已有内容：

```json
{
  "28105": {
    "cutin": {"kind": "card", "id": null},
    "field": {"kind": "shikigami", "id": null},
    "card_art": {"kind": "card", "id": null}
  }
}
```

语义：

- `cutin`：使用觉醒卡时播放的一次性动画，目标为 `db.cards` 中的卡牌 ID。
- `field`：战斗区式神小卡的循环动画，目标为 `db.shikigami` 中的式神 ID。
- `card_art`：基础卡/觉醒卡异画在手牌和详情中的循环卡图，目标为 `db.cards` 中的卡牌 ID。
- `null` 为未确认，回退到当前静态卡图，不自动启用动画。

加载时校验目标 ID 存在性与类型；未知 ID、重复映射和类型冲突进入错误报告，不静默修正。多来源数字 ID 的重复项在导出报告中保留，不能自动合并。

## 4. 播放资源与缓存

### 4.1 新增 `client/gui/animated_art.py`

职责：

1. 读取并校验 `animation.json`。
2. 解析 sprite sheet 的帧尺寸、列数、帧数和 fps。
3. 提供 `frame_path(track, index)`，供现有 `entity_pixmap/card_pixmap` 继续按路径读取。
4. 提供 track 的循环方式、时长和固定 `source_rect`。
5. 管理资源版本、失效与未映射回退。

帧 PNG 缓存到 `~/.bwpro/animation-cache/<资源ID>/<track>/<index>.png`，按需原子生成，不在启动时枚举全部动画。sprite sheet 和帧矩形只初始化一次；QPixmap 仅在 GUI 线程创建。

### 4.2 播放调度

- 使用统一的 `QTimer` 按 fps 推进，不为每个部件创建独立视频进程。
- `cutin` 播完最后一帧后停止并移除临时图层；`field` 循环播放。
- 只更新当前活跃且可见的 AnimatedArt；隐藏、离开战斗区或停止交互时暂停，避免无意义重绘。
- 卡图 LRU 限制当前使用帧和 sprite sheet 数量，禁止把整套动画全部载入内存。
- 未命中映射、文件损坏或帧越界时回退静态卡图并记录，不影响对局。

## 5. 固定视窗与卡图合成

### 5.1 小卡内窗

继续使用 BWPDIY `layout.json` 的实际 `art_window` 和 `frame_center` 逻辑。`source_rect` 在所有帧保持不变，禁止按每帧 alpha 包围盒重新定位，避免人物漂移。

`fit=cover` 的计算：

1. `scale = max(window_width / frame_width, window_height / frame_height)`。
2. 按 scale 等比放大当前帧。
3. 以 frame_center 对应的原画中心为中心裁去溢出部分。
4. 将结果交给 `entity.render_entity`，由 BWPDIY 绘制卡框、等级、力量、生命等组件。

不能只把动画帧铺满整个小卡，否则卡框和数值会丢失。现有 `entity_pixmap` 继续负责完整小卡合成。

### 5.2 cut-in

在现有用牌动画入口增加可叠加的 cut-in 轨道：

- 仅当 `id-map.json` 将当前卡牌映射到 cutin 且当前为觉醒使用时启用。
- 使用独立居中大图/中央图层，按固定视窗播放一次，结束后移除。
- 不阻塞规则结算、目标选择或其他视觉事件；需要跳过时可立即结束临时图层。
- 无映射时保持现有通用出牌动画。

### 5.3 在场与异画卡图

- 战斗区形态按 `field` 映射刷新当前小卡，保持气绝、变形、回位等现有生命周期。
- 手牌和详情中的基础卡异画/觉醒卡异画按 `card_art` 映射循环刷新；没有映射时保持静态。
- 形态切换、衍生实体或 ID 改变时重新求值，不沿用旧映射。

## 6. 分阶段实施

### 阶段 A：导出与人工预览

- [x] WebM 导出与浏览器索引。
- [ ] 全部 saved+exact 导出及错误报告。
- [ ] 增加 sprite sheet 输出、帧清单和必要的尺寸校验。

### 阶段 B：BWPro 资源加载器

- [ ] 实现 `animated_art.py`、清单校验、帧 PNG 缓存、未映射回退。
- [ ] 增加 `BWP_ANIMATION_ROOT` 配置；默认使用外部目录，不把大体量动画打包进 EXE。
- [ ] 验证 `id-map.json` 不覆盖、未映射报告和版本失效。

### 阶段 C：在场动画

- [ ] 在战斗区小卡接入统一 `QTimer` 和 `entity_pixmap`。
- [ ] 完成 `art_window/cover/frame_center` 合成，保持原卡框组件。
- [ ] 验证暂停、切后台、离屏、变形和气绝生命周期。

### 阶段 D：觉醒 cut-in 与异画卡图

- [ ] 在觉醒用牌入口接入一次性 cut-in 图层。
- [ ] 在手牌和详情中接入 `card_art` 循环。
- [ ] 保留现有通用出牌动画作为回退，不改变规则事件顺序。

### 阶段 E：全量验收与文档

- [ ] 用 28105、25805 验证 cut-in 与在场动画。
- [ ] 验证至少一个背景/场景类动画和一个多部件人物动画。
- [ ] 更新 `docs/gui-design.md`、必要的 `docs/terminology.md` 与 `AGENTS.md` 进度说明。

## 7. 测试与验收

### 数据与映射

- `animation.json` schema、重复资源 ID、非数字 ID 跳过、未映射回退。
- 映射目标必须存在于 `db.cards` 或 `db.shikigami`；非法类型和未知 ID 必须显式报错。
- `id-map.json` 已有人工映射在重导出后保持不变。

### 画面与生命周期

- 固定视窗在整段动画中不漂移，cover 不拉伸，卡框组件不被覆盖。
- cut-in 单次结束并清理；field 循环；暂停/恢复不跳帧、不重复创建播放器。
- 形态切换、气绝、回位和离屏后没有陈旧帧或失控重绘。
- 检查人物、衣物、背景场景的部件边缘；发现异常时回退并记录，不把黑边修复当成内容匹配依据。

### 性能与资源

- 每帧不重新加载 sprite sheet，不重复合成无关卡图，后台线程不接触 QPixmap。
- 帧缓存和 QPixmap 缓存均有上限；长动画不造成持续内存增长。
- 全量 pytest、GUI offscreen 冒烟、真实播放与 FFmpeg 解码检查全部通过后才合并。

## 8. 当前不做

- 不自动推断 BWPro ID，不根据 ID 位数直接决定具体卡牌。
- 不把 WebM 直接嵌入 QGraphicsScene；正式播放统一使用 sprite sheet 帧缓存与 `QTimer`。
- 不在 BWPro 内重复实现 Spine 渲染，不在启动时预加载全部动画，不把大型动画目录打入 EXE。
