/** STEP 10：三功能报告的新增区域。只展示服务器已校验的结果，不在前端重新推断事实。
 * citation通过ID寻找实际原文；拿不到原文时明确提示，而不是把解释当成证据。
 */
import {useEffect,useState} from 'react';
import {api,errorText} from '../api';
import type {Run,AgentTrace} from '../shared/contracts';
import {EvidenceReference} from './EvidenceReference';
import {Badge,EmptyState,Notice,UsageSummary,record,numberText,dateText,durationText,statusLabels,toolLabels,kindLabels} from './Presentation';

const verdicts:Record<string,string>={supported:'公开依据支持',contradicted:'存在矛盾',insufficient_evidence:'证据不足',aligned:'已采集内容相符',not_covered:'已采集内容未覆盖',matched:'对象已建立对应',ambiguous:'同名或对象有歧义',not_established:'尚未建立对象关联'};
const statuses:Record<string,string>={completed:'本项已完成',not_applicable:'本次未定位到相应声明',insufficient_evidence:'证据不足',budget_exhausted:'达到调查预算',tool_failed:'工具未成功',not_assessed:'尚未判断'};
const sourceRoles:Record<string,string>={institution_official:'机构官方资料',authorization_issuer:'授权方资料',self_claim:'个人自述',third_party:'第三方转述',unknown:'尚未确定'};

function SourceLink({url,children}:{url:string;children:React.ReactNode}){
 try{const u=new URL(url);if(['http:','https:'].includes(u.protocol))return <a href={u.href} target="_blank" rel="noopener noreferrer">{children}</a>;}catch{/* 历史地址不合规则按文本展示。 */}
 return <span>{children}</span>;
}

export function InvestigationSection({run,section}:{run:Run;section:'identity'|'title'}){
 const result=run.result.agent_results;
 if(!result)return <p>这份历史报告没有此项结果；旧报告仍按原版本保留。</p>;
 if(section==='identity'){
  const identity=result.identity;
  return <div><Badge>{statuses[identity.status]||identity.status}</Badge><p className="conclusion-text">{identity.summary}</p>
   {identity.claims.map((claim,index)=><article key={index}><h4>{claim.claim}</h4><strong>{verdicts[claim.verdict]||claim.verdict}</strong><p>{claim.summary}</p>
    <p className="muted">对象关联：{verdicts[claim.entity_match]||claim.entity_match}；来源判断：{sourceRoles[claim.source_role]||claim.source_role}</p>
    <EvidenceReference id={claim.claim_citation.evidence_id} quote={claim.claim_citation.quote} purpose="视频中的身份声明" run={run}/>{claim.citations.map((citation,i)=><EvidenceReference key={i} id={citation.evidence_id} quote={citation.quote} purpose={citation.relation==='contradicts'?'与该声明矛盾的材料':'用于核对该声明的材料'} run={run}/>)}</article>)}
   {identity.limitations.map((text,i)=><p className="muted" key={i}>{text}</p>)}
  </div>;
 }
 const title=result.title_analysis,c=run.result.coverage;
 return <div><Badge>{statuses[title.status]||title.status}</Badge><p className="conclusion-text">{title.summary}</p>
  {c&&<p className="muted">第{c.part}P：字幕{c.subtitle_segments}段，实际片段时长合计{c.covered_seconds}秒；{c.sampled?'经过采样':'按本次取得材料'}。视频总时长未知，不能宣称整片或整套课程已核对。</p>}
  {title.comparisons.map((item,i)=><article key={i}><h4>{item.promise}</h4><strong>{verdicts[item.verdict]||item.verdict}</strong><p>{item.summary}</p><EvidenceReference id={item.title_citation.evidence_id} quote={item.title_citation.quote} purpose="标题中的具体承诺" run={run}/>{item.citations.map((citation,index)=><EvidenceReference key={index} id={citation.evidence_id} quote={citation.quote} purpose="与这项承诺对照的内容" run={run}/>)}</article>)}
  {title.limitations.map((text,i)=><p className="muted" key={i}>{text}</p>)}
 </div>;
}

// STEP 11：参数转为任务描述。保留结构化数据供完整导出，界面无需读JSON。
export function describeRequest(name:string,value:unknown){
 const p=record(value),words=Array.isArray(p.terms)?p.terms.filter(v=>typeof v==='string').join('、'):'';
 if(name==='get_materials')return '先查看标题、简介、评论和字幕的可用情况，决定还需要调查什么。';
 if(name==='search_materials')return `在已采集材料中查找${words?'“'+words+'”':'相关原句'}，并读取相邻上下文。`;
 if(name==='search_sources')return `搜索：${String(p.query||'公开来源')}。${typeof p.purpose==='string'?'目的：'+p.purpose:''}`;
 if(name==='read_source')return `读取已发现的候选网页${typeof p.offset==='number'&&p.offset>0?'，从第 '+p.offset+' 字继续':''}，保留原文用于核对。`;
 return p.final_only?'根据已取得的依据整理三项结论。':`第 ${typeof p.round==='number'?p.round:'—'} 轮：模型决定下一步调查，或整理报告。`;
}
export function AgentExecutionTrace({run}:{run:Run}){
 const [trace,setTrace]=useState<AgentTrace|null>(null),[error,setError]=useState('');
 // 跟随父级已有轮询刷新；这里仅GET，不会因为打开执行记录再次调用工具或模型。
 useEffect(()=>{if(!run.result.agent_results)return;let alive=true;
  void api<AgentTrace>(`/runs/${run.id}/trace`).then(value=>{if(alive){setTrace(value);setError('');}}).catch(e=>{if(alive)setError(errorText(e));});
  return()=>{alive=false;};
 },[run]);
 if(!run.result.agent_results)return null;
 return <div className="execution-details">{error&&<Notice error>{error}</Notice>}
  <h3>调用过程与用量</h3>
  <p className="helper">这里展示实际执行过的动作。查找本地材料不消耗模型 Token；模型判断和外部搜索可能计费。</p>
  <UsageSummary usage={run.result.usage}/>
  {!trace&&!error&&<p role="status">正在读取执行记录…</p>}
  {trace&&!trace.calls.length&&<EmptyState title="还没有执行步骤">任务启动后会在这里展示。</EmptyState>}
  <details className="disclosure"><summary>查看逐步调查记录 <span>{trace?`${trace.calls.length} 个步骤`:'读取中'}</span></summary><ol className="timeline">{trace?.calls.map(call=>{
   const u=record(call.usage),summary=call.result_summary,failed=['failed','error','not_configured','interrupted','repeated'].includes(call.status);
   return <li key={call.id}><div className="section-heading"><strong>{call.kind==='model'?'模型分析':toolLabels[call.name]||'调查工具'}</strong><Badge tone={failed?'warning':['completed','ok','cached'].includes(call.status)?'success':'neutral'}>{statusLabels[call.status]||'状态待确认'}</Badge></div>
    <p>{describeRequest(call.name,call.request)}</p>
    {summary&&(summary.evidence_count>0||summary.candidate_count>0)&&<div className="inline-badges">{summary.evidence_count>0&&<Badge>取得 {summary.evidence_count} 条材料片段</Badge>}{summary.candidate_count>0&&<Badge>找到 {summary.candidate_count} 个候选来源</Badge>}{summary.truncated&&<Badge>只返回相关片段</Badge>}</div>}
    {failed&&<p className="warning-text">{call.error_code==='invalid_arguments'?'模型提出的工具参数不符合要求，本次没有执行；系统已把具体要求返回模型，供其在剩余次数内修正。':call.error_code==='search_disabled'?'外部搜索已在后端关闭。':call.status==='repeated'?'相同查询已处理，停止重复请求以节省次数。':call.status==='not_configured'?'尚未配置模型密钥，请检查后端设置。':'此步骤没有成功，已保留之前取得的材料。'}{call.error_code&&<small> 排查编号：{call.error_code}</small>}</p>}
    <div className="trace-meta"><span>{durationText(call.duration_ms)}</span>{call.kind==='model'?<span>{call.name}</span>:<span>第 {call.attempt} 次尝试</span>}{Object.keys(u).length>0?<span>输入 {numberText(u.prompt_tokens??u.input_tokens)} / 输出 {numberText(u.completion_tokens??u.output_tokens)} Token</span>:<span>{call.kind==='tool'&&call.name!=='search_sources'?'本地处理，无模型用量':call.status==='cached'?'复用结果，无新增请求':'供应商未返回用量'}</span>}</div>
   </li>;
  })}</ol></details>
  <h4>已读取的网页</h4>{!trace?.documents.length?<p className="helper">本次尚未保存网页正文。仅搜索到链接时，不会记作已读网页。</p>:trace.documents.map(doc=><div className="compact-card" key={doc.id}><SourceLink url={doc.final_url}>{doc.title||'公开来源网页'}</SourceLink><p className="helper">读取于 {dateText(doc.fetched_at)} · {doc.truncated?'保存了限定长度的正文':'正文已保存'}</p></div>)}
  <p className="helper">原始参数、模型回答和网页正文可在本页的“阅读与导出”中下载。</p>
 </div>;
}
