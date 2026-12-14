/** 主组件：只负责组合界面，不在这里实现字幕采集或HTTP细节。
 * .tsx允许在TS中写类似HTML的JSX；JSX内的{表达式}会读取当前数据。
 * 组件返回界面的描述，React负责创建、更新真实DOM。
 */
import {useState} from 'react';
import {useCapture} from './hooks/useCapture';
import {useRun} from './hooks/useRun';
import {Coverage,Materials} from './components/Materials';
import {ReportView} from './components/Report';
import {Settings} from './components/Settings';
import {ArchiveHistory} from './components/ArchiveHistory';
import {InvestigationProgress} from './components/InvestigationProgress';
import {InvestigationControl} from './components/InvestigationControl';

export function App(){
  // embedded=1表示面板被嵌在B站网页里；report=ID表示独立报告页。
  const params=new URLSearchParams(location.search),embedded=params.has('embedded');
  // useState返回[当前值,更新函数]。setTab/setId会触发React重新计算界面。
  const [tab,setTab]=useState('investigate'),[id,setId]=useState(params.get('report')||'');
  // Hook是可复用逻辑函数。采集成功创建任务后，用返回的ID开始查询。
  const material=useCapture(embedded,newId=>{setId(newId);setTab('investigate');});
  // busy由“提交中”和“任务仍待查询”计算，防止重复点击；不会额外存一份状态。
  const task=useRun(id,embedded),busy=material.submitting||task.queryPending,c=material.capture;
  // onClick传的是函数，点击时才调用；map生成重复按钮，key帮助React识别每一项。
  // ? : 选择显示哪个页面；&&只在条件成立时显示。输入value/onChange保持状态与文字同步。
  return <main><header><div className="brand"><strong>◉ CourseLens</strong><small>教程调查小助手</small></div><nav>{[['investigate','当前视频'],['history','历史记录'],['settings','设置']].map(([key,label])=><button className={tab===key?'active':''} key={key} onClick={()=>setTab(key)}>{label}</button>)}</nav></header>
    {(material.error||task.error)&&<div className="error" role="alert">{material.error||task.error}</div>}
    {material.canResubmit&&<button disabled={material.submitting} onClick={material.resubmit}>重发上次提交（复用同一幂等键和快照）</button>}
    {tab==='settings'?<Settings/>:tab==='history'?<ArchiveHistory onSelect={id=>{setId(id);setTab('investigate');}}/>:<>
      {/* STEP 12：阅读历史报告时不再插入“请打开视频”的空页面引导。 */}
      {!params.has('report')&&(c||!task.run)&&<section>{c?<><h2 className="video-title">{c.title}</h2><p className="muted">{c.uploader||'当前B站视频'}</p><Coverage capture={c}/><button className="primary main-action" disabled={busy||material.pending} onClick={material.analyze}>{material.pending?'正在采集字幕与评论…':busy?'正在分析…':'一键采集并分析'}</button><div className="sub-actions"><button onClick={material.refresh}>刷新材料</button></div><p className="muted">点击分析后才把材料提交给阿里云。</p><Materials capture={c}/><details><summary>补充材料（可选）</summary><label>页面无法读取时，可粘贴字幕并注明来源<textarea value={c.supplement} onChange={e=>material.supplement(e.target.value)}/></label></details></>:<><h2>打开视频，交给小侦探</h2><p>请打开或刷新B站视频页，再点击右下角角色。这里也能设置连接和查看历史。</p></>}</section>}
      {task.error&&<button onClick={task.resume}>恢复查询进度</button>}
      {task.run&&<><InvestigationProgress run={task.run} events={task.events} connection={task.connection}/><InvestigationControl key={'control-'+task.run.id} run={task.run} onChange={task.resume}/><ReportView key={task.run.id} run={task.run} currentUrl={c?.url} onRefresh={task.resume}/></>}
    </>}
    <footer>线索需结合原文核查 · 不自动认定搬运或诈骗</footer></main>;
}
