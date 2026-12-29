# DESKTOP — PySide6 / QML / Reader / Schema Renderer

## 1. 桌面端定位

QML 是交互与呈现层；Python Application API 是业务入口；PDF Reader 是只读文档会话，不承担保存修改的职责。用户通过阅读器发起操作时，只生成 Tool 请求或 Preview Request，不直接让 QML 调用 PDF 引擎写文件。

## 2. 技术基线

- `QGuiApplication` + `QQmlApplicationEngine`。
- Qt Quick Controls 做界面控件。
- Qt Quick PDF 用于阅读器基线验证。
- Python `QObject`/`QAbstractListModel` 作为模型桥接。
- QML 所有耗时数据通过异步模型/信号传入。

Qt Quick PDF 已提供 `PdfDocument`、`PdfMultiPageView`、`PdfPageImage`、`PdfSearchModel`、`PdfSelection`、`PdfBookmarkModel` 等组件，但它们是阅读器 building blocks，不等于完成一个商业级阅读器的所有产品交互。

## 3. QML / Python 边界

桥接模型只暴露稳定的 view data：

- `DocumentViewModel`：当前文档元信息、页数、加载状态。
- `PageThumbnailModel`：页码、缩略图 URL/cache key、尺寸、加载状态。
- `TaskListModel`：任务状态、进度、可执行动作。
- `ToolCatalogModel`：工具标题、分类、可用状态、禁用原因。
- `DependencyModel`：依赖状态、版本、健康信息。
- `FormStateModel`：参数值、验证错误和可见状态。

不要将 `QPdfDocument` 或 Python PDF handle 暴露给通用工具表单。QML 模型只在 GUI 线程修改；后台结果通过 queued signal / main-thread dispatcher 更新。

## 4. Schema-driven Form Renderer

### 4.1 明确不做什么

不在 QML 中实现完整 JSON Schema 解释器；不把任意 JSON Schema 自动转换成 UI；不允许 UI schema 注入可执行 QML 或任意组件路径。

### 4.2 Renderer 管线

```mermaid
flowchart LR
  P[Pydantic Model] --> JS[JSON Schema]
  US[Tool UI Schema] --> N[Validated UI Descriptor]
  JS --> V[Schema Validator]
  N --> R[QML Renderer Registry]
  V --> R
  R --> FORM[QML Form Components]
  FORM --> STATE[Form State]
  STATE --> INV[ToolInvoker]
```

QML renderer 按 `Control.scope` 找参数字段，再按字段 JSON Schema 类型和 `ui:widget` 注册表选择控件。UI Schema 不可引用未注册的 widget；不支持的 Schema 关键字应在工具注册验证时拒绝。

### 4.3 基础控件

| JSON Schema | 默认控件 | 复杂控件扩展 |
|---|---|---|
| string | TextField | file-picker / password-field / certificate-picker |
| integer/number | SpinBox/DoubleSpinBox | page-range-picker |
| boolean | Switch/CheckBox | — |
| enum | ComboBox | searchable selector |
| array | Repeater / ListEditor | file-list-picker / page-thumbnail-selector |
| object | Group | nested form |
| oneOf/anyOf | 明确的 variant selector | 复杂条件控件需专项实现 |

### 4.4 条件规则

Rule 只用于显示/隐藏/启用控件，不得作为安全授权逻辑。无效参数仍需 Pydantic/application validation 拒绝。UI 隐藏字段不代表用户无法在 CLI/MCP 提交字段。

### 4.5 表单连续操作

- 工具表单的文件选择可带入当前 Reader 文档，但用户需要看到完整路径/名称。
- 输出路径可预览实际生成文件名。
- 对批处理显示输入集合、跳过策略和冲突策略。
- 高风险操作的确认面板应展示影响范围、目标文件、输出位置和备份策略。
- 参数变更后显示验证错误，不能在提交后才报告本可本地发现的错误。

## 5. Reader 架构

### 5.1 组件

- `ReaderSessionManager`：打开/关闭文档会话。
- `ReaderViewModel`：页码、缩放、旋转、搜索等状态。
- `ThumbnailService`：异步缩略图请求、缓存与去重。
- `SearchController`：搜索请求与结果定位。
- `SelectionController`：文本选择结果。
- `BookmarkModel`：书签树。

### 5.2 渐进加载

- 首屏优先渲染当前页与附近页。
- GridView/ListView 只请求可见区域和有限预取窗口。
- 对 1000 页文档不启动时生成 1000 张缩略图。
- 渲染请求应有队列上限、优先级和取消机制。
- LRU key 至少包含 document fingerprint、page number、pixel dimensions、DPI、rotation、render mode。
- 缓存按总字节数预算而非固定图片数量；大图要考虑解码后内存。
- 文档关闭、文件变更和缓存版本变化时失效。

### 5.3 安全边界

Qt PDF reader 通常运行在桌面进程内，因此其解析崩溃可能影响应用主进程。M0 应做恶意/畸形样本验证并记录实际隔离能力；不能把 QML 组件存在理解为 parser 已沙箱化。若安全要求上升，可评估独立预览 helper process，但这会增加跨进程图像/选择/搜索同步成本。

### 5.4 性能验收

不要把“1000 页 60 FPS”作为不带样本定义的单一 KPI。定义标准样本组：页面尺寸、图片复杂度、字体、透明度、图层等；定义测量机器、DPI、GPU、刷新率、缓存冷热态。报告首屏时间、滚动掉帧、缩略图吞吐、内存峰值和后台任务竞争。

## 6. 任务 UI 与关闭策略

- 任务中心是 TaskStore 的只读投影。
- 进度用阶段信息和不确定进度状态；不要假装每个工具都能提供准确百分比。
- 关闭窗口策略为“继续后台运行 / 取消可取消任务 / 取消后退出”；commit/recovery 状态必须有明确提示。
- UI 不直接清理 staging，也不自行判定任务成功。

## 7. 视觉与可访问性

- QML 主题 tokens：颜色、间距、字体、圆角、交互状态统一集中管理。
- 确保键盘导航、焦点、屏幕阅读器可访问名称、缩放和高对比度。
- 页面范围与批量列表控件必须支持键盘操作。
- 高风险按钮不能仅靠颜色区分；配文描述具体影响。
