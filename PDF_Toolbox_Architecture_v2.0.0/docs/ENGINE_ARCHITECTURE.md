# ENGINE — 引擎适配、能力声明与路由

## 1. 引擎抽象目的

引擎不是一个“万能 PDF 库”。每个引擎的能力范围、支持平台、结构保留程度、异常行为、许可证和性能都不同。统一抽象应表达这些差异，而不是把所有库包装成 `open/save`。

## 2. Engine Adapter 契约

```python
class EngineAdapter(Protocol):
    engine_id: str
    engine_version: str

    def probe(self, request: ProbeRequest) -> ProbeResult: ...
    def get_capabilities(self) -> EngineCapabilities: ...
    def estimate(self, plan: ExecutionPlan) -> Estimate: ...
    def execute(self, plan: ExecutionPlan, context: EngineContext) -> EngineExecution: ...
    def verify(self, artifact: Artifact, contract: OutputContract) -> VerificationReport: ...
```

约束：

- adapter 的公开输入输出仅使用项目自己的 DTO、路径和 JSON-compatible 数据。
- engine-specific handle 只在 adapter 内部存在。
- `execute` 只在 staging 工作区写入，不得直接替换用户目标文件。
- 版本与 capabilities 必须可记录到任务报告。
- 每个 adapter 必须有 timeout、cancel、failure classification、resource budget 定义。

## 3. EngineCapabilities

建议按操作声明，不要只给一个 `supports_pdf=True`：

```python
@dataclass(frozen=True)
class EngineCapabilities:
    operations: frozenset[str]
    platforms: frozenset[str]
    architectures: frozenset[str]
    input_features: frozenset[str]
    encryption_modes: frozenset[str]
    preservation: Mapping[str, Literal[
        "guaranteed", "best_effort", "dropped", "unknown", "not_applicable"
    ]]
    needs_network: bool
    needs_gpu: bool
    needs_external_binary: bool
    max_tested_pages: int | None
    license_policy_id: str
```

上表是可协商声明，不是“永远真实”的能力事实。每项 `guaranteed` 必须由版本、平台、样本库和回归报告支持。

## 4. 路由流程

```mermaid
flowchart TD
  A[Tool builds ExecutionPlan] --> B[Resolve required operations/features]
  B --> C[Enumerate installed adapters]
  C --> D{Hard constraints satisfied?}
  D -- No --> E[Exclude + reason]
  D -- Yes --> F[Check preservation contract]
  F --> G{Policy permits?}
  G -- No --> E
  G -- Yes --> H[Deterministic ranking]
  H --> I[Preflight selected engine]
  I --> J{Available + healthy?}
  J -- No --> K[Try next eligible engine before execution]
  J -- Yes --> L[Execute in staging]
  L --> M[Independent output verification]
  M --> N{Pass?}
  N -- Yes --> O[Return verified result]
  N -- No --> P[Fail; preserve diagnostics; do not silent fallback]
```

### 4.1 第一阶段硬约束

- 当前平台/CPU 架构是否支持。
- 引擎是否安装且健康。
- 需要的操作是否支持。
- 加密/密码模式是否支持。
- 文档关键特性是否满足保留策略。
- 用户是否允许使用该依赖及其许可证。
- 是否要求完全离线。
- 资源预算是否满足。
- 签名/涂黑等高风险任务是否有合格专用适配器。

### 4.2 第二阶段排序

先满足安全与保留约束，再考虑质量、确定性、速度、依赖大小和用户偏好。不要把这些属性压成不可解释的单一分数。建议排序 tuple：

`(policy_safety_rank, required_feature_preservation_rank, quality_evidence_rank, deterministic_rank, user_preference_rank, estimated_cost)`。

### 4.3 降级政策

- 仅在**开始写入最终目标之前**允许切换候选引擎。
- 不允许在一个引擎已产生部分结果后不加说明地切换到另一个引擎。
- 验证失败不是普通引擎不可用；失败输出应保留在诊断 staging 或清理，并将任务标记失败。
- 如果候选引擎会丢失特性，必须经过用户策略允许并在结果报告中列出。
- 不允许在任何情况下静默降级签名验证、永久涂黑或安全清理。

## 5. 输出契约与验证

`OutputContract` 应规定：

- 文件可打开与结构一致性。
- 页数/页序/页面尺寸。
- 必须保留或必须清除的特性。
- 文本、图片、表单、书签等具体预期。
- 加密状态与权限。
- 签名状态变化。
- 输出大小合理性/资源上限。

验证应组合：

1. 结构解析器验证（例如 qpdf check）。
2. 第二个独立 parser 或 renderer 可重新打开。
3. 领域断言（页数、范围、表单字段、附件、书签等）。
4. 任务专用验证（OCR 覆盖率、涂黑搜索、签名验证等）。

单一库写入后再由同一库打开，并不足以构成独立验证。

## 6. 首批引擎建议

| Adapter | 首期定位 | 需验证事项 |
|---|---|---|
| qpdf | 结构检查、加密/解密、结构变换候选 | 平台二进制、exit code、输出检查、许可包 |
| pypdf | 页面合并/拆分/旋转等 Python 能力候选 | 复杂字体、表单、书签、附件、增量签名处理 |
| pypdfium2 | 后台渲染、页面图像化、辅助检查候选 | wheel 的 PDFium 二进制和第三方许可、平台矩阵 |
| pdfminer.six | 文本抽取、布局证据 | CJK/垂直文本/复杂字体/性能边界 |
| pikepdf | qpdf Python 适配层候选 | MPL-2.0 合规、二进制 wheel、对象语义和测试 |
| OCRmyPDF | OCR 流水线扩展 | MPL-2.0、Tesseract/语言包、外部依赖、页级恢复 |
| Docling | 可选文档理解/复杂布局解析 | 模型权重许可证、资源需求、离线能力、平台支持 |
| PyMuPDF | 仅当选择 AGPL 产品路线或取得商业授权 | 授权范围、打包、发布和版本升级条件 |

## 7. 特殊引擎类别

### OCR

将 OCR Pipeline 拆为：输入探测 → 页面渲染 → 图像预处理 → OCR → 版面/阅读顺序分析（可选）→ 文本层写回 → PDF 验证。每个阶段报告页码和耗时；失败时可保留页级中间产物供诊断，但默认清理临时内容。

### PDF→Word

转换流水线不能被定义为 `pdf2docx + MinerU + pandoc` 的固定串联。应按输入类型、目标质量和可用依赖选择：直接布局转换、OCR/文档理解后重建、或人工复核型导出。DOCX 输出质量报告分维度，不宣传虚假的“100% 保真”。

### Redaction

单独 `RedactionAdapter` 协议，不能仅继承一般 overlay/annotation API。需要提交安全验证报告；如果可疑底层内容仍存在则失败。没有经过独立验证的 adapter，Registry 应将该工具标为不可用。

### Signature

单独 `SignatureAdapter`，包含签名格式、签名策略、证书链、时间戳、验证信任库、LTV 和增量保存的显式接口。不得使用一般 PDF writer 作为“签名引擎”。

## 8. 引擎插件

插件必须 manifest 声明：ID、版本、API version、平台、架构、operations、capabilities、license SPDX、文件清单、外部命令和网络能力。加载采用 allowlist/安装状态/签名或管理员批准策略；不能 import `extensions/*` 下所有模块并执行 import-time side effects。

插件不得直接访问任意用户路径；由 ExecutionContext 传入获准的输入、staging 和输出目录。
