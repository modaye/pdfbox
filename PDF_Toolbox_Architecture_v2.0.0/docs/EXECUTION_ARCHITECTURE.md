# EXECUTION — TaskManager、Executor、取消与恢复

## 1. 两个平面

- **控制面**：ToolInvoker、TaskManager、TaskStore、权限和状态机，运行于主应用进程。
- **数据面**：Engine Adapter、OCR、外部 CLI、转换库，按任务类型运行在线程或隔离进程。

控制面不能把 QObject、Qt signal、数据库连接、打开文件句柄传入执行子进程。跨进程数据必须可序列化且可版本化。

## 2. 执行位置策略

| 任务类型 | 执行位置 | 选择原则 |
|---|---|---|
| 参数验证、路径解析、简单 profile 缓存查询 | 调用线程/主线程 | 必须短小且有上限 |
| 短小、可预测、无重型 parser 风险的 I/O/操作 | 受控 ThreadPool | Worker 不操作 UI，不持有 SQLite writer |
| 大文件处理、OCR、转换、复杂原生解析 | 独立子进程 | 可硬超时、杀进程树、资源隔离 |
| 外部 CLI | subprocess adapter | `shell=False`、参数数组、受控环境/工作目录 |
| ProcessPoolExecutor | 有严格边界的纯 CPU 函数 | 只传 pickle-safe DTO；运行中任务不保证可取消，不能作为唯一强制终止机制 |

不要将 `QThreadPool` 当作“所有重任务的安全隔离”。Python 代码执行可能受 GIL 影响，原生库也可能崩溃整个进程。

## 3. Task 状态机

```mermaid
stateDiagram-v2
  [*] --> validating
  validating --> rejected: invalid / policy denied
  validating --> queued: valid plan
  queued --> preparing
  preparing --> running
  running --> cancel_requested: user/system cancel
  cancel_requested --> cancelled: worker stopped + staging cleaned
  running --> validating_output: operation finished
  validating_output --> committing: output accepted
  validating_output --> failed: verification failed
  committing --> succeeded
  committing --> recovery_required: commit interrupted/ambiguous
  running --> failed: error/timeout/crash
  running --> interrupted: application/process crash detected
  interrupted --> queued: safe restart policy
  interrupted --> recovery_required: transaction state uncertain
  recovery_required --> succeeded: recovery completed forward
  recovery_required --> failed: rollback completed
```

`cancelled` 与 `failed` 不同；`interrupted` 与 `recovery_required` 也不同。GUI 关闭不等于任务自动取消，退出策略由用户设置和任务风险决定。

### 状态含义

- `validating`：参数、权限、文件前置条件检查。
- `queued`：已登记，等待资源。
- `preparing`：创建 staging、探测文档、准备依赖。
- `running`：执行领域计划。
- `cancel_requested`：已发取消请求，正在等待 worker 确认停止。
- `validating_output`：输出结构及领域契约验证。
- `committing`：最终文件提交阶段；取消行为必须遵循提交策略。
- `succeeded`：所有声明输出已提交并记录。
- `failed`：确定失败，清理或隔离 staging。
- `cancelled`：执行已停止且未留下未声明的最终输出。
- `interrupted`：进程异常退出，尚未判定文件状态。
- `recovery_required`：需要恢复事务才能确定最终状态。
- `rejected`：在排队前被参数或策略拒绝。

## 4. 取消协议

`TaskContext` 应提供：

- `cancel_token.is_cancelled()`
- `progress.report(stage, completed, total=None)`
- `log.emit(level, code, safe_fields)`
- `checkpoint.save(name, data)`（仅支持恢复的工具）
- `resource_budget`
- `staging_workspace`

取消规则：

1. 用户发出请求只将任务转为 `cancel_requested`。
2. Worker 在安全检查点停止，关闭句柄，终止子进程，清理未提交临时文件。
3. 外部 CLI 需要管理进程组/进程树；Windows 应用 Job Object 或等效方法终止子进程树，不只 kill 父进程。
4. 提交阶段若尚未替换目标，可取消并回滚；提交已开始时按 transaction journal 做恢复，不得伪称普通取消。
5. Worker 对取消请求的响应需要超时；超过时限应升级为强制终止，并将结果记录为 `cancelled` 或 `recovery_required`，依据事务状态判定。

## 5. Retry / Resume / Idempotency

每个工具必须声明：

- `retry_policy`: `never | restart_if_safe | resume_from_checkpoint`
- `idempotency`: `idempotent | conditionally_idempotent | non_idempotent`
- `checkpoint_policy`: `none | per_file | per_page | named_steps`
- `partial_output_policy`: `discard | preserve_for_recovery | report_partial`

规则：

- 重试是新的 attempt，不能覆盖原始日志。
- 只有在没有外部可见副作用或已经完成回滚时才能安全重启。
- 按页 OCR 可以按页检查点恢复；合并 PDF 通常从头重做更简单且安全。
- 签名、发送到外部服务、覆盖文件等非幂等操作禁止自动重试。
- Resume 数据必须包含输入 fingerprint、工具版本、参数 hash、引擎版本和 checkpoint schema version。

## 6. Task 数据模型

建议持久化：

`TaskRecord(task_id, tool_id, tool_version, schema_version, params_redacted_json, caller_channel, state, progress, created_at, started_at, finished_at, error_code, engine_id, engine_version, transaction_id, attempt_no, recovery_policy, input_fingerprints, output_artifact_ids, state_version)`

另外有 append-only `TaskEvent`：事件序号、时间、类型、状态变更、进度、safe message、相关 Artifact/transaction。不要用单个不断覆盖的日志 blob 表达全部历史。

## 7. 并发与资源调度

资源限制不只由线程数决定。定义：

- 最大并发 OCR 任务。
- 最大外部转换任务。
- 单任务最大内存/临时磁盘预算。
- 最大打开文档数。
- 最大并行渲染页数。
- CPU 核心数适配。
- 用户可配置“前台优先/吞吐优先”。

通过 `ResourceManager` 令牌控制不同资源。不要默认把 CPU worker 数设置为 `os.cpu_count()`，因为桌面应用还要保留 UI 响应和系统资源。

## 8. 进度事件

统一进度事件字段：`stage_id`, `stage_label`, `fraction | null`, `completed`, `total | null`, `unit`, `message_code`。阶段权重由计划确定，未知工作量可不给百分比。节流可设 10–20 Hz，但最终阶段与状态变化必须立即发送。进度不是任务正确性的证据。

## 9. 任务与 GUI 生命周期

- 窗口关闭策略：询问、后台继续、取消并等待，按设置配置。
- 应用退出时等待有限时间，然后取消支持取消的任务；无法安全中断的 committing 事务先恢复/收尾。
- SQLite 写入使用单一 TaskStore writer 或受控锁；UI 不直接写 DB。
- QML 只消费 TaskModel，不直接查询 TaskStore。

## 10. 必须注入的故障

- worker 在执行中崩溃。
- 子进程忽略取消。
- 进程被 kill -9 / TerminateProcess。
- 用户退出程序。
- 磁盘满。
- 目标被其他程序占用。
- 输入在任务期间改变。
- SQLite 临时不可写。
- 临时目录权限被撤销。
- 提交第 N 个输出时崩溃。

每项都需要可预测的任务状态与文件结果。
