# CLI / MCP / WORKFLOW — 统一自动化契约

## 1. 统一原则

CLI、MCP、Workflow 只是不同的调用协议，均必须调用同一 `ToolInvoker`。禁止每个入口重新实现参数校验、引擎选择、目标路径检查、事务提交和结果包装。

## 2. CLI

建议第一版稳定命令：

```text
pdf-tool version
pdf-tool tools list [--json]
pdf-tool tools describe pdf.split [--schema]
pdf-tool run pdf.split --params split.json
pdf-tool task status <task-id>
pdf-tool task cancel <task-id>
pdf-tool engines list --health
pdf-tool doctor [--json]
```

不建议初期为 294 项自动生成上百个独立顶层参数命令。采用统一 `run <tool-id> --params <json>` 保证 Schema 表达能力完整；后续可生成常用快捷命令，但其解析结果必须映射为同一参数 JSON。

CLI 输出：

- 默认面向人类的简洁文本。
- `--json` 输出版本化结构化结果。
- 错误码稳定，退出码有文档。
- stdout 用于机器可解析结果，stderr 用于诊断。
- 密码不允许通过进程命令行参数传递；可从 TTY prompt 或安全 stdin channel 输入。

## 3. MCP

### 默认部署

- 本地 STDIO；不监听 TCP 端口。
- 工具列表由 ToolRegistry 的安全投影产生。
- `inputSchema` 采用 JSON Schema 2020-12；应通过 MCP SDK 兼容测试。
- 输出以文本摘要 + 结构化数据/Artifact 引用表达；大文件内容不直接塞进 JSON 响应。

### 权限层

MCP server 启动参数/配置应定义：

- caller profile（read-only / write-to-output-root / elevated）。
- allowed tool IDs。
- allowed input roots。
- required output root。
- overwrite policy（默认 false）。
- network policy（默认 offline）。
- high-risk capability allowlist。

MCP annotations/hints 并非安全控制；真正授权由 ToolInvoker PolicyEngine 执行。

### 安全提示

- 不提供 `run_shell`、任意 Python 执行或任意路径读取工具。
- 不自动读取工作目录下任意文件。
- 对工具输出中的路径做受控 Artifact 表达。
- 错误响应不得回显密码、内部绝对路径之外的隐私字段或原始文件内容。
- 需要用户确认但当前 MCP 无交互能力时，应拒绝执行或使用预先授权策略；不能假定 Agent 会弹出 GUI 确认。

## 4. Workflow

### 4.1 首期范围

首期定义版本化 DAG JSON，并实现有限 runner：

- 节点 = Tool invocation。
- 边 = Artifact/参数引用依赖。
- 无环；无动态代码节点；无任意 shell。
- 节点参数仍按 ToolSpec 校验。
- 每个节点有 task/attempt/output/error 记录。
- 输出仅在节点提交后暴露给下游。

首期不提供可视化 DAG 编辑器；可以用代码/JSON 创建 Workflow，生成可追踪的 run report。

### 4.2 示例

```json
{
  "workflow_format": "pdf-toolbox.workflow/v1",
  "id": "scan-cleanup",
  "nodes": [
    {
      "id": "inspect",
      "tool": "pdf.inspect",
      "tool_version": "1.x",
      "arguments": {"source": {"path": "input.pdf"}}
    },
    {
      "id": "ocr",
      "tool": "pdf.ocr",
      "tool_version": "1.x",
      "depends_on": ["inspect"],
      "arguments": {
        "source": {"$artifact": "inspect.primary"},
        "language": ["eng"]
      }
    }
  ]
}
```

示例仅展示格式意图；Artifact binding 的严格 schema、路径授权和引用类型需在 M0/M1 实现前定稿。

### 4.3 Workflow 版本兼容

Workflow 文件记录 format version、tool ID/version、argument schema version、required extension IDs。加载时执行迁移或拒绝，不静默替换字段和默认值。每次运行保存规范化执行计划及工具/引擎版本，用于复现。

## 5. 认证与授权

本地桌面用户不需要自建账号系统，但不同调用方需要不同权限上下文。AuthorizationContext 应是不可由请求 JSON 任意伪造的可信对象，由 CLI/MCP 启动配置或 GUI 当前用户会话构造。

## 6. 自动化一致性测试

对每个工具用同一参数 fixture 分别经 GUI bridge、CLI、MCP 入口调用 dry-run，比较：解析后的 normalized params、plan hash、policy decision 和错误码。运行时引擎可能因平台不同而不同，但结果语义必须符合同一 ToolResult 契约。
