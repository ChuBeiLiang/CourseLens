/** STEP 12：依据始终嵌在它支持的结论里。
 * 先告诉读者“来自哪里、用途是什么”，E编号只用来追踪数据，不要求用户理解编号。
 */
import type {ReactNode} from 'react';
import type {Run} from '../shared/contracts';
import {Badge,kindLabels} from './Presentation';
import {formatTime,TextRange} from './Materials';
export function SafeLink({url,children}:{url:string;children:ReactNode}){
 try{const u=new URL(url);if(['http:','https:'].includes(u.protocol))return <a href={u.href} target="_blank" rel="noopener noreferrer">{children}</a>;}catch{/* 无法识别的历史地址按文字展示。 */}
 return <span>{children}</span>;
}
export function EvidenceReference({run,id,quote,purpose='本项判断的依据'}:{run:Run;id:string;quote?:string;purpose?:string}){
 const e=run.result.evidence?.find(row=>row.id===id),source=kindLabels[e?.kind||'']||'历史材料';
 return <div className="evidence-reference"><div className="evidence-heading"><strong>{purpose}</strong><span>{source}{e?.kind==='subtitle'?` · ${formatTime(e.start)}`:''}</span><Badge>编号 {id}</Badge></div>
  {quote&&<blockquote>{quote}</blockquote>}
  {!quote&&e&&<p className="source-text evidence-preview">{e.text}</p>}
  {e?<details className="evidence-original"><summary>{quote?'展开这条依据的完整原文':'查看来源与材料范围'}</summary>{quote&&<p className="source-text">{e.text}</p>}<p className="helper">来源：{source} · {e.role||'作者归属未记录'}</p><TextRange row={e}/><SafeLink url={e.url}>{e.kind==='subtitle'?'前往视频对应位置':'打开材料来源'}</SafeLink></details>:<p className="helper">此历史报告未保存对应原文，暂时无法展示来源。</p>}
 </div>;
}
