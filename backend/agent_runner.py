"""STEP 10：有限Function Calling循环，沿用现有队列；不在这里创建第二套任务系统。"""
import json
import time
import os
import math
import secrets
from datetime import datetime,timezone
from pydantic import ValidationError
from sqlalchemy import select
from agent_schemas import AgentReport,tool_definitions
from agent_validation import empty_report,validate_report
from investigation_tools import ToolExecutor,coverage
from config import agent_limits
from models import AgentCall
from database import session_scope
import archive
import agent_store
import agent_provider


def usage_summary(run_id,step_id=None):
    """只累加真实模型请求/外部搜索的usage，不把缓存命中和本地检索当成新的token消耗。"""
    known_input=known_output=0;unknown=0;requests=0;elapsed=0;estimated=0.0;unpriced=False;currency=None;used_prices={}
    try:prices=json.loads(os.getenv('AGENT_PRICING_JSON','{}'))
    except ValueError:prices={}
    with session_scope() as s:
        query=select(AgentCall).where(AgentCall.run_id==run_id)
        if step_id is not None:query=query.where(AgentCall.step_id==step_id)
        for row in s.scalars(query):
            charged=row.kind=='model' or (row.name=='search_sources' and row.status in ('ok','empty','failed','running','interrupted'))
            if not charged:continue
            requests+=1;elapsed+=row.duration_ms or 0
            usage=row.usage or {};input_value=usage.get('input_tokens',usage.get('prompt_tokens'));output_value=usage.get('output_tokens',usage.get('completion_tokens'))
            if isinstance(input_value,int) and not isinstance(input_value,bool) and input_value>=0:known_input+=input_value
            else:unknown+=1
            if isinstance(output_value,int) and not isinstance(output_value,bool) and output_value>=0:known_output+=output_value
            else:unknown+=1
            try:
                price=prices[row.model_name];a=float(price['input_per_million']);b=float(price['output_per_million'])
                current_currency=str(price.get('currency','CNY'))[:10]
                if not all(math.isfinite(v) and v>=0 for v in (a,b)) or (currency and currency!=current_currency):raise ValueError()
                if not all(isinstance(v,int) and not isinstance(v,bool) and v>=0 for v in (input_value,output_value)):raise ValueError()
                currency=current_currency;estimated+=(input_value*a+output_value*b)/1000000
                used_prices[row.model_name]=price
            except (ValueError,TypeError,KeyError):unpriced=True
    # 没有配置价格时不估算人民币；已知部分和未知数量分别展示。
    result=dict(requests=requests,known_input_tokens=known_input,known_output_tokens=known_output,
                missing_usage_fields=unknown,total_tokens=known_input+known_output if not unknown else None,
                provider_duration_ms=elapsed,cost=None,currency='CNY',cost_basis='价格口径未配置')
    if requests and not unknown and not unpriced:
        result.update(cost=round(estimated,8),currency=currency,cost_basis='用户配置输入统一单价估算（非账单）',pricing=used_prices)
    return result


def assemble(result,tools,run,step_id,warnings=None):
    """同时生成新三功能报告与旧营销字段，使历史页面/API消费者可以逐步迁移。"""
    data=result.model_dump();marketing=result.marketing
    findings=[]
    for finding in marketing.findings:
        citation=finding.citation;e=tools.bank[citation.evidence_id]
        findings.append(dict(category=finding.category,evidence_id=e['id'],quote=citation.quote,explanation=finding.explanation,
                             role=e['role'],method='model_checked_quote',source_url=e['url'],start=e.get('start')))
    limitations=['仅对已采集当前分P材料及实际读取网页作判断；候选链接不是已核验事实。']
    if not tools.payload.get('subtitles'):limitations.append('本次未取得字幕，未覆盖视频口播。')
    limitations.extend(tools.payload.get('collection',{}).get('notes',[]))
    return dict(analysis_mode='agent_tools',agent_results=data,evidence=list(tools.bank.values()),findings=findings,
                assessment=dict(verdict=marketing.verdict,summary=marketing.summary,evidence_ids=[c.evidence_id for c in marketing.citations],
                                method='agent_evidence_checked'),sources=list(tools.candidates.values()),coverage=coverage(tools.payload),
                validation_warnings=warnings or [],limitations=limitations,versions={**run['versions'],**agent_provider.metadata(),'model':tools.settings['model']},
                provider_status={'agent':'running'},usage={'agent':usage_summary(run['id']),'agent_attempt':usage_summary(run['id'],step_id)})


def execute_run(run_id):
    """执行一个agent阶段。付费请求不自动重发；超预算/非法输出仍保存完整三区域和取得的证据。"""
    import service
    run=archive.detail(run_id);settings=service.settings();limits=agent_limits()
    queue_ms=max(0,int((datetime.now(timezone.utc)-datetime.fromisoformat(run['updated'])).total_seconds()*1000))
    archive.save(run_id,status='running',queue_ms=queue_ms)
    versions={'model':settings['model'],**agent_provider.metadata()}
    step_id=archive.begin_step(run_id,'agent',versions)
    if step_id is None:return
    began=time.monotonic();tools=ToolExecutor(run_id,step_id,run['payload'],settings,limits)
    result=empty_report('调查尚未完成。');warnings=[];status='failed';reason=None;raw_final=None
    archive.save(run_id,result=assemble(result,tools,run,step_id))
    try:
        if not settings['key']:
            status='not_configured';result=empty_report('未配置模型密钥，本次尚未判断。')
        else:
            # 强制材料概况是程序初始化，不让模型在不知道材料缺口时盲目规划。
            overview=tools.execute('get_materials','{}','bootstrap')
            messages=[{'role':'system','content':agent_provider.AGENT_SYSTEM+'\n最终JSON Schema：'+json.dumps(AgentReport.model_json_schema(),ensure_ascii=False,separators=(',',':'))},
                      {'role':'user','content':json.dumps({'task':'完成营销、身份声明、标题对照三项调查','materials':overview},ensure_ascii=False,separators=(',',':'))}]
            call_ids=set()
            for round_number in range(1,limits['model_calls']+1):
                if tools.expired():reason='wall_time_budget';break
                chars=len(json.dumps(messages,ensure_ascii=False,separators=(',',':')))
                if chars>limits['message_chars']:reason='input_length_budget';break
                final_only=round_number==limits['model_calls'] or tools.calls>=limits['tool_calls']
                if final_only:messages.append({'role':'user','content':'剩余预算只够输出报告。停止请求工具，依据已有证据生成三项JSON报告；未完成部分写出缺口。'})
                identifier=agent_store.begin_call(run_id,step_id,'model',settings['model'],{'round':round_number,'message_chars':chars,'final_only':final_only})
                started=time.monotonic()
                archive.event(run_id,'Agent第'+str(round_number)+'次模型请求'+('：生成最终报告' if final_only else '：选择工具或判断'))
                try:
                    message,usage=agent_provider.chat_sync(settings,messages,tool_definitions(),final_only)
                    agent_store.end_call(identifier,'completed',int((time.monotonic()-started)*1000),message,usage)
                except Exception as exc:
                    agent_store.end_call(identifier,'failed',int((time.monotonic()-started)*1000),error=agent_provider.error_code(exc))
                    reason='model_request_failed';break
                messages.append(message)
                calls=message.get('tool_calls') or []
                if calls:
                    if final_only:reason='model_requested_tools_after_budget';break
                    for call in calls:
                        if call['id'] in call_ids:reason='duplicate_tool_call_id';break
                        call_ids.add(call['id']);function=call['function']
                        output=tools.execute(function['name'],function['arguments'],call['id'])
                        messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(output,ensure_ascii=False,separators=(',',':'))})
                        archive.event(run_id,'工具 '+function['name']+'：'+output['status'])
                        archive.save(run_id,result=assemble(result,tools,run,step_id))
                    if reason:break
                    continue
                try:
                    raw_final=AgentReport.model_validate_json(message['content'])
                    result,warnings=validate_report(raw_final,tools)
                    status='completed';break
                except (ValidationError,ValueError,TypeError):
                    # 可在剩余轮次内纠正结构；不会无限付费直到格式正确。
                    messages.append({'role':'user','content':'报告格式不符合Schema：三个功能必须齐全，字段与枚举严格匹配，不要输出Markdown。请依据已有证据修正。'})
                    reason='invalid_report'
                    if round_number<limits['model_calls']:reason=None
            else:reason=reason or 'model_round_budget'
            if status!='completed':
                status='budget_exhausted' if reason and ('budget' in reason or reason=='invalid_report') else 'failed'
                # STEP 11：保留机器错误码在agent_budget/执行记录，报告正文给用户可读原因。
                explanations={'wall_time_budget':'本次调查达到时间上限','input_length_budget':'材料及对话达到本次长度上限',
                    'model_round_budget':'本次模型请求次数已用完','invalid_report':'模型尚未返回完整的报告结构',
                    'model_request_failed':'模型请求未成功','duplicate_tool_call_id':'模型重复返回同一个工具请求',
                    'model_requested_tools_after_budget':'本次调查次数已用完，模型仍在请求工具'}
                result=empty_report(explanations.get(reason,'本次调查未能完整结束')+'。已取得的材料与调查记录已保留，可查看调查过程定位原因。',
                                    'budget_exhausted' if status=='budget_exhausted' else 'tool_failed')
    finally:
        report=assemble(result,tools,run,step_id,warnings)
        report['provider_status']['agent']=status
        report['agent_budget']={'limits':limits,'tool_attempts':tools.calls,'searches':tools.searches,'reads':tools.reads,
                                'duration_ms':int((time.monotonic()-began)*1000),'stop_reason':reason}
        archive.finish_step(step_id,status,int((time.monotonic()-began)*1000),report['usage']['agent_attempt'],
                            {'report':report,'raw_report':raw_final.model_dump() if raw_final else None},
                            (secrets.token_hex(8),reason) if reason else None)
        overall='completed' if status=='completed' else 'needs_configuration' if status=='not_configured' else 'partial'
        archive.save(run_id,status=overall,result=report)
        archive.event(run_id,'Agent调查结束：'+status)
