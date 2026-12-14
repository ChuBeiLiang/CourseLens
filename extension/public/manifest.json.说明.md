# extension/public/manifest.json 说明

更新日期：2026-12-04。当前扩展版本 0.3.1，使用 Manifest V3。

| 字段 | 当前用途 |
| --- | --- |
| `manifest_version` | 3，浏览器扩展规范版本 |
| `name` / `description` / `version` | 扩展名称、描述、版本；version 当前为 0.3.1 |
| `permissions` | storage，保存本地口令和界面设置 |
| `host_permissions` | http://127.0.0.1:8765/*，本地后端请求权限 |
| `background` | background.js，module 类型 Service Worker |
| `content_scripts[0]` | collector.js，在B站 MAIN 环境 document_start 注入 |
| `content_scripts[1]` | content.js，在B站隔离环境 document_idle 注入 |
| `web_accessible_resources` | 向匹配B站页面开放 index.html、assets/*、pets/* |
| `action.default_popup` / `options_page` | index.html，同一 React 界面入口 |

材料合并工具被打包进 content.js，不独立注入。public 是源清单；dist 中同名 JSON 和本文是构建副本，随前端构建复制。修改源文件后重新构建和重新加载扩展。
