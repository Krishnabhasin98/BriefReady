import type { BriefAnalysis, ChecklistItem, ClientQuestion } from './types';

export type QuestionFormat = 'email' | 'chat' | 'bullets';

export function buildClientQuestionsMessage(
  questions: ClientQuestion[],
  format: QuestionFormat,
  projectTitle?: string,
): string {
  const selected = questions.filter((q) => q.included);
  if (selected.length === 0) {
    return 'No questions selected. Check one or more questions above to generate a message.';
  }

  const numberedList = selected
    .map((q, i) => `${i + 1}. [${q.priority}] ${q.question}`)
    .join('\n');

  if (format === 'bullets') {
    return selected.map((q, i) => `${i + 1}. ${q.question}`).join('\n');
  }

  if (format === 'chat') {
    return [
      `Thanks for sharing your request! Before I put together an accurate scope and timeline, could you clarify these ${selected.length} quick points?`,
      '',
      selected.map((q, i) => `${i + 1}. ${q.question}`).join('\n'),
      '',
      'Once these are confirmed, I can finalize the deliverables checklist and timeline.',
    ].join('\n');
  }

  const subjectHint = projectTitle ? ` (${projectTitle.replace(/\s*—\s*Draft Brief$/, '')})` : '';
  return [
    `Hi there,`,
    '',
    `Thanks for sending over your project request${subjectHint}. To make sure we align on scope, timeline, and expectations without guessing any details, could you confirm the following ${selected.length} items?`,
    '',
    numberedList,
    '',
    `As soon as we confirm these details, I'll update the project brief and share the finalized plan.`,
    '',
    `Best regards,`,
  ].join('\n');
}

export function buildChecklistText(checklist: ChecklistItem[]): string {
  if (checklist.length === 0) return 'No deliverables in checklist.';
  return checklist
    .map((item) => {
      const box = item.checked ? '[x]' : '[ ]';
      const tag = item.status === 'confirmed' ? 'Confirmed' : 'To be confirmed';
      const quotePart = item.citation ? ` (Source: "${item.citation}")` : '';
      return `- ${box} ${item.label} [${tag}]${quotePart}`;
    })
    .join('\n');
}

export function buildFullBriefMarkdown(analysis: BriefAnalysis): string {
  const activeFindings = analysis.findings.filter((f) => !f.dismissed);
  const confirmed = activeFindings.filter((f) => f.status === 'confirmed');
  const unclear = activeFindings.filter((f) => f.status === 'unclear');
  const missing = activeFindings.filter((f) => f.status === 'missing');
  const selectedQuestions = analysis.questions.filter((q) => q.included);

  const lines: string[] = [
    `# ${analysis.projectTitle}`,
    '',
    `**Scope Clarity:** ${analysis.clarityScore}% (${analysis.readinessLabel}) | **Confirmed:** ${confirmed.length} | **Unclear:** ${unclear.length} | **Missing:** ${missing.length}`,
    '',
    '## Original Client Request (Verbatim Quote)',
    '',
    ...analysis.originalRequest.split('\n').map((line) => `> ${line}`),
    '',
    '## Draft Project Brief (Zero-Assumption)',
    '',
    ...analysis.briefFields.map(
      (f) => `- **${f.label}:** ${f.value}${f.citations.length > 0 ? ` _(Cited: "${f.citations[0]}")_` : ''}`,
    ),
    '',
    '## Deliverables Checklist',
    '',
    buildChecklistText(analysis.checklist),
    '',
    '## Scope Audit Breakdown',
    '',
    '### Confirmed Requirements',
    ...(confirmed.length > 0
      ? confirmed.map(
          (f) =>
            `- **${f.title}:** ${f.summary}${
              f.resolvedAnswer
                ? ` _(Clarified: "${f.resolvedAnswer}")_`
                : f.quote
                  ? ` _(Quote: "${f.quote}")_`
                  : ''
            }`,
        )
      : ['- None confirmed yet.']),
    '',
    '### Unclear Wording Flagged',
    ...(unclear.length > 0
      ? unclear.map((f) => `- **${f.title}:** ${f.summary}${f.quote ? ` _(Quote: "${f.quote}")_` : ''}`)
      : ['- No vague wording flagged.']),
    '',
    '### Missing Decisions (To Be Confirmed)',
    ...(missing.length > 0
      ? missing.map((f) => `- **${f.title}:** ${f.summary}`)
      : ['- No major gaps detected.']),
    '',
    '## Prioritised Questions for the Client',
    '',
    ...(selectedQuestions.length > 0
      ? selectedQuestions.map((q, i) => `${i + 1}. **[${q.priority} — ${q.priorityLabel}]** ${q.question}`)
      : ['- No pending questions selected.']),
    '',
  ];

  return lines.join('\n');
}

export function buildFullBriefPlainText(analysis: BriefAnalysis): string {
  return buildFullBriefMarkdown(analysis)
    .replace(/^#{1,6}\s+/gm, '')
    .replace(/\*\*(.*?)\*\*/g, '$1')
    .replace(/_(.*?)_/g, '$1');
}
