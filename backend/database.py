"""STEP 3：Engine管理连接池，Session管理一次业务事务；二者不是同一个东西。"""
from contextlib import contextmanager
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from config import database_url

Base = declarative_base()
engine = create_engine(database_url(), pool_pre_ping=True,
                       connect_args={'check_same_thread': False, 'timeout': 10} if database_url().startswith('sqlite') else {})
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)

if engine.dialect.name == 'sqlite':
    @event.listens_for(engine, 'connect')
    def sqlite_foreign_keys(connection, record):
        # SQLite默认不开外键；打开后测试才真正验证约束，而不只是验证Python逻辑。
        connection.execute('PRAGMA foreign_keys=ON')


@contextmanager
def session_scope(write=False):
    """业务层拥有事务：成功commit、异常rollback、最后close。不要跨模型调用持有Session。"""
    session = SessionFactory()
    try:
        if write and engine.dialect.name == 'sqlite':
            session.connection().exec_driver_sql('BEGIN IMMEDIATE')
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def initialize_schema():
    """create_all只创建缺失表；已有表将来变更必须提供单独迁移，不会自动改列。"""
    import models  # 注册表元数据，不能省略。
    Base.metadata.create_all(engine)
