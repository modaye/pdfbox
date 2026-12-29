# ADR-005 — 文件事务与多输出恢复

- 状态：Accepted
- 日期：2026-12-28

## 决策

所有引擎只写 staging。验证通过后由 FileTransaction 提交。单文件同卷原子替换；多文件采用 transaction manifest、backup、逐项提交和恢复。优先把多输出放在同一个新目录提交。

## 限制

不承诺跨多路径/多卷全局原子性。提交中断时可能进入 recovery_required。

## 后果

文件提交代码必须集中，所有工具不能自行 copy/rename/replace。
