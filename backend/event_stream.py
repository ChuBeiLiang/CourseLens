"""STEP 13：只读、可补读的SSE事件流。数据库事件ID就是游标，不在内存维护另一份真相。"""
import asyncio
import json
import time
from sqlalchemy import select
from fastapi import Request,Header,Query,HTTPException
from starlette.responses import StreamingResponse
from database import session_scope
from models import RunEvent,RunEventInfo
import archive

TERMINAL={'completed','partial','failed','needs_configuration','paused','interrupted','cancelled'}


def read_events(run_id,after=0,limit=100):
    """事务在返回前关闭，绝不在yield等待浏览器时持有Session或数据库锁。"""
    with session_scope() as s:
        run=archive.require(s,run_id)
        rows=s.execute(select(RunEvent,RunEventInfo).outerjoin(RunEventInfo,RunEventInfo.event_id==RunEvent.id).where(
            RunEvent.run_id==run_id,RunEvent.id>after).order_by(RunEvent.id).limit(limit))
        return [dict(id=row.id,time=row.time,message=row.message,type=info.kind if info else 'message',data=info.data if info else {}) for row,info in rows],run.status


def frame(event,data,identifier=None):
    """data使用JSON编码，材料中的换行不会伪造额外SSE事件。"""
    return (('id: '+str(identifier)+'\n') if identifier is not None else '')+'event: '+event+'\ndata: '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n\n'


async def events_endpoint(run_id:str,request:Request,after:int=Query(0,ge=0),last_event_id:str=Header('',alias='Last-Event-ID')):
    if last_event_id:
        if not last_event_id.isdecimal() or len(last_event_id)>18:raise HTTPException(422,'事件游标不合法')
        after=max(after,int(last_event_id))
    await asyncio.to_thread(archive.detail,run_id)  # 在发送响应头之前明确返回404。
    async def generate():
        cursor=after;ping=time.monotonic()
        while not await request.is_disconnected():
            rows,status=await asyncio.to_thread(read_events,run_id,cursor)
            for event in rows:
                cursor=event['id'];yield frame('progress',event,cursor)
            if len(rows)==100:continue  # 先补完积压事件，再判断任务是否结束。
            if status in TERMINAL:
                yield frame('snapshot',{'status':status,'last_event_id':cursor});return
            if time.monotonic()-ping>=10:
                yield ': ping\n\n';ping=time.monotonic()
            await asyncio.sleep(.3)
    return StreamingResponse(generate(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
