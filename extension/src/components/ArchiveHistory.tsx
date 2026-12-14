/** STEP 11：查询草稿与已生效条件分开。输入不会每打一个字就请求数据库。
 * submit才应用条件；分页沿用同一条件。分类管理使用独立编辑状态，不借用搜索下拉框。
 */
import {useEffect,useState,type FormEvent} from 'react';
import {api,errorText} from '../api';
import {states,type RunPage,type Category} from '../shared/contracts';
import {Badge,Notice,EmptyState,dateText,verdictLabels} from './Presentation';
const initial={q:'',match_mode:'contains',category:'',status:'',verdict:'',favorite:false,video:''};
export function ArchiveHistory({onSelect}:{onSelect:(id:string)=>void}){
 const [draft,setDraft]=useState(initial),[filters,setFilters]=useState(initial),[page,setPage]=useState(1),[revision,setRevision]=useState(0);
 const [data,setData]=useState<RunPage>({items:[],total:0,page:1,page_size:20}),[categories,setCategories]=useState<Category[]>([]),[unclassified,setUnclassified]=useState(0);
 const [name,setName]=useState(''),[editing,setEditing]=useState<number|null>(null),[rename,setRename]=useState(''),[error,setError]=useState(''),[listError,setListError]=useState(''),[auxError,setAuxError]=useState(''),[message,setMessage]=useState(''),[loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[hasLoaded,setHasLoaded]=useState(false);
 useEffect(()=>{let alive=true;setLoading(true);setListError('');const params=new URLSearchParams({page:String(page),page_size:'20',q:filters.q});
  // STEP 12：contains本来就是后端默认值，省略新参数也兼容旧扩展后台。
  // 只有用户明确选完整匹配时才发送match_mode，不能悄悄降级为包含匹配。
  if(filters.match_mode==='exact')params.set('match_mode','exact');
  if(filters.category)params.set('category_id',filters.category);if(filters.status)params.set('status',filters.status);if(filters.verdict)params.set('verdict',filters.verdict);if(filters.favorite)params.set('favorite','true');if(filters.video)params.set('video_url',filters.video);
  // 列表独立读取：分类统计失败不会让真实历史报告一起消失，也不把错误当成0条记录。
  void api<RunPage>('/runs?'+params).then(r=>{if(alive){setData(r);setHasLoaded(true);}}).catch(e=>{if(alive)setListError(errorText(e));}).finally(()=>{if(alive)setLoading(false);});
  void Promise.all([api<Category[]>('/categories'),api<{unclassified:number}>('/categories/statistics')]).then(([c,s])=>{if(alive){setCategories(c);setUnclassified(s.unclassified);setAuxError('');}}).catch(e=>{if(alive)setAuxError('分类信息暂未更新：'+errorText(e));});return()=>{alive=false;};
 },[page,filters,revision]);
 function search(e:FormEvent){e.preventDefault();setFilters({...draft,q:draft.q.trim(),video:draft.video.trim()});setPage(1);setRevision(n=>n+1);}
 function reset(){setDraft(initial);setFilters(initial);setPage(1);setRevision(n=>n+1);}
 async function categoryAction(method:'POST'|'PATCH'|'DELETE',id?:number){setBusy(true);setError('');setMessage('');try{await api('/categories'+(id?'/'+id:''),method,method==='DELETE'?undefined:{name:method==='POST'?name.trim():rename.trim()});setName('');setEditing(null);setMessage(method==='DELETE'?'分类已删除。':'分类已保存。');if(method==='DELETE'&&String(id)===filters.category){setDraft(v=>({...v,category:''}));setFilters(v=>({...v,category:''}));setPage(1);}setRevision(n=>n+1);}catch(e){setError(errorText(e));}finally{setBusy(false);}}
 return <section className="history-page"><div className="section-heading"><div><p className="eyebrow">你的调查资料库</p><h2>历史记录</h2></div><Badge>{listError?'查询未成功':hasLoaded?`${data.total} 条结果`:'等待读取'}</Badge></div><p className="helper">查找并打开已保存的报告，不会重新请求模型。</p>
  {error&&<Notice error>{error}</Notice>}{auxError&&<Notice error>{auxError}</Notice>}{message&&<Notice>{message}</Notice>}
  <form className="search-panel" onSubmit={search}><label htmlFor="history-query">标题或 UP 主</label><div className="search-line"><input id="history-query" placeholder="输入课程关键词或 UP 主名称" value={draft.q} onChange={e=>setDraft({...draft,q:e.target.value})}/><button className="primary" type="submit" disabled={loading}>搜索</button></div>
   <div className="segmented search-modes" aria-label="匹配方式">{[['contains','包含关键词'],['exact','完整名称匹配']].map(([key,label])=><button type="button" key={key} aria-pressed={draft.match_mode===key} className={draft.match_mode===key?'selected':''} onClick={()=>setDraft({...draft,match_mode:key})}>{label}</button>)}</div>
   <p className="helper">包含关键词：名称中含有输入文字即可；完整匹配：标题或 UP 主名称须与输入一致。</p>
   <div className="form-grid"><label>分类<select value={draft.category} onChange={e=>setDraft({...draft,category:e.target.value})}><option value="">全部分类</option><option value="0">未分类</option>{categories.map(c=><option value={c.id} key={c.id}>{c.name}（{c.count}）</option>)}</select></label><label>任务进度<select value={draft.status} onChange={e=>setDraft({...draft,status:e.target.value})}><option value="">全部进度</option>{Object.entries(states).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><label>营销判断<select value={draft.verdict} onChange={e=>setDraft({...draft,verdict:e.target.value})}><option value="">全部判断</option>{Object.entries(verdictLabels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><label className="check-label"><input type="checkbox" checked={draft.favorite} onChange={e=>setDraft({...draft,favorite:e.target.checked})}/>只看已收藏报告</label></div>
   <details><summary>按视频地址精确查找</summary><label>视频链接（包含分P）<input placeholder="粘贴档案中保存的视频链接" value={draft.video} onChange={e=>setDraft({...draft,video:e.target.value})}/></label><p className="helper">与保存的完整地址匹配，建议从报告原视频复制。</p></details>
   <div className="actions"><button type="submit" disabled={loading}>应用筛选</button><button type="button" className="text-button" onClick={reset}>清空条件</button></div>
  </form>
  {JSON.stringify(draft)!==JSON.stringify(filters)&&<p className="helper">筛选条件已修改，点击“搜索”后生效。</p>}
  <div className="section-heading results-heading"><h3>搜索结果</h3><span className="helper" aria-live="polite">{loading?'正在查询…':listError?'暂未取得本次结果':`共 ${data.total} 条 · 按最新时间排序`}</span></div>
  {listError?<Notice error><strong>历史记录暂时无法读取</strong><p>{listError}</p><button onClick={()=>setRevision(n=>n+1)}>重新读取历史</button></Notice>:loading?<EmptyState title="正在读取历史记录…"/>:!data.items.length?<EmptyState title="没有找到符合条件的报告">试试缩短关键词，或清空筛选条件。</EmptyState>:<div className="history-list">{data.items.map(r=><button className="history-card" key={r.id} onClick={()=>onSelect(r.id)}><div className="section-heading"><Badge>{states[r.status]||'状态待确认'}</Badge>{r.favorite&&<span className="favorite-mark">★ 已收藏</span>}</div><strong>{r.title||'未命名视频'}</strong><p>{r.uploader||'UP 主未记录'} · {dateText(r.created)}</p><div className="section-heading"><span className="helper">{r.category_name||'未分类'} · {verdictLabels[r.verdict||'']||'尚未判断'}</span><span className="open-label">查看报告 →</span></div></button>)}</div>}
  {!listError&&<div className="pagination"><button disabled={loading||page<=1} onClick={()=>setPage(n=>n-1)}>上一页</button><span>第 {page} / {Math.max(1,Math.ceil(data.total/20))} 页</span><button disabled={loading||page*20>=data.total} onClick={()=>setPage(n=>n+1)}>下一页</button></div>}
  <details className="disclosure"><summary>管理分类 <span>{categories.length} 个</span></summary><p className="helper">分类用于整理报告。先在这里创建，再到报告的“收藏与整理”中选择。</p><form className="search-line" onSubmit={e=>{e.preventDefault();void categoryAction('POST');}}><input aria-label="新分类名称" placeholder="例如：AI 课程、待复查" value={name} maxLength={100} onChange={e=>setName(e.target.value)}/><button disabled={busy||!name.trim()}>新增分类</button></form><div className="category-row"><strong>未分类</strong><Badge>{unclassified} 条</Badge></div>
   {categories.map(c=><div className="category-row" key={c.id}>{editing===c.id?<><input aria-label="修改分类名称" value={rename} maxLength={100} onChange={e=>setRename(e.target.value)}/><button disabled={busy||!rename.trim()} onClick={()=>void categoryAction('PATCH',c.id)}>保存</button><button onClick={()=>setEditing(null)}>取消</button></>:<><strong>{c.name}</strong><Badge>{c.count} 条</Badge><button className="text-button" onClick={()=>{setEditing(c.id);setRename(c.name);}}>改名</button><button className="text-button danger-quiet" disabled={busy||c.count>0} onClick={()=>{if(confirm(`删除空分类“${c.name}”？`))void categoryAction('DELETE',c.id);}}>删除</button></>}</div>)}<p className="helper">有关联报告的分类不能删除；若关联了已移除的记录，后端也会提示原因。</p>
  </details>
 </section>;
}
