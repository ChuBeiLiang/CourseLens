/** STEP 12：报告分为“调查结果 / 我的记录 / 运行与导出”三个工作区。
 * 结果页签只控制有边框的结果面板，不再让收藏、复核和执行日志混在页签下方。
 */
import {useId,useState,type KeyboardEvent} from 'react';
import {ArchiveControls} from './ArchiveControls';
import {ReportManagement} from './ReportManagement';
import {InvestigationSection} from './InvestigationSections';
import {EvidenceReference,SafeLink} from './EvidenceReference';
import {Coverage,formatTime} from './Materials';
import {Badge,EmptyState,Notice} from './Presentation';
import {states,isRunning,type Run} from '../shared/contracts';

export type ResultTab='marketing'|'identity'|'title'|'sources'|'scope';
const resultInfo:Record<ResultTab,{title:string;description:string}>={
 marketing:{title:'营销与宣传',description:'先看总体结论，再逐条查看线索、解释和原文。'},
 identity:{title:'身份声明核对',description:'核对任职、资质和授权声明，查看对应的公开依据。'},
 title:{title:'标题与内容',description:'逐项对照标题承诺与本次取得的内容。'},
 sources:{title:'来源候选',description:'区分搜索发现的链接和实际读过的网页。'},
 scope:{title:'材料与限制',description:'查看本次读到了什么，以及哪些内容仍无法确认。'}
};
// 标准tab键盘操作：方向键移动焦点并激活页签，Tab进入其面板；鼠标同样可用。
function moveTab(e:KeyboardEvent<HTMLDivElement>){
 const tabs=Array.from(e.currentTarget.querySelectorAll<HTMLButtonElement>('[role=tab]')),index=tabs.indexOf(document.activeElement as HTMLButtonElement);
 let next=index;if(e.key==='ArrowRight')next=(index+1)%tabs.length;else if(e.key==='ArrowLeft')next=(index-1+tabs.length)%tabs.length;else if(e.key==='Home')next=0;else if(e.key==='End')next=tabs.length-1;else return;
 e.preventDefault();tabs[next]?.focus();tabs[next]?.click();
}
export function ReportView({run,currentUrl,onRefresh}:{run:Run;currentUrl?:string;onRefresh?:()=>void}){
 const [view,setView]=useState('results'),[tab,setTab]=useState<ResultTab>('marketing'),[removed,setRemoved]=useState(false),[opened,setOpened]=useState({notes:false,execution:false}),prefix=useId();
 // 第一次进入才加载个人记录/运行详情；之后用hidden保留表单，切回结果核对原文不会丢草稿。
 function selectView(key:string){setView(key);if(key==='notes'||key==='execution')setOpened(old=>({...old,[key]:true}));}
 const tabs:ResultTab[]=run.result.agent_results?['marketing','identity','title','sources','scope']:['marketing','sources','scope'];
 const views=[['results','调查结果','阅读结论和依据'],['notes','我的记录','收藏、备注与复核'],['execution','运行与导出','查看用量、重试或备份']];
 if(removed)return <section><Notice>这条调查已从历史列表移除。点击顶部“历史记录”可查看其他报告。</Notice></section>;
 return <section className="report-section"><div className="section-heading"><p className="eyebrow">调查报告</p><Badge tone={run.status==='completed'?'success':'neutral'}>{states[run.status]||run.status}</Badge></div><h2 className="report-title">{run.payload.title}</h2>
  {currentUrl&&currentUrl!==run.payload.url&&<p className="warning">这份报告来自先前打开的视频。</p>}
  <div className="workspace-tabs" role="tablist" aria-label="报告工作区" onKeyDown={moveTab}>{views.map(([key,label,hint])=><button key={key} id={`${prefix}-view-${key}`} role="tab" aria-selected={view===key} aria-controls={`${prefix}-workspace-${key}`} tabIndex={view===key?0:-1} className={view===key?'active':''} onClick={()=>selectView(key)}><strong>{label}</strong><small>{hint}</small></button>)}</div>
  <div id={`${prefix}-workspace-results`} hidden={view!=='results'} role="tabpanel" aria-labelledby={`${prefix}-view-results`} tabIndex={0} className="workspace-content">
   <div className="result-tabs connected-tabs" role="tablist" aria-label="调查结果类型" onKeyDown={moveTab}>{tabs.map(key=><button role="tab" id={`${prefix}-${key}`} aria-selected={tab===key} aria-controls={`${prefix}-result`} tabIndex={tab===key?0:-1} className={tab===key?'active':''} key={key} onClick={()=>setTab(key)}>{resultInfo[key].title}</button>)}</div>
    <div className="result-panel" role="tabpanel" id={`${prefix}-result`} aria-labelledby={`${prefix}-${tab}`} tabIndex={0}><div className="result-panel-heading"><p className="eyebrow">当前结果</p><h3>{resultInfo[tab].title}</h3><p>{resultInfo[tab].description}</p></div><ResultPanel run={run} tab={tab}/><p className="panel-end">以上为「{resultInfo[tab].title}」的全部内容</p></div>
  </div>
  {opened.notes&&<div id={`${prefix}-workspace-notes`} hidden={view!=='notes'} role="tabpanel" aria-labelledby={`${prefix}-view-notes`} tabIndex={0} className="workspace-content"><ArchiveControls run={run}/></div>}
  {opened.execution&&<div id={`${prefix}-workspace-execution`} hidden={view!=='execution'} role="tabpanel" aria-labelledby={`${prefix}-view-execution`} tabIndex={0} className="workspace-content"><ReportManagement run={run} onRetry={onRefresh} onRemove={()=>setRemoved(true)}/></div>}
 </section>;
}

/** 纯展示：输入tab只输出这一类内容，方便核对页面归属，不执行网络请求。 */
export function ResultPanel({run,tab}:{run:Run;tab:ResultTab}){
 const r=run.result||{},findings=r.findings||[],sources=r.sources||[],ps=r.provider_status||{};
 if(tab==='identity'||tab==='title')return <InvestigationSection run={run} section={tab}/>;
 if(tab==='sources')return <><p className="helper">候选链接帮助定位资料，尚未读取正文的链接不能直接证明身份或搬运。</p>{!sources.length?<EmptyState title={ps.search==='failed'?'本次来源搜索未成功':'本次没有保存来源候选'}>没有候选不代表不存在相关来源；是否执行过搜索可在“运行与导出”查看。</EmptyState>:sources.map(s=><article key={s.id}><Badge tone={s.read_status==='fetched'?'success':'neutral'}>{s.read_status==='fetched'?'已读取正文':'只发现链接'}</Badge><h4><SafeLink url={s.url}>{s.title}</SafeLink></h4>{s.note&&<p className="helper">{s.note}</p>}</article>)}</>;
 if(tab==='scope')return <><h4>本次采集的材料</h4><Coverage capture={run.payload}/>{!!r.limitations?.length&&<div className="scope-block"><h4>结论适用范围</h4><ul>{r.limitations.map((v,i)=><li key={i}>{v}</li>)}</ul></div>}
  {!!r.agent_results?.unresolved_questions.length&&<div className="scope-block"><h4>还需要补充或核实</h4><p className="helper">以下事项尚未证实，不等于视频已经存在这些问题。</p><ul>{r.agent_results.unresolved_questions.map((text,i)=><li key={i}>{text}</li>)}</ul></div>}
  {!!r.validation_warnings?.length&&<div className="scope-block"><h4>原文核对说明</h4>{r.validation_warnings.map((text,i)=><p className="helper" key={i}>{text.includes('无效引文或不当归属已排除')?'部分模型判断未找到对应原句，或无法确认属于UP主，因此未作为依据；采集原文没有删除。':text}</p>)}</div>}
  <SubtitleContext run={run}/></>;
 const labels:Record<string,string>={marketing_signals:'发现营销或宣传线索',no_clear_signals:'已采集材料中未见明确营销线索',insufficient_evidence:'材料或依据不足，暂不能判断',not_assessed:'尚未完成判断'};
 // 依据已经出现在具体线索中时，不在结论前重复展开一份E2/E3全文。
 const findingIds=new Set(findings.map(f=>f.evidence_id)),extraIds=[...new Set(r.assessment?.evidence_ids||[])].filter(id=>!findingIds.has(id));
 return <>{['failed','not_configured'].includes(ps.analysis)&&<p className="warning">本次模型判断未完成，请到“运行与导出”查看状态。</p>}{r.assessment?.validation_warning&&<p className="warning">{r.assessment.validation_warning}</p>}
  {r.assessment&&<div className="conclusion-box"><p className="eyebrow">总体结论</p><h4>{labels[r.assessment.verdict]||'判断待核查'}</h4><p>{r.assessment.summary}</p><p className="helper">仅覆盖本次采集材料；普通评论不等于 UP 主行为。</p></div>}
  <div className="section-heading findings-heading"><h4>具体线索与依据</h4><Badge>{findings.length} 条线索</Badge></div>
  {!findings.length&&<EmptyState title={isRunning(run.status)?'正在分析，请稍候':'没有可展示的具体线索'}>请结合总体结论和“材料与限制”阅读。</EmptyState>}
  {findings.map((f,i)=><article className="finding-card" key={i}><div className="section-heading"><h4>线索 {i+1} · {f.category}</h4><Badge>营销分析</Badge></div><p className="field-caption">为什么这样判断</p><p>{f.explanation}</p><EvidenceReference run={run} id={f.evidence_id} quote={f.quote} purpose={`线索 ${i+1} 的原文依据`}/>{f.method==='rule'&&<p className="helper">来自旧版关键词规则，请结合上下文核对。</p>}</article>)}
  {!!extraIds.length&&<div className="scope-block"><h4>支持总体结论的其他材料</h4>{extraIds.map(id=><EvidenceReference key={id} run={run} id={id} purpose="总体结论的补充依据"/>)}</div>}
 </>;
}

/** 字幕阅读属于“材料与限制”，不再漂在所有结论下方。 */
export function SubtitleContext({run}:{run:Run}){
 const [selected,setSelected]=useState(0),[query,setQuery]=useState('');
 const subs=run.payload.subtitles||[],indices=subs.map((row,index)=>({row,index})).filter(({row})=>!query.trim()||row.text.toLowerCase().includes(query.trim().toLowerCase()));
 const index=Math.min(selected,Math.max(0,subs.length-1));
 return <details className="disclosure"><summary>阅读字幕上下文 <span>{subs.length} 段</span></summary>{!subs.length?<EmptyState title="本次未取得字幕">在 B 站开启字幕后刷新材料；旧报告保留当时快照，新材料需要重新发起调查。</EmptyState>:<><label>查找字幕原句<input placeholder="输入字幕关键词" value={query} onChange={e=>{setQuery(e.target.value);const first=subs.findIndex(s=>s.text.toLowerCase().includes(e.target.value.toLowerCase()));if(first>=0)setSelected(first);}}/></label><label>选择阅读位置<select value={indices.some(item=>item.index===index)?index:''} onChange={e=>setSelected(Number(e.target.value))}>{!indices.length&&<option value="">没有匹配字幕</option>}{indices.map(({row,index:i})=><option key={i} value={i}>{formatTime(row.start)} · {row.text.slice(0,45)}</option>)}</select></label>{!indices.length?<EmptyState title="未找到匹配字幕">试试更短的关键词。</EmptyState>:<div className="subtitle-window">{subs.slice(Math.max(0,index-1),index+2).map((row,i)=><div className={Math.max(0,index-1)+i===index?'subtitle-row current':'subtitle-row'} key={`${row.start}-${i}`}><time>{formatTime(row.start)} – {formatTime(row.end)}</time><p>{row.text}</p></div>)}</div>}<p className="helper">高亮行为当前位置，前后各展示一段，仅辅助理解语境。</p></>}</details>;
}
