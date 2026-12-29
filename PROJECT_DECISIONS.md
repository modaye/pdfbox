# PDF 工具箱 · 决策与工程约定

> 本文件记录调研结论、技术选型、架构决策与"为什么否掉某方案"，避免后续重复论证。
> 功能逐项进度见 `PDF_TOOLBOX_CHECKLIST.md`（294 项）；v2.0.0 审核对照见 `V2_REVIEW_RECONCILIATION.md`；正式架构见 `ARCHITECTURE.md`（v2.1 融合基线）。最后更新：2026-12-28。

---

## 1. 项目定位与范围

- **目标**：本地优先、离线可用的跨平台桌面 **PDF 工具箱**，覆盖页面操作、转换、OCR、压缩、批注、安全、表单、批量自动化等 294 项功能。
- **明确不做（本阶段）**：正文级内容流文字编辑（像 Word 一样改 PDF 原段落并自动重排）。已验证 Darkline 具备该能力，后续可单独立项或以 CLI 引擎形式接入。
- **优先级**：P0 58 项（MVP）→ P1 143 项（成熟工具箱）→ P2 93 项（专业/合规/企业）。

## 2. 调研结论速记

### pyzed（albakore/pyzed）
- Rust + Iced 0.14 的 Python GUI；README 称 `import pyzed` 约 35 ms。
- 官方基准（`benchmarks/`，2026-10-19，Pyzed 1.2.0，无 GPU/Xvfb + Mesa lavapipe）：import 35 ms；首帧 10/1000 行 165/243 ms（tiny-skia 118/175 ms）；RSS 151/161 MB（tiny-skia 48/57 MB）；更新 1000 行 18 ms（tiny-skia 15 ms）；安装体积结论约 30 MB（但图表与原始 JSON 缺 pyzed 的 `install_mb`），PyPI 1.16.0 wheel 13.7–18.0 MB。
- 1.2.0 → 1.16.0（2026-11-28）新增虚拟列表/表格、`@pz.memo`、`pz.Component` 缓存、拖放、路由、`pz.Store`、电子表格等，性能数据已过时。
- **没有 PDF 文本层/批注组件生态**，无读屏无障碍，故不作为主界面。

### PDF → Word 转换
- `pdf2docx` 0.5.13：Artifex 已**停止主动维护**（2026-03 改 MIT，最后提交 2026-05），仍是开源版式还原基线，需锁版本或 fork。
- Docling / MinerU 4.5 / Marker：AI 语义解析强（MinerU 4.5 Standard OmniDocBench 1.6 = 95.71；Marker balanced 80.5 @16.9 pg/s），但**均不直接导出 DOCX**，需 pandoc/python-docx 二段式。
- 商业高保真：Adobe PDF Services / Acrobat、Aspose.PDF（`ENHANCED_FLOW`）；Word COM 对文字型 PDF 效果佳但依赖本机 Office。
- **结论**：按 PDF 类型分流引擎，不追求单一转换器。

### Darkline（anomalyco/darkline）
- Rust + Rune 自研栈，内容流级直接文本编辑（`Op::EditText`）、永久涂黑、AcroForms、PAdES B-B/B-T/B-LT/B-LTA、离线 OCR、CLI + MCP、WASM 版；v1.7.9、~2k stars、MIT/Apache-2.0。
- **本阶段不引入**，保留为后续正文级编辑或高级签名引擎的可选外部进程。

### GenUI / JSON 描述界面
- 2026 的 GenUI 指 AI 按意图实时生成界面（A2UI 1.0 / MCP Apps / AG-UI）；A2UI 官方渲染器无 QML。
- **结论**：不用 GenUI 做主界面；吸收"JSON Schema 描述工具参数 + JSON Forms UI Schema 描述布局"的思路。

## 3. 技术架构决策

| 决策项 | 方案 | 理由 |
|---|---|---|
| 界面框架 | **PySide6 + Qt Quick (QML)** | 声明式增量绑定、成熟组件与工具链、LGPL、有 a11y；相比 Pyzed 有 Qt Pdf 与生态优势 |
| 阅读器 | **Qt Pdf QML 组件**（PDFium 内核） | `PdfMultiPageView`、`PdfSelection`、`PdfSearchModel`、`PdfBookmarkModel` 等现成 |
| PDF 引擎（v2.0.0 修订） | 默认核心 **qpdf + pypdf + pypdfium2 + pdfminer.six**；`pikepdf` / `OCRmyPDF` 为 MPL-2.0 受控依赖；**PyMuPDF 冻结，不进默认核心包** | v1.0 把 AGPLv3/商业双许可的 PyMuPDF 列为默认核心，与"自身 MIT/Apache-2.0 兼容"冲突；见 ADR-007 与 R-01（M0 阻断） |
| 转换与专业引擎 | **可插拔**（pdf2docx、MinerU/Marker、Aspose/Adobe 可选） | 按文档类型分流；商业引擎做可选插件 |
| 参数与界面描述 | **单一真源**：Pydantic v2 → JSON Schema 2020-12（= MCP `inputSchema` 默认版本）+ JSON Forms UI Schema（`Control`/`Group`/`Layout`/`Categorization`/`Rule`） | 不重造语义；一份描述驱动 QML 表单、CLI、工作流、MCP |
| 自研渲染层 | 仅写"Schema → QML 控件"映射（约几百行），受限 UI Schema 子集 + 自定义 widget 注册表 | 不引入 A2UI/json-render 运行时；不在 QML 中实现完整 JSON Schema 解释器 |
| 工具分层与入口 | 稳定语义 ID（如 `pdf.split`，清单号 `P-02` 仅作 `catalog_ref`）；Tool → Operation → Engine 三层；GUI/CLI/MCP/Workflow 统一走 `ToolInvoker` | 避免 294 项各自实现 PDF 调用与安全逻辑（R-09） |
| 引擎路由与特性保留 | `DocumentProfile`（`True/False/Unknown` 证据）+ `FeaturePreservation`（`guaranteed/best_effort/dropped/unknown/invalidated/not_applicable`）+ 硬约束筛选与确定性排序 | 未知不等于不存在；签名/涂黑/清理禁止静默降级；输出须独立 parser 验证 |
| 文件事务与执行 | staging 同文件系统 + journal/backup/recovery；不承诺跨多路径全局原子性；控制面/数据面分离；Windows 进程树终止 | 修正"os.replace 即多输出原子"与"`Future.cancel()` 即取消"两处不实假设 |
| MCP 与权限 | STDIO 默认、只读默认、写入限 output root、overwrite 默认拒绝；权限由 `PolicyEngine` 执行，GUI 确认不继承给 MCP | `annotations` 不是安全控制；本地工具不默认暴露 TCP 端口 |
| 分发 | `pyside6-deploy` + 按需裁剪 Qt 模块；依赖三级分发（核心随包 / 可选离线组件包 / 用户自装）+ lockfile + SBOM | 控制体积（原始 PySide6 安装约 238 MB）；完成 Qt 模块级 LGPL 合规审查 |

**被否方案（避免重复讨论）**：Pyzed 主界面（缺 PDF 生态与 a11y）、纯 Web 主界面（本地大文件/离线/桌面集成成本高）、自研正文级编辑引擎（等于重做 Acrobat）、GenUI 主界面（确定性核心工作流不需要运行时生成 UI）、A2UI 协议做参数表单（过度设计且无 QML 渲染器）、**PyMuPDF 进入默认核心发行包**（AGPLv3/商业许可冲突，待产品方拍板是否采购商业授权）、**294 项各自直连 PDF 库**（维护爆炸）、**跨路径多文件全局原子性承诺**（普通文件系统无法保证）。

## 4. 测试与交互审核方案

### 4.1 测试分层
1. **单元与黄金文件测试（pytest）**：每个引擎函数纯函数化（输入路径 + 参数模型 → 输出文件 + 结果报告）；比对页数、文本哈希、表格数、元数据、像素差分阈值；所有输出写临时目录，禁止覆盖源文件。
2. **Schema 契约测试**：每个工具的 Pydantic 模型能导出合法 JSON Schema 2020-12；UI Schema 的 `scope` 必须指向已存在属性；`Rule` 的 condition 合法；CLI/MCP 工具描述与之一致。
3. **样本库 `corpus/`**（质量基石）：
   - `mini/`：1–3 页小文件，CI 每次全跑；
   - `standard/`：单栏、双栏、中文、合并单元格表格、扫描件、表单、签名、加密、书签、附件、OCG 图层、1000 页大文档；
   - `adversarial/`：坏 xref、恶意 JS、路径穿越附件、JBIG2、循环引用、超大图片、密码保护；
   - `community/`：用户提交脱敏样本（形成回归飞轮）；
   - `corpus/LICENSES.md` 记录来源与许可；另配合成 PDF 生成器，按需产出可控样本。
4. **引擎矩阵与质量评分**：同一任务 × 多引擎 × 多平台（Win/mac/Linux）× 渲染后端（GPU/CPU），输出文本相似度、表格结构、版式 diff、耗时、内存峰值的对比报告。
5. **性能基准 `benchmarks/`**：固定机器与脚本，输出可复现 JSON（启动时间、首帧、缩略图 1000 页滚动、批量 100 文件、OCR 吞吐、内存峰值），保留历史趋势防性能回退。
6. **崩溃与安全测试**：坏文件 fuzz（AFL/mini-fuzz 思路）、进程隔离与超时、取消任务、涂黑后底层数据清除校验、离线模式下网络阻断断言。

### 4.2 交互界面测试（QML）
- **QML 组件单测**：`qmltestrunner` + Qt Quick Test（`tst_*.qml`），覆盖表单渲染器、Rule 条件显示、工具选择器、页码范围输入、拖放排序逻辑。
- **Python ↔ QML 桥接测试**：`pytest-qt`（`qtbot`）验证 QObject 属性 notify、信号槽、QAbstractListModel 变更通知、后台任务进度与取消回传。
- **端到端 GUI 自动化**：基于 `QTest` 在 `QQuickWindow` 上注入鼠标/键盘/拖放事件，跑真实任务脚本（如"合并 3 个 PDF → 加水印 → 导出"）；CI 用 `QT_QPA_PLATFORM=offscreen` 或 Xvfb 无头执行。
- **视觉回归**：固定字体/DPI/主题/缩放比，抓关键界面（主窗口、参数面板、阅读器、缩略图页阵、任务队列）与基线图片做像素差分（容差阈值），防止布局漂移。
- **无障碍与键盘测试**：Tab 顺序、焦点环、快捷键全覆盖、a11y 标签与读屏基础检查。

### 4.3 让别人审核与优化（闭环）
1. **每条 PR 自动产出可预览构件**：三平台安装包/便携版 + 自动录制的关键任务演示（截图序列/GIF/视频）与 JSON 测试报告，评审者无需配环境即可打开体验。
2. **结构化评审清单（Review Rubric）**：任务完成时间、错误可恢复性、文案清晰度、视觉一致性、键盘可达性、性能体感、是否误覆盖源文件，逐项打分并留评论。
3. **任务化可用性测试**：准备 10–15 个真实任务（新手/进阶各半），每轮 3–5 人，记录完成率、耗时、求助次数、误操作与录屏；两轮即可定位主要交互问题。
4. **GUI 内反馈入口**：一键提交反馈，自动附带脱敏诊断包（版本、引擎状态、日志、崩溃栈；**不含文档内容，除非用户显式勾选**），自动生成 issue 模板。
5. **样本征集与治理**：GitHub Issues/Discussion 分类（bug / UX / 性能 / 兼容样本），每两周 triage 一次；高频问题转为清单项或新回归样本；社区脱敏样本入 `corpus/community/`。
6. **争议交互用特性开关 + A/B 任务测试**决定，不靠争论；合并前同步更新 `PDF_TOOLBOX_CHECKLIST.md` 状态、验收记录与用户手册截图。

## 5. 实现顺序

按 `ARCHITECTURE.md` v2.1 的 M0–M4 推进：M0 先打通 PathPolicy / Artifact / DocumentProfile / ToolInvoker / FileTransaction / TaskManager 与 qpdf+pypdf+pypdfium2 适配器，再建 QML 阅读器与 Schema 表单渲染器，最后做代表性工具；不因为 GUI 容易展示就先堆 UI 后补事务与执行层。每完成一项在 `PDF_TOOLBOX_CHECKLIST.md` 勾选并记录验收结论。

## 6. v2.0.0 审核吸收与待拍板项

- 详细逐项对照见 `V2_REVIEW_RECONCILIATION.md`：采纳 v2.0.0 的 26 项架构增强（A-01～A-26），保留 v1.0 的 4 项独有内容（K-01 交互审核闭环、K-02 PDF→Word 调研细节、K-03 294 项清单、K-04 批注/叠加画布交互）。
- 里程碑口径改为 v2.0.0：M0 技术验证与架构门禁 → M1 Windows MVP（15–20 个代表工具）→ M2 完成 P0 58 项 → M3 P1 累计 201 项 → M4 P2 累计 294 项。
- 性能数字（启动 ≤1.5 s、1000 页 60 fps、内存 ≤400 MB 等）降级为**初始参考目标**；M0 先在同一机器与固定样本上测 baseline，再冻结 CI 门禁。
- **待产品方拍板**：① PyMuPDF 走商业授权 / AGPL 发行 / 彻底排除；② 产品自身许可证（MIT / Apache-2.0 / 闭源商业）；③ 永久涂黑是否 MVP 必须；④ MCP 默认启用还是手动开启；⑤ 是否支持网络盘/同步盘事务；⑥ 是否认可 v2.0.0 里程碑口径。
- **开工决策（2026-12-28 用户确认）**：商业许可后置，先出成果，不为许可问题阻塞开工。代码开工目录为 `pdf-toolbox/`（与四份文档平级，v2.0.0 审核包留作参考）；默认使用宽松许可核心栈（qpdf/pypdf/pypdfium2/pdfminer.six），**所有 PDF 库严格隔离在 `engines/` 适配器之后**，未来无论走商业授权、AGPL 还是纯宽松替换，都只替换适配器而不改业务代码。M0 首批已落地 `pdf.inspect`（M-01）与 `pdf.split`（P-02）。
- **Workstream A 落地（2026-12-28）**：PySide6 6.12.1 官方 wheel 中 Qt 6 PDF QML 模块实际路径为 `QtQuick.Pdf`（不是 `QtPdf`），已确认包含 `PdfDocument / PdfMultiPageView / PdfPageView / PdfPageImage / PdfSearchModel / PdfBookmarkModel`。因此按架构基线直接采用原生 `QtQuick.Pdf` 阅读器（文本选择、搜索高亮、书签、异步缩略图），不需要自建 `QQuickImageProvider`。界面位于 `pdf-toolbox/src/pdf_toolbox/desktop/`（`qml/` + `bridge/`），入口 `python -m pdf_toolbox.desktop.main`；桥接层仅持有应用状态并通过 `Q_PROPERTY(notify=...)` 驱动 QML，业务统一经 `ToolInvoker` 的后台任务队列执行。表单由 Pydantic v2 JSON Schema 2020-12 + JSON Forms UI Schema 自动生成（含 `dict[str,str]` 的 JSON 编辑控件），`pytest-qt` 8 项桌面测试连同原有 45 项合计 53 项全通过，`QT_QPA_PLATFORM=offscreen` 无 Qt 警告。注意 offscreen 平台下 Qt 无系统字体（0 families），中文与 UI 文本需在真实桌面环境做视觉回归。
