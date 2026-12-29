# DEPENDENCIES & DISTRIBUTION — 依赖策略、许可证与打包

> 本文是工程筛选与发布管理策略，不构成法律意见。上游项目、wheel、模型和打包产物可能包含不同许可证；必须按实际锁定版本重新审计。

## 1. 许可证分层

### Tier A — 优先进入核心候选

MIT、BSD、Apache-2.0 等宽松许可证，仍需保留版权、NOTICE、专利条款和依赖第三方材料。

候选：

- qpdf — Apache-2.0。
- pypdf — BSD-3-Clause。
- pypdfium2 — Apache-2.0/BSD-3-Clause；PDFium 二进制及其依赖有额外许可文件，随分发保留。
- Tesseract — Apache-2.0；其依赖如 Leptonica 及语言数据仍需清点。
- Docling 代码 — MIT；其模型权重与各原始模型的许可单独核查。
- pdfminer.six — MIT。

### Tier B — 可以考虑，但必须履行特定义务

- LGPLv3：例如 Qt/PySide6 的社区许可路径。必须按 Qt/PySide6 具体模块、动态链接/替换机制、源码获取、notice 与重新链接要求评估。
- MPL-2.0：例如 pikepdf、OCRmyPDF。MPL 是文件级 copyleft；对修改过的 MPL 覆盖文件有源码提供义务，且须保留 notices。
- 多许可证组件：对每个实际分发组件选择并记录合规许可路径。

Tier B 进入安装包前，必须形成组件级合规 checklist，不能只凭“LGPL/MPL 通常允许商业使用”作结论。

### Tier C — 默认不进核心发行包

- AGPL/GPL 强 copyleft 或商业双许可但尚未取得授权的组件。
- 不清楚 license 的项目/二进制。
- 模型权重、字体、语言包或插件许可无法确认的材料。

PyMuPDF/MuPDF 当前公开路线为 AGPLv3 或商业许可。若产品要维持非 AGPL 的闭源/宽松许可发行模式，应取得适用于实际产品、平台和再分发形态的商业授权，或不用它作为默认核心依赖。

## 2. 建议依赖矩阵（2026-12-28 核对）

| 项目 | 上游许可证/说明 | 2.0 建议 | 重要提醒 |
|---|---|---|---|
| PySide6 / Qt | LGPLv3/GPLv3 与商业许可路径 | 采用前先完成 Qt 模块清单及分发合规设计 | 个别 Qt 模块可能只有 GPL；确认 Qt PDF/Quick 相关模块在锁定版本的许可 |
| qpdf | Apache-2.0 | 核心候选 | 不渲染 PDF，不做高层文本布局；低层结构操作 |
| pypdf | BSD-3-Clause | 核心候选 | 复杂文档特性需回归验证 |
| pypdfium2 | Apache-2.0/BSD-3-Clause + PDFium 第三方依赖 | 渲染/转换候选 | 二进制 wheel 附带 PDFium 及第三方 license；平台覆盖需实测 |
| pikepdf | MPL-2.0，基于 qpdf | 可选适配器 | 检查 Python 包及二进制依赖、MPL notice/源码义务 |
| PyMuPDF | AGPLv3 或商业许可 | 不默认捆绑 | 取得有效商业授权后再单独决策 |
| OCRmyPDF | MPL-2.0，带多项依赖 | 可选 OCR 扩展 | 依赖与数据文件逐项审查；可作为独立子进程 |
| Tesseract | Apache-2.0 | 可选 OCR 组件 | Leptonica、语言数据、训练模型等分别审查 |
| pdfminer.six | MIT | 文本分析候选 | 不负责完整渲染/编辑 |
| Docling | 代码 MIT | 可选文档理解扩展 | 模型权重/模型运行环境另行审查 |
| veraPDF | GPLv3+ / MPLv2+ dual | 可选验证工具 | 选择 MPL 路径并审核其全部分发组件 |
| LibreOffice | MPL-2.0 基础，含其他上游许可代码 | 外部依赖/独立安装 | 不把主程序自身许可证推断为全部内部组件许可证 |
| Ghostscript | AGPL 或商业许可 | 不默认捆绑 | 商业分发前做授权确认 |
| Darkline CLI | 本次无法依据项目准确身份确认 | 不进入候选白名单 | 要求提供上游 URL、版本、许可证、二进制来源和安全公告 |

## 3. Qt / PySide6 专项合规

Qt 官方说明 Qt for Python 社区发行遵循 LGPLv3/GPLv3，另有商业许可。发布前至少完成：

- 锁定 Qt 与 PySide6 版本、实际使用模块及其许可证。
- 验证是否有只在 GPL 下提供的模块被间接依赖。
- 动态链接/用户替换 Qt 库的技术与安装包要求。
- 附带许可文本、第三方声明和源码获取信息。
- 说明用户对 LGPL 组件修改/替换的权利及必要安装方式。
- 测试 Windows/macOS/Linux 三平台安装包的真实依赖链。

不要把“自己的代码是 MIT/Apache”误认为“整个安装包只有 MIT/Apache 义务”。

## 4. 外部依赖分发策略

三级策略：

1. **核心随包**：小型、稳定、经审查的 Python 依赖和必要 runtime；基础 PDF 功能离线开箱即用。
2. **可选离线组件包**：OCR、模型、验证器、重型转换引擎；用户主动安装，支持从可信发布渠道下载或导入离线包。
3. **用户自行安装**：LibreOffice、某些商业工具或体积/许可/安装行为复杂的组件；应用检测版本、健康状态并提示配置。

首次启动不得静默下载大型组件。可提供“组件中心”，显示组件名称、用途、版本、许可证、大小、网络需求、路径、健康状态和卸载方式。

## 5. 依赖锁定与供应链

- 精确 pin 直接/间接 Python 依赖版本；使用 lockfile。
- 外部二进制使用来源 URL、版本、SHA-256/签名、平台架构和许可证材料。
- 模型使用独立清单：model ID、revision、source、hash、license、download size、offline status。
- 发布时生成 SBOM（SPDX 或 CycloneDX），并附第三方 notices。
- 使用依赖漏洞扫描和许可证扫描；发现未识别许可证即阻断打包。
- 组件升级需要回归 PDF corpus 和引擎合同测试。

## 6. 打包布局

建议将应用包与可选引擎拆开：

```text
PDFToolbox/
  app/                    # app + Qt/Python runtime
  engines/                 # 可携带的小型已审查引擎
  extensions/              # optional adapters/binaries
  licenses/                # notices + license texts + SBOM
  data/                    # resources; user data outside install dir
```

实际路径按 OS 规范确定。用户数据、任务数据库、缓存不要写到只读安装目录。

## 7. 发布平台

- 首期 Windows x86-64：打包、签名、升级/卸载、杀毒软件兼容性和干净机安装验证。
- macOS：签名、公证、动态库和辅助进程权限。
- Linux：先定义目标发行版/ABI；AppImage/deb/rpm 不是同一套依赖假设。
- ARM64：只有完整引擎矩阵、OCR、Qt、外部程序都有实测覆盖，才声明支持。

## 8. 发行前核对清单

- [ ] `pip-licenses` / SPDX 工具生成依赖清单并人工复核。
- [ ] 所有 wheel 解包后的 license/notice 均审查。
- [ ] Qt/PySide6 动态库及 LGPL 合规材料齐全。
- [ ] 外部二进制与模型文件 hash 校验。
- [ ] OCR language data、字体、样本库许可证归档。
- [ ] PyMuPDF 若使用，已取得适用的商业许可或正式采用 AGPL 发行策略。
- [ ] 安装包含 SBOM 和 THIRD_PARTY_NOTICES。
- [ ] clean VM 离线安装验证。
- [ ] 无写入系统 Python/全局 PATH 的隐式安装行为。
