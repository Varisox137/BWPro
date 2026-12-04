---
name: qt-visual-regression
description: 验证 BWPro/PySide6 圆角、轮廓、遮挡、闪烁、卡图比例、弹窗布局和牌库几何。用于视觉回归与离屏截图复核。
---

# Qt Visual Regression

先读 `docs/gui-design.md` 和 `references/review-checklist.md`。按几何与状态、局部图像、人工离屏复核三级验证，不默认建立全屏像素基准。

1. 固定随机种子、主题和 `QT_QPA_PLATFORM=offscreen`，HOME、卡图缓存和卡组目录使用测试临时目录。
2. 优先断言坐标、尺寸、旋转、层级、可见性与重绘次数。
3. 需要像素证据时只比较角点、透明轮廓和关键局部，使用媒体读取工具查看修复前后及放大图。
4. 闪烁检查中间帧或间接重绘入口，不以最终静态画面代替复现。
5. 输入问题使用 QTest；只覆盖与问题相关的窗口比例、双方视角和卡牌状态。
6. 临时截图写入 `build/gui-probes/`。先确认稳定失败，再最小修复并重跑原场景。
