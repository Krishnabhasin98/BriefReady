import { describe, expect, it } from "vitest";
import { analyzeProjectRequest } from "../engine/analyzeRequest";
import { toAnalyseResponse, toInsights } from "./adapter";
import { verifyResponse } from "./api";
import { buildLocalVerdict } from "./localVerdict";
import { buildReportMarkdown } from "./report";
import { fromResponse } from "./workspace";
import { buildBrief } from "./brief";

const REQUEST =
  "Hey! Can you make a clean simple site for my bakery? Needs a menu, contact form, and maybe online ordering. Need it ASAP before the holiday rush.";

describe("engine adapter", () => {
  it("turns a browser-engine result into a response that passes the quote check", () => {
    const res = toAnalyseResponse(analyzeProjectRequest(REQUEST), "website", "browser");
    const checked = verifyResponse(res);
    expect(checked.ok).toBe(true);
    expect(res.degraded).toBe(true);
    expect(res.points.every((p) => p.source === "rule")).toBe(true);
    expect(res.points.some((p) => p.label === "confirmed")).toBe(true);
  });

  it("drops a finding whose quote is not at its offsets, and counts it", () => {
    const analysis = analyzeProjectRequest(REQUEST);
    const quoted = analysis.findings.find((f) => f.span);
    expect(quoted).toBeDefined();
    const broken = {
      ...analysis,
      findings: analysis.findings.map((f) =>
        f.id === quoted!.id ? { ...f, span: { ...f.span!, start: f.span!.start + 1 } } : f,
      ),
    };
    const res = toAnalyseResponse(broken, "website", "server");
    expect(res.points.find((p) => p.id === quoted!.id)).toBeUndefined();
    expect(res.dropped).toBe(1);
    expect(verifyResponse(res).ok).toBe(true);
  });

  it("fills brief rows from confirmed findings", () => {
    const res = toAnalyseResponse(analyzeProjectRequest(REQUEST), "website", "browser");
    const brief = buildBrief(fromResponse(res));
    const features = brief.rows.find((r) => r.checklistId === "features");
    expect(features?.value).toMatch(/menu/i);
  });

  it("never shows server-only data for a browser result", () => {
    const analysis = analyzeProjectRequest(REQUEST);
    const ins = toInsights(analysis, "browser", {
      userSpecifications: "",
      referenceUrl: "",
      verdict: buildLocalVerdict(analysis),
    });
    expect(ins.traces).toEqual([]);
    expect(ins.verifier).toBeNull();
    expect(ins.verdict?.clusteredSuggestions.every((c) => !/verifier/i.test(c.sourceTag))).toBe(true);
  });

  it("builds a Markdown report that says which engine ran", () => {
    const analysis = analyzeProjectRequest(REQUEST);
    const ws = fromResponse(
      toAnalyseResponse(analysis, "website", "browser"),
      toInsights(analysis, "browser", { userSpecifications: "", referenceUrl: "", verdict: buildLocalVerdict(analysis) }),
    );
    const md = buildReportMarkdown(ws);
    expect(md).toContain("rule engine");
    expect(md).toContain("Suggested roadmap");
  });
});
