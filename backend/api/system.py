"""STEP 2：健康检查与配置状态。"""
from fastapi import APIRouter, Depends
from dependencies import auth
from schemas import ConfigResponse, ErrorResponse, HealthResponse
import service

router = APIRouter(tags=['系统'])


@router.get('/health', response_model=HealthResponse, summary='检查服务是否运行',
            description='公开接口，只说明进程能响应，不检查模型余额或调用模型。')
def health():
    return {'ok': True, 'service': 'CourseLens'}


@router.get('/config/status', dependencies=[Depends(auth)], response_model=ConfigResponse,
            summary='查看本地配置状态', description='只返回是否配置密钥，不返回密钥内容。',
            responses={401: {'model': ErrorResponse}})
def config_status():
    cfg = service.settings()
    from config import investigation_mode
    return dict(key_configured=bool(cfg['key']), model=cfg['model'],
                search_enabled=cfg['search'], daily_run_limit=service.daily_limit(),investigation_mode=investigation_mode())
