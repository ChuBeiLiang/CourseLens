"""STEP 13：验证真正的LangGraph、持久检查点、恢复与计费边界，不使用真实模型。"""
import json
import pytest
from sqlalchemy import select,func
from fastapi import HTTPException
import archive
import graph_runner
from graph_control import submit,ControlInput
from agent_validation import empty_report
from database import session_scope
from models import AgentCall,DailyUsage,RunSupplement


def final_message():
    return {'role':'assistant','content':empty_report('测试材料有限，保留缺口。').model_dump_json()},dict(prompt_tokens=10,completion_tokens=5)


def tool_message(name,arguments,identifier='tool-1'):
    return {'role':'assistant','content':'','tool_calls':[{'id':identifier,'type':'function','function':{'name':name,'arguments':json.dumps(arguments)}}]},dict(prompt_tokens=10,completion_tokens=5)


@pytest.fixture
def graph_run(monkeypatch,make_run):
    monkeypatch.setenv('INVESTIGATION_MODE','langgraph')
    return make_run


def test_graph_completes_and_keeps_checkpoint(graph_run,monkeypatch):
    rid=graph_run();calls=[]
    def model(*args,**kwargs):calls.append(1);return final_message()
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    run=archive.detail(rid)
    assert run['status']=='completed',run['result'].get('workflow')
    assert len(calls)==1 and run['result']['workflow']['engine']=='langgraph'
    from graph_checkpoint import SQLAlchemySaver,config_for
    saved=SQLAlchemySaver().get_tuple(config_for(rid+':'+str(archive.steps(rid)[0]['id'])))
    assert saved and saved.checkpoint['channel_values']['status']=='completed'


def test_tool_branch_and_persistent_budget(graph_run,monkeypatch):
    rid=graph_run(description='加群领取资料');calls=[]
    def model(*args,**kwargs):
        calls.append(1)
        return tool_message('search_materials',{'terms':['加群']}) if len(calls)==1 else final_message()
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    run=archive.detail(rid)
    assert run['status']=='completed',run['result'].get('workflow')
    assert run['result']['agent_budget']['tool_attempts']==2
    assert run['result']['usage']['agent']['requests']==2


def test_request_input_resume_keeps_payload_and_quota(graph_run,monkeypatch):
    rid=graph_run();before=archive.detail(rid)['payload'];calls=[]
    def model(*args,**kwargs):
        calls.append(1)
        return tool_message('request_input',{'question':'请补充讲师的完整姓名'}) if len(calls)==1 else final_message()
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='paused',archive.detail(rid)['result'].get('workflow')
    with session_scope() as s:quota=s.scalar(select(DailyUsage.count))
    data=ControlInput(action='resume',text='讲师姓名为张三',source='课程介绍')
    submit(rid,data);submit(rid,data)  # 网络重发不能生成两个补充版本。
    graph_runner.execute_run(rid)
    run=archive.detail(rid)
    assert run['status']=='completed',run['result'].get('workflow')
    assert run['payload']==before
    assert any(e['id'].startswith('U') for e in run['result']['evidence'])
    with session_scope() as s:
        assert s.scalar(select(DailyUsage.count))==quota
        assert s.scalar(select(func.count()).select_from(RunSupplement))==1


def test_manual_pause_and_stop_without_model_call(graph_run):
    rid=graph_run();submit(rid,ControlInput(action='pause'));graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='paused'
    submit(rid,ControlInput(action='stop'));graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='cancelled'
    with session_scope() as s:assert s.scalar(select(func.count()).select_from(AgentCall).where(AgentCall.kind=='model'))==0


def test_uncertain_model_requires_new_explicit_approval(graph_run,monkeypatch):
    rid=graph_run();calls=[]
    def model(*args,**kwargs):
        calls.append(1)
        if len(calls)==1:raise RuntimeError('fixture provider failure')
        return final_message()
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='interrupted'
    submit(rid,ControlInput(action='resume'));graph_runner.execute_run(rid)
    assert len(calls)==1 and archive.detail(rid)['status']=='interrupted'
    submit(rid,ControlInput(action='resume',allow_uncertain_retry=True));graph_runner.execute_run(rid)
    assert len(calls)==2 and archive.detail(rid)['status']=='completed',archive.detail(rid)['result'].get('workflow')
    assert archive.detail(rid)['result']['usage']['agent']['total_tokens'] is None


def test_successful_model_replayed_without_paid_request(graph_run,monkeypatch):
    rid=graph_run();calls=[];crashed=[];original=graph_runner.InvestigationGraph.publish
    def model(*args,**kwargs):calls.append(1);return final_message()
    def crash(self,state,status):
        if state.get('model_round')==1 and state.get('node')=='decide' and not crashed:
            crashed.append(1);raise RuntimeError('crash after response before node checkpoint')
        return original(self,state,status)
    monkeypatch.setattr('agent_provider.chat_sync',model);monkeypatch.setattr(graph_runner.InvestigationGraph,'publish',crash)
    graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='interrupted'
    submit(rid,ControlInput(action='resume'));graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='completed',archive.detail(rid)['result'].get('workflow')
    assert len(calls)==1


def test_graph_cannot_restart_whole_stage(graph_run):
    rid=graph_run()
    with pytest.raises(HTTPException) as error:archive.retry(rid,'agent')
    assert error.value.status_code==409


def test_stop_interrupted_does_not_retry_uncertain_model(graph_run,monkeypatch):
    rid=graph_run();calls=[]
    def model(*args,**kwargs):
        calls.append(1);raise RuntimeError('lost response')
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    submit(rid,ControlInput(action='stop'));graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='cancelled'
    assert len(calls)==1


def test_interrupted_resume_supplies_material_to_next_model(graph_run,monkeypatch):
    rid=graph_run();messages=[]
    def model(settings,history,*args):
        messages.append(json.dumps(history,ensure_ascii=False))
        if len(messages)==1:raise RuntimeError('lost response')
        return final_message()
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    submit(rid,ControlInput(action='resume',text='讲师姓名为李四',allow_uncertain_retry=True))
    graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='completed'
    assert '讲师姓名为李四' in messages[-1]
    assert any(e['text']=='讲师姓名为李四' for e in archive.detail(rid)['result']['evidence'])


def test_duplicate_ids_in_one_model_response_are_rejected(graph_run,monkeypatch):
    rid=graph_run();message,usage=tool_message('search_materials',{'terms':['教学']})
    message['tool_calls']*=2
    monkeypatch.setattr('agent_provider.chat_sync',lambda *args:(message,usage))
    graph_runner.execute_run(rid)
    assert archive.detail(rid)['result']['agent_budget']['stop_reason']=='duplicate_tool_call_id'


def test_final_only_model_cannot_pause_or_execute_tools(graph_run,monkeypatch):
    monkeypatch.setenv('AGENT_MAX_MODEL_CALLS','1');rid=graph_run()
    monkeypatch.setattr('agent_provider.chat_sync',lambda *args:tool_message('request_input',{'question':'请补充姓名'}))
    graph_runner.execute_run(rid)
    run=archive.detail(rid)
    assert run['status']=='partial'
    assert run['result']['agent_budget']['stop_reason']=='model_requested_tools_after_budget'


def test_completed_search_replays_after_node_crash(graph_run,monkeypatch):
    rid=graph_run();models=[];searches=[];crashed=[];publish=graph_runner.InvestigationGraph.publish
    def model(*args):
        models.append(1)
        return tool_message('search_sources',{'query':'讲师简介','purpose':'identity'}) if len(models)==1 else final_message()
    def search(*args):searches.append(1);return {'sources':[],'usage':dict(input_tokens=3,output_tokens=2)}
    def crash(self,state,status):
        if state.get('node')=='tools' and not crashed:crashed.append(1);raise RuntimeError('lost node commit')
        return publish(self,state,status)
    monkeypatch.setattr('agent_provider.chat_sync',model);monkeypatch.setattr('agent_provider.search_sources_sync',search)
    monkeypatch.setattr(graph_runner.InvestigationGraph,'publish',crash)
    graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='interrupted'
    submit(rid,ControlInput(action='resume'));graph_runner.execute_run(rid)
    run=archive.detail(rid)
    assert run['status']=='completed',run['result'].get('workflow')
    assert len(searches)==1 and len(models)==2
    assert run['result']['agent_budget']['searches']==1
    assert run['result']['usage']['agent']['requests']==3


def test_process_dies_during_search_preserves_budget(graph_run,monkeypatch):
    rid=graph_run();searches=[];models=[]
    def model(*args):
        models.append(1)
        return tool_message('search_sources',{'query':'讲师简介','purpose':'identity'}) if len(models)==1 else final_message()
    def search(*args):searches.append(1);raise SystemExit('simulate process termination')
    monkeypatch.setattr('agent_provider.chat_sync',model);monkeypatch.setattr('agent_provider.search_sources_sync',search)
    with pytest.raises(SystemExit):graph_runner.execute_run(rid)
    archive.recover()
    submit(rid,ControlInput(action='resume'));graph_runner.execute_run(rid)
    run=archive.detail(rid)
    assert run['status']=='interrupted' and len(searches)==1
    assert run['result']['agent_budget']['searches']==1
    assert run['result']['usage']['agent']['requests']==2
    assert run['result']['usage']['agent']['total_tokens'] is None
    submit(rid,ControlInput(action='resume',allow_uncertain_retry=True));graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='completed'
    assert len(searches)==1  # 原搜索预算已花完，即便允许重试也不能突破预算。


def test_approval_is_consumed_and_original_model_budget_is_kept(graph_run,monkeypatch):
    monkeypatch.setenv('AGENT_MAX_MODEL_CALLS','2');rid=graph_run();calls=[]
    def model(*args):calls.append(1);raise RuntimeError('lost response')
    monkeypatch.setattr('agent_provider.chat_sync',model)
    graph_runner.execute_run(rid)
    submit(rid,ControlInput(action='resume',allow_uncertain_retry=True));graph_runner.execute_run(rid)
    assert len(calls)==2
    submit(rid,ControlInput(action='resume'));graph_runner.execute_run(rid)
    assert len(calls)==2 and archive.detail(rid)['status']=='interrupted'
    monkeypatch.setenv('AGENT_MAX_MODEL_CALLS','8')
    submit(rid,ControlInput(action='resume',allow_uncertain_retry=True));graph_runner.execute_run(rid)
    assert len(calls)==2 and archive.detail(rid)['status']=='partial'
    assert archive.detail(rid)['result']['agent_budget']['limits']['model_calls']==2


def test_failure_compensation_keeps_graph_resumable(graph_run,monkeypatch):
    rid=graph_run();monkeypatch.setattr('agent_provider.chat_sync',lambda *args:final_message())
    archive.compensate(dict(run_id=rid,stage='agent',error_id='fixture',error_type='OperationalError'))
    assert archive.detail(rid)['status']=='interrupted'
    submit(rid,ControlInput(action='resume'));graph_runner.execute_run(rid)
    assert archive.detail(rid)['status']=='completed'
