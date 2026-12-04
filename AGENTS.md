# AGENTS.md

## Git 约定

- commit 使用中文 conventional 格式（如 `feat(引擎): ...`、`docs(卡牌状态): ...`）。
- **每次 commit 后执行 `git push`**；失败（无网络/无远端权限等）不阻塞工作，向用户汇报结果即可。
- **发布保留策略**：GitHub 每个二级版本仅保留最新三级版本的 Release。本地每次打包后仅保留本次 ZIP 与对应 SHA-256，删除其他版本、旧式 EXE 及游离 SHA-256；GitHub Release 创建且全部资产上传成功后删除本地本次 SHA-256，失败或取消时保留。

## 测试

- 测试命令（Windows Git Bash 固定用法）：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m pytest -q`（`pyproject.toml` 默认 `-n 4` 并行；排查串行时序问题时追加 `-n 0`）
- 数据库校验：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.validate`（加卡后必跑；含 text 逐字=card_data_raw.md、式神/形态/觉醒/战斗/幻境角标逐版本一致、README 无卡名三项硬门禁）
- Windows 独立 GUI 构建：`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe scripts/build_exe.py`；内嵌 db/assets/library 与 BWPDIY 渲染代码，全局布局仍读 `~/.bwpdiy/layout.json`，构建后自动离屏冒烟；`build/`、`dist/`、`releases/` 不入库。
- **测试命名约定**：测试文件按机制/主题归组，测试函数以机制命名（如 `test_spell_echo_once_key_not_stackable`），不用式神/卡牌名命名；同一机制的多个卡牌用例合并进一个测试函数（式神/卡牌名只出现在 docstring、注释与常量中）。
- **不信子代理自报**：收尾的全量 pytest 与 db.validate 由主上下文亲自跑，不采信子代理汇报的数字；全绿才提交。

## 内容约定

- README 不出现具体式神/卡牌名（`docs/` 可以）；原版卡牌描述以 `card_data_raw.md` 为唯一事实来源，**任何 agent 不得修改 `card_data_raw.md` 内容**（含日期订正、标点、条目增删——发现不一致只在汇报/questions.md 中提出，由维护者本人修改）。
- **描述文本管线**：卡牌/式神新增或描述更新先在 `card_data_raw.md` 登记，再录入 yaml；yaml 的 `text` 字段严格等于 raw 对应条目引号内原文（逐字，含标点与引号），不重复身材/费用/等级等基础数据；式神/形态/觉醒/战斗/幻境角标也按 raw 各版本逐项对齐。`db.validate` 硬门禁自动逐版本比对（`db/rawtext.py`，含 README 不出现具体式神/卡牌名扫描，单字名豁免）。
- 机制未实现不进数据（关键字/op 未落地不写进 yaml）；schema 字段只增不改。
- **键登记约定**：效果块的条件键/目标过滤键/动态数值键/次数参数键必须先登记进 `core/registry.py` 白名单（loader 加载即校验，未登记报错）；`ShikigamiState.ext`/`PlayerState.ext` 新键必须登记进 `core/registry.py` `EXT_KEYS`（宿主+清除时机，边界自动清除由引擎 `_clear_ext` 统一执行），并在 docs/terminology.md 同步。
- **平衡性多版本**：yaml 顶层只保留 id/name/versions（式神另可有可选 `author` 制作元数据），规则数据全部在 `versions.history` 的版本快照中（每条 = date + 该版本全部完整数据，不按差量；首条 date = 发布日期；`best` 由维护者手动标记"历史最强"版本日期，仅元数据）。平衡调整 = 在 history 追加一条新日期完整快照，并把 best 按需改标；快照不得含 id/name，卡牌的 `shikigami` 由 id 推导注入、`cost` 默认 1，均不入数据。环境（at_date）解析与校验见 `db/versioning.py`，术语登记在 docs/terminology.md「平衡性版本 / 环境」。
- **WIP 式神**：仅基础数据/卡牌未齐的式神在式神 yaml 标 `wip: true`——构筑可选池（`client/deckbuilder.py available_shikigami`）与测试卡组（`db/test_data.py _pick_test_ids`）按此字段排除，不再按卡数推断。（当前 wip 式神 = 无——04 沧海刀鸣包 10 式神全部落地去标；05 吉运缘结包前 6 式神已随幽魂/占卜/宵月/幸运钱币/骰点修正/抽牌实例机制批落地，后续式神尚未建数据。）
- **未加入条目**：未加入游戏的式神/卡牌在 yaml 顶层标 `unreleased: true`（第四键，版本日期仅作占位哨兵）——loader 照常加载，环境解析（`db/versioning.py resolve_at_date`）、构筑池、`validate_deck`、局内生成/牌名池（generate/忘忧的旋律）均排除。当前对象：00 新手包 2 式神 8 卡 + raw 标记“未加入”的协战主牌/子卡 36 张。
- **数据目录约定**：正式 yaml 统一存放于 `db/<版本包编号>_<拼音>/<包内编号>_<式神拼音>/`（如 `db/01_jingdian/01_bailang/`），6 位式神 yaml 与其全部 8 位卡牌 yaml（专属/衍生/衍生物/作为主式神的协战牌本体）同目录；版本包编号→目录名登记在 `db/packs.py`，引入新包先登记；loader 递归收集、按有无 `card_type` 区分卡牌/式神定义。DIY 原创内容统一放在 `~/.bwpro/diy/own/<包id>_<主题>/`（EXE 不打包 DIY 数据），包级共享与式神级私有机制分别使用各层 `mechanisms.py`/`events.yaml`，由 `diy/runtime.py` 自动发现，不并入正式目录或中央清单；仓库 `diy/content/` 仅作开发示例与测试，联机下载内容只放 `~/.bwpro/diy/<包id>/<hash>/`。
- `AGENTS.md`、`questions.md`、`thoughts.txt` 为本地工作笔记（已 gitignore，不入库）。
- 较大规模更新（新式神/卡牌批次、机制落地、结构变化）后，同步更新各文档（docs/）与 README、各级 AGENTS 文件（进度数字、机制列表、约定变化）。
- **新机制与局内界面**：实现每种全新游戏机制时，若该机制需要新增局内界面元素（如幻境队列、灵咒角标、升级选择高亮等 GUI 展示），落地时主动提醒维护者。

## 输出约定（省 token）

- 汇报从简：不复述代码、不贴大段 diff/文件内容，只给结论、路径与关键决策。
- 编辑用 Edit 精准替换，不用 Write 整文件重写；写入后不冗余重读验证。
- 新增式神/卡牌 yaml 一律用脚手架生成骨架再补效果块（`PYTHONIOENCODING=utf-8 ./.venv/Scripts/python.exe -m db.scaffold -h` 查看用法），不手写整份 yaml。

## 项目技能

- `qt-animation-debugger`：动画时间线、队列和实际画面的三层取证；闪烁必须检查间接重绘。
- `qt-visual-regression`：几何/局部图像/人工离屏三级视觉验证，不默认使用全屏像素基准。
- `pyside6-desktop-ui`：布局、QSS、图元、输入、计时器和线程资源的控件实现规范。

临时探针与截图统一放 `build/gui-probes/`（不入库）。技能只指导调查与验收，实际修复仍须先复现、后修改、再验证。

## MCP 工具

- **Serena**（符号级代码导航）：查函数/类位置与签名优先用 `mcp__serena__find_symbol`/`get_symbols_overview`/`find_referencing_symbols`，避免整文件通读；大段符号替换可用其编辑工具，小改仍用内置 Edit。
- **codebase-memory**（语义代码图谱）：自然语言/语义查代码用 `mcp__codebase-memory__search_graph`/`search_code`/`trace_path`。**大批量代码改动后需重建索引**（`index_repository`，mode=full），否则结果是旧代码。
