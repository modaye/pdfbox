# TESTING — 样本库、回归与质量门禁

## 1. 测试策略

核心理念：PDF 输出不仅要“文件存在且能打开”，还要满足结构、内容、视觉、特性保留、安全和性能契约。

测试分层：

1. Unit：值对象、页码语义、范围解析、命名规则、policy、router。
2. Contract：ToolSpec/JSON Schema/UI Schema/Engine Adapter/Artifact。
3. Domain：Operation 的领域语义。
4. Adapter integration：真实 qpdf/pypdf/PDFium/OCR 引擎。
5. Transaction：故障注入和 recovery。
6. Desktop QML：模型、表单、拖放、阅读器与任务 UI。
7. E2E：从 GUI/CLI/MCP 调用真实任务。
8. Visual：关键界面的截图差分。
9. Performance：固定硬件与固定 PDF corpus。
10. Security：恶意输入、日志泄漏、越权、超时、资源耗尽。

## 2. Corpus 设计

不要只追求文件数量。每个样本必须有 manifest、来源和许可证证明。

建议分层：

- `synthetic/`：合成样本；优先，能精确知道结构和预期结果。
- `public/`：公开授权样本；记录 URL、版本、许可和下载 hash。
- `sanitized/`：用户同意且完成脱敏的真实样本；独立访问权限。
- `adversarial/`：畸形结构/资源耗尽/安全回归样本；限制访问。
- `golden/`：由确认过的操作与引擎版本产生的期望输出或结构快照。

### 建议维度

PDF 版本、页数、页面尺寸、旋转、字体、CJK、垂直文本、文字层、扫描页、图像分辨率、透明度、表格、表单、签名、书签、附件、注释、链接、加密、权限、XMP、PDF/A、损坏结构、大对象流。

## 3. Corpus Manifest

每个样本至少记录：

```json
{
  "id": "mixed-cjk-form-001",
  "sha256": "...",
  "bytes": 123456,
  "pages": 12,
  "features": ["cjk_text", "forms", "mixed_page_sizes"],
  "expected": {
    "page_count": 12,
    "has_forms": true,
    "text_probe_contains": ["SAMPLE_TOKEN_001"]
  },
  "source": {"kind": "synthetic", "generator_version": "1.0"},
  "license": "CC0-1.0",
  "privacy": "synthetic"
}
```

## 4. 黄金测试

黄金输出不要只比较整个 PDF 二进制 hash。很多合法 PDF writer 会改变对象编号、压缩顺序、时间戳或 xref 布局。

按操作选择断言：

- 结构：qpdf check、对象/页数/加密状态。
- 语义：文本抽取、页序、书签树、表单字段、附件 hash。
- 视觉：页面 raster 对比；允许边缘差异阈值并人工审核变更。
- 安全：目标内容在输出中不可检出，且相关对象/附件/元数据已按要求处理。
- 转换质量：文本顺序、表格结构、图像数量、布局差异分维度。

黄金样本更新需要人工批准，不能因 CI 红了就批量重写 expected output。

## 5. Differential / Property / Fuzz

- 使用多个独立 parser/renderer 对同一输出交叉读取。
- 对页码范围、合并顺序、输出命名、随机文档生成使用 property-based tests。
- 对 PDF parser、对象流、字体、加密入口做 fuzz/adversarial 测试；崩溃样本加入 regression corpus。
- 第三方工具版本升级后跑完整适配器合同测试。

## 6. QML 测试

- QML 单元/组件测试：表单 renderer、条件显示、focus/keyboard、TaskModel。
- QTest/UI E2E：拖放、文件对话框、任务取消、重试、退出策略。
- Visual regression：基于受控字体、缩放、屏幕尺寸和颜色配置。
- `offscreen` 只能用于适合 headless 的组件测试；真实平台窗口、GPU 和 PDF viewer 需要桌面 runner 验证。

## 7. 性能基准

基准必须记录：CPU 型号/核数、内存、GPU、OS、DPI、刷新率、Python/Qt/引擎版本、PDF hash、缓存冷热态、任务并发数。

核心指标：

- 启动到可交互首帧。
- 文档打开到首屏。
- 页面切换延迟。
- 缩略图生成吞吐。
- 滚动掉帧比例。
- OCR pages/min。
- 合并/拆分吞吐。
- 峰值 RSS 与临时磁盘用量。
- 取消请求到 worker 停止时间。
- 事务恢复耗时。

M0 先取得真实 baseline，再冻结预算。不得先写“60 FPS/400MB”等数字再把它们当成事实。

## 8. 每个工具的最低测试集

- 有效最小输入。
- 有效典型输入。
- 无效输入。
- 边界输入。
- 加密/密码输入（适用）。
- 关键 PDF 特性保留测试。
- 输出验证失败路径。
- 磁盘满/目标冲突/取消路径（按风险）。
- 日志脱敏。
- 至少一个 CLI/MCP 契约测试。

## 9. CI Gate

建议流水线：

```text
format/lint/type-check
  -> import boundary
  -> schema & registry lint
  -> unit/property tests
  -> adapter contract tests
  -> corpus golden tests
  -> transaction fault injection
  -> security tests
  -> QML tests
  -> E2E (Windows)
  -> performance comparison
  -> license/SBOM audit
  -> packaged smoke test
```

阻断规则：

- 崩溃、源文件损坏、未声明输出、越权写入：零容忍。
- Tool/Schema/Workflow breaking change 无迁移记录：阻断。
- 新增依赖无版本、许可、来源和发布策略：阻断。
- 红线安全能力未通过独立测试：不得进入正式发布。
- 性能阈值使用重复测量与置信区间；超过回退门槛需分析，不可因机器噪声机械阻断。
