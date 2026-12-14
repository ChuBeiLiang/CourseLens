/** STEP 11：把后台的枚举、时间和用量翻译成用户能读懂的文字。
 * 此模块只负责展示，不修改模型结论，不发起调查，也不计算不存在的账单。
 */
import type {ReactNode} from 'react';
export const verdictLabels:Record<string,string>={marketing_signals:'发现营销线索',no_clear_signals:'未见明确线索',insufficient_evidence:'证据不足',not_assessed:'尚未判断'};
export const statusLabels:Record<string,string>={completed:'已完成',ok:'已完成',empty:'未找到相关内容',cached:'复用已有结果',failed:'执行失败',error:'执行失败',running:'正在执行',pending:'等待执行',queued:'排队中',interrupted:'执行中断',paused:'已暂停',cancelled:'已停止',waiting_input:'曾请求补充材料',not_configured:'缺少模型配置',budget_exhausted:'已达本次调查上限',repeated:'重复请求已停止',not_assessed:'尚未判断',no_sources_returned:'未找到来源'};
export const toolLabels:Record<string,string>={agent:'工具调查',analysis:'营销分析',search:'来源搜索',get_materials:'查看材料概况',search_materials:'查找材料与上下文',search_sources:'搜索公开来源',read_source:'阅读来源网页',request_input:'请求补充材料'};
export const kindLabels:Record<string,string>={title:'视频标题',description:'视频简介',subtitle:'字幕',comment:'评论',supplement:'补充材料',web:'网页正文'};
export const numberText=(value:unknown)=>typeof value==='number'?value.toLocaleString('zh-CN'):'暂无数据';
export const durationText=(ms:number|null|undefined)=>ms==null?'耗时未记录':ms<1000?`${ms} 毫秒`:`${(ms/1000).toFixed(1)} 秒`;
export const dateText=(value:string)=>{const d=new Date(value);return Number.isNaN(d.getTime())?'时间未记录':d.toLocaleString('zh-CN',{hour12:false});};
// 不通过any遍历任意未知对象；历史报告usage结构不统一，读取前先检查。
export function record(value:unknown):Record<string,unknown>{return value&&typeof value==='object'&&!Array.isArray(value)?value as Record<string,unknown>:{};}
export function Badge({children,tone='neutral'}:{children:ReactNode;tone?:string}){return <span className={`badge badge-${tone}`}>{children}</span>;}
export function EmptyState({title,children}:{title:string;children?:ReactNode}){return <div className="empty-state"><strong>{title}</strong>{children&&<p>{children}</p>}</div>;}
export function Notice({children,error=false}:{children:ReactNode;error?:boolean}){return <div className={`notice ${error?'notice-error':''}`} role={error?'alert':'status'}>{children}</div>;}
export function UsageSummary({usage}:{usage:unknown}){
 const data=record(usage),agent=record(data.agent),groups=Object.keys(agent).length?[['本次调查累计',agent] as const]:Object.entries(data).filter(([key])=>key!=='agent_attempt').map(([key,value])=>[toolLabels[key]||'接口请求',record(value)] as const);
 if(!groups.length)return <EmptyState title="还没有用量记录">任务开始请求模型后会更新；查看此页面不会额外调用模型。</EmptyState>;
 return <div>{groups.map(([name,u])=>{
  const input=u.known_input_tokens??u.prompt_tokens??u.input_tokens,output=u.known_output_tokens??u.completion_tokens??u.output_tokens;
  const total=u.total_tokens,cost=u.cost;
  return <div key={name} className="usage-block"><p className="eyebrow">{name}</p><div className="metric-grid">
   <div><small>模型 / 搜索请求</small><strong>{numberText(u.requests)}</strong></div><div><small>累计 Token</small><strong>{numberText(total)}</strong></div>
   <div><small>输入 Token</small><strong>{numberText(input)}</strong></div><div><small>输出 Token</small><strong>{numberText(output)}</strong></div>
  </div><p className="helper">Token 是模型处理文字的计量单位，包含该调查的历次尝试。{total==null?'供应商有用量未返回，不能视为零。':''}</p>
  <div className="cost-line"><strong>{typeof cost==='number'?`预估费用 ${cost.toFixed(6)} ${String(u.currency||'CNY')}`:'暂不换算金额'}</strong><span>{typeof cost==='number'?'按本地填写单价估算，实际以阿里云账单为准。':'未填写单价不影响模型或工具运行；实际费用请查看阿里云账单。'}</span></div></div>;
 })}</div>;
}
