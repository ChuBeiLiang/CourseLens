"""STEP 3–6：ORM表。JSON每次整体重新赋值，避免深层修改未被SQLAlchemy追踪。"""
from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, JSON, UniqueConstraint, Index, Text, LargeBinary
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.mysql import LONGTEXT, LONGBLOB
from database import Base


class Category(Base):
    """一条分类对应多条调查；整数主键用于稳定关联，改名不会改变调查的category_id。"""
    __tablename__ = 'categories'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    created = Column(String(40), nullable=False)
    runs = relationship('Run', back_populates='category', passive_deletes=True)


class Run(Base):
    """一条用户调查，不等于一个视频。JSON保留完整快照，摘要列供列表查询避免读大段字幕。"""
    __tablename__ = 'runs'
    id = Column(String(24), primary_key=True)
    created = Column(String(40), nullable=False, index=True)
    updated = Column(String(40), nullable=False)
    status = Column(String(32), nullable=False, index=True)
    payload = Column(JSON, nullable=False)  # 不可变材料快照，仅创建/迁移时写入。
    result = Column(JSON, nullable=False)
    versions = Column(JSON, nullable=False)
    title = Column(String(500), nullable=False)
    uploader = Column(String(300), nullable=False, default='')
    video_url = Column(String(1000), nullable=False)
    verdict = Column(String(40), nullable=True, index=True)
    favorite = Column(Boolean, nullable=False, default=False)
    note = Column(String(4000), nullable=False, default='')
    category_id = Column(Integer, ForeignKey('categories.id', ondelete='RESTRICT'), nullable=True, index=True)
    category = relationship('Category', back_populates='runs')
    deleted = Column(Boolean, nullable=False, default=False)
    idempotency_key = Column(String(100), nullable=True, unique=True)
    material_hash = Column(String(64), nullable=False)
    queue_ms = Column(Integer, nullable=True)


class RunEvent(Base):
    """只追加的过程日志；外键指向调查，不靠JSON数组反复整体改写所有事件。"""
    __tablename__ = 'run_events'
    id = Column(Integer, primary_key=True)
    run_id = Column(String(24), ForeignKey('runs.id'), nullable=False, index=True)
    time = Column(String(40), nullable=False)
    message = Column(String(2000), nullable=False)


class DailyUsage(Base):
    """北京时间日期是主键；计数的是成功创建的新调查，重发不增加，删除不减少。"""
    __tablename__ = 'daily_usage'
    day = Column(String(10), primary_key=True)
    count = Column(Integer, nullable=False, default=0)


class RunStep(Base):
    """阶段的一次尝试。联合唯一约束保证同一调查同阶段的attempt编号不重复。"""
    __tablename__ = 'run_steps'
    id = Column(Integer, primary_key=True)
    run_id = Column(String(24), ForeignKey('runs.id'), nullable=False, index=True)
    name = Column(String(20), nullable=False)
    attempt = Column(Integer, nullable=False)
    status = Column(String(24), nullable=False)
    started = Column(String(40))
    ended = Column(String(40))
    duration_ms = Column(Integer)
    timings = Column(JSON, nullable=True)  # provider_ms为外部调用，validation_ms为本地校验；未执行为null。
    usage = Column(JSON, nullable=True)  # 缺失是未知，不是0。
    error_id = Column(String(32))
    error_type = Column(String(100))
    output = Column(JSON, nullable=True)
    versions = Column(JSON, nullable=True)
    __table_args__ = (UniqueConstraint('run_id', 'name', 'attempt', name='uq_step_attempt'),)


class Review(Base):
    """本地单用户的人工意见单独追加，保留判断及时间记录，不覆盖模型原始结论。"""
    __tablename__ = 'reviews'
    id = Column(Integer, primary_key=True)
    run_id = Column(String(24), ForeignKey('runs.id'), nullable=False, index=True)
    verdict = Column(String(40), nullable=False)
    note = Column(String(4000), nullable=False)
    created = Column(String(40), nullable=False)


class AgentCall(Base):
    """STEP 10：一次模型请求或一次工具尝试；与run_steps的整阶段尝试分开。"""
    __tablename__='agent_calls'
    id=Column(String(24),primary_key=True)
    run_id=Column(String(24),ForeignKey('runs.id'),nullable=False,index=True)
    step_id=Column(Integer,ForeignKey('run_steps.id'),nullable=False,index=True)
    kind=Column(String(12),nullable=False)  # model / tool，避免把本地工具算成模型token。
    name=Column(String(50),nullable=False)
    model_name=Column(String(100))  # 外部搜索也记录实际配置的计费模型，跨重试换模型仍可分开计价。
    call_id=Column(String(200))
    attempt=Column(Integer,nullable=False,default=1)
    status=Column(String(32),nullable=False)
    started=Column(String(40),nullable=False)
    ended=Column(String(40))
    duration_ms=Column(Integer)
    request=Column(JSON,nullable=False)
    output=Column(JSON)
    usage=Column(JSON)
    error_code=Column(String(100))


class SourceDocument(Base):
    """STEP 10：读取候选网页得到的本地正文快照，不把搜索摘要冒充已读正文。"""
    __tablename__='source_documents'
    id=Column(String(24),primary_key=True)
    run_id=Column(String(24),ForeignKey('runs.id'),nullable=False,index=True)
    candidate_id=Column(String(40),nullable=False)
    requested_url=Column(Text,nullable=False)
    final_url=Column(Text,nullable=False)
    title=Column(String(500),nullable=False,default='')
    fetched_at=Column(String(40),nullable=False)
    text=Column(Text().with_variant(LONGTEXT(),'mysql'),nullable=False)
    content_hash=Column(String(64),nullable=False)
    truncated=Column(Boolean,nullable=False,default=False)
    extraction_version=Column(String(40),nullable=False)


# STEP 13：仅新增表，不ALTER已有业务表。检查点、执行日志和人工补充各有独立职责。
class RunEventInfo(Base):
    """给旧RunEvent补充事件类型和结构化进度，和事件本身在同一事务提交。"""
    __tablename__='run_event_info'
    event_id=Column(Integer,ForeignKey('run_events.id'),primary_key=True)
    kind=Column(String(50),nullable=False)
    data=Column(JSON,nullable=False,default=dict)


class GraphControl(Base):
    """HTTP只写控制指令；仍由唯一工作线程调用图，不在HTTP线程执行模型。"""
    __tablename__='graph_controls'
    run_id=Column(String(24),ForeignKey('runs.id'),primary_key=True)
    action=Column(String(20),nullable=True)
    resume=Column(JSON,nullable=True)
    revision=Column(Integer,nullable=False,default=0)
    updated=Column(String(40),nullable=False)


class RunSupplement(Base):
    """只追加的补充材料版本；不修改Run.payload，因此旧快照与E编号仍可追踪。"""
    __tablename__='run_supplements'
    id=Column(Integer,primary_key=True)
    run_id=Column(String(24),ForeignKey('runs.id'),nullable=False,index=True)
    text=Column(Text().with_variant(LONGTEXT(),'mysql'),nullable=False)
    source=Column(String(300),nullable=False,default='用户补充')
    created=Column(String(40),nullable=False)


class AgentCallState(Base):
    """工具结果与可恢复状态原子落库，避免工具成功后、图检查点前崩溃导致重复请求。"""
    __tablename__='agent_call_states'
    call_id=Column(String(24),ForeignKey('agent_calls.id'),primary_key=True)
    state=Column(JSON,nullable=False)


class GraphCheckpoint(Base):
    """LangGraph标准checkpointer的SQLAlchemy存储；MySQL和隔离SQLite共用同一协议。"""
    __tablename__='graph_checkpoints'
    thread_id=Column(String(100),primary_key=True)
    namespace=Column(String(128),primary_key=True,default='')
    checkpoint_id=Column(String(64),primary_key=True)
    parent_id=Column(String(64))
    type=Column(String(50),nullable=False)
    value=Column(LargeBinary().with_variant(LONGBLOB(),'mysql'),nullable=False)
    info=Column(JSON,nullable=False)


class GraphWrite(Base):
    """保存节点已完成但尚未合并到下一检查点的pending writes，这是恢复契约的一部分。"""
    __tablename__='graph_writes'
    thread_id=Column(String(100),primary_key=True)
    namespace=Column(String(128),primary_key=True,default='')
    checkpoint_id=Column(String(64),primary_key=True)
    task_id=Column(String(64),primary_key=True)
    idx=Column(Integer,primary_key=True)
    channel=Column(String(100),nullable=False)
    type=Column(String(50),nullable=False)
    value=Column(LargeBinary().with_variant(LONGBLOB(),'mysql'),nullable=False)
    task_path=Column(String(500),nullable=False,default='')
