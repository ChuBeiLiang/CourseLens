"""真实持久队列→调查图→暂停/恢复；模型及数据库均为隔离fixture。"""
import json
import threading
import archive
from agent_validation import empty_report
from graph_control import submit,ControlInput
from task_worker import DurableWorker


def test_worker_resumes_same_graph_without_creating_another_run(payload,monkeypatch):
    monkeypatch.setenv('INVESTIGATION_MODE','langgraph')
    paused=threading.Event();done=threading.Event();calls=[];original=archive.event
    def event(rid,message,kind='message',data=None):
        original(rid,message,kind,data)
        if kind=='run_status' and data['status']=='paused':paused.set()
        if kind=='run_status' and data['status']=='completed':done.set()
    def model(*args):
        calls.append(1)
        if len(calls)==1:
            return {'role':'assistant','content':'','tool_calls':[{'id':'ask-1','type':'function','function':{'name':'request_input','arguments':json.dumps({'question':'请提供讲师姓名'})}}]},None
        return {'role':'assistant','content':empty_report('材料有限').model_dump_json()},None
    monkeypatch.setattr('agent_provider.chat_sync',model);monkeypatch.setattr(archive,'event',event)
    worker=DurableWorker()
    try:
        rid=worker.create(payload,'worker-fixture','fixture-model',100)
        assert paused.wait(10),'worker did not pause'
        assert archive.detail(rid)['status']=='paused'
        submit(rid,ControlInput(action='resume',text='姓名为张三'));worker.wake.set()
        assert done.wait(10),'worker did not complete'
        assert archive.detail(rid)['status']=='completed' and len(calls)==2
        assert archive.detail(rid)['payload']==payload
        assert archive.list_runs()['total']==1 and len(archive.steps(rid))==1
    finally:worker.close()
