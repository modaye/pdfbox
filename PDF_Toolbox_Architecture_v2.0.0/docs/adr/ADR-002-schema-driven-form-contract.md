# ADR-002 — Pydantic + JSON Schema + QML UI Schema

- 状态：Accepted
- 日期：2026-12-28

## 决策

Pydantic v2 定义参数类型和应用层验证；导出 JSON Schema Draft 2020-12 作为跨入口契约；UI Schema 作为独立展示层；QML 自建受限 renderer 和 custom widget registry。

## 不选择

不在 QML 内实现完整 JSON Schema 引擎；不把 JSON Forms 官方 React/Angular/Vue renderer 描述为 QML 可直接使用；不允许 UI Schema 动态执行代码。

## 后果

schema 真源统一，但复杂控件仍需开发；必须为 UI Schema 子集提供注册验证和可访问性测试。
