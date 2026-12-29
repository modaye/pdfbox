# OPEN SOURCE REFERENCES — 参考项目与设计取舍

> 上游信息核对日期：2026-12-28。版本、许可证、模型和打包依赖可能变化；正式采用时以锁定 tag/commit 和下载的发行材料为准。

## 1. 参考项目矩阵

| 项目 | 上游资料 | 借鉴什么 | 不照搬什么 |
|---|---|---|---|
| qpdf | [GitHub](https://github.com/qpdf/qpdf) · [手册](https://qpdf.readthedocs.io/) | 专注 PDF 结构变换；CLI/libqpdf 边界明确；Apache-2.0 | 不把 qpdf 当成页面渲染器、OCR 或高层文档语义引擎 |
| pikepdf | [GitHub](https://github.com/pikepdf/pikepdf) · [文档](https://pikepdf.readthedocs.io/) | Python 到 qpdf 的桥接方式；PDF 对象访问与操作 | 不让 pikepdf 对象泄漏到领域层；MPL-2.0 需合规 |
| pypdf | [GitHub](https://github.com/py-pdf/pypdf) · [文档](https://pypdf.readthedocs.io/) | 纯 Python 页面合并/拆分/变换能力；BSD-3-Clause | 不假定它对所有表单/签名/复杂对象都无损 |
| pypdfium2 / PDFium | [GitHub](https://github.com/pypdfium2-team/pypdfium2) · [许可说明](https://pypdfium2-team.github.io/pypdfium2/readme.html) | 跨平台 PDFium 渲染/检查能力；Python binding 和 binary 分层 | 必须带 PDFium 及第三方许可文件；逐平台验证 wheel |
| PyMuPDF | [GitHub](https://github.com/pymupdf/PyMuPDF) · [Licensing](https://pymupdf.io/licensing) | 页面、文本、注释、涂黑等成熟 API 可作为功能参考 | AGPLv3/商业双许可；未获得适当许可不得进入默认核心包 |
| OCRmyPDF | [GitHub](https://github.com/ocrmypdf/OCRmyPDF) · [文档](https://ocrmypdf.readthedocs.io/) | 把 PDF OCR 拆成多阶段流水线；可选 sidecar/插件/外部依赖思路 | 不将它当作全部 OCR 模型；依赖、语言包、MPL 义务逐项核验 |
| Tesseract | [GitHub](https://github.com/tesseract-ocr/tesseract) | OCR 引擎与语言数据分离；Apache-2.0 核心代码 | 不忽略 Leptonica、语言数据和二进制包中的其他许可 |
| Docling | [GitHub](https://github.com/docling-project/docling) · [Architecture](https://docling-project.github.io/docling/concepts/architecture/) | 格式后端与 pipeline 分离；中间 Document Representation；可配置 pipeline | MIT 代码不代表全部模型权重也为 MIT；不把大型模型塞核心安装包 |
| JSON Forms | [Architecture](https://jsonforms.io/docs/architecture) | Schema-driven core 与 UI-specific renderer 分离；custom renderer | 官方主要 renderer 是 React/Angular/Vue；本项目要自己实现 QML renderer |
| Qt Quick PDF | [Qt 6 Docs](https://doc.qt.io/qt-6/qtquick-pdf-qmlmodule.html) | 复用 PdfDocument、PdfMultiPageView、PdfSearchModel、PdfSelection 等基础组件 | 不认为 Qt PDF 已提供完整产品体验或解析隔离 |
| Gotenberg | [Docs](https://gotenberg.dev/docs/about) · [Routes](https://gotenberg.dev/docs/getting-started/routes) | 将 PDF pipeline stage、Office converter、read/validate 路由分开；无状态请求处理思想 | 其 Docker/HTTP 服务架构不适合直接照搬为本地桌面进程模型 |
| Stirling-PDF | [GitHub](https://github.com/Stirling-Tools/Stirling-PDF) | 大量 PDF 工具分类、功能覆盖与许可文件管理可作产品研究 | 当前 repo 的不同目录可能有不同许可证；不把顶层 MIT 推断为所有组件 MIT |
| veraPDF | [GitHub](https://github.com/veraPDF/veraPDF-library) | 标准验证作为独立能力；专业 PDF/A 与 PDF/UA 检查 | 双许可证 GPLv3+/MPLv2+；逐组件选定合规路径 |

## 2. 关键观察

### 2.1 qpdf 不等于通用 PDF 引擎

qpdf 官方定位是 content-preserving PDF transformation，处理结构、加密、拆分合并等，但不负责渲染或文本抽取。故在架构上应把它当作结构操作 adapter，而不是唯一 PDF 引擎。

### 2.2 OCRmyPDF 是 pipeline 案例，不是模型选择答案

它展示了如何将 OCR 工作流组织成多个步骤，并依赖 Tesseract 等外部组件。PDF Toolbox 应学习其阶段可追踪、可配置和 sidecar 思路，但要为每个阶段定义 TaskContext、取消和页级恢复。

### 2.3 Docling 的中间表示值得借鉴

Docling 按格式选择 backend，再由 pipeline 执行，并输出统一 DoclingDocument。PDF Toolbox 可以借鉴“解析结果先归一化”的想法，但不需要把所有普通 PDF 编辑操作都转换成大型文档理解 IR。

### 2.4 JSON Forms 不会自动解决 QML 表单

其 core 不依赖 UI 技术并有 React/Angular/Vue bindings。我们的目标是借鉴 schema + renderer 的分离方式，定义小而稳定的 UI Schema 子集，然后实现 QML renderer。

### 2.5 Qt Quick PDF 是 viewer component toolkit

官方模块列出多页 viewer、page image、search、selection、bookmark 等 QML types。这足够作为阅读器底座候选，但缩略图策略、任务管理、搜索体验、工具交互、权限与性能仍由产品负责。

## 3. 上游核对链接

- [PyMuPDF License](https://pymupdf.io/licensing) — AGPLv3 / commercial license。
- [PySide6 Licensing](https://doc.qt.io/qtforpython-6/) — LGPLv3/GPLv3 与 Qt commercial license。
- [Qt LGPL obligations](https://www.qt.io/development/open-source-lgpl-obligations)。
- [qpdf License](https://github.com/qpdf/qpdf/blob/main/LICENSE.txt) — Apache-2.0。
- [pikepdf license/source](https://github.com/pikepdf/pikepdf) — MPL-2.0。
- [pypdf license](https://github.com/py-pdf/pypdf/blob/main/pyproject.toml) — BSD-3-Clause。
- [pypdfium2 licensing](https://pypdfium2-team.github.io/pypdfium2/readme.html) — Apache-2.0/BSD-3-Clause plus PDFium dependency licenses。
- [OCRmyPDF license](https://github.com/ocrmypdf/OCRmyPDF) — MPL-2.0。
- [Tesseract license](https://github.com/tesseract-ocr/tesseract) — Apache-2.0; dependency licenses remain relevant。
- [Docling architecture](https://docling-project.github.io/docling/concepts/architecture/) and [license](https://github.com/docling-project/docling)。
- [JSON Schema specification](https://json-schema.org/specification) — 2020-12。
- [MCP JSON Schema usage](https://modelcontextprotocol.io/specification/2025-11-25/basic/index) — default dialect 2020-12。
- [veraPDF licensing](https://github.com/veraPDF/veraPDF-library) — GPLv3+ / MPLv2+。
- [LibreOffice licenses](https://www.libreoffice.org/licenses/) — MPLv2.0 base plus code from projects under other licenses。

## 4. 采用项目的选择门禁

任何上游项目被引入前，必须记录：

- GitHub/GitLab 上游地址和准确 release/tag/commit。
- 维护活跃度、security policy、release cadence。
- Python ABI/OS/ARM64 wheel 支持矩阵。
- license SPDX 和随包 license files。
- 是否包含模型、字体、语言文件或额外二进制。
- 输入输出能力、特性保留矩阵。
- Crash/cancel/timeout 行为。
- 真实 corpus 的 benchmark 和错误率。
- 替代项目与退出策略。
