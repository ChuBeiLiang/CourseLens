# CourseLens 项目阅读指南

更新日期：2026-12-04。只描述当前文件和调用关系；已合并删除过时的累计学习稿与分阶段操作说明。

## 阅读顺序

先读 [README](README.md) 与 [快速开始](QUICKSTART.md)，再按下列主线跟代码：

1. `extension/src/capture/`：网页材料怎样进入采集包。
2. `App.tsx`、`hooks/useCapture.ts`、`api.ts`、`background.ts`：界面怎样提交调查。
3. `backend/app.py`、`api/archive_routes.py`、`archive.py`：请求如何校验和入库。
4. `task_worker.py`、`investigation.py`、`graph_runner.py`：谁取任务，图怎样执行。
5. `investigation_tools.py`、`agent_provider.py`、`agent_validation.py`：模型怎样取证和交付报告。
6. `graph_checkpoint.py`、`graph_control.py`、`event_stream.py`：恢复、控制和实时进度。
7. `hooks/useRun.ts` 和报告组件：界面如何读取、展示和管理结果。

完整调用链见 [架构说明](docs/ARCHITECTURE.md)，函数位置见 [函数索引](FUNCTION_INDEX.md)。

## 根目录

| 文件或目录 | 职责 |
| --- | --- |
| `backend/` | 接口、业务、存储、调查与评测 |
| `extension/` | 浏览器采集、界面、资源和构建 |
| `tests/` | 正式后端测试 |
| `docs/` | 当前架构、数据库测试说明及历史证据 |
| `.vscode/settings.json` | 编辑器配置；配套 `.说明.md` 解释字段 |
| `.build-tmp/` | npm 工具、缓存、临时资料；清理条件见快速开始 |
| `start-local.cmd` | 双击入口，调用 PowerShell 启动脚本 |
| `start-backend.ps1` | 环境检查、选择解释器、启动 Uvicorn |
| `build-extension.ps1` | 查找 npm、按需安装依赖、构建前端 |
| `package-delivery.py` | 排除配置、依赖、数据及缓存后生成交付目录和 ZIP |
| `pytest.ini` | 正式测试目录和 pytest 参数 |
| `.gitignore` | 忽略私有配置、数据库、依赖及产物 |
| `README.md` / `QUICKSTART.md` | 总览和操作指南 |
| `PROJECT_READING_GUIDE.md` / `FUNCTION_INDEX.md` / `CODE_SYNTAX_GUIDE.md` | 文件职责、函数位置和语法辅助 |

## backend

| 文件 | 职责 |
| --- | --- |
| `app.py` | FastAPI 路由、中间件、异常和生命周期 |
| `check_runtime.py` | 检查 Python 和依赖，不连接业务数据库 |
| `config.py` | 统一配置、数据库 URL、调查模式和预算 |
| `dependencies.py` | 本地口令鉴权、请求 Session |
| `http_limits.py` | 请求体大小限制 |
| `schemas.py` | 普通 API 输入输出校验 |
| `database.py` | Engine、Session、事务和建表 |
| `models.py` | 当前数据库表结构 |
| `service.py` | 材料规范化、口令、每日限额及配置兼容入口 |
| `archive.py` | 调查、历史、分类、收藏、备注、复核、阶段及导出业务 |
| `task_worker.py` | 单实例锁、持久队列和工作线程 |
| `investigation.py` | 按保存模式分发执行，处理故障补偿 |
| `graph_runner.py` | LangGraph 调查图 |
| `graph_checkpoint.py` | SQLAlchemy 检查点和节点写入 |
| `graph_control.py` | 暂停、停止、继续及补充材料 |
| `event_stream.py` | SSE、补读、心跳和快照 |
| `agent_runner.py` | 手写 Agent 对照与公共报告/用量逻辑 |
| `agent_provider.py` | 调查提示词、Function Calling 协议 |
| `agent_schemas.py` | 工具参数、工具结果和三功能报告结构 |
| `agent_validation.py` | 引用、证据关联和报告校验 |
| `agent_store.py` | 调用账本、调用状态、网页快照和追踪 |
| `investigation_tools.py` | 材料概况、材料检索、来源搜索、网页读取工具 |
| `source_reader.py` | 公开网页地址检查、获取及正文提取 |
| `providers.py` | 基础模型/搜索 HTTP 适配、JSON/SSE 解析和错误处理 |
| `core.py` | 证据生成、引文及判断校验、候选来源整理 |
| `init_db.py` | 手动检查连接并创建缺失表 |
| `migrate_sqlite_to_mysql.py` | 备份并迁移旧库，不是日常启动步骤 |
| `probe_function_calling.py` | 手动请求模型以探测工具协议，可能计费 |
| `api/__init__.py` | Python 包标记 |
| `api/system.py` | 健康及配置状态接口 |
| `api/archive_routes.py` | 调查、追踪、控制、复核、导出等接口 |
| `api/categories.py` | 分类和统计接口 |
| `evaluation/run_offline.py` | 早期离线统计，仍可作为工具使用 |
| `evaluation/export_reviews.py` | 导出人工复核为候选标签 |
| `evaluation/evaluate_agent.py` | 三模式已保存报告对照评测 |
| `evaluation/samples.json` / `evaluation/agent_samples.json` | 合成开发样例，不是真实效果证据 |
| `requirements.txt` / `requirements-dev.txt` | 运行依赖和开发测试依赖 |
| `.env.example` / `.env` / `.env.说明.md` | 配置模板、私有配置、字段说明 |
| `local-token.txt` | 本地连接口令，不添加注释 |
| `courselens.sqlite3` / `backups/*.sqlite3` | 旧库及迁移备份 |
| `courselens.instance.lock` | 运行实例锁 |
| `__pycache__/` / `api/__pycache__/` | 自动生成的 Python 缓存 |
| `运行数据与缓存.说明.md` | 运行数据、备份和缓存的保留边界 |

## extension

| 文件 | 职责 |
| --- | --- |
| `package.json` / `package-lock.json` | 依赖、命令和安装版本锁 |
| `tsconfig.json` / `vite.config.ts` | TS 检查和构建配置 |
| `index.html` / `src/main.tsx` | 页面外壳和 React 挂载入口 |
| `scripts/build.mjs` | 构建界面、采集器和后台独立脚本 |
| `src/App.tsx` | 页面主组件 |
| `src/api.ts` | API 消息封装和错误处理 |
| `src/background.ts` | 本地请求代理、SSE Port、打开报告页 |
| `src/capture/collector.ts` | MAIN 环境观察正常响应和字幕轨道 |
| `src/capture/content.ts` | 挂件、DOM、iframe 与采集协调 |
| `src/capture/capture-utils.ts` | 评论去重、材料合并 |
| `src/hooks/useCapture.ts` | 材料刷新、补充、幂等提交 |
| `src/hooks/useRun.ts` | 报告读取、SSE、轮询及重连 |
| `src/shared/contracts.ts` / `src/shared/sse.ts` | 共享类型协议和 SSE 解析/进度逻辑 |
| `src/components/Settings.tsx` | 本地口令及连接状态 |
| `src/components/Materials.tsx` | 材料预览及采集范围 |
| `src/components/Report.tsx` | 报告总界面和工作区 |
| `src/components/InvestigationSections.tsx` | 身份/标题结果与执行追踪 |
| `src/components/EvidenceReference.tsx` | 引文、原文、来源及字幕时间链接 |
| `src/components/Presentation.tsx` | 公共提示、状态、时间、用量组件 |
| `src/components/InvestigationProgress.tsx` | 实时调查进度 |
| `src/components/InvestigationControl.tsx` | 暂停、停止、补充、继续 |
| `src/components/ArchiveHistory.tsx` / `History.tsx` | 历史筛选、分类、分页；后者转导出前者 |
| `src/components/ArchiveControls.tsx` | 收藏、备注、分类、人工复核 |
| `src/components/ReportManagement.tsx` | 运行状态、用量、导出、逻辑删除 |
| `src/tokens.css` / `style.css` / `ui.css` | 设计变量、基础样式、新版覆盖样式 |
| `public/manifest.json` | MV3 权限、脚本注入、后台和页面入口 |
| `public/pets/trace-listening.png` | 等待姿态 |
| `public/pets/trace-thinking.png` | 思考姿态 |
| `public/pets/trace-scanning.png` | 调查中姿态 |
| `public/pets/trace-presenting.png` | 展示姿态 |
| 配置旁的 `.说明.md` | 对应 JSON 的阅读说明 |
| `tests/progress.test.mjs` | SSE、重连及后台通信测试 |
| `node_modules/` | 第三方依赖，按锁文件安装，不逐个修改 |
| `dist/` | 浏览器加载的产物：HTML、三个 JS 及 map、assets、manifest、pets |

dist 的哈希文件名可能随构建变化。修改源码或 public 后重建，不直接编辑产物。

## tests 与 docs

| 文件 | 职责 |
| --- | --- |
| `tests/conftest.py` | 测试数据库、材料、预算与外部请求隔离 |
| `tests/test_baseline.py` | 参数、材料检索、原报告保护、历史查询 |
| `tests/test_graph_flow.py` | 图、工具、暂停恢复、预算、重放和故障补偿 |
| `tests/test_events.py` | SSE 鉴权、补读、心跳、断线及控制接口 |
| `tests/test_worker.py` | 工作线程继续原图调查 |
| `tests/test_evaluation.py` | 效果评测计数及材料匹配 |
| `docs/ARCHITECTURE.md` | 当前调用链、图、恢复、SSE 和数据边界 |
| `docs/DATABASE_TESTING.md` | 正式 MySQL、测试 SQLite 和验证命令 |
| `docs/validation/` | 历史 JSON/XML 验证证据，说明见目录 README |
| `docs/STAGE0_BASELINE.json` | 2026-11-25 基线证据，不是当前配置 |
