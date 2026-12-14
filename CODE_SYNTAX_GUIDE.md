# 本项目的语法与用法速查

更新日期：2026-12-04。本文件配合当前源码阅读。示例用于讲语法，不是额外运行的项目代码；架构和文件职责见 [阅读指南](PROJECT_READING_GUIDE.md)。

## Python：先读缩进和数据形状

| 语法 | 本项目里的意思 |
| --- | --- |
| `def f(x):` | 定义函数，x 为形参；调用 `f(value)` 才执行函数体 |
| 缩进 | 决定 if/for/with/函数的代码块，不只是排版 |
| `return value` | 立刻退出当前函数并返回值；没有显式 return 就返回 None |
| `a,b = pair` | 解包，将二元序列的两项分别赋给 a 和 b |
| `{'text': text}` / `dict(text=text)` | 两种构造字典的方式，右侧 text 是变量，键是字符串 text |
| `d['key']` / `d.get('key',default)` | 前者缺键报 KeyError，后者缺键返回默认值；已有键值为 None 不会被 get 自动替换 |
| `[]` / `()` / `set()` | 列表、元组、集合；元组可作去重键，集合用于唯一值记录 |
| `(run_id,)` | 末尾逗号让它成为单元素元组；当前业务查询主要使用 SQLAlchemy 表达式 |
| `items[:30]` | 切片取前 30 项，不包含索引 30；超出长度不会报错 |
| `[expr for x in xs if cond]` | 列表推导式：遍历、筛选、映射，最后一次性生成列表 |
| `{x['id']:x for x in xs}` | 字典推导式，建立 ID 到对象的查找索引，重复键后者覆盖前者 |
| `sum(len(x) for x in xs)` | 生成器表达式按需产生长度供 sum 使用，不先建长度列表 |
| `any(...)` / `all(...)` | 至少一个为真/全部为真；两者可短路，空序列分别返回 False/True |
| `and` / `or` / `not` | 短路逻辑；and/or 返回实际操作数，不一定是 bool |
| `a if cond else b` | Python 条件表达式，对应 JS 的 cond ? a : b |
| `*args` / `**kwargs` | 定义时收集位置/关键字参数，调用时展开序列/字典 |
| `f'E{n}'` | f-string，将 n 的值插入字符串；不是 SQL 参数绑定替代品 |
| `r'\S+'` | 原始字符串减少 Python 转义处理；内容仍由正则引擎解释 |
| `try/except/finally` | 处理异常；finally 无论是否失败都执行，适合资源清理 |
| `raise X(...) from None` | 主动抛异常并隐藏原异常链，项目用来避免展示底层服务商细节 |
| `class X(Exception): pass` | 定义可按类型区分的自定义异常，pass 表示没有额外实现 |
| `with resource as x` | 调用对象的上下文进入/退出协议，退出行为取决于对象 |
| `lambda x: expr` | 只有一个返回表达式的匿名函数，用于测试替身等 |
| `@decorator` | 将函数交给装饰器处理；FastAPI 用来注册路由，pytest 用来注册夹具/参数集 |
| `async def` / `await` | 定义协程/等待异步操作；协程函数调用时只得到协程对象 |
| `asyncio.to_thread(fn,arg)` | 将阻塞函数放到线程执行；await 等待结果，不等于取消时能终止线程 |
| `if __name__=='__main__'` | 只在脚本直接运行时调用 main，作为模块导入时不自动监听端口 |
| `Path(...) / 'file'` | Path 重载 `/` 连接文件路径，不是数值除法 |

当前数据库使用 `with session_scope(...) as session`：成功提交、异常回滚、最后关闭 Session。HTTP 响应对象的 with 负责关闭响应；线程锁的 with 负责进入时加锁、退出时释放。相同语法的退出行为取决于对象。

`select(Model).where(...)` 是 SQLAlchemy 查询表达式；`.with_for_update()` 用于需要行锁的查询。SQLite 兼容分支的 `BEGIN IMMEDIATE` 用于其写事务，不能当作 MySQL 行锁的等价验证。`CAPACITY_LOCK` 保护单进程入队容量检查；工作线程另有跨进程实例锁。

业务层通过 ORM 表达式传值，不拼接用户输入为 SQL。旧 SQLite 迁移代码可能仍使用其驱动的参数占位符；这属于迁移兼容代码，正式连接由 `DATABASE_URL` 决定。测试数据库区别见 [数据库与测试](docs/DATABASE_TESTING.md)。

## JavaScript：函数、对象和异步

| 语法/API | 本项目里的意思 |
| --- | --- |
| `const` / `let` | const 不能重新绑定，let 可以；const 对象的内部字段仍可修改 |
| `()=>expr` | 箭头函数，单表达式隐式返回；`()=>{...}` 要显式 return |
| `(()=>{...})()` | IIFE，定义后立即调用，形成私有作用域 |
| 闭包 | 函数可以继续访问定义时外层变量；finish 使用 began/intent，按钮回调保留对应 item |
| `function(...args)` | 普通函数保留动态 this；collector 包装 fetch/XHR 需要用 call/apply 转发这个 this |
| `fn.call(thisArg,a,b)` / `fn.apply(thisArg,args)` | 指定函数调用时的 this，分别逐个或以数组传参 |
| `obj?.x` / `arr?.[0]` | 接收者为 null/undefined 时不再访问，结果 undefined；并非完整输入校验 |
| `x || default` | x 为假值时用默认值，空字符串和 0 也会触发回退 |
| `x && action()` | x 为真值时才执行右侧，否则短路 |
| `cond ? a : b` | 三元条件表达式，只求值选中的分支 |
| `===` / `!==` | 严格相等/不等，不先把字符串转换为数字 |
| `{a,b}` | 对象属性简写，等价于 `{a:a,b:b}` |
| `const {localToken=''} = obj` | 对象解构并为 undefined 提供默认值 |
| `({petPosition:p})=>...` | 从参数对象取 petPosition，并在函数内改名为 p |
| `const [k,v] = pair` | 数组解构，按位置绑定键和值 |
| `{...old,text:newText}` | 浅复制并覆盖字段；嵌套对象仍可能共享引用 |
| `[...a,...b]` | 合并数组元素；顺序决定去重时保留哪一条 |
| `structuredClone(obj)` | 对支持的数据做结构化深拷贝，提交时与可编辑 UI 状态分离 |
| `for (const x of xs)` | 遍历值；区别于 for…in 枚举属性名 |
| `.map` / `.filter` / `.find` | 映射新数组、筛选新数组、找第一个匹配项 |
| `.slice(0,n)` | 不修改原值的截取；字符串长度按 UTF-16 代码单元计算，与 Python 字符计数不是完全相同概念 |
| `new Set()` / `new Map()` | 唯一值集合 / 键值映射；Map 的 key 不局限于字符串 |
| `new WeakMap()` | 对象弱键映射，不阻止 XHR 实例被垃圾回收 |
| `` `${n}条` `` | 模板字符串插入表达式；反引号还允许多行文本 |
| `async` / `await` | 返回 Promise 的函数 / 等待 Promise；只暂停此异步流程 |
| `.then(fn).catch(fn)` | Promise 成功/失败回调链，异步副本解析的错误在自己的 catch 中处理 |
| `setTimeout(fn,1500)` | 安排稍后执行，不是准确休眠 1500ms；事件循环忙时可能更晚 |
| `setInterval(fn,1000)` | 重复安排检查；此项目用于路由/可见性检测，不代表每秒请求模型 |
| `return true`（消息监听器） | Chrome 回调模式约定：保留异步 reply 通道，不是调查成功标记 |

`fetch()` 收到 HTTP 4xx/5xx 通常仍会成功返回 Response，因此必须检查 `response.ok`；网络异常、超时或解析失败才通过异常路径处理。`response.json()` 返回 Promise；读到 HTTP 响应头不意味着 JSON 已完成解析。

DOM 的 `textContent` 和 `createTextNode` 把外部材料当文本。`innerHTML` 会解析 HTML；当前 React 界面通过文本表达式展示外部材料。采集挂件仍使用 DOM API。`setAttribute` 设置属性，`classList.toggle('open',flag)` 增删类名，`replaceChildren()` 替换子节点。

Shadow DOM 用来隔离样式；iframe 则有独立文档/窗口和扩展 origin。MAIN 世界、内容脚本隔离世界、扩展 iframe、后台 worker 是不同执行环境，不能把“同一页能看到”当成“任意全局变量互通”。

## 正则表达式

| 写法 | 含义与示例 |
| --- | --- |
| `^` / `$` | 字符串起点/终点；任务 ID 校验要求整串匹配 |
| `[a-f0-9]{24}` | 24 个小写十六进制字符，不是任意长度 ID |
| `(?:a|b)` | 非捕获分组，在 a 或 b 中选择，不额外产生捕获结果 |
| `(…)` | 捕获分组；路径 `.match(...)?[1]` 的实际代码用 `?.[1]` 读取视频 ID |
| `.` / `.{0,20}` | 任意非换行字符 / 最多 20 个，用于匹配两类词之间有限距离 |
| `\S{3,30}` | 3 到 30 个非空白字符 |
| `?`（量词） | 前一项可出现 0 或 1 次，播放器路径里的 wbi 层可选 |
| `/pattern/.test(s)` | JS 中判断是否匹配；Python 的 re.search 则返回匹配对象或 None |

规则只产生文本线索，不理解完整语境。`quote in e['text']` 只是子串逐字匹配，不等于模型解释已经被事实核验。

## TypeScript 与 React

`type` 描述静态结构，不会自动校验网络 JSON；`string`、`boolean`、`unknown`、`any` 的区别影响编译检查，不会改变已经接收的数据。`unknown` 要先判断类型再安全访问，`any` 会放弃这些约束。

`Capture|null` 是联合类型，`'history'|'settings'|'investigate'` 是字面量联合；`Record<string,string>` 是字符串键值字典；`body?:unknown` 表示参数可省略；非空断言 `node!` 不会在运行时修复 null。

JSX 不是 HTML 字符串，而是编译后构造元素的表达式。`className` 对应 class，`onClick={fn}` 绑定回调，`{expr}` 嵌入 JS，`<>...</>` 为不增加 DOM 包装的 Fragment。列表的 `key` 帮 React 关联前后渲染元素。`useState` 的 setter 通知 React 更新，受控输入用 value 与 onChange 保持同步。

`useEffect(fn,[])` 在挂载后建立外部订阅，返回函数在清理时执行；`useEffect(fn,[id])` 在 id 变化时先清理再建立副作用。清计时器不能取消已发请求，因此 Hook 使用 stopped/alive 等标记忽略过期响应，并在清理时断开相应进度订阅。

## CSS、HTML 与命令脚本

CSS 中 `.class` 选类，`#id` 选 ID，空格选后代，`>` 选直接子元素，`[open]` 选属性，`:hover` 等选状态。`--nt-*` 是自定义属性，用 `var(--nt-*)` 读取；`oklch` 的三个分量是亮度/色度/色相。`px` 是 CSS 像素，`rem` 相对根字号，`1fr` 分配网格剩余空间，百分比的参照由属性决定。每项具体布局/颜色/尺寸已在 CSS 源文件旁注释。

HTML `head` 放元信息，`body` 放内容，`meta charset` 决定字符编码，viewport 影响移动设备布局；`script` 放在容器后方确保默认脚本执行时 root 已存在。注释不能插进 `<script src=...></script>` 的脚本文本或 `<title>` 内容中。

PowerShell 的 `$PSScriptRoot` 是脚本目录，`$env:NAME` 是环境变量，`&` 调用程序，`-ne` 比较不相等，`$LASTEXITCODE` 读取外部进程退出码，`| Out-Null` 丢弃管道输出。CMD 的 `%~dp0` 是批处理目录，`cd /d` 同时切换盘符和目录，`REM` 是注释。两种 shell 语法不能混用。
