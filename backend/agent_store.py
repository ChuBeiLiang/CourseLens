"""STEP 10：Agent追踪持久化。所有方法使用短事务，网络期间不持有Session。"""
import copy
import secrets
from sqlalchemy import select
from database import session_scope
from models import AgentCall, SourceDocument, AgentCallState
from archive import now, require, add_event


def begin_call(run_id, step_id, kind, name, request, call_id=None, attempt=1, model_name=None, state=None):
    """先落running再做外部调用，宕机后可知道此调用结果不确定；不保存密钥/整段消息历史。"""
    with session_scope(True) as s:
        row = AgentCall(id=secrets.token_hex(12), run_id=run_id, step_id=step_id, kind=kind, name=name,
                        call_id=call_id, attempt=attempt, model_name=name if kind=='model' else model_name,
                        request=copy.deepcopy(request), status='running', started=now())
        s.add(row)
        s.flush()
        if state is not None:s.add(AgentCallState(call_id=row.id,state=copy.deepcopy(state)))
        add_event(s,run_id,('模型正在分析材料' if kind=='model' else '正在执行调查工具：'+name),
                  'call_started',dict(call_id=row.id,kind=kind,name=name,status='running'))
        return row.id


def end_call(identifier, status, elapsed, output=None, usage=None, error=None, state=None):
    """保存工具结果或模型原始回答；usage缺失为None，不能因为是本地工具就伪造供应商用量。"""
    with session_scope(True) as s:
        row=s.get(AgentCall,identifier)
        row.status=status;row.ended=now();row.duration_ms=elapsed
        row.output=copy.deepcopy(output);row.usage=copy.deepcopy(usage) if usage else None
        if error:row.error_code=error
        if state is not None:
            # 工具输出和“输出之后的工具状态”原子提交；图节点重放时可以恢复而不重新联网。
            s.merge(AgentCallState(call_id=identifier,state=copy.deepcopy(state)))
        add_event(s,row.run_id,('模型分析' if row.kind=='model' else '工具 '+row.name)+'：'+status,
                  'call_finished',dict(call_id=row.id,kind=row.kind,name=row.name,status=status,duration_ms=elapsed,error_code=error))


def save_call_state(identifier,state):
    """外部请求前提交已扣除的预算；进程中断也不能把搜索/网页次数退回。"""
    with session_scope(True) as s:
        s.merge(AgentCallState(call_id=identifier,state=copy.deepcopy(state)))


def save_document(run_id, candidate, fetched):
    """完整提取正文在本地保存，模型只看到工具截取的片段。正文是有大小上限的页面快照。"""
    with session_scope(True) as s:
        row=SourceDocument(id=secrets.token_hex(12),run_id=run_id,candidate_id=candidate['id'],
            requested_url=candidate['url'],title=candidate.get('title',''),**fetched)
        s.add(row);s.flush()
        return {column.name:copy.deepcopy(getattr(row,column.name)) for column in SourceDocument.__table__.columns}


def trace(run_id, full=False):
    """详情读元数据，完整导出才带正文和原始调用输出；每条都关联原调查及阶段尝试。"""
    with session_scope() as s:
        require(s,run_id)
        calls=[]
        for row in s.scalars(select(AgentCall).where(AgentCall.run_id==run_id).order_by(AgentCall.started,AgentCall.id)):
            fields=('id','step_id','kind','name','model_name','call_id','attempt','status','started','ended','duration_ms','usage','error_code','request')
            value={name:getattr(row,name) for name in fields}
            # STEP 11：普通界面只取工具结果概况，不下载原始模型消息或整页正文。
            # 输出仍完整存库；full导出维持原格式，便于排查和评测。
            output=row.output if isinstance(row.output,dict) else {}
            value['result_summary']=dict(summary=output.get('summary','') if row.kind=='tool' else '',
                evidence_count=len(output.get('evidence') or []),candidate_count=len(output.get('candidates') or []),
                truncated=bool(output.get('truncated')))
            if full:value['output']=row.output
            calls.append(value)
        documents=[]
        for row in s.scalars(select(SourceDocument).where(SourceDocument.run_id==run_id).order_by(SourceDocument.fetched_at)):
            value={column.name:getattr(row,column.name) for column in SourceDocument.__table__.columns}
            if not full:value.pop('text',None)
            documents.append(value)
        return dict(calls=calls,documents=documents)
