# ADR-001 — Tool / Operation / Engine 分离

- 状态：Accepted
- 日期：2026-12-28

## 背景

294 个用户功能具有大量共用底层 PDF 能力。若每个 Tool 都直接实现 PDF 库调用，会重复处理文件安全、特性保留、错误、引擎升级和事务。

## 决策

定义三层：Tool（用户意图）、Operation（领域语义）、Engine Adapter（技术实现）。Tool 通过 Operation Builder 生成 ExecutionPlan；Operation 通过 ports 调用 adapter。

## 后果

正面：重用、可测试、引擎替换成本低。负面：初期要投入领域模型和计划编译；不应把简单函数过度抽象成插件。

## 验证

拆分/提取/删除页面共用 Page Selection 和 Page Export 相关操作；GUI/CLI/MCP 通过同一 ToolInvoker 调用。
