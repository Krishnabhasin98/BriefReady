import { describe, expect, it } from 'vitest';
import {
  analyzeProjectRequest,
  dismissFindingInAnalysis,
  resolveFindingInAnalysis,
} from './analyzeRequest';
import { buildClientQuestionsMessage, buildFullBriefMarkdown } from './exporter';
import { SAMPLE_REQUESTS } from './samples';

describe('analyzeProjectRequest — zero-assumption extraction engine', () => {
  it('handles the canonical vague prompt "Build a modern website quickly" without inventing facts', () => {
    const input = 'Build a modern website quickly';
    const result = analyzeProjectRequest(input);

    expect(result.originalRequest).toBe(input);
    expect(result.annotatedSegments.map((s) => s.text).join('')).toBe(input);

    // Flags "modern" and "quickly" as unclear with exact quotes
    const unclearQuotes = result.findings
      .filter((f) => f.status === 'unclear')
      .map((f) => f.quote?.toLowerCase());
    expect(unclearQuotes).toContain('modern');
    expect(unclearQuotes).toContain('quickly');

    // Recognizes "website" format without fabricating page count or features
    const confirmedTitles = result.findings
      .filter((f) => f.status === 'confirmed')
      .map((f) => f.title);
    expect(confirmedTitles.some((t) => t.includes('Website'))).toBe(true);

    // Marks missing core decisions
    const missingTitles = result.findings
      .filter((f) => f.status === 'missing')
      .map((f) => f.title.toLowerCase());
    expect(missingTitles.some((t) => t.includes('page count'))).toBe(true);
    expect(missingTitles.some((t) => t.includes('features'))).toBe(true);
    expect(missingTitles.some((t) => t.includes('content'))).toBe(true);
    expect(missingTitles.some((t) => t.includes('budget'))).toBe(true);
    expect(missingTitles.some((t) => t.includes('definition of done'))).toBe(true);

    // Zero-assumption brief fields mark unresolved values as "To be confirmed"
    const byKey = Object.fromEntries(result.briefFields.map((f) => [f.key, f]));
    expect(byKey.pagesAndScope.value).toContain('To be confirmed');
    expect(byKey.features.value).toContain('To be confirmed');
    expect(byKey.timeline.value).toContain('To be confirmed');
    expect(byKey.contentOwnership.value).toContain('To be confirmed');
    expect(byKey.budget.value).toContain('To be confirmed');

    // Checklist marks unsettled items as tbc
    expect(result.checklist.every((item) => item.status === 'tbc')).toBe(true);
    expect(result.clarityScore).toBeLessThan(40);
    expect(result.readinessLabel).toBe('High Discovery Risk');

    // Prioritised questions are concise and non-empty
    expect(result.questions.length).toBeGreaterThanOrEqual(4);
    expect(result.questions.filter((q) => q.included).length).toBeLessThanOrEqual(6);
  });

  it('distinguishes confirmed features from hedged features and negated exclusions', () => {
    const input =
      'Needs a menu, contact form, and maybe online ordering. No blog needed. We will not need login either.';
    const result = analyzeProjectRequest(input);

    expect(result.annotatedSegments.map((s) => s.text).join('')).toBe(input);

    const confirmed = result.findings.filter((f) => f.status === 'confirmed');
    const unclear = result.findings.filter((f) => f.status === 'unclear');

    expect(confirmed.some((f) => f.title === 'Feature: Menu display')).toBe(true);
    expect(confirmed.some((f) => f.title === 'Feature: Contact form')).toBe(true);

    // "maybe online ordering" must be Unclear, not Confirmed
    expect(confirmed.some((f) => f.title === 'Feature: Online ordering')).toBe(false);
    const orderingFinding = unclear.find((f) => f.title === 'Tentative feature: Online ordering');
    expect(orderingFinding).toBeDefined();
    expect(orderingFinding?.quote?.toLowerCase()).toContain('maybe online ordering');

    // "No blog needed" and "not need login" must be explicit exclusions, NOT deliverables
    expect(confirmed.some((f) => f.title === 'Explicit exclusion: Blog / CMS publishing')).toBe(true);
    expect(confirmed.some((f) => f.title === 'Explicit exclusion: User registration & authentication')).toBe(true);
    expect(result.checklist.some((c) => c.label.includes('Blog'))).toBe(false);
    expect(result.checklist.some((c) => c.label.includes('authentication'))).toBe(false);
  });

  it('distinguishes approximate budget ("around $4,500") from fixed budget ("$3,200")', () => {
    const approx = analyzeProjectRequest('Build a website. Budget is around $4,500.');
    const approxBudget = approx.briefFields.find((f) => f.key === 'budget');
    expect(approxBudget?.status).toBe('tbc');
    expect(approxBudget?.value).toContain('To be confirmed');
    expect(approx.findings.some((f) => f.status === 'unclear' && f.quote === 'around $4,500')).toBe(true);

    const fixed = analyzeProjectRequest('Build a website. Fixed budget: $3,200.');
    const fixedBudget = fixed.briefFields.find((f) => f.key === 'budget');
    expect(fixedBudget?.status).toBe('confirmed');
    expect(fixedBudget?.value).toContain('$3,200');
  });

  it('avoids false-positive analogy detection on "like I said"', () => {
    const normal = analyzeProjectRequest('Like I said, we want a website.');
    expect(normal.vagueHits.some((v) => v.term.toLowerCase().includes('like i'))).toBe(false);

    const analogy = analyzeProjectRequest('Looking for a mobile app like Airbnb for tutors.');
    expect(analogy.vagueHits.some((v) => v.term === 'like Airbnb')).toBe(true);
  });

  it('scores a well-scoped benchmark brief accurately without fabricating gaps', () => {
    const wellScoped = SAMPLE_REQUESTS.find((s) => s.id === 'well-scoped')!;
    const result = analyzeProjectRequest(wellScoped.text);

    expect(result.annotatedSegments.map((s) => s.text).join('')).toBe(wellScoped.text);
    expect(result.clarityScore).toBeGreaterThanOrEqual(75);
    expect(result.readinessLabel).toBe('Ready to Scope');

    // Extracts all 4 explicit named pages onto checklist
    const confirmedPages = result.checklist.filter((c) => c.status === 'confirmed' && c.label.endsWith('page'));
    expect(confirmedPages.map((p) => p.label)).toEqual([
      'Home page',
      'Services page',
      'Case Studies page',
      'Contact page',
    ]);

    // Separates client asset date (May 5) from target launch date (May 22, 2026)
    const timelineField = result.briefFields.find((f) => f.key === 'timeline');
    expect(timelineField?.status).toBe('confirmed');
    expect(timelineField?.value).toContain('May 22, 2026');
    expect(timelineField?.value).not.toContain('May 5');
  });

  it('supports manual clarification resolution & dismissal with human oversight', () => {
    const base = analyzeProjectRequest('Build a modern website quickly');
    const quicklyFinding = base.findings.find((f) => f.quote === 'quickly')!;
    expect(quicklyFinding).toBeDefined();

    const resolved = resolveFindingInAnalysis(base, quicklyFinding.id, 'Launch by November 20, 2026');
    expect(resolved.originalRequest).toBe(base.originalRequest);

    const updatedFinding = resolved.findings.find((f) => f.id === quicklyFinding.id)!;
    expect(updatedFinding.status).toBe('confirmed');
    expect(updatedFinding.source).toBe('manual_clarification');
    expect(updatedFinding.resolvedAnswer).toBe('Launch by November 20, 2026');

    const timelineField = resolved.briefFields.find((f) => f.key === 'timeline')!;
    expect(timelineField.value).toBe('Launch by November 20, 2026');
    expect(timelineField.status).toBe('confirmed');
    expect(resolved.clarityScore).toBeGreaterThan(base.clarityScore);

    const dismissed = dismissFindingInAnalysis(base, quicklyFinding.id, true);
    expect(dismissed.counts.unclear).toBe(base.counts.unclear - 1);
  });

  it('collapses duplicate P1 timeline urgency triggers into one focused launch-date question', () => {
    const bakery = SAMPLE_REQUESTS.find((s) => s.id === 'bakery-chat')!;
    const result = analyzeProjectRequest(bakery.text);
    const p1TimelineQuestions = result.questions.filter(
      (q) => q.dimension === 'timeline' && q.priority === 'P1',
    );
    expect(p1TimelineQuestions).toHaveLength(1);
    expect(result.questions.some((q) => q.dimension === 'ownership' && q.included)).toBe(true);
  });

  it('handles empty input gracefully and exports complete markdown brief', () => {
    const empty = analyzeProjectRequest('   ');
    expect(empty.findings).toEqual([]);
    expect(empty.clarityScore).toBe(0);

    const full = analyzeProjectRequest('Build a modern website quickly');
    const md = buildFullBriefMarkdown(full);
    expect(md).toContain('> Build a modern website quickly');
    expect(md).toContain('To be confirmed');
    expect(md).toContain('## Deliverables Checklist');
    expect(md).toContain('## Prioritised Questions for the Client');

    const msg = buildClientQuestionsMessage(full.questions, 'chat', full.projectTitle);
    expect(msg).toContain('1.');
  });
});
