# DOMAIN — PDF 领域模型与 Operation 架构

## 1. 核心原则

领域层表达用户对 PDF 的语义，不表达某个 PDF 库的 API。`pypdf.PageObject`、`pikepdf.Pdf`、MuPDF page、PDFium page handle 都不得穿过 Engine Adapter 边界。

核心对象：

- `DocumentRef`：用户提供的输入文件引用，不持有底层解析器句柄。
- `DocumentFingerprint`：文件身份/版本指纹，用于缓存失效、变更检测和任务复现。
- `DocumentProfile`：只读探测得到的特征清单；不是一个简单的 `scanned/text` 分类。
- `Operation`：可复用领域操作。
- `ExecutionPlan`：工具参数展开后的确定性执行计划。
- `Artifact`：输出或中间产物的元数据。
- `OperationOutcome`：操作结果、警告和质量检查结果。
- `FeatureRequirement` / `FeaturePreservation`：输入/输出特性保留契约。

## 2. DocumentProfile

建议模型（字段可随版本扩展）：

```python
@dataclass(frozen=True)
class DocumentProfile:
    fingerprint: DocumentFingerprint
    byte_size: int
    pdf_version: str | None
    page_count: int | None
    encrypted: bool | None
    password_required: bool | None
    has_text: Evidence | None
    has_images: Evidence | None
    has_forms: Evidence | None
    has_signatures: Evidence | None
    has_bookmarks: Evidence | None
    has_attachments: Evidence | None
    has_embedded_fonts: Evidence | None
    page_geometry_summary: tuple[PageGeometry, ...]
    structural_warnings: tuple[ProfileWarning, ...]
    probe_engine: str
    probe_engine_version: str
    confidence: float | None
```

### 2.1 不要做一个互斥的 PDF 类型字段

“文本型 / 扫描型 / 混合型”可以作为 UI 展示的派生标签，但不应该是领域事实的唯一表达。真实 PDF 可同时有文字层、扫描页、表单、数字签名和嵌入附件。

### 2.2 证据和未知值

- `True`：探测器有足够证据确认存在。
- `False`：探测器完成了相应检查并确认不存在。
- `None/Unknown`：未检查、检查不完整或解析器无法确认。

不能把 `Unknown` 当成 `False`。引擎路由在关键特性未知时必须拒绝高风险自动操作，或要求用户明确接受不确定性。

### 2.3 Profile 缓存

按 fingerprint + probe engine version + probe options 缓存，而不是按路径缓存。文件内容变化必须使旧 profile 失效。探测应是只读操作，不得自动修复或重写输入。

## 3. Operation 分层

建议初始领域能力集合：

| 能力组 | 领域 Operation | 示例用户工具 |
|---|---|---|
| Inspection | inspect, validate-structure, extract-metadata, list-attachments | PDF 信息、完整性检查、元数据查看 |
| Page composition | select-pages, reorder-pages, import-pages, remove-pages | 合并、拆分、提取、删除、插入、调整顺序 |
| Page transform | rotate-pages, crop-pages, resize-pages | 旋转、裁剪、调整页面尺寸 |
| Content overlay | add-watermark, add-page-number, stamp | 水印、页码、印章 |
| Security | encrypt, decrypt, sanitize, redact | 加密、解密、清理、永久涂黑 |
| Extraction | extract-text, extract-images, extract-tables | 文本、图片、表格提取 |
| Recognition | rasterize, recognize-text, apply-ocr-layer | OCR |
| Conversion | convert-to-image, convert-to-docx, convert-from-image | 格式转换 |
| Forms | inspect-form, fill-form, flatten-form | 表单查看、填写、扁平化 |
| Signature | inspect-signature, verify-signature, sign-pades | 签名查看、验证、签署 |
| Standards | validate-pdfa, validate-pdfua | 标准验证 |

Operation 不需要全部都做成独立插件。先用普通 Python 服务/函数实现，只有需要替换、隔离或额外依赖的能力才跨 Engine Port。

## 4. Tool ≠ Operation ≠ Engine

例：

- Tool `pdf.split`：用户表达“按范围拆分”。
- Operations：`inspect-document` → `select-pages` → `write-artifacts` → `validate-output`。
- Engine：qpdf 或 pypdf adapter 执行页面结构操作。

另一个 Tool `pdf.extract_pages` 也会复用 `select-pages` 和 `write-artifacts`，但参数与输出布局不同。

不要为每个工具新建一个 PDF 引擎类。也不要把用户界面概念直接变成 Operation（例如 `show-success-toast` 不是领域操作）。

## 5. Feature Preservation（必须引入）

支持的特性至少包括：

- bookmarks / outline
- AcroForm fields / XFA（如果支持则单独声明）
- digital signatures / signature dictionaries
- embedded files / attachments
- metadata / XMP
- document information dictionary
- page labels
- annotations / links
- tagged structure / accessibility tags
- encryption / permissions
- embedded fonts / color profiles

对于每个输入特性、每个输出操作，指定：

`preservation = guaranteed | best_effort | dropped | unknown | not_applicable`

`guaranteed` 必须有针对版本范围的测试证据；不能仅靠库文档中“supports forms”之类的营销描述。对于会使数字签名失效的操作，明确记录 `invalidated`，不可伪装成 `dropped` 或 `preserved`。

### 用户策略

- `strict`：关键特性保留无法保证时拒绝执行。
- `balanced`：允许非关键特性以警告形式丢失；关键特性仍要求确认。
- `best_effort`：用户明确允许尽力处理，但报告实际丢失特性。

首期 GUI 默认 `balanced`；MCP/CLI 非交互模式默认 `strict` 或显式策略参数。

## 6. 页码与范围语义

统一使用用户可见的 **1-based 页码**。页面范围端点定义为 inclusive，例如 `1-3,5,8-10`。在 adapter 边界再转换为库内部索引。禁止不同工具分别采用 0-based/1-based 或 inclusive/exclusive 而不标注。

空范围、越界、重复范围、反向范围应在计划阶段验证，不要等引擎执行到一半才发现。

## 7. 文档会话与资源所有权

`DocumentSession` 是短生命周期对象，负责管理特定 adapter 的打开句柄和 close。不得存储在长期 SQLite 记录中，也不得从 Worker 跨进程序列化。读取预览可以有 GUI 会话，但对文件的修改仍须通过执行计划与事务层。

## 8. Operation 设计检查

每个 Operation 必须写清：

1. 输入对象与前置条件。
2. 对输入文档特性的要求。
3. 输出 Artifact 类型和数量。
4. 可接受的 Feature Preservation 策略。
5. 幂等性与重试语义。
6. 取消边界。
7. 能否使用流式/分块执行。
8. 成功后的独立验证方式。
9. 安全风险级别。

## 9. 专项领域原则

### 9.1 永久涂黑

永久涂黑不是绘制黑色矩形。必须有真实内容移除阶段，并在输出副本中验证可检索文本、页面资源、注释、表单、附件和相关元数据。具体验证范围要依实际涂黑语义与 PDF 结构定义。失败即不得标记“安全涂黑成功”。

### 9.2 数字签名

区分：签名外观、数字签名数据、证书链验证、可信时间戳、LTV/PAdES 等级。任何会改写已签名字节范围的操作都需要单独判断签名状态。签名验证结果必须包含验证时间、信任库、算法和验证策略版本。

### 9.3 PDF→Word

输出 DOCX 不是单一“保真度分数”可以表达。质量报告应按文字、阅读顺序、表格、图片、位置、段落样式和分页分别报告。对复杂版面可以输出“建议人工复核”，不能仅因文件生成成功就记为通过。
