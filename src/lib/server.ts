/**
 * Calls to the team's Python backend (backend/main.py, FastAPI).
 *
 * The browser always calls same-origin /api/*; next.config.ts forwards that
 * to BRIEFREADY_API_URL (default http://127.0.0.1:8000). When the server is
 * not running, these calls fail fast and the app falls back to the browser
 * engine (lib/api.ts).
 */
import type { BriefAnalysis, CostEstimateExport, FeedbackStats } from "../engine/types";
import { buildClientPdfBlob } from "./clientPdf";
import { buildOfflineRecommendationPlan, calculateCostEstimate, createInitialEstimatorInputs, formatMoney, type RecommendationPlan } from "./planner";
import { countByLabel, openQuestions, type Workspace } from "./workspace";

export interface ServerHealth {
  online: boolean;
  verifierLoaded: boolean;
  verifierAccuracy: number;
  webDiscoveryConfigured: boolean;
}

const OFFLINE: ServerHealth = { online: false, verifierLoaded: false, verifierAccuracy: 0, webDiscoveryConfigured: false };
const HEALTH_TIMEOUT_MS = 1600;
const ANALYSE_TIMEOUT_MS = 20000;

/** fetch with a timeout that also honours the caller's AbortSignal. */
async function request(path: string, init: RequestInit, timeoutMs: number, signal?: AbortSignal): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  const onAbort = () => controller.abort();
  signal?.addEventListener("abort", onAbort);
  try {
    return await fetch(path, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", onAbort);
  }
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export async function checkHealth(): Promise<ServerHealth> {
  try {
    const res = await request("/api/health", {}, HEALTH_TIMEOUT_MS);
    if (!res.ok) return OFFLINE;
    const data = (await res.json()) as Record<string, unknown>;
    return {
      online: data.status === "ok",
      verifierLoaded: Boolean(data.dl_verifier_loaded),
      verifierAccuracy: Number(data.dl_validation_accuracy ?? 0),
      webDiscoveryConfigured: Boolean(data.adaption_web_configured),
    };
  } catch {
    return OFFLINE;
  }
}

function looksLikeAnalysis(data: unknown): data is BriefAnalysis {
  const d = data as Partial<BriefAnalysis> | null;
  return !!d && typeof d.originalRequest === "string" && Array.isArray(d.findings) && Array.isArray(d.questions);
}

/** Returns null when the server is unreachable or answers with something unusable. */
export async function serverAnalyse(
  input: { text: string; userSpecifications: string; referenceUrl: string },
  signal?: AbortSignal,
): Promise<BriefAnalysis | null> {
  const res = await request(
    "/api/analyze",
    json({
      request_text: input.text,
      user_specifications: input.userSpecifications,
      reference_url: input.referenceUrl.trim() || null,
      allow_adaption_web: true,
    }),
    ANALYSE_TIMEOUT_MS,
    signal,
  ).catch((err: unknown) => {
    if (signal?.aborted) throw err;
    return null;
  });
  if (!res || !res.ok) return null;
  const data: unknown = await res.json().catch(() => null);
  return looksLikeAnalysis(data) ? data : null;
}

export async function serverReanalyse(input: {
  originalRequest: string;
  userSpecifications: string;
  objectionNote: string;
  clarifications: { finding_id: string; answer: string }[];
  dismissedIds: string[];
  referenceUrl: string;
}): Promise<BriefAnalysis | null> {
  try {
    const res = await request(
      "/api/reanalyze",
      json({
        original_request: input.originalRequest,
        user_specifications: input.userSpecifications,
        objection_note: input.objectionNote,
        clarifications: input.clarifications,
        dismissed_ids: input.dismissedIds,
        reference_url: input.referenceUrl.trim() || null,
      }),
      ANALYSE_TIMEOUT_MS,
    );
    if (!res.ok) return null;
    const data: unknown = await res.json();
    return looksLikeAnalysis(data) ? data : null;
  } catch {
    return null;
  }
}

/** Downloads the branded PDF from the server, or builds one cleanly in the browser offline. */
export async function downloadPdf(analysis: BriefAnalysis): Promise<boolean> {
  try {
    const res = await request("/api/report/pdf", json(analysis), ANALYSE_TIMEOUT_MS);
    if (!res.ok) return false;
    saveBlob(await res.blob(), "BriefReady_Triple_Verification_Report.pdf");
    return true;
  } catch {
    return false;
  }
}

export async function exportWorkspacePdf(
  ws: Workspace,
  estimateOverride?: CostEstimateExport,
): Promise<{ ok: boolean; via: "server" | "browser" }> {
  let estSummary = estimateOverride;
  if (!estSummary) {
    const plan = buildOfflineRecommendationPlan(ws);
    const seedInputs = createInitialEstimatorInputs(plan.estimatorSeed, plan.recommendedPathId, "INR");
    const chosen = plan.paths.find((p) => p.id === seedInputs.pathId) ?? plan.paths[0];
    const calc = calculateCostEstimate(seedInputs, chosen);
    estSummary = {
      pathName: chosen.name,
      stack: chosen.recommendedStack,
      currency: seedInputs.currency,
      quoteRange: `${formatMoney(calc.totalMinCost, seedInputs.currency)} - ${formatMoney(calc.totalMaxCost, seedInputs.currency)}`,
      recommendedQuote: formatMoney(calc.recommendedQuote, seedInputs.currency),
      effortHours: `${calc.totalHoursLow}-${calc.totalHoursHigh} hrs`,
      estimatedWeeks: calc.estimatedWeeks,
      guidance: plan.primaryGuidance,
      milestones: calc.milestones.map((m) => `${m.label}: ${formatMoney(m.amount, seedInputs.currency)}`),
    };
  }

  const ins = ws.insights ?? null;
  if (ins && ins.engine === "server") {
    const pointById = new Map(ws.points.map((p) => [p.id, p]));
    const openQById = new Map(openQuestions(ws).map((q) => [q.id, q]));
    const checked = new Set(ws.checked ?? []);

    const syncedAnalysis: BriefAnalysis = {
      ...ins.analysis,
      findings: ins.analysis.findings.map((f) => {
        const pt = pointById.get(f.id);
        if (!pt) return { ...f, dismissed: true };
        return {
          ...f,
          status: pt.label,
          title: pt.text,
          resolvedAnswer: pt.edited || pt.confirmedByUser ? pt.text : f.resolvedAnswer,
          dismissed: false,
        };
      }),
      checklist: ins.analysis.checklist.map((item) => ({
        ...item,
        checked: checked.has(item.id) || item.checked,
      })),
      questions: ins.analysis.questions.map((q) => {
        const wq = openQById.get(q.id);
        return wq ? { ...q, question: wq.text, included: true } : { ...q, included: false };
      }),
      costEstimate: estSummary,
    };

    if (await downloadPdf(syncedAnalysis)) {
      return { ok: true, via: "server" };
    }
  }

  saveBlob(buildClientPdfBlob(ws, estSummary), "BriefReady_Triple_Verification_Report.pdf");
  return { ok: true, via: "browser" };
}

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export interface FeedbackInput {
  requestCategory: string;
  clarityScore: number;
  approved: boolean;
  rating: number;
  note: string;
  manualEdits: number;
  counts: { confirmed: number; unclear: number; missing: number };
}

export async function sendFeedback(f: FeedbackInput): Promise<FeedbackStats | null> {
  try {
    const res = await request(
      "/api/feedback",
      json({
        request_category: f.requestCategory,
        clarity_score: f.clarityScore,
        approved: f.approved,
        rating: f.rating,
        diagnostic_note: f.note,
        manual_edits_count: f.manualEdits,
        confirmed_count: f.counts.confirmed,
        unclear_count: f.counts.unclear,
        missing_count: f.counts.missing,
      }),
      HEALTH_TIMEOUT_MS * 4,
    );
    if (!res.ok) return null;
    return (await res.json()) as FeedbackStats;
  } catch {
    return null;
  }
}

export async function fetchServerRecommendation(
  ws: Workspace,
  allowLiveWeb = false,
): Promise<RecommendationPlan | null> {
  try {
    const counts = countByLabel(ws);
    const confirmedFeatures = ws.points
      .filter((p) => p.label === "confirmed")
      .map((p) => p.text)
      .slice(0, 6);

    const res = await request(
      "/api/recommend",
      json({
        request_text: ws.request,
        user_specifications: ws.insights?.userSpecifications ?? "",
        project_type: ws.projectType,
        matched_category: ws.insights?.domain?.matchedCategory ?? "General Web / Software Project",
        clarity_score: ws.insights?.clarityScore ?? 30,
        confirmed_count: counts.confirmed,
        unclear_count: counts.unclear,
        missing_count: counts.missing,
        confirmed_features: confirmedFeatures,
        allow_live_web: allowLiveWeb,
      }),
      ANALYSE_TIMEOUT_MS,
    );
    if (!res.ok) return null;
    const data = (await res.json()) as RecommendationPlan;
    return data && Array.isArray(data.paths) ? data : null;
  } catch {
    return null;
  }
}
