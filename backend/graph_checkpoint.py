"""STEP 13：LangGraph标准Checkpointer，直接复用SQLAlchemy/MySQL。

检查点保存图状态；pending writes保存本步骤里已经完成的节点输出。
两者都保留，才能正确恢复interrupt。网络请求不在这些短事务里执行。
"""
import copy
from sqlalchemy import select,delete
from langgraph.checkpoint.base import BaseCheckpointSaver,CheckpointTuple,WRITES_IDX_MAP,get_checkpoint_metadata
from database import session_scope
from models import GraphCheckpoint,GraphWrite


def config_for(thread,namespace='',identifier=None):
    values={'thread_id':thread,'checkpoint_ns':namespace}
    if identifier:values['checkpoint_id']=identifier
    return {'configurable':values}


class SQLAlchemySaver(BaseCheckpointSaver):
    """当前图在队列工作线程同步执行，因此实现同步协议；不把Session跨线程传递。"""
    def get_tuple(self,config):
        values=config['configurable'];thread=values['thread_id'];namespace=values.get('checkpoint_ns','')
        with session_scope() as s:
            query=select(GraphCheckpoint).where(GraphCheckpoint.thread_id==thread,GraphCheckpoint.namespace==namespace)
            if values.get('checkpoint_id'):query=query.where(GraphCheckpoint.checkpoint_id==values['checkpoint_id'])
            row=s.scalar(query.order_by(GraphCheckpoint.checkpoint_id.desc()).limit(1))
            if row is None:return None
            checkpoint=self.serde.loads_typed((row.type,bytes(row.value)))
            writes=s.scalars(select(GraphWrite).where(GraphWrite.thread_id==thread,GraphWrite.namespace==namespace,
                GraphWrite.checkpoint_id==row.checkpoint_id).order_by(GraphWrite.task_path,GraphWrite.task_id,GraphWrite.idx))
            return CheckpointTuple(config=config_for(thread,namespace,row.checkpoint_id),checkpoint=checkpoint,
                metadata=copy.deepcopy(row.info),parent_config=config_for(thread,namespace,row.parent_id) if row.parent_id else None,
                pending_writes=[(w.task_id,w.channel,self.serde.loads_typed((w.type,bytes(w.value)))) for w in writes])

    def put(self,config,checkpoint,metadata,new_versions):
        """完整保存channel_values，省去外部blob存储；new_versions由图维护，不手动修改。"""
        values=config['configurable'];thread=values['thread_id'];namespace=values.get('checkpoint_ns','')
        kind,data=self.serde.dumps_typed(checkpoint)
        with session_scope(True) as s:
            s.merge(GraphCheckpoint(thread_id=thread,namespace=namespace,checkpoint_id=checkpoint['id'],
                parent_id=values.get('checkpoint_id'),type=kind,value=data,info=get_checkpoint_metadata(config,metadata)))
        return config_for(thread,namespace,checkpoint['id'])

    def put_writes(self,config,writes,task_id,task_path=''):
        values=config['configurable'];thread=values['thread_id'];namespace=values.get('checkpoint_ns','');identifier=values['checkpoint_id']
        with session_scope(True) as s:
            for index,(channel,value) in enumerate(writes):
                idx=WRITES_IDX_MAP.get(channel,index);key=(thread,namespace,identifier,task_id,idx)
                old=s.get(GraphWrite,key)
                if old is not None and idx>=0:continue
                kind,data=self.serde.dumps_typed(value)
                if old is None:
                    old=GraphWrite(thread_id=thread,namespace=namespace,checkpoint_id=identifier,task_id=task_id,idx=idx)
                    s.add(old)
                old.channel=channel;old.type=kind;old.value=data;old.task_path=task_path

    def list(self,config,*,filter=None,before=None,limit=None):
        """按检查点ID倒序读取历史；过滤后再应用limit，不能把未匹配的记录算作结果。"""
        with session_scope() as s:
            query=select(GraphCheckpoint)
            if config:
                values=config['configurable'];query=query.where(GraphCheckpoint.thread_id==values['thread_id'])
                if 'checkpoint_ns' in values:query=query.where(GraphCheckpoint.namespace==values['checkpoint_ns'])
            if before:query=query.where(GraphCheckpoint.checkpoint_id<before['configurable']['checkpoint_id'])
            rows=[(r.thread_id,r.namespace,r.checkpoint_id,copy.deepcopy(r.info)) for r in s.scalars(query.order_by(GraphCheckpoint.checkpoint_id.desc()))]
        count=0
        for thread,namespace,identifier,metadata in rows:
            if filter and any(metadata.get(k)!=v for k,v in filter.items()):continue
            if limit is not None and count>=limit:break
            yield self.get_tuple(config_for(thread,namespace,identifier));count+=1

    def delete_thread(self,thread_id):
        """框架管理接口；普通HTTP不暴露此删除功能，移出历史仍只做软删除。"""
        with session_scope(True) as s:
            s.execute(delete(GraphWrite).where(GraphWrite.thread_id==thread_id))
            s.execute(delete(GraphCheckpoint).where(GraphCheckpoint.thread_id==thread_id))
