"""材料规范化、本地连接口令、每日额度及供应商配置入口。"""
from config import load_env  # 导入config时加载环境，必须先于口令初始化。
import os
import secrets
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
ROOT=Path(__file__).parent
TOKEN=os.getenv('COURSELENS_LOCAL_TOKEN','') or secrets.token_urlsafe(24)

def write_token():
    if not os.getenv('COURSELENS_LOCAL_TOKEN'):
        (ROOT/'local-token.txt').write_text(TOKEN,encoding='utf-8')


def daily_limit():
    return max(1,int(os.getenv('DAILY_RUN_LIMIT','10')))

def validate_payload(data):
    if not isinstance(data,dict):raise ValueError('object required')
    result={}
    fields={'url':1000,'title':500,'description':10000,'uploader':300,'uploader_url':1000,'supplement':20000,'captured_at':100}
    for field,limit in fields.items():
        value=data.get(field,'')
        if not isinstance(value,str) or len(value)>limit:raise ValueError(field)
        result[field]=value
    if not result['title'].strip():raise ValueError('title')
    u=urlsplit(result['url'])
    if u.scheme!='https' or u.hostname!='www.bilibili.com' or not u.path.startswith('/video/') or u.username or u.password:raise ValueError('url')
    part=parse_qs(u.query).get('p',[''])[0]
    result['url']='https://www.bilibili.com'+u.path+('?p='+part if part.isdigit() and 0<int(part)<10000 else '')
    comments=data.get('comments',[])
    if not isinstance(comments,list) or len(comments)>30:raise ValueError('comments')
    result['comments']=[]
    for c in comments:
        if not isinstance(c,dict):raise ValueError('comment')
        text=c.get('text','')
        role=c.get('role','普通评论，作者身份未核验')
        if not isinstance(text,str) or len(text)>3000 or not isinstance(role,str) or len(role)>100:raise ValueError('comment')
        result['comments'].append({'text':text,'role':role,'source':str(c.get('source','loaded_dom'))[:80],
            'comment_id':str(c.get('comment_id',''))[:80],'pinned':bool(c.get('pinned',False))})
        result['comments'][-1].update(text_extent(text,c))
    subtitles=data.get('subtitles',[])
    if not isinstance(subtitles,list) or len(subtitles)>500:raise ValueError('subtitles')
    result['subtitles']=[]
    for row in subtitles:
        import math
        if not isinstance(row,dict) or not isinstance(row.get('text'),str) or len(row['text'])>600:raise ValueError('subtitle')
        start,end=float(row.get('start',0)),float(row.get('end',0))
        if not math.isfinite(start) or not math.isfinite(end) or start<0 or end<start:raise ValueError('time')
        result['subtitles'].append({'text':row['text'],'start':start,'end':end})
        result['subtitles'][-1].update(text_extent(row['text'],row))
    collection=data.get('collection',{})
    if not isinstance(collection,dict):raise ValueError('collection')
    result['collection']={k:str(collection.get(k,''))[:200] for k in ('subtitle_status','subtitle_label','subtitle_method','comments_method','comments_scope')}
    result['collection']['subtitle_total']=max(0,min(100000,int(collection.get('subtitle_total',0))))
    notes=collection.get('notes',[])
    result['collection']['notes']=[str(n)[:200] for n in notes[:10]] if isinstance(notes,list) else []
    result['collection']['subtitle_sampled']=bool(collection.get('subtitle_sampled',False))
    result['collection']['request_id']=str(collection.get('request_id',''))[:100]
    result['collection']['subtitle_retained']=len(result['subtitles'])
    result['collection']['subtitle_truncated_rows']=sum(r['truncated'] for r in result['subtitles'])
    diagnostics=normalize_subtitle_diagnostics(collection.get('subtitle_diagnostics'))
    if diagnostics is not None:
        result['collection']['subtitle_diagnostics']=diagnostics
    if sum(len(c['text']) for c in result['comments'])+sum(len(s['text']) for s in result['subtitles'])+len(result['description'])+len(result['supplement'])>40000:raise ValueError('length')
    return result


def text_extent(text, metadata):
    """原始长度属于采集端声明；旧材料未知时保持None，不伪造原长度。"""
    original=metadata.get('original_length')
    if original is not None and (isinstance(original,bool) or not isinstance(original,int) or original<len(text)):
        raise ValueError('original_length')
    return {'original_length':original,'retained_length':len(text),
            'truncated':bool(metadata.get('truncated',False)) or (original is not None and original>len(text))}

def normalize_subtitle_diagnostics(value):
    """STEP 9：返回有限诊断字典，缺失返回None；不接收任意字段或URL，不修改输入。"""
    if not isinstance(value, dict):
        return None
    result={'observer_version':str(value.get('observer_version',''))[:40],
            'initial_state_checked':bool(value.get('initial_state_checked',False))}
    for key, ceiling in (('player_responses',1000000),('track_count',20),('attempted_tracks',20),('text_track_count',1000)):
        count=value.get(key,0)
        if isinstance(count,bool) or not isinstance(count,int) or count<0 or count>ceiling:
            raise ValueError('subtitle_diagnostics')
        result[key]=count
    allowed={'network_or_cors','timeout','invalid_json','response_too_large','empty_or_invalid_body','player_metadata_rejected'}
    errors=value.get('read_errors',[])
    if not isinstance(errors,list):raise ValueError('subtitle_diagnostics')
    result['read_errors']=[]
    for reason in errors[:8]:
        http=isinstance(reason,str) and len(reason)==8 and reason.startswith('http_') and reason[5:].isdigit() and 100<=int(reason[5:])<=599
        if isinstance(reason,str) and (reason in allowed or http) and reason not in result['read_errors']:
            result['read_errors'].append(reason)
    return result


def settings():
    from config import provider_settings
    return provider_settings()


