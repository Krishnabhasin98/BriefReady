import {
  DELIVERABLE_RULES,
  FEATURE_RULES,
  TECH_STACK_PATTERN,
  VAGUE_TERM_RULES,
} from './lexicon';
import {
  buildAnnotatedSegments,
  isHedgedInClause,
  isNegatedInClause,
  splitClauses,
  type TextClause,
} from './segments';
import type {
  BriefAnalysis,
  BriefField,
  BriefFieldKey,
  ChecklistItem,
  ClientQuestion,
  PillarScore,
  ReviewFinding,
  VagueTermHit,
} from './types';

const TBC = 'To be confirmed';

const WORD_TO_NUM: Record<string, number> = {
  one: 1,
  two: 2,
  three: 3,
  four: 4,
  five: 5,
  six: 6,
  seven: 7,
  eight: 8,
  nine: 9,
  ten: 10,
};

function overlapsAny(start: number, end: number, ranges: Array<{ start: number; end: number }>): boolean {
  return ranges.some((r) => start < r.end && end > r.start);
}

function findContainingClause(clauses: TextClause[], start: number, end: number): TextClause | undefined {
  return clauses.find((c) => start >= c.start && end <= c.end) ?? clauses.find((c) => start < c.end && end > c.start);
}

function parsePageList(rawList: string): string[] {
  return rawList
    .split(/,|\band\b/i)
    .map((s) => s.replace(/^[:\-\s(]+|[\s).]+$/g, '').trim())
    .filter((s) => s.length > 0 && s.length <= 36);
}

function makeChecklistId(prefix: string, idx: number): string {
  return `chk-${prefix}-${idx}`;
}

export function analyzeProjectRequest(rawInput: string): BriefAnalysis {
  const originalRequest = rawInput;
  const trimmed = originalRequest.trim();
  const analyzedAt = new Date().toISOString();

  if (!trimmed) {
    return emptyAnalysis(originalRequest, analyzedAt);
  }

  const clauses = splitClauses(originalRequest);
  const findings: ReviewFinding[] = [];
  const vagueHits: VagueTermHit[] = [];
  const vagueRanges: Array<{ start: number; end: number }> = [];

  let findingCounter = 1;
  const nextId = (prefix: string) => `${prefix}-${findingCounter++}`;

  // 1. Detect vague terms, subjective adjectives, open-ended phrasing, and urgency buzzwords
  const rawVagueMatches: Array<{
    rule: (typeof VAGUE_TERM_RULES)[number];
    term: string;
    start: number;
    end: number;
  }> = [];

  for (const rule of VAGUE_TERM_RULES) {
    const flags = rule.pattern.flags.includes('g') ? rule.pattern.flags : `${rule.pattern.flags}g`;
    const re = new RegExp(rule.pattern.source, flags);
    let match: RegExpExecArray | null;
    while ((match = re.exec(originalRequest)) !== null) {
      rawVagueMatches.push({
        rule,
        term: match[0],
        start: match.index,
        end: match.index + match[0].length,
      });
    }
  }

  // Prefer longer, more specific vague matches first (e.g., "fast turnaround" over "fast", "around $4,500" over "around")
  rawVagueMatches.sort((a, b) => b.end - b.start - (a.end - a.start) || a.start - b.start);

  for (const m of rawVagueMatches) {
    if (overlapsAny(m.start, m.end, vagueRanges)) continue;
    vagueRanges.push({ start: m.start, end: m.end });

    const hitId = nextId('vague');
    const findingId = nextId('f');
    vagueHits.push({
      id: hitId,
      findingId,
      term: m.term,
      category: m.rule.category,
      start: m.start,
      end: m.end,
      reason: m.rule.reason,
      suggestedQuestion: m.rule.suggestedQuestion,
      dimension: m.rule.dimension,
    });

    const titleByCategory: Record<VagueTermHit['category'], string> = {
      aesthetic: `Subjective visual direction ("${m.term}")`,
      timeline: `Unspecified timeline phrasing ("${m.term}")`,
      scope: `Open-ended scope wording ("${m.term}")`,
      budget: `Unclear budget expectation ("${m.term}")`,
      quality: `Unmeasured quality requirement ("${m.term}")`,
      hedging: `Tentative wording ("${m.term}")`,
    };

    findings.push({
      id: findingId,
      dimension: m.rule.dimension,
      status: 'unclear',
      title: titleByCategory[m.rule.category],
      summary: m.rule.reason,
      quote: m.term,
      span: { start: m.start, end: m.end, quote: m.term },
      vagueTerms: [m.term],
      clarificationNeeded: m.rule.suggestedQuestion,
      source: 'quoted',
      briefFieldKey: m.rule.briefFieldKey,
    });
  }

  // Sort vagueHits chronologically in the original request
  vagueHits.sort((a, b) => a.start - b.start);

  // 2. Extract deliverables / project type
  const deliverableMatches: Array<{
    rule: (typeof DELIVERABLE_RULES)[number];
    text: string;
    start: number;
    end: number;
  }> = [];

  for (const rule of DELIVERABLE_RULES) {
    const re = new RegExp(rule.pattern.source, 'gi');
    let match: RegExpExecArray | null;
    while ((match = re.exec(originalRequest)) !== null) {
      deliverableMatches.push({
        rule,
        text: match[0],
        start: match.index,
        end: match.index + match[0].length,
      });
    }
  }

  deliverableMatches.sort((a, b) => b.end - b.start - (a.end - a.start) || a.start - b.start);
  const occupiedDeliverables: Array<{ start: number; end: number }> = [];
  const confirmedProjectTypes: string[] = [];

  for (const dm of deliverableMatches) {
    if (overlapsAny(dm.start, dm.end, occupiedDeliverables)) continue;
    occupiedDeliverables.push({ start: dm.start, end: dm.end });

    const clause = findContainingClause(clauses, dm.start, dm.end);
    const localIdx = clause ? dm.start - clause.start : 0;
    const negated = clause ? isNegatedInClause(clause.text, localIdx) : false;
    const hedge = clause ? isHedgedInClause(clause.text, localIdx) : { hedged: false };

    if (negated) {
      findings.push({
        id: nextId('f'),
        dimension: 'deliverables',
        status: 'confirmed',
        title: `Explicit exclusion: ${dm.rule.label}`,
        summary: `Client explicitly stated this deliverable is out of scope.`,
        quote: clause?.text ?? dm.text,
        span: clause ? { start: clause.start, end: clause.end, quote: clause.text } : { start: dm.start, end: dm.end, quote: dm.text },
        vagueTerms: [],
        clarificationNeeded: null,
        source: 'quoted',
        briefFieldKey: 'pagesAndScope',
      });
      continue;
    }

    if (hedge.hedged) {
      findings.push({
        id: nextId('f'),
        dimension: 'deliverables',
        status: 'unclear',
        title: `Tentative deliverable: ${dm.rule.label}`,
        summary: `Mentioned with hedging ("${hedge.cue ?? 'maybe'}"), so v1 inclusion is not confirmed.`,
        quote: clause?.text ?? dm.text,
        span: { start: dm.start, end: dm.end, quote: dm.text },
        vagueTerms: hedge.cue ? [hedge.cue] : [],
        clarificationNeeded: `Should "${dm.rule.label}" be included in Phase 1 or deferred to a later phase?`,
        source: 'quoted',
        briefFieldKey: 'projectType',
      });
      continue;
    }

    if (!confirmedProjectTypes.includes(dm.rule.label)) {
      confirmedProjectTypes.push(dm.rule.label);
      findings.push({
        id: nextId('f'),
        dimension: 'deliverables',
        status: 'confirmed',
        title: `Project format: ${dm.rule.label}`,
        summary: `Primary deliverable format "${dm.text}" is explicitly requested (specific page count and inner scope still checked separately).`,
        quote: dm.text,
        span: { start: dm.start, end: dm.end, quote: dm.text },
        vagueTerms: [],
        clarificationNeeded: null,
        source: 'quoted',
        briefFieldKey: 'projectType',
      });
    }
  }

  // 3. Extract explicit page/screen counts & named pages
  const confirmedPages: string[] = [];
  let confirmedPageCount: number | null = null;
  let pageQuote: string | null = null;

  const pageCountRegex =
    /\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)[- ](pages?|screens?|views?)(?:\s+(?:marketing\s+)?(?:website|site|app))?(?:\s*[:(\-]\s*([^.)\n]+)\)?)?/gi;
  let pageMatch: RegExpExecArray | null;
  while ((pageMatch = pageCountRegex.exec(originalRequest)) !== null) {
    const rawNum = pageMatch[1].toLowerCase();
    const num = Number.isNaN(Number(rawNum)) ? (WORD_TO_NUM[rawNum] ?? null) : Number(rawNum);
    const unit = pageMatch[2].toLowerCase();
    const listPart = pageMatch[3];
    const start = pageMatch.index;
    const end = start + pageMatch[0].length;
    const fullPhrase = pageMatch[0];

    const clause = findContainingClause(clauses, start, end);
    const localIdx = clause ? start - clause.start : 0;
    const hedge = clause ? isHedgedInClause(clause.text, localIdx) : { hedged: false };

    if (num && !hedge.hedged) {
      confirmedPageCount = num;
      pageQuote = fullPhrase;
      const parsedPages = listPart ? parsePageList(listPart) : [];
      for (const p of parsedPages) {
        if (!confirmedPages.includes(p)) confirmedPages.push(p);
      }

      findings.push({
        id: nextId('f'),
        dimension: 'deliverables',
        status: 'confirmed',
        title: parsedPages.length > 0 ? `${num} named ${unit}: ${parsedPages.join(', ')}` : `Scope size: ${num} ${unit}`,
        summary:
          parsedPages.length > 0
            ? `Exact count (${num} ${unit}) and named page list explicitly provided.`
            : `Page/screen count (${num} ${unit}) stated; exact page titles should still be confirmed if not listed.`,
        quote: fullPhrase,
        span: { start, end, quote: fullPhrase },
        vagueTerms: [],
        clarificationNeeded: parsedPages.length === 0 ? 'Which specific pages or screens make up that count?' : null,
        source: 'quoted',
        briefFieldKey: 'pagesAndScope',
      });
    }
  }

  // Also detect single-page / one-pager
  const singlePageMatch = /\b(single[- ]page|one[- ]pager)\b/i.exec(originalRequest);
  if (singlePageMatch && confirmedPageCount === null) {
    confirmedPageCount = 1;
    pageQuote = singlePageMatch[0];
    findings.push({
      id: nextId('f'),
      dimension: 'deliverables',
      status: 'confirmed',
      title: 'Scope size: Single-page layout (1 page)',
      summary: 'Single-page format explicitly requested.',
      quote: singlePageMatch[0],
      span: {
        start: singlePageMatch.index,
        end: singlePageMatch.index + singlePageMatch[0].length,
        quote: singlePageMatch[0],
      },
      vagueTerms: [],
      clarificationNeeded: null,
      source: 'quoted',
      briefFieldKey: 'pagesAndScope',
    });
  }

  // 4. Extract Features & Integrations (respecting negation and hedging!)
  const occupiedFeatures: Array<{ start: number; end: number }> = [];
  const confirmedFeatureLabels: Array<{ label: string; quote: string }> = [];
  const excludedFeatureLabels: string[] = [];

  for (const rule of FEATURE_RULES) {
    const re = new RegExp(rule.pattern.source, 'gi');
    let match: RegExpExecArray | null;
    while ((match = re.exec(originalRequest)) !== null) {
      const start = match.index;
      const end = start + match[0].length;
      if (overlapsAny(start, end, occupiedFeatures)) continue;
      occupiedFeatures.push({ start, end });

      const clause = findContainingClause(clauses, start, end);
      const localIdx = clause ? start - clause.start : 0;
      const negated = clause ? isNegatedInClause(clause.text, localIdx) : false;
      const hedge = clause ? isHedgedInClause(clause.text, localIdx) : { hedged: false };
      const matchedQuote = match[0];

      if (negated) {
        if (!excludedFeatureLabels.includes(rule.label)) {
          excludedFeatureLabels.push(rule.label);
          findings.push({
            id: nextId('f'),
            dimension: 'features',
            status: 'confirmed',
            title: `Explicit exclusion: ${rule.label}`,
            summary: `Client explicitly excluded "${rule.label}" from scope.`,
            quote: clause?.text ?? matchedQuote,
            span: clause
              ? { start: clause.start, end: clause.end, quote: clause.text }
              : { start, end, quote: matchedQuote },
            vagueTerms: [],
            clarificationNeeded: null,
            source: 'quoted',
            briefFieldKey: 'features',
          });
        }
        continue;
      }

      if (hedge.hedged) {
        const cueRelIdx =
          clause && hedge.cue
            ? clause.text.toLowerCase().lastIndexOf(hedge.cue.toLowerCase(), localIdx)
            : -1;
        const spanStart = cueRelIdx >= 0 && clause ? clause.start + cueRelIdx : start;
        const hedgeQuote = originalRequest.slice(spanStart, end);
        findings.push({
          id: nextId('f'),
          dimension: 'features',
          status: 'unclear',
          title: `Tentative feature: ${rule.label}`,
          summary: `Prefaced with "${hedge.cue ?? 'hedging'}" — do not include in base estimate without confirming v1 priority.`,
          quote: hedgeQuote,
          span: { start: spanStart, end, quote: hedgeQuote },
          vagueTerms: hedge.cue ? [hedge.cue] : [],
          clarificationNeeded: `Is "${rule.label}" required for launch, or should it be quoted separately as Phase 2?`,
          source: 'quoted',
          briefFieldKey: 'features',
        });
        continue;
      }

      if (!confirmedFeatureLabels.some((f) => f.label === rule.label)) {
        confirmedFeatureLabels.push({ label: rule.label, quote: matchedQuote });
        findings.push({
          id: nextId('f'),
          dimension: 'features',
          status: 'confirmed',
          title: `Feature: ${rule.label}`,
          summary: `Explicitly requested in the client message.`,
          quote: matchedQuote,
          span: { start, end, quote: matchedQuote },
          vagueTerms: [],
          clarificationNeeded: null,
          source: 'quoted',
          briefFieldKey: 'features',
        });
      }
    }
  }

  // Responsive / device support check
  const desktopMobileMatch = /\bdesktop and mobile\b/i.exec(originalRequest);
  const responsiveMatch = /\b(responsive|mobile-friendly)\b/i.exec(originalRequest);
  if (desktopMobileMatch) {
    findings.push({
      id: nextId('f'),
      dimension: 'constraints',
      status: 'confirmed',
      title: 'Device targets: Desktop & mobile',
      summary: 'Target device classes explicitly specified.',
      quote: desktopMobileMatch[0],
      span: {
        start: desktopMobileMatch.index,
        end: desktopMobileMatch.index + desktopMobileMatch[0].length,
        quote: desktopMobileMatch[0],
      },
      vagueTerms: [],
      clarificationNeeded: null,
      source: 'quoted',
      briefFieldKey: 'technicalConstraints',
    });
  } else if (responsiveMatch) {
    findings.push({
      id: nextId('f'),
      dimension: 'constraints',
      status: 'confirmed',
      title: 'Responsive layout constraint',
      summary: 'Responsive behavior is requested across screen sizes.',
      quote: responsiveMatch[0],
      span: {
        start: responsiveMatch.index,
        end: responsiveMatch.index + responsiveMatch[0].length,
        quote: responsiveMatch[0],
      },
      vagueTerms: [],
      clarificationNeeded: null,
      source: 'quoted',
      briefFieldKey: 'technicalConstraints',
    });
  }

  // 5. Extract Explicit Dates & Timeline Milestones
  const datePatterns = [
    /\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s*\d{4})?\b/gi,
    /\b20\d{2}-\d{2}-\d{2}\b/g,
    /\b\d{1,2}\/\d{1,2}\/\d{2,4}\b/g,
    /\b(?:within|in)\s+\d+\s+(?:business\s+)?(?:days?|weeks?|months?)\b/gi,
  ];

  const confirmedDeadlines: string[] = [];
  const confirmedAssetDates: string[] = [];
  const occupiedDates: Array<{ start: number; end: number }> = [];

  for (const pat of datePatterns) {
    const re = new RegExp(pat.source, pat.flags);
    let m: RegExpExecArray | null;
    while ((m = re.exec(originalRequest)) !== null) {
      const start = m.index;
      const end = start + m[0].length;
      if (overlapsAny(start, end, occupiedDates)) continue;
      occupiedDates.push({ start, end });

      const clause = findContainingClause(clauses, start, end);
      const localIdx = clause ? start - clause.start : 0;
      const hedge = clause ? isHedgedInClause(clause.text, localIdx) : { hedged: false };
      const contextBefore = originalRequest.slice(Math.max(0, start - 90), start).toLowerCase();
      const isClientAssetMilestone = /\b(supply|provide|send|deliver|share|copy|photography|photos|dns|assets)\b/.test(
        contextBefore,
      ) && !/\b(launch|live|website by|project by|target launch)\b/.test(contextBefore);

      if (hedge.hedged) {
        findings.push({
          id: nextId('f'),
          dimension: 'timeline',
          status: 'unclear',
          title: `Tentative date: ${m[0]}`,
          summary: `Date is qualified by uncertain wording ("${hedge.cue ?? 'around'}").`,
          quote: clause?.text ?? m[0],
          span: { start, end, quote: m[0] },
          vagueTerms: hedge.cue ? [hedge.cue] : [],
          clarificationNeeded: `Is ${m[0]} a firm deadline or an approximate target?`,
          source: 'quoted',
          briefFieldKey: 'timeline',
        });
      } else if (isClientAssetMilestone) {
        confirmedAssetDates.push(m[0]);
        findings.push({
          id: nextId('f'),
          dimension: 'ownership',
          status: 'confirmed',
          title: `Client asset deadline: ${m[0]}`,
          summary: `Client committed to supplying required inputs/access by ${m[0]}.`,
          quote: clause?.text ?? m[0],
          span: { start, end, quote: m[0] },
          vagueTerms: [],
          clarificationNeeded: null,
          source: 'quoted',
          briefFieldKey: 'contentOwnership',
        });
      } else {
        confirmedDeadlines.push(m[0]);
        findings.push({
          id: nextId('f'),
          dimension: 'timeline',
          status: 'confirmed',
          title: `Target deadline / timeframe: ${m[0]}`,
          summary: `Explicit target date or delivery window stated in request.`,
          quote: clause?.text ?? m[0],
          span: { start, end, quote: m[0] },
          vagueTerms: [],
          clarificationNeeded: null,
          source: 'quoted',
          briefFieldKey: 'timeline',
        });
      }
    }
  }

  // 6. Extract Explicit Budget Figures (distinguishing fixed vs approximate)
  const budgetRegex =
    /(?:(?:fixed\s+)?budget(?:\s*(?::|is|of))?\s*)?(?:[$€£]\s?\d[\d,]*(?:\.\d+)?(?:\s?[kKmM])?|\b\d[\d,]*(?:\.\d+)?\s?(?:USD|EUR|GBP|dollars)\b)/gi;
  const confirmedBudgets: string[] = [];
  let bm: RegExpExecArray | null;
  while ((bm = budgetRegex.exec(originalRequest)) !== null) {
    const start = bm.index;
    const end = start + bm[0].length;
    // Skip if already covered by vague-budget-approx ("around $4,500")
    if (overlapsAny(start, end, vagueRanges)) continue;
    const prevSlice = originalRequest.slice(Math.max(0, start - 20), start).toLowerCase();
    if (/\b(around|roughly|approx\.?|approximately)\s*$/i.test(prevSlice)) continue;

    confirmedBudgets.push(bm[0].trim());
    findings.push({
      id: nextId('f'),
      dimension: 'constraints',
      status: 'confirmed',
      title: `Budget constraint: ${bm[0].trim()}`,
      summary: `Explicit monetary budget stated in request.`,
      quote: bm[0].trim(),
      span: { start, end, quote: bm[0].trim() },
      vagueTerms: [],
      clarificationNeeded: null,
      source: 'quoted',
      briefFieldKey: 'budget',
    });
  }

  // 7. Extract Technical Stack & Platform Constraints
  const confirmedTech: string[] = [];
  const techRe = new RegExp(TECH_STACK_PATTERN.source, 'gi');
  let tm: RegExpExecArray | null;
  while ((tm = techRe.exec(originalRequest)) !== null) {
    const start = tm.index;
    const end = start + tm[0].length;
    const clause = findContainingClause(clauses, start, end);
    const localIdx = clause ? start - clause.start : 0;
    const negated = clause ? isNegatedInClause(clause.text, localIdx) : false;
    const canonical = tm[0];
    if (!negated && !confirmedTech.some((t) => t.toLowerCase() === canonical.toLowerCase())) {
      confirmedTech.push(canonical);
      findings.push({
        id: nextId('f'),
        dimension: 'constraints',
        status: 'confirmed',
        title: `Platform / tool constraint: ${canonical}`,
        summary: `Explicit platform, framework, hosting, or integration tool named.`,
        quote: canonical,
        span: { start, end, quote: canonical },
        vagueTerms: [],
        clarificationNeeded: null,
        source: 'quoted',
        briefFieldKey: 'technicalConstraints',
      });
    }
  }

  // 8. Extract Ownership & Responsibilities (Content, Assets, Hosting/DNS, Build)
  let hasContentOwner = false;
  let hasHostingOrBuilderOwner = false;
  const confirmedOwnershipNotes: string[] = [];

  for (const clause of clauses) {
    const clientSupplyMatch =
      /\b(?:client(?:\s*\([^)]+\))?|we|i)\s+(?:will\s+|already\s+)?(?:supply|provide|send|deliver|share|have|write)\b[^.!?\n]*/i.exec(
        clause.text,
      );
    if (clientSupplyMatch) {
      const matched = clientSupplyMatch[0];
      const lower = matched.toLowerCase();
      if (/\b(copy|content|text|photo|photography|image|logo|brand|figma)\b/.test(lower)) {
        hasContentOwner = true;
      }
      if (/\b(dns|domain|hosting|account)\b/.test(lower)) {
        hasHostingOrBuilderOwner = true;
      }
      confirmedOwnershipNotes.push(matched);
      findings.push({
        id: nextId('f'),
        dimension: 'ownership',
        status: 'confirmed',
        title: 'Client responsibility stated',
        summary: `Client explicitly takes responsibility for supplying listed inputs.`,
        quote: matched,
        span: {
          start: clause.start + clientSupplyMatch.index,
          end: clause.start + clientSupplyMatch.index + matched.length,
          quote: matched,
        },
        vagueTerms: [],
        clarificationNeeded: null,
        source: 'quoted',
        briefFieldKey: 'contentOwnership',
      });
    }

    const builderHandleMatch =
      /\b(?:you|developer|agency|team)\s+(?:will\s+)?(?:handle|build|provide|manage|set up|deploy)\b[^.!?\n]*/i.exec(
        clause.text,
      );
    if (builderHandleMatch) {
      const matched = builderHandleMatch[0];
      hasHostingOrBuilderOwner = true;
      confirmedOwnershipNotes.push(matched);
      findings.push({
        id: nextId('f'),
        dimension: 'ownership',
        status: 'confirmed',
        title: 'Builder responsibility stated',
        summary: `Builder/developer deliverable responsibility is explicitly assigned.`,
        quote: matched,
        span: {
          start: clause.start + builderHandleMatch.index,
          end: clause.start + builderHandleMatch.index + matched.length,
          quote: matched,
        },
        vagueTerms: [],
        clarificationNeeded: null,
        source: 'quoted',
        briefFieldKey: 'contentOwnership',
      });
    }
  }

  // 9. Target Audience / Business Goal & Definition of Done
  let confirmedPurpose: string | null = null;
  const purposeMatches = [
    /\b(?:B2B\s+SaaS|SaaS)\b/i.exec(originalRequest),
    /\bfor\s+students(?:\s+(?:where|to)\s+[^,.!?\n]{3,60})?/i.exec(originalRequest),
    /\bfor\s+(?:my|our|a|local|handmade)\s+[a-z][a-z\s]{2,28}\b/i.exec(originalRequest),
    /\bClient\s*\([^)]+\)/i.exec(originalRequest),
  ].filter(Boolean) as RegExpExecArray[];

  if (purposeMatches.length > 0) {
    const pm = purposeMatches[0];
    confirmedPurpose = pm[0].trim();
    findings.push({
      id: nextId('f'),
      dimension: 'definition_of_done',
      status: 'confirmed',
      title: `Business context / audience: ${confirmedPurpose}`,
      summary: `Business domain or target audience cue stated in the request.`,
      quote: confirmedPurpose,
      span: { start: pm.index, end: pm.index + pm[0].length, quote: pm[0] },
      vagueTerms: [],
      clarificationNeeded: null,
      source: 'quoted',
      briefFieldKey: 'goalAndAudience',
    });
  }

  let hasAcceptanceCriteria = false;
  const confirmedDoDNotes: string[] = [];
  const dodMatch =
    /\b(?:acceptance criteria\s*:[^.\n]+|passes lighthouse[^.\n]+|qa sign-off|verified in staging|staging link for qa sign-off)\b/gi;
  let dm2: RegExpExecArray | null;
  while ((dm2 = dodMatch.exec(originalRequest)) !== null) {
    hasAcceptanceCriteria = true;
    confirmedDoDNotes.push(dm2[0].trim());
    findings.push({
      id: nextId('f'),
      dimension: 'definition_of_done',
      status: 'confirmed',
      title: 'Acceptance / QA criteria stated',
      summary: `Measurable verification or sign-off gate explicitly defined.`,
      quote: dm2[0].trim(),
      span: { start: dm2.index, end: dm2.index + dm2[0].length, quote: dm2[0].trim() },
      vagueTerms: [],
      clarificationNeeded: null,
      source: 'quoted',
      briefFieldKey: 'definitionOfDone',
    });
  }

  // 10. Generate Missing Decision Findings (Only for genuinely unsettled core areas!)
  const hasUnclearTimeline = vagueHits.some((h) => h.dimension === 'timeline');
  const hasUnclearBudget = vagueHits.some((h) => h.dimension === 'constraints' && h.category === 'budget');
  const hasUnclearScopeQuantifier = vagueHits.some((h) => h.dimension === 'deliverables' && h.category === 'scope');
  const hasDeferredDoD = vagueHits.some((h) => h.id && h.reason.includes('Deferring scope'));

  if (confirmedProjectTypes.length === 0) {
    findings.push({
      id: nextId('f'),
      dimension: 'deliverables',
      status: 'missing',
      title: 'Missing: Core deliverable format',
      summary: 'Request does not state whether the output is a marketing site, web app, mobile app, store, or redesign.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'What exact product or deliverable are we building (e.g., marketing website, web app, mobile app)?',
      source: 'quoted',
      briefFieldKey: 'projectType',
    });
  }

  if (confirmedPageCount === null && confirmedPages.length === 0 && !hasUnclearScopeQuantifier) {
    findings.push({
      id: nextId('f'),
      dimension: 'deliverables',
      status: 'missing',
      title: 'Missing: Page count & site structure',
      summary: 'No page count, screen list, or sitemap is specified, so scope size cannot be estimated accurately.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'How many pages or screens are needed, and what should each page cover?',
      source: 'quoted',
      briefFieldKey: 'pagesAndScope',
    });
  }

  if (confirmedFeatureLabels.length === 0) {
    findings.push({
      id: nextId('f'),
      dimension: 'features',
      status: 'missing',
      title: 'Missing: Required features & user actions',
      summary: 'Request does not state what visitors or users must actually do (e.g., contact form, booking, checkout, CMS, or login).',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'What core actions must users or admins be able to perform on launch day?',
      source: 'quoted',
      briefFieldKey: 'features',
    });
  }

  if (confirmedDeadlines.length === 0 && !hasUnclearTimeline) {
    findings.push({
      id: nextId('f'),
      dimension: 'timeline',
      status: 'missing',
      title: 'Missing: Target launch date & milestones',
      summary: 'No delivery timeline, deadline, or review window is mentioned.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'When do you aim to launch, and are there key intermediate review dates?',
      source: 'quoted',
      briefFieldKey: 'timeline',
    });
  }

  if (!hasContentOwner) {
    findings.push({
      id: nextId('f'),
      dimension: 'ownership',
      status: 'missing',
      title: 'Missing: Content, copy & brand asset ownership',
      summary: 'Request does not say who will write the copy or supply photography, logo files, and brand assets.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'Will you supply the final text, photos, and brand assets, or should content creation be included in scope?',
      source: 'quoted',
      briefFieldKey: 'contentOwnership',
    });
  }

  if (!hasHostingOrBuilderOwner && confirmedTech.length === 0) {
    findings.push({
      id: nextId('f'),
      dimension: 'constraints',
      status: 'missing',
      title: 'Missing: Platform, hosting & domain setup',
      summary: 'No CMS, tech stack, hosting provider, or domain ownership preference is stated.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'Do you have an existing domain, hosting account, or preferred platform (e.g., Webflow, Shopify, Next.js)?',
      source: 'quoted',
      briefFieldKey: 'technicalConstraints',
    });
  }

  if (confirmedBudgets.length === 0 && !hasUnclearBudget) {
    findings.push({
      id: nextId('f'),
      dimension: 'constraints',
      status: 'missing',
      title: 'Missing: Budget range & commercial expectations',
      summary: 'No budget ceiling, range, or pricing model is mentioned.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'What budget range have you allocated for this project?',
      source: 'quoted',
      briefFieldKey: 'budget',
    });
  }

  if (!confirmedPurpose) {
    findings.push({
      id: nextId('f'),
      dimension: 'definition_of_done',
      status: 'missing',
      title: 'Missing: Target audience & primary business goal',
      summary: 'Request does not identify who the users are or what business outcome defines success.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'Who is the primary audience, and what is the main goal you want visitors to complete?',
      source: 'quoted',
      briefFieldKey: 'goalAndAudience',
    });
  }

  if (!hasAcceptanceCriteria && !hasDeferredDoD) {
    findings.push({
      id: nextId('f'),
      dimension: 'definition_of_done',
      status: 'missing',
      title: 'Missing: Definition of done & launch sign-off',
      summary: 'No acceptance criteria, revision limit, QA sign-off process, or post-launch support expectation is settled.',
      quote: null,
      span: null,
      vagueTerms: [],
      clarificationNeeded: 'What QA checks, browser/device targets, and sign-off steps mark the project ready for launch?',
      source: 'quoted',
      briefFieldKey: 'definitionOfDone',
    });
  }

  // 11. Build Draft Brief Fields (Zero-Assumption Rule: unresolved fields MUST say "To be confirmed")
  const briefFields = buildBriefFields({
    confirmedProjectTypes,
    confirmedPurpose,
    confirmedPageCount,
    confirmedPages,
    pageQuote,
    excludedFeatureLabels,
    confirmedFeatureLabels,
    confirmedDeadlines,
    confirmedBudgets,
    confirmedOwnershipNotes,
    confirmedAssetDates,
    hasContentOwner,
    confirmedTech,
    confirmedDoDNotes,
    findings,
  });

  // 12. Build Deliverables Checklist (only confirmed items checked/scoped; gaps explicitly marked "To be confirmed")
  const checklist = buildChecklist({
    confirmedProjectTypes,
    confirmedPages,
    confirmedPageCount,
    pageQuote,
    confirmedFeatureLabels,
    hasContentOwner,
    confirmedAssetDates,
    confirmedTech,
    hasAcceptanceCriteria,
  });

  // 13. Build Short, Prioritised Client Questions
  const questions = buildClientQuestions(findings);

  // 14. Build Annotated Segments & Clarity Score
  const annotatedSegments = buildAnnotatedSegments(originalRequest, findings, vagueHits);
  const { clarityScore, readinessLabel, pillars } = computeClarityScore(findings);

  const projectTitle =
    confirmedProjectTypes.length > 0
      ? `${confirmedProjectTypes[0]}${confirmedPurpose ? ` (${confirmedPurpose.replace(/^for\s+/i, '')})` : ''} — Draft Brief`
      : 'Project Scope Review — Draft Brief';

  return {
    originalRequest,
    analyzedAt,
    projectTitle,
    findings,
    vagueHits,
    annotatedSegments,
    briefFields,
    checklist,
    questions,
    clarityScore,
    readinessLabel,
    pillars,
    counts: {
      confirmed: findings.filter((f) => f.status === 'confirmed' && !f.dismissed).length,
      unclear: findings.filter((f) => f.status === 'unclear' && !f.dismissed).length,
      missing: findings.filter((f) => f.status === 'missing' && !f.dismissed).length,
      vagueTerms: vagueHits.length,
    },
  };
}

function emptyAnalysis(originalRequest: string, analyzedAt: string): BriefAnalysis {
  return {
    originalRequest,
    analyzedAt,
    projectTitle: 'Untitled Project Brief',
    findings: [],
    vagueHits: [],
    annotatedSegments: [],
    briefFields: [],
    checklist: [],
    questions: [],
    clarityScore: 0,
    readinessLabel: 'High Discovery Risk',
    pillars: [],
    counts: { confirmed: 0, unclear: 0, missing: 0, vagueTerms: 0 },
  };
}

interface BriefBuilderInput {
  confirmedProjectTypes: string[];
  confirmedPurpose: string | null;
  confirmedPageCount: number | null;
  confirmedPages: string[];
  pageQuote: string | null;
  excludedFeatureLabels: string[];
  confirmedFeatureLabels: Array<{ label: string; quote: string }>;
  confirmedDeadlines: string[];
  confirmedBudgets: string[];
  confirmedOwnershipNotes: string[];
  confirmedAssetDates: string[];
  hasContentOwner: boolean;
  confirmedTech: string[];
  confirmedDoDNotes: string[];
  findings: ReviewFinding[];
}

function buildBriefFields(input: BriefBuilderInput): BriefField[] {
  const unclearNotesFor = (key: BriefFieldKey) =>
    input.findings
      .filter((f) => f.briefFieldKey === key && f.status === 'unclear' && !f.dismissed && f.quote)
      .map((f) => `"${f.quote}"`);

  const fields: BriefField[] = [];

  // Project Type
  fields.push({
    key: 'projectType',
    label: 'Deliverable Format',
    value:
      input.confirmedProjectTypes.length > 0
        ? input.confirmedProjectTypes.join('; ')
        : TBC,
    status: input.confirmedProjectTypes.length > 0 ? 'confirmed' : 'tbc',
    citations: input.confirmedProjectTypes.length > 0 ? [input.confirmedProjectTypes[0]] : [],
    isUserEdited: false,
  });

  // Goal & Audience
  fields.push({
    key: 'goalAndAudience',
    label: 'Target Audience & Business Goal',
    value: input.confirmedPurpose
      ? `${input.confirmedPurpose} (primary conversion goal: ${TBC})`
      : TBC,
    status: input.confirmedPurpose ? 'partial' : 'tbc',
    citations: input.confirmedPurpose ? [input.confirmedPurpose] : [],
    isUserEdited: false,
  });

  // Pages & Scope Size
  let pagesValue = TBC;
  let pagesStatus: BriefField['status'] = 'tbc';
  const pagesCitations: string[] = [];
  if (input.confirmedPages.length > 0) {
    pagesValue = `${input.confirmedPageCount ?? input.confirmedPages.length} pages: ${input.confirmedPages.join(', ')}`;
    pagesStatus = 'confirmed';
    if (input.pageQuote) pagesCitations.push(input.pageQuote);
  } else if (input.confirmedPageCount !== null) {
    pagesValue = `${input.confirmedPageCount} page(s) (exact page titles: ${TBC})`;
    pagesStatus = 'partial';
    if (input.pageQuote) pagesCitations.push(input.pageQuote);
  }
  if (input.excludedFeatureLabels.length > 0) {
    pagesValue =
      pagesValue === TBC
        ? `${TBC} (explicitly excluded: ${input.excludedFeatureLabels.join(', ')})`
        : `${pagesValue}. Excluded: ${input.excludedFeatureLabels.join(', ')}`;
  }
  fields.push({
    key: 'pagesAndScope',
    label: 'Pages & Sitemap Scope',
    value: pagesValue,
    status: pagesStatus,
    citations: pagesCitations,
    isUserEdited: false,
  });

  // Features
  const unclearFeatures = unclearNotesFor('features');
  let featValue = TBC;
  let featStatus: BriefField['status'] = 'tbc';
  if (input.confirmedFeatureLabels.length > 0) {
    featValue = input.confirmedFeatureLabels.map((f) => f.label).join(', ');
    if (unclearFeatures.length > 0) {
      featValue += ` — ${TBC}: clarify ${unclearFeatures.join(', ')}`;
      featStatus = 'partial';
    } else {
      featStatus = 'confirmed';
    }
  } else if (unclearFeatures.length > 0) {
    featValue = `${TBC} (unclarified references: ${unclearFeatures.join(', ')})`;
  }
  fields.push({
    key: 'features',
    label: 'Confirmed Features & Integrations',
    value: featValue,
    status: featStatus,
    citations: input.confirmedFeatureLabels.map((f) => f.quote),
    isUserEdited: false,
  });

  // Timeline
  const unclearTime = unclearNotesFor('timeline');
  fields.push({
    key: 'timeline',
    label: 'Target Timeline & Launch Date',
    value:
      input.confirmedDeadlines.length > 0
        ? input.confirmedDeadlines.join('; ')
        : unclearTime.length > 0
          ? `${TBC} (client wrote ${unclearTime.join(', ')})`
          : TBC,
    status: input.confirmedDeadlines.length > 0 ? 'confirmed' : 'tbc',
    citations: input.confirmedDeadlines,
    isUserEdited: false,
  });

  // Budget
  const unclearBudget = unclearNotesFor('budget');
  fields.push({
    key: 'budget',
    label: 'Budget & Commercial Terms',
    value:
      input.confirmedBudgets.length > 0
        ? input.confirmedBudgets.join('; ')
        : unclearBudget.length > 0
          ? `${TBC} (client wrote ${unclearBudget.join(', ')})`
          : TBC,
    status: input.confirmedBudgets.length > 0 ? 'confirmed' : 'tbc',
    citations: input.confirmedBudgets,
    isUserEdited: false,
  });

  // Content & Ownership
  let ownershipValue = TBC;
  let ownershipStatus: BriefField['status'] = 'tbc';
  if (input.confirmedOwnershipNotes.length > 0) {
    ownershipValue = input.confirmedOwnershipNotes.join('; ');
    if (!input.hasContentOwner) {
      ownershipValue += ` — Content/copy ownership: ${TBC}`;
      ownershipStatus = 'partial';
    } else {
      ownershipStatus = 'confirmed';
    }
  }
  fields.push({
    key: 'contentOwnership',
    label: 'Content, Assets & Responsibilities',
    value: ownershipValue,
    status: ownershipStatus,
    citations: [...input.confirmedOwnershipNotes, ...input.confirmedAssetDates],
    isUserEdited: false,
  });

  // Technical & Design Constraints
  const unclearDesign = unclearNotesFor('technicalConstraints');
  let techValue = TBC;
  let techStatus: BriefField['status'] = 'tbc';
  if (input.confirmedTech.length > 0) {
    techValue = `Named tools/stack: ${input.confirmedTech.join(', ')}`;
    techStatus = unclearDesign.length > 0 ? 'partial' : 'confirmed';
    if (unclearDesign.length > 0) {
      techValue += ` (visual/design direction ${unclearDesign.join(', ')}: ${TBC})`;
    }
  } else if (unclearDesign.length > 0) {
    techValue = `${TBC} (unclarified aesthetic terms: ${unclearDesign.join(', ')})`;
  }
  fields.push({
    key: 'technicalConstraints',
    label: 'Platform, Tech Stack & Visual Direction',
    value: techValue,
    status: techStatus,
    citations: input.confirmedTech,
    isUserEdited: false,
  });

  // Definition of Done
  const unclearDoD = unclearNotesFor('definitionOfDone');
  fields.push({
    key: 'definitionOfDone',
    label: 'Definition of Done & QA Sign-Off',
    value:
      input.confirmedDoDNotes.length > 0
        ? input.confirmedDoDNotes.join('; ')
        : unclearDoD.length > 0
          ? `${TBC} (unmeasured wording: ${unclearDoD.join(', ')})`
          : TBC,
    status: input.confirmedDoDNotes.length > 0 ? 'confirmed' : 'tbc',
    citations: input.confirmedDoDNotes,
    isUserEdited: false,
  });

  return fields;
}

function buildChecklist(input: {
  confirmedProjectTypes: string[];
  confirmedPages: string[];
  confirmedPageCount: number | null;
  pageQuote: string | null;
  confirmedFeatureLabels: Array<{ label: string; quote: string }>;
  hasContentOwner: boolean;
  confirmedAssetDates: string[];
  confirmedTech: string[];
  hasAcceptanceCriteria: boolean;
}): ChecklistItem[] {
  const items: ChecklistItem[] = [];
  let idx = 1;

  if (input.confirmedPages.length > 0) {
    for (const page of input.confirmedPages) {
      items.push({
        id: makeChecklistId('page', idx++),
        label: `${page} page`,
        category: 'deliverable',
        status: 'confirmed',
        checked: false,
        citation: input.pageQuote,
        note: 'Explicitly listed page in client request.',
      });
    }
  } else if (input.confirmedPageCount !== null) {
    items.push({
      id: makeChecklistId('page', idx++),
      label: `${input.confirmedPageCount}-page layout — exact page list (${TBC})`,
      category: 'deliverable',
      status: 'tbc',
      checked: false,
      citation: input.pageQuote,
      note: 'Confirm exact page titles before starting wireframes.',
    });
  } else {
    items.push({
      id: makeChecklistId('page', idx++),
      label: `Final sitemap & page list — ${TBC}`,
      category: 'deliverable',
      status: 'tbc',
      checked: false,
      citation: null,
      note: 'Request did not settle how many pages or screens are required.',
    });
  }

  if (input.confirmedFeatureLabels.length > 0) {
    for (const feat of input.confirmedFeatureLabels) {
      items.push({
        id: makeChecklistId('feat', idx++),
        label: feat.label,
        category: 'feature',
        status: 'confirmed',
        checked: false,
        citation: feat.quote,
        note: 'Confirmed from original request wording.',
      });
    }
  } else {
    items.push({
      id: makeChecklistId('feat', idx++),
      label: `Core features & user flows — ${TBC}`,
      category: 'feature',
      status: 'tbc',
      checked: false,
      citation: null,
      note: 'No concrete functionality stated yet.',
    });
  }

  if (input.confirmedTech.length > 0) {
    items.push({
      id: makeChecklistId('tech', idx++),
      label: `Environment & stack setup (${input.confirmedTech.join(', ')})`,
      category: 'deliverable',
      status: 'confirmed',
      checked: false,
      citation: input.confirmedTech.join(', '),
      note: 'Tools/platforms explicitly specified in request.',
    });
  } else {
    items.push({
      id: makeChecklistId('tech', idx++),
      label: `Platform, hosting & domain setup — ${TBC}`,
      category: 'deliverable',
      status: 'tbc',
      checked: false,
      citation: null,
      note: 'Confirm hosting environment and domain DNS access.',
    });
  }

  items.push({
    id: makeChecklistId('content', idx++),
    label: input.hasContentOwner
      ? `Client content & media handoff${input.confirmedAssetDates.length ? ` (by ${input.confirmedAssetDates[0]})` : ''}`
      : `Copy, photos & brand assets owner — ${TBC}`,
    category: 'content',
    status: input.hasContentOwner ? 'confirmed' : 'tbc',
    checked: false,
    citation: input.confirmedAssetDates[0] ?? null,
    note: input.hasContentOwner
      ? 'Ownership stated in request.'
      : 'Do not assume client will deliver copy on time without confirmation.',
  });

  items.push({
    id: makeChecklistId('handoff', idx++),
    label: input.hasAcceptanceCriteria
      ? 'Staging QA & acceptance sign-off'
      : `Launch QA, acceptance criteria & sign-off — ${TBC}`,
    category: 'handoff',
    status: input.hasAcceptanceCriteria ? 'confirmed' : 'tbc',
    checked: false,
    citation: null,
    note: input.hasAcceptanceCriteria
      ? 'Sign-off criteria stated in request.'
      : 'Define how client will review and approve launch.',
  });

  return items;
}

function priorityForFinding(f: ReviewFinding): { priority: 'P1' | 'P2' | 'P3'; label: ClientQuestion['priorityLabel'] } {
  if (
    f.dimension === 'timeline' ||
    f.dimension === 'deliverables' ||
    (f.dimension === 'features' && f.status === 'missing') ||
    f.briefFieldKey === 'budget' ||
    f.title.includes('Deferring') ||
    f.title.includes('Open-ended')
  ) {
    return { priority: 'P1', label: 'Blocker' };
  }
  if (
    f.dimension === 'ownership' ||
    f.briefFieldKey === 'technicalConstraints' ||
    f.briefFieldKey === 'goalAndAudience' ||
    f.status === 'unclear'
  ) {
    return { priority: 'P2', label: 'Important' };
  }
  return { priority: 'P3', label: 'Nice to clarify' };
}

function buildClientQuestions(findings: ReviewFinding[]): ClientQuestion[] {
  const candidates = findings.filter(
    (f) => (f.status === 'unclear' || f.status === 'missing') && !f.dismissed && f.clarificationNeeded,
  );

  // Deduplicate similar questions & collapse multiple P1 timeline urgency triggers into one clear launch-date question
  const seenQuestions = new Set<string>();
  const questions: ClientQuestion[] = [];
  let qIdx = 1;

  for (const f of candidates) {
    const qText = f.clarificationNeeded!.trim();
    const norm = qText.toLowerCase();
    if (seenQuestions.has(norm)) continue;

    const { priority, label } = priorityForFinding(f);

    if (f.dimension === 'timeline' && priority === 'P1') {
      const existingTimeline = questions.find((q) => q.dimension === 'timeline' && q.priority === 'P1');
      if (existingTimeline) {
        if (f.quote && existingTimeline.triggeredByQuote && !existingTimeline.reason.includes(f.quote)) {
          existingTimeline.reason += ` & "${f.quote}"`;
        }
        continue;
      }
    }

    seenQuestions.add(norm);
    questions.push({
      id: `q-${qIdx++}`,
      priority,
      priorityLabel: label,
      question: qText,
      reason: f.quote ? `Triggered by "${f.quote}" (${f.title})` : f.title,
      triggeredByQuote: f.quote,
      dimension: f.dimension,
      included: true,
    });
  }

  const order = { P1: 0, P2: 1, P3: 2 };
  questions.sort((a, b) => order[a.priority] - order[b.priority]);

  // Keep the default outgoing client message concise (top 6 highest-priority questions checked by default)
  questions.forEach((q, i) => {
    q.included = i < 6;
  });

  return questions;
}

export function computeClarityScore(findings: ReviewFinding[]): {
  clarityScore: number;
  readinessLabel: BriefAnalysis['readinessLabel'];
  pillars: PillarScore[];
} {
  const active = findings.filter((f) => !f.dismissed);

  const evalPillar = (
    key: string,
    label: string,
    matcher: (f: ReviewFinding) => boolean,
  ): PillarScore => {
    const matching = active.filter(matcher);
    const hasConfirmed = matching.some((f) => f.status === 'confirmed' && !f.title.startsWith('Explicit exclusion'));
    const hasUnclear = matching.some((f) => f.status === 'unclear');
    const hasMissing = matching.some((f) => f.status === 'missing');

    if (hasConfirmed && !hasUnclear && !hasMissing) {
      return { key, label, status: 'confirmed', points: 1 };
    }
    if (hasConfirmed || hasUnclear) {
      return { key, label, status: 'unclear', points: hasConfirmed ? 0.55 : 0.3 };
    }
    return { key, label, status: 'missing', points: 0 };
  };

  const pillars: PillarScore[] = [
    evalPillar('deliverables', 'Scope & Pages', (f) => f.briefFieldKey === 'projectType' || f.briefFieldKey === 'pagesAndScope'),
    evalPillar('features', 'Core Features', (f) => f.dimension === 'features'),
    evalPillar('timeline', 'Timeline & Dates', (f) => f.dimension === 'timeline'),
    evalPillar('ownership', 'Content & Ownership', (f) => f.dimension === 'ownership'),
    evalPillar('budget', 'Budget Range', (f) => f.briefFieldKey === 'budget'),
    evalPillar('tech', 'Platform & Visual Direction', (f) => f.briefFieldKey === 'technicalConstraints'),
    evalPillar('dod', 'Audience & Definition of Done', (f) => f.dimension === 'definition_of_done'),
  ];

  const totalPoints = pillars.reduce((sum, p) => sum + p.points, 0);
  const clarityScore = Math.round((totalPoints / pillars.length) * 100);
  const readinessLabel: BriefAnalysis['readinessLabel'] =
    clarityScore >= 75 ? 'Ready to Scope' : clarityScore >= 40 ? 'Needs Clarification' : 'High Discovery Risk';

  return { clarityScore, readinessLabel, pillars };
}

/**
 * Resolves an unclear or missing finding with a user-supplied client answer,
 * promoting its status to Confirmed (manual_clarification) and updating matching brief fields.
 */
export function resolveFindingInAnalysis(
  analysis: BriefAnalysis,
  findingId: string,
  clarifiedAnswer: string,
): BriefAnalysis {
  const answer = clarifiedAnswer.trim();
  if (!answer) return analysis;

  const target = analysis.findings.find((f) => f.id === findingId);
  if (!target) return analysis;

  const updatedFindings: ReviewFinding[] = analysis.findings.map((f) =>
    f.id === findingId
      ? {
          ...f,
          status: 'confirmed',
          source: 'manual_clarification',
          resolvedAnswer: answer,
          summary: `Clarified manually: ${answer}`,
          clarificationNeeded: null,
        }
      : f,
  );

  const updatedFields = analysis.briefFields.map((field) => {
    if (field.key !== target.briefFieldKey) return field;
    const nextValue =
      field.value === TBC || field.value.startsWith(TBC)
        ? answer
        : `${field.value}; ${answer}`;
    return {
      ...field,
      value: nextValue,
      status: 'confirmed' as const,
      isUserEdited: true,
    };
  });

  // Also promote matching TBC checklist items if applicable
  const updatedChecklist = analysis.checklist.map((item) => {
    if (item.status !== 'tbc') return item;
    if (
      (target.briefFieldKey === 'pagesAndScope' && item.category === 'deliverable' && item.label.includes('sitemap')) ||
      (target.briefFieldKey === 'features' && item.category === 'feature') ||
      (target.briefFieldKey === 'contentOwnership' && item.category === 'content') ||
      (target.briefFieldKey === 'technicalConstraints' && item.category === 'deliverable' && item.label.includes('Platform')) ||
      (target.briefFieldKey === 'definitionOfDone' && item.category === 'handoff')
    ) {
      return {
        ...item,
        label: answer,
        status: 'confirmed' as const,
        note: 'Resolved via client clarification.',
      };
    }
    return item;
  });

  // Uncheck the matching question so it's no longer queued to ask again
  const updatedQuestions = analysis.questions.map((q) =>
    target.quote && q.triggeredByQuote === target.quote
      ? { ...q, included: false }
      : q.dimension === target.dimension && target.clarificationNeeded && q.question === target.clarificationNeeded
        ? { ...q, included: false }
        : q,
  );

  const { clarityScore, readinessLabel, pillars } = computeClarityScore(updatedFindings);

  return {
    ...analysis,
    findings: updatedFindings,
    briefFields: updatedFields,
    checklist: updatedChecklist,
    questions: updatedQuestions,
    annotatedSegments: buildAnnotatedSegments(analysis.originalRequest, updatedFindings, analysis.vagueHits),
    clarityScore,
    readinessLabel,
    pillars,
    counts: {
      confirmed: updatedFindings.filter((f) => f.status === 'confirmed' && !f.dismissed).length,
      unclear: updatedFindings.filter((f) => f.status === 'unclear' && !f.dismissed).length,
      missing: updatedFindings.filter((f) => f.status === 'missing' && !f.dismissed).length,
      vagueTerms: updatedFindings.filter((f) => f.status === 'unclear' && !f.dismissed && f.vagueTerms.length > 0).length,
    },
  };
}

export function dismissFindingInAnalysis(analysis: BriefAnalysis, findingId: string, dismissed = true): BriefAnalysis {
  const updatedFindings = analysis.findings.map((f) =>
    f.id === findingId ? { ...f, dismissed } : f,
  );
  const { clarityScore, readinessLabel, pillars } = computeClarityScore(updatedFindings);

  return {
    ...analysis,
    findings: updatedFindings,
    annotatedSegments: buildAnnotatedSegments(analysis.originalRequest, updatedFindings, analysis.vagueHits),
    clarityScore,
    readinessLabel,
    pillars,
    counts: {
      confirmed: updatedFindings.filter((f) => f.status === 'confirmed' && !f.dismissed).length,
      unclear: updatedFindings.filter((f) => f.status === 'unclear' && !f.dismissed).length,
      missing: updatedFindings.filter((f) => f.status === 'missing' && !f.dismissed).length,
      vagueTerms: updatedFindings.filter((f) => f.status === 'unclear' && !f.dismissed && f.vagueTerms.length > 0).length,
    },
  };
}
