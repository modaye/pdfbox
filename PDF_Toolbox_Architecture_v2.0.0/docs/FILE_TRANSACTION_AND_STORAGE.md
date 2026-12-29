# FILE TRANSACTION & STORAGE — 文件安全提交、备份与 SQLite

## 1. 为什么要独立 FileTransaction

PDF 处理常见失败不是算法异常，而是文件状态异常：目标被占用、磁盘满、用户取消、多个输出提交到一半、源文件被外部修改、应用突然退出。所有文件写入策略必须由统一事务模块管理。

## 2. Transaction 生命周期

```mermaid
flowchart TD
  A[Create transaction] --> B[Resolve/normalize paths]
  B --> C[Check allowlist, symlinks, conflicts]
  C --> D[Capture input fingerprints]
  D --> E[Create staging on target filesystem]
  E --> F[Engine writes staged artifacts]
  F --> G[Validate output contracts]
  G --> H[Re-check source fingerprints]
  H --> I[Write commit journal]
  I --> J[Promote / replace outputs]
  J --> K[Persist committed artifact manifest]
  K --> L[Cleanup backups/staging per retention policy]
```

任何步骤失败都必须进入明确的 rollback/cleanup/recovery 分支。

## 3. 单文件提交

建议算法：

1. 在目标文件所在文件系统创建唯一 staging 文件（例如同目录隐藏临时文件或同卷临时目录）。
2. 引擎写入 staging，不写最终路径。
3. flush 并关闭输出句柄；在平台允许时 fsync 文件。
4. 使用独立验证器验证 staging。
5. 再次检查输入 fingerprint，确保源文件未在执行期间改变。
6. 如果目标不存在，使用同文件系统的原子 rename/replace 语义提交。
7. 若允许覆盖，先按策略备份旧文件并写 journal，再替换；保留可恢复路径。
8. 在适当平台同步目录元数据（能力需经平台测试）。
9. 记录 Artifact 的 hash、大小和 transaction state。

`os.replace()` 对单个目录项的原子性不等于跨文件、跨卷或跨目录的事务原子性。临时文件如果在另一个卷，可能退化为复制后删除，不能按原子提交处理。

## 4. 多文件提交

最优设计是：**一个 Tool 的所有结果先落入一个专用 staging 目录，最终提交为一个新的结果目录**。如果目标目录不存在，同卷目录 rename 通常最容易获得清晰的提交边界。

当业务必须把多个输出放在不同目标路径时：

- 写 `TransactionManifest`，记录每个输出的 target、staged path、backup path、预期 hash、状态。
- commit 前先完整生成与验证所有输出。
- 逐项提交，每一步更新 journal（prepared/promoting/promoted/rollback_pending/committed）。
- 如果中断，Recovery 根据 manifest 决定继续完成或回滚已替换项目。
- 每个输出必须能区分“旧版”“新版”“未知”；不能只看目标文件是否存在。
- UI/CLI 报告中必须标明 `partial_commit` 或 `recovery_required`，不可当成成功。

**不可承诺任意多文件、多目录输出具有文件系统级全局原子性。** 这是设计边界，不应用“事务”一词掩盖。

## 5. 覆盖策略

统一枚举：

- `fail`：目标已存在即失败（默认）。
- `auto_rename`：自动生成新名字，并把实际文件名返回用户。
- `replace_with_backup`：显式授权后备份并替换。

禁止默认 `overwrite=True`。GUI 勾选、CLI flag、MCP authorization 必须在执行计划中留下授权记录。用户确认应绑定具体文件路径、目标 hash/当前状态、操作和一次性 transaction，而非只用一个全局“我同意覆盖”开关。

## 6. 输入快照与变更检测

任务开始时记录：规范化路径、文件大小、mtime、可选 file ID、SHA-256。大文件 hash 应流式执行并异步，不得在 UI 线程阻塞。提交前重新检查关键字段；高风险或覆盖输入时必须有完整 hash 比对。

如果输入变化：任务失败 `INPUT_CHANGED_DURING_TASK`，不得继续提交。除非产品明确提供“对快照副本继续”的模式。

## 7. 文件锁与路径安全

- 目标路径规范化，检查父目录存在/可写。
- 防止输出路径落入受保护系统目录。
- 处理 Windows reparse points、符号链接、快捷方式和路径大小写规则。
- 通过文件句柄/文件 ID 检查尽量减少 TOCTOU 风险。
- 不能只在 UI 做路径校验；MCP/CLI 必须走同一个服务端策略。
- 对同一个目标路径建立应用级互斥；同时注意外部进程仍可能修改文件。
- 对网络盘、同步盘、FAT/非 POSIX 文件系统，明确降级能力，不承诺相同的原子性。

## 8. 临时文件清理与保留

每个 task 有独立 workspace，包含 manifest、输入快照元数据、staging、诊断记录。临时内容默认在任务结束后删除；失败诊断可由用户选择保留，但必须有清理周期和磁盘配额。不要把明文文档内容复制进长期数据库。

## 9. SQLite 职责

SQLite 只保存元数据，不作为 PDF 文件仓库：

- TaskRecord、TaskEvent。
- Artifact manifest（路径、hash、大小、角色）。
- Transaction journal 与恢复状态。
- 应用设置、依赖检测结果、工具历史。
- 可选最近文件索引（需用户授权）。

建议表：`schema_migrations`, `tasks`, `task_events`, `artifacts`, `transactions`, `transaction_items`, `settings`, `engine_health`, `recent_documents`。

### SQLite 运行规则

- 单写入服务或串行写队列；读连接短生命周期。
- `PRAGMA foreign_keys=ON`。
- 设置合理 `busy_timeout`。
- 数据库使用迁移版本，不在启动时任意 ALTER。
- WAL 可以提升并发读写，但只在已验证的本地文件系统使用；不要把 SQLite WAL 数据库放在普通网络共享目录。
- 任务事件与事务状态需要明确提交点。
- 使用 SQLite backup API 或 checkpoint-aware backup，不简单复制正在写入的主 db 文件。
- 数据库备份不等于文档输出备份；两者生命周期分离。

## 10. 崩溃恢复

启动流程先做 recovery scan：

1. 查找未终结 transaction。
2. 对照 journal 与真实文件 hash/存在状态。
3. 若所有新输出已提交且匹配预期，可 forward-complete 记录。
4. 若只有部分替换且 backup 完整，则按策略 rollback。
5. 状态无法判定时进入 `recovery_required`，用户选择保存新版本/恢复旧版本/导出诊断；不要擅自删除可能唯一的用户文件。
6. Recovery 本身必须幂等，重复启动不能重复破坏。

## 11. 审计日志定位

本地 audit 记录用于追踪应用内操作，不是防篡改取证系统。不能向用户宣传“不可篡改审计”。如未来需要法定审计，须另做签名链、外部可信时间源和不可变存储设计。
