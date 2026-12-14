# extension/tsconfig.json 说明

更新日期：2026-12-04。用于当前正式 React/TypeScript 源码。

| 选项 | 值及用途 |
| --- | --- |
| `target` | ES2022，语言目标 |
| `lib` | ES2022、DOM、DOM.Iterable |
| `module` / `moduleResolution` | ESNext / Bundler，配合打包器处理模块 |
| `jsx` | react-jsx，React 自动 JSX 转换 |
| `strict` | true，严格类型检查 |
| `skipLibCheck` | true，跳过第三方声明内部检查，仍检查项目源码 |
| `noEmit` | true，tsc 不输出 JS，实际构建由 Vite/esbuild 完成 |
| `types` | chrome、vite/client，扩展 API 和资源导入声明 |
| `include` | src，当前正式源码范围 |

TypeScript 类型不会自动校验网络 JSON，后端仍使用 Pydantic 和证据校验。修改规则应改严格 JSON，解释放本文。
