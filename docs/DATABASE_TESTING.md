# 数据库与测试

更新日期：2026-12-04。实现依据是 `backend/config.py`、`backend/database.py`、`tests/conftest.py`。

## 正式 MySQL 与测试 SQLite

| 场景 | 数据库来源 | 生命周期 |
| --- | --- | --- |
| 本机正式运行 | 环境或 `backend/.env` 的 `DATABASE_URL`，本机配置为 MySQL | 长期保存真实调查 |
| 默认 pytest | 临时目录中的 SQLite，测试覆盖 `DATABASE_URL` | 每个测试重建表，会话结束清理 |
| MySQL 集成测试 | `COURSELENS_TEST_DATABASE_URL` 指定的独立 MySQL 库 | 每个测试删除并重建项目表 |
| 无数据库配置的兼容运行 | `backend/courselens_orm.sqlite3` | ORM 兼容库，不是默认测试库 |
| 旧版迁移来源 | `backend/courselens.sqlite3`、`backend/backups/` | 旧数据及备份，不是 MySQL 文件 |

SQLite 测试不表示正式系统退回 SQLite。业务层使用同一套 SQLAlchemy 模型和 Session，测试替换的是连接目标。

SQLite 能快速检查图流程、暂停恢复、预算、引用、SSE、幂等和评测逻辑，无需启动数据库服务。但它不能代替 MySQL 的字符集/排序规则、事务锁、并发竞争、JSON 与类型映射、连接池及实际服务连接验证。整套测试在 MySQL 下通过也不等于覆盖了所有高并发场景。

## 数据隔离

夹具在导入业务模块前设置测试 `DATABASE_URL`；配置加载器使用 `setdefault`，不会用 `.env` 覆盖它。故障目录和实例锁也放到临时目录，模型、搜索、网页请求默认被拦截，具体测试使用替身。

每个测试执行 `drop_all/create_all`。因此 MySQL 模式只接受 `mysql+pymysql` 驱动，且库名必须以 `courselens_test_` 开头。前缀只是防误选检查：仍须保证这个库没有业务资料，测试账号只获授该测试库权限。

默认夹具将调查模式设为 `agent`，便于基础工具测试；图测试显式切到 `langgraph`。这不会修改正式 `.env`。

## 默认离线测试

在项目根目录运行。清除当前终端可能残留的 MySQL 测试 URL，确保使用临时 SQLite：

```powershell
Remove-Item Env:COURSELENS_TEST_DATABASE_URL -ErrorAction SilentlyContinue
& "$env:USERPROFILE\.conda\envs\courselens310\python.exe" -B -m pytest -q
```

不要向 pytest 传正式 MySQL 地址。测试源码长期保留在 `tests/`。

## 独立 MySQL 集成测试

先准备专用测试库（例如 `courselens_test_local`）和只可访问该库的测试账号。以下连接串是占位示例，需要替换成实际测试配置：

```powershell
$env:COURSELENS_TEST_DATABASE_URL='mysql+pymysql://TEST_USER:URL_ENCODED_TEST_PASSWORD@127.0.0.1:3306/courselens_test_local?charset=utf8mb4'
try {
    & "$env:USERPROFILE\.conda\envs\courselens310\python.exe" -B -m pytest -q
} finally {
    Remove-Item Env:COURSELENS_TEST_DATABASE_URL -ErrorAction SilentlyContinue
}
```

这个命令会反复重建测试库中的项目表。不要填写正式库，不需要修改 `backend/.env`。SQLite 和 MySQL 是同一套测试的两种后端，结果需分别报告。

## 前端检查

系统 npm 可用时：

```powershell
Push-Location extension
try {
    npm test
    npm run build
} finally {
    Pop-Location
}
```

无系统 npm 的本机可用已有备用工具：

```powershell
$nodeExe=Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe'
Push-Location extension
try {
    & $nodeExe ../.build-tmp/npm-tool/package/bin/npm-cli.js test
} finally {
    Pop-Location
}
./build-extension.ps1 -SkipInstall
```

`npm test` 使用 Node 原生运行器；构建先检查 TypeScript，再生成扩展。没有旧的可选前端分支。

## 效果评测

只读取已有报告，不自动发起付费调查：

```powershell
New-Item -ItemType Directory -Path .build-tmp -Force | Out-Null
& "$env:USERPROFILE\.conda\envs\courselens310\python.exe" backend/evaluation/evaluate_agent.py --dataset backend/evaluation/agent_samples.json --output .build-tmp/evaluation-template.json
```

未传预测时仅生成空模板，不代表准确率。实际对照可传 `--predictions my_predictions.json`，或以 `--from-db` 只读配对数据库已有报告。格式为 `[{"id":"样例ID","mode":"langgraph","export":{...完整导出...}}]`，支持 baseline、agent、langgraph。

对照时还要匹配原材料、补充材料和版本。合成样例只用于开发；真实效果需要独立人工标签和真实报告。验证范围见 [历史验证证据](validation/README.md)。
