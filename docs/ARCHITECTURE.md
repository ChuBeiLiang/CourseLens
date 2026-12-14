# 架构与调查流程

更新日期：2026-12-04。依据当前源码整理，合并原 STEP2–13 及旧结构文档中的仍有效内容。

## 从网页到报告

```mermaid
flowchart TD
    A[B站页面正常响应与 DOM] --> B[collector.ts 与 content.ts]
    B --> C[React 界面 / useCapture]
    C --> D[扩展后台 background.ts]
    D --> E[FastAPI / archive_routes]
    E --> F[SQLAlchemy / MySQL 持久队列]
    F --> G[DurableWorker / investigation.execute]
    G --> H[LangGraph 调查图]
    H --> I[模型决策、只读工具、证据校验]
    I --> F
    F --> J[SSE 事件与报告查询]
    J --> D
    D --> K[useRun / 报告与历史界面]
```

`start-local.cmd` 调用 `start-backend.ps1`，后者检查 Python >=3.10 依赖并启动单进程 Uvicorn。FastAPI 的生命周期负责建缺失表、启动持久工作线程和关闭。旧标准库服务、内存队列、注释留存的路由及兼容启动器已删除。

HTTP 只接收材料、保存控制指令或查询，不直接执行模型。唯一工作线程从数据库队列取任务。`investigation.execute()` 按调查保存的模式分发：langgraph 是持久图，agent 是手写工具循环，baseline 是固定分析/搜索流程。

## 图、工具与预算

图节点为 prepare、gate、decide、tools、validate、wait_input、finish。gate 检查预算与控制指令；decide 请求模型；tools 逐个执行工具；validate 校验报告；wait_input 用 interrupt 等待补充；finish 保存最终状态。

四个只读工具分别负责材料概况、材料关键词及上下文检索、公开来源搜索、来源网页读取。图另支持 request_input 请求具体补充材料。参数和报告由 Pydantic 校验，证据 ID、引文和归属由独立逻辑继续检查。

默认每次预算为模型4次、工具8次、搜索1次、网页2次、活动时间180秒，配置及硬上限见 `config.agent_limits()`。这些次数不是人民币预算；没有适用单价时费用保持未知。缓存与本地材料检索不计为新的供应商 Token。

## 数据与恢复

`models.py` 定义调查、分类、阶段尝试、事件、每日用量、人工复核、模型/工具调用、网页快照、图控制、补充材料、调用状态、检查点和节点写入记录。全部经 SQLAlchemy 保存；本机正式库是 MySQL。

`SQLAlchemySaver` 保存 LangGraph 检查点与 pending writes，调用账本保存外部请求状态及预算。短事务不跨越模型网络请求。`create_all()` 只创建缺失表，不自动修改已有列；表结构变更仍需单独迁移。

| 情况 | 恢复行为 |
| --- | --- |
| 尚未发出外部请求 | 从保存位置继续，保留原预算 |
| 响应及调用状态已保存 | 复用已有结果，避免再次联网 |
| 已发出但无法确认结果 | 标记中断，默认不重发 |
| 明确允许不确定调用重试 | 授权新的尝试，仍受原预算限制 |

暂停和停止在安全位置处理，不能撤回已发出的请求。继续沿用同一调查和图线程，不重新扣每日调查次数。补充另存 `run_supplements`，原始 payload 不变。检查点不保证外部请求只计费一次。

人工复核另存 Review，不修改原报告。历史移除是逻辑删除，数据库仍保留原始记录。完整导出包括阶段尝试、版本、补充材料和调用原始输出。

## SSE 与追踪

| 接口 | 用途 |
| --- | --- |
| `GET /runs/{id}/events` | 带本地口令鉴权的 SSE 进度 |
| `POST /runs/{id}/control` | 暂停、停止、继续和补充材料 |
| `GET /runs/{id}/trace` | 模型/工具调用、耗时、用量及网页快照元数据 |
| `GET /runs/{id}/export` | 完整档案导出 |

事件与业务更新先提交数据库，再由 SSE 读取。progress 有递增 ID，Last-Event-ID 或 after 用于补读；前端去重。服务约10秒发心跳，终态、暂停或中断时发送 snapshot。积压分批读取。

扩展后台通过 Port 把进度转发给界面。连接正常时约10秒查询校对，断开时约1.5秒查询并重连；心跳停滞会触发重建。关闭页面或订阅只影响订阅，不创建、取消或重发调查。

Trace 记录节点、模型轮次、工具与模型的父子关联、排队及调用耗时。Token 缺失保持未知。网页快照在本地保存，完整正文与原始调用输出在完整导出中提供。

## 前端和数据边界

`collector.ts` 在 MAIN 环境观察正常响应；`content.ts` 在扩展隔离环境管理挂件、DOM 采集和 iframe 通信。React 处理报告界面。TypeScript 类型不替代后端参数校验。

字幕与评论按实际采集范围处理，不声称完整覆盖视频。候选搜索摘要不等同于网页正文，身份结论需要已读取的公开依据；逐字引用校验也不能证明语义支持。

配置和启动见 [快速开始](../QUICKSTART.md)，逐文件说明见 [阅读指南](../PROJECT_READING_GUIDE.md)，数据库差异及测试见 [数据库与测试](DATABASE_TESTING.md)。
