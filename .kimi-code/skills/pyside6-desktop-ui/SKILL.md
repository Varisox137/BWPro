---
name: pyside6-desktop-ui
description: 实现或审查 BWPro/PySide6 控件、弹窗、QSS、图元、拖拽、计时器及后台资源。用于桌面 UI 开发、布局修正与线程重入排查。
---

# PySide6 Desktop UI

先读 `docs/gui-design.md` 和 `references/project-conventions.md`，再查同类工作实现。不要套用网页 DOM/CSS 规范。

1. 修改前确定控件属于布局、QSS、图元、输入、计时器还是资源问题。
2. 按对应检查组审查隐藏占位、文本换行、透明背景、轮廓、鼠标抓取、重入与线程亲和性。
3. 优先复用项目现有控件和测试辅助，不新建平行框架。
4. 先补能证明原症状的失败测试，再做最小修改；真实输入使用 QTest。
5. 完成后同步 `docs/gui-design.md`，按影响范围运行相关测试，不凭代码审阅宣布完成。
