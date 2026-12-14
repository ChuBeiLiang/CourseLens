"""STEP 10：四个只读调查工具。模型只提供参数，执行权限、证据注册和预算由程序负责。"""
import copy
import json
import hashlib
import time
from urllib.parse import urlsplit,parse_qs
from pydantic import ValidationError
from agent_schemas import TOOL_MODELS, ToolResult, EvidenceChunk, SourceCandidate
from core import evidence_from_request, safe_url
import agent_provider
import agent_store
from source_reader import read_public_html, SourceReadError


def coverage(payload):
    """按实际保存的字幕时间合并重叠区间，不能把首尾跨度冒充完整覆盖时长。"""
    rows=payload.get('subtitles',[]);intervals=sorted((r['start'],r['end']) for r in rows)
    merged=[]
    for start,end in intervals:
        if merged and start<=merged[-1][1]:merged[-1][1]=max(merged[-1][1],end)
        else:merged.append([start,end])
    info=payload.get('collection',{})
    return dict(video_url=payload['url'],part=parse_qs(urlsplit(payload['url']).query).get('p',['1'])[0],
        subtitle_segments=len(rows),subtitle_original_segments=info.get('subtitle_total'),sampled=info.get('subtitle_sampled',False),
        truncated_rows=sum(bool(r.get('truncated')) for r in rows),covered_seconds=round(sum(b-a for a,b in merged),2),
        first_second=merged[0][0] if merged else None,last_second=merged[-1][1] if merged else None,
        complete_video_coverage='unknown_video_duration',scope='当前分P的已采集材料，不代表整套课程',
        comments=len(payload.get('comments',[])),subtitle_status=info.get('subtitle_status','unknown'))


class ToolExecutor:
    """一次Agent阶段的状态容器；完整原文留在payload/网页表，给模型的结果有长度上限。"""
    def __init__(self,run_id,step_id,payload,settings,limits,durable=False):
        self.run_id=run_id;self.step_id=step_id;self.payload=payload;self.settings=settings;self.limits=limits
        self.local=evidence_from_request(payload);self.bank={e['id']:copy.deepcopy(e) for e in self.local}
        self.seen={}  # ID -> 实际交给模型的片段；最终引用必须在这里逐字出现。
        self.candidates={};self.documents={};self.cache={}
        self.repeats={}
        self.calls=0;self.searches=0;self.reads=0;self.started=time.monotonic();self.search_usage=[];self.failures=[]
        self.durable=durable
        self.approval_revision=0
        self.current_call=None
        self.trace_context={}

    def snapshot(self):
        """STEP 13：图状态只保存可序列化数据。网页完整正文已落库，仅保存文档ID。

        用运行累计时长替代monotonic绝对值，暂停等待的时间不扣执行预算。
        """
        names=('local','bank','seen','candidates','repeats','calls','searches','reads','failures')
        value={name:copy.deepcopy(getattr(self,name)) for name in names}
        value.update(documents={key:doc['id'] for key,doc in self.documents.items()},
            cache={key:item.model_dump() for key,item in self.cache.items()},active_ms=int((time.monotonic()-self.started)*1000))
        return value

    def restore(self,value):
        """恢复证据、已曝光片段、缓存和预算；已有网页正文从本地读取，不再次下载。"""
        from database import session_scope
        from models import SourceDocument
        for name in ('local','bank','seen','candidates','repeats','calls','searches','reads','failures'):
            if name in value:setattr(self,name,copy.deepcopy(value[name]))
        self.cache={key:ToolResult.model_validate(item) for key,item in value.get('cache',{}).items()}
        self.documents={}
        with session_scope() as session:
            for key,identifier in value.get('documents',{}).items():
                doc=session.get(SourceDocument,identifier)
                if doc is None:raise ValueError('saved_source_document_missing')
                self.documents[key]={column.name:copy.deepcopy(getattr(doc,column.name)) for column in SourceDocument.__table__.columns}
        self.started=time.monotonic()-value.get('active_ms',0)/1000

    def expired(self):
        return time.monotonic()-self.started>=self.limits['wall_seconds']

    def chunk(self,evidence,start=0,length=1000):
        """不重写原文或拼接不同字幕；字符偏移基于Python Unicode码点，时间另有独立字段。"""
        text=evidence['text'][start:start+length]
        return EvidenceChunk(evidence_id=evidence['id'],text=text,kind=evidence['kind'],role=evidence['role'],url=evidence['url'],
             start=evidence.get('start'),end=evidence.get('end'),start_char=start,end_char=start+len(text),
             document_id=evidence.get('document_id'),fetched_at=evidence.get('fetched_at'))

    def get_materials(self,args):
        """概况先回答“有哪些材料”；有限预览帮助模型提出具体检索词。"""
        remaining=args.max_chars;chunks=[]
        for e in self.local:
            if args.kinds and e['kind'] not in args.kinds:continue
            if remaining<=0 or len(chunks)>=4:break
            piece=self.chunk(e,length=min(remaining,500));chunks.append(piece);remaining-=len(piece.text)
        return ToolResult(status='ok',summary='材料概况与有限预览；未展示全文，不代表已核对全部内容。',evidence=chunks,
                          coverage=coverage(self.payload),truncated=sum(len(e['text']) for e in self.local)>args.max_chars)

    def search_materials(self,args):
        """关键词OR匹配；相关字幕按前后条取窗口，保留各条ID，普通评论不借用相邻评论身份。"""
        terms=[term.strip() for term in args.terms if term.strip()]
        if not terms or any(len(term)>80 for term in terms):raise ValueError('invalid_search_terms')
        matches=[];seen=set()
        for index,e in enumerate(self.local):
            if args.kinds and e['kind'] not in args.kinds:continue
            lower=e['text'].lower();positions=[lower.find(term.lower()) for term in terms]
            positions=[p for p in positions if p>=0]
            if not positions:continue
            # 先保证命中条本身返回；max_results=1时不能只返回它前面一条。
            indices=([index]+[i for i in range(max(0,index-args.context),min(len(self.local),index+args.context+1)) if i!=index]) if e['kind']=='subtitle' else [index]
            for position in indices:
                item=self.local[position]
                if position!=index and item['kind']!='subtitle':continue
                if item['id'] in seen:continue
                offset=max(0,min(positions)-150) if position==index else 0
                matches.append(self.chunk(item,offset,900));seen.add(item['id'])
                if len(matches)>=args.max_results:break
            if len(matches)>=args.max_results:break
        return ToolResult(status='ok' if matches else 'empty',summary='关键词命中及连续原文片段；未命中不证明不存在。',evidence=matches,
                          coverage=coverage(self.payload),truncated=len(matches)>=args.max_results)

    def search_sources(self,args):
        """搜索结果只注册候选，不能作为已读网页证据；搜索的实际usage归到该工具调用。"""
        if not self.settings.get('search'):return ToolResult(status='error',summary='用户已关闭外部搜索。',error_code='search_disabled'),None
        if self.searches>=self.limits['search_calls']:return ToolResult(status='budget_exhausted',summary='已达到外部搜索次数限制。',error_code='search_limit'),None
        self.searches+=1
        if self.durable and self.current_call:agent_store.save_call_state(self.current_call,self.snapshot())
        result=agent_provider.search_sources_sync(self.settings,args.query,args.purpose,args.max_results)
        candidates=[]
        for source in result['sources']:
            if not safe_url(source.get('url','')) or len(source['url'])>4000:continue
            # 相同URL稳定使用相同候选ID；不信任供应商跨搜索重复使用的S1编号。
            identifier='S'+hashlib.sha256(source['url'].encode()).hexdigest()[:16]
            candidate={'id':identifier,'url':source['url'],'title':str(source.get('title',''))[:300],
                       'note':'仅为搜索候选，尚未读取正文','read_status':'candidate','document_id':None}
            if identifier in self.documents:
                candidate.update(read_status='fetched',document_id=self.documents[identifier]['id'],note='已保存正文快照，事实及对象对应关系仍需核对')
            self.candidates[identifier]=candidate;candidates.append(candidate)
        usage=result.get('usage');self.search_usage.append(usage)
        return ToolResult(status='ok' if candidates else 'empty',summary='只返回实际提取的候选；身份核对需read_source读取正文。',candidates=candidates),usage

    def read_source(self,args):
        """候选ID只能来自本调查；完整提取文本保存一次，后续窗口复用快照不重复联网。"""
        candidate=self.candidates.get(args.candidate_id)
        if candidate is None:return ToolResult(status='error',summary='候选ID不属于当前调查。',error_code='unknown_candidate')
        doc=self.documents.get(args.candidate_id)
        if doc is None:
            if self.reads>=self.limits['read_calls']:return ToolResult(status='budget_exhausted',summary='已达到网页读取次数限制。',error_code='read_limit')
            self.reads+=1
            if self.durable and self.current_call:agent_store.save_call_state(self.current_call,self.snapshot())
            fetched=read_public_html(candidate['url'])
            doc=agent_store.save_document(self.run_id,candidate,fetched);self.documents[args.candidate_id]=doc
        candidate.update(read_status='fetched',document_id=doc['id'],note='已保存正文快照，事实及对象对应关系仍需核对')
        if args.offset>=len(doc['text']):return ToolResult(status='empty',summary='偏移超出已取得正文范围。')
        text=doc['text'][args.offset:args.offset+args.max_chars]
        identifier='W'+doc['id']+':'+str(args.offset)+':'+str(args.offset+len(text))
        evidence={'id':identifier,'text':text,'kind':'web','role':'公开网页正文，来源可信度仍需核对','url':doc['final_url'],
                  'document_id':doc['id'],'fetched_at':doc['fetched_at']}
        self.bank[identifier]=evidence
        piece=self.chunk(evidence,length=len(text));piece.start_char=args.offset;piece.end_char=args.offset+len(text)
        return ToolResult(status='ok',summary='已保存网页正文快照；本工具不执行网页脚本，也不认证人物身份。',evidence=[piece],
                          truncated=doc['truncated'] or args.offset+len(text)<len(doc['text']))

    def execute(self,name,arguments,call_id):
        """校验→预算→执行→结果校验→落库。读取瞬时失败最多重试1次，模型/搜索不自动重发。"""
        try:
            model=TOOL_MODELS.get(name)
            if model is None:raise ValueError('unknown_tool')
            args=model.model_validate_json(arguments)
            params=args.model_dump();digest=hashlib.sha256(json.dumps([name,params],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        except ValidationError as exc:
            # STEP 11：给模型具体字段和错误类型，方便在剩余轮次内改正。
            # 不把input值或异常全文写入记录，避免把超长参数再次扩散到日志。
            issues=['.'.join(str(p) for p in issue['loc'])+': '+issue['type'] for issue in exc.errors()[:4]]
            return self.record_error(name,call_id,'invalid_arguments','参数未通过检查：'+'；'.join(issues)+'。请按工具Schema直接提供字段，不要额外嵌套args；terms最多8项。')
        except (ValueError,TypeError):
            return self.record_error(name,call_id,'invalid_arguments','工具名或参数不符合Schema。')
        for attempt in (1,2):
            if self.calls>=self.limits['tool_calls'] or self.expired():
                return self.record_error(name,call_id,'tool_budget','工具次数或执行时间预算已到。',budget=True)
            self.calls+=1;began=time.monotonic()
            ledger_params={**params,**self.trace_context,'_approval_revision':self.approval_revision} if self.durable else params
            identifier=agent_store.begin_call(self.run_id,self.step_id,'tool',name,ledger_params,call_id,attempt,
                                             model_name=self.settings['model'] if name=='search_sources' else None,
                                             state=self.snapshot() if self.durable else None)
            self.current_call=identifier
            usage=None
            try:
                if digest in self.cache:
                    self.repeats[digest]=self.repeats.get(digest,0)+1
                    if self.repeats[digest]>1:
                        result=ToolResult(status='error',summary='相同工具和参数已返回过结果，请改变查询或结束。',error_code='repeated_call')
                        self.failures.append('repeated_call')
                        agent_store.end_call(identifier,'repeated',0,result.model_dump(),error='repeated_call',state=self.snapshot() if self.durable else None)
                        return result.model_dump()
                    result=copy.deepcopy(self.cache[digest]);status='cached'
                    result.summary='已复用相同调用的结果，请据此判断或改变查询。'+result.summary
                    result.candidates=[SourceCandidate.model_validate(self.candidates.get(c.id,c.model_dump())) for c in result.candidates]
                else:
                    value=getattr(self,name)(args)
                    result,usage=value if isinstance(value,tuple) else (value,None)
                    result=ToolResult.model_validate(result);status=result.status
                    # 超长结果按完整证据条裁减，不截断JSON字符串或伪造连续引文。
                    while len(result.model_dump_json())>self.limits['tool_chars']:
                        if result.evidence:result.evidence.pop()
                        elif result.candidates:result.candidates.pop()
                        else:
                            result.summary=result.summary[:200];result.coverage={}
                            result.truncated=True;break
                        result.truncated=True
                    self.cache[digest]=copy.deepcopy(result)
                for piece in result.evidence:self.seen.setdefault(piece.evidence_id,[]).append(piece.text)
                output=result.model_dump()
                if result.status in ('error','budget_exhausted'):self.failures.append(result.error_code)
                agent_store.end_call(identifier,status,int((time.monotonic()-began)*1000),output,usage,error=result.error_code,state=self.snapshot() if self.durable else None)
                return output
            except Exception as exc:
                code=exc.code if isinstance(exc,SourceReadError) else agent_provider.error_code(exc)
                self.failures.append(code)
                agent_store.end_call(identifier,'failed',int((time.monotonic()-began)*1000),usage=usage,error=code,state=self.snapshot() if self.durable else None)
                if name=='read_source' and isinstance(exc,SourceReadError) and exc.retryable and attempt==1 and not self.expired():continue
                return ToolResult(status='error',summary='工具执行未成功，已保留此前取得的证据。',error_code=code).model_dump()

    def record_error(self,name,call_id,code,summary,budget=False):
        """非法请求也可追踪；拒绝本身不会执行网络，模型可在剩余轮次内改正。"""
        if not budget:self.calls+=1
        result=ToolResult(status='budget_exhausted' if budget else 'error',summary=summary,error_code=code).model_dump()
        identifier=agent_store.begin_call(self.run_id,self.step_id,'tool',name[:50],{'rejected':True},call_id)
        self.failures.append(code)
        agent_store.end_call(identifier,result['status'],0,result,error=code,state=self.snapshot() if self.durable else None)
        return result
