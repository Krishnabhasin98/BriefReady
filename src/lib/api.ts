/**
 * Runs an analysis.
 *
 * 1. The team's Python server (backend/, via /api/analyze), when it runs.
 * 2. Otherwise the team's rule engine in the browser (src/engine), and the
 *    result says so: degraded is true and no server-only data is shown.
 *
 * Add ?mock=<scenario> to the page URL to see each UI state with the old
 * fixed sample: error | ratelimit | invalid | slow | notarequest | sample
 *
 * Every result is checked against the contract schema and the quote offsets
 * before the UI sees it.
 */
import {
  analyseResponseSchema,
  apiErrorSchema,
  findOffsetViolations,
  type AnalyseRequest,
  type AnalyseResponse,
  type ApiErrorBody,
  type ProjectType,
} from "./contract";
import { analyzeProjectRequest } from "../engine/analyzeRequest";
import type { BriefAnalysis } from "../engine/types";
import { toAnalyseResponse, toInsights, type EngineMode, type Insights } from "./adapter";
import { buildLocalVerdict } from "./localVerdict";
import { mockAnalyse } from "./mock";
import { serverAnalyse } from "./server";

export type AnalyseResult =
  | { ok: true; data: AnalyseResponse; insights: Insights | null }
  | { ok: false; error: ApiErrorBody };

export interface AnalyseInput extends AnalyseRequest {
  userSpecifications?: string;
  referenceUrl?: string;
}

const MOCK_DELAY_MS = 1600;
const MOCK_SLOW_DELAY_MS = 18000;
const BROWSER_ENGINE_PAUSE_MS = 900;

const INVALID_OUTPUT: ApiErrorBody = {
  code: "invalid_output",
  message: "We couldn't verify the result, so we didn't show it.",
  retryable: true,
};
const NETWORK: ApiErrorBody = {
  code: "network",
  message: "We couldn't reach the server. Check your connection and try again.",
  retryable: true,
};
const CANCELLED: ApiErrorBody = { code: "cancelled", message: "Cancelled.", retryable: true };

/** Validates an unknown payload against the contract and the offset rule. */
export function verifyResponse(payload: unknown, insights: Insights | null = null): AnalyseResult {
  const parsed = analyseResponseSchema.safeParse(payload);
  if (!parsed.success) return { ok: false, error: INVALID_OUTPUT };
  if (findOffsetViolations(parsed.data).length > 0) return { ok: false, error: INVALID_OUTPUT };
  return { ok: true, data: parsed.data, insights };
}

function wait(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(resolve, ms);
    signal?.addEventListener("abort", () => {
      clearTimeout(timer);
      reject(new DOMException("Aborted", "AbortError"));
    });
  });
}

function mockScenario(): string | null {
  if (typeof window === "undefined") return null;
  return new URLSearchParams(window.location.search).get("mock");
}

async function callMock(req: AnalyseRequest, signal?: AbortSignal): Promise<unknown> {
  const scenario = mockScenario();
  await wait(scenario === "slow" ? MOCK_SLOW_DELAY_MS : MOCK_DELAY_MS, signal);
  if (scenario === "error") {
    return { error: { code: "model_unavailable", message: "Analysis is unavailable right now. Try again in a moment.", retryable: true } };
  }
  if (scenario === "ratelimit") {
    return { error: { code: "rate_limited", message: "Too many requests. Try again in a minute.", retryable: true, retryAfter: 60 } };
  }
  const data = mockAnalyse(req.text, req.projectType);
  if (scenario === "invalid") {
    return { ...data, points: data.points.map((p) => (p.start === null ? p : { ...p, start: p.start + 1 })) };
  }
  if (scenario === "notarequest") return { ...data, notARequest: true };
  return data;
}

async function attemptMock(req: AnalyseRequest, signal?: AbortSignal): Promise<AnalyseResult> {
  let payload: unknown;
  try {
    payload = await callMock(req, signal);
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") return { ok: false, error: CANCELLED };
    return { ok: false, error: NETWORK };
  }
  const asError = apiErrorSchema.safeParse(payload);
  if (asError.success) return { ok: false, error: asError.data.error };
  return verifyResponse(payload);
}

/** Server first, browser engine when the server can't answer. */
async function attemptEngine(req: AnalyseInput, signal?: AbortSignal): Promise<AnalyseResult> {
  const userSpecifications = req.userSpecifications?.trim() ?? "";
  const referenceUrl = req.referenceUrl?.trim() ?? "";
  let analysis;
  try {
    analysis = await serverAnalyse({ text: req.text, userSpecifications, referenceUrl }, signal);
  } catch {
    return { ok: false, error: CANCELLED };
  }
  const engine: EngineMode = analysis ? "server" : "browser";
  if (!analysis) {
    // Short pause so the loading steps read as a step, not a flash.
    try {
      await wait(BROWSER_ENGINE_PAUSE_MS, signal);
    } catch {
      return { ok: false, error: CANCELLED };
    }
    analysis = analyzeProjectRequest(req.text);
  }
  const verdict =
    engine === "server" ? (analysis.finalVerdict ?? null) : buildLocalVerdict(analysis, userSpecifications);
  const insights = toInsights(analysis, engine, { userSpecifications, referenceUrl, verdict });
  return verifyResponse(toAnalyseResponse(analysis, req.projectType ?? "website", engine), insights);
}

export async function analyse(req: AnalyseInput, signal?: AbortSignal): Promise<AnalyseResult> {
  if (mockScenario()) {
    const first = await attemptMock(req, signal);
    if (!first.ok && first.error.code === "invalid_output" && !signal?.aborted) return attemptMock(req, signal);
    return first;
  }
  return attemptEngine(req, signal);
}

/** Checks and converts a result the server sent back from a re-check. */
export function fromServerAnalysis(
  analysis: BriefAnalysis,
  projectType: ProjectType,
  extras: { userSpecifications: string; referenceUrl: string },
): AnalyseResult {
  const insights = toInsights(analysis, "server", { ...extras, verdict: analysis.finalVerdict ?? null });
  return verifyResponse(toAnalyseResponse(analysis, projectType, "server"), insights);
}
