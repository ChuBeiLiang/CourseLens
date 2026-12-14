/** 设置界面：输入框由state控制，保存到Chrome本地存储。
 * 这里只填写后端连接口令，阿里云密钥留在Python的.env中。
 */
import {useEffect,useState} from 'react';
import {api,errorText} from '../api';
import type {Config} from '../shared/contracts';
export function Settings(){
  const [token,setToken]=useState(''),[config,setConfig]=useState<Config|null>(null),[error,setError]=useState('');
  // []表示挂载时读取一次；alive避免用户离开设置页后迟到响应仍更新组件。
  useEffect(()=>{let alive=true;void chrome.storage.local.get('localToken').then(v=>{if(alive)setToken(v.localToken||'');}).catch(e=>{if(alive)setError(errorText(e));});return()=>{alive=false;};},[]);
  // 保存与检查都是异步操作。try/catch把存储错误和HTTP错误转成可见提示。
  async function save(){try{await chrome.storage.local.set({localToken:token});setConfig(await api<Config>('/config/status'));setError('');}catch(e){setError(errorText(e));}}
  return <section><h2>本地服务连接</h2><p>运行后端，把 backend/local-token.txt 中的连接口令填入下方。</p><label>本地连接口令（不是阿里云密钥）<input type="password" value={token} onChange={e=>setToken(e.target.value)}/></label><button className="primary" onClick={()=>void save()}>保存并检查</button>{error&&<p role="alert">{error}</p>}{config&&<p>连接正常 · 模型 {config.model} · 调查模式{config.investigation_mode==='langgraph'?'LangGraph':config.investigation_mode==='agent'?'工具调查（三功能）':'基线分析'} · API密钥{config.key_configured?'已配置':'未配置'} · 搜索{config.search_enabled?'开启':'关闭'} · 每日上限{config.daily_run_limit}</p>}<p className="muted">模型密钥及接口地址仅配置在后端.env；Python后端继续使用lorat。</p></section>;
}
