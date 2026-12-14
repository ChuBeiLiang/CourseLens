"""STEP 3–6：调查档案业务。每个函数短事务，不把Session传到模型网络调用里。"""
import copy
import hashlib
import json
import secrets
import threading
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from database import session_scope, engine, initialize_schema
from models import Run, RunEvent, RunStep, Category, Review, DailyUsage
from config import queue_capacity

PROMPT_VERSION = 'marketing-direct-v3'
# STEP 9旧值：VALIDATION_VERSION = 'quote-coverage-v2'
from core import VALIDATION_VERSION
REPORT_VERSION = '2'
# 单实例允许多个HTTP线程；入队与重试共用锁，防止两个线程同时看到“还剩一个位置”。
# 每日额度仍由数据库事务/行锁保护；此锁只补足单实例队列容量的并发检查。
CAPACITY_LOCK = threading.RLock()


def now():
    return datetime.now(timezone.utc).isoformat()


def hash_payload(payload):
    # request_id不是内容相等的充分依据；摘要比较完整规范化快照，幂等键另管用户操作。
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def require(session, run_id, lock=False):
    query = select(Run).where(Run.id == run_id, Run.deleted == False)
    row = session.execute(query.with_for_update() if lock else query).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, '调查记录不存在')
    return row


def add_event(session, rid, message, kind='message', data=None):
    """STEP 13：文字与结构化事件同一事务入库，提交后SSE才能读到，不先推送后补日志。"""
    from models import RunEventInfo
    row=RunEvent(run_id=rid,time=now(),message=message[:2000])
    session.add(row);session.flush()
    session.add(RunEventInfo(event_id=row.id,kind=kind,data=copy.deepcopy(data or {})))


def detail(run_id):
    with session_scope() as s:
        row = require(s, run_id)
        events = s.execute(select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.id)).scalars()
        return dict(id=row.id, created=row.created, updated=row.updated, status=row.status, payload=row.payload, result=row.result,
                    versions=row.versions, favorite=row.favorite, note=row.note, category_id=row.category_id,
                    queue_ms=row.queue_ms, events=[dict(id=e.id,time=e.time, message=e.message) for e in events])


def event(run_id, message, kind='message', data=None):
    with session_scope(True) as s:
        require(s, run_id)
        add_event(s, run_id, message, kind, data)


def save(run_id, **values):
    """后台专用更新；HTTP PATCH不能调用此入口，防止用户改模型原始结论/快照。"""
    with session_scope(True) as s:
        row = require(s, run_id, True)
        for key, value in values.items():
            if key not in ('status', 'result', 'queue_ms'):
                raise ValueError(key)
            setattr(row, key, copy.deepcopy(value))
        if 'result' in values:
            row.verdict = values['result'].get('assessment', {}).get('verdict')
        row.updated = now()


def create(payload, key, model, limit):
    # 哈希键保留大小写语义，避免MySQL默认排序规则改变幂等键含义。
    key = hashlib.sha256(key.encode('utf-8')).hexdigest()
    try:
        with CAPACITY_LOCK:
            return _create(payload,key,model,limit)
    except IntegrityError:
        # 极端并发仍由唯一约束兜底；原事务已回滚，不会多扣额度。
        with session_scope() as s:
            old=s.scalar(select(Run).where(Run.idempotency_key==key))
            if old:
                if old.material_hash!=hash_payload(payload):raise HTTPException(409,'同键不同材料。')
                return old.id,False
        raise


def _create(payload, key, model, limit):
    """幂等检查、当日行锁、额度和插入在同一事务。返回(id, 是否新建)。"""
    digest = hash_payload(payload)
    day = datetime.now(timezone(timedelta(hours=8))).date().isoformat()
    with session_scope(True) as s:
        # 首次创建每日计数行的并发竞争，由数据库upsert解决，不先查后插。
        table = DailyUsage.__table__
        if engine.dialect.name == 'mysql':
            from sqlalchemy.dialects.mysql import insert
            stmt = insert(table).values(day=day, count=0)
            s.execute(stmt.on_duplicate_key_update(day=stmt.inserted.day))
        else:
            from sqlalchemy.dialects.sqlite import insert
            s.execute(insert(table).values(day=day, count=0).on_conflict_do_nothing(index_elements=['day']))
        usage = s.execute(select(DailyUsage).where(DailyUsage.day == day).with_for_update()).scalar_one()
        previous = s.execute(select(Run).where(Run.idempotency_key == key)).scalar_one_or_none()
        if previous:
            if previous.material_hash != digest:
                raise HTTPException(409, '同一幂等键对应不同材料，请为新的调查生成新键。')
            return previous.id, False  # 重复提交不增加额度，即使旧记录已逻辑删除。
        if usage.count >= limit:
            raise HTTPException(429, '已达到北京时间每日调查额度。')
        count = s.scalar(select(func.count()).select_from(Run).where(Run.status.in_(['queued', 'running'])))
        if count >= queue_capacity():
            raise HTTPException(503, '本地执行队列已满，请稍后主动提交。')
        stamp, rid = now(), secrets.token_hex(12)
        from providers import prompt_metadata
        from config import investigation_mode
        mode=investigation_mode()
        from agent_provider import metadata as agent_metadata
        versions=(dict(model=model,**agent_metadata(),mode=mode) if mode in ('agent','langgraph') else
                  dict(model=model,**prompt_metadata(),validation=VALIDATION_VERSION,report=REPORT_VERSION,mode=mode))
        if mode=='langgraph':
            from graph_runner import metadata
            versions.update(metadata())
        row = Run(id=rid, created=stamp, updated=stamp, status='queued', payload=copy.deepcopy(payload), result={},
                  title=payload['title'], uploader=payload.get('uploader', ''), video_url=payload['url'],
                  material_hash=digest, idempotency_key=key,
                  versions=versions)
        s.add(row); s.flush()  # 先插入父记录，后插带外键的阶段和事件。
        # STEP 10：旧模式两个阶段保留；Agent的工具/模型请求是该阶段下面的独立调用记录。
        for name in (('agent',) if mode in ('agent','langgraph') else ('analysis','search')):
            s.add(RunStep(run_id=rid, name=name, attempt=1, status='pending'))
        usage.count += 1
        add_event(s, rid, '调查已入库排队；材料快照固定。')
        return rid, True


def recover():
    """只恢复未开始任务；已running结果不确定，绝不自动重发外部调用。"""
    initialize_schema()
    with session_scope(True) as s:
        for row in s.scalars(select(Run).where(Run.status == 'running')):
            row.status = 'interrupted'
            add_event(s, row.id, '服务重启：已开始的调用结果不确定，请人工检查后主动重试。')
        for step in s.scalars(select(RunStep).where(RunStep.status == 'running')):
            step.status = 'interrupted'; step.ended = now()
        from models import AgentCall
        for call in s.scalars(select(AgentCall).where(AgentCall.status=='running')):
            call.status='interrupted';call.ended=now();call.error_code='process_interrupted'


def next_queued():
    with session_scope() as s:
        return s.scalar(select(Run.id).where(Run.status == 'queued', Run.deleted == False).order_by(Run.created, Run.id).limit(1))


def steps(run_id, outputs=False):
    with session_scope() as s:
        require(s, run_id)
        rows = s.scalars(select(RunStep).where(RunStep.run_id == run_id).order_by(RunStep.id))
        fields=('id','name','attempt','status','started','ended','duration_ms','timings','usage','error_id','error_type','versions')+(('output',) if outputs else ())
        return [{k: getattr(row, k) for k in fields} for row in rows]


def supplements(run_id):
    """导出独立补充版本，保留最初payload以便核对实际输入。"""
    from models import RunSupplement
    with session_scope() as s:
        require(s,run_id)
        return [dict(id=row.id,text=row.text,source=row.source,created=row.created) for row in
            s.scalars(select(RunSupplement).where(RunSupplement.run_id==run_id).order_by(RunSupplement.id))]


def compensate(failure):
    """DB恢复时同一事务重建已提交阶段结果、标记不确定尝试，并记录一次错误。"""
    with session_scope(True) as s:
        run=require(s,failure['run_id'],True)
        from models import AgentCall
        for call in s.scalars(select(AgentCall).where(AgentCall.run_id==run.id,AgentCall.status=='running')):
            call.status='interrupted';call.ended=now();call.error_code=failure['error_type']
        report=copy.deepcopy(run.result or {})
        latest={}
        for step in s.scalars(select(RunStep).where(RunStep.run_id==run.id).order_by(RunStep.id)):
            latest[step.name]=step
            if step.status=='running':
                step.status='interrupted';step.ended=now();step.error_id=failure['error_id'];step.error_type=failure['error_type']
        for name,step in latest.items():
            report.setdefault('provider_status',{})[name]=step.status
            if step.output and step.status in ('completed','no_sources_returned'):
                if name=='agent':
                    report=copy.deepcopy(step.output.get('report',step.output))
                elif name=='analysis':
                    report['findings']=step.output['findings'];report['assessment']=step.output['assessment']
                    if step.versions:report['versions']=copy.deepcopy(step.versions)
                else:report['sources']=step.output['sources']
                report.setdefault('usage',{})[name]=step.usage
        report.setdefault('assessment',dict(verdict='not_assessed',summary='任务中断，尚未完成判断。',evidence_ids=[]))
        if not any(e.get('error_id')==failure['error_id'] for e in report.get('errors',[])):
            report.setdefault('errors',[]).append(failure)
            add_event(s,run.id,'故障补偿：'+failure['stage']+'，错误编号：'+failure['error_id'])
        run.result=report;run.status='interrupted' if run.versions.get('mode')=='langgraph' else 'failed'
        run.updated=now();run.verdict=report['assessment']['verdict']


def begin_step(run_id, name, versions=None):
    with session_scope(True) as s:
        row = s.scalar(select(RunStep).where(RunStep.run_id == run_id, RunStep.name == name).order_by(RunStep.attempt.desc()).limit(1))
        if row is None or row.status != 'pending':
            return None
        row.status = 'running'; row.started = now()
        row.versions = copy.deepcopy(versions)
        return row.id


def finish_step(step_id, status, duration_ms, usage=None, output=None, error=None, timings=None):
    """一次短事务保存阶段结局；timings分清网络耗时和本地校验耗时，不伪造缺失用量。"""
    with session_scope(True) as s:
        row = s.get(RunStep, step_id)
        row.status = status; row.ended = now(); row.duration_ms = duration_ms
        row.usage = copy.deepcopy(usage) if usage else None
        row.output = copy.deepcopy(output)
        row.timings = copy.deepcopy(timings)
        if error:
            row.error_id, row.error_type = error


def retry(run_id, name):
    """仅用户主动请求能新增尝试；容量检查与创建操作使用同一实例锁。"""
    with CAPACITY_LOCK:
        return _retry(run_id, name)


def _retry(run_id, name):
    with session_scope(True) as s:
        row = require(s, run_id, True)
        if row.versions.get('mode')=='langgraph':
            raise HTTPException(409,'图调查请使用“从保存位置继续”，避免重新执行已完成调用。')
        if row.status in ('queued', 'running'):
            raise HTTPException(409, '任务仍在执行或排队。')
        step = s.scalar(select(RunStep).where(RunStep.run_id == run_id, RunStep.name == name).order_by(RunStep.attempt.desc()).limit(1))
        if not step or step.status not in ('failed', 'interrupted', 'not_configured','budget_exhausted'):
            raise HTTPException(409, '此阶段不允许重试，成功阶段不会重复执行。')
        if s.scalar(select(func.count()).select_from(Run).where(Run.status.in_(['queued', 'running']))) >= queue_capacity():
            raise HTTPException(503, '队列已满。')
        s.add(RunStep(run_id=run_id, name=name, attempt=step.attempt + 1, status='pending'))
        row.status = 'queued'; row.updated = now()
        add_event(s, run_id, '用户主动重试阶段：' + name + '；可能产生新调用费用。')
        return run_id


def predicates(q='', category_id=None, status=None, verdict=None, favorite=None, video_url=None, match_mode='contains'):
    terms = [Run.deleted == False]
    if q:
        # contains(autoescape=True)将用户输入视作普通文字，SQL参数由ORM绑定。
        # STEP 11：精确=完整字段相等；包含=按普通文字匹配，%和_不会变成通配符。
        terms.append(or_(Run.title == q, Run.uploader == q) if match_mode == 'exact' else
                     or_(Run.title.contains(q, autoescape=True), Run.uploader.contains(q, autoescape=True)))
    if category_id is not None:
        terms.append(Run.category_id.is_(None) if category_id == 0 else Run.category_id == category_id)
    for field, value in ((Run.status, status), (Run.verdict, verdict), (Run.favorite, favorite), (Run.video_url, video_url)):
        if value is not None:
            terms.append(field == value)
    return terms


def list_runs(page=1, page_size=20, **filters):
    terms = predicates(**filters)
    with session_scope() as s:
        total = s.scalar(select(func.count()).select_from(Run).where(*terms))
        query = select(Run.id, Run.created, Run.status, Run.title, Run.uploader, Run.favorite, Run.note,
                       Run.category_id, Category.name.label('category_name'), Run.verdict).outerjoin(Category).where(*terms)
        rows = s.execute(query.order_by(Run.created.desc(), Run.id.desc()).offset((page-1)*page_size).limit(page_size)).mappings()
        return dict(items=[dict(row) for row in rows], total=total, page=page, page_size=page_size)


def patch_run(run_id, changes):
    with session_scope(True) as s:
        row = require(s, run_id, True)
        if changes.get('category_id') is not None and s.get(Category, changes['category_id']) is None:
            raise HTTPException(404, '分类不存在')
        for key, value in changes.items():
            if key not in ('favorite', 'note', 'category_id'):
                raise HTTPException(422, '不允许修改后台状态或材料。')
            setattr(row, key, value)
        row.updated = now()
    return detail(run_id)


def delete_run(run_id):
    with session_scope(True) as s:
        row = require(s, run_id, True)
        if row.status in ('queued', 'running'):
            raise HTTPException(409, '仅支持删除已结束任务。')
        row.deleted = True; row.updated = now()


def categories(session=None):
    """可复用请求的只读Session，统计与未分类数量在同一请求事务里读取。"""
    if session is None:
        with session_scope() as s:
            return categories(s)
    # deleted条件写在JOIN ON中，才能保留没有有效调查的空分类。
    rows = session.execute(select(Category.id, Category.name, func.count(Run.id).label('count')).outerjoin(
        Run, (Run.category_id == Category.id) & (Run.deleted == False)).group_by(Category.id, Category.name).order_by(Category.id)).mappings()
    return [dict(row) for row in rows]


def category_write(name, category_id=None):
    try:
        with session_scope(True) as s:
            row = s.get(Category, category_id) if category_id is not None else Category(created=now())
            if row is None:
                raise HTTPException(404, '分类不存在')
            row.name = name; s.add(row); s.flush()
            return dict(id=row.id, name=row.name)
    except IntegrityError:
        raise HTTPException(409, '分类名称已存在。') from None


def category_delete(category_id):
    try:
        with session_scope(True) as s:
            row = s.get(Category, category_id)
            if not row:
                raise HTTPException(404, '分类不存在')
            # 包含逻辑删除记录的分类仍有真实外键，不能悄悄破坏历史关联。
            if s.scalar(select(func.count()).select_from(Run).where(Run.category_id == category_id)):
                raise HTTPException(409, '分类仍关联调查记录，不能删除。')
            s.delete(row)
    except IntegrityError:
        raise HTTPException(409, '分类关联发生变化，请刷新。') from None


def reviews(run_id, verdict=None, note=''):
    with session_scope(verdict is not None) as s:
        require(s, run_id)
        if verdict is not None:
            s.add(Review(run_id=run_id, verdict=verdict, note=note, created=now())); s.flush()
        return [dict(id=r.id, verdict=r.verdict, note=r.note, created=r.created) for r in s.scalars(
            select(Review).where(Review.run_id == run_id).order_by(Review.id))]
