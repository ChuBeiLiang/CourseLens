/** 扩展消息与后端JSON的契约。旧报告缺少的字段保持可选。 */
export interface Extent { original_length?: number | null; retained_length?: number; truncated?: boolean }
// interface描述对象应有的字段；?:可选；A|B表示联合类型。
// Comment/Subtitle都继承Extent，因此能一起展示截断范围。
export interface Comment extends Extent { text: string; role: string; comment_id?: string; author_id?: string; pinned?: boolean; source?: string }
export interface Subtitle extends Extent { text: string; start: number; end: number }
/** STEP 9：仅保存诊断计数和错误类别，不保存带签名的字幕URL或登录信息。 */
export interface SubtitleDiagnostics {
 observer_version:string; player_responses:number; track_count:number; attempted_tracks:number;
 text_track_count:number; initial_state_checked:boolean; read_errors:string[];
}
export interface Collection {
  // 状态、总段数、保留段数、抽样与单条截断是不同概念，不合成一个“完整字幕”标志。
  subtitle_status?: string; subtitle_total?: number; subtitle_retained?: number;
  subtitle_sampled?: boolean; subtitle_truncated_rows?: number; subtitle_label?: string;
  subtitle_method?: string; comments_method?: string; comments_scope?: string; notes?: string[]; request_id?: string; page_key?: string;
  subtitle_diagnostics?:SubtitleDiagnostics;
}
export interface Page { url: string; key?: string; title: string; description: string; uploader: string; uploader_url: string }
// Capture是采集包；Observed是网页观察器消息；Evidence是后端编号后的证据。
// 它们的数据来源不同，不能把同名字段当成同一个对象随意修改。
export interface Capture extends Page { comments: Comment[]; subtitles?: Subtitle[]; collection?: Collection; captured_at: string; supplement: string }
export interface ObservedData { comments: Comment[]; subtitles: Subtitle[]; subtitle_total: number; subtitle_status: string; notes: string[]; subtitle_label: string; subtitle_method: string; subtitle_sampled: boolean;subtitle_diagnostics?:SubtitleDiagnostics }
export interface Observed { type: 'COURSELENS_OBSERVED'; page_key: string; request_id: string | null; data: ObservedData }
export interface CaptureMessage { type: 'COURSELENS_CAPTURE'; data: Capture; intent?: string; request_id?: string }
export interface Evidence extends Extent { id: string; text: string; role: string; url: string; kind: string; start?: number; end?: number }
export interface Finding { category: string; evidence_id: string; quote: string; explanation: string; role: string; method: string }
export interface Source { id: string; url: string; title: string; note?: string;read_status?:string;document_id?:string|null }
export interface Assessment { verdict: string; summary: string; evidence_ids: string[];validation_warning?:string }
// Report字段可选兼容旧报告及任务尚未完成的情况。usage是unknown，不能当价格或固定结构使用。
export interface Report { evidence?: Evidence[]; findings?: Finding[]; sources?: Source[]; assessment?: Assessment; analysis_mode?: string; limitations?: string[]; provider_status?: Record<string,string>; usage?: unknown;agent_results?:AgentResults;coverage?:AgentCoverage;validation_warnings?:string[];agent_budget?:unknown }
export interface Workflow {engine:string;version:string;node:string;status:string;question?:string;stop_reason?:string;active_ms?:number}
export interface Report {workflow?:Workflow}
export interface ProgressEvent {id:number;time:string;message:string;type:string;data?:Record<string,unknown>}

// STEP 10：新报告依旧兼容旧营销字段；身份与标题作为独立结果，不能借用营销的枚举。
export interface AgentCitation {evidence_id:string;quote:string;relation:string}
export interface IdentityClaim {claim:string;claim_citation:AgentCitation;verdict:string;entity_match:string;source_role:string;summary:string;citations:AgentCitation[]}
export interface TitleComparison {promise:string;promise_kind:string;title_citation:AgentCitation;verdict:string;summary:string;citations:AgentCitation[]}
export interface AgentResults {
 marketing:{status:string;verdict:string;summary:string;limitations:string[]};
 identity:{status:string;summary:string;claims:IdentityClaim[];limitations:string[]};
 title_analysis:{status:string;summary:string;comparisons:TitleComparison[];limitations:string[]};
 unresolved_questions:string[];
}
export interface AgentCoverage {part:string;subtitle_segments:number;subtitle_original_segments?:number;sampled:boolean;truncated_rows:number;covered_seconds:number;first_second:number|null;last_second:number|null;complete_video_coverage:string;scope:string}
export interface AgentTrace {
 calls:{id:string;kind:string;name:string;call_id:string|null;attempt:number;status:string;duration_ms:number|null;usage:unknown;error_code:string|null;request:unknown;result_summary?:{summary:string;evidence_count:number;candidate_count:number;truncated:boolean}}[];
 documents:{id:string;candidate_id:string;title:string;final_url:string;fetched_at:string;truncated:boolean;content_hash:string}[];
}
export interface RunSummary { id: string; created: string; status: string }
// Run把任务状态、原始快照、报告、事件放在一起；status不是营销判断。
export interface Run extends RunSummary { payload: Capture; result: Report; events: {id?:number;time: string; message: string}[]; favorite?:boolean;note?:string;category_id?:number|null;versions?:Record<string,string>;queue_ms?:number|null }
export interface Config { key_configured: boolean; model: string; search_enabled: boolean; daily_run_limit: number;investigation_mode?:string }
// STEP 5：档案修改和逻辑删除；后台白名单必须同步放行，不能只改这里。
export type ApiMethod = 'GET' | 'POST' | 'PATCH' | 'DELETE';
// STEP 2：后端统一为FastAPI，仍保持原响应外层，避免旧界面/历史记录失效。
// 错误JSON为{detail:string}，任务创建为{id:string}；不要额外套一层data。
export interface HttpErrorBody { detail: string }
export interface RunCreated { id: string }
export interface ApiRequest { type: 'API'; path: string; method?: ApiMethod; body?: unknown; idempotencyKey?:string }
export interface Category {id:number;name:string;count:number}
export interface RunPage {items:(RunSummary & {title:string;uploader?:string;favorite:boolean;category_name?:string;verdict?:string})[];total:number;page:number;page_size:number}
export interface Step {id:number;name:string;attempt:number;status:string;duration_ms:number|null;timings?:{provider_ms:number|null;validation_ms:number|null}|null;usage:unknown;error_id:string|null}
export interface Review {id:number;verdict:string;note:string;created:string}
export type RuntimeRequest = ApiRequest | {type:'OPEN_REPORT'; id: string};
export type ApiReply<T> = {data:T} | {error:string; status?:number};

/** TS只检查编译期；跨窗口数据仍需做运行时结构检查。后端继续完整校验。 */
export function isCapture(value: unknown): value is Capture {
  if(!value || typeof value!=='object')return false;
  const d=value as Partial<Capture>;
  return typeof d.url==='string' && typeof d.title==='string' && Array.isArray(d.comments)
    && d.comments.every(c=>c && typeof c.text==='string' && typeof c.role==='string')
    && (d.subtitles===undefined || Array.isArray(d.subtitles));
}
export const states: Record<string,string> = {queued:'排队中',running:'分析中',completed:'分析完成',partial:'部分完成',failed:'任务失败',needs_configuration:'需要配置',interrupted:'分析已中断',paused:'等待补充或继续',cancelled:'已停止'};
export const isRunning=(status:string)=>['queued','running'].includes(status);
