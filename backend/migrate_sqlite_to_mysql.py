"""STEP 3/8：源SQLite只读、先备份、目标按原ID幂等迁移；不会自动删除源库。"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta
from sqlalchemy import select
from database import initialize_schema, session_scope, engine
from models import Run, RunEvent, RunStep, DailyUsage, Category, Review, AgentCall, SourceDocument
from sqlalchemy import JSON
from archive import hash_payload, now


def migrate(source, backup_dir):
    source = Path(source).resolve()
    if engine.dialect.name=='sqlite' and Path(engine.url.database).resolve()==source:
        raise ValueError('源库与目标库不能相同。')
    # 使用URI只读打开，backup读取一致快照；不能用普通connect意外创建一个空源库。
    con = sqlite3.connect(source.as_uri()+'?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    backup_dir = Path(backup_dir); backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir/('sqlite-before-migration-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
    target = sqlite3.connect(backup)
    try:
        con.backup(target)
        rows = con.execute('SELECT * FROM runs ORDER BY created,id').fetchall()
        is_orm='events' not in [r['name'] for r in con.execute('PRAGMA table_info(runs)')]
        tables={}
        if is_orm:
            existing={row['name'] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for model in (Category,Run,RunEvent,RunStep,Review,DailyUsage,AgentCall,SourceDocument):
                # 表名完全来自固定ORM元数据，不从用户输入拼SQL。
                tables[model.__tablename__]=[dict(row) for row in con.execute('SELECT * FROM '+model.__tablename__)] if model.__tablename__ in existing else []
    finally:
        target.close(); con.close()
    initialize_schema()
    if is_orm:
        return import_orm_tables(tables,backup)
    inserted = 0
    with session_scope(True) as s:
        for row in rows:
            payload, result, events = (json.loads(row[k]) for k in ('payload', 'result', 'events'))
            fingerprint=hashlib.sha256(json.dumps([payload,result,events,row['created'],row['status']],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
            old = s.get(Run, row['id'])
            if old:
                if old.payload != payload or old.versions.get('migration_fingerprint') != fingerprint:
                    raise ValueError('目标已有同ID不同材料/报告，迁移已回滚；请人工核对。')
                continue
            interrupted=row['status'] in ('queued','running')
            s.add(Run(id=row['id'], created=row['created'], updated=row['created'], status='interrupted' if interrupted else row['status'],
                      payload=payload, result=result, versions={'report':'legacy','model':'unknown','prompt':'unknown','validation':'unknown','legacy_status':row['status'],'migration_fingerprint':fingerprint},
                      title=payload.get('title',''), uploader=payload.get('uploader',''), video_url=payload.get('url',''),
                      material_hash=hash_payload(payload), verdict=result.get('assessment',{}).get('verdict')))
            s.flush()
            for e in events:
                s.add(RunEvent(run_id=row['id'],time=e['time'],message=e['message']))
            if interrupted:
                for name in ('analysis','search'):
                    s.add(RunStep(run_id=row['id'],name=name,attempt=1,status='interrupted',error_type='legacy_outcome_unknown'))
            inserted += 1
        # 按目标实际记录重建每日计数；重复迁移不重复增加，也不退还删除记录额度。
        dates = Counter(datetime.fromisoformat(x).astimezone(timezone(timedelta(hours=8))).date().isoformat()
                        for x in s.scalars(select(Run.created)))
        for day, count in dates.items():
            usage = s.get(DailyUsage, day)
            if usage: usage.count = max(usage.count, count)
            else: s.add(DailyUsage(day=day,count=count))
    return dict(inserted=inserted, source_count=len(rows), backup=str(backup), dialect=engine.dialect.name)


def import_orm_tables(tables,backup):
    """支持过渡ORM SQLite整体迁到MySQL，避免只搬旧6列而遗失分类/复核/阶段。"""
    inserted=0
    with session_scope(True) as s:
        for model in (Category,Run,RunEvent,RunStep,Review,DailyUsage,AgentCall,SourceDocument):
            for source_row in tables[model.__tablename__]:
                values={}
                for column in model.__table__.columns:
                    if column.name in source_row:
                        value=source_row[column.name]
                        values[column.name]=json.loads(value) if isinstance(column.type,JSON) and isinstance(value,str) else value
                pk='day' if model is DailyUsage else 'id'
                old=s.get(model,values[pk])
                if old:
                    if model is DailyUsage:old.count=max(old.count,values['count'])
                    elif any(getattr(old,key)!=value for key,value in values.items()):
                        raise ValueError('目标存在同主键不同内容，迁移回滚；不能覆盖较新数据。')
                    continue
                s.add(model(**values));s.flush()
                if model is Run:inserted+=1
    return dict(inserted=inserted,source_count=len(tables['runs']),backup=str(backup),dialect=engine.dialect.name,format='orm_archive')


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',default=str(Path(__file__).parent/'courselens.sqlite3'))
    parser.add_argument('--backup-dir',default=str(Path(__file__).parent/'backups'))
    args=parser.parse_args()
    print(json.dumps(migrate(args.source,args.backup_dir),ensure_ascii=False))
