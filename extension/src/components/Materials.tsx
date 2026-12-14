/** 展示组件：参数通过props传入，不修改材料，也不发网络请求。
 * {capture:c}是把props.capture重命名为局部变量c，不是在复制材料。
 */
import type {Capture,Extent} from '../shared/contracts';
// 秒数转为分:秒，用于字幕预览及视频跳转文字。
export const formatTime=(t=0)=>{const n=Math.floor(t);return `${Math.floor(n/60)}:${String(n%60).padStart(2,'0')}`;};
// ??只在null/undefined时使用默认值；历史报告没有原长时显示未知。
export function TextRange({row}:{row:Extent}){return row.truncated?<small>已截断：原始{row.original_length??'未知'}字，保留{row.retained_length??'未知'}字。</small>:null;}
export function Coverage({capture:c}:{capture:Capture}){
  // collection描述“取得了多少材料”，不是模型判断；没有字幕不等于没有营销。
  const info=c.collection||{},subs=c.subtitles||[],diagnostics=info.subtitle_diagnostics;
  // STEP 9：状态描述本次采集过程，不将“未发现”说成“视频不存在字幕”。
  const labels:Record<string,string>={ready:`${subs.length}段`,waiting:'等待播放器字幕信息',not_found:'本次等待内未发现轨道',observer_missing:'页面采集器未响应',loading:'读取中',unavailable:'本次页面返回的轨道列表为空',failed:'发现轨道但读取失败',empty:'字幕为空'};
  const errors:Record<string,string>={network_or_cors:'网络或跨域读取受限',timeout:'字幕文件读取超时',invalid_json:'字幕文件不是预期JSON',response_too_large:'字幕响应过大',empty_or_invalid_body:'字幕正文为空或格式不匹配',player_metadata_rejected:'播放器字幕信息响应未成功'};
  return <><div className="coverage-grid">{[['视频简介',c.description?'已读取':'未读取到'],['字幕',labels[info.subtitle_status||'']||'旧记录无字幕'],['评论样本',`${c.comments.length}条`]].map(([name,value])=><div className="coverage-item" key={name}><small>{name}</small><strong>{value}</strong></div>)}</div>
    {!subs.length&&<p className="muted">可先开启播放器CC字幕并刷新材料，也可按现有材料分析。</p>}
    {diagnostics&&<details><summary>查看本次快照的字幕采集诊断</summary>
      <p>采集器：{diagnostics.observer_version}；观察到播放器信息响应{diagnostics.player_responses}次；发现轨道{diagnostics.track_count}条；已尝试{diagnostics.attempted_tracks}条；浏览器文本轨道{diagnostics.text_track_count}条。</p>
      <p>当前视频初始数据：{diagnostics.initial_state_checked?'已匹配':'未匹配到'}。</p>
      {!diagnostics.track_count&&!subs.length&&<p>尚不能区分页面未提供字幕与采集路径遗漏；这不表示视频没有字幕。</p>}
      {diagnostics.read_errors.map(reason=><p key={reason}>{errors[reason]||( /^http_\d{3}$/.test(reason)?`字幕请求返回HTTP ${reason.slice(5)}`:'未识别的历史诊断')}</p>)}
    </details>}
    {info.subtitle_method&&<p className="muted">字幕来源：{({player_response:'播放器响应',subtitle_file:'页面字幕文件',text_track:'浏览器文本轨道'} as Record<string,string>)[info.subtitle_method]||'页面字幕'}</p>}
    {info.subtitle_sampled&&<p>字幕采样：保留{subs.length}/{info.subtitle_total}段。</p>}
    {[...subs,...c.comments].some(row=>row.truncated)&&<p className="muted">部分文本已截断，详见材料长度。</p>}
    {info.notes?.map((note,i)=><p className="muted" key={i}>{note}</p>)}</>;
}
// details/summary是原生折叠区域。仅预览前30段，提交数量仍由capture决定。
// 评论以文字插入JSX，React自动转义；不会把网页内容当HTML执行。
export function Materials({capture:c}:{capture:Capture}){return <details><summary>查看已采集材料</summary>
  {c.description&&<><h3>视频简介</h3><p className="source-text">{c.description}</p></>}
  {(c.subtitles||[]).length>0&&<><h3>字幕片段</h3>{c.subtitles?.slice(0,30).map((row,i)=><p key={i}>{formatTime(row.start)} {row.text}<br/><TextRange row={row}/></p>)}<p className="muted">预览最多30段，实际提交{c.subtitles?.length}段。</p></>}
  {c.comments.map((row,i)=><p key={`${row.comment_id||'dom'}-${i}`}><strong>{row.pinned?'置顶 · ':''}{row.role}：</strong>{row.text}<br/><TextRange row={row}/></p>)}</details>;}
