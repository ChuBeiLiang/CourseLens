/** STEP 13：SSE优先，GET兜底。连接/断线均不创建调查，不自动重发POST。
 * Effect清理只取消订阅，已提交的后台任务继续执行。事件ID只增不减，用于去重补读。
 */
import {useEffect,useState} from 'react';
import {api,errorText,retryable} from '../api';
import {isRunning,type Run,type ProgressEvent} from '../shared/contracts';
import type {SSEFrame} from '../shared/sse';
export function useRun(id:string,embedded:boolean){
 const [run,setRun]=useState<Run|null>(null),[error,setError]=useState(''),[queryPending,setQueryPending]=useState(false),[restart,setRestart]=useState(0);
 const [events,setEvents]=useState<ProgressEvent[]>([]),[connection,setConnection]=useState('idle');
 useEffect(()=>{
  if(!id){setRun(null);setQueryPending(false);setEvents([]);setConnection('idle');return;}
  let stopped=false,running=true,reading=false,live=false,failures=0,cursor=0,lastReceipt=0,port:chrome.runtime.Port|null=null;
  let timer:ReturnType<typeof setTimeout>|undefined,refreshTimer:ReturnType<typeof setTimeout>|undefined;
  setRun(old=>old?.id===id?old:null);setError('');setQueryPending(true);setEvents([]);setConnection('connecting');
  function closePort(){const old=port;port=null;live=false;old?.disconnect();}
  function schedule(delay:number){clearTimeout(timer);timer=setTimeout(()=>void read(),delay);}
  function connect(){
   if(stopped||port||!running)return;
   try{
    const active=chrome.runtime.connect({name:'courselens-events'});port=active;
    active.onMessage.addListener((message:{type:string;frame?:SSEFrame})=>{
     if(stopped||port!==active)return;
     lastReceipt=Date.now();
     if(message.type==='connected'||message.type==='heartbeat'){live=true;setConnection('live');return;}
     if(message.type==='event'&&message.frame){try{
      const value=JSON.parse(message.frame.data) as ProgressEvent;
      if(message.frame.event==='progress'&&value&&Number.isSafeInteger(value.id)&&value.id>cursor&&typeof value.message==='string'){
       cursor=value.id;setEvents(old=>[...old,value].slice(-80));
       if(!refreshTimer)refreshTimer=setTimeout(()=>{refreshTimer=undefined;void read();},1000);
      }
      if(message.frame.event==='snapshot')void read();
     }catch{/* 无效进度不能覆盖已保存报告，GET仍可恢复。 */}}
     if(message.type==='error'){closePort();setConnection('polling');schedule(1500);}
     if(message.type==='closed'){closePort();void read();}
    });
    active.onDisconnect.addListener(()=>{if(stopped||port!==active)return;port=null;live=false;setConnection('polling');schedule(1500);});
    active.postMessage({runId:id,after:cursor});
   }catch{port=null;live=false;setConnection('polling');}
  }
  async function read(){
   if(stopped)return;if(reading){schedule(150);return;}reading=true;
   try{
    const next=await api<Run>('/runs/'+id);if(stopped)return;
    failures=0;setRun(next);setError('');running=isRunning(next.status);setQueryPending(running);
    if(embedded)window.parent.postMessage({type:'COURSELENS_POSTURE',posture:running?'scanning':'presenting'},'https://www.bilibili.com');
    if(running){if(live&&Date.now()-lastReceipt>25000)closePort();connect();schedule(live?10000:1500);}else{closePort();clearTimeout(timer);setConnection('idle');}
   }catch(e){if(!stopped){failures++;setError('查询未成功，调查状态未改变。'+errorText(e));if(retryable(e)&&failures<=5)schedule(Math.min(15000,1000*2**failures));}}
   finally{reading=false;}
  }
  void read();return()=>{stopped=true;clearTimeout(timer);clearTimeout(refreshTimer);closePort();};
 },[id,embedded,restart]);
 return {run,error,queryPending,events,connection,resume:()=>setRestart(n=>n+1)};
}
