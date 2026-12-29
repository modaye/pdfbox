# ADR-006 — MCP 本地 STDIO 与最小权限

- 状态：Accepted
- 日期：2026-12-28

## 决策

默认本地 STDIO，不默认启动 TCP server。只读能力默认暴露；写入限于配置输出根目录；覆盖和高风险能力默认拒绝。权限由 PolicyEngine 执行，不依赖 GUI 确认框或 MCP annotations。

## 后果

首次使用需要用户配置 allowed roots 和工具白名单；Agent 自动化安全边界更明确。
