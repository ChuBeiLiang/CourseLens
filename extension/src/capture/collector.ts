/** 在B站页面的MAIN环境中运行；它不使用React，因为职责是观察网络而非渲染界面。
 * 原生fetch/XHR照常执行，复制其响应进行分析；观察失败不应阻断网页自己的请求。
 * 字幕只读取页面已提供的允许域名文件，额外请求credentials=omit，不转发登录凭据。
 */
import type {ObservedData} from '../shared/contracts';
interface TrackCandidate {url:string;label:string;priority:number}
interface BiliTrack {subtitle_url:string;lan_doc?:string;lan?:string}
interface SubtitleBody {body?:{content:string;from:number;to:number}[]}
interface Reply {content?:{message?:string};member?:{mid?:string|number};mid?:string|number;rpid?:string|number;replies?:Reply[]}
interface VideoData {bvid?:string;owner?:{mid?:string|number};subtitle?:{list?:BiliTrack[];subtitles?:BiliTrack[]}}
interface ApiPayload {code?:number;data?:{owner?:{mid?:string|number};upper?:{mid?:string|number;top?:Reply};top?:{upper?:Reply};top_replies?:Reply[];replies?:Reply[];subtitle?:{subtitles?:BiliTrack[]}}}
declare global {interface Window {__courseLensObserver?:boolean;__INITIAL_STATE__?:{videoData?:VideoData;p?:number}}}

(()=>{
 if(window.__courseLensObserver)return;
 window.__courseLensObserver=true;
 const routeKey=()=>location.pathname+location.search;
 // STEP 9：每个路由独立诊断；只记录计数和错误类别，不记录签名URL。
 const fresh=():ObservedData=>({comments:[],subtitles:[],subtitle_total:0,subtitle_status:'waiting',notes:[],subtitle_label:'',subtitle_method:'',subtitle_sampled:false,
  subtitle_diagnostics:{observer_version:'collector-v2',player_responses:0,track_count:0,attempted_tracks:0,text_track_count:0,initial_state_checked:false,read_errors:[]}});
 let collectRequest:string|null=null;
 const originalFetch=window.fetch;
 let key=routeKey(),generation=0,owner='',data=fresh(),loading=false,routeStarted=0,textTracksAllowed=true;
 let tracks=new Map<string,TrackCandidate>(),attempts=new Set<string>();
 const controllers=new Set<AbortController>();
 const diagnostics=()=>data.subtitle_diagnostics!;
 function readError(reason:string){
  const errors=diagnostics().read_errors;
  if(!errors.includes(reason)&&errors.length<8)errors.push(reason);
 }
 // 切视频/分P时清空材料，递增generation。旧异步请求ticket不再匹配，不能串入新视频。
 function reset(){
  if(key===routeKey())return;
  key=routeKey();generation++;owner='';data=fresh();tracks=new Map();attempts=new Set();loading=false;
  collectRequest=null;
  routeStarted=performance.now();textTracksAllowed=false;
  for(const controller of controllers)controller.abort();controllers.clear();
  window.postMessage({type:'COURSELENS_ROUTE_CHANGED',page_key:key},location.origin);
 }
 // 向隔离世界content广播；request_id关联当前采集操作，page_key关联视频路由。
 function send(){reset();window.postMessage({type:'COURSELENS_OBSERVED',page_key:key,request_id:collectRequest,data},location.origin);}
 function note(text:string){if(!data.notes.includes(text))data.notes.push(text);}
 // unknown表示尚未信任输入；返回true时TS才把它当成合法字符串继续处理。
 function subtitleURL(value:unknown):value is string{
  if(typeof value!=='string'||!value.trim())return false;
  try{const u=new URL(value,location.href);return u.protocol==='https:'&&!u.username&&!u.password&&
   (u.hostname.endsWith('.hdslb.com')||u.hostname==='hdslb.com'||u.hostname.endsWith('.bilibili.com'));}catch{return false;}
 }
 function subtitleResource(value:unknown):value is string{
  if(!subtitleURL(value))return false;
  const u=new URL(value,location.href);
  return tracks.has(u.href)||(/\.json$/i.test(u.pathname)&&/subtitle/i.test(u.hostname+u.pathname));
 }
 // 字幕JSON → 带时间/长度的文本数组；成功返回true，无法识别返回false。
 // 单条截断与轨道采样分别记录；降低采样数量时仍均匀覆盖结尾，而非只取前半段。
 function readBody(body:SubtitleBody,label?:string,method='page_response'){
  const rows=body?.body;if(!Array.isArray(rows))return false;
  const normalized=rows.filter(r=>r&&typeof r.content==='string'&&Number.isFinite(Number(r.from))&&Number.isFinite(Number(r.to)))
   .map(r=>{const full=Array.from(r.content.trim()),text=full.slice(0,600).join('');return {text,start:Number(r.from),end:Number(r.to),original_length:full.length,retained_length:Array.from(text).length,truncated:full.length>600};})
   .filter(r=>r.text&&r.start>=0&&r.end>=r.start);
  if(!normalized.length)return false;
  let count=Math.min(500,normalized.length),selected:typeof normalized=[];
  while(count>0){
   selected=Array.from({length:count},(_,i)=>normalized[count===1?0:Math.round(i*(normalized.length-1)/(count-1))]);
   const chars=selected.reduce((n,r)=>n+r.text.length,0);
   if(chars<=18000)break;
   count=Math.max(1,Math.min(count-1,Math.floor(count*18000/chars)));
  }
  data.subtitles=selected;data.subtitle_total=rows.length;data.subtitle_label=label||'页面字幕';
  data.subtitle_sampled=selected.length<normalized.length;
  data.subtitle_method=method;data.subtitle_status='ready';
  data.notes=data.notes.filter(n=>!n.startsWith('字幕'));
  if(selected.length<rows.length)note('字幕因长度限制或无效条目仅保留部分片段，不能代表完整讲课内容。');
  if(selected.some(r=>r.truncated))note('字幕存在单条文本截断，请查看各条原始及保留长度。');
  send();return true;
 }
 // 只登记合法URL并按中文优先排序；登记并不代表已经读到字幕。
 function rememberTracks(list?:BiliTrack[]){
  if(!Array.isArray(list))return;
  if(!list.length&&!tracks.size&&!data.subtitles.length&&!loading)data.subtitle_status='unavailable';
  for(const t of list){
   if(!t||!subtitleURL(t.subtitle_url)||tracks.size>=20)continue;
   const url=new URL(t.subtitle_url,location.href).href;
   if(tracks.has(url)&&t.lan_doc==='播放器已加载字幕')continue;
   tracks.set(url,{url,label:t.lan_doc||t.lan||'页面字幕',priority:/zh|中文|汉语/i.test((t.lan||'')+' '+(t.lan_doc||''))?0:1});
  }
  diagnostics().track_count=tracks.size;
 }
 // 一轮最多尝试3个轨道，每条8秒。finally清计时器；刷新操作可重新尝试失败地址。
 async function loadTracks(){
  // 定时补查也共享这一轮预算：最多3个地址，不因轮询而自动把20条轨道全部试一遍。
  if(loading||data.subtitles.length||attempts.size>=3)return;
  const candidates=[...tracks.values()].sort((a,b)=>a.priority-b.priority).filter(t=>!attempts.has(t.url)).slice(0,3-attempts.size);
  if(!candidates.length)return;
  loading=true;const ticket=generation;data.subtitle_status='loading';send();
  try{
   for(const track of candidates){
    reset();if(ticket!==generation||data.subtitles.length)return;
    attempts.add(track.url);
    diagnostics().attempted_tracks=attempts.size;
    const controller=new AbortController();controllers.add(controller);
    const timer=setTimeout(()=>controller.abort(),8000);
    let reason='network_or_cors';
    try{
     const response=await originalFetch.call(window,track.url,{credentials:'omit',signal:controller.signal});
     if(!response.ok){reason='http_'+response.status;throw Error('HTTP');}
     const text=await response.text();if(text.length>1500000){reason='response_too_large';throw Error('size');}
     reset();if(ticket!==generation||data.subtitles.length)return;
     reason='invalid_json';const body=JSON.parse(text);
     if(readBody(body,track.label,'subtitle_file'))return;
     readError('empty_or_invalid_body');
    }catch{
     // STEP 9旧实现catch{}吞掉原因；路由切换不算当前视频的下载错误。
     if(ticket===generation&&!data.subtitles.length)readError(controller.signal.aborted?'timeout':reason);
    }
    finally{clearTimeout(timer);controllers.delete(controller);}
   }
  }finally{
   reset();
   if(ticket===generation){
    loading=false;
    if(!data.subtitles.length){data.subtitle_status='failed';note('字幕文件暂未读到；可开启播放器CC字幕，再点击刷新材料重试。');}
    send();
   }
  }
 }
 // 把接口评论转成项目Comment；同文不同ID保留。账号一致只说明页面账号相同。
 function collectReply(reply:Reply,pinned=false){
  const text=reply?.content?.message;if(typeof text!=='string'||!text.trim())return;
  const author=String(reply.member?.mid||reply.mid||'');
  const commentId=String(reply.rpid||''),role=owner&&author===owner?'页面账号ID与UP一致':'普通评论，作者身份未核验';
  const full=Array.from(text),retained=full.slice(0,500).join('');
  if(data.comments.some(c=>commentId?c.comment_id===commentId:!c.comment_id&&c.text===retained&&c.role===role&&c.author_id===author))return;
  if(data.comments.length<30)data.comments.push({text:retained,role,
   author_id:author,comment_id:commentId,pinned,source:'page_response',original_length:full.length,retained_length:Array.from(retained).length,truncated:full.length>500});
  for(const child of (Array.isArray(reply.replies)?reply.replies:[]))collectReply(child,false);
 }
 // 响应分发入口：字幕正文、评论响应、播放器轨道元信息走不同分支。
 function accept(payload:ApiPayload & SubtitleBody,url:string){
  reset();
  if(subtitleResource(url)){
   if(!data.subtitles.length)readBody(payload,tracks.get(new URL(url,location.href).href)?.label,'player_response');
   return;
  }
  if(/\/x\/player\/(?:wbi\/)?v2/.test(url)){
   diagnostics().player_responses=Math.min(1000000,diagnostics().player_responses+1);
   if(!payload||payload.code!==0||!payload.data){readError('player_metadata_rejected');send();}
  }
  if(!payload||payload.code!==0||!payload.data)return;
  const d=payload.data;
  if(d.owner?.mid)owner=String(d.owner.mid);
  if(d.upper?.mid)owner=String(d.upper.mid);
  if(owner)for(const c of data.comments)if(c.author_id===owner)c.role='页面账号ID与UP一致';
  if(/\/x\/v2\/reply\//.test(url)){
   for(const x of [d.top?.upper,d.upper?.top,d.top_replies?.[0],d.top_replies?.[1]])if(x)collectReply(x,true);
   for(const x of (Array.isArray(d.replies)?d.replies:[]))collectReply(x,false);
  }
  if(/\/x\/player\/(?:wbi\/)?v2/.test(url)){rememberTracks(d.subtitle?.subtitles);loadTracks();}
  send();
 }
 function observed(url:unknown){
  if(subtitleResource(url))return true;
  if(typeof url!='string')return false;
  try{const u=new URL(url,location.href);return u.hostname==='api.bilibili.com'&&/^\/x\/(?:player\/(?:wbi\/)?v2|v2\/reply\/|web-interface\/view)/.test(u.pathname);}catch{return false;}
 }
 // ...args收集原调用参数，Parameters<typeof fetch>复用浏览器的参数类型。
 // clone读取副本，不消耗页面原响应；await前保存ticket，响应回来先检查是否过期。
 window.fetch=async function(...args:Parameters<typeof fetch>){
  reset();const url=typeof args[0]==='string'?args[0]:(args[0] instanceof URL?args[0].href:args[0]?.url),ticket=generation;
  const result=await originalFetch.apply(this,args);
  try{if(observed(url))result.clone().text().then(text=>{reset();if(ticket===generation&&text.length<1500000)accept(JSON.parse(text),url);}).catch(()=>{});}catch{}
  return result;
 };
 // WeakMap把XHR对象与请求URL关联，XHR释放后无需手工删除键。
 const open=XMLHttpRequest.prototype.open,sendXHR=XMLHttpRequest.prototype.send,requests=new WeakMap<XMLHttpRequest,string>();
 XMLHttpRequest.prototype.open=function(method:string,url:string|URL,async:boolean=true,username?:string|null,password?:string|null){reset();requests.set(this,String(url));return open.call(this,method,url,async,username,password);};
 XMLHttpRequest.prototype.send=function(...args:Parameters<XMLHttpRequest['send']>){
  reset();const url=requests.get(this)||'',ticket=generation;
  if(observed(url))this.addEventListener('load',()=>{
   try{reset();if(ticket!==generation)return;
    const payload=this.responseType==='json'?this.response:(this.responseText.length<1500000?JSON.parse(this.responseText):null);
    accept(payload,url);
   }catch{}
  },{once:true});
  return sendXHR.apply(this,args);
 };
 // 补查页面初始数据和video.textTracks；分P不明确时不沿用首P字幕。
 function initial(){
  reset();const s=window.__INITIAL_STATE__||{},v=s.videoData||{};
  const current=location.pathname.match(/\/video\/([^/]+)/)?.[1];
  const sameVideo=typeof v.bvid==='string'&&current&&v.bvid.toLowerCase()===current.toLowerCase();
  diagnostics().initial_state_checked=!!sameVideo;
  const part=Number(new URL(location.href).searchParams.get('p')||1);
  if(sameVideo){
   if(v.owner?.mid)owner=String(v.owner.mid);
   if(Number(s.p||1)===part)rememberTracks(v.subtitle?.list||v.subtitle?.subtitles);
  }
  if(!data.subtitles.length&&textTracksAllowed){
   const video=document.querySelector('video');
   diagnostics().text_track_count=Math.min(1000,video?.textTracks.length||0);
   for(const track of Array.from(video?.textTracks||[])){
    if(track.cues?.length&&readBody({body:Array.from(track.cues).map(c=>({content:(c as VTTCue).text,from:c.startTime,to:c.endTime}))},track.label||track.language,'text_track'))break;
   }
  }
  // STEP 9：轨道可能在首次采集之后才出现在初始数据中；登记后立即尝试，避免一直等用户刷新。
  if(tracks.size&&!loading&&!data.subtitles.length)void loadTracks();
 }
 // 轨道响应可能早于扩展采集：从当前路由已加载资源补找字幕地址，不主动调用播放器API。
 function recoverResources(){
  const entries=performance.getEntriesByType('resource').filter(e=>e.startTime>=routeStarted&&subtitleResource(e.name)).slice(-5);
  if(entries.length)rememberTracks(entries.map(e=>({subtitle_url:e.name,lan_doc:'播放器已加载字幕'})));
 }
 window.addEventListener('message',e=>{
  if(e.source!==window||e.origin!==location.origin||e.data?.type!=='COURSELENS_COLLECT')return;
  if(typeof e.data.request_id!=='string')return;
  reset();collectRequest=e.data.request_id;
  if(e.data.retry&&!loading&&!data.subtitles.length)attempts.clear();
  initial();recoverResources();loadTracks();send();
 });
 document.addEventListener('loadedmetadata',()=>{reset();textTracksAllowed=true;initial();},true);
 for(const name of ['pushState','replaceState'] as const){const original=history[name];history[name]=function(...args){const result=original.apply(this,args);reset();return result;};}
 window.addEventListener('popstate',reset);
 // STEP 9旧轮询只有reset/initial：后来出现的字幕资源不会补找，也不会启动读取。
 setInterval(()=>{reset();initial();if(!data.subtitles.length){recoverResources();void loadTracks();}},1000);
})();
