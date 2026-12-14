/** 扩展后台代理：不是Python后台。界面通过消息调用它，再由它fetch本地API。
 * 模型密钥不在这里；只从chrome.storage取得本地连接口令。
 */
import type {RuntimeRequest} from './shared/contracts';
import {SSEParser} from './shared/sse';
// reply回传结果；末尾return true保持异步消息通道，直到fetch完成再回复。
chrome.runtime.onMessage.addListener((message:RuntimeRequest,sender,reply)=>{
  if(sender.id!==chrome.runtime.id)return;
  if(message.type==='OPEN_REPORT' && /^[a-f0-9]{24}$/.test(message.id)){
    chrome.tabs.create({url:chrome.runtime.getURL('index.html')+'?report='+message.id}); reply({ok:true});return;
  }
  if(message.type!=='API')return;
  if(!sender.url?.startsWith(chrome.runtime.getURL(''))) {reply({error:'不允许的调用来源'});return;}
  const path=String(message.path);
  // STEP 5/6：只允许明确路径和查询字段。URLSearchParams负责解析，不把任意URL代理给后端。
  // STEP 12：解析失败也回复可读错误，不能让消息通道无响应。
  let url:URL;try{url=new URL('http://127.0.0.1:8765'+path);}catch{reply({error:'请求地址格式不正确，请重新加载扩展后重试。'});return;}
  const allowed=/^\/(config\/status|runs(?:\/[a-f0-9]{24}(?:\/(?:steps|retry|reviews|export|trace|control))?)?|categories(?:\/(?:statistics|[0-9]+))?)$/;
  const queryKeys=['page','page_size','q','category_id','status','verdict','favorite','video_url','match_mode'];
  if(url.origin!=='http://127.0.0.1:8765'||!allowed.test(url.pathname)||[...url.searchParams.keys()].some(key=>!queryKeys.includes(key))){reply({error:'此请求不在当前扩展支持范围内。请重新加载扩展并刷新视频页；历史报告不会被删除。'});return;}
  const method=message.method||'GET';
  const routes:Record<string,string[]>={GET:['/config/status','/runs','/categories','/categories/statistics']};
  const valid=method==='GET'?(routes.GET.includes(url.pathname)||/^\/runs\/[a-f0-9]{24}(?:\/(steps|reviews|export|trace))?$/.test(url.pathname)):
    method==='POST'?['/runs','/categories'].includes(url.pathname)||/^\/runs\/[a-f0-9]{24}\/(retry|reviews|control)$/.test(url.pathname):
    (method==='PATCH'||method==='DELETE')&&/^\/(runs\/[a-f0-9]{24}|categories\/[0-9]+)$/.test(url.pathname);
  if(!valid){reply({error:'不允许的接口方法'});return;}
  (async()=>{
    try{
      const {localToken=''}=await chrome.storage.local.get('localToken');
      const response=await fetch(url.href,{method,
        headers:{'Content-Type':'application/json','X-CourseLens-Token':localToken,...(message.idempotencyKey?{'Idempotency-Key':message.idempotencyKey}:{})},
        body:['POST','PATCH'].includes(method)?JSON.stringify(message.body):undefined,signal:AbortSignal.timeout(15000)});
      const data=await response.json();
      reply(response.ok?{data}:{status:response.status,error:typeof data.detail==='string'?data.detail:'输入格式不正确，请检查材料长度和视频地址'});
    }catch{reply({error:'无法连接本地后端，请先运行启动脚本。'});}
  })();return true;
});

/** SSE使用长连接Port，不把无限流塞进一次性sendMessage。断开只取消订阅，不取消调查。 */
chrome.runtime.onConnect.addListener(port=>{
 if(port.name!=='courselens-events'||port.sender?.id!==chrome.runtime.id||!port.sender.url?.startsWith(chrome.runtime.getURL(''))){port.disconnect();return;}
 let controller:AbortController|null=null,closed=false;
 const send=(data:unknown)=>{if(!closed)try{port.postMessage(data);}catch{controller?.abort();}};
 port.onDisconnect.addListener(()=>{closed=true;controller?.abort();});
 port.onMessage.addListener((message:{runId?:string;after?:number})=>{
  if(!/^[a-f0-9]{24}$/.test(message.runId||'')||!Number.isSafeInteger(message.after)||message.after!<0){send({type:'error',error:'进度订阅参数不正确。'});return;}
  controller?.abort();const active=new AbortController();controller=active;
  const deliver=(data:unknown)=>{if(controller===active&&!active.signal.aborted)send(data);};
  void (async()=>{try{
   const {localToken=''}=await chrome.storage.local.get('localToken');
   const response=await fetch(`http://127.0.0.1:8765/runs/${message.runId}/events`,{headers:{'X-CourseLens-Token':localToken,'Last-Event-ID':String(message.after)},signal:active.signal});
   if(!response.ok)throw new Error(response.status===401?'本地口令失效，请到设置中更新。':`进度连接未成功（${response.status}），已使用查询兜底。`);
   if(!response.body)throw new Error('浏览器未提供进度流');
   deliver({type:'connected'});const decoder=new TextDecoder(),parser=new SSEParser(frame=>deliver({type:'event',frame}),()=>deliver({type:'heartbeat'}));
   const reader=response.body.getReader();
   try{while(true){const {done,value}=await reader.read();if(done)break;parser.feed(decoder.decode(value,{stream:true}));}parser.feed(decoder.decode());}
   finally{reader.releaseLock();}
   deliver({type:'closed'});
  }catch(e){deliver({type:'error',error:e instanceof Error?e.message:'实时进度暂时断开，使用查询兜底。'});}})();
 });
});
