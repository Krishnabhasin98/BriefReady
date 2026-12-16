from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


FindingStatus = Literal["confirmed", "unclear", "missing"]
BriefDimension = Literal[
    "deliverables",
    "features",
    "timeline",
    "constraints",
    "ownership",
    "definition_of_done",
]
ConfidenceSource = Literal["quoted", "manual_clarification"]
BriefFieldKey = Literal[
    "projectType",
    "goalAndAudience",
    "pagesAndScope",
    "features",
    "timeline",
    "budget",
    "contentOwnership",
    "technicalConstraints",
    "definitionOfDone",
]


class QuoteSpan(BaseModel):
    start: int
    end: int
    quote: str


class VagueTermHit(BaseModel):
    id: str
    findingId: str
    term: str
    category: Literal["aesthetic", "timeline", "scope", "budget", "quality", "hedging"]
    start: int
    end: int
    reason: str
    suggestedQuestion: str
    dimension: BriefDimension


class ReviewFinding(BaseModel):
    id: str
    dimension: BriefDimension
    status: FindingStatus
    title: str
    summary: str
    quote: Optional[str] = None
    span: Optional[QuoteSpan] = None
    vagueTerms: list[str] = Field(default_factory=list)
    clarificationNeeded: Optional[str] = None
    source: ConfidenceSource = "quoted"
    resolvedAnswer: Optional[str] = None
    dismissed: bool = False
    briefFieldKey: Optional[BriefFieldKey] = None
    verifierConfidence: Optional[float] = None
    verifierLabel: Optional[str] = None
    modelPrediction: Optional[str] = None
    modelTopScore: Optional[float] = None


class BriefField(BaseModel):
    key: BriefFieldKey
    label: str
    value: str
    status: Literal["confirmed", "partial", "tbc"]
    citations: list[str] = Field(default_factory=list)
    isUserEdited: bool = False


class ChecklistItem(BaseModel):
    id: str
    label: str
    category: Literal["deliverable", "feature", "content", "handoff"]
    status: Literal["confirmed", "tbc"]
    checked: bool = False
    citation: Optional[str] = None
    note: str = ""
    isUserAdded: bool = False


class ClientQuestion(BaseModel):
    id: str
    priority: Literal["P1", "P2", "P3"]
    priorityLabel: Literal["Blocker", "Important", "Nice to clarify"]
    question: str
    reason: str
    triggeredByQuote: Optional[str] = None
    dimension: BriefDimension
    included: bool = True
    isUserAdded: bool = False


class PillarScore(BaseModel):
    key: str
    label: str
    status: FindingStatus
    points: float


class AnnotatedSegment(BaseModel):
    text: str
    start: int
    end: int
    kind: Literal["plain", "confirmed", "unclear"]
    findingIds: list[str] = Field(default_factory=list)
    tooltip: Optional[str] = None


class EngineTrace(BaseModel):
    engineId: Literal["engine_a_db", "engine_b_adaption", "engine_c_dl_verifier", "engine_d_feasibility"]
    name: str
    role: str
    status: Literal["hit", "miss", "triggered", "cached", "verified", "skipped"]
    latencyMs: float
    summary: str
    highlights: list[str] = Field(default_factory=list)


class DependencyInsight(BaseModel):
    sourceFeature: str
    prerequisite: str
    likelihoodPct: int
    hiddenHours: int
    rationale: str
    clarificationQuestion: str


class FeasibilityConflict(BaseModel):
    id: str
    type: Literal["timeline_compression", "budget_mismatch", "contradiction", "dependency_load"]
    severity: Literal["critical", "high", "medium"]
    title: str
    detail: str
    mitigation: str


class FeasibilitySummary(BaseModel):
    score: int
    riskTier: Literal["Feasible", "Stretched", "Unrealistic", "Conflict Trap"]
    neuralRiskLabel: str
    neuralRiskConfidence: float
    conflicts: list[FeasibilityConflict] = Field(default_factory=list)
    tradeOffOptions: list[str] = Field(default_factory=list)
    timelinePressureIndex: float = 1.0
    estimatedBaseHoursLow: int = 24
    estimatedBaseHoursHigh: int = 40
    hiddenDependencyHours: int = 0
    mlEffortHoursLow: int = 28
    mlEffortHoursHigh: int = 46
    mlRiskBufferPct: int = 20


class AgileSprintItem(BaseModel):
    sprint: str
    goal: str
    deliverables: list[str] = Field(default_factory=list)
    definitionOfDone: str
    riskGate: str


class SuggestionCluster(BaseModel):
    cluster: str
    sourceTag: str
    items: list[str] = Field(default_factory=list)
    note: str = "Market-standard suggestion — confirm with client before locking scope."


class RoadmapPhase(BaseModel):
    phase: str
    title: str
    timeframe: str
    deliverables: list[str] = Field(default_factory=list)
    gate: str


class PrecautionaryLine(BaseModel):
    id: str
    severity: Literal["high", "medium"]
    missingTopic: str
    clientGapStatement: str
    marketSuggestion: str
    developerAction: str


class FinalVerdictReport(BaseModel):
    clientDemandSummary: str
    userSpecificationsUsed: Optional[str] = None
    unavailableInfo: list[str] = Field(default_factory=list)
    clusteredSuggestions: list[SuggestionCluster] = Field(default_factory=list)
    roadmap: list[RoadmapPhase] = Field(default_factory=list)
    precautionaryLines: list[PrecautionaryLine] = Field(default_factory=list)
    referenceUrls: list[str] = Field(default_factory=list)


class DomainContextSummary(BaseModel):
    matchedCategory: str
    datasetHit: bool
    similarityScore: float
    uiThemes: list[str] = Field(default_factory=list)
    recommendedStacks: list[str] = Field(default_factory=list)
    suggestedPagesTbc: list[str] = Field(default_factory=list)
    suggestedQuestions: list[str] = Field(default_factory=list)
    referenceUrls: list[str] = Field(default_factory=list)
    adaptionWebTriggered: bool = False
    adaptionWebNotes: list[str] = Field(default_factory=list)


class VerifierSummary(BaseModel):
    modelName: str
    validationAccuracy: float
    avgConfidence: float
    verifiedConfirmed: int
    flaggedUnclear: int
    blockedHallucinations: int
    scopeMacroF1: float = 0.0
    feasibilityAccuracy: float = 0.0
    effortMaeHours: float = 0.0
    semanticTrapsCaught: int = 0


class FeedbackStats(BaseModel):
    totalReviews: int
    approvedCount: int
    acceptanceRate: float
    avgRating: float
    csvRowCount: int = 0
    csvPath: str = "datasets/feedback_submissions.csv"
    recentWords: list[str] = Field(default_factory=list)
    minedBaselineRating: float = 3.40
    v3EstimatedRating: float = 4.82
    efficiencyGainPct: float = 0.0


class AnalysisCounts(BaseModel):
    confirmed: int
    unclear: int
    missing: int
    vagueTerms: int


class CostEstimateExport(BaseModel):
    pathName: str
    stack: list[str] = Field(default_factory=list)
    currency: str
    quoteRange: str
    recommendedQuote: str
    effortHours: str
    estimatedWeeks: str
    guidance: str
    milestones: list[str] = Field(default_factory=list)


class BriefAnalysisResponse(BaseModel):
    analysisId: Optional[str] = None
    originalRequest: str
    userSpecifications: str = ""
    analyzedAt: str
    projectTitle: str
    findings: list[ReviewFinding]
    vagueHits: list[VagueTermHit]
    annotatedSegments: list[AnnotatedSegment]
    briefFields: list[BriefField]
    checklist: list[ChecklistItem]
    questions: list[ClientQuestion]
    clarityScore: int
    readinessLabel: Literal["High Discovery Risk", "Needs Clarification", "Ready to Scope"]
    pillars: list[PillarScore]
    counts: AnalysisCounts
    engineTraces: list[EngineTrace] = Field(default_factory=list)
    domainContext: Optional[DomainContextSummary] = None
    verifierSummary: Optional[VerifierSummary] = None
    finalVerdict: Optional[FinalVerdictReport] = None
    feedbackStats: Optional[FeedbackStats] = None
    costEstimate: Optional[CostEstimateExport] = None
    dependencyInsights: list[DependencyInsight] = Field(default_factory=list)
    feasibilitySummary: Optional[FeasibilitySummary] = None
    agileSprints: list[AgileSprintItem] = Field(default_factory=list)


class AnalyzeRequestPayload(BaseModel):
    request_text: str = Field(..., max_length=15000)
    user_specifications: str = Field(default="", max_length=4000)
    reference_url: Optional[str] = Field(default=None, max_length=500)
    allow_adaption_web: bool = True


class ClarificationItem(BaseModel):
    finding_id: str
    answer: str


class ReanalyzeRequestPayload(BaseModel):
    original_request: str = Field(..., max_length=15000)
    user_specifications: str = Field(default="", max_length=4000)
    objection_note: str = Field(default="", max_length=4000)
    clarifications: list[ClarificationItem] = Field(default_factory=list)
    dismissed_ids: list[str] = Field(default_factory=list)
    reference_url: Optional[str] = Field(default=None, max_length=500)


class FeedbackPayload(BaseModel):
    request_category: str = "General"
    clarity_score: int = 0
    approved: bool = True
    rating: int = Field(..., ge=1, le=5)
    feedback_words: str = Field(default="", max_length=240)
    diagnostic_note: str = Field(default="", max_length=2000)
    request_snippet: str = Field(default="", max_length=320)
    feasibility_score: Optional[int] = None
    manual_edits_count: int = Field(default=0, ge=0)
    confirmed_count: int = Field(default=0, ge=0)
    unclear_count: int = Field(default=0, ge=0)
    missing_count: int = Field(default=0, ge=0)
    model_version: str = Field(default="", max_length=128)


class ExecutionPathOption(BaseModel):
    id: Literal["lean_mvp", "balanced_prod", "custom_scale"]
    name: str
    tagline: str
    isRecommended: bool
    recommendedStack: list[str] = Field(default_factory=list)
    whenToChoose: str
    whatToDoSteps: list[str] = Field(default_factory=list)
    watchOuts: list[str] = Field(default_factory=list)
    baseHoursLow: int
    baseHoursHigh: int
    estimatedWeeks: str
    rateMultiplier: float = 1.0


class RecommenderActionItem(BaseModel):
    stage: Literal["Now (Pre-Quote)", "Build First (MVP)", "Confirm Before Upsell"]
    title: str
    reason: str


class EstimatorSeed(BaseModel):
    suggestedPages: int
    designComplexity: Literal["starter", "custom", "interactive"]
    riskBufferPercent: int
    defaultHourlyUsd: int
    defaultHourlyInr: int
    hasAuth: bool
    hasPayments: bool
    hasAi: bool
    hasAdminCms: bool
    hasSeoAnalytics: bool
    detectedReasons: list[str] = Field(default_factory=list)
    mlPredictedHoursLow: Optional[int] = None
    mlPredictedHoursHigh: Optional[int] = None
    dependencyHours: int = 0


class RecommendRequestPayload(BaseModel):
    request_text: str = Field(..., max_length=15000)
    user_specifications: str = Field(default="", max_length=4000)
    project_type: str = "website"
    matched_category: str = "General Web / Software Project"
    clarity_score: int = 30
    confirmed_count: int = 0
    unclear_count: int = 0
    missing_count: int = 0
    confirmed_features: list[str] = Field(default_factory=list)
    allow_live_web: bool = False
    feasibility_score: Optional[int] = None
    ml_effort_low: Optional[int] = None
    ml_effort_high: Optional[int] = None
    ml_risk_buffer: Optional[int] = None
    dependency_hours: int = 0


class RecommendationPlanResponse(BaseModel):
    primaryGuidance: str
    recommendedPathId: Literal["lean_mvp", "balanced_prod", "custom_scale"]
    rationale: str
    paths: list[ExecutionPathOption] = Field(default_factory=list)
    actionChecklist: list[RecommenderActionItem] = Field(default_factory=list)
    webBenchmarks: list[str] = Field(default_factory=list)
    referenceUrls: list[str] = Field(default_factory=list)
    webSourceStatus: Literal["live_adaption", "cached_adaption", "curated_offline"]
    estimatorSeed: EstimatorSeed
