/**
 * Copy formats for each tab. Plain text is the default, since most replies
 * go to WhatsApp or email; Markdown is the alternative.
 */
import { GROUPS } from "./contract";
import { buildBrief, TO_BE_CONFIRMED } from "./brief";
import { GROUP_NAMES, LABEL_NAMES } from "./strings";
import { openQuestions, pointsInGroup, type Workspace } from "./workspace";

export type CopyFormat = "text" | "markdown";

export function formatQuestions(ws: Workspace, format: CopyFormat): string {
  const lines = openQuestions(ws).map((q, i) => `${i + 1}. ${q.text}`);
  if (lines.length === 0) return "";
  const heading = format === "markdown" ? "**Questions before I quote**" : "Questions before I quote:";
  return [heading, "", ...lines].join("\n");
}

export function formatBrief(ws: Workspace, format: CopyFormat): string {
  const brief = buildBrief(ws);
  const md = format === "markdown";
  const title = brief.title ?? "Project brief";
  const out: string[] = [md ? `# ${title}` : title.toUpperCase(), ""];
  for (const row of brief.rows) {
    const value = row.value ?? TO_BE_CONFIRMED;
    out.push(md ? `- **${row.field}:** ${value}` : `${row.field}: ${value}`);
  }
  if (brief.alsoConfirmed.length > 0) {
    out.push("", md ? "## Also confirmed" : "Also confirmed:");
    for (const text of brief.alsoConfirmed) out.push(`- ${text}`);
  }
  if (brief.checklist.length > 0) {
    out.push("", md ? "## Deliverables checklist" : "Deliverables checklist:");
    for (const c of brief.checklist) {
      const text = c.confirmed ? c.text : `${c.text}: ${TO_BE_CONFIRMED.toLowerCase()}`;
      out.push(md ? `- [ ] ${text}` : `[ ] ${text}`);
    }
  }
  return out.join("\n");
}

export function formatReview(ws: Workspace, format: CopyFormat): string {
  const md = format === "markdown";
  const out: string[] = [];
  for (const group of GROUPS) {
    const points = pointsInGroup(ws, group);
    out.push(md ? `## ${GROUP_NAMES[group]}` : GROUP_NAMES[group].toUpperCase());
    if (points.length === 0) out.push("- Nothing found");
    for (const p of points) {
      const quote = p.quote && p.label !== "missing" ? ` ("${p.quote}")` : "";
      const label = p.confirmedByUser ? "Confirmed by me" : LABEL_NAMES[p.label];
      out.push(md ? `- **${label}:** ${p.text}${quote}` : `- ${label}: ${p.text}${quote}`);
    }
    out.push("");
  }
  return out.join("\n").trimEnd();
}

