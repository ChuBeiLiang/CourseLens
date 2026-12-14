/** STEP 12：运行、导出和移除都放在独立工作区，不夹在人工复核表单里。
 * GET步骤/日志不调用模型；只有用户明确点击重试才可能产生新的模型费用。
 */
import {useEffect,useState} from 'react';
import {api,errorText} from '../api';
import type {Run,Step} from '../shared/contracts';
import {AgentExecutionTrace} from './InvestigationSections';
import {Badge,Notice,UsageSummary,durationText,statusLabels,toolLabels} from './Presentation';
export function ReportManagement({run,onRetry,onRemove}:{run:Run;onRetry?:()=>void;onRemove?:()=>void}){
 const [steps,setSteps]=useState<Step[]>([]),[error,setError]=useState(''),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
 useEffect(()=>{let alive=true;void api<Step[]>(`/runs/${run.id}/steps`).then(s=>{if(alive)setSteps(s);}).catch(e=>{if(alive)setError(errorText(e));});return()=>{alive=false;};},[run.id,run.status]);
 async function action(fn:()=>Promise<void>){setBusy(true);setError('');setMessage('');try{await fn();}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 async function download(){const data=await api(`/runs/${run.id}/export`);const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download=`courselens-${run.id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);setMessage('已导出完整数据，可用于备份或开发排查。');}
 return <div className="management-workspace"><p className="workspace-intro">想了解调查是否完成、用了多少 Token，或需要下载报告时，再查看这里。</p>{error&&<Notice error>{error}</Notice>}{message&&<Notice>{message}</Notice>}
  <section className="management-card"><h3>调查运行状态</h3><p className="helper">调查运行与人工复核相互独立；成功完成的阶段不能重复重试。</p>{!steps.length&&<p className="helper">正在读取阶段状态…</p>}{steps.map(s=><div className="compact-card" key={s.id}><div className="section-heading"><strong>{toolLabels[s.name]||'调查阶段'} · 第 {s.attempt} 次</strong><Badge>{statusLabels[s.status]||'状态待确认'}</Badge></div><p className="helper">执行耗时 {durationText(s.duration_ms)}</p>{run.versions?.mode!=='langgraph'&&!steps.some(t=>t.name===s.name&&t.attempt>s.attempt)&&['failed','interrupted','not_configured','budget_exhausted'].includes(s.status)&&<button disabled={busy} onClick={()=>{if(confirm('重新执行可能产生模型或搜索费用，之前的尝试仍保留。继续吗？'))void action(async()=>{await api(`/runs/${run.id}/retry`,'POST',{stage:s.name});setMessage('已重新排队。');onRetry?.();});}}>重新执行未完成的调查</button>}</div>)}<p className="helper">使用模型：{run.versions?.model||'历史记录未标注'} · 排队等待：{durationText(run.queue_ms)}</p>
   {run.result.agent_results?<AgentExecutionTrace run={run}/>:<UsageSummary usage={run.result.usage}/>}
  </section>
  <section className="management-card"><h3>阅读与导出</h3><p className="helper">日常阅读用独立报告页。完整数据文件包含材料、版本和复核记录，用于备份或开发排查。</p><div className="actions"><button onClick={()=>void action(async()=>{await chrome.runtime.sendMessage({type:'OPEN_REPORT',id:run.id});})}>在新标签页阅读</button><button disabled={busy} onClick={()=>void action(download)}>下载完整数据（JSON）</button></div></section>
  <section className="management-card danger-zone"><h3>移出历史记录</h3><p className="helper">仅从历史列表隐藏这条已结束的调查，数据库保留原始数据，不退还调查额度。</p><button className="danger-quiet" disabled={busy||['queued','running'].includes(run.status)} onClick={()=>{if(confirm('从历史列表移除此记录？原始数据保留在数据库中，不退还调查额度。'))void action(async()=>{await api(`/runs/${run.id}`,'DELETE');onRemove?.();});}}>移出历史记录</button></section>
 </div>;
}
