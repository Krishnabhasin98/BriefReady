/**
 * Turns the team's analysis result (src/engine/types.ts BriefAnalysis, the
 * same shape the Python backend returns) into this app's contract, so the
 * Review, Brief and Questions tabs keep working unchanged.
 *
 * The extra material the engine produces (verdict, roadmap, advisories,
 * checklist, engine status) travels alongside as `Insights`.
 *
 * Rule kept from the contract: a point with a quote must quote the request
 * word for word at its offsets. A finding that fails that check is dropped
 * and counted, never shown.
 */
import type {
  AgileSprintItem,
  BriefAnalysis,
  BriefDimension,
  BriefFieldKey,
  ChecklistItem,
  ClientQuestion,
  DependencyInsight,
  DomainContextSummary,
  EngineTrace,
  FeasibilitySummary,
  FinalVerdictReport,
  PillarScore,
  ReviewFinding,
  VerifierSummary,
} from "../engine/types";
import type { AnalyseResponse, Group, Priority, ProjectType, Question, ServerPoint, VagueWord } from "./contract";

export type EngineMode = "server" | "browser";

export interface Insights {
  engine: EngineMode;
  title: string;
  clarityScore: number;
  readiness: BriefAnalysis["readinessLabel"];
  pillars: PillarScore[];
  checklist: ChecklistItem[];
  verdict: FinalVerdictReport | null;
  domain: DomainContextSummary | null;
  /** Only what the server reports. The browser engine has no traces to show. */
  traces: EngineTrace[];
  verifier: VerifierSummary | null;
  dependencyInsights?: DependencyInsight[];
  feasibilitySummary?: FeasibilitySummary | null;
  agileSprints?: AgileSprintItem[];
  userSpecifications: string;
  referenceUrl: string;
  /** The untouched result, sent back to the server for the PDF and re-checks. */
  analysis: BriefAnalysis;
}

const GROUP_BY_DIMENSION: Record<BriefDimension, Group> = {
  deliverables: "deliverables",
  features: "features",
  timeline: "dates",
  constraints: "constraints",
  ownership: "responsibilities",
  definition_of_done: "deliverables",
};

const PRIORITY_BY_P: Record<ClientQuestion["priority"], Priority> = {
  P1: "blocking",
  P2: "important",
  P3: "optional",
};

/** Which brief row (lib/checklists.ts ids) a finding fills. */
export function checklistIdFor(f: ReviewFinding, projectType: ProjectType): string | null {
  const key: BriefFieldKey | undefined = f.briefFieldKey;
  const title = f.title.toLowerCase();
  switch (key) {
    case "projectType":
      return "deliverable";
    case "pagesAndScope":
      return projectType === "website" ? "pages" : "features";
    case "features":
      return "features";
    case "timeline":
      return "deadline";
    case "budget":
      return "budget";
    case "contentOwnership":
      return "content_owner";
    case "definitionOfDone":
      return "done";
    case "technicalConstraints":
      return /hosting|domain|platform|cms|stack/.test(title) ? (projectType === "website" ? "hosting" : null) : "design_reference";
    case "goalAndAudience":
      return null;
  }
  const byDimension: Partial<Record<BriefDimension, string>> = {
    deliverables: "deliverable",
    features: "features",
    timeline: "deadline",
    ownership: "content_owner",
    definition_of_done: "done",
  };
  if (f.dimension === "constraints") return /budget|price|cost/.test(title) ? "budget" : "design_reference";
  return byDimension[f.dimension] ?? null;
}

/** "Feature: Menu display" -> "Menu display", "Missing: Budget range" -> "Budget range". */
export function cleanTitle(title: string): string {
  return title.replace(/^(project format|feature|missing|business context \/ audience)\s*:\s*/i, "").trim();
}

function toPoint(f: ReviewFinding, request: string, source: ServerPoint["source"], projectType: ProjectType): ServerPoint | null {
  const base = {
    id: f.id,
    group: GROUP_BY_DIMENSION[f.dimension],
    label: f.status,
    text: cleanTitle(f.title),
    source,
    checklistId: checklistIdFor(f, projectType),
  };
  if (f.status === "missing") return { ...base, quote: null, start: null, end: null };
  const span = f.span;
  if (!span || request.slice(span.start, span.end) !== span.quote) return null;
  return { ...base, quote: span.quote, start: span.start, end: span.end };
}

function linkQuestion(q: ClientQuestion, points: ServerPoint[], findings: ReviewFinding[]): string[] {
  const kept = new Set(points.map((p) => p.id));
  const sameDimension = findings.filter((f) => f.dimension === q.dimension && kept.has(f.id) && f.status !== "confirmed");
  if (q.triggeredByQuote) {
    const quoted = sameDimension.filter((f) => f.quote === q.triggeredByQuote).map((f) => f.id);
    if (quoted.length > 0) return quoted;
  }
  return sameDimension.filter((f) => f.status === "missing").map((f) => f.id);
}

export function toAnalyseResponse(
  a: BriefAnalysis,
  projectType: ProjectType,
  engine: EngineMode,
): AnalyseResponse {
  const request = a.originalRequest;
  const source: ServerPoint["source"] = engine === "server" ? "ai" : "rule";
  const findings = a.findings.filter((f) => !f.dismissed);
  const points: ServerPoint[] = [];
  let dropped = 0;
  for (const f of findings) {
    const p = toPoint(f, request, source, projectType);
    if (p) points.push(p);
    else dropped += 1;
  }
  const vagueWords: VagueWord[] = a.vagueHits
    .filter((v) => request.slice(v.start, v.end).length > 0)
    .map((v) => ({ word: v.term, start: v.start, end: v.end, why: v.reason }));
  const questions: Question[] = a.questions
    .filter((q) => q.included)
    .map((q) => ({
      id: q.id,
      priority: PRIORITY_BY_P[q.priority],
      text: q.question,
      pointIds: linkQuestion(q, points, findings),
    }));
  return {
    request,
    projectType,
    points,
    vagueWords,
    questions,
    dropped,
    degraded: engine === "browser",
    notARequest: request.trim().length > 0 && a.findings.length === 0,
  };
}

export function toInsights(
  a: BriefAnalysis,
  engine: EngineMode,
  extras: { userSpecifications: string; referenceUrl: string; verdict: FinalVerdictReport | null },
): Insights {
  return {
    engine,
    title: a.projectTitle,
    clarityScore: a.clarityScore,
    readiness: a.readinessLabel,
    pillars: a.pillars,
    checklist: a.checklist,
    verdict: extras.verdict,
    domain: engine === "server" ? (a.domainContext ?? null) : null,
    traces: engine === "server" ? (a.engineTraces ?? []) : [],
    verifier: engine === "server" ? (a.verifierSummary ?? null) : null,
    dependencyInsights: engine === "server" ? (a.dependencyInsights ?? []) : [],
    feasibilitySummary: engine === "server" ? (a.feasibilitySummary ?? null) : null,
    agileSprints: engine === "server" ? (a.agileSprints ?? []) : [],
    userSpecifications: extras.userSpecifications,
    referenceUrl: extras.referenceUrl,
    analysis: a,
  };
}
