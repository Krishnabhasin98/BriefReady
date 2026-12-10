/**
 * MOCK DATA. Not output from the real analysis.
 *
 * Until POST /api/analyse exists, the frontend runs against these responses.
 * They follow the agreed API contract exactly, so switching to the live
 * backend (NEXT_PUBLIC_API_MODE=live) changes no UI code.
 *
 * - The café example is hand-written from the Round 1 mockups.
 * - Any other text gets a rules-only response (degraded: true): vague words
 *   from a short list, and every checklist item Missing. That mirrors what
 *   the real backend returns when the model call fails, and it never
 *   invents a Confirmed point.
 */
import { checklistFor, checklistVersion } from "./checklists";
import type {
  AnalyseResponse,
  ProjectType,
  Question,
  ServerPoint,
  VagueWord,
} from "./contract";

export const EXAMPLE_REQUEST =
  "Hi! We're opening a second café in Pune and need a modern website for it, " +
  "something simple where people can see the menu and book a table. Our logo is ready. " +
  "Would be great to have it live ASAP, ideally before the launch on 15 January. " +
  "Budget is flexible.";

/** Finds `quote` in `text` and returns its offsets. Throws if absent. */
export function locate(text: string, quote: string): { start: number; end: number } {
  const start = text.indexOf(quote);
  if (start === -1) throw new Error(`Mock quote not in request: "${quote}"`);
  return { start, end: start + quote.length };
}

function quoted(
  id: string,
  group: ServerPoint["group"],
  label: "confirmed" | "unclear",
  text: string,
  quote: string,
  checklistId: string | null,
): ServerPoint {
  return { id, group, label, text, quote, ...locate(EXAMPLE_REQUEST, quote), source: "ai", checklistId };
}

function missing(
  id: string,
  group: ServerPoint["group"],
  text: string,
  checklistId: string,
): ServerPoint {
  return { id, group, label: "missing", text, quote: null, start: null, end: null, source: "checklist", checklistId };
}

function vague(word: string, why: string): VagueWord {
  return { word, ...locate(EXAMPLE_REQUEST, word), why };
}

export function cafeExampleResponse(): AnalyseResponse {
  const points: ServerPoint[] = [
    quoted("p1", "deliverables", "confirmed", "A website for the second café", "website", "deliverable"),
    quoted("p2", "features", "confirmed", "Menu page", "see the menu", "features"),
    quoted("p3", "features", "confirmed", "Table booking", "book a table", "features"),
    quoted("p4", "constraints", "unclear", "Visual style", "modern", "design_reference"),
    quoted("p5", "constraints", "unclear", "How simple, and for whom", "something simple", null),
    quoted("p6", "constraints", "unclear", "Budget", "Budget is flexible", "budget"),
    quoted("p7", "dates", "confirmed", "Café opens on 15 January", "the launch on 15 January", null),
    quoted("p8", "dates", "unclear", "Site go-live date", "ASAP, ideally before", "deadline"),
    quoted("p9", "responsibilities", "confirmed", "Client supplies the logo", "Our logo is ready", null),
    missing("p10", "features", "Which other pages, and how many", "pages"),
    missing("p11", "responsibilities", "Who writes the text and supplies photos", "content_owner"),
    missing("p12", "responsibilities", "Who hosts and maintains the site", "hosting"),
    missing("p13", "deliverables", "What counts as finished", "done"),
  ];
  const questions: Question[] = [
    { id: "q1", priority: "blocking", text: "Does the site need to be live before the café opens on 15 January, or earlier?", pointIds: ["p8"] },
    { id: "q2", priority: "blocking", text: "Besides the menu and booking, which pages do you need (for example About, Gallery, Contact)?", pointIds: ["p10"] },
    { id: "q3", priority: "blocking", text: "Who will provide the text and photos for the site?", pointIds: ["p11"] },
    { id: "q4", priority: "important", text: "Should booking be a simple request form, or show live table availability?", pointIds: ["p5"] },
    { id: "q5", priority: "important", text: "What budget range should I quote within?", pointIds: ["p6"] },
    { id: "q6", priority: "optional", text: "Could you share two or three sites whose look you would call modern?", pointIds: ["p4"] },
    { id: "q7", priority: "optional", text: "Who will host and look after the site after launch?", pointIds: ["p12"] },
  ];
  return {
    request: EXAMPLE_REQUEST,
    projectType: "website",
    points,
    vagueWords: [
      vague("modern", "No style reference"),
      vague("simple", "Simple for whom?"),
      vague("ASAP", "Not a date"),
      vague("flexible", "No range given"),
    ],
    questions,
    dropped: 0,
    degraded: false,
    notARequest: false,
    meta: { model: "mock", checklistVersion: "website-v1-draft", ms: 0 },
  };
}

/** Short list for the rules-only mock. The real list is vague-v1 (research). */
const VAGUE_LIST: Record<string, string> = {
  modern: "No style reference",
  simple: "Simple for whom?",
  clean: "No style reference",
  nice: "Not measurable",
  cool: "Not measurable",
  asap: "Not a date",
  soon: "Not a date",
  quickly: "Not a date",
  "user-friendly": "Not measurable",
  cheap: "No range given",
  affordable: "No range given",
  flexible: "No range given",
  etc: "List is open-ended",
};

export function findVagueWords(text: string): VagueWord[] {
  const found: VagueWord[] = [];
  const pattern = /[\p{L}\p{N}]+(?:-[\p{L}\p{N}]+)*/gu;
  for (const m of text.matchAll(pattern)) {
    const why = VAGUE_LIST[m[0].toLowerCase()];
    if (why && m.index !== undefined) {
      found.push({ word: m[0], start: m.index, end: m.index + m[0].length, why });
    }
  }
  return found;
}

const WORD = /[\p{L}\p{N}]+/gu;

export function rulesOnlyResponse(text: string, projectType: ProjectType = "website"): AnalyseResponse {
  const items = checklistFor(projectType);
  const points: ServerPoint[] = items.map((item, i) =>
    missing(`p${i + 1}`, item.group, item.label, item.id),
  );
  const ordered = [...items].sort((a, b) => Number(b.blocking) - Number(a.blocking));
  const questions: Question[] = ordered.slice(0, 7).map((item, i) => ({
    id: `q${i + 1}`,
    priority: item.blocking ? "blocking" : "optional",
    text: item.question,
    pointIds: [points[items.indexOf(item)].id],
  }));
  const wordCount = text.match(WORD)?.length ?? 0;
  return {
    request: text,
    projectType,
    points,
    vagueWords: findVagueWords(text),
    questions,
    dropped: 0,
    degraded: true,
    notARequest: wordCount < 3,
    meta: { model: "mock-rules-only", checklistVersion: checklistVersion(projectType), ms: 0 },
  };
}

export function mockAnalyse(text: string, projectType?: ProjectType): AnalyseResponse {
  if (text.trim() === EXAMPLE_REQUEST) return cafeExampleResponse();
  return rulesOnlyResponse(text, projectType ?? "website");
}
