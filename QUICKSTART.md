# CourseLens 快速开始

更新日期：2026-12-04。PowerShell 命令从项目根目录执行。

## 配置后端

已有 `backend/.env` 时保留原配置；新机器才从 `backend/.env.example` 复制。主要设置：

- `DATABASE_URL`：正式 MySQL 连接串，形如 `mysql+pymysql://USER:URL_ENCODED_PASSWORD@127.0.0.1:3306/courselens?charset=utf8mb4`。
- `LLM_API_KEY`、`LLM_MODEL`、`LLM_BASE_URL`、`DASHSCOPE_NATIVE_BASE_URL`：账号实际可用的模型和接口。
- `INVESTIGATION_MODE=langgraph`：新调查使用持久图，未设置也默认使用此模式。
- `COURSELENS_LOCAL_TOKEN`：可选固定本地口令，未设置时后端生成并写入 `backend/local-token.txt`。

进程环境变量优先于 `.env`。配置值不支持 shell 变量展开，不要在值后追加行内注释。修改后重启后端。详见 [配置说明](backend/.env.说明.md)。

## 检查和启动

默认解释器为 `%USERPROFILE%\.conda\envs\courselens310\python.exe`，要求 Python >=3.10 和已安装依赖：

```powershell
./start-backend.ps1 -Check
./start-backend.ps1
```

也可双击 `start-local.cmd`。先启动 MySQL，关闭旧后端，只运行一个服务实例。接口文档为 `http://127.0.0.1:8765/docs`。

其他解释器可通过 `-PythonPath` 或 `COURSELENS_PYTHON` 指定：

```powershell
./start-backend.ps1 -PythonPath 'C:\path\to\python.exe'
```

新环境需自行安装依赖；以本机默认解释器为例：

```powershell
& "$env:USERPROFILE\.conda\envs\courselens310\python.exe" -m pip install -r backend/requirements-dev.txt
& "$env:USERPROFILE\.conda\envs\courselens310\python.exe" -B backend/check_runtime.py --dev
```

只运行后端可安装 `backend/requirements.txt`。启动脚本不自动安装依赖，已配置 MySQL 的本机也不需要每次执行旧库迁移。

## 加载和使用扩展

1. Chrome 打开 `chrome://extensions`，Edge 打开 `edge://extensions`。
2. 开启开发者模式，加载已解压的扩展，选择 `extension/dist`。
3. 扩展设置中填写本地口令并检查连接。有固定配置时使用配置值，否则使用 `backend/local-token.txt`。
4. 刷新B站视频页，打开小侦探，查看采集情况后开始调查。

模型 API 密钥和本地口令不同，扩展中只填后者。字幕依赖页面提供可读轨道，可开启播放器 CC 后刷新材料。评论为空时先滚动评论区，让网页正常加载，再刷新材料。没有取得字幕不代表视频没有相关内容。

报告分为调查结果、我的记录、运行与导出。人工复核不触发新调查。暂停后可追加有出处的材料并继续；结果不确定的外部请求需明确允许才重发。

## 修改前端后构建

有系统 Node/npm 时：

```powershell
Push-Location extension
try {
    npm ci
    npm run build
} finally {
    Pop-Location
}
```

本机也可执行：

```powershell
./build-extension.ps1 -SkipInstall
```

首次或依赖变化后去掉 `-SkipInstall`。构建需要 npm 和前端依赖。

修改 `src/` 或 `public/`，不要直接修改 `dist/`。构建后在扩展管理页重新加载，再刷新视频页。

## 测试与清理

[数据库与测试](docs/DATABASE_TESTING.md) 提供 SQLite、独立 MySQL、前端测试和离线评测命令。

`.build-tmp/npm-cache/` 是可清理缓存。`npm-tool/` 是构建脚本找不到系统 `npm.cmd` 时使用的备用工具，目前本机存在此依赖；先验证系统 npm 和构建可用，再整删 `.build-tmp/`。

本次已清理 npm 缓存、旧注释脚本、源码快照、conda 日志和无关项目暂存目录。Python 环境、正式配置和数据库没有删除。
