/**
 * Splits the original request into plain-text segments for highlighting.
 *
 * Highlights come from the server's character offsets, never from searching
 * the text or injecting HTML (security plan R5). Each segment knows which
 * points quote it and whether it is a vague word, and the UI renders it as a
 * text node inside a <mark> or <span>.
 */
import type { VagueWord } from "./contract";
import type { WorkspacePoint } from "./workspace";

export type HighlightLabel = "confirmed" | "unclear";

export interface Segment {
  start: number;
  end: number;
  text: string;
  /** Label of the innermost quote covering this segment, if any. */
  label: HighlightLabel | null;
  /** Every point whose quote covers this segment. */
  pointIds: string[];
  vague: VagueWord | null;
}

interface Range {
  start: number;
  end: number;
}

const covers = (r: Range, start: number, end: number) => r.start <= start && r.end >= end;

export function segmentRequest(
  request: string,
  points: WorkspacePoint[],
  vagueWords: VagueWord[],
): Segment[] {
  const quoted = points.filter(
    (p): p is WorkspacePoint & { start: number; end: number; label: HighlightLabel } =>
      p.label !== "missing" &&
      p.start !== null &&
      p.end !== null &&
      p.end > p.start &&
      p.end <= request.length,
  );
  const vague = vagueWords.filter((v) => v.end > v.start && v.end <= request.length);

  const cuts = new Set<number>([0, request.length]);
  for (const r of [...quoted, ...vague]) {
    cuts.add(r.start);
    cuts.add(r.end);
  }
  const bounds = [...cuts].sort((a, b) => a - b);

  const segments: Segment[] = [];
  for (let i = 0; i < bounds.length - 1; i++) {
    const start = bounds[i];
    const end = bounds[i + 1];
    if (end <= start) continue;
    const covering = quoted
      .filter((p) => covers(p, start, end))
      .sort((a, b) => a.end - a.start - (b.end - b.start));
    segments.push({
      start,
      end,
      text: request.slice(start, end),
      label: covering[0]?.label ?? null,
      pointIds: covering.map((p) => p.id),
      vague: vague.find((v) => covers(v, start, end)) ?? null,
    });
  }
  return segments;
}
