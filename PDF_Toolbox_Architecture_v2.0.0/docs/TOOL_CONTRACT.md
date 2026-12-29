# TOOL CONTRACT — ToolSpec / Schema / UI / Result

## 1. 目标

所有用户入口共享一份工具契约，但不同入口可以有不同的交互和权限策略。契约的真源是 Python Tool Definition + Pydantic 参数模型；JSON Schema 是跨语言的输入契约投影；UI Schema 是可选的展示元数据。

## 2. Tool ID 与版本

使用稳定、语义化 ID，例如：

- `pdf.split`
- `pdf.merge`
- `pdf.rotate`
- `pdf.redact`
- `pdf.ocr`

原清单编号（如 P-02）仅作为 `catalog_ref` / traceability 字段保留，不作为长期公共 API ID。

每个定义包含：

- `id`：稳定标识。
- `version`：工具行为版本（SemVer）。
- `schema_version`：参数契约版本。
- `api_version`：ToolInvoker/ToolSpec 协议版本。
- `title` / `description` / `category` / `tags`。
- `params_model`：Pydantic v2 模型。
- `ui_schema`：UI 渲染指令，不参与执行语义。
- `operation_builder`：把已验证参数编译成 ExecutionPlan。
- `policy`：风险、写入、网络、确认要求。
- `requirements`：领域能力与资源要求。
- `result_schema`：结果结构版本。
- `test_refs` / `catalog_refs`：测试及原清单映射。

## 3. Pydantic 与 JSON Schema

推荐生成 JSON Schema Draft 2020-12，并进行额外 lint：

- `$schema` 固定为 `https://json-schema.org/draft/2020-12/schema`。
- `additionalProperties: false` 或等价严格模型配置，防止拼错参数被静默忽略。
- 字段必须有稳定 description；枚举必须有人类可读标签映射。
- `format` 不应被误认为自动校验。路径、文件存在性、密码、页面范围等仍需应用层验证。
- 不将 Pydantic 私有 Python 类型直接暴露为不受控的 JSON Schema 扩展。
- 发布时保存生成后的 Schema 快照，CI 对比 breaking changes。

MCP 默认 JSON Schema dialect 为 2020-12；仍需针对 MCP SDK 所支持的 JSON Schema 子集进行契约验证。复杂 Schema 不能因“本地 Pydantic 能解析”就认为 MCP 客户端都支持。

## 4. UI Schema 与 QML 自定义 renderer

JSON Forms 的设计启示是把 schema-driven form core 与具体 UI renderer 分离。官方 JSON Forms 的主要 renderer 绑定是 React、Angular、Vue；本项目应复用其**思想/有限结构约定**，而不是声称安装一个 JSON Forms 包就会获得 QML 控件。

首期支持的 UI Schema 子集：

- `VerticalLayout`
- `HorizontalLayout`
- `Group`
- `Categorization`（仅当确实需要多页/标签分组时）
- `Control`
- `Rule`（显示/隐藏条件）

自定义控件通过稳定注册名：

- `file-picker`
- `file-list-picker`
- `folder-picker`
- `page-range-picker`
- `page-thumbnail-selector`
- `output-target-picker`
- `password-field`
- `certificate-picker`
- `color-picker`
- `font-picker`

UI Schema 只能改变显示方式，不能改变参数含义、默认安全策略或授权结果。未知 widget 必须显示明确“不支持此界面控件”，不可静默退化为普通文本框。

## 5. 工具参数结构建议

避免每个工具重复发明输入文件、输出目录和覆盖策略。建议定义共享值对象，并按工具需要组合：

```python
class InputDocument(BaseModel):
    path: str
    password_ref: str | None = None  # 引用安全存储，不传明文

class OutputPolicy(BaseModel):
    directory: str
    name_template: str | None = None
    conflict: Literal["fail", "auto_rename", "replace_with_backup"] = "fail"

class PageRange(BaseModel):
    start: int = Field(ge=1)
    end: int = Field(ge=1)  # inclusive, 1-based

class SplitParams(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source: InputDocument
    ranges: list[PageRange] = Field(min_length=1)
    output: OutputPolicy
```

密钥、PDF 密码、证书私钥密码不得以普通字符串持久化到 TaskRecord。参数快照应把 secret 替换为引用 ID 或 `[REDACTED]`。

## 6. ToolDefinition 示例

```python
@dataclass(frozen=True)
class ToolDefinition:
    id: str
    version: str
    schema_version: int
    title: str
    description: str
    params_model: type[BaseModel]
    ui_schema: Mapping[str, object]
    policy: ToolPolicy
    requirements: ToolRequirements
    build_plan: Callable[[BaseModel, PlanningContext], ExecutionPlan]
    result_schema: Mapping[str, object]
    catalog_refs: tuple[str, ...]
```

不要在 `ToolDefinition` 中提供可随意执行 shell 字符串的 `command` 字段。Engine adapters 由受控 registry 注入；Tool 只请求领域能力。

## 7. 执行入口

```python
result = tool_invoker.invoke(
    tool_id="pdf.split",
    params=payload,
    caller=CallerContext(channel="gui", principal="local-user"),
    authorization=AuthorizationContext(...),
)
```

`invoke()` 的工作顺序：

1. 查 ToolRegistry 与版本。
2. 解析 JSON 并校验 Pydantic/JSON Schema。
3. 做应用层验证（路径、文件可读、页码范围、目标冲突）。
4. 应用调用方权限策略。
5. 生成不可变 ExecutionPlan。
6. 生成 TaskRecord 并排队。
7. 返回 TaskHandle，不在调用线程执行重任务。

GUI/CLI/MCP 不得绕过 `ToolInvoker` 直接调用 `build_plan` 或 engine。

## 8. ToolResult / Artifact

建议统一结果外壳：

```python
@dataclass(frozen=True)
class ToolResult:
    task_id: str
    tool_id: str
    tool_version: str
    status: Literal["succeeded", "succeeded_with_warnings"]
    artifacts: tuple[Artifact, ...]
    warnings: tuple[ToolWarning, ...]
    quality_report: QualityReport | None
    engine_report: EngineReport
    duration_ms: int
```

失败通过结构化 `ToolError` 表达，包含 `code`、`safe_message`、`retryable`、`details_ref`。不要把未经清理的 stderr 或 parser traceback 直接呈现给用户。

Artifact 至少包含：

- `artifact_id`
- `role`（primary/sidecar/report/preview/intermediate）
- `path` 或内部受控 URI
- `media_type`
- `size_bytes`
- `sha256`
- `page_count`（适用时）
- `created_by_task_id`
- `committed` / `temporary`

不要仅返回一个 `success: bool` 和一个字符串路径。

## 9. 错误码体系

至少区分：

- `INPUT_NOT_FOUND`
- `INPUT_CHANGED_DURING_TASK`
- `PDF_ENCRYPTED_PASSWORD_REQUIRED`
- `PDF_UNSUPPORTED_FEATURE`
- `PDF_PARSE_FAILED`
- `OUTPUT_CONFLICT`
- `OUTPUT_VALIDATION_FAILED`
- `ENGINE_UNAVAILABLE`
- `ENGINE_TIMEOUT`
- `ENGINE_CRASHED`
- `CANCELLED_BEFORE_COMMIT`
- `CANCELLED_AFTER_COMMIT_STARTED`
- `TRANSACTION_RECOVERY_REQUIRED`
- `POLICY_DENIED`
- `LICENSE_FEATURE_UNAVAILABLE`

用户展示文本和诊断详情分离。日志中不得包含密码、完整文本内容或证书私钥材料。

## 10. Schema 与兼容策略

- 添加可选字段：通常兼容，但必须测试默认行为。
- 新增必填字段：breaking change。
- 删除/改名字段：breaking change。
- 改变页码边界、默认冲突策略、输出命名、保留特性语义：均是行为 breaking change，即使 Schema 未变。
- Tool ID 尽可能永久稳定；行为变更增加 minor/major 版本并迁移旧 Workflow。
- CLI 与 MCP 可以协商可用版本，但不允许静默解释未知参数。

## 11. 自动化契约测试

对每个 ToolDefinition 自动执行：

1. Pydantic model 可生成 Schema。
2. Schema 可通过 Draft 2020-12 meta-schema 校验。
3. UI Schema 引用的所有 scope 均存在。
4. 自定义 widget 在 QML registry 中注册。
5. build_plan 可用合法 fixture 参数生成有效计划。
6. 不合法输入返回稳定错误码。
7. CLI/MCP 参数 Schema 与 ToolRegistry 快照一致。
8. 工具有至少一个正向、一个负向、一个边界测试。
9. 工具的 license/engine requirements 和 feature preservation 声明完整。
