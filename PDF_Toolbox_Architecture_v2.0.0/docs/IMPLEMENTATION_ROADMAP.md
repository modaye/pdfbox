# IMPLEMENTATION ROADMAP — M0 到 M4

## 1. 里程碑原则

阶段按**架构风险和能力覆盖**推进，而不是按工具数量机械平均分配。M0 不交付产品功能数量，先证明架构能承载代表性的 PDF 操作。M1 建立可以真实使用的 Windows MVP。P0/P1/P2 工具清单仍是需求优先级来源，但每项必须先完成 `TOOL_CATALOG_TRACEABILITY.csv` 映射。

## 2. M0 — 技术验证与架构门禁

### Workstream A：桌面/阅读器

- PySide6 + QML 最小应用、主题和模型桥接。
- Qt Quick PDF 打开、搜索、选择、书签、连续阅读验证。
- 大文档渐进渲染与缓存压力测试。
- 打包最小安装包，核对实际 Qt modules 和许可证。

### Workstream B：PDF Engine Spike

- qpdf：检查、加密/解密、页面结构操作候选。
- pypdf：合并、拆分、旋转、页面重排。
- pypdfium2：渲染与图像导出。
- pdfminer.six：文本抽取与位置。
- 形成矩阵：操作、文档特性、平台、性能、异常、许可。

### Workstream C：契约与 QML Schema Form

- 1 个普通参数工具、1 个条件表单工具、1 个页面选择自定义控件。
- Pydantic → JSON Schema 2020-12 验证。
- UI Schema 自建 QML renderer。
- CLI dry-run 与 MCP tools/list/tool call schema 校验。

### Workstream D：Task / Process

- 一个短任务线程执行器。
- 一个外部 subprocess 执行器。
- Windows 进程树取消测试。
- 超时、崩溃、退出与任务恢复测试。

### Workstream E：FileTransaction

- 单文件新建、覆盖备份。
- 多输出 staging/manifest。
- commit 中断注入与恢复。
- 磁盘满/占用/源文件变化。

### Workstream F：红线能力决策

- PyMuPDF 是否采购商业许可，或明确排除。
- 安全涂黑 adapter 及独立验证方案。
- PAdES 供应/实现路线与许可审查。

### M0 Exit Criteria

- 至少 6 个代表性架构 Spike 都有可运行代码与报告。
- GUI/CLI/MCP 同一 ToolInvoker 契约通过。
- 引擎能力矩阵由真实测试生成，不靠猜测。
- 文件事务故障注入无源文件损坏和未报告的部分提交。
- 所有核心依赖许可证路径明确。
- 294 项清单完成 stable ID / Operation / phase / test traceability 的初始映射。
- 尚未通过的风险都有明确 owner 和是否阻断 M1 的决定。

## 3. M1 — Windows MVP（约 15–20 个代表性用户工具）

推荐覆盖而非锁死具体数量：

- 信息与检查：PDF 信息、结构检查、元数据查看、文本提取。
- 页面结构：合并、拆分、提取、删除、旋转、重排。
- 常用增强：添加页码、水印、图片转 PDF、PDF 转图片。
- 文件安全：加密/解密（策略和密码处理合格后）。
- OCR：扫描件 OCR（可选依赖完整）。
- 转换：PDF→Word 作为质量分级试验功能，不做全保真承诺。
- 阅读器：打开、搜索、缩略图、页导航、基础选择。
- 任务中心：取消、错误、重试（仅可安全重试的工具）。

永久涂黑和数字签名若 M0 红线门禁未通过，不因“P0 清单有此项”而仓促纳入正式 MVP。

### M1 Exit Criteria

- Windows clean machine 安装/卸载/升级通过。
- 每个交付工具有完整 ToolSpec、Operation、Engine、测试、用户文档、许可证记录。
- 无 UI 线程重型操作；任务取消与输出事务真实可用。
- 所有成功输出通过工具专属验证。
- CLI 和 MCP 最小稳定 API 与 GUI 共享同一结果契约。

## 4. M2 — P0 58 项完成

- 逐项导入原清单并完成 traceability。
- 扩展常见 PDF 操作和批处理。
- 完整的异常 PDF、加密、表单与文档特性回归。
- 依赖中心、引擎健康检查与离线组件包。
- Workflow v1：有限 DAG runner，无可视化编辑器。

M2 不以“按钮上线”作为完成；每项工具必须通过模板中的 acceptance checklist。

## 5. M3 — P1 累计 201 项

- OCR 与转换扩展。
- 批量目录处理。
- PDF/A 验证与更多文档标准能力（许可/适配器合格后）。
- 批量报告、质量评估、可追溯执行记录。
- macOS/Linux preview：逐平台引擎能力验证。

## 6. M4 — P2 累计 294 项 + 专业版

- 高级表单、签名、合规与专业处理能力。
- 跨平台正式发布。
- 插件 SDK / 外部引擎扩展策略成熟后再开放第三方开发。
- 性能、内存、崩溃率和兼容性达到发布目标。

## 7. 每个工具必须完成的交付五件套

1. ToolSpec + Pydantic 参数模型 + Schema/UI Schema。
2. Operation plan + Engine adapter 映射与保留能力声明。
3. 样本、正向/负向/边界与故障测试。
4. 用户说明、警告、许可/依赖状态。
5. Traceability 更新与测试报告。

## 8. 开发排序

推荐先做通用能力：

1. PathPolicy / Artifact / OutputPolicy。
2. DocumentProfile。
3. ToolRegistry / ToolInvoker。
4. FileTransaction。
5. TaskManager / ExecutorSupervisor。
6. qpdf/pypdf/pdfium adapters。
7. QML reader and schema form renderer。
8. 代表性工具。

不能因为 GUI 容易展示就先堆 UI，再补事务和执行层。
