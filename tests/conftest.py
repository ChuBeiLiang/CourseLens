"""正式运行使用MySQL；默认测试用临时SQLite快速验证业务，隔离backend/.env中的正式库。

SQLite不覆盖MySQL特有的排序规则、事务锁与类型行为。MySQL集成验证可设置
COURSELENS_TEST_DATABASE_URL，仅接受courselens_test_前缀的独立测试库；每个测试会重建表。
模型、搜索、网页默认禁止联网；具体测试要显式提供替身，不消耗付费额度。
运行命令与覆盖边界见docs/DATABASE_TESTING.md。
"""
import os
import sys
import tempfile
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
temporary=tempfile.TemporaryDirectory(prefix='courselens_pytest_')
test_url=os.getenv('COURSELENS_TEST_DATABASE_URL','')
if test_url:
    from sqlalchemy.engine import make_url
    parsed=make_url(test_url)
    if parsed.drivername!='mysql+pymysql' or not (parsed.database or '').startswith('courselens_test_'):
        raise RuntimeError('只允许courselens_test_前缀的独立MySQL测试库')
os.environ['DATABASE_URL']=test_url or 'sqlite:///'+str(Path(temporary.name)/'test.sqlite3')
os.environ['FAILURE_DIRECTORY']=str(Path(temporary.name)/'failures')
os.environ['INSTANCE_LOCK']=str(Path(temporary.name)/'instance.lock')
os.environ['LLM_API_KEY']='fixture-not-a-real-key'
sys.path.insert(0,str(ROOT/'backend'))
from database import Base,engine,initialize_schema
import archive


@pytest.fixture(autouse=True)
def isolated_database(monkeypatch):
    """每个测试重建独立表，避免测试顺序影响结果；生产配置已在导入前隔离。"""
    initialize_schema()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    monkeypatch.setenv('INVESTIGATION_MODE','agent')
    monkeypatch.setenv('SEARCH_ENABLED','true')
    monkeypatch.setenv('AGENT_PRICING_JSON','{}')
    for name,value in dict(MODEL_CALLS=4,TOOL_CALLS=8,SEARCH_CALLS=1,READ_CALLS=2,WALL_SECONDS=180).items():
        monkeypatch.setenv('AGENT_MAX_'+name,str(value))
    def forbidden(*args,**kwargs):
        raise AssertionError('测试禁止访问真实模型、搜索或网页；请提供替身')
    monkeypatch.setattr('agent_provider.chat_sync',forbidden)
    monkeypatch.setattr('agent_provider.search_sources_sync',forbidden)
    monkeypatch.setattr('providers.request',forbidden)
    monkeypatch.setattr('investigation_tools.read_public_html',forbidden)
    yield


@pytest.fixture
def payload():
    return dict(url='https://www.bilibili.com/video/BV1HKWv6bEwe/',title='工具调用教程',description='这是教学简介',
        uploader='测试讲师',uploader_url='',comments=[],subtitles=[],collection={},captured_at=archive.now(),supplement='')


@pytest.fixture
def make_run(payload):
    def create(**changes):
        import secrets
        material={**payload,**changes}
        identifier,_=archive.create(material,secrets.token_hex(12),'fixture-model',100)
        return identifier
    return create


def pytest_sessionfinish(session,exitstatus):
    engine.dispose()
    temporary.cleanup()
