# RISK REGISTER — 架构风险与决策门禁

| ID | 风险 | 概率 | 影响 | 缓解 | 阻断级别 |
|---|---|---:|---:|---|---|
| R-01 | PyMuPDF AGPL/商业许可与产品分发冲突 | 高 | 极高 | 默认排除；取得适用商业授权或确定 AGPL 发行路线 | M0 阻断 |
| R-02 | Qt/PySide6 模块许可/打包义务未确认 | 中 | 高 | 锁定模块清单，Qt license review 和 clean-package 验证 | M0 阻断 |
| R-03 | 永久涂黑实现可能残留底层内容 | 高 | 极高 | 独立 adapter、独立验证、redaction adversarial corpus | 功能发布阻断 |
| R-04 | 数字签名/PAdES 复杂度被低估 | 高 | 高 | 独立 Signature Engine，标准和测试矩阵 | 功能发布阻断 |
| R-05 | QML Schema renderer 复杂交互覆盖不足 | 中 | 高 | M0 三种代表性控件 spike；拒绝万能表单目标 | M0 阻断 |
| R-06 | PDF 引擎特性丢失且路由不透明 | 高 | 高 | Feature Preservation contract + deterministic router | M0 阻断 |
| R-07 | 多文件提交中断导致部分输出 | 中 | 极高 | journal、backup、recovery、故障注入 | M0 阻断 |
| R-08 | 运行中任务无法取消或残留孤儿进程 | 中 | 高 | Windows process tree kill 测试 | M0 阻断 |
| R-09 | 294 工具导致重复实现和维护爆炸 | 高 | 高 | Tool/Operation/Engine 三层和需求映射表 | M1 阻断 |
| R-10 | OCR/AI 模型分发许可不清 | 高 | 高 | 模型级 SBOM/license 清单；独立下载 | 相关扩展阻断 |
| R-11 | 跨平台原生 wheel/CLI 覆盖不一致 | 高 | 中 | Windows first；平台能力矩阵；不提前承诺 ARM64 | M2/M3 门禁 |
| R-12 | PDF 恶意文件使 GUI/parser 崩溃 | 中 | 极高 | parser 子进程隔离、corpus fuzz、OS 限制 | M1 阻断 |
| R-13 | SQLite 放在同步盘/网络盘导致行为异常 | 中 | 中 | DB 固定本地应用数据目录；路径提示 | M1 门禁 |
| R-14 | Schema breaking changes 破坏 CLI/MCP/Workflow | 中 | 高 | schema snapshot、semver、migration tests | M1 阻断 |
| R-15 | 性能预算在未定义硬件上不可验证 | 高 | 中 | M0 baseline；固定测试环境与样本 | M1 门禁 |
| R-16 | Darkline CLI 项目身份/许可未确认 | 中 | 中 | 先取得上游地址与准确版本；未核实前不接入 | 非阻断 |

## 需产品方确认的战略问题

1. 产品最终是否允许付费商业引擎许可（尤其 PyMuPDF、签名/涂黑引擎）？
2. 产品自身最终采用 MIT、Apache-2.0，还是闭源商业许可？“MIT/Apache 兼容”需转成明确分发策略。
3. 永久涂黑是 MVP 必须项还是通过专项验收后交付？
4. MCP 是否默认启用，还是高级设置中手动开启？本设计默认本地 STDIO 需用户主动配置。
5. 是否支持在网络盘/云同步目录执行事务？首期建议只保证本地文件系统。
