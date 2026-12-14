# STEP 2旧说明：HTTP依赖，当时尚无SQLAlchemy Session。
"""STEP 3以后：HTTP鉴权和请求级Session依赖；后台任务另建自己的Session。"""
import secrets
from typing import Optional
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyHeader
import service
from database import session_scope


def get_session():
    """STEP 3：请求级只读Session。yield交给路由，响应结束后关闭；后台不能复用它。"""
    with session_scope() as session:
        yield session

header = APIKeyHeader(name='X-CourseLens-Token', auto_error=False,
                     description='填写本地连接口令，不是阿里云API密钥')


def auth(value: Optional[str] = Depends(header)):
    """FastAPI先执行header取请求头，再把值注入这里；失败中断路由并返回401。"""
    # STEP 2初稿：compare_digest(value, service.TOKEN)。str版本只支持ASCII，
    # 转UTF-8字节也能处理自定义口令，错误值始终返回401而不是触发TypeError。
    if not value or not secrets.compare_digest(value.encode('utf-8'), service.TOKEN.encode('utf-8')):
        raise HTTPException(401, '请填写正确的本地连接口令。')
