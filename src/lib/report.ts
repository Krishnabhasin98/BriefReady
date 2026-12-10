/**
 * The full report as Markdown: review, brief, questions and the Final
 * Verdict. Used for "Download report" when the Python server (which builds
 * the branded PDF) is not running, so export works everywhere.
 *
 * Built from the workspace, so the user's edits are included.
 */
import { formatBrief, formatQuestions, formatReview } from "./format";
import type { Workspace } from "./workspace";

export const ENGINE_NOTE = {
  server: "Analysed by the BriefReady server.",
  browser: "Analysed in the browser with the rule engine (the Python server was offline).",
} as const;

export function buildReportMarkdown(ws: Workspace): string {
  const ins = ws.insights ?? null;
  const v = ins?.verdict ?? null;
  const out: string[] = [`# ${ins?.title ?? "BriefReady report"}`, ""];
  if (ins) {
    out.push(`Clarity ${ins.clarityScore}/100 · ${ins.readiness} · ${ENGINE_NOTE[ins.engine]}`, "");
  }
  if (v) {
    out.push("## What the client asked for", "", v.clientDemandSummary, "");
    if (v.unavailableInfo.length > 0) {
      out.push("## Still to be confirmed", "", ...v.unavailableInfo.map((x) => `- ${x}`), "");
    }
  }
  out.push(formatBrief(ws, "markdown"), "", "## Review", "", formatReview(ws, "markdown"), "");
  const questions = formatQuestions(ws, "markdown");
  if (questions) out.push(questions, "");
  if (v) {
    if (v.precautionaryLines.length > 0) {
      out.push("## Before you build", "");
      for (const p of v.precautionaryLines) {
        out.push(`- **${p.missingTopic}** (${p.severity}): ${p.clientGapStatement} ${p.developerAction}`);
      }
      out.push("");
    }
    if (v.clusteredSuggestions.length > 0) {
      out.push("## Suggestions (not agreed with the client)", "");
      for (const c of v.clusteredSuggestions) {
        out.push(`### ${c.cluster}`, "", ...c.items.map((i) => `- ${i}`), "", `_${c.note}_`, "");
      }
    }
    if (v.roadmap.length > 0) {
      out.push("## Suggested roadmap", "");
      for (const r of v.roadmap) {
        out.push(`### ${r.phase}: ${r.title} (${r.timeframe})`, "", ...r.deliverables.map((d) => `- ${d}`), "", `Gate: ${r.gate}`, "");
      }
    }
  }
  return out.join("\n").replace(/\n{3,}/g, "\n\n").trim() + "\n";
}
