"""STEP 13：暂停/停止/继续的持久指令。HTTP只入库，模型仍由唯一工作线程执行。"""
import copy
from pydantic import BaseModel,ConfigDict,Field
from typing import Literal
from fastapi import HTTPException
from sqlalchemy import select,func
from database import session_scope
from models import Run,GraphControl,RunSupplement
import archive
from config import queue_capacity


class ControlInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    action:Literal['pause','stop','resume']
    text:str=Field(default='',max_length=12000)
    source:str=Field(default='用户补充',max_length=300)
    allow_uncertain_retry:bool=False


class RequestInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    question:str=Field(min_length=2,max_length=500)


def get_control(run_id):
    with session_scope() as s:
        row=s.get(GraphControl,run_id)
        return dict(action=row.action,resume=copy.deepcopy(row.resume),revision=row.revision) if row else dict(action=None,resume=None,revision=0)


def submit(run_id,data):
    """补充材料独立追加，继续不重新扣每日次数。同一份resume重发不重复追加材料。"""
    with archive.CAPACITY_LOCK,session_scope(True) as s:
        run=archive.require(s,run_id,True)
        if run.versions.get('mode')!='langgraph':raise HTTPException(409,'此旧版调查没有图检查点；请按原方式查看或新建调查。')
        control=s.get(GraphControl,run_id)
        if control is None:
            control=GraphControl(run_id=run_id,updated=archive.now());s.add(control);s.flush()
        if data.action=='resume':
            request=dict(text=data.text.strip(),source=data.source.strip() or '用户补充',allow_uncertain_retry=data.allow_uncertain_retry)
            if run.status=='queued' and control.resume:
                if all(control.resume.get(k)==v for k,v in request.items()):return run_id
                raise HTTPException(409,'已有一份继续请求排队，请等待执行后再补充。')
            if run.status not in ('paused','interrupted'):raise HTTPException(409,'只有已暂停或中断的调查可以从保存位置继续。')
            if s.scalar(select(func.count()).select_from(Run).where(Run.status.in_(['queued','running'])))>=queue_capacity():
                raise HTTPException(503,'执行队列已满，请稍后继续。')
            if request['text']:
                supplement=RunSupplement(run_id=run_id,text=request['text'],source=request['source'],created=archive.now())
                s.add(supplement);s.flush();request['supplement_id']=supplement.id
            control.resume=request;control.action=None;control.revision+=1;run.status='queued'
            archive.add_event(s,run_id,'已保存补充或继续指令，等待原队列执行。','resume_queued',{'has_supplement':bool(request['text'])})
        else:
            if run.status not in ('queued','running','paused','interrupted'):raise HTTPException(409,'调查已结束，不能再暂停或停止。')
            if data.action=='pause' and run.status not in ('queued','running'):raise HTTPException(409,'调查已经暂停或中断。')
            control.action=data.action
            if data.action=='stop' and run.status in ('paused','interrupted'):run.status='queued';control.resume={'stop':True}
            archive.add_event(s,run_id,'已请求'+('暂停' if data.action=='pause' else '停止')+'，将在当前调用结束后的安全位置处理。','control_requested',{'action':data.action})
        control.updated=archive.now();run.updated=archive.now()
    return run_id
