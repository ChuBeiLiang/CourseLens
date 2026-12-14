"""同一材料的baseline/agent/langgraph离线对照。读取保存报告，不执行模型或工具。"""
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter
import math
import statistics
from datetime import datetime


def fingerprint(value):
    """排除采集时刻/请求编号等运行字段，保留实际材料和覆盖；不能将不同采样冒充同批输入。"""
    payload=json.loads(json.dumps(value,ensure_ascii=False))
    payload.pop('captured_at',None);payload.pop('key',None)
    payload.get('collection',{}).pop('request_id',None)
    payload.get('collection',{}).pop('page_key',None)
    # 同样补齐输入默认字段，避免“省略空字段”和接口规范化后的空字段被当作不同材料。
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from service import validate_payload
    payload=validate_payload(payload)
    payload.get('collection',{}).pop('request_id',None)
    return hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def labels(report):
    """对照三个功能；旧baseline没有身份/标题结果，标为不可比较而非虚构预测。"""
    result={'marketing':report.get('assessment',{}).get('verdict')}
    agent=report.get('agent_results')
    if not agent:return result
    result['marketing']=agent['marketing']['verdict']
    claims=agent['identity']['claims']
    result['identity']=('contradicted' if any(c['verdict']=='contradicted' for c in claims) else
                        'supported' if claims and all(c['verdict']=='supported' for c in claims) else
                        'not_applicable' if not claims and agent['identity']['status']=='not_applicable' else 'insufficient_evidence')
    comparisons=agent['title_analysis']['comparisons']
    result['title_analysis']=('contradicted' if any(c['verdict']=='contradicted' for c in comparisons) else
                              'aligned' if comparisons and all(c['verdict']=='aligned' for c in comparisons) else
                              'not_covered' if any(c['verdict']=='not_covered' for c in comparisons) else 'insufficient_evidence')
    return result


def supplement_fingerprint(rows):
    """补充内容与顺序也是实际输入；数据库ID和提交时刻不参与材料配对。"""
    return json.dumps([dict(text=row['text'],source=row.get('source') or '用户补充') for row in rows],sort_keys=True,ensure_ascii=False)


def report_usage(report):
    """新Agent累计用量与旧analysis/search格式都能比较；旧记录没有单价快照时费用仍未知。"""
    raw=report.get('usage',{})
    if isinstance(raw.get('agent'),dict):return raw['agent']
    known=0;unknown=False;attempted=0
    for name in ('analysis','search'):
        status=report.get('provider_status',{}).get(name)
        if status in ('disabled','not_configured') or (status is None and name not in raw):continue
        attempted+=1;usage=raw.get(name) or {}
        values=(usage.get('input_tokens',usage.get('prompt_tokens')),usage.get('output_tokens',usage.get('completion_tokens')))
        if all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in values):known+=sum(values)
        else:unknown=True
    return {'total_tokens':known if not unknown and attempted else None,'cost':None}


def collect_saved_predictions(dataset):
    """显式--from-db时只读已完成的本地报告；按同材料摘要挑每种模式最新一份，不调用模型。"""
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from database import session_scope
    from sqlalchemy import select
    from models import Run
    import archive
    import agent_store
    targets={(fingerprint(row['payload']),supplement_fingerprint(row.get('supplements',[]))):row['id'] for row in dataset};picked=set();result=[]
    if len(targets)!=len(dataset):raise ValueError('自动配对要求样例材料不重复；同材料不同网页fixture请用--predictions显式配对')
    with session_scope() as session:
        for run in session.scalars(select(Run).where(Run.deleted==False,Run.status.not_in(['queued','running'])).order_by(Run.created.desc(),Run.id.desc())):
            mode=run.versions.get('mode')
            if mode not in ('baseline','agent','langgraph'):continue
            materials=archive.supplements(run.id)
            try:identifier=targets.get((fingerprint(run.payload),supplement_fingerprint(materials)))
            except (ValueError,TypeError,KeyError):continue
            if not identifier or (identifier,mode) in picked:continue
            export=archive.detail(run.id);export['steps']=archive.steps(run.id,outputs=True)
            export['supplements']=materials
            export['agent_trace']=agent_store.trace(run.id,full=True)
            result.append({'id':identifier,'mode':mode,'export':export});picked.add((identifier,mode))
    return result


def evaluate(dataset,predictions=None):
    """predictions每项{id,mode,export}，export是完整导出；分母、缺结果、材料不一致均单列。"""
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from agent_schemas import AgentReport
    from pydantic import ValidationError
    if len({row['id'] for row in dataset})!=len(dataset) or any(row['split'] not in ('development','holdout') for row in dataset):
        raise ValueError('样例ID必须唯一，split只能是development或holdout')
    sources=sorted({str(row.get('label_source','unspecified')) for row in dataset})
    output={'dataset_sha256':hashlib.sha256(json.dumps(dataset,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
            'dataset_kind':'synthetic' if any(value.startswith('synthetic') for value in sources) else 'user_supplied',
            'label_sources':sources,'modes':{}}
    for mode in ('baseline','agent','langgraph'):
        splits={}
        for split in ('development','holdout'):
            samples={row['id']:row for row in dataset if row['split']==split}
            seen=set();counts=Counter({'predictions':0,'material_mismatch':0,'structure_valid':0,'quotes':0,'quotes_matched':0});correct=Counter();denominators=Counter();confusion={};durations=[];tokens=[];costs=[];wall_times=[];versions=set();binary=Counter()
            for prediction in predictions or []:
                if prediction.get('mode')!=mode or prediction.get('id') not in samples:continue
                if prediction['id'] in seen:raise ValueError('同一模式/样例不能重复提供预测')
                seen.add(prediction['id']);sample=samples[prediction['id']];export=prediction['export']
                if (fingerprint(sample['payload'])!=fingerprint(export['payload']) or
                    supplement_fingerprint(sample.get('supplements',[]))!=supplement_fingerprint(export.get('supplements',[]))):
                    counts['material_mismatch']+=1;continue
                report=export['result'];counts['predictions']+=1
                versions.add(json.dumps(report.get('versions',export.get('versions',{})),ensure_ascii=False,sort_keys=True))
                if mode in ('agent','langgraph'):
                    try:AgentReport.model_validate(report.get('agent_results'));counts['structure_valid']+=1
                    except (ValidationError,ValueError,TypeError):counts['invalid_report']+=1;continue
                actual=labels(report)
                expected_marketing=sample.get('expected',{}).get('marketing',[])
                if len(expected_marketing)==1 and expected_marketing[0] in ('marketing_signals','no_clear_signals'):
                    positive=expected_marketing[0]=='marketing_signals';predicted=actual.get('marketing')
                    binary['positive_labels' if positive else 'negative_labels']+=1
                    if predicted=='marketing_signals':binary['true_positive' if positive else 'false_positive']+=1
                    elif predicted=='no_clear_signals':binary['false_negative' if positive else 'true_negative']+=1
                    else:binary['abstained_positive' if positive else 'abstained_negative']+=1
                for feature,expected in sample.get('expected',{}).items():
                    if actual.get(feature) is None:counts[feature+'_unavailable']+=1;continue
                    denominators[feature]+=1;correct[feature]+=actual[feature] in expected
                    key=feature+': '+ '|'.join(expected)+' -> '+actual[feature];confusion[key]=confusion.get(key,0)+1
                evidence={e['id']:e for e in report.get('evidence',[])}
                citations=[('marketing',f) for f in report.get('findings',[])]
                agent=report.get('agent_results')
                if agent:
                    citations.extend(('marketing',c) for c in agent['marketing']['citations'])
                    for claim in agent['identity']['claims']:citations.extend(('identity',c) for c in [claim['claim_citation']]+claim['citations'])
                    for comparison in agent['title_analysis']['comparisons']:citations.extend(('title_analysis',c) for c in [comparison['title_citation']]+comparison['citations'])
                unique=set()
                for feature,citation in citations:
                    key=(feature,citation.get('evidence_id'),citation.get('quote'))
                    if key in unique:continue
                    unique.add(key)
                    matched=citation.get('quote','') in evidence.get(citation.get('evidence_id'),{}).get('text','') and bool(citation.get('quote'))
                    counts['quotes']+=1;counts['quotes_matched']+=matched
                    counts[feature+'_quotes']+=1;counts[feature+'_quotes_matched']+=matched
                usage=report_usage(report)
                if isinstance(usage.get('total_tokens'),int):tokens.append(usage['total_tokens'])
                else:counts['unknown_token_records']+=1
                if usage.get('cost') is not None:costs.append({'value':usage['cost'],'currency':usage.get('currency'),'basis':usage.get('cost_basis')})
                else:counts['unknown_cost_records']+=1
                steps=export.get('steps',[])
                recorded=[step['duration_ms'] for step in steps if isinstance(step.get('duration_ms'),int)]
                duration=sum(recorded) if recorded else report.get('agent_budget',{}).get('duration_ms')
                if duration is not None:durations.append(duration)
                ended=[step['ended'] for step in steps if step.get('ended')]
                if ended and export.get('created'):
                    try:wall_times.append(max(0,int((max(datetime.fromisoformat(value) for value in ended)-datetime.fromisoformat(export['created'])).total_seconds()*1000)))
                    except (ValueError,TypeError):pass
                for call in export.get('agent_trace',{}).get('calls',[]):
                    if call['kind']=='tool':counts['tool_'+call['status']]+=1
            sorted_durations=sorted(durations)
            latency={'samples':len(durations),'mean':statistics.mean(durations) if durations else None,
                     'p50':statistics.median(durations) if durations else None,
                     'p95':sorted_durations[max(0,math.ceil(len(durations)*.95)-1)] if durations else None}
            executed=counts['tool_ok']+counts['tool_empty']+counts['tool_failed']
            marketing_metrics={key:binary[key] for key in ('positive_labels','negative_labels','true_positive','false_positive','true_negative','false_negative','abstained_positive','abstained_negative')}
            marketing_metrics.update(false_positive_rate=binary['false_positive']/binary['negative_labels'] if binary['negative_labels'] else None,
                false_negative_rate=binary['false_negative']/binary['positive_labels'] if binary['positive_labels'] else None,
                missed_positive_rate=(binary['false_negative']+binary['abstained_positive'])/binary['positive_labels'] if binary['positive_labels'] else None)
            splits[split]={'samples':len(samples),**dict(counts),'label_denominators':dict(denominators),
                'missing_predictions':len(samples)-len(seen),'marketing_binary':marketing_metrics,
                'label_agreement':{feature:correct[feature]/denominators[feature] if denominators[feature] else None for feature in ('marketing','identity','title_analysis')},
                'confusion':confusion,'structure_rate':counts['structure_valid']/counts['predictions'] if mode in ('agent','langgraph') and counts['predictions'] else None,
                'quote_match_rate':counts['quotes_matched']/counts['quotes'] if counts['quotes'] else None,
                'known_total_tokens':sum(tokens) if tokens else None,'active_execution_duration_ms':durations,'latency_summary_ms':latency,'end_to_end_ms_including_queue_and_retry_waits':wall_times,
                'tool_execution_success_rate':(counts['tool_ok']+counts['tool_empty'])/executed if executed else None,
                'configured_cost_estimates':costs,'versions_seen':[json.loads(value) for value in sorted(versions)],'mixed_versions':len(versions)>1}
        output['modes'][mode]=splits
    return output


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='纯离线baseline/agent/langgraph对照，不调用模型')
    parser.add_argument('--dataset',default=str(Path(__file__).with_name('agent_samples.json')))
    parser.add_argument('--predictions',help='[{id,mode,export}]，export为完整报告')
    parser.add_argument('--from-db',action='store_true',help='只读本地已保存报告，按相同材料和模式自动配对')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    if args.from_db and args.predictions:parser.error('--from-db和--predictions二选一')
    dataset=json.loads(Path(args.dataset).read_text(encoding='utf-8'))
    predictions=collect_saved_predictions(dataset) if args.from_db else json.loads(Path(args.predictions).read_text(encoding='utf-8')) if args.predictions else None
    Path(args.output).write_text(json.dumps(evaluate(dataset,predictions),ensure_ascii=False,indent=2),encoding='utf-8')
    print('Offline comparison saved; no provider calls.')
