# 01 — 系统架构与模块边界

## 1. 系统上下文

```mermaid
flowchart LR
  USER[用户] --> GUI[Desktop GUI]
  DEV[开发者脚本] --> CLI[CLI]
  AGENT[Agent] --> MCP[MCP STDIO]
  PIPE[自动化配置] --> WF[Workflow Runner]
  GUI --> API[Application API / ToolInvoker]
  CLI --> API
  MCP --> API
  WF --> API
  API --> DOMAIN[Domain Services / Operations]
  API --> EXEC[Execution Control Plane]
  DOMAIN --> PORTS[Engine & Storage Ports]
  EXEC --> PORTS
  PORTS --> ADAPTERS[Engine Adapters / Filesystem / SQLite]
  ADAPTERS --> OS[Operating System / Local Files]
```

入口层只做协议适配、参数解析、显示和权限上下文构造。所有调用统一经过 `ToolInvoker`，再进入领域计划与执行系统。

## 2. 分层架构

```mermaid
flowchart TB
  subgraph L1[Presentation / Entrypoints]
    QML[PySide6 + QML]
    CLI[CLI]
    MCP[MCP Server]
    WF[Workflow Runner]
  end
  subgraph L2[Application]
    INV[ToolInvoker]
    REG[ToolRegistry]
    POL[Invocation Policy]
    APP[Application Services]
  end
  subgraph L3[Domain]
    DOC[Document Profile]
    OPS[Domain Operations]
    ART[Artifact / Outcome]
    PLAN[Execution Plan]
  end
  subgraph L4[Execution]
    TASK[TaskManager]
    EXE[Executor Supervisor]
    TX[File Transaction]
    REC[Recovery]
  end
  subgraph L5[Adapters]
    PDF[PDF Engine Adapters]
    OCR[OCR / Conversion Adapters]
    FS[Filesystem Adapter]
    DB[SQLite Adapter]
  end
  QML --> INV
  CLI --> INV
  MCP --> INV
  WF --> INV
  INV --> REG
  INV --> POL
  INV --> APP
  APP --> DOC
  APP --> OPS
  OPS --> PLAN
  PLAN --> TASK
  TASK --> EXE
  TASK --> TX
  TASK --> REC
  EXE --> PDF
  EXE --> OCR
  TX --> FS
  TASK --> DB
```

## 3. 依赖规则

### 3.1 允许方向

- `presentation` → `application`：允许。
- `cli/mcp/workflow` → `application`：允许。
- `application` → `domain`：允许。
- `domain` → 定义在 domain/application ports 的 Protocol：允许。
- `adapters` → 实现 ports：允许。
- `infrastructure` → adapters/application ports：允许。

### 3.2 禁止方向

- `domain/operations/tools` 禁止 import `PySide6`、`PyQt`、`QtQuick`。
- `domain` 禁止直接 import `pymupdf`、`pikepdf`、`pypdf`、`pdfium`、外部 CLI 包装库。
- `engines` 不得依赖 QML、QObject、窗口、UI 状态。
- `tools` 不得自行创建线程池、子进程、临时目录或 SQLite 连接。
- UI 不得直接写目标文件，不得自己备份/覆盖。

用 import-linter/自定义 AST 规则在 CI 中阻断违规。

## 4. 建议仓库结构

```text
pdf-toolbox/
├── pyproject.toml
├── src/pdf_toolbox/
│   ├── application/
│   │   ├── invoker.py
│   │   ├── registry.py
│   │   ├── policies.py
│   │   ├── services/
│   │   └── ports/
│   ├── domain/
│   │   ├── documents/
│   │   ├── operations/
│   │   ├── artifacts/
│   │   ├── plans/
│   │   ├── errors.py
│   │   └── value_objects.py
│   ├── tools/
│   │   ├── catalog/
│   │   ├── definitions/
│   │   └── schemas/
│   ├── engines/
│   │   ├── contracts.py
│   │   ├── router.py
│   │   ├── qpdf/
│   │   ├── pypdf/
│   │   ├── pdfium/
│   │   ├── ocr/
│   │   └── conversion/
│   ├── execution/
│   │   ├── manager.py
│   │   ├── supervisor.py
│   │   ├── executors/
│   │   ├── context.py
│   │   ├── events.py
│   │   └── recovery.py
│   ├── transactions/
│   ├── infrastructure/
│   │   ├── sqlite/
│   │   ├── filesystem/
│   │   ├── logging/
│   │   └── dependencies/
│   ├── security/
│   ├── cli/
│   └── mcp/
├── desktop/
│   ├── main.py
│   ├── bridge/
│   └── qml/
├── extensions/              # 通过明确 manifest/allowlist 加载
├── tests/
├── corpus/
├── benchmarks/
├── packaging/
├── licenses/
└── docs/
```

### 为什么不把所有内容放进 `tools/`

`tools/` 是用户可见的功能目录，不应承担执行器、事务、引擎、文档模型和 UI 桥接的职责。工具定义只描述“用户意图如何转换为领域计划”。同一 Operation 可以被多个 Tool 复用；同一个 Tool 也可以组合多个 Operation。

## 5. 组件职责

| 组件 | 负责 | 不负责 |
|---|---|---|
| ToolRegistry | 查找、校验、版本管理工具定义 | 执行工具、加载任意第三方代码 |
| ToolInvoker | 统一校验、授权、创建计划、提交任务 | 直接处理 PDF 字节 |
| Domain Operations | 表达 PDF 领域语义和操作约束 | 选某个具体引擎或操作 UI |
| EngineRouter | 按能力与风险选择适配器 | 静默丢弃特性、跨网络发送文档 |
| TaskManager | 状态机、排队、事件和恢复入口 | 具体 PDF 算法 |
| ExecutorSupervisor | 管理线程/进程/外部程序及超时取消 | 决定用户可执行哪些工具 |
| FileTransaction | staging、验证、提交、备份和恢复 | 判断 PDF 内容质量 |
| Desktop Bridge | 将应用事件映射到 QObject/ListModel | 维护业务状态的第二份真源 |
| DependencyManager | 检测外部组件、版本与健康状态 | 未经同意静默联网安装 |

## 6. 进程拓扑

首期建议采用：

- GUI 主进程：QGuiApplication、QML、应用 API、任务控制面、SQLite writer。
- 子进程：复杂解析/OCR/转换/危险原生库任务；一个任务或受限 worker 生命周期。
- 外部进程：qpdf、Tesseract、LibreOffice、Ghostscript、veraPDF 等。

不要为了“看起来微服务化”再增加本地 HTTP 服务。进程间优先使用受控 JSON 消息/任务目录/标准输入输出。MCP STDIO 是另一个入口，不是桌面内核的常驻网络服务。

## 7. 横切基础设施

所有模块共享：

- `Clock`：可注入时间，保证测试稳定。
- `IdFactory`：生成 Task ID、Artifact ID、Transaction ID。
- `PathPolicy`：路径规范化、允许目录和符号链接策略。
- `SecretProvider`：密码/密钥生命周期；普通日志和 SQLite 不保存明文。
- `EventSink`：结构化事件。
- `ResourceBudget`：超时、内存、CPU、最大页面、最大输出等限制。
- `VersionInfo`：应用、工具、Schema、引擎和插件版本。

## 8. 模块完成定义

模块必须有：公开 Protocol、失败语义、线程/进程归属、资源所有权、测试边界、日志字段、许可证归属。没有这些信息的“工具类”不能进入核心目录。
