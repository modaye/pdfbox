# PDF Toolbox · UI/UX 2.0 重构契约

> 状态：P0 冻结、P1 已落地（2026-12-29）。本文件是界面重构的唯一契约来源；视觉可以迭代，信息架构与交互模板的变更必须回写本文件并同步测试。

## 1. 目标与原则

把界面从「功能调试台」（工具列表 + 阅读器 + 参数表单并排）重构为**专业桌面 PDF 工作平台**。

- **任务流优先，预览为上下文**：预览按任务出现，不永久占据主区域。
- **控件零自研，壳层自研**：控件基座使用 Qt 官方 Material 样式；只自研设计 token、组合件与工作区模板。
- **单一真源**：字段渲染由 `Pydantic v2 → JSON Schema 2020-12 + JSON Forms UI Schema` 驱动；任务级布局由 `InteractionProfile` 声明；两者都不进入执行语义。
- **执行内核不动**：`ToolInvoker / ToolRegistry / FileTransaction / TaskRunner / MCP / CLI` 与既有测试保持不变，UI 2.0 只重写界面壳、交互层与呈现模型。
- **规模可扩展**：新增工具只声明 `InteractionProfile` 并映射到已有模板，不新增独立页面。

## 2. 五区信息架构

顶部 48px 应用栏（品牌 / 当前文档 / 全局动作） + 左侧 72px 导航轨 + 内容区 + 底部状态栏。

| 区域 | 导航项 | 职责 | 阶段 |
|---|---|---|---|
| 01 工作台 | 工作台 | 拖放打开、最近文档、常用操作入口、最近任务 | P1 |
| 02 文档工作区 | 文档 | 阅读、页面导航/缩略图、页面多选、右键上下文操作 | P1 壳 / P2 重做 |
| 03 工具中心 | 工具 | 全部工具（分类/搜索/收藏/最近）+ 操作工作区（模板） | P1 |
| 04 批处理工作区 | 批处理 | 多文件队列、批量参数、输出规则、执行结果 | P4 |
| 05 任务中心 | 任务 | 运行中/完成/失败/历史/详情；全局抽屉 + 完整视图 | P1 抽屉 / P4 完整 |

导航项不是五个常驻面板，而是五个产品级目的地；一次只显示一个主区域。

## 3. 三个核心界面

### 3.1 工作台（启动首页）

- 顶部：搜索 / 设置（后续）。
- 中部：文件拖放区（点击或拖入打开 PDF）。
- 下方：常用操作卡片（合并、拆分、压缩、提取页面、删除页面、旋转、转文本、加密、校验、查看信息）。
- 再下方：最近文档与最近任务。
- 原则：用户不需要先理解有 294 个工具才能开始工作。

### 3.2 文档工作区（P1 复用现有阅读器，P2 重做）

- 顶部文档栏：文档标题、页码导航、缩放、搜索/书签、打开文件。
- 左侧：竖排页面缩略图（P2 虚拟化），支持页面多选。
- 中央：PDF 画布。
- 右侧上下文面板默认收起，按操作动态显示。
- 页面右键菜单（P2）：旋转、提取、删除、复制、插入、导出图片。

### 3.3 工具执行工作区（Operation Workspace）

- 左：工具库（分类、搜索、收藏/最近——P1 先分类+搜索）。
- 右：当前工具的工作区，由 `InteractionProfile.template` 选择模板；P1 所有工具先走 `simple_form` 通用模板（Schema 表单 + 结果面板），其余模板在 P3 按序实现。
- 结果面板：任务完成后显示产物（打开 / 在阅读器查看），失败显示稳定错误码与可读原因。

## 4. 八种交互模板

| 模板 | 适用工具 | 核心交互 | P1 状态 |
|---|---|---|---|
| `simple_form` | 元数据、加密、压缩、扁平化 | 参数配置 + 输出 | 已实现（通用兜底） |
| `page_selection` | 拆分、提取、删除、旋转、复制、插入 | 页面网格选择 + 参数 + 实时预览 | 待 P3 |
| `multi_file_queue` | 合并、批量处理 | 文件队列 + 排序 | 待 P3 |
| `visual_editor` | 水印、页码、印章、裁剪 | 画布预览 + 属性 | 待 P3 |
| `conversion` | PDF 转 Word/图片/文本 | 转换选项 + 结果检查 | 待 P3 |
| `recognition` | OCR、文本提取 | 识别配置 + 文档预览 | 待 P3 |
| `security_workflow` | 涂黑、签名、权限、加解密 | 风险提示 + 授权确认 | 待 P3 |
| `inspection` | 信息查看、结构校验 | 报告 + 结果详情 | 待 P3 |

未实现模板时统一回退到 `simple_form`，不得阻塞工具执行。

## 5. InteractionProfile 契约

定义在 `pdf-toolbox/src/pdf_toolbox/application/interaction.py`，作为 `ToolDefinition.interaction` 字段，注册时由 `validate_profile()` 校验。

| 字段 | 允许值 | 含义 |
|---|---|---|
| `template` | 上述 8 种 | 工作区模板 |
| `source_mode` | `single_pdf / multiple_pdf / document_or_none / none` | 输入来源 |
| `document_view` | `none / single / page_grid / file_queue / preview` | 文档区形态 |
| `selection_mode` | `none / pages / ordered_files / region / fields` | 选择方式 |
| `preview_mode` | `none / live / document_summary / result` | 预览方式 |
| `parameter_layout` | `inspector / inline / wizard` | 参数布局 |
| `output_mode` | `new_file / text / report` | 输出形态 |
| `result_presentation` | `artifact / report / comparison / text` | 结果呈现 |

规则：

1. 每个注册工具必须在 `PROFILES` 中有显式条目（测试强制）。
2. 模板只决定工作区布局，不改变工具参数模型、Operation 与 Engine。
3. 294 条清单的模板映射在 `pdf-toolbox/templates/TOOL_INTERACTION_MAP.csv`，由 `tools/sync_interaction_map.py` 生成；已注册工具以运行时 `InteractionProfile` 为准，测试保证 CSV 与运行时一致。
4. 新增工具顺序：参数模型 + Operation + `PROFILES[tool_id]` + 映射表同步 + 测试。

当前 15 个工具映射：

| 模板 | 工具 |
|---|---|
| `page_selection` | `pdf.rotate`、`pdf.split`、`pdf.extract`、`pdf.delete_pages`、`pdf.duplicate_pages`、`pdf.insert` |
| `multi_file_queue` | `pdf.merge` |
| `security_workflow` | `pdf.encrypt`、`pdf.decrypt` |
| `inspection` | `pdf.inspect`、`pdf.validate_structure` |
| `conversion` | `pdf.extract_text` |
| `simple_form` | `pdf.compress_lossless`、`pdf.fill_form`、`pdf.flatten_form` |

## 6. QML 目录结构（目标）

```text
desktop/qml/
├── main.qml                     # ApplicationWindow + AppShell
├── Toolbox/UI/Theme.qml         # 设计 token（单例）
├── shell/
│   ├── AppShell.qml             # 五区导航 + 全局状态
│   ├── NavigationRail.qml       # 左侧导航轨
│   ├── AppTopBar.qml            # 48px 应用栏
│   └── TaskDrawer.qml           # 全局任务抽屉
├── workbench/WorkbenchView.qml
├── document/
│   ├── DocumentWorkspace.qml
│   └── ReaderView.qml           # P2 重做
├── tools/
│   ├── ToolLibrary.qml
│   ├── OperationWorkspace.qml
│   └── templates/SimpleForm.qml
├── tasks/TaskCenterView.qml
├── batch/BatchPlaceholder.qml
└── components/                  # SectionCard / RiskChip / StatusPill / EmptyState / ToolListItem
```

## 7. 视觉与交互规范（Professional Modern）

- 主色：克制蓝 `#2563eb`；背景 `#f1f3f6`；画布 `#e6eaf0`；面板 `#ffffff`；边框弱化。
- 圆角 6–10px；系统字体优先；统一线性图标（后续引入开源线性图标集，不使用彩色图标底）。
- 密度 Balanced；窗口 1440×900 起，兼容 1280×800。
- 工具 ID、catalog ref 不直接暴露给普通用户（仅悬浮提示/详情）；风险标签只在 `medium` 以上显示，低风险不展示。
- 浅色优先，token 预留深色切换；深色模式 P5 启用。
- 动画仅用于状态过渡（≤120ms）。
- 快捷键规划（P5 实现）：`Ctrl+O` 打开、`Ctrl+F` 搜索、`Ctrl+Enter` 运行、`Esc` 取消/关闭抽屉、`PageUp/PageDown` 翻页。

## 8. 分阶段计划与验收门

| 阶段 | 交付 | 验收 |
|---|---|---|
| P0 | 本契约、InteractionProfile、294 映射表、契约测试 | `tests/test_ui_contract.py` 全绿，映射 294/294 |
| P1 | AppShell + 导航轨 + 工作台 + 工具中心/操作工作区（simple_form）+ 任务抽屉 + 状态栏 | 53+ 测试全绿；真实桌面截图；现有 15 工具全部可用 |
| P2 | 文档工作区重做：竖排缩略图、页面多选、右键菜单 | P-04 转 `[x]`，交互走查 |
| P3 | 模板：page_selection、multi_file_queue、security_workflow、inspection 等 | 每模板至少 2 个工具端到端通过 |
| P4 | 批处理工作区 + 完整任务中心（进度/取消/历史/失败恢复） | 并发与取消测试 |
| P5 | 视觉与交互冻结：图标、暗色、快捷键、响应式、视觉回归基线 | 视觉回归入库 |

## 9. 非目标

- 不重写 `ToolInvoker / FileTransaction / ToolRegistry / TaskRunner / MCP / CLI`。
- 不在 P1 一次性实现 8 种模板、批处理与深色模式。
- 不做正文级 PDF 编辑（沿用既有决策）。

## 10. 实施记录

| 阶段 | 状态 | 说明 |
|---|---|---|
| P0 | 完成（2026-12-29） | `application/interaction.py` 定义 `InteractionProfile` 与 15 个注册工具的显式 profile；`templates/TOOL_INTERACTION_MAP.csv` 覆盖 294/294；`tests/test_ui_contract.py` 5 项通过。 |
| P1 | 完成（2026-12-29） | 新壳 `shell/AppShell.qml`（顶栏 + 72px 导航轨 + StackLayout 五视图 + 状态栏 + 任务抽屉 + 全局 DropArea）；页面 `workbench/WorkbenchView.qml`、`tools/ToolLibrary.qml`、`tools/OperationWorkspace.qml`、`tools/templates/SimpleForm.qml`、`batch/BatchPlaceholder.qml`、`tasks/TaskCenterView.qml`、`views/ReaderView.qml`（沿用为文档工作区）；桥接层 `AppContext.view/setView`、`RecentDocumentsModel`、`TaskRunner.runningCount/last*`、`ToolCatalogModel` 模板角色。旧 `ToolPicker/SchemaForm/views/TaskCenter` 已删除。全量 61 项测试通过，真实窗口截图 7 张验证（`screenshots_p1/`）。 |

P1 期间修复的真实缺陷：
- 切换工具后已打开文档的 `source.path` 被清空，导致运行校验失败 → `AppContext.selectTool()` 在切换后重新应用文档预填。
- `TaskListModel` 缺少 `count` 导致「undefined 条记录」→ 增加 `count/countChanged`。
- 只读路径字段的 Material 浮动占位符与外部标签重叠 → 移除占位符，由字段标签与描述承担提示。

P1 视觉打磨（2026-12-29，用户走查反馈后）：
- 新增线性 SVG 图标集（`icons/` 共 18 个）与 `components/Icon.qml`（`MultiEffect` 着色），导航轨、常用操作、最近文档、最近任务、任务卡片、区块标题统一使用图标。
- 工作台：最近文档与最近任务改为上下堆叠的全宽卡片，解决并排卡片高度不一致的问题；文档行与任务行均为带图标、边框与悬浮态的独立行卡片。
- 工具中心：工具库与操作工作区改为圆角描边卡片并留出 16px 外间距；工作区内部 20px 内边距，标题区带图标与模板胶囊；表单字段高度压缩到 38px、内边距 12/6，底部操作栏改为卡片内的分隔线 + 右对齐按钮组。
- 任务卡片增加状态色图标块（成功/失败/运行中）。
