import type { ApiMethod, ApiReply } from './shared/contracts';
// 错误中保留HTTP状态：401需要检查口令，5xx/网络问题才适合稍后GET重试。
export class ApiError extends Error { constructor(message:string,public status?:number){super(message);} }
/** 所有页面HTTP操作通过扩展后台代理；这里不读取阿里云密钥。 */
export async function api<T>(path:string,method:ApiMethod='GET',body?:unknown,idempotencyKey?:string):Promise<T> {
  // T是泛型：调用者例如api<Run>，表明期待返回Run；不代表运行时已经校验JSON。
  // await等待后台回复；等待期间浏览器仍能响应其他事件。
  const reply:ApiReply<T>=await chrome.runtime.sendMessage({type:'API',path,method,body,idempotencyKey});
 if('error' in reply)throw new ApiError(reply.error==='无效接口'?'扩展后台未接受此请求。请在扩展管理页重新加载 CourseLens，再按 Ctrl + Shift + R 刷新视频页；已有报告不会丢失。':reply.error,reply.status);
  return reply.data;
}
// 返回是否可自动恢复“读取”；即便true，也绝不自动重发POST创建调查。
export const retryable=(error:unknown)=>!(error instanceof ApiError) || !error.status || error.status>=500 || error.status===429;
export const errorText=(error:unknown)=>{
 const message=error instanceof Error?error.message:String(error);
 // STEP 11：扩展重装/更新后，旧标签页的脚本已经失效；提示可执行的恢复操作。
 return /Extension context invalidated/i.test(message)?'插件已更新或重新安装，请按 Ctrl + Shift + R 刷新 B 站页面，再重新打开 CourseLens。':message;
};
