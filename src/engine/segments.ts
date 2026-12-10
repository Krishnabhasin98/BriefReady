import { NEGATION_CUE_PATTERN, HEDGE_CUE_PATTERN } from './lexicon';
import type { AnnotatedSegment, ReviewFinding, VagueTermHit } from './types';

export interface TextClause {
  text: string;
  start: number;
  end: number;
  lineIndex: number;
}

/**
 * Splits raw pasted text into sentence/line clauses while preserving exact UTF-16 offsets.
 * Avoids breaking on decimals ($3,200.50), frameworks (Next.js), or common abbreviations (etc.).
 */
export function splitClauses(text: string): TextClause[] {
  const clauses: TextClause[] = [];
  if (!text) return clauses;

  let clauseStart = 0;
  let lineIndex = 0;

  const pushClause = (endIdx: number) => {
    let s = clauseStart;
    let e = endIdx;
    while (s < e && /\s/.test(text[s])) s++;
    while (e > s && /\s/.test(text[e - 1])) e--;
    if (e > s) {
      clauses.push({
        text: text.slice(s, e),
        start: s,
        end: e,
        lineIndex,
      });
    }
    clauseStart = endIdx;
  };

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '\n') {
      pushClause(i);
      clauseStart = i + 1;
      lineIndex++;
      continue;
    }

    if (ch === ';' || ch === '!' || ch === '?') {
      pushClause(i + 1);
      continue;
    }

    if (ch === '.') {
      const prev = text.slice(Math.max(0, i - 5), i);
      const next = text[i + 1] ?? '';
      const isDecimal = /\d$/.test(prev) && /\d/.test(next);
      const isDomainOrJs = /\.(?:js|ts|io|ai|com|org|net)$/i.test(text.slice(Math.max(0, i - 6), i + 4));
      const isAbbr = /\b(?:etc|approx|e\.g|i\.e|vs|mr|mrs|dr)$/i.test(prev);
      const endsSentence = next === '' || /\s/.test(next);
      if (!isDecimal && !isDomainOrJs && !isAbbr && endsSentence) {
        pushClause(i + 1);
      }
    }
  }

  pushClause(text.length);
  return clauses;
}

/**
 * Checks whether a match inside a clause falls under a local negation cue
 * (e.g., "No blog needed", "We don't need login or e-commerce").
 */
export function isNegatedInClause(clauseText: string, matchIndexInClause: number): boolean {
  const before = clauseText.slice(0, matchIndexInClause);
  // Stop negation boundary at contrasting conjunctions or semicolons
  const boundaries = [
    before.lastIndexOf(';'),
    before.toLowerCase().lastIndexOf(', but '),
    before.toLowerCase().lastIndexOf(' but '),
    before.toLowerCase().lastIndexOf(' however '),
  ];
  const boundary = Math.max(...boundaries);
  const localPrefix = boundary >= 0 ? before.slice(boundary) : before;
  return NEGATION_CUE_PATTERN.test(localPrefix);
}

/**
 * Checks whether a match inside a clause falls under a local hedging cue
 * (e.g., "and maybe online ordering" -> hedged, while preceding "contact form" -> NOT hedged).
 */
export function isHedgedInClause(clauseText: string, matchIndexInClause: number): { hedged: boolean; cue?: string } {
  const before = clauseText.slice(0, matchIndexInClause);
  const splitRegex = /(?:,|;|\band\b|\bbut\b|\bplus\b|:|\n)/gi;
  let lastBoundary = 0;
  let m: RegExpExecArray | null;
  while ((m = splitRegex.exec(before)) !== null) {
    lastBoundary = m.index + m[0].length;
  }
  const localPrefix = before.slice(lastBoundary);
  const hedgeMatch = HEDGE_CUE_PATTERN.exec(localPrefix);
  if (hedgeMatch) {
    return { hedged: true, cue: hedgeMatch[0] };
  }
  return { hedged: false };
}

/**
 * Builds an exhaustive, non-overlapping array of annotated text segments covering [0..text.length].
 * Invariant: segments.map(s => s.text).join('') === text
 */
export function buildAnnotatedSegments(
  text: string,
  findings: ReviewFinding[],
  vagueHits: VagueTermHit[],
): AnnotatedSegment[] {
  if (!text) return [];

  interface SpanEntry {
    start: number;
    end: number;
    kind: 'confirmed' | 'unclear';
    findingId: string;
    tooltip: string;
    priority: number;
  }

  const entries: SpanEntry[] = [];

  for (const f of findings) {
    if (f.dismissed || !f.span) continue;
    if (f.span.start < 0 || f.span.end > text.length || f.span.start >= f.span.end) continue;
    entries.push({
      start: f.span.start,
      end: f.span.end,
      kind: f.status === 'confirmed' ? 'confirmed' : 'unclear',
      findingId: f.id,
      tooltip: `${f.status === 'confirmed' ? 'Confirmed' : 'Unclear'}: ${f.title}`,
      // Shorter spans & unclear spans get higher priority so specific vague tokens shine inside longer confirmed clauses
      priority: (f.status === 'unclear' ? 10000 : 1000) - (f.span.end - f.span.start),
    });
  }

  for (const hit of vagueHits) {
    if (hit.start < 0 || hit.end > text.length || hit.start >= hit.end) continue;
    const isResolvedOrDismissed = findings.some(
      (f) =>
        (f.dismissed || f.status === 'confirmed') &&
        f.vagueTerms.length > 0 &&
        f.span &&
        hit.start >= f.span.start &&
        hit.end <= f.span.end,
    );
    if (isResolvedOrDismissed) continue;

    const matchingFinding = findings.find(
      (f) => !f.dismissed && f.status === 'unclear' && f.span && hit.start >= f.span.start && hit.end <= f.span.end,
    );
    entries.push({
      start: hit.start,
      end: hit.end,
      kind: 'unclear',
      findingId: matchingFinding?.id ?? hit.findingId,
      tooltip: `Unclear ("${hit.term}"): ${hit.reason}`,
      priority: 20000 - (hit.end - hit.start),
    });
  }

  // Collect all unique boundary points across [0..text.length]
  const boundaries = new Set<number>([0, text.length]);
  for (const e of entries) {
    boundaries.add(e.start);
    boundaries.add(e.end);
  }
  const sortedPoints = Array.from(boundaries).sort((a, b) => a - b);

  const rawSegments: AnnotatedSegment[] = [];
  for (let i = 0; i < sortedPoints.length - 1; i++) {
    const start = sortedPoints[i];
    const end = sortedPoints[i + 1];
    if (end <= start) continue;

    const covering = entries.filter((e) => e.start <= start && e.end >= end);
    if (covering.length === 0) {
      rawSegments.push({
        text: text.slice(start, end),
        start,
        end,
        kind: 'plain',
        findingIds: [],
      });
      continue;
    }

    covering.sort((a, b) => b.priority - a.priority);
    const primary = covering[0];
    const findingIds = Array.from(new Set(covering.map((c) => c.findingId)));
    rawSegments.push({
      text: text.slice(start, end),
      start,
      end,
      kind: primary.kind,
      findingIds,
      tooltip: primary.tooltip,
    });
  }

  // Merge adjacent segments of the same kind and identical primary finding set
  const merged: AnnotatedSegment[] = [];
  for (const seg of rawSegments) {
    const prev = merged[merged.length - 1];
    if (
      prev &&
      prev.kind === seg.kind &&
      prev.tooltip === seg.tooltip &&
      prev.findingIds.join(',') === seg.findingIds.join(',')
    ) {
      prev.text += seg.text;
      prev.end = seg.end;
    } else {
      merged.push({ ...seg });
    }
  }

  return merged;
}
