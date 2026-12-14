"""STEP 3：唯一配置入口。读取本机.env，但日志和响应绝不输出数据库/模型密码。"""
import os
from pathlib import Path
ROOT = Path(__file__).resolve().parent


def load_env():
    """已有环境变量优先；不覆盖用户文件，也不打印配置值。"""
    path = ROOT / '.env'
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            if line.strip() and not line.lstrip().startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()


def database_url():
    """没配置MySQL时使用独立ORM库，不在旧SQLite表上create_all改结构。"""
    value = os.getenv('DATABASE_URL') or 'sqlite:///' + str(ROOT / 'courselens_orm.sqlite3')
    if not value.startswith(('sqlite:///', 'mysql+pymysql://')):
        raise ValueError('DATABASE_URL仅支持sqlite或mysql+pymysql')
    return value


def queue_capacity():
    return max(1, int(os.getenv('QUEUE_CAPACITY', '20')))


def provider_settings():
    """配置只在后端使用；API只返回是否配置，不得返回本字典。"""
    return dict(key=os.getenv('LLM_API_KEY','') or os.getenv('DASHSCOPE_API_KEY',''),
        model=os.getenv('LLM_MODEL','qwen3.8-flash'),
        base=os.getenv('LLM_BASE_URL','https://dashscope.aliyuncs.com/compatible-mode/v1'),
        native_base=os.getenv('DASHSCOPE_NATIVE_BASE_URL','https://dashscope.aliyuncs.com/api/v1'),
        search=os.getenv('SEARCH_ENABLED','true').lower()=='true')


def investigation_mode():
    """STEP 13：新调查默认LangGraph；agent/baseline保留作对照，旧任务按自身版本执行。"""
    value=os.getenv('INVESTIGATION_MODE','langgraph').lower()
    if value not in ('agent','baseline','langgraph'):raise ValueError('INVESTIGATION_MODE must be langgraph, agent or baseline')
    return value


def agent_limits():
    """本机硬上限不由模型修改；环境值超出范围时拒绝启动该次执行，而非默默扩大预算。"""
    limits={}
    for name,default,ceiling in (('MODEL_CALLS',4,8),('TOOL_CALLS',8,20),('SEARCH_CALLS',1,3),('READ_CALLS',2,5),('WALL_SECONDS',180,600)):
        value=int(os.getenv('AGENT_MAX_'+name,str(default)))
        if not 1<=value<=ceiling:raise ValueError('invalid agent budget: '+name)
        limits[name.lower()]=value
    limits['message_chars']=32000
    limits['tool_chars']=6000
    return limits
