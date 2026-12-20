# 幻境队列与日志提取码行为设计

## 范围

依据 `gui_ref/幻境队列预览.png`，在对局双方牌手区域显示各自幻境队列。另移除服务端更新日志提取码后自动写入剪贴板的行为，日志仍照常打印提取码。

不修改 BWPDIY；直接复用其 `render_field_portrait`。

## 幻境渲染适配

在 `client/gui/cardart.py` 新增 `field_pixmap(field, db, *, library_dir=None, cache_dir=None, cache_context=None, height=None, image_only=False)` 薄适配入口：

- 从 `FieldState.card` 取得当前卡牌实例和定义，从 `field.intensity` 读取实时耐久。
- 复用现有卡图配置、独立 `portrait` 小图变换、实例外观、资源指纹和 Qt 图像转换。
- 调用 `render_field_portrait(lib, elements["duo_frame"], art_ref, intensity, elements["durability"], height=height)`，按请求高度原生重绘，不缩放普通大卡。
- 缓存身份至少包含卡牌 id、实例外观、卡图与布局指纹、耐久和请求高度；同状态复用，变化后失效。

## 场景布局

在 `BattleScene` 中以 `("field", player, index)` 管理队列图元：

- 队首高度初始为 128，后续均为 88，保持各自实际宽高比；根据离屏效果可微调统一常量。
- 己方队首位于牌手上方，后续从下往上；敌方队首位于牌手下方，后续从上往下。双方以牌手区域外沿为间距基准，右侧边界对齐。
- 队列顺序与引擎 `PlayerState.fields` 一致，index 0 永远是当前队首。
- 1–5 张均显示实际幻境；超过 5 张时只显示前四张，第五位使用菱形底和三个圆点的省略标记，不显示第五张及后续卡面。
- 状态同步增量创建、复用和删除图元，耐久或外观变化时重绘；本批不增加队列交互动画或点击行为。

## 日志提取码

服务端日志提取码更新仅记录 `[当前秒级时间]日志提取码更新：xxx`，不调用系统剪贴板，不改变提取码更新周期、鉴权或日志保留策略。

## 验证

- 合成/真实数据验证 BWPDIY 收到的耐久、卡图和外观参数。
- 离屏检查双方 0、1、5、6 张时的方向、尺寸、顺序和省略标记，并验证移除队首后后续图元前移。
- 运行受影响 GUI、服务端测试及必要的全量回归；检查无新增布局越界。
- 同步 `docs/gui-design.md`、服务端说明与相关测试。
