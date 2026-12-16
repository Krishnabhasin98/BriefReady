/**
 * Pure-TypeScript valid PDF 1.4 generator used as a client-side fallback when
 * the Python ReportLab server is offline, ensuring Export PDF works everywhere
 * with BriefReady x Adaption AI x WeCode Coders and Triple Verification branding.
 */
import type { CostEstimateExport } from "../engine/types";
import { buildBrief, TO_BE_CONFIRMED } from "./brief";
import { openQuestions, type Workspace } from "./workspace";

interface TextLine {
  text: string;
  size: number;
  bold?: boolean;
  color?: [number, number, number];
  indent?: number;
  spaceBefore?: number;
}

function toPdfAscii(input: string): string {
  return input
    .replace(/[\u2018\u2019]/g, "'")
    .replace(/[\u201C\u201D]/g, '"')
    .replace(/[\u2013\u2014]/g, "-")
    .replace(/\u2022|\u00B7/g, "-")
    .replace(/\u00D7/g, "x")
    .replace(/[^\x20-\x7E]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function escapePdfString(s: string): string {
  return s.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
}

function wrapLine(text: string, maxChars: number): string[] {
  const clean = toPdfAscii(text);
  if (!clean) return [];
  const words = clean.split(" ");
  const out: string[] = [];
  let line = "";
  for (const w of words) {
    if (!line) {
      line = w;
    } else if (line.length + 1 + w.length <= maxChars) {
      line += " " + w;
    } else {
      out.push(line);
      line = w;
    }
  }
  if (line) out.push(line);
  return out;
}

export function buildClientPdfBlob(ws: Workspace, costEstimate?: CostEstimateExport | null): Blob {
  const ins = ws.insights ?? null;
  const v = ins?.verdict ?? null;
  const brief = buildBrief(ws);
  const title = brief.title ?? ins?.title ?? "BriefReady Project Report";

  const lines: TextLine[] = [];
  const pushHeading = (heading: string) => {
    lines.push({ text: heading, size: 11.5, bold: true, color: [0, 0.188, 0.286], spaceBefore: 10 });
  };
  const pushBody = (text: string, indent = 0, bold = false, color: [number, number, number] = [0.17, 0.3, 0.39]) => {
    const maxChars = Math.max(48, 86 - Math.floor(indent / 4));
    for (const part of wrapLine(text, maxChars)) {
      lines.push({ text: part, size: 9.5, bold, color, indent });
    }
  };

  // Summary strip
  if (ins) {
    pushBody(
      `Clarity Score: ${ins.clarityScore}/100 (${ins.readiness}) | Engine Mode: ${
        ins.engine === "server" ? "Quadra Power Verification Engine (Server)" : "Browser Rule Engine (Offline)"
      }`,
      0,
      true,
      [0.757, 0.071, 0.122],
    );
  }
  pushBody(
    "Quadra Power Engine: 01 DB+Graph | 02 Adaption AI Web | 03 BriefQuadNet PyTorch | 04 Engine D Feasibility",
    0,
    false,
    [0, 0.188, 0.286],
  );

  // Original request
  pushHeading("ORIGINAL CLIENT REQUEST (VERBATIM QUOTE)");
  pushBody(`"${ws.request}"`, 8, false, [0, 0.188, 0.286]);

  if (v) {
    pushHeading("1. CLIENT DEMAND EXPLAINED");
    pushBody(v.clientDemandSummary);

    if (v.unavailableInfo.length > 0) {
      pushHeading("2. STILL TO BE CONFIRMED (NO ASSUMPTIONS)");
      for (const gap of v.unavailableInfo.slice(0, 10)) {
        pushBody(`- ${gap}`, 8);
      }
    }
  }

  pushHeading("3. PROJECT BRIEF SNAPSHOT");
  for (const row of brief.rows) {
    pushBody(`${row.field}: ${row.value ?? TO_BE_CONFIRMED}`, 8);
  }

  pushHeading("4. SCOPE REVIEW POINTS");
  for (const p of ws.points.slice(0, 20)) {
    const quotePart = p.quote ? ` ("${p.quote}")` : "";
    pushBody(`[${p.label.toUpperCase()}] ${p.text}${quotePart}`, 8);
  }

  const openQs = openQuestions(ws);
  if (openQs.length > 0) {
    pushHeading("5. PRIORITISED QUESTIONS FOR CLIENT");
    openQs.forEach((q, idx) => {
      pushBody(`${idx + 1}. [${q.priority.toUpperCase()}] ${q.text}`, 8);
    });
  }

  if (v && v.precautionaryLines.length > 0) {
    pushHeading("6. BEFORE YOU BUILD (PRECAUTIONARY ADVISORIES)");
    for (const p of v.precautionaryLines) {
      pushBody(`[${p.severity.toUpperCase()}] ${p.missingTopic}: ${p.clientGapStatement} ${p.developerAction}`, 8);
    }
  }

  if (v && v.roadmap.length > 0) {
    pushHeading("7. RECOMMENDED PHASED ROADMAP");
    for (const r of v.roadmap) {
      pushBody(`${r.phase} (${r.timeframe}) - ${r.title}`, 8, true, [0, 0.188, 0.286]);
      for (const d of r.deliverables) {
        pushBody(`- ${d}`, 18);
      }
      pushBody(`Exit Gate: ${r.gate}`, 18);
    }
  }

  if (costEstimate) {
    pushHeading(`8. RECOMMENDED PATH & COST ESTIMATE (${costEstimate.currency})`);
    pushBody(`${costEstimate.pathName} - Stack: ${costEstimate.stack.join(", ")}`, 8, true, [0, 0.188, 0.286]);
    pushBody(`Quote Range: ${costEstimate.quoteRange} | Target: ${costEstimate.recommendedQuote}`, 8);
    pushBody(`Effort: ${costEstimate.effortHours} | Timeline: ${costEstimate.estimatedWeeks}`, 8);
    for (const m of costEstimate.milestones) {
      pushBody(`- ${m}`, 14);
    }
  }

  // Paginate onto Letter (612 x 792 pt)
  const PAGE_W = 612;
  const PAGE_H = 792;
  const MARGIN_X = 44;
  const BOTTOM_Y = 46;

  const pageStreams: string[] = [];
  let stream = "";
  let y = PAGE_H - 118;
  let pageNo = 1;

  const startPage = (first: boolean) => {
    const ops: string[] = [];
    if (first) {
      // Deep Cosmos Blue header banner with Crimson bottom accent rule
      ops.push("0 0.188 0.286 rg", `${MARGIN_X} ${PAGE_H - 96} ${PAGE_W - MARGIN_X * 2} 60 re f`);
      ops.push("0.757 0.071 0.122 rg", `${MARGIN_X} ${PAGE_H - 99} ${PAGE_W - MARGIN_X * 2} 3 re f`);
      ops.push(
        "BT",
        "/F2 14 Tf",
        "1 1 1 rg",
        `${MARGIN_X + 12} ${PAGE_H - 56} Td`,
        `(${escapePdfString(toPdfAscii("BriefReady - Quadra Power Engine Agile Spec"))}) Tj`,
        "ET",
      );
      ops.push(
        "BT",
        "/F1 9 Tf",
        "0.99 0.94 0.84 rg",
        `${MARGIN_X + 12} ${PAGE_H - 72} Td`,
        `(${escapePdfString(toPdfAscii("Adaption AI  |  Partners: Inkloom AI & WeCode Coders - CodeEncoders"))}) Tj`,
        "ET",
      );
      ops.push(
        "BT",
        "/F2 9.5 Tf",
        "1 1 1 rg",
        `${MARGIN_X + 12} ${PAGE_H - 88} Td`,
        `(${escapePdfString(toPdfAscii(title).slice(0, 74))}) Tj`,
        "ET",
      );
      y = PAGE_H - 122;
    } else {
      y = PAGE_H - 56;
    }
    return ops.join("\n") + "\n";
  };

  const finishPage = () => {
    stream +=
      `0.4 0.45 0.52 rg BT /F1 8 Tf ${MARGIN_X} 24 Td ` +
      `(Made by CodeArceus | BriefReady x Adaption AI x WeCode Coders - CodeEncoders   |   Page ${pageNo}) Tj ET\n`;
    pageStreams.push(stream);
    pageNo += 1;
    stream = startPage(false);
  };

  stream = startPage(true);

  for (const item of lines) {
    const step = (item.spaceBefore ?? 0) + item.size + 4;
    if (y - step < BOTTOM_Y) {
      finishPage();
    }
    if (item.spaceBefore) y -= item.spaceBefore;
    const [r, g, b] = item.color ?? [0.15, 0.25, 0.35];
    const font = item.bold ? "/F2" : "/F1";
    const x = MARGIN_X + (item.indent ?? 0);
    stream += `${r.toFixed(3)} ${g.toFixed(3)} ${b.toFixed(3)} rg BT ${font} ${item.size} Tf ${x} ${y.toFixed(1)} Td (${escapePdfString(item.text)}) Tj ET\n`;
    y -= item.size + 4;
  }
  stream +=
    `0.4 0.45 0.52 rg BT /F1 8 Tf ${MARGIN_X} 24 Td ` +
    `(Made by CodeArceus | BriefReady x Adaption AI x WeCode Coders - CodeEncoders   |   Page ${pageNo}) Tj ET\n`;
  pageStreams.push(stream);

  // Assemble PDF objects
  const objects: string[] = [];
  // 1: Catalog, 2: Pages, 3: Helvetica, 4: Helvetica-Bold
  objects.push("<< /Type /Catalog /Pages 2 0 R >>");
  const pageKids: string[] = [];
  const firstPageObj = 5;
  for (let i = 0; i < pageStreams.length; i++) {
    pageKids.push(`${firstPageObj + i * 2} 0 R`);
  }
  objects.push(`<< /Type /Pages /Kids [ ${pageKids.join(" ")} ] /Count ${pageStreams.length} >>`);
  objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
  objects.push("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>");

  for (let i = 0; i < pageStreams.length; i++) {
    const contentObjId = firstPageObj + i * 2 + 1;
    objects.push(
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${PAGE_W} ${PAGE_H}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${contentObjId} 0 R >>`,
    );
    const body = pageStreams[i];
    objects.push(`<< /Length ${body.length} >>\nstream\n${body}endstream`);
  }

  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [0];
  for (let i = 0; i < objects.length; i++) {
    offsets.push(pdf.length);
    pdf += `${i + 1} 0 obj\n${objects[i]}\nendobj\n`;
  }
  const xrefOffset = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (let i = 1; i <= objects.length; i++) {
    pdf += `${String(offsets[i]).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF\n`;

  return new Blob([pdf], { type: "application/pdf" });
}
