"""STEP 4：单实例、单活动任务、数据库持久排队。不是无限提交Future的内存队列。"""
import logging
import os
import threading
from pathlib import Path
import archive
from investigation import execute, recover_failures


class DurableWorker:
    def __init__(self):
        self.stop = threading.Event()
        self.wake = threading.Event()
        self.accepting = True
        # 跨进程文件锁确保本地第一版只能运行一个实例；OS退出会释放锁。
        path = Path(os.getenv('INSTANCE_LOCK', str(Path(__file__).parent/'courselens.instance.lock')))
        self.handle = path.open('a+b'); self.handle.seek(0); self.handle.write(b'0'); self.handle.flush(); self.handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.handle.close(); raise RuntimeError('已有CourseLens实例运行，请先关闭旧服务。') from None
        try:
            self.import_legacy_if_needed()
            archive.recover(); recover_failures()
        except Exception:
            self.handle.close(); raise
        self.thread = threading.Thread(target=self.loop, name='courselens-durable', daemon=True)
        self.thread.start()

    def import_legacy_if_needed(self):
        """无MySQL配置时首次启动平稳导入旧SQLite；源只读且先备份，不出现空历史。"""
        if os.getenv('DATABASE_URL'):
            return  # 配置MySQL时必须先独立验库，再显式运行迁移工具。
        from database import engine
        from migrate_sqlite_to_mysql import migrate
        source=Path(__file__).parent/'courselens.sqlite3'
        marker=Path(str(engine.url.database)+'.legacy-imported')
        if source.exists() and not marker.exists():
            migrate(source,Path(__file__).parent/'backups')
            marker.write_text('Legacy SQLite imported after read-only backup.\n',encoding='utf-8')

    def loop(self):
        while not self.stop.is_set():
            try:
                run_id = archive.next_queued()
                if run_id:
                    execute(run_id)
                    continue
            except Exception as exc:
                logging.error('dispatcher_error type=%s', type(exc).__name__)
            self.wake.wait(1); self.wake.clear()

    def create(self, payload, key, model, limit):
        from fastapi import HTTPException
        if not self.accepting:
            raise HTTPException(503, '服务正在关闭。')
        rid, created = archive.create(payload, key, model, limit)
        self.wake.set()
        return rid

    def close(self):
        # 未开始记录留在数据库下次恢复；已开始调用等待结束，不承诺强制取消。
        self.accepting = False; self.stop.set(); self.wake.set()
        self.thread.join(); self.handle.close()
