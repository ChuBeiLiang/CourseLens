/** 正式离线测试：Node自带runner + 已有esbuild，不添加浏览器或测试框架依赖。 */
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {build} from 'esbuild';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('..',import.meta.url));
async function bundle(entry,plugins=[]){
 const result=await build({absWorkingDir:root,entryPoints:[entry],bundle:true,write:false,format:'cjs',platform:'node',plugins});
 return result.outputFiles[0].text;
}
const parserCode=await bundle('src/shared/sse.ts');
function parser(receive,heartbeat){
 const context={module:{exports:{}}};vm.runInNewContext(parserCode,context);
 return new context.module.exports.SSEParser(receive,heartbeat);
}
test('SSE handles every UTF-8 byte boundary, CRLF, multiline data and heartbeat',()=>{
 const frames=[];let beats=0;const p=parser(f=>frames.push(f),()=>beats++),decoder=new TextDecoder();
 const bytes=new TextEncoder().encode(': ping\r\n\r\nid: 7\r\nevent: progress\r\ndata: 中文\r\ndata: 第二行\r\n\r\n');
 for(const byte of bytes)p.feed(decoder.decode(new Uint8Array([byte]),{stream:true}));p.feed(decoder.decode());
 assert.equal(beats,1);assert.equal(frames.length,1);assert.equal(frames[0].id,'7');
 assert.equal(frames[0].event,'progress');assert.equal(frames[0].data,'中文\n第二行');
});
test('SSE rejects oversized unfinished events and keeps escaped data inside its frame',()=>{
 const frames=[],p=parser(f=>frames.push(f));
 p.feed('data: '+JSON.stringify({message:'\nid: 999\nevent: fake'})+'\n\n');
 assert.equal(frames.length,1);assert.equal(frames[0].id,'');
 assert.equal(JSON.parse(frames[0].data).message,'\nid: 999\nevent: fake');
 assert.throws(()=>p.feed('x'.repeat(256001)),/过长/);
});
function signal(){const handlers=[];return {addListener:f=>handlers.push(f),emit:message=>handlers.forEach(f=>f(message))};}
function port(){return {onMessage:signal(),onDisconnect:signal(),sent:[],disconnected:0,
 postMessage(value){this.sent.push(value);},disconnect(){this.disconnected++;this.onDisconnect.emit();}};}
const flush=()=>new Promise(resolve=>setImmediate(resolve));
const hookCode=await bundle('src/hooks/useRun.ts',[{name:'hook-harness',setup(b){
 b.onResolve({filter:/^(react|\.\.\/api)$/},args=>({path:args.path,namespace:'harness'}));
 b.onLoad({filter:/.*/,namespace:'harness'},args=>({contents:args.path==='react'?
  'export const useState=globalThis.hooks.useState,useEffect=globalThis.hooks.useEffect;':
  'export const api=globalThis.hooks.api,errorText=String,retryable=()=>true;'}));
}}]);
async function hookHarness(){
 const states=[],effects=[],ports=[],requests=[],timers=new Map();let tick=0,now=0;
 const hooks={useState(value){const i=states.length;states.push(value);return [value,next=>{states[i]=typeof next==='function'?next(states[i]):next;}];},
  useEffect(effect){effects.push(effect);},async api(path,...args){requests.push({path,args});return {id:'a'.repeat(24),status:'running',result:{},events:[]};}};
 const context={module:{exports:{}},hooks,Date:{now:()=>now},chrome:{runtime:{connect(){const p=port();ports.push(p);return p;}}},
  setTimeout(f,delay){timers.set(++tick,{f,delay});return tick;},clearTimeout(id){timers.delete(id);}};
 vm.runInNewContext(hookCode,context);context.module.exports.useRun('a'.repeat(24),false);
 const cleanup=effects[0]();await flush();
 return {states,ports,requests,timers,cleanup,setNow(value){now=value;},async fire(delay){const [id,task]=[...timers].find(([,v])=>v.delay===delay)||[];assert.ok(task,'scheduled delay '+delay);timers.delete(id);task.f();await flush();}};
}
test('hook deduplicates progress, reconnects with cursor and cleanup never creates a run',async()=>{
 const h=await hookHarness();const first=h.ports[0];
 first.onMessage.emit({type:'connected'});
 const progress={type:'event',frame:{event:'progress',data:JSON.stringify({id:7,message:'正在检索',time:'now',type:'call_started'})}};
 first.onMessage.emit(progress);first.onMessage.emit(progress);
 assert.equal(h.states[4].length,1);
 first.onDisconnect.emit();await h.fire(1500);
 assert.equal(h.ports.length,2);assert.equal(h.ports[1].sent[0].after,7);
 h.cleanup();const count=h.requests.length;first.onMessage.emit(progress);await flush();
 assert.equal(h.requests.length,count);assert.equal(h.timers.size,0);
 assert.ok(h.requests.every(r=>r.path==='/runs/'+'a'.repeat(24)&&r.args.length===0));
});
test('hook replaces a stalled live stream while GET polling continues',async()=>{
 const h=await hookHarness();h.ports[0].onMessage.emit({type:'connected'});
 await h.fire(1500);h.setNow(30001);await h.fire(10000);
 assert.equal(h.ports[0].disconnected,1);assert.equal(h.ports.length,2);h.cleanup();
});
const backgroundCode=await bundle('src/background.ts');
test('background authenticates read-only SSE, forwards split frames and aborts only the subscription',async()=>{
 const connect=signal(),requests=[];let aborted=false;
 const runtime={id:'extension-id',getURL:path=>'chrome-extension://extension-id/'+path,onConnect:connect,onMessage:signal()};
 const context={chrome:{runtime,storage:{local:{get:async()=>({localToken:'fixture-token'})}}},AbortController,AbortSignal,TextDecoder,URL,
  fetch:async(url,options)=>{requests.push({url,options});options.signal.addEventListener('abort',()=>{aborted=true;});
   const chunks=['id: 9\nevent: pro','gress\ndata: {"id":9}\n\n'];let i=0;
   return {ok:true,body:{getReader:()=>({async read(){return i<chunks.length?{value:new TextEncoder().encode(chunks[i++]),done:false}:{done:true};},releaseLock(){}})}};}};
 vm.runInNewContext(backgroundCode,context);
 const p=port();p.name='courselens-events';p.sender={id:runtime.id,url:runtime.getURL('index.html')};connect.emit(p);
 p.onMessage.emit({runId:'a'.repeat(24),after:7});await flush();
 assert.equal(requests.length,1);assert.equal(requests[0].options.method,undefined);
 assert.equal(requests[0].options.headers['X-CourseLens-Token'],'fixture-token');
 assert.equal(requests[0].options.headers['Last-Event-ID'],'7');
 assert.equal(p.sent.find(v=>v.type==='event').frame.id,'9');p.disconnect();assert.ok(aborted);
 const bad=port();bad.name=p.name;bad.sender={id:runtime.id,url:'https://www.bilibili.com'};connect.emit(bad);
 assert.equal(bad.disconnected,1);assert.equal(requests.length,1);
});
