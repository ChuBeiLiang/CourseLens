"""STEP 10：Agent契约。参数、工具结果、最终报告分别校验，未知字段明确拒绝。

这些模型是接口边界，不是事实判定器。引用与角色规则在agent_validation中继续检查。
"""
from typing import List, Literal, Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field, field_validator

Kind = Literal['title', 'description', 'subtitle', 'comment', 'supplement']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class GetMaterialsArgs(StrictModel):
    kinds: List[Kind] = Field(default_factory=list, max_length=5)
    max_chars: int = Field(default=1200, ge=200, le=2000)


class SearchMaterialsArgs(StrictModel):
    terms: List[str] = Field(min_length=1, max_length=8)
    kinds: List[Kind] = Field(default_factory=list, max_length=5)
    max_results: int = Field(default=4, ge=1, le=5)
    context: int = Field(default=1, ge=0, le=2)

    @field_validator('terms')
    @classmethod
    def clean_terms(cls,values):
        if any(not value.strip() or len(value)>80 for value in values):raise ValueError('每个关键词需要1到80字符')
        return list(dict.fromkeys(value.strip() for value in values))


class SearchSourcesArgs(StrictModel):
    query: str = Field(min_length=2, max_length=200)
    purpose: Literal['identity', 'authorization', 'course'] = 'identity'
    max_results: int = Field(default=3, ge=1, le=5)


class ReadSourceArgs(StrictModel):
    candidate_id: str = Field(min_length=1, max_length=40)
    offset: int = Field(default=0, ge=0, le=500000)
    max_chars: int = Field(default=1600, ge=200, le=2400)


class EvidenceChunk(StrictModel):
    evidence_id: str
    text: str = Field(max_length=2400)
    kind: str
    role: str
    url: str
    start: Optional[float] = None
    end: Optional[float] = None
    start_char: int = 0
    end_char: int = 0
    document_id: Optional[str] = None
    fetched_at: Optional[str] = None


class SourceCandidate(StrictModel):
    id: str = Field(max_length=40)
    url: str = Field(max_length=4000)
    title: str = Field(max_length=300)
    note: str = Field(max_length=300)
    read_status: Literal['candidate','fetched'] = 'candidate'
    document_id: Optional[str] = None


class ToolResult(StrictModel):
    status: Literal['ok', 'empty', 'error', 'budget_exhausted']
    summary: str = Field(max_length=1000)
    evidence: List[EvidenceChunk] = Field(default_factory=list, max_length=9)
    candidates: List[SourceCandidate] = Field(default_factory=list, max_length=5)
    coverage: Dict[str, Any] = Field(default_factory=dict)
    error_code: Optional[str] = None
    truncated: bool = False


class Citation(StrictModel):
    evidence_id: str = Field(min_length=1, max_length=100)
    quote: str = Field(min_length=1, max_length=300)
    relation: Literal['supports', 'contradicts', 'context'] = 'supports'


class AgentFinding(StrictModel):
    category: str = Field(min_length=1, max_length=100)
    explanation: str = Field(min_length=1, max_length=600)
    citation: Citation


Status = Literal['completed', 'not_applicable', 'insufficient_evidence', 'budget_exhausted', 'tool_failed', 'not_assessed']


class MarketingResult(StrictModel):
    status: Status
    verdict: Literal['marketing_signals', 'no_clear_signals', 'insufficient_evidence', 'not_assessed']
    summary: str = Field(min_length=1, max_length=1200)
    citations: List[Citation] = Field(default_factory=list, max_length=8)
    findings: List[AgentFinding] = Field(default_factory=list, max_length=8)
    limitations: List[str] = Field(default_factory=list, max_length=8)


class IdentityClaim(StrictModel):
    claim: str = Field(min_length=1, max_length=300)
    claim_citation: Citation  # 必须先定位“谁在材料里作了什么声明”。
    verdict: Literal['supported', 'contradicted', 'insufficient_evidence']
    entity_match: Literal['matched', 'ambiguous', 'not_established']
    source_role: Literal['institution_official', 'authorization_issuer', 'self_claim', 'third_party', 'unknown']
    summary: str = Field(min_length=1, max_length=800)
    citations: List[Citation] = Field(default_factory=list, max_length=6)


class IdentityResult(StrictModel):
    status: Status
    summary: str = Field(min_length=1, max_length=1200)
    claims: List[IdentityClaim] = Field(default_factory=list, max_length=5)
    limitations: List[str] = Field(default_factory=list, max_length=8)


class TitleComparison(StrictModel):
    promise: str = Field(min_length=1, max_length=300)
    promise_kind: Literal['content', 'outcome', 'series']
    title_citation: Citation
    verdict: Literal['aligned', 'contradicted', 'not_covered', 'insufficient_evidence']
    summary: str = Field(min_length=1, max_length=800)
    citations: List[Citation] = Field(default_factory=list, max_length=6)


class TitleResult(StrictModel):
    status: Status
    summary: str = Field(min_length=1, max_length=1200)
    comparisons: List[TitleComparison] = Field(default_factory=list, max_length=5)
    limitations: List[str] = Field(default_factory=list, max_length=8)


class AgentReport(StrictModel):
    marketing: MarketingResult
    identity: IdentityResult
    title_analysis: TitleResult
    unresolved_questions: List[str] = Field(default_factory=list, max_length=10)


# 注册表既供执行器校验，也生成同一份JSON Schema给模型，避免两边参数约定漂移。
TOOL_MODELS = {'get_materials': GetMaterialsArgs, 'search_materials': SearchMaterialsArgs,
               'search_sources': SearchSourcesArgs, 'read_source': ReadSourceArgs}
TOOL_DESCRIPTIONS = {
    'get_materials': '查看当前视频概况、标题和材料缺口；仅返回有限预览，不联网。',
    'search_materials': '按一组关键词OR匹配简介/字幕/评论/补充，返回连续原文与相邻字幕；未命中不代表不存在。',
    'search_sources': '按具体查询搜索讲师、机构、授权或课程的公开候选；结果只是线索，需read_source读取正文。',
    'read_source': '凭当前调查已返回的candidate_id读取公开HTML正文片段；可用offset翻到后文，不接受任意URL。',
}


def tool_definitions():
    """从Pydantic生成供应商兼容的tools列表；执行前仍会在本机校验一次。"""
    return [dict(type='function', function=dict(name=name, description=TOOL_DESCRIPTIONS[name],
                 parameters=model.model_json_schema())) for name, model in TOOL_MODELS.items()]
