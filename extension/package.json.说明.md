# extension/package.json 说明

更新日期：2026-12-04。正式界面是 React + TypeScript，版本 0.3.1。

| 字段 | 当前值与用途 |
| --- | --- |
| `name` | courselens-extension |
| `version` | 0.3.1 |
| `private` | true，防止 npm 意外发布 |
| `type` | module，Node 将 .js 按 ESM 处理 |
| `scripts.test` | `node --test tests/*.test.mjs`，正式前端测试 |
| `scripts.build` | `tsc --noEmit && node scripts/build.mjs`，先检查再构建 |
| `scripts.typecheck` | `tsc --noEmit`，仅检查类型 |
| `dependencies` | React、ReactDOM，正式界面依赖 |
| `devDependencies` | TypeScript、Vite、esbuild 及 Chrome/React 类型声明 |

依赖的兼容版本范围在 package.json，安装的精确依赖树在 package-lock.json。Vite 构建面板和 CSS，esbuild 构建采集器、内容脚本和后台；浏览器加载 dist。测试源码长期保留，无需额外 Vitest 环境。
