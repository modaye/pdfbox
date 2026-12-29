# ADR-004 — 任务控制面与执行面分离

- 状态：Accepted
- 日期：2026-12-28

## 决策

TaskManager/TaskStore 在控制面；轻任务使用受控线程；重型/易崩溃/需硬取消的 parser、OCR、转换使用独立进程或外部 CLI。所有进程通信使用可版本化 DTO/消息。

## 不选择

不把所有工作塞入 QThreadPool；不将 ProcessPoolExecutor 作为所有任务的唯一执行器；不依赖 Future.cancel() 杀死运行中的工作。

## 后果

进程管理、子进程树终止与恢复更复杂，但故障域和安全性更清楚。
