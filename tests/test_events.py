"""STEP 13：SSE鉴权、顺序、游标补读及只读性，不需要运行真实工作线程。"""
import json
from fastapi import FastAPI
from fastapi.testclient import TestClient
from api.archive_routes import router
from dependencies import auth
from event_stream import read_events,frame
import archive


def make_client(authenticated=True):
    app=FastAPI();app.include_router(router)
    if authenticated:app.dependency_overrides[auth]=lambda:None
    return TestClient(app)


def test_sse_auth_replay_and_duplicate_subscription_read_only(make_run):
    rid=make_run();archive.event(rid,'第一条进度','node_started',{'node':'prepare'});archive.event(rid,'第二条进度','node_finished',{'node':'prepare'})
    archive.save(rid,status='completed')
    events,status=read_events(rid)
    assert status=='completed' and [e['id'] for e in events]==sorted(e['id'] for e in events)
    cursor=events[-2]['id']
    with make_client(False) as client:assert client.get('/runs/'+rid+'/events').status_code==401
    with make_client() as client:
        response=client.get('/runs/'+rid+'/events',headers={'Last-Event-ID':str(cursor)})
        assert response.status_code==200 and response.headers['content-type'].startswith('text/event-stream')
        assert 'id: '+str(events[-1]['id']) in response.text
        assert 'id: '+str(cursor)+'\n' not in response.text
        assert 'event: snapshot' in response.text
        assert client.get('/runs/'+rid+'/events',headers={'Last-Event-ID':'wrong'}).status_code==422
        again=client.get('/runs/'+rid+'/events',params={'after':cursor})
        assert again.text==response.text
    assert archive.list_runs()['total']==1  # 订阅两次没有新建任务。
    assert len(archive.steps(rid))==1


def test_sse_frame_does_not_inject_lines():
    value=frame('progress',{'message':'换行\nid: 999\nevent: fake'},7)
    assert value.count('\nid: ')==0
    data=value.split('data: ',1)[1].strip()
    assert json.loads(data)['message'].startswith('换行')


def test_sse_missing_record_returns_404():
    with make_client() as client:assert client.get('/runs/'+'a'*24+'/events').status_code==404


def test_sse_drains_more_than_one_batch_before_terminal_snapshot(make_run):
    from database import session_scope
    rid=make_run()
    with session_scope(True) as s:
        for i in range(105):archive.add_event(s,rid,'进度'+str(i),'node_finished',{'node':'tools'})
    archive.save(rid,status='completed')
    expected,_=read_events(rid,limit=1000)
    with make_client() as client:response=client.get('/runs/'+rid+'/events')
    ids=[int(line[4:]) for line in response.text.splitlines() if line.startswith('id: ')]
    assert ids==[row['id'] for row in expected]
    assert response.text.count('event: snapshot')==1


def test_sse_heartbeat_and_disconnect_leave_task_queued(make_run,monkeypatch):
    import asyncio
    import event_stream
    from types import SimpleNamespace
    rid=make_run();ticks=iter([0,11])
    monkeypatch.setattr(event_stream,'time',SimpleNamespace(monotonic=lambda:next(ticks,11)))
    class Request:
        async def is_disconnected(self):return False
    async def subscribe():
        response=await event_stream.events_endpoint(rid,Request(),after=0,last_event_id='')
        iterator=response.body_iterator
        try:
            while True:
                value=await iterator.__anext__()
                if value.startswith(': ping'):return
        finally:await iterator.aclose()
    asyncio.run(subscribe())
    assert archive.detail(rid)['status']=='queued'
    assert len(archive.steps(rid))==1


def test_control_auth_idempotency_and_exported_supplements(make_run,monkeypatch):
    import threading
    from database import session_scope
    from models import DailyUsage
    from sqlalchemy import select
    monkeypatch.setenv('INVESTIGATION_MODE','langgraph');rid=make_run();archive.save(rid,status='paused')
    with make_client(False) as client:assert client.post('/runs/'+rid+'/control',json={'action':'resume'}).status_code==401
    with make_client() as client:
        client.app.state.worker=type('Worker',(),{'wake':threading.Event()})()
        for _ in range(2):assert client.post('/runs/'+rid+'/control',json={'action':'resume','text':'讲师姓名'}).status_code==200
        export=client.get('/runs/'+rid+'/export').json()
        assert len(export['supplements'])==1 and export['supplements'][0]['text']=='讲师姓名'
        assert client.post('/runs/'+rid+'/control',json={'action':'resume','text':'另一份材料'}).status_code==409
    with session_scope() as s:assert s.scalar(select(DailyUsage.count))==1
