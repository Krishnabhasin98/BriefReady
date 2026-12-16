"use client";

import Image from "next/image";
import { useEffect, useMemo, useState } from "react";
import {
  buildOfflineRecommendationPlan,
  calculateCostEstimate,
  createInitialEstimatorInputs,
  formatMoney,
  formatQuoteSummaryMarkdown,
  type CostEstimateResult,
  type CurrencyCode,
  type DesignComplexity,
  type EstimatorInputs,
  type ExecutionPathId,
  type RecommendationPlan,
} from "@/lib/planner";
import { exportWorkspacePdf, fetchServerRecommendation, type ServerHealth } from "@/lib/server";
import type { Workspace } from "@/lib/workspace";
import p from "./planner.module.css";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  server: ServerHealth | null;
  plan: RecommendationPlan | null;
  inputs: EstimatorInputs | null;
  onPlanChange: (plan: RecommendationPlan) => void;
  onInputsChange: (inputs: EstimatorInputs) => void;
  onShowQuestions: () => void;
  onAnnounce: (msg: string) => void;
}

const RATE_PRESETS: Record<CurrencyCode, { label: string; rate: number }[]> = {
  INR: [
    { label: "Solo Freelancer", rate: 900 },
    { label: "CodeArceus Studio", rate: 1400 },
    { label: "Full Agency", rate: 2500 },
  ],
  USD: [
    { label: "Solo Freelancer", rate: 25 },
    { label: "CodeArceus Studio", rate: 35 },
    { label: "Full Agency", rate: 65 },
  ],
};

export function PlannerTab({
  ws,
  server,
  plan,
  inputs,
  onPlanChange,
  onInputsChange,
  onShowQuestions,
  onAnnounce,
}: Props) {
  const online = server?.online === true;
  const [liveBusy, setLiveBusy] = useState(false);
  const [pdfBusy, setPdfBusy] = useState(false);

  const fallbackPlan = useMemo(() => buildOfflineRecommendationPlan(ws), [ws]);
  const activePlan = plan ?? fallbackPlan;
  const activeInputs = useMemo(
    () =>
      inputs ??
      createInitialEstimatorInputs(activePlan.estimatorSeed, activePlan.recommendedPathId, "INR"),
    [inputs, activePlan],
  );

  // Sync from server recommender once when backend is online and plan isn't fetched from server yet
  useEffect(() => {
    if (!online || plan !== null) return;
    let alive = true;
    fetchServerRecommendation(ws, false).then((remote) => {
      if (!alive || !remote) return;
      onPlanChange(remote);
      onInputsChange(createInitialEstimatorInputs(remote.estimatorSeed, remote.recommendedPathId, "INR"));
    });
    return () => {
      alive = false;
    };
  }, [online, plan, ws, onPlanChange, onInputsChange]);

  const selectedPath =
    activePlan.paths.find((item) => item.id === activeInputs.pathId) ?? activePlan.paths[0];

  const estimate: CostEstimateResult = useMemo(
    () => calculateCostEstimate(activeInputs, selectedPath),
    [activeInputs, selectedPath],
  );

  const handleFetchLiveWeb = async () => {
    if (!online || liveBusy) return;
    setLiveBusy(true);
    const remote = await fetchServerRecommendation(ws, true);
    setLiveBusy(false);
    if (remote) {
      onPlanChange(remote);
      onAnnounce("Adaption AI web benchmarks refreshed for this project.");
    } else {
      onAnnounce("Could not fetch live Adaption AI benchmarks right now; showing cached insights.");
    }
  };

  const handleCurrencyChange = (cur: CurrencyCode) => {
    const defaultRate =
      cur === "INR" ? activePlan.estimatorSeed.defaultHourlyInr : activePlan.estimatorSeed.defaultHourlyUsd;
    onInputsChange({ ...activeInputs, currency: cur, hourlyRate: defaultRate });
  };

  const handleSelectPath = (pathId: ExecutionPathId) => {
    onInputsChange({ ...activeInputs, pathId });
  };

  const handleCopyQuote = async () => {
    const md = formatQuoteSummaryMarkdown(ws, activePlan, activeInputs, estimate);
    try {
      await navigator.clipboard.writeText(md);
      onAnnounce("Recommendation and cost estimate copied.");
    } catch {
      onAnnounce("Estimate ready in summary panel.");
    }
  };

  const handleExportPdf = async () => {
    if (pdfBusy) return;
    setPdfBusy(true);
    const res = await exportWorkspacePdf(ws);
    setPdfBusy(false);
    onAnnounce(res.via === "server" ? "Branded Quadra Power Agile Spec PDF downloaded." : "PDF downloaded.");
  };

  const cur = activeInputs.currency;

  return (
    <div className={p.wrap}>
      <p className={styles.intro}>
        Compare recommended execution paths tailored to your brief, pull cached or live Adaption AI market
        benchmarks, and calculate an itemized project cost quote before committing to the client.
      </p>

      {/* Primary Decision Guidance & Adaption AI Web Intelligence Bar */}
      <section className={p.guidanceCard} aria-label="Recommended Decision & Adaption AI Intelligence">
        <div className={p.guidanceTop}>
          <div>
            <span className={p.kicker}>RECOMMENDER ENGINE · ZERO-ASSUMPTION STRATEGY</span>
            <h2 className={p.guidanceTitle}>{activePlan.primaryGuidance}</h2>
            <p className={p.guidanceSub}>{activePlan.rationale}</p>
          </div>
          <div className={p.adaptionBox}>
            <div className={p.adaptionMeta}>
              <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={74} height={26} unoptimized />
              <span className={p.webTag} data-live={activePlan.webSourceStatus === "live_adaption" || undefined}>
                {activePlan.webSourceStatus === "live_adaption"
                  ? "Adaption Live"
                  : activePlan.webSourceStatus === "cached_adaption"
                    ? "Adaption Cached"
                    : "Curated Baseline"}
              </span>
            </div>
            <button
              type="button"
              className="btn"
              onClick={handleFetchLiveWeb}
              disabled={!online || liveBusy}
              title={online ? "Queries Adaption AI Web Intelligence once per domain and caches result" : "Python backend offline"}
            >
              {liveBusy ? "Fetching Adaption AI…" : "Fetch Live Web Advice"}
            </button>
          </div>
        </div>

        {activePlan.webBenchmarks.length > 0 && (
          <div className={p.webNotes}>
            <p className={p.smallHeading}>Market &amp; Technical Benchmarks (Adaption AI Intelligence)</p>
            <ul>
              {activePlan.webBenchmarks.map((note, idx) => (
                <li key={idx}>{note}</li>
              ))}
            </ul>
            {activePlan.referenceUrls.length > 0 && (
              <div className={p.urlRow}>
                <span>References:</span>
                {activePlan.referenceUrls.map((u) => (
                  <a key={u} href={u} target="_blank" rel="noreferrer">
                    {u.replace(/^https?:\/\//, "").slice(0, 42)}
                  </a>
                ))}
              </div>
            )}
          </div>
        )}
      </section>

      {/* Path Recommender Cards */}
      <section className={p.section}>
        <div className={p.sectionHead}>
          <h3 className={styles.subTitle}>1. Choose Which Path to Follow</h3>
          <button type="button" className="link-btn" onClick={onShowQuestions}>
            Open P1 Client Questions
          </button>
        </div>

        <div className={p.pathGrid}>
          {activePlan.paths.map((opt) => {
            const active = activeInputs.pathId === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                className={p.pathCard}
                data-active={active || undefined}
                data-recommended={opt.isRecommended || undefined}
                onClick={() => handleSelectPath(opt.id)}
              >
                <div className={p.pathBadges}>
                  {opt.isRecommended && <span className={p.recPill}>★ Best Fit</span>}
                  {active && <span className={p.selectedPill}>Selected</span>}
                </div>
                <h4 className={p.pathTitle}>{opt.name}</h4>
                <p className={p.pathTag}>{opt.tagline}</p>
                <div className={p.stackList}>
                  {opt.recommendedStack.map((tech) => (
                    <span key={tech} className={p.stackChip}>
                      {tech}
                    </span>
                  ))}
                </div>
                <div className={p.pathMeta}>
                  <span>{opt.estimatedWeeks}</span>
                  <span>
                    {opt.baseHoursLow}–{opt.baseHoursHigh} base hrs
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        {/* Playbook & Action Checklist for Selected Path */}
        <div className={p.playbook}>
          <div className={p.playbookCol}>
            <p className={p.smallHeading}>What You Should Do — {selectedPath.name}</p>
            <ol className={p.stepList}>
              {selectedPath.whatToDoSteps.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ol>
            {selectedPath.watchOuts.length > 0 && (
              <p className={p.watchOut}>
                <strong>Watch out:</strong> {selectedPath.watchOuts[0]}
              </p>
            )}
          </div>
          <div className={p.playbookCol}>
            <p className={p.smallHeading}>Immediate Priority Actions</p>
            <div className={p.actionCards}>
              {activePlan.actionChecklist.map((act) => (
                <div key={act.stage} className={p.actionItem}>
                  <span className={p.actionStage}>{act.stage}</span>
                  <strong>{act.title}</strong>
                  <p>{act.reason}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Cost & Estimate Calculator */}
      <section className={p.section} aria-label="Interactive Project Cost & Estimate Calculator">
        <div className={p.sectionHead}>
          <h3 className={styles.subTitle}>2. Project Cost &amp; Effort Estimate Calculator</h3>
          <div className={p.currencySwitch} role="group" aria-label="Currency">
            {(["INR", "USD"] as const).map((code) => (
              <button
                key={code}
                type="button"
                className={p.curBtn}
                data-on={cur === code || undefined}
                onClick={() => handleCurrencyChange(code)}
              >
                {code === "INR" ? "INR (₹)" : "USD ($)"}
              </button>
            ))}
          </div>
        </div>

        {ws.insights?.feasibilitySummary && (
          <div className={p.mlForecastStrip} data-tier={ws.insights.feasibilitySummary.riskTier}>
            <span>
              <strong>Engine D BriefQuadNet Forecast:</strong> Feasibility {ws.insights.feasibilitySummary.score}/100 ({ws.insights.feasibilitySummary.riskTier}) · Predicted ML Effort {ws.insights.feasibilitySummary.mlEffortHoursLow}–{ws.insights.feasibilitySummary.mlEffortHoursHigh} hrs
            </span>
            <span>
              +{ws.insights.feasibilitySummary.hiddenDependencyHours}h hidden deps · Recommended Risk Buffer +{ws.insights.feasibilitySummary.mlRiskBufferPct}%
            </span>
          </div>
        )}

        <div className={p.calcGrid}>
          {/* Left Inputs Column */}
          <div className={p.calcControls}>
            <div className={p.controlGroup}>
              <div className={p.controlTop}>
                <label htmlFor="calc-rate" className={p.controlLabel}>
                  Team Hourly Rate ({cur})
                </label>
                <span className={`${p.controlVal} num`}>{formatMoney(activeInputs.hourlyRate, cur)}/hr</span>
              </div>
              <input
                id="calc-rate"
                type="range"
                min={cur === "INR" ? 500 : 15}
                max={cur === "INR" ? 4500 : 120}
                step={cur === "INR" ? 100 : 5}
                value={activeInputs.hourlyRate}
                onChange={(e) => onInputsChange({ ...activeInputs, hourlyRate: Number(e.target.value) })}
                className={p.slider}
              />
              <div className={p.presetRow}>
                {RATE_PRESETS[cur].map((pr) => (
                  <button
                    key={pr.label}
                    type="button"
                    className={p.presetBtn}
                    data-on={activeInputs.hourlyRate === pr.rate || undefined}
                    onClick={() => onInputsChange({ ...activeInputs, hourlyRate: pr.rate })}
                  >
                    {pr.label} ({formatMoney(pr.rate, cur)})
                  </button>
                ))}
              </div>
            </div>

            <div className={p.controlGroup}>
              <div className={p.controlTop}>
                <label htmlFor="calc-pages" className={p.controlLabel}>
                  Estimated Pages / Screens
                </label>
                <span className={`${p.controlVal} num`}>{activeInputs.pagesCount} pages</span>
              </div>
              <input
                id="calc-pages"
                type="range"
                min={1}
                max={20}
                step={1}
                value={activeInputs.pagesCount}
                onChange={(e) => onInputsChange({ ...activeInputs, pagesCount: Number(e.target.value) })}
                className={p.slider}
              />
            </div>

            <div className={p.controlGroup}>
              <span className={p.controlLabel}>Visual &amp; Interaction Tier</span>
              <div className={p.tierRow}>
                {(
                  [
                    { id: "starter", label: "Starter Clean" },
                    { id: "custom", label: "Custom Brand UI" },
                    { id: "interactive", label: "Interactive / Motion" },
                  ] as { id: DesignComplexity; label: string }[]
                ).map((tier) => (
                  <button
                    key={tier.id}
                    type="button"
                    className={p.tierBtn}
                    data-on={activeInputs.designComplexity === tier.id || undefined}
                    onClick={() => onInputsChange({ ...activeInputs, designComplexity: tier.id })}
                  >
                    {tier.label}
                  </button>
                ))}
              </div>
            </div>

            <div className={p.controlGroup}>
              <span className={p.controlLabel}>Technical Modules (Seeded from Brief)</span>
              <div className={p.moduleChecks}>
                <label className={p.modCheck}>
                  <input
                    type="checkbox"
                    checked={activeInputs.hasAuth}
                    onChange={(e) => onInputsChange({ ...activeInputs, hasAuth: e.target.checked })}
                  />
                  <span>User Accounts &amp; Roles (+14h base)</span>
                </label>
                <label className={p.modCheck}>
                  <input
                    type="checkbox"
                    checked={activeInputs.hasPayments}
                    onChange={(e) => onInputsChange({ ...activeInputs, hasPayments: e.target.checked })}
                  />
                  <span>Payments / Online Booking (+16h base)</span>
                </label>
                <label className={p.modCheck}>
                  <input
                    type="checkbox"
                    checked={activeInputs.hasAi}
                    onChange={(e) => onInputsChange({ ...activeInputs, hasAi: e.target.checked })}
                  />
                  <span>AI / LLM Automation &amp; Guardrails (+24h base)</span>
                </label>
                <label className={p.modCheck}>
                  <input
                    type="checkbox"
                    checked={activeInputs.hasAdminCms}
                    onChange={(e) => onInputsChange({ ...activeInputs, hasAdminCms: e.target.checked })}
                  />
                  <span>Admin Panel / CMS / Menu Manager (+12h base)</span>
                </label>
                <label className={p.modCheck}>
                  <input
                    type="checkbox"
                    checked={activeInputs.hasSeoAnalytics}
                    onChange={(e) => onInputsChange({ ...activeInputs, hasSeoAnalytics: e.target.checked })}
                  />
                  <span>Technical SEO &amp; Analytics (+6h base)</span>
                </label>
              </div>
            </div>

            <label className={p.bufferToggle}>
              <input
                type="checkbox"
                checked={activeInputs.includeRiskBuffer}
                onChange={(e) => onInputsChange({ ...activeInputs, includeRiskBuffer: e.target.checked })}
              />
              <span>
                Include Discovery Contingency Buffer (+{activeInputs.riskBufferPercent}% for open TBC scope)
              </span>
            </label>
          </div>

          {/* Right Live Estimate Output */}
          <div className={p.estimatePanel}>
            <div className={p.quoteHero}>
              <span className={p.quoteKicker}>RECOMMENDED PROJECT ESTIMATE ({cur})</span>
              <div className={`${p.quoteRange} num`}>
                {formatMoney(estimate.totalMinCost, cur)} – {formatMoney(estimate.totalMaxCost, cur)}
              </div>
              <div className={p.quoteStats}>
                <div>
                  <span>Target Quote Anchor</span>
                  <strong className="num">{formatMoney(estimate.recommendedQuote, cur)}</strong>
                </div>
                <div>
                  <span>Effort Range</span>
                  <strong className="num">
                    {estimate.totalHoursLow}–{estimate.totalHoursHigh} hrs
                  </strong>
                </div>
                <div>
                  <span>Timeline</span>
                  <strong>{estimate.estimatedWeeks}</strong>
                </div>
              </div>
            </div>

            <div className={p.breakdown}>
              <p className={p.smallHeading}>Itemized Cost &amp; Effort Breakdown</p>
              <table className={p.table}>
                <thead>
                  <tr>
                    <th>Workstream</th>
                    <th className="num">Hours</th>
                    <th className="num">Estimate</th>
                  </tr>
                </thead>
                <tbody>
                  {estimate.lineItems.map((it) => (
                    <tr key={it.id}>
                      <td>
                        <div className={p.itemTitle}>{it.label}</div>
                        <div className={p.itemNote}>{it.note}</div>
                      </td>
                      <td className="num">{it.hours}h</td>
                      <td className="num">{formatMoney(it.cost, cur)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className={p.milestones}>
              <p className={p.smallHeading}>Suggested Milestone Payment Schedule</p>
              <ul>
                {estimate.milestones.map((m) => (
                  <li key={m.label}>
                    <span>{m.label}</span>
                    <strong className="num">{formatMoney(m.amount, cur)}</strong>
                  </li>
                ))}
              </ul>
            </div>

            <div className={p.calcActions}>
              <button type="button" className="btn btn-primary" onClick={handleCopyQuote}>
                Copy Quote &amp; Path Summary
              </button>
              <button type="button" className="btn" onClick={handleExportPdf} disabled={pdfBusy}>
                {pdfBusy ? "Exporting PDF…" : "Download PDF"}
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Third Improvement: Freelance Security & IP Delivery Guide */}
      <section className={p.section} aria-label="Third Improvement Freelance Security & Client IP Maintenance Guide">
        <div className={p.sectionHead}>
          <h3 className={styles.subTitle}>3. Freelance Security &amp; Client IP Protection Guide</h3>
          <span className={p.secBadgePill}>ZERO-LEAK CLIENT HANDOFF</span>
        </div>
        <div className={p.securityGrid}>
          <article className={p.securityCard}>
            <span className={p.secTag}>01 · SECRETS VAULT</span>
            <h4>Zero Hardcoded Keys &amp; .env Isolation</h4>
            <p>Never commit client Stripe, OpenAI, or database keys to Git. Use separate contractor dev sandboxes locally and store client prod keys solely in Render/Vercel secret vaults.</p>
          </article>
          <article className={p.securityCard}>
            <span className={p.secTag}>02 · LEAST PRIVILEGE</span>
            <h4>Scoped Access &amp; Staging Guardrails</h4>
            <p>Request scoped collaborator roles (never root billing or primary admin ownership). Require 2FA on client cloud dashboards and rotate/revoke temporary tokens at launch.</p>
          </article>
          <article className={p.securityCard}>
            <span className={p.secTag}>03 · OWASP API HARDENING</span>
            <h4>Strict Validation, RBAC &amp; Webhooks</h4>
            <p>Validate every payload with Zod/Pydantic, verify Stripe/Razorpay HMAC webhook signatures server-side, apply rate limits on AI routes, and enforce CORS allowlists.</p>
          </article>
          <article className={p.securityCard}>
            <span className={p.secTag}>04 · CLEAN IP HANDOFF</span>
            <h4>Dependency Audit &amp; Signed Transfer</h4>
            <p>Run npm audit &amp; pip-audit before UAT sign-off, sanitize test dumps, transfer repository ownership + deployment docs upon milestone settlement, and export BriefReady Agile Spec PDF.</p>
          </article>
        </div>
      </section>
    </div>
  );
}
