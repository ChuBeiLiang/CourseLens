"""检查启动环境，不导入业务模块、不连接数据库、不创建调查。"""
import argparse
import sys
from importlib import metadata
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dev',action='store_true',help='同时检查正式测试依赖')
    args=parser.parse_args()
    if sys.version_info<(3,10):
        print('CourseLens LangGraph requires Python >=3.10; current: '+sys.version.split()[0])
        return 1
    requirements=Path(__file__).with_name('requirements.txt')
    files=[requirements]
    if args.dev:files.append(requirements.with_name('requirements-dev.txt'))
    problems=[]
    for path in files:
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line=line.strip()
            if not line or line.startswith(('#','-r')):continue
            name,expected=line.split('==',1)
            try:actual=metadata.version(name)
            except metadata.PackageNotFoundError:actual='missing'
            if actual!=expected:problems.append(name+': '+actual+' (expected '+expected+')')
    if problems:
        print('\n'.join(problems))
        target=files[-1]
        print('Install dependencies: "'+sys.executable+'" -m pip install -r "'+str(target)+'"')
        return 1
    print('CourseLens runtime ready: Python '+sys.version.split()[0]+', LangGraph '+metadata.version('langgraph'))
    return 0


if __name__=='__main__':raise SystemExit(main())
