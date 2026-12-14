/** STEP 13：控制指令入库后仍交给原队列，浏览器不会自己执行模型。 */
import {useState} from 'react';
import {api,errorText} from '../api';
import type {Run} from '../shared/contracts';
import {isRunning} from '../shared/contracts';
import {Notice} from './Presentation';
export function InvestigationControl({run,onChange}:{run:Run;onChange?:()=>void}){
 const [text,setText]=useState(''),[source,setSource]=useState('用户补充'),[approve,setApprove]=useState(false),[busy,setBusy]=useState(false),[message,setMessage]=useState(''),[error,setError]=useState('');
 if(run.versions?.mode!=='langgraph')return null;
 const waiting=['paused','interrupted'].includes(run.status),active=isRunning(run.status);
 if(!waiting&&!active)return null;
 async function act(action:'pause'|'stop'|'resume'){
  if(action==='stop'&&!confirm('停止这份调查？已有材料和调用记录保留，已经产生的费用不会退回。'))return;
  if(action==='resume'&&approve&&!confirm('结果不确定的外部请求可能重新发送并计费，确认继续？'))return;
  setBusy(true);setError('');try{await api(`/runs/${run.id}/control`,'POST',{action,text:action==='resume'?text:'',source,allow_uncertain_retry:action==='resume'&&approve});setMessage(action==='resume'?'已提交继续请求。':'指令已提交，将在安全位置处理。');if(action==='resume'){setText('');setApprove(false);}onChange?.();}catch(e){setError(errorText(e));}finally{setBusy(false);}
 }
 return <div className="investigation-control">{message&&<Notice>{message}</Notice>}{error&&<Notice error>{error}</Notice>}{waiting?<><h3>{run.status==='paused'?'调查已暂停':'调查已中断，保存位置仍在'}</h3><p>{run.result.workflow?.question||'可以从保存位置继续；已保存成功的调用会复用结果。'}</p><label>补充材料（可选）<textarea value={text} maxLength={12000} onChange={e=>setText(e.target.value)} placeholder="例如讲师全名、课程目录或注明出处的字幕"/></label><label>材料出处<input value={source} maxLength={300} onChange={e=>setSource(e.target.value)}/></label>{run.status==='interrupted'&&<label className="check-label"><input type="checkbox" checked={approve} onChange={e=>setApprove(e.target.checked)}/>允许重新请求上次结果不确定的外部调用（可能再次计费）</label>}<div className="actions"><button className="primary" disabled={busy} onClick={()=>void act('resume')}>从保存位置继续</button><button className="danger-quiet" disabled={busy} onClick={()=>void act('stop')}>停止调查</button></div><p className="helper">补充材料另存版本，不改最初快照；继续不新扣每日调查次数，仍受原预算限制。</p></>:<div className="actions"><button disabled={busy} onClick={()=>void act('pause')}>暂停调查</button><button className="danger-quiet" disabled={busy} onClick={()=>void act('stop')}>停止调查</button></div>}</div>;
}
