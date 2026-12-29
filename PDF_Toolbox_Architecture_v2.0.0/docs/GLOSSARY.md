# GLOSSARY — 术语表

| 术语 | 定义 |
|---|---|
| Tool | 面向用户的功能入口，有稳定 ID、参数、UI 和策略 |
| Operation | 可复用的 PDF 领域动作，不绑定某个具体库 |
| ExecutionPlan | 参数经过验证/授权后得到的不可变计划 |
| Engine Adapter | 具体 PDF/OCR/转换引擎到项目 ports 的实现 |
| Engine Capability | 引擎对操作、平台、输入特性和保留能力的声明 |
| DocumentProfile | 文档只读探测结果及证据，不是互斥的文档类型 |
| Feature Preservation | 操作前后书签、表单、签名、附件等特性保留结果 |
| Artifact | 输入/输出/中间产物的受控引用与元数据 |
| Task | 一次工具调用的生命周期记录 |
| Attempt | Task 的某次执行尝试；重试会产生新 attempt |
| TaskContext | 取消、进度、日志、资源预算和 staging 的执行上下文 |
| FileTransaction | 文件输出 staging、验证、提交、备份和恢复协议 |
| Staging | 不直接暴露给用户的临时输出区域 |
| Journal | 事务每一步的持久化恢复记录 |
| MCP Caller Profile | 对 MCP 调用方配置的工具与路径权限集合 |
| UI Schema | 表达控件布局和展示方式的数据，不替代参数 Schema |
| Corpus | 有来源、许可证、fingerprint 和预期结果的测试文档集合 |
| SBOM | 软件物料清单，记录发布包实际组件及版本 |
