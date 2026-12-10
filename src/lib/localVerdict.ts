/**
 * The Final Verdict when the Python server is offline.
 *
 * Ported from the team's frontend (src/engine/apiClient.ts,
 * attachLocalVerdictAndTraces in the team share). Two changes:
 * - it returns only the verdict. The team version also returned "engine
 *   traces" claiming the PyTorch verifier ran, which is not true in the
 *   browser, so those are dropped and the UI says the server was offline.
 * - suggestion clusters are tagged as coming from the browser rule engine.
 *
 * Everything here is a market-standard suggestion based on keywords, shown
 * as "To be confirmed", never as something the client agreed to.
 */
import type { BriefAnalysis, FinalVerdictReport, PrecautionaryLine } from "../engine/types";

export function buildLocalVerdict(local: BriefAnalysis, userSpecifications = ""): FinalVerdictReport {
  const reqLow = local.originalRequest.toLowerCase();
  const isEdtech = /learning|student|course|climate/.test(reqLow);
  const isBakery = /bakery|menu|food|restaurant/.test(reqLow);
  const isSaas = /saas|b2b|hubspot|pricing/.test(reqLow);
  const isMarket = /airbnb|marketplace|photographer|booking/.test(reqLow);

  const matchedCategory = isEdtech
    ? 'EdTech / Learning Platform'
    : isBakery
      ? 'Local Business / Bakery & Food'
      : isSaas
        ? 'B2B SaaS Marketing Website'
        : isMarket
          ? 'Two-Sided Marketplace / Booking App'
          : 'General Website / Digital Product';

  const uiThemes = isEdtech
    ? ['Engaging modern learning hub', 'Gamified progress cards', 'Accessible reading contrast']
    : isBakery
      ? ['Warm editorial', 'Photo-rich menu grid', 'Mobile-first local storefront']
      : ['Clean responsive layout', 'Clear conversion CTA', 'Accessible typography'];

  const stacks = isEdtech
    ? ['React + TypeScript', 'Python FastAPI + PostgreSQL', 'Next.js + Supabase']
    : ['React + TypeScript', 'Webflow / Next.js', 'Python FastAPI'];

  const suggestedPages = isEdtech
    ? ['Landing Page (To be confirmed)', 'Topic Modules / Courses (To be confirmed)', 'Interactive Quizzes (To be confirmed)', 'Student Dashboard (To be confirmed)']
    : isBakery
      ? ['Home (To be confirmed)', 'Menu (To be confirmed)', 'Locations & Hours (To be confirmed)', 'Contact (To be confirmed)']
      : ['Home (To be confirmed)', 'Core Offerings (To be confirmed)', 'Contact (To be confirmed)'];

  const confirmedPoints = local.findings
    .filter((f) => f.status === 'confirmed' && !f.dismissed && !f.title.startsWith('Explicit exclusion'))
    .map((f) => f.title.replace(/^Project format:\s*|^Feature:\s*|^Business context \/ audience:\s*/i, ''));

  const unavailableInfo = [
    ...local.findings
      .filter((f) => f.status === 'unclear' && !f.dismissed)
      .map((f) => `Unclear ("${f.quote ?? ''}"): ${f.summary}`),
    ...local.findings
      .filter((f) => f.status === 'missing' && !f.dismissed)
      .map((f) => `Missing: ${f.title.replace(/^Missing:\s*/i, '')} — ${f.summary}`),
  ];

  const precautions: PrecautionaryLine[] = [];
  if (reqLow.includes('student') && !/\b(k-?12|high school|middle school|college|university|grade \d)\b/.test(reqLow)) {
    precautions.push({
      id: 'prec-students',
      severity: 'high',
      missingTopic: 'Specific Student Audience / Grade Level',
      clientGapStatement: 'The client wrote "students" without specifying age group, grade level (K-12 vs. university), or teacher/parent roles.',
      marketSuggestion: 'Market standard: modular age-adaptive reading levels, progress tracking, and clear contrast.',
      developerAction: 'CAUTION: Do NOT assume student age or build complex LMS roles blindly—ask the client first or get explicit sign-off on market defaults.',
    });
  }
  if (/ai[- ]automated|ai[- ]powered/.test(reqLow)) {
    precautions.push({
      id: 'prec-ai',
      severity: 'high',
      missingTopic: 'Exact AI Automation Scope & API Ownership',
      clientGapStatement: 'Client requested an AI-automated platform without defining exact AI tasks (tutor Q&A, quiz generation, grading) or ongoing API billing.',
      marketSuggestion: 'Market standard: scoped Q&A study assistant grounded in verified lesson content.',
      developerAction: 'CAUTION: Confirm exact v1 AI behaviors and API cost ownership with the client before locking a quote.',
    });
  }
  if (!local.briefFields.some((f) => f.key === 'timeline' && f.status === 'confirmed')) {
    precautions.push({
      id: 'prec-timeline',
      severity: 'high',
      missingTopic: 'Unconfirmed Target Launch Date',
      clientGapStatement: 'Client did not provide a calendar launch date (or used relative urgency like "quickly" / "ASAP").',
      marketSuggestion: 'Standard 4-phase discovery-to-launch cadence shown in Roadmap as a baseline estimate only.',
      developerAction: 'CAUTION: Confirm target launch date and client review buffer before promising delivery timelines.',
    });
  }
  if (local.vagueHits.some((v) => v.category === 'aesthetic')) {
    const terms = local.vagueHits.filter((v) => v.category === 'aesthetic').map((v) => `"${v.term}"`).join(', ');
    precautions.push({
      id: 'prec-style',
      severity: 'medium',
      missingTopic: `Subjective Visual Direction (${terms})`,
      clientGapStatement: `Client used ${terms} without brand guidelines, color system, or reference URLs.`,
      marketSuggestion: `Market direction: ${uiThemes.slice(0, 2).join(', ')}.`,
      developerAction: 'CAUTION: Confirm 2–3 visual reference links with the client before committing to final UI design.',
    });
  }

  return {
    clientDemandSummary:
      (confirmedPoints.length > 0
        ? `Client explicitly requested: ${confirmedPoints.join('; ')}.`
        : 'Client provided a high-level request with limited confirmed specifics.') +
      (userSpecifications.trim() ? ` Builder specification added: "${userSpecifications.trim()}".` : ''),
    userSpecificationsUsed: userSpecifications.trim() || null,
    unavailableInfo,
    clusteredSuggestions: [
      {
        cluster: 'UI & Experience Direction (Market Standard)',
        sourceTag: 'Browser rule engine (keyword match)',
        items: uiThemes,
        note: 'Visual starting points only—confirm brand direction with client.',
      },
      {
        cluster: 'Recommended Architecture & Stack',
        sourceTag: 'Browser rule engine (keyword match)',
        items: stacks,
        note: 'Suggested stack based on project type—confirm hosting preference with client.',
      },
      {
        cluster: `Commonly Expected Pages (${matchedCategory})`,
        sourceTag: 'Browser rule engine (keyword match)',
        items: suggestedPages,
        note: 'Not stated by client — present as questions before adding to scope.',
      },
    ],
    roadmap: [
      {
        phase: 'Phase 1',
        title: 'Discovery, Clarification & Scope Lock',
        timeframe: 'Days 1–3',
        deliverables: [
          'Send prioritised counter-questions to confirm audience, pages, copy owner & deadline',
          'Convert "To be confirmed" checklist items into signed scope',
          'Gather logo, content, or domain DNS access',
        ],
        gate: 'Client confirms unresolved scope in writing',
      },
      {
        phase: 'Phase 2',
        title: 'Information Architecture & Visual Prototype',
        timeframe: 'Week 1',
        deliverables: [
          `Wireframe layout (${uiThemes[0]})`,
          `Set up ${stacks[0]} staging environment`,
          'Client layout review before core build',
        ],
        gate: 'Visual & sitemap approval',
      },
      {
        phase: 'Phase 3',
        title: 'Core Features & Integration Build',
        timeframe: 'Weeks 2–3',
        deliverables: [
          'Implement confirmed features & responsive pages',
          'Integrate client-supplied content & assets',
          'Internal QA across desktop and mobile',
        ],
        gate: 'Feature-complete staging build',
      },
      {
        phase: 'Phase 4',
        title: 'Verification, Accessibility & Launch',
        timeframe: 'Week 4 / Launch',
        deliverables: [
          'Run accessibility & form/workflow checks',
          'Client UAT walkthrough on staging',
          'DNS cutover & launch handoff',
        ],
        gate: 'Final client sign-off & go-live',
      },
    ],
    precautionaryLines: precautions,
    referenceUrls: [],
  };
}
