"""STEP 4/6/7：阶段执行。每次读写用短Session，外部模型请求期间没有数据库事务。"""
import json
import logging
import os
import secrets
import time
from pathlib import Path
from datetime import datetime, timezone
import archive as store
import providers
import service
from core import evidence_from_request, validate_findings, validate_assessment

FAILURES = Path(os.getenv('FAILURE_DIRECTORY', str(Path(__file__).parent/'orm-failures')))


def recover_failures():
    """故障补偿只标终态；不凭日志重新发送模型。删除标记前事务必须成功。"""
    if not FAILURES.exists():
        return
    for path in FAILURES.glob('*.json'):
        try:
            value = json.loads(path.read_text(encoding='utf-8'))
            store.compensate(value)
            path.unlink()
        except Exception as exc:
            logging.error('compensation_pending error_type=%s', type(exc).__name__)


def execute(run_id):
    phase = 'materials'
    try:
        run = store.detail(run_id)
        if run.get('versions',{}).get('mode')=='langgraph':
            phase='agent'
            from graph_runner import execute_run
            execute_run(run_id)
            return
        # STEP 10：新调查走有界Agent；旧记录及baseline仍执行下面保留的固定分析/搜索流程。
        if run.get('versions',{}).get('mode')=='agent':
            phase='agent'
            from agent_runner import execute_run
            execute_run(run_id)
            return
        queue_ms = max(0, int((datetime.now(timezone.utc)-datetime.fromisoformat(run['updated'])).total_seconds()*1000))
        store.save(run_id, status='running', queue_ms=queue_ms)
        ev = evidence_from_request(run['payload'])
        report = run['result'] or dict(evidence=ev, findings=[], sources=[], usage={}, analysis_mode='model_primary',
            assessment=dict(verdict='not_assessed', summary='尚未完成判断。', evidence_ids=[]), provider_status={},
            limitations=['仅分析已采集材料；普通评论不能归责UP主；搜索候选未完成正文核验。'])
        # 旧中断任务的报告可能缺新字段；补容器后再执行，不能因历史格式不同而在模型前崩溃。
        for field, default in (('limitations', []), ('findings', []), ('sources', []), ('usage', {}), ('provider_status', {})):
            report.setdefault(field, default)
        report['evidence'] = ev
        report.setdefault('versions', run['versions'])
        if not run['payload'].get('subtitles'):
            if '未取得字幕，不代表视频没有口播营销。' not in report['limitations']:
                report['limitations'].append('未取得字幕，不代表视频没有口播营销。')
        for note in run['payload'].get('collection', {}).get('notes', []):
            if note not in report['limitations']:
                report['limitations'].append(note)
        store.save(run_id, result=report)
        cfg = service.settings()
        for name in ('analysis', 'search'):
            phase = name
            versions = dict(model=cfg['model'],**providers.prompt_metadata(),validation=store.VALIDATION_VERSION,report=store.REPORT_VERSION)
            step_id = store.begin_step(run_id, name, versions)
            if step_id is None:
                continue  # 重试只执行新增pending尝试，已成功阶段不会重做。
            began = time.monotonic(); usage = None; status = 'completed'; output = None; error = None
            timings = {'provider_ms': None, 'validation_ms': None}
            provider_began = None
            try:
                store.event(run_id, '开始阶段：' + name)
                if not cfg['key']:
                    status = 'not_configured'
                    if name == 'analysis':
                        report['assessment'] = dict(verdict='not_assessed', summary='未配置模型，本次未完成判断。', evidence_ids=[])
                elif name == 'search' and not cfg['search']:
                    status = 'disabled'
                elif name == 'analysis':
                    provider_began = time.monotonic()
                    raw, usage = providers.analyze_sync(cfg, ev, run['payload'].get('collection', {}))
                    timings['provider_ms'] = int((time.monotonic()-provider_began)*1000)
                    provider_began = None
                    validation_began = time.monotonic()
                    findings, rejected = validate_findings(raw['findings'], ev)
                    report['findings'] = findings
                    report['assessment'] = validate_assessment(raw.get('assessment'), ev, findings, rejected)
                    output = dict(raw=raw, findings=findings, assessment=report['assessment'], rejected=rejected)
                    report['versions'] = versions  # 报告标出本次实际分析版本；旧尝试仍保存在run_steps。
                    timings['validation_ms'] = int((time.monotonic()-validation_began)*1000)
                else:
                    provider_began = time.monotonic()
                    output = providers.search_sync(cfg, ev)
                    timings['provider_ms'] = int((time.monotonic()-provider_began)*1000)
                    provider_began = None
                    report['sources'] = output['sources']; usage = output.get('usage')
                    if not output['sources']:
                        status = 'no_sources_returned'
            except Exception as exc:
                if provider_began is not None:
                    timings['provider_ms'] = int((time.monotonic()-provider_began)*1000)
                status = 'failed'; error = (secrets.token_hex(8), type(exc).__name__)
                # 不输出异常原文，避免供应商响应/连接信息中的秘密进入日志。
                logging.error('run_id=%s stage=%s error_id=%s error_type=%s', run_id, name, *error)
                if name == 'analysis':
                    report['assessment'] = dict(verdict='not_assessed', summary='模型分析失败，尚未完成判断。', evidence_ids=[])
            elapsed = int((time.monotonic()-began)*1000)
            store.finish_step(step_id, status, elapsed, usage, output, error, timings)
            report.setdefault('provider_status', {})[name] = status
            report.setdefault('usage', {})[name] = usage or None
            store.save(run_id, result=report)
            store.event(run_id, '阶段结束：' + name + '，状态：' + status)
        latest = {}
        for step in store.steps(run_id):
            latest[step['name']] = step['status']
        status = ('needs_configuration' if 'not_configured' in latest.values() else
                  'partial' if any(x in ('failed', 'interrupted') for x in latest.values()) else 'completed')
        store.save(run_id, status=status, result=report)
    except Exception as exc:
        failure = dict(run_id=run_id, stage=phase, error_id=secrets.token_hex(8), error_type=type(exc).__name__)
        logging.error('run_id=%s stage=%s error_id=%s error_type=%s', run_id, phase, failure['error_id'], failure['error_type'])
        try:
            FAILURES.mkdir(parents=True, exist_ok=True)
            path = FAILURES/(failure['error_id']+'.json'); temp = path.with_suffix('.tmp')
            temp.write_text(json.dumps(failure), encoding='utf-8'); temp.replace(path)
            recover_failures()
        except OSError:
            logging.critical('failure_marker_unwritable run_id=%s', run_id)
