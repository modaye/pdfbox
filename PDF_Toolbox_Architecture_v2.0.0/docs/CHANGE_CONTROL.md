# CHANGE CONTROL — 架构治理与变更流程

## 1. 为什么要有架构治理

2.0 的目标不是把设计一次性写死，而是把高影响变更显式化。所有变更都可以发生，但不能未经评估就改变核心契约。

## 2. 必须写 ADR 的变更

- UI 框架、进程拓扑或数据库方案变化。
- ToolSpec / Operation / Artifact / ToolResult 公共契约变化。
- JSON Schema dialect 或 UI Schema 子集变化。
- Task state machine、取消语义和 retry semantics 变化。
- 文件事务提交与恢复策略变化。
- Engine capability/preservation 语义变化。
- 安全策略、MCP 权限、网络访问变化。
- 新增/移除核心依赖、改变依赖许可证路线。
- Workflow 格式变化。
- 支持平台或架构变化。

普通局部实现优化不要求 ADR，但必须通过已有合同测试。

## 3. ADR 模板

每份 ADR 包含：

1. 状态：Proposed / Accepted / Superseded / Rejected。
2. 背景与问题。
3. 决策驱动因素。
4. 备选方案。
5. 决定及理由。
6. 正面后果。
7. 负面后果与风险。
8. 迁移/回滚方案。
9. 测试证据。
10. 相关文档和依赖许可证变化。

## 4. 工具开发 Definition of Ready

- 原清单 ID 与稳定 Tool ID 已映射。
- Operation 已存在或有新 Operation 设计。
- 参数、默认值、页码语义明确。
- 输出格式、冲突策略和 Artifact 角色明确。
- 特性保留要求明确。
- 风险等级与调用渠道权限明确。
- 引擎候选和许可证通过预审。
- 测试样本可用。

## 5. 工具开发 Definition of Done

参照 `templates/TOOL_ACCEPTANCE_CHECKLIST.md`。所有勾选项必须有测试或证据链接；“手工测试过”不足以替代可重复回归。

## 6. 版本策略

- 应用：SemVer。
- Tool：稳定 ID + 独立 tool version。
- Schema：单独 schema version。
- Engine adapter API：独立 adapter API version。
- Workflow：显式 format version。
- DB：迁移版本。

禁止只 bump 应用版本而忽略工具/Schema/Workflow 的兼容性。
