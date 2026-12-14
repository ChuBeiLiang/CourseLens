"""FastAPI应用入口，组装路由、中间件和持久工作线程生命周期。"""
import asyncio
import logging
import sqlite3
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from api.system import router as system_router
from api.archive_routes import router as runs_router
from api.categories import router as categories_router
from http_limits import BodyLimitMiddleware
from task_worker import DurableWorker
from sqlalchemy.exc import SQLAlchemyError
import time
import secrets
LOGGER=logging.getLogger('courselens')
LOGGER.setLevel(logging.INFO)
if not LOGGER.handlers:
    handler=logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(levelname)s %(message)s'))
    LOGGER.addHandler(handler)
LOGGER.propagate=False
import service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """yield前初始化，yield后停止接单并等待工作线程；模型请求不能被强制取消。"""
    await asyncio.to_thread(service.write_token)
    app.state.worker = await asyncio.to_thread(DurableWorker)
    try:
        yield
    finally:
        await asyncio.to_thread(app.state.worker.close)


def create_app():
    """创建应用不访问数据库，实际资源初始化在lifespan，方便隔离检查。"""
    app = FastAPI(title='CourseLens local API', version='0.3.0', lifespan=lifespan,
                  description='本地单用户调查服务。先在Authorize填本地口令。提交调查可能产生模型费用；查询不会。')
    app.add_middleware(BodyLimitMiddleware)
    app.add_middleware(CORSMiddleware, allow_origin_regex=r'chrome-extension://[a-p]{32}',
                       allow_methods=['GET', 'POST','PATCH','DELETE'], allow_headers=['Content-Type', 'X-CourseLens-Token','Idempotency-Key','X-Request-ID','Last-Event-ID'])

    @app.middleware('http')
    async def request_log(request: Request, call_next):
        request_id=secrets.token_hex(12);request.state.request_id=request_id;began=time.monotonic()
        response=await call_next(request)
        response.headers['X-Request-ID']=request_id
        LOGGER.info('request_id=%s method=%s status=%s http_ms=%s',request_id,request.method,response.status_code,int((time.monotonic()-began)*1000))
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse({'detail': '材料格式错误或长度超限，请检查字段类型、字幕时间和输入。'}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return JSONResponse({'detail': str(exc.detail)}, status_code=exc.status_code, headers=exc.headers)


    @app.exception_handler(sqlite3.Error)
    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, exc: sqlite3.Error):
        LOGGER.error('request_id=%s error_id=%s error_type=%s',getattr(request.state,'request_id','unknown'),secrets.token_hex(8),type(exc).__name__)
        return JSONResponse({'detail': '本地数据库暂不可用，请稍后恢复查询，不要重复提交调查。'}, status_code=503)

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        LOGGER.error('request_id=%s error_id=%s error_type=%s',getattr(request.state,'request_id','unknown'),secrets.token_hex(8),type(exc).__name__)
        return JSONResponse({'detail': '服务处理失败，请查看本地日志并恢复查询。'}, status_code=500)

    app.include_router(system_router)
    app.include_router(runs_router)
    app.include_router(categories_router)
    return app


app = create_app()
