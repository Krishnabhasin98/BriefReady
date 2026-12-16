/**
 * Client-side Recommender fallback + Interactive Cost & Estimate Calculator.
 * Keeps zero-assumption rules: unconfirmed scope adds a visible Discovery Risk Buffer
 * rather than pretending the estimate is fixed.
 */
import { countByLabel, type Workspace } from "./workspace";

export type ExecutionPathId = "lean_mvp" | "balanced_prod" | "custom_scale";
export type CurrencyCode = "INR" | "USD";
export type DesignComplexity = "starter" | "custom" | "interactive";

export interface ExecutionPathOption {
  id: ExecutionPathId;
  name: string;
  tagline: string;
  isRecommended: boolean;
  recommendedStack: string[];
  whenToChoose: string;
  whatToDoSteps: string[];
  watchOuts: string[];
  baseHoursLow: number;
  baseHoursHigh: number;
  estimatedWeeks: string;
  rateMultiplier: number;
}

export interface RecommenderActionItem {
  stage: "Now (Pre-Quote)" | "Build First (MVP)" | "Confirm Before Upsell";
  title: string;
  reason: string;
}

export interface EstimatorSeed {
  suggestedPages: number;
  designComplexity: DesignComplexity;
  riskBufferPercent: number;
  defaultHourlyUsd: number;
  defaultHourlyInr: number;
  hasAuth: boolean;
  hasPayments: boolean;
  hasAi: boolean;
  hasAdminCms: boolean;
  hasSeoAnalytics: boolean;
  detectedReasons: string[];
  mlPredictedHoursLow?: number | null;
  mlPredictedHoursHigh?: number | null;
  dependencyHours?: number;
}

export interface RecommendationPlan {
  primaryGuidance: string;
  recommendedPathId: ExecutionPathId;
  rationale: string;
  paths: ExecutionPathOption[];
  actionChecklist: RecommenderActionItem[];
  webBenchmarks: string[];
  referenceUrls: string[];
  webSourceStatus: "live_adaption" | "cached_adaption" | "curated_offline";
  estimatorSeed: EstimatorSeed;
}

export interface EstimatorInputs {
  currency: CurrencyCode;
  pathId: ExecutionPathId;
  hourlyRate: number;
  pagesCount: number;
  designComplexity: DesignComplexity;
  hasAuth: boolean;
  hasPayments: boolean;
  hasAi: boolean;
  hasAdminCms: boolean;
  hasSeoAnalytics: boolean;
  includeRiskBuffer: boolean;
  riskBufferPercent: number;
}

export interface EstimateLineItem {
  id: string;
  label: string;
  hours: number;
  cost: number;
  note: string;
}

export interface CostEstimateResult {
  lineItems: EstimateLineItem[];
  baseHours: number;
  totalHoursLow: number;
  totalHoursHigh: number;
  baseCost: number;
  riskBufferCost: number;
  totalMinCost: number;
  totalMaxCost: number;
  recommendedQuote: number;
  estimatedWeeks: string;
  milestones: { label: string; amount: number }[];
}

export function formatMoney(amount: number, currency: CurrencyCode): string {
  const rounded = Math.round(amount);
  if (currency === "INR") {
    return `₹${rounded.toLocaleString("en-IN")}`;
  }
  return `$${rounded.toLocaleString("en-US")}`;
}

export function buildOfflineRecommendationPlan(ws: Workspace): RecommendationPlan {
  const combined = `${ws.request} ${ws.insights?.userSpecifications ?? ""}`.toLowerCase();
  const counts = countByLabel(ws);
  const openGaps = counts.unclear + counts.missing;
  const clarity = ws.insights?.clarityScore ?? 25;

  const hasAi = /\b(ai|llm|chatbot|gpt|automat|ml|tutor|recommend)\b/.test(combined);
  const hasPayments = /\b(pay|stripe|razorpay|checkout|order|billing|subscription|cart|booking)\b/.test(combined);
  const hasAuth = /\b(login|auth|account|student|portal|role|dashboard|admin|teacher|member)\b/.test(combined);
  const hasAdminCms = /\b(cms|blog|admin|studio|manage|catalog|menu|inventory|upload)\b/.test(combined);
  const isDesign = ws.projectType === "design" || /\b(logo|brand identity|flyer|poster|banner|figma)\b/.test(combined);
  const tightBudget = /\b(cheap|low budget|not trying to spend|minimal|simple|student project|mvp|fast|asap)\b/.test(combined);

  let bestPath: ExecutionPathId = "balanced_prod";
  if (isDesign || (tightBudget && !hasAi && clarity < 45)) {
    bestPath = "lean_mvp";
  } else if (hasAi && hasAuth && hasPayments) {
    bestPath = "custom_scale";
  }

  const confirmedNames = ws.points.filter((p) => p.label === "confirmed").map((p) => p.text);
  const customSpec = ws.insights?.userSpecifications?.trim() ?? "";

  const paths: ExecutionPathOption[] = [
    {
      id: "lean_mvp",
      name: "Path A · Lean MVP / Fast Launch",
      tagline: "Fastest path to test demand while vague gaps remain unresolved",
      isRecommended: bestPath === "lean_mvp",
      recommendedStack: isDesign
        ? ["Figma + Vector Identity Kit", "Brand Style Guide PDF"]
        : ["Next.js Starter or Webflow", "Tailwind CSS", "Managed Forms / Checkout"],
      whenToChoose: "Choose when budget is tight, launch is ASAP, or client has not confirmed custom backend scope.",
      whatToDoSteps: [
        "Send top 3 Blocking Questions from the Questions tab before committing dates.",
        "Build a clean clickable prototype / hero layout first for rapid visual sign-off.",
        "Use hosted embeds (forms, booking calendar, payment link) instead of custom dashboards in v1.",
        "Keep unconfirmed items separated as Phase 2 paid add-ons.",
      ],
      watchOuts: ["Harder to add complex multi-role portals or custom AI agents without upgrading later."],
      baseHoursLow: isDesign ? 18 : 28,
      baseHoursHigh: isDesign ? 30 : 46,
      estimatedWeeks: "1–2 weeks",
      rateMultiplier: 0.85,
    },
    {
      id: "balanced_prod",
      name: "Path B · Balanced Production App (Standard)",
      tagline: "Maintainable frontend + structured backend built for long-term scale",
      isRecommended: bestPath === "balanced_prod",
      recommendedStack: [
        ...(customSpec ? [customSpec] : []),
        ...(isDesign ? ["Figma Design System", "Developer Handoff Kit"] : ["Next.js + TypeScript", "FastAPI or Supabase", "Tailwind CSS"]),
      ].slice(0, 3),
      whenToChoose: "Recommended for business websites, EdTech hubs, SaaS marketing + dashboards, and booking apps.",
      whatToDoSteps: [
        "Lock page count, brand reference sites, and copy/media deadline in Phase 1.",
        "Keep Confirmed items in core scope; leave tentative clauses as priced optional line items.",
        "Deliver Staging Build #1 at Week 2 for written client approval before integrations.",
        "Split billing into 30% Kickoff, 40% Staging Sign-off, and 30% Go-Live.",
      ],
      watchOuts: ["Never include unstated features in fixed quotes without an explicit discovery buffer."],
      baseHoursLow: isDesign ? 45 : 64,
      baseHoursHigh: isDesign ? 72 : 96,
      estimatedWeeks: "2–4 weeks",
      rateMultiplier: 1.0,
    },
    {
      id: "custom_scale",
      name: "Path C · Full Custom & AI-Native System",
      tagline: "Multi-role portals, custom LLM/AI orchestration, payment & admin studios",
      isRecommended: bestPath === "custom_scale",
      recommendedStack: ["Next.js App Router + TypeScript", "Python FastAPI + PostgreSQL", hasAi ? "AI Gateway + Cost Guardrails" : "Role RBAC + Stripe/Razorpay"],
      whenToChoose: "Best when client confirms multiple user roles, AI workflows, custom analytics, or marketplace billing.",
      whatToDoSteps: [
        "Start with a 3-day paid Architecture & AI Guardrail Discovery sprint.",
        "Lock database schema, API billing ownership, and user roles before UI sprint begins.",
        "Add caching & rate limits around external AI/Web APIs to protect operating margins.",
        "Require written staging UAT sign-off against defined Done criteria.",
      ],
      watchOuts: ["High scope-creep risk if client does not supply copy, curriculum, or API keys upfront."],
      baseHoursLow: 95,
      baseHoursHigh: 155,
      estimatedWeeks: "4–8 weeks",
      rateMultiplier: 1.35,
    },
  ];

  const mPages = combined.match(/\b(\d{1,2})\s*(pages?|screens?)\b/);
  const suggestedPages = mPages ? Math.max(1, Math.min(20, Number(mPages[1]))) : isDesign ? 3 : hasAuth || hasAi ? 7 : 5;
  const riskPct = Math.min(35, Math.max(10, 10 + counts.unclear * 3 + Math.floor(counts.missing / 2) * 3));

  const reasons: string[] = [];
  if (hasAi) reasons.push("AI / Automation module pre-selected from prompt signals");
  if (hasPayments) reasons.push("Payments / Booking module pre-selected (confirm gateway & tentative status)");
  if (hasAuth) reasons.push("Accounts / Portal module detected (verify roles before locking price)");
  if (hasAdminCms) reasons.push("CMS / Catalog / Menu management detected");
  if (reasons.length === 0) reasons.push("Base project scope seeded from confirmed brief; toggle modules to compare quotes");

  return {
    primaryGuidance:
      clarity < 45
        ? `Hold fixed-price quote — Clarity is ${clarity}% with ${openGaps} open gaps. Send P1 questions first or quote a bounded range with a discovery buffer.`
        : `Clarity is ${clarity}% — solid foundation. Lock confirmed v1 deliverables and price open TBC items separately.`,
    recommendedPathId: bestPath,
    rationale:
      bestPath === "lean_mvp"
        ? "Lean MVP lets you ship value fast without betting engineering hours on unclear scope."
        : bestPath === "balanced_prod"
          ? "Balanced Production delivers clean architecture and flexibility without custom-enterprise overhead."
          : "Full Custom architecture handles interconnected AI workflows, user accounts, and transactional logic.",
    paths,
    actionChecklist: [
      {
        stage: "Now (Pre-Quote)",
        title: "Resolve open P1 blockers via Questions tab",
        reason: `${openGaps} unconfirmed items keep scope variance high until answered in writing.`,
      },
      {
        stage: "Build First (MVP)",
        title: `Focus v1 around confirmed core (${confirmedNames.slice(0, 2).join(", ") || "primary goal"})`,
        reason: "Keeps sprint predictable and prevents assumption-driven rework.",
      },
      {
        stage: "Confirm Before Upsell",
        title: "Present AI, Auth, Payments & CMS as itemized quote options",
        reason: "Makes trade-offs clear to the client without eating into margins.",
      },
    ],
    webBenchmarks: [
      "Industry standard: ship an interactive clickable prototype in Week 1 to turn vague words ('modern', 'clean') into signed layout choices.",
      "Zero-assumption pricing: quote vague requests as a Min–Max range with a Discovery Contingency Buffer until TBC rows close.",
    ],
    referenceUrls: ws.insights?.domain?.referenceUrls ?? [],
    webSourceStatus: "curated_offline",
    estimatorSeed: {
      suggestedPages,
      designComplexity: hasAi || /\b(modern|cool)\b/.test(combined) ? "interactive" : isDesign ? "starter" : "custom",
      riskBufferPercent: riskPct,
      defaultHourlyUsd: 35,
      defaultHourlyInr: 1400,
      hasAuth,
      hasPayments,
      hasAi,
      hasAdminCms,
      hasSeoAnalytics: !isDesign,
      detectedReasons: reasons,
    },
  };
}

export function createInitialEstimatorInputs(seed: EstimatorSeed, pathId: ExecutionPathId, currency: CurrencyCode = "INR"): EstimatorInputs {
  return {
    currency,
    pathId,
    hourlyRate: currency === "INR" ? seed.defaultHourlyInr : seed.defaultHourlyUsd,
    pagesCount: seed.suggestedPages,
    designComplexity: seed.designComplexity,
    hasAuth: seed.hasAuth,
    hasPayments: seed.hasPayments,
    hasAi: seed.hasAi,
    hasAdminCms: seed.hasAdminCms,
    hasSeoAnalytics: seed.hasSeoAnalytics,
    includeRiskBuffer: true,
    riskBufferPercent: seed.riskBufferPercent,
  };
}

export function calculateCostEstimate(inputs: EstimatorInputs, path: ExecutionPathOption | undefined): CostEstimateResult {
  const mult = path?.rateMultiplier ?? 1.0;
  const rate = Math.max(1, inputs.hourlyRate);

  const discoveryHours = Math.round(6 * mult);
  const hoursPerPage = inputs.designComplexity === "interactive" ? 5 : inputs.designComplexity === "custom" ? 3.5 : 2.2;
  const uiPagesHours = Math.max(4, Math.round(inputs.pagesCount * hoursPerPage * mult));

  const featureHours =
    (inputs.hasAuth ? Math.round(14 * mult) : 0) +
    (inputs.hasPayments ? Math.round(16 * mult) : 0) +
    (inputs.hasAi ? Math.round(24 * mult) : 0) +
    (inputs.hasAdminCms ? Math.round(12 * mult) : 0) +
    (inputs.hasSeoAnalytics ? Math.round(6 * mult) : 0);

  const qaDeployHours = Math.round(8 * mult);

  const lineItems: EstimateLineItem[] = [
    {
      id: "discovery",
      label: "Phase 1 · Discovery, Architecture & Wireframes",
      hours: discoveryHours,
      cost: Math.round(discoveryHours * rate),
      note: "Scope lock, sitemap & visual prototype review",
    },
    {
      id: "ui_pages",
      label: `UI/UX & Core Build (${inputs.pagesCount} pages · ${inputs.designComplexity})`,
      hours: uiPagesHours,
      cost: Math.round(uiPagesHours * rate),
      note: "Responsive components, accessibility & core client workflows",
    },
    {
      id: "modules",
      label: "Functional Feature Modules (Toggled Above)",
      hours: featureHours,
      cost: Math.round(featureHours * rate),
      note:
        [
          inputs.hasAuth && "Auth",
          inputs.hasPayments && "Payments",
          inputs.hasAi && "AI/LLM",
          inputs.hasAdminCms && "CMS/Admin",
          inputs.hasSeoAnalytics && "SEO/Analytics",
        ]
          .filter(Boolean)
          .join(", ") || "None selected — static/core build only",
    },
    {
      id: "qa",
      label: "QA Testing, Security & Production Deployment",
      hours: qaDeployHours,
      cost: Math.round(qaDeployHours * rate),
      note: "Cross-browser QA, DNS/SSL & launch handoff",
    },
  ];

  const baseHours = lineItems.reduce((sum, x) => sum + x.hours, 0);
  const baseCost = lineItems.reduce((sum, x) => sum + x.cost, 0);
  const riskPct = inputs.includeRiskBuffer ? inputs.riskBufferPercent : 0;
  const riskBufferCost = Math.round((baseCost * riskPct) / 100);

  if (inputs.includeRiskBuffer && riskPct > 0) {
    lineItems.push({
      id: "buffer",
      label: `Unresolved Scope Risk Buffer (+${riskPct}%)`,
      hours: Math.round((baseHours * riskPct) / 100),
      cost: riskBufferCost,
      note: "Protects delivery margin against open TBC items; waives once confirmed",
    });
  }

  const totalHoursLow = Math.max(8, Math.round(baseHours * 0.9));
  const totalHoursHigh = Math.round(baseHours * (1 + riskPct / 100) * 1.1);
  const totalMinCost = baseCost;
  const totalMaxCost = Math.round((baseCost + riskBufferCost) * 1.1);
  const recommendedQuote = Math.round(baseCost + riskBufferCost * 0.65);

  const weeksLow = Math.max(1, Math.ceil(totalHoursLow / 25));
  const weeksHigh = Math.max(weeksLow + 1, Math.ceil(totalHoursHigh / 22));
  const estimatedWeeks = `${weeksLow}–${weeksHigh} weeks`;

  const milestones = [
    { label: "Milestone 1 (30%) · Kickoff & Prototype", amount: Math.round(recommendedQuote * 0.3) },
    { label: "Milestone 2 (40%) · Core Build on Staging", amount: Math.round(recommendedQuote * 0.4) },
    { label: "Milestone 3 (30%) · QA Sign-off & Launch", amount: recommendedQuote - Math.round(recommendedQuote * 0.3) - Math.round(recommendedQuote * 0.4) },
  ];

  return {
    lineItems,
    baseHours,
    totalHoursLow,
    totalHoursHigh,
    baseCost,
    riskBufferCost,
    totalMinCost,
    totalMaxCost,
    recommendedQuote,
    estimatedWeeks,
    milestones,
  };
}

export function formatQuoteSummaryMarkdown(
  ws: Workspace,
  plan: RecommendationPlan,
  inputs: EstimatorInputs,
  est: CostEstimateResult,
): string {
  const path = plan.paths.find((p) => p.id === inputs.pathId) ?? plan.paths[0];
  const cur = inputs.currency;
  const out = [
    `# Project Recommendation & Cost Estimate — ${ws.insights?.title ?? "BriefReady Draft"}`,
    "",
    `## Recommended Path: ${path.name}`,
    `- Stack: ${path.recommendedStack.join(", ")}`,
    `- Guidance: ${plan.primaryGuidance}`,
    "",
    `## Cost & Timeline Estimate (${cur})`,
    `- **Estimated Quote Range:** ${formatMoney(est.totalMinCost, cur)} – ${formatMoney(est.totalMaxCost, cur)}`,
    `- **Target Quote Anchor:** ${formatMoney(est.recommendedQuote, cur)}`,
    `- **Effort:** ${est.totalHoursLow}–${est.totalHoursHigh} hrs (${est.estimatedWeeks})`,
    `- **Rate Assumption:** ${formatMoney(inputs.hourlyRate, cur)}/hr · ${inputs.pagesCount} pages (${inputs.designComplexity})`,
    "",
    "### Itemized Breakdown",
    ...est.lineItems.map((it) => `- **${it.label}:** ${it.hours} hrs · ${formatMoney(it.cost, cur)} (${it.note})`),
    "",
    "### Suggested Payment Milestones",
    ...est.milestones.map((m) => `- ${m.label}: ${formatMoney(m.amount, cur)}`),
  ];
  return out.join("\n");
}
