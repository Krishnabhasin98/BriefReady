import { describe, expect, it } from "vitest";
import { verifyResponse } from "./api";
import { buildBrief, TO_BE_CONFIRMED } from "./brief";
import { buildClientPdfBlob } from "./clientPdf";
import { buildOfflineRecommendationPlan, calculateCostEstimate, createInitialEstimatorInputs, formatMoney } from "./planner";
import { findOffsetViolations } from "./contract";
import { formatBrief, formatQuestions } from "./format";
import { segmentRequest } from "./highlight";
import { cafeExampleResponse, EXAMPLE_REQUEST, findVagueWords, mockAnalyse, rulesOnlyResponse } from "./mock";
import { countByLabel, fromResponse, openQuestions, workspaceReducer, type Workspace } from "./workspace";

const cafe = (): Workspace => fromResponse(cafeExampleResponse());

describe("mock data", () => {
  it("café example passes the contract schema and the offset check", () => {
    const res = cafeExampleResponse();
    expect(verifyResponse(res).ok).toBe(true);
    expect(findOffsetViolations(res)).toEqual([]);
  });

  it("rules-only mock never invents a Confirmed or Unclear point", () => {
    const res = rulesOnlyResponse("Need an app for my gym, ASAP, something modern and cheap.");
    expect(res.degraded).toBe(true);
    expect(res.points.every((p) => p.label === "missing")).toBe(true);
    expect(res.vagueWords.map((v) => v.word)).toEqual(["ASAP", "modern", "cheap"]);
    expect(verifyResponse(res).ok).toBe(true);
  });

  it("flags very short text as not a request", () => {
    expect(rulesOnlyResponse("hi there").notARequest).toBe(true);
  });

  it("routes the example text to the café response", () => {
    expect(mockAnalyse(EXAMPLE_REQUEST).degraded).toBe(false);
  });

  it("finds vague words with UTF-16 offsets after an emoji", () => {
    const text = "🙂 make it modern";
    const [v] = findVagueWords(text);
    expect(text.slice(v.start, v.end)).toBe("modern");
  });
});

describe("verifyResponse", () => {
  it("rejects a quote that is not at its offsets", () => {
    const res = cafeExampleResponse();
    res.points[0] = { ...res.points[0], start: 0 };
    const result = verifyResponse(res);
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.error.code).toBe("invalid_output");
  });

  it("rejects a Missing point that carries a quote", () => {
    const res = cafeExampleResponse();
    const i = res.points.findIndex((p) => p.label === "missing");
    res.points[i] = { ...res.points[i], quote: "website", start: 51, end: 58 };
    expect(verifyResponse(res).ok).toBe(false);
  });

  it("rejects a payload that does not match the schema", () => {
    expect(verifyResponse({ request: "x" }).ok).toBe(false);
  });
});

describe("workspace reducer", () => {
  it("will not confirm a point with no quote unless the user vouches for it", () => {
    const ws = cafe();
    const after = workspaceReducer(ws, { type: "relabel", id: "p10", label: "confirmed" });
    expect(after.points.find((p) => p.id === "p10")?.label).toBe("missing");

    const vouched = workspaceReducer(ws, { type: "relabel", id: "p10", label: "confirmed", confirmedByUser: true });
    const p = vouched.points.find((x) => x.id === "p10")!;
    expect(p.label).toBe("confirmed");
    expect(p.confirmedByUser).toBe(true);
    expect(p.edited).toBe(true);
  });

  it("marks edits as human and ignores empty text", () => {
    const ws = workspaceReducer(cafe(), { type: "editText", id: "p2", text: "Menu page with prices" });
    expect(ws.points.find((p) => p.id === "p2")).toMatchObject({ text: "Menu page with prices", edited: true });
    expect(workspaceReducer(ws, { type: "editText", id: "p2", text: "   " })).toBe(ws);
  });

  it("adds user points as Missing with their own ids", () => {
    const ws = workspaceReducer(cafe(), { type: "add", group: "features", text: "Online ordering" });
    const added = ws.points.at(-1)!;
    expect(added).toMatchObject({ id: "u1", label: "missing", source: "user", group: "features" });
  });

  it("restores a deleted point at its old position", () => {
    const ws = cafe();
    const index = ws.points.findIndex((p) => p.id === "p3");
    const point = ws.points[index];
    const deleted = workspaceReducer(ws, { type: "delete", id: "p3" });
    const restored = workspaceReducer(deleted, { type: "restore", point, index });
    expect(restored.points.map((p) => p.id)).toEqual(ws.points.map((p) => p.id));
  });

  it("counts labels", () => {
    expect(countByLabel(cafe())).toEqual({ confirmed: 5, unclear: 4, missing: 4 });
  });
});

describe("open questions", () => {
  it("orders blocking first and drops a question once its point is confirmed", () => {
    let ws = cafe();
    expect(openQuestions(ws)[0].priority).toBe("blocking");
    ws = workspaceReducer(ws, { type: "relabel", id: "p8", label: "confirmed" });
    expect(openQuestions(ws).some((q) => q.id === "q1")).toBe(false);
  });

  it("keeps questions the user wrote", () => {
    const ws = workspaceReducer(cafe(), { type: "addQuestion", text: "Any allergens to list?" });
    expect(openQuestions(ws).some((q) => q.text === "Any allergens to list?")).toBe(true);
  });
});

describe("brief", () => {
  it("uses only Confirmed points and links open fields to their question", () => {
    const brief = buildBrief(cafe());
    const row = (id: string) => brief.rows.find((r) => r.checklistId === id)!;
    expect(brief.title).toBe("A website for the second café");
    expect(row("features").value).toBe("Menu page; Table booking");
    expect(row("budget").value).toBeNull();
    expect(row("deadline").questionNumber).toBe(1);
    expect(brief.alsoConfirmed).toContain("Client supplies the logo");
  });

  it("fills a field when its point becomes Confirmed, and empties it again", () => {
    let ws = workspaceReducer(cafe(), { type: "relabel", id: "p6", label: "confirmed" });
    expect(buildBrief(ws).rows.find((r) => r.checklistId === "budget")?.value).toBe("Budget");
    ws = workspaceReducer(ws, { type: "relabel", id: "p6", label: "unclear" });
    expect(buildBrief(ws).rows.find((r) => r.checklistId === "budget")?.value).toBeNull();
  });

  it("renders in full even when nothing is confirmed", () => {
    const ws = fromResponse(rulesOnlyResponse("Build me something nice for my shop please"));
    const brief = buildBrief(ws);
    expect(brief.rows.length).toBeGreaterThan(0);
    expect(brief.rows.every((r) => r.value === null)).toBe(true);
    expect(formatBrief(ws, "text")).toContain(TO_BE_CONFIRMED);
  });
});

describe("highlight segments", () => {
  it("rebuilds the request exactly and marks quotes and vague words", () => {
    const ws = cafe();
    const segments = segmentRequest(ws.request, ws.points, ws.vagueWords);
    expect(segments.map((s) => s.text).join("")).toBe(ws.request);
    expect(segments.find((s) => s.text === "website")?.label).toBe("confirmed");
    expect(segments.find((s) => s.text === "modern")).toMatchObject({ label: "unclear", vague: { word: "modern" } });
  });

  it("does not highlight Missing points or out-of-range offsets", () => {
    const ws = cafe();
    const broken = ws.points.map((p) => (p.id === "p1" ? { ...p, end: 9999 } : p));
    const segments = segmentRequest(ws.request, broken, []);
    expect(segments.some((s) => s.pointIds.includes("p1"))).toBe(false);
  });

  it("gives nested quotes the innermost label", () => {
    const request = "a modern website";
    const base = { group: "deliverables" as const, source: "ai" as const, checklistId: null, edited: false, confirmedByUser: false };
    const points = [
      { ...base, id: "a", label: "confirmed" as const, text: "", quote: "modern website", start: 2, end: 16 },
      { ...base, id: "b", label: "unclear" as const, text: "", quote: "modern", start: 2, end: 8 },
    ];
    const segments = segmentRequest(request, points, []);
    expect(segments.find((s) => s.text === "modern")?.label).toBe("unclear");
    expect(segments.find((s) => s.text === " website")?.label).toBe("confirmed");
  });
});

describe("copy formats", () => {
  it("numbers questions in the order shown", () => {
    const text = formatQuestions(cafe(), "text");
    expect(text.split("\n")[2]).toMatch(/^1\. Does the site need to be live/);
  });

  it("builds a client PDF blob with Quadra Power Engine, Adaption AI, Inkloom AI, and WeCode Coders branding", async () => {
    const blob = buildClientPdfBlob(cafe());
    expect(blob.type).toBe("application/pdf");
    const raw = await blob.text();
    expect(raw.startsWith("%PDF-1.4")).toBe(true);
    expect(raw).toContain("Quadra Power Engine");
    expect(raw).toContain("Adaption AI");
    expect(raw).toContain("Inkloom AI");
    expect(raw).toContain("WeCode Coders");
    expect(raw).toContain("Made by CodeArceus");
    expect(raw).toContain("%%EOF");
  });
});

describe("recommender engine & cost calculator", () => {
  it("recommends three execution paths and seeds module estimator accurately", () => {
    const ws = cafe();
    const plan = buildOfflineRecommendationPlan(ws);
    expect(plan.paths).toHaveLength(3);
    expect(plan.paths.some((p) => p.isRecommended)).toBe(true);

    const inputs = createInitialEstimatorInputs(plan.estimatorSeed, plan.recommendedPathId, "INR");
    const chosen = plan.paths.find((p) => p.id === inputs.pathId)!;
    const est = calculateCostEstimate(inputs, chosen);
    expect(est.baseHours).toBeGreaterThan(0);
    expect(est.totalMaxCost).toBeGreaterThan(est.totalMinCost);
    expect(est.milestones).toHaveLength(3);
    expect(formatMoney(est.recommendedQuote, "INR")).toMatch(/^₹/);
    expect(formatMoney(500, "USD")).toBe("$500");
  });
});
