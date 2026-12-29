# PDF 工具箱 · 架构方案（融合基线 v2.1）

> 对应需求清单：`PDF_TOOLBOX_CHECKLIST.md`（16 域 / 294 项）｜决策依据：`PROJECT_DECISIONS.md`
> 审核来源：`PDF_Toolbox_Architecture_v2.0.0/`（v2.0.0 架构审核包）｜逐项对照：`V2_REVIEW_RECONCILIATION.md`
> 状态：**已吸收 v2.0.0 审核，待产品方拍板 6 项**｜日期：2026-12-28

---

## 0. 给评审人的速览

本地优先、离线可用的跨平台 PDF 工具箱：PySide6 + QML 负责声明式界面与 Qt Pdf 阅读器，纯 Python 负责领域编排与引擎调用。294 项工具通过 **Pydantic v2 → JSON Schema 2020-12 + JSON Forms 风格 UI Schema** 单一真源描述，一份定义同时驱动 GUI 表单、CLI、工作流与 MCP。

相对 v1.0 评审稿的关键修订：

1. **PyMuPDF 从默认核心引擎中移除**（AGPLv3/商业许可与"自身 MIT/Apache-2.0 兼容"冲突，M0 阻断）；默认核心改为 `qpdf + pypdf + pypdfium2 + pdfminer.six`。
2. **Tool / Operation / Engine 三层分离**，清单编号 `P-02` 降为 `catalog_ref`，对外使用稳定语义 ID `pdf.split`；所有入口统一经 `ToolInvoker`。
3. **文件事务、任务状态机、特性保留、MCP 权限**从原则性描述升级为可测试、可故障注入的硬契约。
4. 保留 v1.0 的**交互审核闭环**与 PDF→Word 调研细节，补齐 v2.0.0 未覆盖的 294 项追踪映射。

**请重点评审第 8 节的 6 个待拍板问题。**

---

## 1. 目标与约束

| 项 | 内容 |
|---|---|
| 功能范围 | 294 项（P0 58 / P1 143 / P2 93），见清单 |
| 非目标 | 正文级内容流文字编辑、多人在线协作、服务端优先、移动端原生应用 |
| 平台 | Windows x86-64 首期真实验证；核心路径从第一天保持跨平台抽象，macOS/Linux/ARM64 经矩阵实测后再声明支持 |
| 关键约束 | 本地优先、默认零网络、非破坏性、可插拔引擎、可自动化回归测试 |
| 许可 | 自身目标 MIT/Apache-2.0 兼容（待拍板）；核心依赖 Tier A 优先，Tier B 履行特定义务，**Tier C（AGPL/GPL/未授权商业）不进核心包** |
| 安全 | PDF 按不可信输入处理；不执行 PDF JS；不自动访问外部引用；日志/遥测不含正文与密码 |

---

## 2. 总体分层与依赖方向

```mermaid
flowchart TB
  subgraph L1["L1 入口层 · Entrypoints"]
    UI["PySide6 + QML<br/>阅读器 / Schema 表单 / 任务中心"]
    CLI["CLI"]  MCP["MCP STDIO"]  WF["Workflow Runner"]
  end
  subgraph L2["L2 应用层 · Application"]
    INV["ToolInvoker<br/>校验 / 授权 / 计划 / 派发"]
    REG["ToolRegistry / ToolDefinition"]
    POL["PolicyEngine"]
  end
  subgraph L3["L3 领域层 · Domain"]
    PROF["DocumentProfile / Evidence"]
    OPS["Domain Operations / ExecutionPlan"]
    CON["FeaturePreservation / OutputContract / Artifact"]
  end
  subgraph L4["L4 执行层 · Execution"]
    TASK["TaskManager / TaskStore / 状态机"]
    SUP["ExecutorSupervisor / 线程与子进程"]
    TX["FileTransaction / Journal / Recovery"]
  end
  subgraph L5["L5 适配器层 · Adapters"]
    CORE["qpdf / pypdf / pypdfium2 / pdfminer.six"]
    OPT["pikepdf / OCRmyPDF / pdf2docx / MinerU / Marker / veraPDF"]
    FS["Filesystem / SQLite Adapter"]
  end
  UI & CLI & MCP & WF --> INV
  INV --> REG & POL & OPS
  OPS --> PROF & CON
  OPS --> TASK
  TASK --> SUP & TX
  SUP --> CORE & OPT
  TX --> FS
```

**依赖铁律（CI 用 import-linter / AST 阻断）**：

- `domain`、`tools`、`engines` 禁止 import `PySide6` / QML / QObject；engine-specific 对象 handle 不得越过 Adapter 边界。
- `tools` 不得自建线程池、子进程、临时目录或 SQLite 连接；GUI/CLI/MCP 不得绕过 `ToolInvoker` 写文件。
- 横切基础设施统一注入：`Clock`、`IdFactory`、`PathPolicy`、`SecretProvider`、`EventSink`、`ResourceBudget`、`VersionInfo`。

---

## 3. 仓库目录结构

```text
pdf-toolbox/
├── pyproject.toml
├── src/pdf_toolbox/
│   ├── application/       # invoker.py, registry.py, policies.py, ports/
│   ├── domain/            # documents/, operations/, artifacts/, plans/, errors.py
│   ├── tools/             # catalog/, definitions/, schemas/  (294 项 ToolDefinition)
│   ├── engines/           # contracts.py, router.py, qpdf/, pypdf/, pdfium/, ocr/, conversion/
│   ├── execution/         # manager.py, supervisor.py, executors/, context.py, events.py, recovery.py
│   ├── transactions/      # staging, journal, backup, recovery
│   ├── infrastructure/    # sqlite/, filesystem/, logging/, dependencies/
│   ├── security/  cli/  mcp/
├── desktop/               # main.py, bridge/, qml/ (theme, components, views)
├── extensions/            # manifest + allowlist，禁止 import-time side effects
├── tests/                 # unit, contract, qml, e2e, visual, benchmark, fault_injection
├── corpus/                # synthetic, public, sanitized, adversarial, golden, LICENSES.md
├── benchmarks/  packaging/  licenses/  docs/
└── templates/             # TOOL_CATALOG_TRACEABILITY.csv, TOOL_ACCEPTANCE_CHECKLIST.md
```

---

## 4. 关键机制

### 4.1 工具契约与统一入口

稳定语义 ID 与清单编号解耦：`pdf.split` 是公共 API ID，`catalog_refs = ("P-02",)` 仅用于追踪 `PDF_TOOLBOX_CHECKLIST.md`。

```python
@dataclass(frozen=True)
class ToolDefinition:
    id: str                             # "pdf.split"
    version: str                        # tool behavior SemVer
    schema_version: int
    title: str
    params_model: type[BaseModel]       # Pydantic v2 → JSON Schema 2020-12
    ui_schema: Mapping[str, Any]        # JSON Forms 风格子集，不参与执行语义
    policy: ToolPolicy                  # 风险、写入、网络、确认要求
    requirements: ToolRequirements      # operations, preservation_policy
    build_plan: Callable[[BaseModel, PlanningContext], ExecutionPlan]
    result_schema: Mapping[str, Any]
    catalog_refs: tuple[str, ...]       # ("P-02",)
```

共享值对象 `InputDocument`（`password_ref` 而非明文密码）、`OutputPolicy`（`conflict: fail | auto_rename | replace_with_backup`，默认 `fail`）、`PageRange`（**1-based、inclusive**，仅在 adapter 边界转换索引）。

`ToolInvoker.invoke(tool_id, params, caller, authorization)` 顺序：查 Registry 与版本 → Pydantic/JSON Schema 校验（`extra="forbid"`）→ 应用层校验（路径、页码、冲突）→ `PolicyEngine` 授权 → 生成不可变 `ExecutionPlan` → 生成 `TaskRecord` 并排队 → 返回 `TaskHandle`，调用线程不执行重任务。

一份契约派生四处：**QML 表单**（自建受限 renderer + 自定义 widget 注册表：`file-picker`、`page-range-picker`、`page-thumbnail-selector`、`password-field` 等；未知 widget 显式报错，不静默退化为文本框）、**CLI**（统一 `pdf-tool run <tool-id> --params split.json`，不生成上百个顶层命令）、**Workflow v1 节点**、**MCP `inputSchema`**。UI Schema 的 `Rule` 只控制显示/启用，不作为安全授权。

结果统一为 `ToolResult`（`artifacts`、`warnings`、`quality_report`、`engine_report`、`duration_ms`）+ 结构化 `ToolError`（稳定错误码、`safe_message`、`retryable`），禁止只返回 `success: bool`。

### 4.2 领域模型与特性保留

`DocumentProfile` 用 **Evidence（`True` / `False` / `Unknown`）** 表达文本层、图像、表单、签名、书签、附件、嵌入字体等特征；`Unknown` 不得当作 `False`。按 fingerprint + probe engine version 缓存，探测只读。

`FeaturePreservation = guaranteed | best_effort | dropped | unknown | not_applicable`；签名失效单列 `invalidated`。`guaranteed` 须有版本、平台、样本库与回归报告证据。用户策略：GUI 默认 `balanced`，非交互 CLI/MCP 默认 `strict`。

**Tool ≠ Operation ≠ Engine**：`pdf.split` 编译为 `inspect-document → select-pages → write-artifacts → validate-output`；`pdf.extract_pages` 复用其中两个 Operation。Operation 先用普通 Python 服务实现，仅在需替换/隔离/额外依赖时跨 Engine Port。

### 4.3 执行与取消

控制面（TaskManager / TaskStore / Policy，主进程）与数据面（Engine Adapter / OCR / 外部 CLI）分离，跨进程只传可版本化 DTO，不传 QObject、DB 连接或打开文件句柄。

| 任务类型 | 执行位置 |
|---|---|
| 参数验证、profile 缓存查询 | 调用线程（短小有上限） |
| 短小可预测的 I/O 与操作 | 受控 ThreadPool（不持有 SQLite writer） |
| 大文件、OCR、转换、重型原生解析 | 独立子进程（硬超时、杀进程树、资源隔离） |
| 外部 CLI | `subprocess` 参数数组，`shell=False` |
| 纯 CPU 函数 | ProcessPoolExecutor（运行中任务不保证可取消） |

任务状态机：`validating → rejected | queued → preparing → running → cancel_requested → cancelled | validating_output → committing → succeeded | recovery_required | failed`，另有 `interrupted`。取消是协议：`cancel_token` 在安全检查点停止、关闭句柄、用 **Windows Job Object 终止进程树**、清理未提交 staging；提交阶段按事务 journal 判定，不伪称普通取消。

每个工具声明 `retry_policy`、`idempotency`、`checkpoint_policy`、`partial_output_policy`；签名、覆盖、外部发送等非幂等操作禁止自动重试。`TaskRecord` + append-only `TaskEvent`；参数快照中的密码与密钥替换为 `SecretRef` 或 `[REDACTED]`。

### 4.4 文件事务

1. staging 必须建在**目标同文件系统**（跨卷 `os.replace` 会退化为复制删除，不能视为原子）。
2. 引擎只写 staging → flush/fsync → 独立验证 → 复查输入 fingerprint → 写 commit journal → 提交。
3. 多输出：优先一次性提交为一个新目录；跨多路径时使用 `TransactionManifest` + backup + 逐项 journal，**不承诺跨路径/跨卷全局原子性**，中断时标 `partial_commit` / `recovery_required`。
4. 覆盖策略默认 `fail`；`replace_with_backup` 的授权必须绑定具体文件路径、hash 与一次性 transaction ID，而非全局"我同意覆盖"。
5. 启动时执行幂等 recovery scan；状态无法判定时进入 `recovery_required` 并让用户选择，**不擅自删除可能唯一的用户文件**。
6. SQLite 只存元数据（tasks / task_events / artifacts / transactions / settings / engine_health），单写入服务、迁移版本、WAL 仅用于已验证的本地 FS，禁止放在网络盘/同步盘。

### 4.5 引擎能力、路由与 PDF→Word 分流

`EngineAdapter` 契约：`probe`、`get_capabilities`、`estimate`、`execute`、`verify`。`EngineCapabilities` 按操作/平台/架构/输入特性/加密模式/保留等级/网络/GPU/外部二进制/最大测试页数/许可策略逐项声明。

路由两阶段：**硬约束筛选**（平台、安装健康、操作、加密、特性保留、许可、离线、预算、红线专用适配器）→ **确定性排序** `(policy_safety_rank, preservation_rank, quality_evidence_rank, deterministic_rank, user_preference_rank, estimated_cost)`。降级只允许发生在写入最终目标之前；验证失败不是降级理由；签名验证、永久涂黑、安全清理禁止静默降级。输出验证组合结构检查（如 `qpdf --check`）+ **独立 parser/renderer 重开** + 领域断言 + 任务专项验证。

默认核心引擎与许可分层：

| 层级 | 组件 | 说明 |
|---|---|---|
| Tier A 核心候选 | `qpdf`（Apache-2.0）、`pypdf`（BSD-3-Clause）、`pypdfium2`（Apache-2.0/BSD + PDFium 第三方许可）、`pdfminer.six`（MIT） | 结构变换、页面操作、渲染、文本定位 |
| Tier B 受控依赖 | `pikepdf`（MPL-2.0）、`OCRmyPDF`（MPL-2.0）、`Tesseract`（Apache-2.0 + 依赖/语言包）、`veraPDF`（选 MPL 路径）、`Qt/PySide6`（LGPLv3） | 须完成模块级合规 checklist、notices、源码获取与替换机制 |
| Tier C 不进核心包 | **PyMuPDF（AGPLv3/商业）**、Ghostscript（AGPL/商业）、权重许可未清的 AI 模型 | 仅在采购适用商业授权或明确 AGPL 发行策略后单独决策 |

**PDF→Word 分流**（保留 v1.0 调研细节）：文本型 → `pdf2docx` 0.5.13（Artifex 已停止主动维护，2026-03 改 MIT，需锁版本或 fork）/ Word COM / Aspose；扫描或复杂版面 → MinerU 4.5 / Marker / Docling 语义解析 → pandoc / python-docx 重建；OCR 预处理 + 几何重建为补充路线。MinerU/Marker/Docling 均**不直接导出 DOCX**。输出质量按文字、阅读顺序、表格、图片、位置、段落样式、分页**分维度报告**，复杂版面标"建议人工复核"，不宣传虚假的"100% 保真"。

**红线能力独立门禁**：永久涂黑用独立 `RedactionAdapter` + 独立验证器（查可见内容、文本提取、图片/矢量资源、注释、表单、附件、元数据、增量更新、对象流、未使用对象），未通过验证不得标"安全涂黑成功"；数字签名/涂黑/PAdES 用独立 `SignatureAdapter`，区分签名外观、签名数据、证书链、时间戳、LTV 与信任库。

### 4.6 阅读器与性能

Qt Pdf QML 提供 `PdfDocument`、`PdfMultiPageView`、`PdfPageView`、`PdfSearchModel`、`PdfSelection`、`PdfBookmarkModel`。缩略图 `GridView` 虚拟化 + 渐进加载，LRU key 包含 document fingerprint / page / pixel dimensions / DPI / rotation / render mode，按**总字节预算**管理而非固定图片数；1000 页文档不在启动时生成 1000 张缩略图。Qt PDF 解析在桌面进程内，不等于已沙箱化，M0 须用畸形样本实测。

性能预算采取 **M0 先测 baseline，再冻结门禁**的方法论。初始参考目标（非 CI 硬门禁）：启动到首帧 ≤1.5 s、150 DPI 单页渲染 ≤50 ms、UI 线程单次阻塞 ≤50 ms、1000 页滚动 60 fps（GPU）/≥30 fps（CPU 回退）、1000 页内存峰值 ≤400 MB。基准须记录 CPU/GPU/OS/DPI/版本/样本 hash/缓存冷热态，阈值用重复测量与置信区间。

### 4.7 安全、隐私与 MCP 权限

- 三档网络策略：`offline`（第一方与引擎均不联网）/ `local_only` / `explicit_network`。`network=False` 是能力元数据而非防火墙；正式离线承诺需发布构建与网络调用测试共同验证。
- 不执行 PDF JS、不自动访问外部 URL/文件/远程字体、不执行附件。重型 parser 独立子进程 + 资源预算（`ResourceBudget`）；子进程不等于 OS 沙箱。
- **MCP 默认本地 STDIO**，不监听 TCP；工具列表由 Registry 安全投影；只读默认、写入限启动参数指定的 output root、overwrite 默认拒绝、涂黑/签名/解密/删页默认禁用；授权由 `PolicyEngine` 执行，`annotations` 与 GUI 弹窗都不是安全边界。CLI 非交互缺少授权时明确失败。
- 密码仅内存短暂存在，"记住密码"存 OS credential vault；不采集正文/OCR 文本/缩略图作为遥测；崩溃包默认只含版本、引擎状态、错误码与脱敏栈。

---

## 5. 测试与交互审核闭环

### 5.1 工程测试与 CI Gate

```text
format/lint/type-check
  → import boundary (AST / import-linter)
  → schema & registry lint (2020-12 meta-schema, UI scope, widget 注册)
  → unit / property tests
  → adapter contract tests（真实引擎 + 独立交叉验证）
  → corpus golden tests（结构 / 语义 / 视觉 / 安全分维断言，不比整文件 hash）
  → transaction fault injection（崩溃、kill、磁盘满、冲突、源文件变更、第 N 个输出中断）
  → security tests（adversarial、日志脱敏、越权、网络默认关闭）
  → QML tests + visual regression
  → E2E (Windows) + performance comparison
  → license / SBOM audit
  → packaged smoke test（clean VM 离线安装）
```

`corpus/` 分层：`synthetic/`（优先，可控且预期明确）、`public/`（记录 URL/版本/许可/hash）、`sanitized/`（用户同意脱敏）、`adversarial/`、`golden/`；每个样本有 manifest（sha256、features、expected、source、license、privacy）。黄金输出更新须人工批准。崩溃、源文件损坏、未声明输出、越权写入零容忍。

### 5.2 交互测试与让别人审核优化（保留 v1.0 闭环）

- **QML 组件单测**：`qmltestrunner` + Qt Quick Test 覆盖表单 renderer、Rule 条件显示、工具选择器、页码范围输入、拖放排序；`offscreen` 仅用于适合 headless 的组件，真实窗口/GPU/PDF viewer 需桌面 runner。
- **Python ↔ QML 桥接**：`pytest-qt`（`qtbot`）验证属性 notify、信号槽、`QAbstractListModel` 变更通知、进度与取消回传。
- **E2E GUI 自动化**：`QTest` 在 `QQuickWindow` 注入鼠标/键盘/拖放，跑真实任务脚本（如"合并 3 个 PDF → 加水印 → 导出"）。
- **视觉回归**：固定字体/DPI/主题/缩放比，关键界面截图差分并设容差阈值。
- **无障碍与键盘**：Tab 顺序、焦点环、快捷键、a11y 标签、高风险按钮不能仅靠颜色区分。
- **PR 预览构件**：每条 PR 自动产出三平台安装包/便携版 + 关键任务演示录制 + JSON 测试报告，评审者免配环境即可体验。
- **结构化评审清单（Review Rubric）**：任务完成时间、错误可恢复性、文案清晰度、视觉一致性、键盘可达性、性能体感、是否误覆盖源文件，逐项打分。
- **任务化可用性测试**：10–15 个真实任务（新手/进阶各半），每轮 3–5 人，记录完成率、耗时、求助次数、误操作与录屏；两轮即可定位主要交互问题。
- **GUI 内反馈与样本飞轮**：一键反馈附脱敏诊断包（**不含文档内容除非显式勾选**）；Issues 分类 triage，高频问题转清单项或回归样本；争议交互用特性开关 + A/B 任务测试决定。

---

## 6. 打包、许可与供应链

`pyside6-deploy` 封装 PyInstaller/Nuitka，按需裁剪 Qt 模块，布局分为 `app/`、`engines/`、`extensions/`、`licenses/`、`data/`；用户数据与 SQLite 不写只读安装目录。依赖三级分发：**核心随包**（小型已审查依赖，基础功能离线开箱即用）、**可选离线组件包**（OCR、模型、验证器、重型转换，用户主动安装）、**用户自行安装**（LibreOffice 等）。首次启动不得静默下载大型组件；提供"组件中心"显示版本、许可、大小、健康状态。

发布前必须：精确 pin 依赖与 lockfile、外部二进制与模型 hash 校验、生成 SBOM（SPDX/CycloneDX）与 `THIRD_PARTY_NOTICES`、完成 Qt/PySide6 模块级 LGPL 合规、clean VM 离线安装与卸载升级验证、无写入系统 Python/全局 PATH 的隐式行为。

---

## 7. 里程碑 M0–M4

| 阶段 | 范围与 Exit Criteria |
|---|---|
| **M0 技术验证与架构门禁** | 六条 Workstream：桌面/Qt PDF 阅读器与打包合规；qpdf/pypdf/pypdfium2/pdfminer.six 真实能力 Spike 矩阵；Pydantic→2020-12 Schema 与 QML 表单 3 类代表控件；线程/进程与 Windows 进程树取消；FileTransaction 故障注入与恢复；红线能力（PyMuPDF 许可、涂黑、PAdES）决策。**出口**：GUI/CLI/MCP 同一 `ToolInvoker` 契约通过、故障注入无源损坏、核心依赖许可明确、294 项完成稳定 ID/Operation/phase/test 初始映射 |
| **M1 Windows MVP** | 15–20 个代表性工具：信息检查、合并/拆分/提取/删除/旋转/重排、页码/水印、图片互转、加密解密、可选 OCR、PDF→Word 质量分级试验、阅读器与任务中心。clean machine 安装/卸载/升级通过；红线未过门禁不仓促纳入正式 MVP |
| **M2 P0 全量** | 完成 P0 58 项 traceability 与交付五件套；依赖中心、引擎健康检查、离线组件包；Workflow v1 有限 DAG runner（无可视化画布） |
| **M3 P1 累计 201 项** | OCR 与转换扩展、批量目录处理、标准验证、批量报告；macOS/Linux 逐平台预览验证 |
| **M4 P2 累计 294 项** | 高级表单、签名、合规与专业能力；跨平台正式发布；插件 SDK 成熟后再开放 |

**每工具交付五件套**：① ToolSpec + Pydantic 参数模型 + Schema/UI Schema；② Operation plan + Engine adapter 映射与保留能力声明；③ 样本与正向/负向/边界/故障测试；④ 用户说明、警告、许可/依赖状态；⑤ Traceability 更新与测试报告（并勾选 `PDF_TOOLBOX_CHECKLIST.md`）。

**开发顺序**：先通用能力（PathPolicy / Artifact / OutputPolicy → DocumentProfile → ToolRegistry / ToolInvoker → FileTransaction → TaskManager / ExecutorSupervisor → 核心 adapters → QML reader & form renderer），再做代表性工具。不因 GUI 容易展示就先堆 UI 后补事务与执行层。

---

## 8. 待产品方拍板的 6 个决策

1. **PyMuPDF 路线（M0 阻断）**：采购商业许可 / 采用 AGPLv3 发行 / 彻底排除？直接决定永久涂黑、文本定位与批注的实现工作量。
2. **产品自身许可证**：MIT / Apache-2.0 / 闭源商业？决定 Tier B/C 依赖能否进入发行包。
3. **永久涂黑**是 MVP 必须项，还是通过独立验收后交付？（R-03 功能发布阻断）
4. **MCP** 默认启用，还是高级设置中手动开启？（当前设计默认需用户主动配置）
5. **是否支持网络盘 / 云同步目录执行文件事务**？（当前设计只保证本地文件系统）
6. **里程碑口径**：是否确认采用 M1 15–20 个代表工具 / M2 P0 58 项（而非 v1.0 的 M1 直接做满 P0）？
