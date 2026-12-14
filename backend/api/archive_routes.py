"""STEP 4–6：调查档案API。固定路径在动态路径前；管理操作不能改材料或模型判断。"""
import secrets
import logging
from typing import Optional, List, Literal
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from dependencies import auth
from schemas import CaptureInput, RunCreated, RunDetail, RunPage, StepResponse, ReviewResponse
from event_stream import events_endpoint
from graph_control import ControlInput
import archive
import service

router=APIRouter(prefix='/runs',tags=['调查档案'],dependencies=[Depends(auth)])
router.add_api_route('/{run_id}/events',events_endpoint,methods=['GET'],summary='只读SSE进度，支持事件ID补读')


class RunPatch(BaseModel):
    model_config=ConfigDict(extra='forbid')
    favorite: Optional[bool]=None
    note: Optional[str]=Field(default=None,max_length=4000)
    category_id: Optional[int]=Field(default=None,gt=0)


class RetryBody(BaseModel):
    stage: str=Field(pattern='^(analysis|search|agent)$')


class ReviewBody(BaseModel):
    verdict: str=Field(pattern='^(marketing_signals|no_clear_signals|insufficient_evidence)$')
    note: str=Field(default='',max_length=4000)


@router.post('',response_model=RunCreated,summary='幂等创建调查')
def create_run(data:CaptureInput,request:Request,
               idempotency_key:str=Header(...,alias='Idempotency-Key',min_length=1,max_length=100)):
    try: payload=service.validate_payload(data.model_dump())
    except (ValueError,TypeError,KeyError): raise HTTPException(422,'材料格式错误或长度超限。') from None
    rid=request.app.state.worker.create(payload,idempotency_key,service.settings()['model'],service.daily_limit())
    logging.getLogger('courselens').info('request_id=%s run_id=%s operation=create',request.state.request_id,rid)
    return {'id':rid}


@router.get('',response_model=RunPage,summary='搜索筛选和分页，只读摘要')
def list_runs(page:int=Query(1,ge=1),page_size:int=Query(20,ge=1,le=100),q:str=Query('',max_length=500),
              category_id:Optional[int]=Query(None,ge=0),status:Optional[str]=None,verdict:Optional[str]=None,
              favorite:Optional[bool]=None,video_url:Optional[str]=Query(None,max_length=1000),
              match_mode:Literal['contains','exact']='contains'):
    # STEP 11：精确搜索由数据库执行，不能只在当前一页里过滤。旧调用默认仍是包含匹配。
    return archive.list_runs(page,page_size,q=q,category_id=category_id,status=status,verdict=verdict,favorite=favorite,video_url=video_url,match_mode=match_mode)


@router.get('/{run_id}',response_model=RunDetail,response_model_exclude_unset=True)
def detail(run_id:str):
    from investigation import recover_failures
    recover_failures()
    return archive.detail(run_id)


@router.patch('/{run_id}',response_model=RunDetail,response_model_exclude_unset=True)
def patch_run(run_id:str,data:RunPatch):
    # exclude_unset区分“未提交”与“显式null”；null分类=清空，null备注=清空字符串。
    values=data.model_dump(exclude_unset=True)
    if values.get('note') is None and 'note' in values: values['note']=''
    if 'favorite' in values and values['favorite'] is None: raise HTTPException(422,'收藏不能为null')
    return archive.patch_run(run_id,values)


@router.delete('/{run_id}')
def delete_run(run_id:str):
    archive.delete_run(run_id)
    return {'ok':True}


@router.get('/{run_id}/steps',response_model=List[StepResponse])
def steps(run_id:str): return archive.steps(run_id)


@router.post('/{run_id}/retry',summary='用户主动重试失败阶段，可能产生新费用')
def retry(run_id:str,data:RetryBody,request:Request):
    rid=archive.retry(run_id,data.stage);request.app.state.worker.wake.set()
    return {'id':rid}


@router.get('/{run_id}/reviews',response_model=List[ReviewResponse])
def reviews(run_id:str): return archive.reviews(run_id)


@router.post('/{run_id}/reviews',response_model=List[ReviewResponse])
def review(run_id:str,data:ReviewBody): return archive.reviews(run_id,data.verdict,data.note)


@router.get('/{run_id}/export')
def export(run_id:str):
    result=archive.detail(run_id)
    result['steps']=archive.steps(run_id,outputs=True);result['reviews']=archive.reviews(run_id)
    result['supplements']=archive.supplements(run_id)
    from agent_store import trace
    result['agent_trace']=trace(run_id,full=True)
    return result


@router.get('/{run_id}/trace',summary='模型和工具尝试及网页快照元数据，不触发外部请求')
def execution_trace(run_id:str):
    from agent_store import trace
    return trace(run_id)


@router.post('/{run_id}/control',summary='暂停、停止或从原检查点继续；继续不新扣每日次数')
def control_run(run_id:str,data:ControlInput,request:Request):
    from graph_control import submit
    identifier=submit(run_id,data)
    request.app.state.worker.wake.set()
    return {'id':identifier}
