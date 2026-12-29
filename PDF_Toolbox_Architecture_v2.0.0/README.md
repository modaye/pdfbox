# PDF Toolbox 2.0 — 架构设计包

> 版本：2.0.0  
> 状态：**Architecture Baseline / 待 M0 技术验证**  
> 基准日期：2026-12-28  
> 目标：Windows 优先、本地优先、可离线、跨平台架构、294 项工具目录  
> 本套文档：可作为产品、架构、开发、测试和 Cursor Agent 的共同基线

## 这不是 v1.0 的扩写

2.0 将系统拆分为用户工具（Tool）、领域操作（Operation）、执行计划（Execution Plan）、引擎适配器（Engine Adapter）和文件事务（File Transaction）。各入口（GUI、CLI、MCP、Workflow）统一调用 `ToolInvoker`，但不能各自实现一套业务逻辑。

## 重要前提与边界

1. 本设计基于用户在评审稿中给出的产品目标和架构约束。当前交付环境未包含 `PDF_TOOLBOX_CHECKLIST.md` 与 `PROJECT_DECISIONS.md` 原文件，因此本包**没有声称已逐条映射 294 项需求**。`templates/TOOL_CATALOG_TRACEABILITY.csv` 用于在原始清单导入后完成逐项追踪。
2. 目标是显著降低返工风险，不承诺“开发后绝不返工”。M0 的职责就是通过可运行技术验证消除仍存在的高风险不确定性。
3. 本文档不是律师意见。许可证状态按 2026-12-28 可访问的上游材料记录；正式发布前仍须按**准确版本、wheel/二进制包、模型、字体、OCR 语言包和平台依赖**逐项复核。
4. “默认零网络”指应用核心不主动联网；这不是操作系统级沙箱保证。第三方插件、外部程序或用户配置可能具有网络能力，必须纳入威胁模型。

## 快速阅读顺序

| 顺序 | 文档 | 决定什么 |
|---|---|---|
| 1 | `docs/00_DECISION_SUMMARY.md` | 2.0 冻结决策、明确不做什么 |
| 2 | `docs/01_SYSTEM_ARCHITECTURE.md` | 模块边界、依赖方向、整体拓扑 |
| 3 | `docs/DOMAIN_ARCHITECTURE.md` | DocumentProfile、Operation、Artifact、特性保留 |
| 4 | `docs/TOOL_CONTRACT.md` | ToolSpec、Pydantic/JSON Schema/UI Schema、结果契约 |
| 5 | `docs/ENGINE_ARCHITECTURE.md` | 能力声明、路由、降级、引擎选择 |
| 6 | `docs/EXECUTION_ARCHITECTURE.md` | 任务状态机、线程/进程、取消、恢复 |
| 7 | `docs/FILE_TRANSACTION_AND_STORAGE.md` | 原子写入、多文件提交、SQLite 与崩溃恢复 |
| 8 | `docs/SECURITY_AND_PRIVACY.md` | 不可信 PDF、隔离、MCP 权限、隐私 |
| 9 | `docs/DESKTOP_QML_ARCHITECTURE.md` | Qt/QML 阅读器、Schema 表单与桥接 |
| 10 | `docs/CLI_MCP_WORKFLOW.md` | 三类自动化入口、权限与版本兼容 |
| 11 | `docs/TESTING_AND_QUALITY.md` | 样本库、契约测试、故障注入、质量门禁 |
| 12 | `docs/DEPENDENCIES_LICENSES_DISTRIBUTION.md` | 依赖基线、许可门禁、打包策略 |
| 13 | `docs/IMPLEMENTATION_ROADMAP.md` | M0–M4、验收条件、停止条件 |
| 14 | `docs/RISK_REGISTER.md` | 当前最大风险与责任人/门禁 |
| 15 | `docs/OPEN_SOURCE_REFERENCES.md` | 参考项目、借鉴点、不能照搬之处 |
| 16 | `docs/CHANGE_CONTROL.md` | 架构变更流程与 ADR 机制 |

## 目录

```text
pdf-toolbox-architecture-v2/
├── README.md
├── docs/
│   ├── 00_DECISION_SUMMARY.md
│   ├── 01_SYSTEM_ARCHITECTURE.md
│   ├── DOMAIN_ARCHITECTURE.md
│   ├── TOOL_CONTRACT.md
│   ├── ENGINE_ARCHITECTURE.md
│   ├── EXECUTION_ARCHITECTURE.md
│   ├── FILE_TRANSACTION_AND_STORAGE.md
│   ├── SECURITY_AND_PRIVACY.md
│   ├── DESKTOP_QML_ARCHITECTURE.md
│   ├── CLI_MCP_WORKFLOW.md
│   ├── TESTING_AND_QUALITY.md
│   ├── DEPENDENCIES_LICENSES_DISTRIBUTION.md
│   ├── IMPLEMENTATION_ROADMAP.md
│   ├── RISK_REGISTER.md
│   ├── OPEN_SOURCE_REFERENCES.md
│   ├── CHANGE_CONTROL.md
│   ├── GLOSSARY.md
│   └── adr/
├── examples/
│   └── contracts_reference.py
└── templates/
    ├── TOOL_CATALOG_TRACEABILITY.csv
    ├── TOOL_ACCEPTANCE_CHECKLIST.md
    └── ENGINE_REVIEW_TEMPLATE.md
```

## 核心结论（摘要）

- 桌面端：PySide6 + Qt Quick/QML；阅读器优先验证 Qt PDF QML 模块。
- 应用入口：GUI、CLI、MCP、Workflow 只调用统一 `ToolInvoker`。
- 领域层：用户工具编排领域 Operation；Operation 不 import Qt，也不直接决定某个 PDF 库。
- 引擎层：以能力契约适配，不将某个库的对象泄漏到领域层。
- 默认 PDF 核心路线：优先评估 `qpdf`（Apache-2.0）、`pypdf`（BSD-3-Clause）与 `pypdfium2`（Apache-2.0/BSD-3-Clause，且须附带 PDFium 第三方许可材料）。`pikepdf`（MPL-2.0）作为经许可评估后的可选/受控依赖。
- PyMuPDF：**不得在未决许可前进入默认核心发行包**；其公开许可为 AGPLv3 或商业许可。若购买商业许可，应把具体授权范围、平台、版本和再分发权写入采购与发布记录。
- QML 表单：采用 JSON Schema + 项目自定义 JSON Forms 风格 UI Schema；不要假设官方 JSON Forms 已提供 QML renderer。
- 执行：短小任务可在线程执行；重型、易崩溃或需强制终止的任务放独立子进程。取消是协议，不是 `Future.cancel()` 一行代码。
- 文件安全：先写同文件系统 staging，再验证，再提交。单文件可原子替换；跨多个路径的多文件提交必须使用 journal/backup/recovery，不能声称具有文件系统级全局原子性。
- MCP：本地 STDIO 默认；只读为默认权限；写入限定输出目录；危险能力需要启动时授权策略，GUI 弹窗不能作为 MCP 的唯一安全边界。

## 设计验收原则

任何开发任务不得仅以“能运行”为完成。必须同时回答：输入/输出契约是什么、失败如何清理、取消如何响应、引擎如何选择、文档特性如何保留、日志是否泄露内容、许可证是否通过、如何回归测试。
