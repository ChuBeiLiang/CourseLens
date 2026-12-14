# CourseLens · B站教程调查助手

更新日期：2026-12-04。本文描述当前源码；扩展版本为 0.3.1。

CourseLens 由浏览器扩展和本地 Python 服务组成：采集当前B站视频页提供的标题、简介、已加载评论和可读字幕，生成营销线索、身份声明公开依据、标题与已采集内容的对照报告，并支持历史、收藏、分类、人工复核和 JSON 导出。

## 当前架构

| 部分 | 当前实现 |
| --- | --- |
| 浏览器界面 | React + TypeScript，源码在 `extension/src/` |
| 网页采集 | TypeScript 内容脚本和 MAIN 世界观察器 |
| 浏览器加载目录 | `extension/dist/`，由 Vite/esbuild 构建 |
| 本地服务 | FastAPI + Uvicorn，监听 `127.0.0.1:8765` |
| 调查执行 | 持久队列 + LangGraph，支持暂停、补充、继续和实时进度 |
| 数据访问 | SQLAlchemy；本机正式配置使用 MySQL |
| Python 环境 | Python >=3.10；启动脚本默认选择 `courselens310` |
| 正式测试 | 根目录 pytest 和 `extension/tests/` 的 Node 测试 |

两个启动脚本启动同一个 FastAPI 后端。正式前端构建命令是 `npm run build`。新调查默认使用 `langgraph`；`agent` 与 `baseline` 保留作对照，旧调查按保存的模式执行。

## 开始使用

在项目根目录执行：

```powershell
./start-backend.ps1 -Check
./start-backend.ps1
```

也可以双击 `start-local.cmd`。启动前确保 MySQL 服务可用，`backend/.env` 中的 `DATABASE_URL` 指向正式库。启动脚本不会自动安装依赖或覆盖个人配置。

Chrome/Edge 加载 `extension/dist/`，在扩展设置填写本地连接口令，然后刷新B站视频页。完整步骤见 [快速开始](QUICKSTART.md)。

## 数据与测试

正式运行使用环境或 `.env` 中的 `DATABASE_URL`。未配置时源码支持独立 ORM SQLite 兼容库；旧 `backend/courselens.sqlite3` 是迁移来源，不是当前 MySQL 数据文件。

pytest 默认使用临时 SQLite，每个测试重建隔离表，避免触碰正式调查。指定 `COURSELENS_TEST_DATABASE_URL` 后，同一套测试可改跑独立 MySQL 测试库。SQLite 测试通过不代表 MySQL 特有行为也已验证。详见 [数据库与测试](docs/DATABASE_TESTING.md)。

## 能力边界

- 只判断本次实际取得的材料；字幕可能缺失或采样，评论只含已加载样本，没有自动音频转写或完整视频分析。
- 搜索候选不是已核验正文；逐字引文存在也不等于语义支持结论。普通评论不能直接归责 UP 主。
- 支持 SSE 实时进度及断线后查询恢复。关闭页面不会取消后台调查。
- 模型、工具、搜索、网页读取均有预算；暂停/停止需等待在途调用结束。恢复结果不确定的外部调用可能再次计费。
- 密钥只放后端，扩展保存本地口令；人工复核另存，不重写模型原始报告。

## 阅读入口

- [快速开始](QUICKSTART.md)：配置、启动、构建、目录清理。
- [项目阅读指南](PROJECT_READING_GUIDE.md)：目录、文件职责和阅读顺序。
- [架构与调查流程](docs/ARCHITECTURE.md)：图、持久化、恢复、SSE、追踪。
- [数据库与测试](docs/DATABASE_TESTING.md)：MySQL、SQLite、测试和评测命令。
- [函数索引](FUNCTION_INDEX.md) / [语法速查](CODE_SYNTAX_GUIDE.md)。
- [历史验证证据](docs/validation/README.md)：原始记录的日期和范围。

过时的分阶段操作说明已合并删除；历史验证 JSON/XML 保留为证据，不作为当前操作指南。已停用的注释代码、旧 UI 快照和兼容入口已删除。
