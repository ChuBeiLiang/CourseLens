# 【文件用途】交付打包脚本：遍历工程并排除密钥、数据库和缓存，复制到固定 Windows 临时目录并生成 ZIP。不是启动入口；目标路径写死在源码中，复用到其他电脑时应先检查路径。
# 【阅读方式】中文说明对应紧随其后的原代码；只增加注释，不改变表达式、函数签名或执行顺序。
# 【主要变量】
# archive：ZIP 交付文件路径。
# dest：输出目录 Path。
# excluded：打包时忽略的目录名称集合。
# path：当前文件路径或 HTTP 路径。
# rel：相对于项目/交付目录的相对路径。
# root：项目根目录 Path。
# target：当前文件的复制目标。
# z：已打开的 ZIP 写入对象。
# 字符串文档说明：位于模块/函数第一条语句时成为 __doc__；不是待执行的业务逻辑。
"""Copy a clean delivery tree and zip it, excluding credentials and run records."""
# from … import … 从 pathlib 中导入 Path；导入不会调用这些函数，但首次加载模块会执行其顶层代码。
from pathlib import Path
# import 导入模块 shutil，后续通过“模块名.成员”访问标准库或项目功能。
import shutil
# import 导入模块 zipfile，后续通过“模块名.成员”访问标准库或项目功能。
import zipfile
# 赋值给 root：Path(__file__).resolve().parent 属性。
root=Path(__file__).resolve().parent
# 赋值给 dest：构造文件系统路径对象；调用参数见括号。
dest=Path('C:/Users/lwh/AppData/Local/Temp/CourseLens-0.2')
# 赋值给 excluded：集合 {'.venv', '.build-tmp', '__pycache__', '.pytest_cache', 'node_modules', '.git'}。
excluded={'.venv','.build-tmp','__pycache__','.pytest_cache','node_modules','.git','backups','orm-failures'}
# for 循环：从 root.rglob('*') 依次取元素并绑定给 path；若目标有逗号，则将元素解包为多个变量。
for path in root.rglob('*'):
    # 赋值给 rel：path.relative_to：计算相对于指定目录的路径。
    rel=path.relative_to(root)
    # if 条件分支：当 not path.is_file() or excluded.intersection(rel.parts) 为真时执行缩进代码；条件中的 and/or 会短路，后续字段访问依赖前项检查。
    # continue 跳过本轮循环剩余代码，直接处理下一项。
    if not path.is_file() or excluded.intersection(rel.parts) or any(part.endswith('.sqlite3.failures') for part in rel.parts):continue
    # if 条件分支：当 path.name in ('.env', 'local-token.txt') or path.suffix in ('.sqlite3', '.pyc') 为真时执行缩进代码；条件中的 and/or 会短路，后续字段访问依赖前项检查。
    # continue 跳过本轮循环剩余代码，直接处理下一项。
    if path.name in ('.env','local-token.txt') or path.suffix in ('.sqlite3','.pyc','.lock','.legacy-imported'):continue
    # 赋值给 target：数值除法；Path 对象重载 / 为拼接路径：dest / rel。
    target=dest/rel
    # target.parent.mkdir：创建目录，parents/exist_ok 控制父目录与已存在行为；此行使用调用的副作用，不把返回值保存到变量。
    target.parent.mkdir(parents=True,exist_ok=True)
    # shutil.copy2：复制文件并尽量保留元数据；此行使用调用的副作用，不把返回值保存到变量。
    shutil.copy2(path,target)
# Never copy an existing secret, even if one was configured during testing.
# 赋值给 target：数值除法；Path 对象重载 / 为拼接路径：dest / 'backend/.env'。
target=dest/'backend/.env'
# if 条件分支：当 not target.exists() 为真时执行缩进代码；条件中的 and/or 会短路，后续字段访问依赖前项检查。
# shutil.copy2：复制文件并尽量保留元数据；此行使用调用的副作用，不把返回值保存到变量。
if not target.exists():shutil.copy2(root/'backend/.env.example',target)
# 赋值给 archive：构造文件系统路径对象；调用参数见括号。
archive=Path('C:/Users/lwh/AppData/Local/Temp/CourseLens-v0.2.zip')
# with 上下文管理：调用 zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED)，as z 绑定进入上下文后的对象。离开代码块时执行退出逻辑（事务提交/回滚、资源关闭或异常验证，取决于对象）。
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    # for 循环：从 dest.rglob('*') 依次取元素并绑定给 path；若目标有逗号，则将元素解包为多个变量。
    for path in dest.rglob('*'):
        # if 条件分支：当 not path.is_file() 为真时执行缩进代码；条件中的 and/or 会短路，后续字段访问依赖前项检查。
        # continue 跳过本轮循环剩余代码，直接处理下一项。
        if not path.is_file():continue
        # 赋值给 rel：path.relative_to：计算相对于指定目录的路径。
        rel=path.relative_to(dest)
        # if 条件分支：当 excluded.intersection(rel.parts) or path.name in ('.env', 'local-token.txt') or path.suffix in ('.sqlite3', '.pyc') 为真时执行缩进代码；条件中的 and/or 会短路，后续字段访问依赖前项检查。
        # continue 跳过本轮循环剩余代码，直接处理下一项。
        if excluded.intersection(rel.parts) or path.name in ('.env','local-token.txt') or path.suffix in ('.sqlite3','.pyc'):continue
        # 调用 z.write(path, Path('CourseLens') / rel)；此行使用调用的副作用，不把返回值保存到变量。
        z.write(path,Path('CourseLens')/rel)
    # Blank configuration template only; never the user's current file.
    # 调用 z.write(root / 'backend/.env.example', 'CourseLens/backend/.env')；此行使用调用的副作用，不把返回值保存到变量。
    z.write(root/'backend/.env.example','CourseLens/backend/.env')
# 调用 print(archive)；此行使用调用的副作用，不把返回值保存到变量。
print(archive)
# 调用 print('Bytes:', archive.stat().st_size)；此行使用调用的副作用，不把返回值保存到变量。
print('Bytes:',archive.stat().st_size)
