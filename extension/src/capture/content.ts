/** 隔离世界中的网页助手：创建角色与iframe，读取DOM并协调消息。
 * React界面在iframe内部，避免B站CSS影响报告；本文件负责把页面材料交给它。
 */
import {makeCapture} from './capture-utils';
import type {Observed} from '../shared/contracts';
(()=>{
if(document.getElementById('courselens-root'))return;
const host=document.createElement('div');host.id='courselens-root';
let observed:Observed|null=null;
host.style.cssText='position:fixed;right:20px;bottom:24px;z-index:2147483000;font-family:system-ui';
// Shadow DOM隔离挂件样式；closed不是权限安全边界，只是避免外部直接访问shadowRoot。
const shadow=host.attachShadow({mode:'closed'});
const style=document.createElement('style');style.textContent=`
:host{all:initial}button{font:inherit;cursor:pointer} .pet{width:74px;height:74px;border:2px solid #32c8be;border-radius:22px;background:#142b40;box-shadow:0 5px 18px #0004;padding:3px;touch-action:none;display:block;margin-left:auto}.pet img{width:100%;height:100%;object-fit:contain}.frame{width:min(400px,calc(100vw - 24px));height:min(620px,calc(100vh - 130px));border:1px solid #56829b;border-radius:20px;background:#102332;box-shadow:0 12px 40px #0005;overflow:hidden;margin-bottom:12px;display:none}.frame.open{display:block}iframe{border:0;width:100%;height:100%}.dismiss{border:0;background:#142b40;color:#ddedea;border-radius:8px;font-size:12px;float:left;padding:6px} @media print{.pet,.frame,.dismiss{display:none}}`;
const frame=document.createElement('div');frame.className='frame';
const iframe=document.createElement('iframe');iframe.src=chrome.runtime.getURL('index.html')+'?embedded=1';iframe.title='CourseLens 教程调查';frame.append(iframe);
const pet=document.createElement('button');pet.className='pet';pet.title='点击调查 · 拖动移动 · 双击收起';pet.setAttribute('aria-label','打开或收起CourseLens调查助手');
const img=document.createElement('img');img.src=chrome.runtime.getURL('pets/trace-listening.png');img.alt='教程调查小侦探';pet.append(img);
const dismiss=document.createElement('button');dismiss.className='dismiss';dismiss.textContent='本页隐藏';dismiss.onclick=()=>host.remove();
shadow.append(style,frame,dismiss,pet);document.documentElement.append(host);
let expanded=false,lastUrl=location.href,moved=false,startX=0,startY=0,baseX=0,baseY=0;
// 读取当前页面标题/简介/评论，再由makeCapture与网络观察材料合并，返回Capture。
function capture(){
 const title=document.querySelector('h1')?.textContent?.trim()||document.title;
 const description=document.querySelector('.basic-desc-info')?.textContent?.trim()||document.querySelector('#v_desc')?.textContent?.trim()||'';
 const up=document.querySelector<HTMLAnchorElement>('.up-name');
 const nodes:Element[]=[];
 // 部分评论放在可访问的Shadow DOM中，需要递归遍历；不请求隐藏评论接口。
 function walk(root:Document|ShadowRoot|Element){for(const el of Array.from(root.querySelectorAll('*'))){if(el.matches('.reply-content,.reply-content-container'))nodes.push(el);if(el.shadowRoot)walk(el.shadowRoot);}}
 walk(document);
 const comments=nodes.map(node=>{const full=Array.from(node.textContent?.trim()||''),text=full.slice(0,500).join('');
  return {text,comment_id:node.closest?.('[data-rpid]')?.getAttribute('data-rpid')||'',role:'页面已加载评论，作者身份未核验',source:'loaded_dom',original_length:full.length,retained_length:Array.from(text).length,truncated:full.length>500};}).filter(c=>c.text);
 const pageURL=new URL(location.href);const part=pageURL.searchParams.get('p');
 return makeCapture({url:pageURL.origin+pageURL.pathname+(part?'?p='+encodeURIComponent(part):''),key:location.pathname+location.search,title:title.slice(0,500),description:description.slice(0,5000),uploader:up?.textContent?.trim()||'',uploader_url:up?.href||''},observed,comments);
}
// 只向自己创建的扩展iframe发送；intent=analyze才可能触发提交，普通预览不会提交。
function sendCapture(intent?:string,requestId?:string){if(expanded){const data=capture();data.collection={...data.collection,request_id:requestId||''};iframe.contentWindow?.postMessage({type:'COURSELENS_CAPTURE',data,intent,request_id:requestId},new URL(iframe.src).origin);}}
 let refreshTicket=0;
 let activeRequest='';
 // 一次采集的协调函数：发编号、等待对应字幕、回传。后来的刷新使旧ticket失效。
 function refresh(intent?:string,requestId?:string){
  activeRequest=requestId||crypto.randomUUID();const correlation=activeRequest;
  // STEP 9：新编号不能借用上次同页面的观察结果；无响应时也明确回传observer_missing。
  observed=null;
  const ticket=++refreshTicket,pageKey=location.pathname+location.search,began=Date.now();
  window.postMessage({type:'COURSELENS_COLLECT',retry:true,request_id:correlation},location.origin);
  function finish(){
   if(ticket!==refreshTicket||pageKey!==location.pathname+location.search)return;
   const current=observed?.page_key===pageKey&&observed.request_id===correlation?observed.data:null;
   const elapsed=Date.now()-began,status=current?.subtitle_status||'waiting';
   // 字幕下载还在进行则等待，最多27秒；不能拿旧编号缓存冒充本次新材料。
   // 旧waiting只等2秒；播放器元数据晚到时过早固定了“0段字幕”的快照。
   if((status==='loading'&&elapsed<27000)||(status==='waiting'&&elapsed<6000)){
    setTimeout(finish,150);return;
   }
   // 到达本次等待上限仍无轨道，报告“本次未发现”，不推断视频永远没有字幕。
   if(current?.subtitle_status==='waiting')current.subtitle_status='not_found';
   // STEP 9旧代码在观察器没响应时直接return，导致界面只剩32秒采集超时。
   // 现在回传已有DOM材料及明确限制，用户仍可选择按这些材料分析。
   sendCapture(intent,correlation);
  }
  setTimeout(finish,200);
 }
pet.onclick=()=>{if(moved)return;expanded=!expanded;frame.classList.toggle('open',expanded);if(expanded){const rect=host.getBoundingClientRect();if(rect.bottom>innerHeight||rect.top<0){host.style.top='auto';host.style.bottom='16px';}refresh();}};
// 指针事件实现拖拽；超过少量移动距离视为拖动，避免拖完又误打开面板。
pet.onpointerdown=e=>{if(e.button!==0)return;moved=false;startX=e.clientX;startY=e.clientY;const rect=host.getBoundingClientRect();baseX=rect.left;baseY=rect.top;pet.setPointerCapture(e.pointerId);};
pet.onpointermove=e=>{if(!pet.hasPointerCapture(e.pointerId))return;const dx=e.clientX-startX,dy=e.clientY-startY;if(Math.abs(dx)+Math.abs(dy)>5)moved=true;if(moved){host.style.right='auto';host.style.bottom='auto';host.style.left=Math.max(0,Math.min(innerWidth-host.offsetWidth,baseX+dx))+'px';host.style.top=Math.max(0,Math.min(innerHeight-host.offsetHeight,baseY+dy))+'px';}};
pet.onpointerup=()=>{if(moved)chrome.storage.local.set({petPosition:{x:parseFloat(host.style.left),y:parseFloat(host.style.top)}});};
chrome.storage.local.get('petPosition',({petPosition:p})=>{if(p){host.style.right='auto';host.style.bottom='auto';host.style.left=Math.max(0,Math.min(innerWidth-host.offsetWidth,p.x))+'px';host.style.top=Math.max(0,Math.min(innerHeight-100,p.y))+'px';}});
iframe.onload=()=>refresh();
// 同时处理网页观察器与扩展iframe的消息，分别严格检查source和origin。
window.addEventListener('message',e=>{
 if(e.source===window&&e.origin===location.origin&&e.data?.type==='COURSELENS_ROUTE_CHANGED'){
  refreshTicket++;activeRequest='';observed=null;sendCapture('cancel');return;
 }
 if(e.source===window&&e.origin===location.origin&&e.data?.type==='COURSELENS_OBSERVED'&&e.data.page_key===location.pathname+location.search&&e.data.request_id===activeRequest){observed=e.data;sendCapture(undefined,activeRequest);return;}
 if(e.source!==iframe.contentWindow||e.origin!==new URL(iframe.src).origin)return;
 if(e.data?.type==='COURSELENS_READY'||e.data?.type==='COURSELENS_RECAPTURE')refresh();
 if(e.data?.type==='COURSELENS_ANALYZE'&&typeof e.data.request_id==='string'){
  if(e.data.page_key!==location.pathname+location.search){sendCapture();return;}
  refresh('analyze',e.data.request_id);
 }
 if(e.data?.type==='COURSELENS_POSTURE'&&['listening','thinking','scanning','presenting'].includes(e.data.posture))img.src=chrome.runtime.getURL('pets/trace-'+e.data.posture+'.png');
});
document.addEventListener('fullscreenchange',()=>{host.style.display=document.fullscreenElement?'none':'';});
setInterval(()=>{host.style.display=document.fullscreenElement||!location.pathname.startsWith('/video/')?'none':'';if(lastUrl!==location.href){lastUrl=location.href;observed=null;refresh();}},1500);
if(!location.pathname.startsWith('/video/'))host.style.display='none';
})();
