import {useEffect,useRef,useState} from 'react';
import {api,errorText} from '../api';
// STEP 2旧写法：import {isCapture,type Capture,type CaptureMessage} from '../shared/contracts';
import {isCapture,type Capture,type CaptureMessage,type RunCreated} from '../shared/contracts';

/** ref保存当前请求身份，state负责界面；收到相同采集响应两次也只提交一次。 */
export function useCapture(embedded:boolean,onCreated:(id:string)=>void){
  // state改变会更新界面；ref.current改变不会重绘，适合保存异步消息的当前身份。
  // capture是预览材料；pending是等待采集；submitting是已经开始POST。
  const [capture,setCapture]=useState<Capture|null>(null),[pending,setPending]=useState(false),[submitting,setSubmitting]=useState(false),[error,setError]=useState('');
  const current=useRef<Capture|null>(null),request=useRef(''),timer=useRef<ReturnType<typeof setTimeout>|undefined>(undefined),alive=useRef(true),creating=useRef(false);
  // STEP 4：同一次提交的键和材料一起保留。网络断开时只允许用户明确重发同一份快照。
  const submission=useRef<{key:string;payload:Capture}|null>(null);
  const [canResubmit,setCanResubmit]=useState(false);
  // 回调存在ref中，监听器始终调用最新回调，无需每次渲染重复注册监听。
  const created=useRef(onCreated);created.current=onCreated;
  // 取消的是“等待采集”，不取消已经提交到后端的调查。
  function cancel(){clearTimeout(timer.current);request.current='';setPending(false);}
  useEffect(()=>{
    alive.current=true;
    function receive(e:MessageEvent<unknown>){
      // 页面消息属于外部输入：同时检查来源窗口、域名、类型和必要字段。
      if(!embedded||e.source!==window.parent||e.origin!=='https://www.bilibili.com'||!e.data||typeof e.data!=='object')return;
      const message=e.data as Partial<CaptureMessage>;if(message.type!=='COURSELENS_CAPTURE'||!isCapture(message.data))return;
      const d=message.data;
      if(message.intent==='cancel')cancel();
      // 两处编号必须都对应当前点击；迟到或重复回传不能自动付费提交。
      if(message.intent==='analyze'&&(!request.current||message.request_id!==request.current||d.collection?.request_id!==request.current))return;
      if(request.current&&current.current?.key!==d.key)cancel();
      // ...d复制对象；同视频的新预览仍保留用户手动补充，不被后台更新抹掉。
      const next={...d,supplement:current.current?.url===d.url?current.current.supplement:d.supplement||''};
      current.current=next;setCapture(next);
      if(message.intent==='analyze'&&request.current&&!creating.current){
        cancel();creating.current=true;setSubmitting(true);setError('');
        // 提交快照与后续页面预览更新分离；失败不自动重发POST。
        // STEP 2旧写法：api<{id:string}>(...)。现在使用与FastAPI RunCreated对应的统一类型。
        submission.current={key:crypto.randomUUID(),payload:structuredClone(next)};
        void submitSnapshot();
      }
    }
    window.addEventListener('message',receive);
    if(embedded)window.parent.postMessage({type:'COURSELENS_READY'},'https://www.bilibili.com');
    return()=>{alive.current=false;clearTimeout(timer.current);request.current='';window.removeEventListener('message',receive);};
  },[embedded]);
  async function submitSnapshot(){
    const snapshot=submission.current;if(!snapshot)return;
    setCanResubmit(false);
    try{const result=await api<RunCreated>('/runs','POST',snapshot.payload,snapshot.key);if(alive.current){created.current(result.id);setError('');submission.current=null;}}
    catch(e){if(alive.current){setError(errorText(e));setCanResubmit(true);}}
    finally{creating.current=false;if(alive.current)setSubmitting(false);}
  }
  function resubmit(){if(creating.current||!submission.current)return;creating.current=true;setSubmitting(true);void submitSnapshot();}
  function analyze(){
    // UI按钮点击入口：生成编号，通知content刷新材料，而不是立刻发POST。
    if(!current.current||request.current||creating.current)return;
    const id=crypto.randomUUID();request.current=id;setPending(true);setError('');
    window.parent.postMessage({type:'COURSELENS_ANALYZE',request_id:id,page_key:current.current.key},'https://www.bilibili.com');
    timer.current=setTimeout(()=>{if(request.current===id){cancel();setError('采集超时，请刷新视频页后重试。');}},32000);
  }
  function refresh(){cancel();window.parent.postMessage({type:'COURSELENS_RECAPTURE'},'https://www.bilibili.com');}
  // 受控textarea调用它；创建新对象才能让React观察到变更并更新界面。
  function supplement(value:string){if(current.current){current.current={...current.current,supplement:value};setCapture(current.current);}}
  return {capture,pending,submitting,error,analyze,refresh,supplement,canResubmit,resubmit};
}
