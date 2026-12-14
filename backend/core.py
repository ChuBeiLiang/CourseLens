"""CourseLens: local evidence checks, independent of model availability."""
from urllib.parse import urlsplit

VALIDATION_VERSION = 'quote-coverage-v3'


def safe_url(value):
    try:
        u = urlsplit(str(value))
        return u.scheme in ('https', 'http') and bool(u.hostname) and not u.username and not u.password
    except ValueError:
        return False

def evidence_from_request(data):
    evidence = []
    def add(text, kind, role, url, **metadata):
        if text.strip():
            evidence.append(dict(id=f'E{len(evidence)+1}', text=text, kind=kind, role=role, url=url,
                                 verification='page_capture' if kind != 'supplement' else 'user_supplied',**metadata))
    add(data['title'], 'title', '页面标题', data['url'])
    add(data['description'], 'description', '视频简介，作者归属待人工确认', data['url'])
    for c in data['comments']:
        add(c['text'], 'comment', c['role'], data['url'],comment_id=c.get('comment_id',''),pinned=c.get('pinned',False),
            original_length=c.get('original_length'),retained_length=c.get('retained_length',len(c['text'])),truncated=c.get('truncated',False))
    for row in data.get('subtitles',[]):
        separator='&' if '?' in data['url'] else '?'
        add(row['text'],'subtitle','视频字幕（可能为自动生成）',data['url']+separator+'t='+str(int(row['start'])),start=row['start'],end=row['end'],
            original_length=row.get('original_length'),retained_length=row.get('retained_length',len(row['text'])),truncated=row.get('truncated',False))
    add(data.get('supplement', ''), 'supplement', '用户补充，来源及作者未经核验', data['url'])
    return evidence


def validate_findings(items, evidence):
    index = {e['id']: e for e in evidence}
    accepted, rejected = [], 0
    for item in items[:30]:
        if not isinstance(item, dict):
            rejected += 1
            continue
        evidence_id = item.get('evidence_id')
        e = index.get(evidence_id) if isinstance(evidence_id, str) else None
        quote = item.get('quote', '')
        if not e or not isinstance(quote, str) or not quote.strip() or quote not in e['text']:
            rejected += 1
            continue
        accepted.append(dict(category=str(item.get('category', '待核查线索'))[:100],
            evidence_id=e['id'], quote=quote[:1000], explanation=str(item.get('explanation', ''))[:1600],
            role=e['role'], method='model_checked_quote',source_url=e['url'],start=e.get('start')))
    return accepted, rejected


def validate_assessment(item, evidence, findings, rejected=0):
    """检查整体判断的格式和证据关联；这不能证明模型的语义理解正确。"""
    fallback = dict(verdict='insufficient_evidence',
        summary='模型判断或部分引文未通过核对，暂不能给出完整判断；请查看已采集材料和通过核对的线索。',
        evidence_ids=[], method='validation_fallback')
    if not isinstance(item, dict):
        return fallback
    verdict = item.get('verdict')
    summary = item.get('summary')
    refs = item.get('evidence_ids')
    index = {e['id'] for e in evidence}
    if (verdict not in ('marketing_signals', 'no_clear_signals', 'insufficient_evidence')
            or not isinstance(summary, str) or not summary.strip()
            or not isinstance(refs, list) or len(refs) > 12
            or any(not isinstance(ref, str) or ref not in index for ref in refs)):
        return fallback
    if verdict != 'insufficient_evidence' and not refs:
        return fallback
    if rejected:
        supported = list(dict.fromkeys(f['evidence_id'] for f in findings if f['evidence_id'] in refs))
        if verdict == 'marketing_signals' and supported:
            return dict(verdict=verdict, evidence_ids=supported,
                        summary='已采集材料中仍有通过原文核对的营销或引流线索，请查看下方保留的证据。',
                        method='model_partial_validation',
                        validation_warning=f'{rejected}条模型引文未通过逐字核对，已排除；原总结未沿用，当前判断仅引用保留证据。')
        return fallback
    if verdict == 'marketing_signals' and not any(f['evidence_id'] in refs for f in findings):
        return fallback
    if verdict == 'no_clear_signals' and findings:
        return fallback
    if verdict == 'no_clear_signals' and not any(e['kind'] in ('description','subtitle','supplement') and e['text'].strip() for e in evidence):
        return dict(verdict='insufficient_evidence',summary='只有标题或评论，缺少简介、字幕等实质材料，不能作出未见明确线索的判断。',evidence_ids=[],method='coverage_guard')
    return dict(verdict=verdict, summary=summary.strip()[:1600],
                evidence_ids=list(dict.fromkeys(refs)), method='model')

def collect_sources(search_info):
    result, seen = [], set()
    for info in search_info:
        for s in info.get('search_results', []):
            url = s.get('url', '')
            if not safe_url(url) or url in seen:
                continue
            seen.add(url)
            result.append(dict(id=f'S{len(result)+1}', url=url, title=str(s.get('title', url)),
                verification='search_candidate_only',
                note='阿里云搜索返回的候选；本地尚未获取正文、核验发布时间或完成片段对照。'))
    return result[:20]
