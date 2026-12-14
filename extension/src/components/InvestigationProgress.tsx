/** STEP 13：进度是只读事件的中文投影，不把供应商JSON直接展示给用户。 */
import type {Run,ProgressEvent} from '../shared/contracts';
import {Badge,toolLabels,statusLabels} from './Presentation';
import {isRunning} from '../shared/contracts';
export function InvestigationProgress({run,events,connection}:{run:Run;events:ProgressEvent[];connection:string}){
 if(!isRunning(run.status))return null;
 const last=events.at(-1),data=last?.data||{},name=String(data.name||'');
 let message=last?.message||'任务已进入执行队列，请稍候。';
 if(last?.type==='call_started')message=data.kind==='model'?'模型正在选择下一步或整理结论…':`正在${toolLabels[name]||'执行调查工具'}…`;
 if(last?.type==='call_finished')message=`${data.kind==='model'?'模型分析':toolLabels[name]||'调查工具'}：${statusLabels[String(data.status)]||'已记录'}`;
 return <div className="live-progress" role="status" aria-live="polite"><div className="section-heading"><strong>{message}</strong><Badge tone={connection==='live'?'success':'neutral'}>{connection==='live'?'实时进度':connection==='connecting'?'正在连接进度':'定时查询兜底'}</Badge></div><p className="helper">关闭页面不会取消调查。暂停或停止将在当前调用结束后生效。</p></div>;
}
