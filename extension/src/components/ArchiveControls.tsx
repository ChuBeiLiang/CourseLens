/** STEP 12：仅用于“我的记录”。收藏整理和人工判断是两个独立卡片。
 * 每个卡片单独加载、保存和反馈；后台步骤、导出和删除迁移到ReportManagement。
 */
import {useEffect,useState} from 'react';
import {api,errorText} from '../api';
import type {Category,Run,Review} from '../shared/contracts';
import {Badge,Notice,dateText,verdictLabels} from './Presentation';
export function ArchiveControls({run}:{run:Run}){
 const [categories,setCategories]=useState<Category[]>([]),[reviews,setReviews]=useState<Review[]>([]),[loaded,setLoaded]=useState(false),[archiveLoaded,setArchiveLoaded]=useState(false),[revision,setRevision]=useState(0);
 const [note,setNote]=useState(run.note||''),[favorite,setFavorite]=useState(!!run.favorite),[category,setCategory]=useState(String(run.category_id||''));
 const [verdict,setVerdict]=useState('insufficient_evidence'),[reviewNote,setReviewNote]=useState(''),[editing,setEditing]=useState(false);
 const [notesMessage,setNotesMessage]=useState(''),[notesError,setNotesError]=useState(''),[reviewMessage,setReviewMessage]=useState(''),[reviewError,setReviewError]=useState(''),[busy,setBusy]=useState('');
 // 分类加载失败不阻断复核读取。离开工作区后用alive丢弃迟到的结果。
 useEffect(()=>{let alive=true;setArchiveLoaded(false);void Promise.all([api<Category[]>('/categories'),api<Run>(`/runs/${run.id}`)]).then(([c,fresh])=>{if(alive){setCategories(c);setFavorite(!!fresh.favorite);setNote(fresh.note||'');setCategory(String(fresh.category_id||''));setArchiveLoaded(true);setNotesError('');}}).catch(e=>{if(alive)setNotesError(errorText(e));});void api<Review[]>(`/runs/${run.id}/reviews`).then(r=>{if(alive){setReviews(r);setLoaded(true);setReviewError('');}}).catch(e=>{if(alive)setReviewError(errorText(e));});return()=>{alive=false;};},[run.id,revision]);
 async function action(area:'notes'|'review',fn:()=>Promise<void>){setBusy(area);if(area==='notes'){setNotesMessage('');setNotesError('');}else{setReviewMessage('');setReviewError('');}try{await fn();}catch(e){if(area==='notes')setNotesError(errorText(e));else setReviewError(errorText(e));}finally{setBusy('');}}
 async function toggleFavorite(){await api(`/runs/${run.id}`,'PATCH',{favorite:!favorite});setFavorite(!favorite);setNotesMessage(favorite?'已取消收藏。':'已收藏，在历史页选择“只看已收藏报告”即可找到。');}
 async function saveReview(){const rows=await api<Review[]>(`/runs/${run.id}/reviews`,'POST',{verdict,note:reviewNote.trim()});setReviews(rows);setLoaded(true);setReviewNote('');setEditing(false);setReviewMessage('你的判断已保存；模型结论保持不变，没有重新调用模型。');}
 const latest=reviews.at(-1);
 return <div className="personal-records"><p className="workspace-intro">这里保存你的个人信息，和模型的调查结论分别记录。</p>
  <section className="personal-card" aria-label="收藏与备注"><div className="section-heading"><div><p className="eyebrow">整理报告</p><h3>收藏与备注</h3></div><button className={favorite?'favorite-button selected':'favorite-button'} aria-pressed={favorite} disabled={!!busy||!archiveLoaded} onClick={()=>void action('notes',toggleFavorite)}>{favorite?'★ 已收藏':'☆ 收藏报告'}</button></div><p className="helper">收藏点击即保存；分类和备注填写后点击下方保存按钮。</p>
   {notesMessage&&<Notice>{notesMessage}</Notice>}{notesError&&<Notice error>{notesError}</Notice>}
   <div className="form-grid"><label>放入分类<select disabled={!archiveLoaded} value={category} onChange={e=>setCategory(e.target.value)}><option value="">未分类</option>{categories.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></label><label className="full-width">给自己留个备注<textarea disabled={!archiveLoaded} placeholder="例如：稍后核对课程目录，或记录学习计划" value={note} maxLength={4000} onChange={e=>setNote(e.target.value)}/></label></div>
   <button disabled={!!busy||!archiveLoaded} onClick={()=>void action('notes',async()=>{await api(`/runs/${run.id}`,'PATCH',{note,category_id:category?Number(category):null});setNotesMessage('分类和备注已保存。');})}>{busy==='notes'?'正在保存…':'保存分类与备注'}</button>{(notesError||reviewError)&&<button className="text-button" onClick={()=>setRevision(n=>n+1)}>重新读取我的记录</button>}
  </section>
  <section className="personal-card" aria-label="我的营销判断"><div className="section-heading"><div><p className="eyebrow">人工复核 · 营销分析</p><h3>我的判断</h3></div><Badge>{reviews.length} 次记录</Badge></div><p className="helper">你是否认同营销分析？记录自己的结论和理由，不会覆盖模型结果或产生模型费用。</p>
   {reviewMessage&&<Notice>{reviewMessage}</Notice>}{reviewError&&<Notice error>{reviewError}</Notice>}
   {latest?<div className="review-current"><small>你最近保存的判断</small><strong>{verdictLabels[latest.verdict]||'个人判断'}</strong><p>{latest.note||'本次未填写文字理由。'}</p><time>{dateText(latest.created)}</time></div>:<p className="helper">{loaded?'你还没有记录自己的判断。':'正在读取你的判断…'}</p>}
   {!editing?<button className="primary" disabled={!!busy} onClick={()=>{setEditing(true);setReviewMessage('');}}>添加我的判断</button>:<form className="review-form" onSubmit={e=>{e.preventDefault();void action('review',saveReview);}}><h4>添加一条新的判断</h4><fieldset><legend>你认为材料中是否有营销线索？</legend><div className="segmented">{Object.entries(verdictLabels).filter(([key])=>key!=='not_assessed').map(([key,label])=><button type="button" key={key} aria-pressed={verdict===key} className={verdict===key?'selected':''} onClick={()=>setVerdict(key)}>{label}</button>)}</div></fieldset><label>你的理由（可选）<textarea value={reviewNote} maxLength={4000} placeholder="说明你看到的原句或上下文，方便下次回看" onChange={e=>setReviewNote(e.target.value)}/></label><div className="actions"><button type="submit" className="primary" disabled={!!busy}>{busy==='review'?'正在保存…':'保存这次判断'}</button><button type="button" disabled={!!busy} onClick={()=>setEditing(false)}>取消</button></div></form>}
   {reviews.length>1&&<details className="disclosure"><summary>查看之前的判断 <span>{reviews.length-1} 次</span></summary><p className="helper">保留每次修改前的个人意见，方便回顾判断变化。</p><ol className="timeline">{reviews.slice(0,-1).reverse().map(r=><li key={r.id}><Badge>{verdictLabels[r.verdict]||'个人判断'}</Badge><p>{r.note||'未填写理由。'}</p><time>{dateText(r.created)}</time></li>)}</ol></details>}
  </section>
 </div>;
}
