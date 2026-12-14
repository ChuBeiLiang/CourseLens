"""STEP 2：Pydantic接口模型，不是数据库表，也不替代core的引文校验。"""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator
from agent_schemas import AgentReport


class Extent(BaseModel):
    """单条文本的范围。原始长度允许未知，保留长度由service重新计算。"""
    original_length: Optional[int] = Field(default=None, ge=0, strict=True)
    retained_length: Optional[int] = Field(default=None, ge=0, strict=True)
    truncated: bool = False


class CommentInput(Extent):
    text: str = Field(default='', max_length=3000, strict=True)
    role: str = Field(default='普通评论，作者身份未核验', max_length=100, strict=True)
    comment_id: str = Field(default='', max_length=80)
    source: str = Field(default='loaded_dom', max_length=80)
    pinned: bool = False


class SubtitleInput(Extent):
    text: str = Field(max_length=600, strict=True)
    start: float = Field(default=0, ge=0, allow_inf_nan=False)
    end: float = Field(default=0, ge=0, allow_inf_nan=False)

    @model_validator(mode='after')
    def check_time_order(self):
        # Field检查单字段；跨字段的结束时间>=开始时间在这里检查。
        if self.end < self.start:
            raise ValueError('字幕结束时间不能早于开始时间')
        return self


class SubtitleDiagnosticsInput(BaseModel):
    """STEP 9：只接收有限诊断信息，不包含字幕签名URL、Cookie或原始错误响应。"""
    observer_version: str = Field(default='', max_length=40)
    player_responses: int = Field(default=0, ge=0, le=1000000)
    track_count: int = Field(default=0, ge=0, le=20)
    attempted_tracks: int = Field(default=0, ge=0, le=20)
    text_track_count: int = Field(default=0, ge=0, le=1000)
    initial_state_checked: bool = False
    read_errors: List[str] = Field(default_factory=list, max_length=8)


class CollectionInput(BaseModel):
    subtitle_status: str = Field(default='', max_length=200)
    subtitle_label: str = Field(default='', max_length=200)
    subtitle_method: str = Field(default='', max_length=200)
    comments_method: str = Field(default='', max_length=200)
    comments_scope: str = Field(default='', max_length=200)
    subtitle_total: int = Field(default=0, ge=0, le=100000)
    subtitle_sampled: bool = False
    request_id: str = Field(default='', max_length=100)
    notes: List[str] = Field(default_factory=list, max_length=10)
    subtitle_diagnostics: Optional[SubtitleDiagnosticsInput] = None


class CaptureInput(BaseModel):
    """请求体：先由Pydantic检查嵌套类型，再由service执行URL等业务规则。"""
    url: str = Field(max_length=1000, strict=True)
    title: str = Field(max_length=500, strict=True)
    description: str = Field(default='', max_length=10000, strict=True)
    uploader: str = Field(default='', max_length=300, strict=True)
    uploader_url: str = Field(default='', max_length=1000, strict=True)
    supplement: str = Field(default='', max_length=20000, strict=True)
    captured_at: str = Field(default='', max_length=100, strict=True)
    comments: List[CommentInput] = Field(default_factory=list, max_length=30)
    subtitles: List[SubtitleInput] = Field(default_factory=list, max_length=500)
    collection: CollectionInput = Field(default_factory=CollectionInput)

    model_config = ConfigDict(json_schema_extra={'examples': [{
        'url': 'https://www.bilibili.com/video/BVexample?p=2',
        'title': '课程示例', 'description': '这是用于演示的数据。',
        'comments': [], 'subtitles': [{'text': '示例字幕', 'start': 1.5, 'end': 3}],
        'collection': {'subtitle_status': 'ready', 'subtitle_total': 1}
    }]})


class ErrorResponse(BaseModel):
    detail: str = Field(description='可直接显示给用户的说明，不含密钥或底层异常原文')


class RunCreated(BaseModel):
    id: str = Field(description='24位十六进制任务ID；返回时调查可能仍排队')


class HealthResponse(BaseModel):
    ok: bool
    service: str


class ConfigResponse(BaseModel):
    key_configured: bool
    model: str
    search_enabled: bool
    daily_run_limit: int
    investigation_mode: str = 'baseline'


class HistoricalModel(BaseModel):
    # 响应模型保留未知历史字段，避免响应序列化时把旧报告内容悄悄删掉。
    model_config = ConfigDict(extra='allow')


class EvidenceResponse(HistoricalModel):
    id: str
    text: str
    kind: str
    role: str
    url: str
    start: Optional[float] = None
    end: Optional[float] = None


class FindingResponse(HistoricalModel):
    category: str
    evidence_id: str
    quote: str
    explanation: str
    role: str
    method: str


class AssessmentResponse(HistoricalModel):
    verdict: str
    summary: str
    evidence_ids: List[str] = Field(default_factory=list)


class SourceResponse(HistoricalModel):
    id: str
    url: str
    title: str


class ReportResponse(HistoricalModel):
    """排队时可为{}；旧报告可缺assessment，不能强制补一个新的判断。"""
    evidence: List[EvidenceResponse] = Field(default_factory=list)
    findings: List[FindingResponse] = Field(default_factory=list)
    assessment: Optional[AssessmentResponse] = None
    sources: List[SourceResponse] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    provider_status: Dict[str, str] = Field(default_factory=dict)
    usage: Dict[str, Any] = Field(default_factory=dict)
    # STEP 10：新报告给/docs明确契约；旧报告可缺这些字段，保持历史兼容。
    agent_results: Optional[AgentReport] = None
    coverage: Dict[str, Any] = Field(default_factory=dict)
    validation_warnings: List[str] = Field(default_factory=list)
    agent_budget: Dict[str, Any] = Field(default_factory=dict)


class RunSummary(BaseModel):
    id: str
    created: str
    status: str


class RunEvent(HistoricalModel):
    id: Optional[int] = None
    time: str
    message: str


class RunDetail(RunSummary):
    # 历史材料不套当前输入限制：旧材料也应完整读取，不能因新规则读不出来。
    payload: Dict[str, Any]
    result: ReportResponse
    events: List[RunEvent]
    # STEP 5/6：档案元信息独立于不可变快照和模型报告。
    favorite: bool = False
    note: str = ''
    category_id: Optional[int] = None
    versions: Dict[str, Any] = Field(default_factory=dict)
    queue_ms: Optional[int] = None
    updated: Optional[str] = None


# STEP 5–8：这些是HTTP响应契约，不是新数据库表；/docs据此展示返回字段。
class ArchiveSummary(RunSummary):
    title: str
    uploader: str
    favorite: bool
    note: str
    category_id: Optional[int] = None
    category_name: Optional[str] = None
    verdict: Optional[str] = None


class RunPage(BaseModel):
    items: List[ArchiveSummary]
    total: int
    page: int
    page_size: int


class CategoryResponse(BaseModel):
    id: int
    name: str
    count: int


class StatisticsResponse(BaseModel):
    unit: str
    categories: List[CategoryResponse]
    unclassified: int


class StepResponse(BaseModel):
    id: int
    name: str
    attempt: int
    status: str
    started: Optional[str] = None
    ended: Optional[str] = None
    duration_ms: Optional[int] = None
    timings: Optional[Dict[str, Any]] = None
    usage: Optional[Dict[str, Any]] = None
    error_id: Optional[str] = None
    error_type: Optional[str] = None
    versions: Optional[Dict[str, Any]] = None


class ReviewResponse(BaseModel):
    id: int
    verdict: str
    note: str
    created: str
