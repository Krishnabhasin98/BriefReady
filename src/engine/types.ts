export type FindingStatus = 'confirmed' | 'unclear' | 'missing';

export type BriefDimension =
  | 'deliverables'
  | 'features'
  | 'timeline'
  | 'constraints'
  | 'ownership'
  | 'definition_of_done';

export type ConfidenceSource = 'quoted' | 'manual_clarification';

export type BriefFieldKey =
  | 'projectType'
  | 'goalAndAudience'
  | 'pagesAndScope'
  | 'features'
  | 'timeline'
  | 'budget'
  | 'contentOwnership'
  | 'technicalConstraints'
  | 'definitionOfDone';

export type VagueCategory =
  | 'aesthetic'
  | 'timeline'
  | 'scope'
  | 'budget'
  | 'quality'
  | 'hedging';

export interface QuoteSpan {
  start: number;
  end: number;
  quote: string;
}

export interface VagueTermHit {
  id: string;
  findingId: string;
  term: string;
  category: VagueCategory;
  start: number;
  end: number;
  reason: string;
  suggestedQuestion: string;
  dimension: BriefDimension;
}

export interface ReviewFinding {
  id: string;
  dimension: BriefDimension;
  status: FindingStatus;
  title: string;
  summary: string;
  quote: string | null;
  span: QuoteSpan | null;
  vagueTerms: string[];
  clarificationNeeded: string | null;
  source: ConfidenceSource;
  resolvedAnswer?: string;
  dismissed?: boolean;
  briefFieldKey?: BriefFieldKey;
  verifierConfidence?: number;
  verifierLabel?: string;
}

export interface BriefField {
  key: BriefFieldKey;
  label: string;
  value: string;
  status: 'confirmed' | 'partial' | 'tbc';
  citations: string[];
  isUserEdited: boolean;
}

export interface ChecklistItem {
  id: string;
  label: string;
  category: 'deliverable' | 'feature' | 'content' | 'handoff';
  status: 'confirmed' | 'tbc';
  checked: boolean;
  citation: string | null;
  note: string;
  isUserAdded?: boolean;
}

export interface ClientQuestion {
  id: string;
  priority: 'P1' | 'P2' | 'P3';
  priorityLabel: 'Blocker' | 'Important' | 'Nice to clarify';
  question: string;
  reason: string;
  triggeredByQuote: string | null;
  dimension: BriefDimension;
  included: boolean;
  isUserAdded?: boolean;
}

export interface EngineTrace {
  engineId: 'engine_a_db' | 'engine_b_adaption' | 'engine_c_dl_verifier' | 'engine_d_feasibility';
  name: string;
  role: string;
  status: 'hit' | 'miss' | 'triggered' | 'cached' | 'verified' | 'skipped';
  latencyMs: number;
  summary: string;
  highlights: string[];
}

export interface DependencyInsight {
  sourceFeature: string;
  prerequisite: string;
  likelihoodPct: number;
  hiddenHours: number;
  rationale: string;
  clarificationQuestion: string;
}

export interface FeasibilityConflict {
  id: string;
  type: 'timeline_compression' | 'budget_mismatch' | 'contradiction' | 'dependency_load';
  severity: 'critical' | 'high' | 'medium';
  title: string;
  detail: string;
  mitigation: string;
}

export interface FeasibilitySummary {
  score: number;
  riskTier: 'Feasible' | 'Stretched' | 'Unrealistic' | 'Conflict Trap';
  neuralRiskLabel: string;
  neuralRiskConfidence: number;
  conflicts: FeasibilityConflict[];
  tradeOffOptions: string[];
  timelinePressureIndex: number;
  estimatedBaseHoursLow: number;
  estimatedBaseHoursHigh: number;
  hiddenDependencyHours: number;
  mlEffortHoursLow: number;
  mlEffortHoursHigh: number;
  mlRiskBufferPct: number;
}

export interface AgileSprintItem {
  sprint: string;
  goal: string;
  deliverables: string[];
  definitionOfDone: string;
  riskGate: string;
}

export interface SuggestionCluster {
  cluster: string;
  sourceTag: string;
  items: string[];
  note: string;
}

export interface RoadmapPhase {
  phase: string;
  title: string;
  timeframe: string;
  deliverables: string[];
  gate: string;
}

export interface PrecautionaryLine {
  id: string;
  severity: 'high' | 'medium';
  missingTopic: string;
  clientGapStatement: string;
  marketSuggestion: string;
  developerAction: string;
}

export interface FinalVerdictReport {
  clientDemandSummary: string;
  userSpecificationsUsed?: string | null;
  unavailableInfo: string[];
  clusteredSuggestions: SuggestionCluster[];
  roadmap: RoadmapPhase[];
  precautionaryLines: PrecautionaryLine[];
  referenceUrls: string[];
}

export interface DomainContextSummary {
  matchedCategory: string;
  datasetHit: boolean;
  similarityScore: number;
  uiThemes: string[];
  recommendedStacks: string[];
  suggestedPagesTbc: string[];
  suggestedQuestions: string[];
  referenceUrls: string[];
  adaptionWebTriggered: boolean;
  adaptionWebNotes: string[];
}

export interface VerifierSummary {
  modelName: string;
  validationAccuracy: number;
  avgConfidence: number;
  verifiedConfirmed: number;
  flaggedUnclear: number;
  blockedHallucinations: number;
  scopeMacroF1?: number;
  feasibilityAccuracy?: number;
  effortMaeHours?: number;
  semanticTrapsCaught?: number;
}

export interface FeedbackStats {
  totalReviews: number;
  approvedCount: number;
  acceptanceRate: number;
  avgRating: number;
  csvRowCount?: number;
  csvPath?: string;
  recentWords?: string[];
  minedBaselineRating?: number;
  v3EstimatedRating?: number;
  efficiencyGainPct?: number;
}

export interface PillarScore {
  key: string;
  label: string;
  status: FindingStatus;
  points: number;
}

export interface AnnotatedSegment {
  text: string;
  start: number;
  end: number;
  kind: 'plain' | 'confirmed' | 'unclear';
  findingIds: string[];
  tooltip?: string;
}

export interface CostEstimateExport {
  pathName: string;
  stack: string[];
  currency: string;
  quoteRange: string;
  recommendedQuote: string;
  effortHours: string;
  estimatedWeeks: string;
  guidance: string;
  milestones: string[];
}

export interface BriefAnalysis {
  analysisId?: string | null;
  originalRequest: string;
  userSpecifications?: string;
  analyzedAt: string;
  projectTitle: string;
  findings: ReviewFinding[];
  vagueHits: VagueTermHit[];
  annotatedSegments: AnnotatedSegment[];
  briefFields: BriefField[];
  checklist: ChecklistItem[];
  questions: ClientQuestion[];
  clarityScore: number;
  readinessLabel: 'High Discovery Risk' | 'Needs Clarification' | 'Ready to Scope';
  pillars: PillarScore[];
  counts: {
    confirmed: number;
    unclear: number;
    missing: number;
    vagueTerms: number;
  };
  engineTraces?: EngineTrace[];
  domainContext?: DomainContextSummary | null;
  verifierSummary?: VerifierSummary | null;
  finalVerdict?: FinalVerdictReport | null;
  feedbackStats?: FeedbackStats | null;
  costEstimate?: CostEstimateExport | null;
  dependencyInsights?: DependencyInsight[];
  feasibilitySummary?: FeasibilitySummary | null;
  agileSprints?: AgileSprintItem[];
}

export interface SampleRequest {
  id: string;
  label: string;
  tag: string;
  description: string;
  text: string;
}
