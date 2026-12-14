"""STEP 10：结构校验之后的证据关联检查；只核对实际工具输出，不让模型自建证据ID。"""
import copy
from agent_schemas import AgentReport


def empty_report(reason,status='not_assessed'):
    """预算/外部错误也形成完整三功能报告，不能用空对象冒充调查成功。"""
    return AgentReport.model_validate({
        'marketing':{'status':status,'verdict':'not_assessed','summary':reason},
        'identity':{'status':status,'summary':reason},
        'title_analysis':{'status':status,'summary':reason},'unresolved_questions':[reason]})


def citation_ok(citation,tools):
    """必须在该ID实际交给模型的某个连续片段内逐字匹配，不能从不同片段拼接引用。"""
    return citation.evidence_id in tools.bank and bool(citation.quote.strip()) and any(citation.quote in text for text in tools.seen.get(citation.evidence_id,[]))


def attributable(evidence):
    """普通评论可以作为语境，但不能变成UP主自己的推广/身份声明。"""
    return evidence['kind']!='comment' or evidence['role']=='页面账号ID与UP一致'


def validate_report(proposed,tools):
    """返回(校验后报告,警告)。不验证现实事实真假；身份关联/来源权威仍需人工复核。"""
    report=AgentReport.model_validate(proposed).model_copy(deep=True);warnings=[]
    marketing=report.marketing
    accepted=[f for f in marketing.findings if citation_ok(f.citation,tools) and attributable(tools.bank[f.citation.evidence_id])]
    citations=[c for c in marketing.citations if citation_ok(c,tools)]
    changed=len(accepted)!=len(marketing.findings) or len(citations)!=len(marketing.citations)
    marketing.findings=accepted;marketing.citations=citations
    if marketing.verdict=='marketing_signals':
        if not accepted:
            marketing.verdict='insufficient_evidence';marketing.status='insufficient_evidence'
            marketing.summary='没有可定位并可归属的有效推广引文，当前不足以作出正向判断。';changed=True
        else:
            marketing.citations=[f.citation for f in accepted]
            if changed:marketing.summary='已采集材料中有可核对的推广或引流线索，以下展示能够在原文中找到的依据。'
    elif marketing.verdict=='no_clear_signals':
        substantial=any(tools.bank[c.evidence_id]['kind'] in ('description','subtitle','supplement') for c in citations)
        if changed or accepted or not substantial:
            marketing.verdict='insufficient_evidence';marketing.status='insufficient_evidence'
            marketing.summary='材料覆盖或引用不足，不能把缺少证据解释成没有营销。';changed=True
    if changed:warnings.append('部分模型判断未找到对应原句，或来自无法确认属于UP主的评论，因此未作为结论依据。原始采集材料仍保留。')

    identity=report.identity;claims=[];identity_changed=False
    for claim in identity.claims:
        if not citation_ok(claim.claim_citation,tools) or tools.bank[claim.claim_citation.evidence_id]['kind']=='web':
            identity_changed=True;continue
        valid=[c for c in claim.citations if citation_ok(c,tools)]
        web=[c for c in valid if tools.bank[c.evidence_id]['kind']=='web']
        required='contradicts' if claim.verdict=='contradicted' else 'supports'
        enough=(attributable(tools.bank[claim.claim_citation.evidence_id]) and claim.entity_match=='matched'
                and claim.source_role in ('institution_official','authorization_issuer') and any(c.relation==required for c in web))
        if claim.verdict!='insufficient_evidence' and (not enough or len(valid)!=len(claim.citations)):
            claim.verdict='insufficient_evidence'
            claim.summary='未建立声明对象与可关联官方正文依据的完整对应；同名或搜索摘要不足以确认。'
            identity_changed=True
        claim.citations=valid;claims.append(claim)
    identity.claims=claims
    if identity_changed:
        identity.status='insufficient_evidence';identity.summary='部分身份声明缺少可关联的公开依据，请逐项查看核对结果。'
        warnings.append('身份结论已检查声明定位、同一对象及网页正文依据。')
    if not claims and identity.status=='completed':
        identity.status='not_applicable';identity.summary='本次报告未定位到可核验的身份声明；范围仅为已查阅材料。'

    title=report.title_analysis;comparisons=[];title_changed=False
    for comparison in title.comparisons:
        if not citation_ok(comparison.title_citation,tools) or tools.bank[comparison.title_citation.evidence_id]['kind']!='title':
            title_changed=True;continue
        content=[c for c in comparison.citations if citation_ok(c,tools) and tools.bank[c.evidence_id]['kind'] in ('description','subtitle','supplement')]
        if comparison.promise_kind in ('outcome','series'):
            comparison.verdict='insufficient_evidence'
            comparison.summary=('学习效果、就业等承诺不能仅由当前视频片段验证。' if comparison.promise_kind=='outcome' else '当前分P及已采集片段不能代表整套课程完整覆盖。')
            title_changed=True
        elif comparison.verdict in ('aligned','contradicted'):
            relation='contradicts' if comparison.verdict=='contradicted' else 'supports'
            if not any(c.relation==relation for c in content) or len(content)!=len(comparison.citations):
                comparison.verdict='not_covered';comparison.summary='当前片段未提供足够对照依据；未提到不等于存在矛盾。';title_changed=True
        comparison.citations=content;comparisons.append(comparison)
    title.comparisons=comparisons
    if title_changed:
        title.summary='已按可用内容核对标题承诺，效果承诺及未覆盖部分单独列为信息缺口。'
        if not comparisons or all(c.verdict in ('not_covered','insufficient_evidence') for c in comparisons):title.status='insufficient_evidence'
        warnings.append('标题核对只覆盖当前分P和已采集片段，不推断未读内容。')
    if not comparisons and title.status=='completed':
        title.status='insufficient_evidence';title.summary='没有可定位的标题承诺与内容对照条目。'
    return report,warnings
