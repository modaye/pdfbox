# v2.0.0 架构审核设计 · 吸收对照表

> 对照对象：`ARCHITECTURE.md`（v1.0 评审稿）、`PROJECT_DECISIONS.md`、`PDF_TOOLBOX_CHECKLIST.md`（16 域 / 294 项）
> 审核包：`PDF_Toolbox_Architecture_v2.0.0/`（30 文件，含 16 篇 docs、8 份 ADR、示例契约与 3 个模板）
> 日期：2026-12-28

---

## 0. 总评

v2.0.0 质量明显高于 v1.0，核心价值不在"补充细节"，而在**把 v1.0 里含糊或自相矛盾的地方变成可执行、可验证的硬约束**：

1. 发现并阻断了一个真实的法律冲突：v1.0 一边声明"自身 MIT/Apache-2.0 兼容"，一边把 AGPLv3/商业双许可的 PyMuPDF 放在默认核心引擎位置。
2. 把"294 项工具"拆成 Tool / Operation / Engine 三层，避免 294 份重复实现。
3. 把"原子写入""自动降级""支持取消"这些笼统说法，落实到 staging、journal、recovery、12 状态机、进程树终止与特性保留契约。
4. 明确了 MCP / CLI / GUI 的权限边界，不把 GUI 弹窗当作 MCP 的安全机制。

**结论：以 v2.0.0 为架构基线，吸收 v1.0 的交互审核闭环与 PDF→Word 调研细节，修补 v2.0.0 缺失的 294 项映射。**

但 v2.0.0 自己声明了一个关键前提：审稿人**没有拿到** `PDF_TOOLBOX_CHECKLIST.md` 与 `PROJECT_DECISIONS.md`，因此 294 项清单尚未逐条映射，`templates/TOOL_CATALOG_TRACEABILITY.csv` 目前是空表。这件事必须由我们补上，不能当作已完成。

---

## 1. 重大冲突与裁决（6 项）

### C-01｜PyMuPDF 许可：v1.0 的硬性缺陷，必须采纳 v2.0.0

| | v1.0 | v2.0.0 |
|---|---|---|
| 定位 | `ARCHITECTURE.md` 列为默认核心引擎；涂黑明确用 `add_redact_annot` / `apply_redactions` | ADR-007 / `DEPENDENCIES` / R-01：**不进默认发行包**，M0 阻断 |
| 依据 | 仅按 API 成熟度选型 | PyMuPDF/MuPDF 为 AGPLv3 或商业许可；与"自身 MIT/Apache-2.0 兼容"冲突 |

**影响范围**：涂黑、文本定位、批注、部分渲染与提取能力的实现方案都要重选。v1.0 中"涂黑统一用 PyMuPDF"的表述作废。

**裁决建议**：采纳 v2.0.0，将默认核心引擎改为 `qpdf + pypdf + pypdfium2 + pdfminer.six`（`pikepdf` MPL-2.0 作为受控适配器）。同时**必须由产品方拍板**：采购 PyMuPDF 商业许可 / 采用 AGPL 发行 / 彻底排除。在拍板前，M0 不得将依赖 PyMuPDF 的功能列入里程碑；永久涂黑与 PAdES 走独立 RedactionAdapter / SignatureAdapter 门禁。

> 这是本轮审核最有价值的一条。v1.0 若直接开工，写到第 30 个工具才会撞上分发合规问题，返工成本极高。

### C-02｜工具标识与分层：从"一工具一实现"改为三层

| | v1.0 | v2.0.0 |
|---|---|---|
| ID | `ToolSpec.id = "P-02"`（清单编号兼公共 API） | 稳定语义 ID `pdf.split`；`catalog_refs = ("P-02",)` 仅做追踪 |
| 结构 | `ToolSpec.run()` 直接调引擎 | Tool（用户意图）→ Operation（领域语义）→ Engine Adapter（技术实现）；`build_plan()` 编译为 `ExecutionPlan` |
| 风险 | 294 个工具各自调 PDF 库，重复处理安全/特性/事务（R-09） | 复用 Operation；GUI/CLI/MCP 通过同一 `ToolInvoker` |

**裁决建议：采纳 v2.0.0**。清单编号 `P-02` 保留在 `PDF_TOOLBOX_CHECKLIST.md` 和 `TOOL_CATALOG_TRACEABILITY.csv` 中作为 `catalog_ref`，不再作为对外 API ID。注意 v2.0.0 也提醒"不要把简单函数过度抽象成插件"，Operation 先用普通 Python 服务实现。

### C-03｜文件事务：纠正"os.replace 就等于多输出原子"

| | v1.0 | v2.0.0 |
|---|---|---|
| 写入 | `tempfile.TemporaryDirectory` + `os.replace` | staging 必须与目标**同文件系统**；跨卷 rename 会退化为复制删除 |
| 多输出 | 未区分 | 优先整体提交为一个新目录；跨路径时用 TransactionManifest + journal + backup + recovery，并明确**不承诺全局原子性** |
| 状态 | 成功 / 失败 / 取消 | 增加 `recovery_required`、`interrupted`、`committing`；UI 必须标 `partial_commit` |

**裁决建议：采纳 v2.0.0**。拆分（P-02）和批量工具天然多输出，v1.0 的描述会给出错误的安全承诺。

### C-04｜执行与取消：从"支持取消"到可验证协议

v1.0 写"QThreadPool / ProcessPoolExecutor，支持取消、失败重试与断点续跑"，但 `Future.cancel()` 无法终止已运行的进程任务。

v2.0.0 给出 12 状态机、`cancel_requested → cancelled` 协议、Windows Job Object 进程树终止、每工具声明 `retry_policy` / `idempotency` / `checkpoint_policy` / `partial_output_policy`、以及 10 类必须注入的故障（含 kill、磁盘满、输入在执行中变更、提交第 N 个输出时崩溃）。

**裁决建议：采纳 v2.0.0**。M0 可先实现最小状态机（约 6 个状态）与 Windows 进程树取消，其余状态随 M1 补齐；故障注入清单从第 1 个文件事务起就执行。

### C-05｜引擎路由与特性保留：未知 ≠ 不存在

v1.0 的前置分类（`scanned/text`）过于粗糙，且"外部引擎不可用时自动降级"没有边界。v2.0.0 的关键修正：

- `DocumentProfile` 用 `Evidence = True | False | Unknown`，不允许把 `Unknown` 当 `False`；按 fingerprint + probe engine version 缓存。
- `FeaturePreservation = guaranteed | best_effort | dropped | unknown | not_applicable`，签名失效单独标 `invalidated`；`guaranteed` 必须有版本/样本/回归证据。
- 用户策略 `strict / balanced / best_effort`：GUI 默认 `balanced`，非交互的 CLI/MCP 默认 `strict`。
- 降级只允许在**写入最终目标之前**发生；验证失败不是降级理由；签名验证、永久涂黑、安全清理禁止静默降级。
- 输出验证必须是**独立 parser/renderer**，不能"同一库写完自己打开"就算通过。

**裁决建议：全部采纳**。这批约束直接决定 294 项工具会不会悄悄损坏用户的书签、表单、签名和附件。

### C-06｜性能预算：先测 baseline，再冻结数字

v1.0 直接写死"1000 页 60 fps / 内存 ≤400 MB / 启动 ≤1.5 s"。v2.0.0 指出这些数字在硬件与样本未定义时不可验证，要求 M0 先取真实 baseline 再冻结预算，性能阈值用重复测量与置信区间。

**裁决建议：采纳方法论**；v1.0 的数字降级为"初始参考目标"（写进 benchmark 配置，不作 CI 硬门禁）。

---

## 2. v2.0.0 的增强点 · 吸收清单

| 编号 | 增强项 | 来源 | 处置 |
|---|---|---|---|
| A-01 | `ToolInvoker` 统一入口（GUI/CLI/MCP/Workflow 不得绕过） | `01_SYSTEM_ARCHITECTURE` / `TOOL_CONTRACT` | **吸收**，取代 v1.0 各自生成调用 |
| A-02 | 依赖方向铁律 + import-linter/AST 在 CI 阻断 | `01_SYSTEM_ARCHITECTURE` | **吸收**，强化 v1.0 的"不 import PySide6" |
| A-03 | 横切基础设施：`Clock` / `IdFactory` / `PathPolicy` / `SecretProvider` / `EventSink` / `ResourceBudget` / `VersionInfo` | `01_SYSTEM_ARCHITECTURE` | **吸收**，测试稳定性与日志脱敏的关键 |
| A-04 | 页码语义统一：1-based、inclusive、adapter 边界转换；空/越界/反向范围在计划阶段校验 | `DOMAIN_ARCHITECTURE` | **吸收**，v1.0 未写明 |
| A-05 | 稳定结果契约 `ToolResult` + `Artifact`（role/sha256/committed）+ 结构化 `ToolError` 错误码，禁止只返 `success: bool` | `TOOL_CONTRACT` | **吸收** |
| A-06 | 共享值对象 `InputDocument` / `OutputPolicy` / `PageRange`；密码用 `password_ref` 不传明文 | `TOOL_CONTRACT` | **吸收** |
| A-07 | Schema lint + 快照 + breaking change 检测；`additionalProperties: false` | `TOOL_CONTRACT` | **吸收**，补强 v1.0 契约测试 |
| A-08 | UI Schema 未知 widget 必须显式报"不支持"，不得静默退化为普通文本框 | `TOOL_CONTRACT` / `DESKTOP_QML` | **吸收** |
| A-09 | `EngineAdapter` 五方法契约 + `EngineCapabilities` 按操作声明 + 确定性排序 tuple | `ENGINE_ARCHITECTURE` | **吸收** |
| A-10 | 签名与涂黑使用独立 Adapter 协议，未验证的 adapter 应标工具不可用 | `ENGINE_ARCHITECTURE` | **吸收** |
| A-11 | 控制面/数据面分离；`TaskContext` 提供 cancel_token、progress、log、checkpoint、resource_budget | `EXECUTION_ARCHITECTURE` | **吸收** |
| A-12 | `TaskRecord` + append-only `TaskEvent`；参数快照中的 secret 替换为引用或 `[REDACTED]` | `EXECUTION_ARCHITECTURE` | **吸收** |
| A-13 | SQLite 只存元数据，单写入服务，迁移版本，WAL 仅限验证过的本地 FS，不用普通复制做备份 | `FILE_TRANSACTION_AND_STORAGE` | **吸收** |
| A-14 | 启动 recovery scan + 幂等恢复；状态不明时不擅自删除可能唯一的用户文件 | `FILE_TRANSACTION_AND_STORAGE` | **吸收** |
| A-15 | 三档网络策略 `offline / local_only / explicit_network`；区分能力元数据与防火墙 | `SECURITY_AND_PRIVACY` | **吸收**，修正 v1.0 "默认零网络=绝对保证"的表述 |
| A-16 | MCP STDIO 默认、只读默认、写限 output root、覆盖默认拒绝、不继承 GUI 权限、PolicyEngine 执行授权 | `SECURITY_AND_PRIVACY` / `CLI_MCP_WORKFLOW` | **吸收** |
| A-17 | CLI 统一 `run <tool-id> --params <json>`，不为 294 项生成上百个顶层参数命令；密码不走命令行 | `CLI_MCP_WORKFLOW` | **吸收**，修正 v1.0 "自动生成 CLI 命令" |
| A-18 | Workflow v1 版本化 DAG JSON + 有限 runner，首期无可视化画布 | `CLI_MCP_WORKFLOW` | **吸收** |
| A-19 | QML Reader 渐进加载：LRU key 含 fingerprint/page/dimensions/DPI/rotation/mode，按字节预算而非图片数 | `DESKTOP_QML_ARCHITECTURE` | **吸收** |
| A-20 | 明确 Qt PDF reader 在桌面进程内，不等于 parser 已沙箱化；M0 需畸形样本验证 | `DESKTOP_QML_ARCHITECTURE` | **吸收** |
| A-21 | Corpus manifest 含来源、许可、sha256、features、expected；黄金输出不比整文件 hash，按结构/语义/视觉/安全分维断言 | `TESTING_AND_QUALITY` | **吸收**，细化 v1.0 的黄金文件测试 |
| A-22 | CI Gate 加入 import boundary、schema/registry lint、transaction fault injection、license/SBOM audit、packaged smoke test | `TESTING_AND_QUALITY` | **吸收** |
| A-23 | 依赖三级分发（核心随包 / 可选离线组件包 / 用户自装）+ lockfile + SBOM + THIRD_PARTY_NOTICES | `DEPENDENCIES_LICENSES_DISTRIBUTION` | **吸收**，回答 v1.0 待决问题 2 |
| A-24 | 许可证 Tier A/B/C 分层；Qt/PySide6 模块级 LGPL 合规清单；发行前 clean VM 离线验证 | `DEPENDENCIES_LICENSES_DISTRIBUTION` | **吸收**，回答 v1.0 待决问题 1 的合规部分 |
| A-25 | ADR 机制 + Definition of Ready / Done + SemVer 分层版本策略 | `CHANGE_CONTROL` | **吸收** |
| A-26 | M0 六大 Workstream + Exit Criteria + 红线能力门禁；每工具"交付五件套" | `IMPLEMENTATION_ROADMAP` | **吸收**，升级 v1.0 的"四件套" |

---

## 3. v1.0 必须保留、v2.0.0 未覆盖的部分（4 项）

| 编号 | 内容 | 位置 | 理由 |
|---|---|---|---|
| K-01 | **交互审核与优化闭环**：PR 自动出三平台预览构件 + 演示录制、结构化 Review Rubric、10–15 个真实任务的可用性测试、GUI 内一键反馈（脱敏诊断包）、社区样本飞轮、争议交互用特性开关 + A/B 任务测试 | `PROJECT_DECISIONS.md` §4.3 | v2.0.0 的 `TESTING_AND_QUALITY` 只覆盖工程测试，不含"让别人审核优化"的产品闭环；这正是用户重点要求 |
| K-02 | **PDF→Word 具体调研结论**：pdf2docx 0.5.13 已停止主动维护（2026-03 改 MIT，最后提交 2026-05）；Docling/MinerU 4.5/Marker 不直接导出 DOCX，需 pandoc/python-docx 二段式；Word COM 与 Aspose/Adobe 的适用边界；质量分维度报告（文字/阅读顺序/表格/图片/位置/样式/分页） | `PROJECT_DECISIONS.md` §2、`DOMAIN_ARCHITECTURE` §9.3 | v2.0.0 只说"不要固定串联"，没有具体引擎事实，容易重新踩坑 |
| K-03 | **294 项清单与 16 域分类**、优先级 P0 58 / P1 143 / P2 93，以及逐项状态勾选 | `PDF_TOOLBOX_CHECKLIST.md` | v2.0.0 审稿时未拿到该文件；需由我们填充 `TOOL_CATALOG_TRACEABILITY.csv` |
| K-04 | **批注与叠加编辑的画布交互设计**（A 域 20 项、E 域 22 项）：v2.0.0 桌面文档把 Reader 定位为只读，未展开批注/水印/页码/印章等交互形态 | v1.0 L1 表现层 | 这部分是工具箱的核心体验，需在 M1 UI 设计时补齐 |

---

## 4. 信息不一致 · 需复核（不急于下结论）

| 项 | 差异 | 处置 |
|---|---|---|
| Darkline 许可与身份 | v1.0 / `PROJECT_DECISIONS.md`：已调研 `anomalyco/darkline`，MIT/Apache-2.0；v2.0.0 `DEPENDENCIES` / R-16：称"无法依据项目准确身份确认"，不进白名单 | 审稿人未核实上游，非技术反驳。M0 红线决策时以锁定 tag 复核一次；**本阶段仍不引入，结论不变** |
| MCP 规范版本引用 | v1.0 记 2026-07-28；v2.0.0 引用 2025-11-25 规范页 | 两者结论一致（默认 JSON Schema 2020-12）；实现时以所用 MCP SDK 实际支持的子集为准，不依赖文档日期 |
| 里程碑口径 | v1.0：M1 = P0 58 项；v2.0.0：M1 = 15–20 个代表工具，M2 才完成 P0 58 项 | **建议采纳 v2.0.0**：M0 是架构门禁、M1 是可安装 MVP、M2 才是 P0 全量，更贴近真实工期 |

---

## 5. 需要产品方拍板的 6 个问题

v2.0.0 提出的 5 个战略问题全部有效，另补第 6 项：

1. **PyMuPDF 路线**：采购商业许可 / 采用 AGPLv3 发行 / 彻底排除？（M0 阻断，直接决定涂黑与文本定位工作量）
2. **产品自身许可证**：MIT / Apache-2.0 / 闭源商业？（决定 Tier B/C 依赖能否使用）
3. **永久涂黑**是 MVP 必须项，还是通过独立验收后交付？（R-03 功能发布阻断）
4. **MCP** 默认启用还是高级设置中手动开启？（v2.0.0 默认需用户主动配置）
5. **是否支持网络盘 / 云同步目录执行文件事务**？（v2.0.0 建议首期只保证本地 FS）
6. **里程碑口径**是否采用 v2.0.0 的 M1 15–20 个代表工具 / M2 P0 58 项？

---

## 6. 吸收后的统一基线

- 架构主体采用 **v2.0.0**：`ToolInvoker` 统一入口 + Tool/Operation/Engine 三层 + `DocumentProfile`/`FeaturePreservation` + 12 状态任务机 + `FileTransaction`/journal/recovery + 独立验证与故障注入 + MCP 最小权限 + 许可证门禁。
- 保留 **v1.0** 的交互审核闭环（K-01）、PDF→Word 调研细节（K-02）、294 项功能清单（K-03），并补上批注/叠加画布交互设计（K-04）。
- 默认核心引擎改为 `qpdf + pypdf + pypdfium2 + pdfminer.six`；`pikepdf`、`OCRmyPDF` 为 MPL 受控依赖；`PyMuPDF` 冻结，等待第 1 题拍板；`Darkline` 维持"本阶段不引入"。
- **M0 第一项实际工作**：读取 `PDF_TOOLBOX_CHECKLIST.md` 的 294 行，填充 `templates/TOOL_CATALOG_TRACEABILITY.csv`，为每项分配 `stable_tool_id`、`operations`、`risk_level`、`engine_candidates`、`m1_mvp`；否则 v2.0.0 的 M0 Exit Criteria 第 6 条无法通过。
