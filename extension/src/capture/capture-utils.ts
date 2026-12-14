/** 纯数据处理函数：无网络、无React状态，便于理解和复用。 */
import type {Comment,Page,Capture,Observed} from '../shared/contracts';
 // items是候选评论；返回最多30条。优先ID，无ID用文字+来源+角色，防止合并不同身份。
 export function sampleComments(items:Comment[]):Comment[]{
  const seen=new Map<string,Comment>();
  for(const c of items){
   if(typeof c.text!=='string'||!c.text.trim())continue;
   const key=c.comment_id?'id:'+c.comment_id:JSON.stringify([c.text.trim(),c.source||'',c.role||'']);
   const old=seen.get(key);
   if(!old)seen.set(key,c);
   else if(c.role==='页面账号ID与UP一致'&&old.role!==c.role)seen.set(key,c);
  }
  return [...seen.values()].slice(0,30);
 }
 // page来自DOM，observed来自页面观察器，domComments来自已加载评论节点。
 // 返回新的Capture材料包；仅合并路由匹配的数据，保留采样/截断范围和采集时间。
 export function makeCapture(page:Page,observed:Observed|null,domComments:Comment[]):Capture{
  const matched=observed&&observed.page_key===page.key;
  const d=matched?observed.data:undefined;
  const comments=sampleComments([...(d?.comments||[]),...domComments]);
  return {...page,comments,subtitles:d?.subtitles||[],collection:{comments_method:(d?.comments||[]).length?'page_response':'loaded_dom',
    subtitle_status:d?.subtitle_status||'observer_missing',subtitle_diagnostics:d?.subtitle_diagnostics,subtitle_total:d?.subtitle_total||0,subtitle_sampled:!!d?.subtitle_sampled,subtitle_retained:(d?.subtitles||[]).length,subtitle_truncated_rows:(d?.subtitles||[]).filter(r=>r.truncated).length,subtitle_label:d?.subtitle_label||'',subtitle_method:d?.subtitle_method||'',notes:[...(d?.notes||[]),...(!matched?['页面观察器尚未响应；请重新加载扩展并刷新视频页后重试。']:[]),...(d?.subtitle_status==='loading'?['本次材料快照生成时字幕仍在读取，稍后取得的字幕不会自动加入本次分析。']:[])],
   comments_scope:'当前页面已加载的评论样本，非完整评论区',page_key:page.key},captured_at:new Date().toISOString(),supplement:''};
 }
