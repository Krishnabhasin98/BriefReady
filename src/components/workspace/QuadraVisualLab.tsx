"use client";

import { useState } from "react";
import type { Insights } from "@/lib/adapter";
import type { FeedbackMiningSummary } from "@/lib/server";
import { countByLabel, type Workspace } from "@/lib/workspace";
import q from "./quadraLab.module.css";

interface Props {
  ws: Workspace;
  ins: Insights;
  mining: FeedbackMiningSummary | null;
  onAnnounce: (msg: string) => void;
}

function RadialGauge({
  value,
  label,
  tone,
}: {
  value: number;
  label: string;
  tone: "pine" | "amber" | "crimson";
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(value)));
  const r = 42;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - clamped / 100);
  const stroke =
    tone === "pine" ? "#1f6b43" : tone === "amber" ? "#a45a0a" : "#c1121f";

  return (
    <div className={q.gaugeBox}>
      <div className={q.gaugeLabelWrap}>
        <svg className={q.gaugeSvg} viewBox="0 0 100 100" aria-hidden="true">
          <circle className={q.gaugeTrack} cx="50" cy="50" r={r} />
          <circle
            className={q.gaugeArc}
            cx="50"
            cy="50"
            r={r}
            stroke={stroke}
            strokeDasharray={circ}
            strokeDashoffset={offset}
          />
        </svg>
        <div className={q.gaugeCenterText}>
          <strong className="num">{clamped}</strong>
          <span>/ 100</span>
        </div>
      </div>
      <span className={q.gaugeCaption}>{label}</span>
    </div>
  );
}

export function QuadraVisualLab({ ws, ins, mining, onAnnounce }: Props) {
  const feas = ins.feasibilitySummary;
  const deps = ins.dependencyInsights ?? [];
  const counts = countByLabel(ws);

  // Interactive What-If Simulator State
  const [extraWeeks, setExtraWeeks] = useState(0);
  const [phaseOneMvp, setPhaseOneMvp] = useState(false);
  const [lockTbcAndBudget, setLockTbcAndBudget] = useState(false);
  const [selectedDepIdx, setSelectedDepIdx] = useState(0);

  const clarityTone =
    ins.clarityScore >= 75 ? "pine" : ins.clarityScore >= 50 ? "amber" : "crimson";
  const feasScore = feas?.score ?? ins.clarityScore;
  const feasTone =
    feasScore >= 75 ? "pine" : feasScore >= 50 ? "amber" : "crimson";

  const midMlHours = feas
    ? Math.round((feas.mlEffortHoursLow + feas.mlEffortHoursHigh) / 2)
    : 56;
  const depHours = feas?.hiddenDependencyHours ?? 0;
  const baseHours = Math.max(8, midMlHours - depHours);
  const pressure = Math.max(0.5, feas?.timelinePressureIndex ?? 1);
  const clientAvailHours = Math.max(16, Math.round(midMlHours / pressure));
  const maxScaleHours = Math.max(midMlHours + 20, clientAvailHours + 20, 100);

  // Simulated "What-If" Reality Recalculation
  const simHours = Math.round(midMlHours * (phaseOneMvp ? 0.56 : 1));
  const simAvailHours = clientAvailHours + extraWeeks * 32;
  const simLoadRatio = Number((simHours / Math.max(16, simAvailHours)).toFixed(2));
  const bonusFromMvp = phaseOneMvp ? 28 : 0;
  const bonusFromWeeks = Math.min(26, extraWeeks * 9);
  const bonusFromLock = lockTbcAndBudget ? 18 : 0;
  const simFeasibility = Math.min(96, feasScore + bonusFromMvp + bonusFromWeeks + bonusFromLock);
  const simTier =
    simFeasibility >= 75
      ? "Feasible"
      : simFeasibility >= 55
        ? "Stretched"
        : simFeasibility >= 40
          ? "Unrealistic"
          : "Conflict Trap";
  const simTone =
    simFeasibility >= 75 ? "pine" : simFeasibility >= 55 ? "amber" : "crimson";

  const confirmedPoints = ws.points
    .filter((p) => p.label === "confirmed")
    .map((p) => p.text)
    .slice(0, 3);
  const counterOfferText =
    `Hi — thank you for sharing the brief!\n` +
    `We audited your exact scope (${confirmedPoints.join(", ") || "core deliverable"}) and flagged +${depHours}h of hidden prerequisite setup (${deps.slice(0, 2).map((d) => d.prerequisite).join(" & ") || "auth/webhooks"}).\n` +
    (phaseOneMvp
      ? `• Recommended Pivot: Launch Phase-1 Core MVP (~${simHours}h) in ${Math.max(1, Math.round(simAvailHours / 32))} week(s), and move secondary AI/mobile modules cleanly to Phase-2.\n`
      : `• Realistic Schedule: Full build requires ~${simHours}h across ${Math.max(2, Math.round(simHours / 32))} week(s) (${simTier} — ${simFeasibility}/100 Feasibility).\n`) +
    `• Next Step: Confirm the P1 questions in writing so we lock pricing without surprise scope creep.`;

  const activeDep = deps[selectedDepIdx] ?? deps[0] ?? null;
  const topStyles = (mining?.style_breakdown ?? []).slice(0, 4);

  return (
    <div className={q.labWrap}>
      {/* 1. Animated Telemetry Gauges & Timeline Overload Visualizer */}
      <section className={q.labCard} aria-label="Animated Clarity & Feasibility Telemetry">
        <div className={q.labHeader}>
          <div>
            <span className={`${q.kicker} ${q.kickerRed}`}>LIVE VISUAL TELEMETRY</span>
            <h3 className={q.labTitle}>Real-Time Scope Clarity, Feasibility &amp; Effort Overload</h3>
          </div>
          {feas && (
            <span className={q.kicker}>
              Timeline Load: {feas.timelinePressureIndex.toFixed(2)}x Capacity
            </span>
          )}
        </div>

        <div className={q.gaugeGrid}>
          <RadialGauge value={ins.clarityScore} label="Quote Clarity Score" tone={clarityTone} />
          <RadialGauge value={feasScore} label={`Feasibility (${feas?.riskTier ?? "Assessed"})`} tone={feasTone} />

          <div className={q.capacityWrap}>
            <div className={q.barRow}>
              <div className={q.barMeta}>
                <strong>Client Timeline Capacity</strong>
                <span className="num">~{clientAvailHours} build hrs available</span>
              </div>
              <div className={q.barTrack}>
                <div
                  className={q.barFillOk}
                  style={{ width: `${Math.min(100, (clientAvailHours / maxScaleHours) * 100)}%` }}
                />
              </div>
            </div>

            <div className={q.barRow}>
              <div className={q.barMeta}>
                <strong>ML Effort ({baseHours}h core + {depHours}h hidden deps)</strong>
                <span className="num">~{midMlHours} hrs predicted</span>
              </div>
              <div className={q.barTrack}>
                <div
                  className={q.barFillBase}
                  style={{ width: `${Math.min(100, (baseHours / maxScaleHours) * 100)}%` }}
                />
                {depHours > 0 && (
                  <div
                    className={q.barFillDeps}
                    style={{ width: `${Math.min(100, (depHours / maxScaleHours) * 100)}%` }}
                  />
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Interactive SVG Knowledge Graph Explorer */}
      {deps.length > 0 && (
        <section className={q.labCard} aria-label="Interactive Dependency Knowledge Graph">
          <div className={q.labHeader}>
            <div>
              <span className={q.kicker}>ENGINE A+ · INTERACTIVE KNOWLEDGE GRAPH</span>
              <h3 className={q.labTitle}>
                Click Any Animated Prerequisite Node (+{depHours}h Unstated Effort)
              </h3>
            </div>
          </div>

          <div className={q.graphSplit}>
            <div className={q.graphCanvas}>
              <svg
                className={q.graphSvg}
                viewBox={`0 0 568 ${Math.max(190, deps.slice(0, 5).length * 54 + 20)}`}
                role="img"
                aria-label="Client scope features connected to hidden prerequisite modules"
              >
                {/* Root Request Hub */}
                <rect x="10" y="72" width="124" height="44" rx="8" fill="#003049" />
                <text x="72" y="91" textAnchor="middle" fill="#fdf0d5" fontSize="10" fontWeight="700">
                  CLIENT REQUEST
                </text>
                <text x="72" y="105" textAnchor="middle" fill="#f8e3b5" fontSize="9">
                  {deps.length} hidden chains
                </text>

                {deps.slice(0, 5).map((d, idx) => {
                  const yMid = 34 + idx * 52;
                  const isSel = idx === selectedDepIdx;
                  const pathD = `M 134 94 C 198 94, 198 ${yMid}, 256 ${yMid}`;
                  return (
                    <g
                      key={`${d.sourceFeature}-${d.prerequisite}`}
                      className={q.graphNodeBtn}
                      onClick={() => setSelectedDepIdx(idx)}
                    >
                      <path
                        d={pathD}
                        className={`${q.flowEdge} ${isSel ? q.flowEdgeActive : ""}`}
                      />
                      <rect
                        x="256"
                        y={yMid - 20}
                        width="302"
                        height="40"
                        rx="7"
                        fill={isSel ? "#c1121f" : "#fff8ea"}
                        stroke={isSel ? "#c1121f" : "#003049"}
                        strokeWidth={isSel ? "2" : "1.2"}
                      />
                      <text
                        x="268"
                        y={yMid - 3}
                        fill={isSel ? "#ffffff" : "#003049"}
                        fontSize="10"
                        fontWeight="700"
                      >
                        {d.sourceFeature.slice(0, 18)} → {d.prerequisite.slice(0, 22)}
                      </text>
                      <text
                        x="268"
                        y={yMid + 12}
                        fill={isSel ? "#fdf0d5" : "#4f6b7e"}
                        fontSize="9"
                      >
                        {d.likelihoodPct}% likely · +{d.hiddenHours}h hidden work
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            {activeDep && (
              <div className={q.graphInspector}>
                <div>
                  <span className={`${q.kicker} ${q.kickerRed}`}>
                    {activeDep.likelihoodPct}% LIKELY · +{activeDep.hiddenHours} HRS
                  </span>
                  <h4 style={{ marginTop: 8 }}>
                    {activeDep.sourceFeature} → {activeDep.prerequisite}
                  </h4>
                  <p style={{ marginTop: 6 }}>{activeDep.rationale}</p>
                </div>
                <div className={q.graphQ}>
                  <strong>Ask client first:</strong> {activeDep.clarificationQuestion}
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* 3. Interactive What-If Reality Simulator & Counter-Offer Generator */}
      <section className={q.labCard} aria-label="Interactive What-If Reality Simulator">
        <div className={q.labHeader}>
          <div>
            <span className={`${q.kicker} ${q.kickerPine}`}>WHAT-IF NEGOTIATION SANDBOX</span>
            <h3 className={q.labTitle}>Simulate Scope &amp; Timeline Fixes → Generate Counter-Offer</h3>
          </div>
        </div>

        <div className={q.simGrid}>
          <div className={q.simControls}>
            <div className={q.simSliderBox}>
              <div className={q.simSliderTop}>
                <label htmlFor="sim-weeks">Extend Client Deadline</label>
                <span className="num">+{extraWeeks} week(s) (+{extraWeeks * 32}h capacity)</span>
              </div>
              <input
                id="sim-weeks"
                type="range"
                min={0}
                max={6}
                step={1}
                value={extraWeeks}
                onChange={(e) => setExtraWeeks(Number(e.target.value))}
                className={q.simSlider}
              />
            </div>

            <label className={q.simToggle} data-on={phaseOneMvp || undefined}>
              <input
                type="checkbox"
                checked={phaseOneMvp}
                onChange={(e) => setPhaseOneMvp(e.target.checked)}
              />
              <span>
                <strong>Defer Secondary Features to Phase-2 MVP (-44% hours)</strong> — ship core
                flow first instead of all-at-once Friday rush.
              </span>
            </label>

            <label className={q.simToggle} data-on={lockTbcAndBudget || undefined}>
              <input
                type="checkbox"
                checked={lockTbcAndBudget}
                onChange={(e) => setLockTbcAndBudget(e.target.checked)}
              />
              <span>
                <strong>Lock TBC Contingency &amp; Align Budget Floor (+18 pts)</strong> — price
                hidden dependencies explicitly.
              </span>
            </label>
          </div>

          <div className={q.simOutcome}>
            <div className={q.simScoreRow}>
              <div>
                <div className={q.simBigScore} style={{ color: simTone === "pine" ? "#1f6b43" : simTone === "amber" ? "#a45a0a" : "#c1121f" }}>
                  {simFeasibility}/100
                </div>
                <div style={{ fontSize: 12, color: "var(--ink-3)" }}>
                  Simulated Hours: ~{simHours}h ({simLoadRatio}x timeline load)
                </div>
              </div>
              <span
                className={q.simTierPill}
                style={{
                  background: simTone === "pine" ? "var(--confirmed-wash)" : simTone === "amber" ? "var(--unclear-wash)" : "var(--missing-wash)",
                  color: simTone === "pine" ? "var(--confirmed)" : simTone === "amber" ? "var(--unclear)" : "var(--missing)",
                }}
              >
                {simTier}
              </span>
            </div>

            <pre className={q.simEmailPreview}>{counterOfferText}</pre>

            <button
              type="button"
              className="btn btn-primary"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(counterOfferText);
                  onAnnounce("Client counter-offer email copied.");
                } catch {
                  onAnnounce("Counter-offer draft ready above.");
                }
              }}
            >
              Copy Client Counter-Offer Email
            </button>
          </div>
        </div>
      </section>

      {/* 4. Generic Chatbot vs BriefReady + 10k CSV Style Recovery Bars */}
      <section className={q.labCard} aria-label="Naive Chatbot vs BriefReady Proof">
        <div className={q.labHeader}>
          <div>
            <span className={q.kicker}>WHY NOT JUST ASK CHATGPT?</span>
            <h3 className={q.labTitle}>Generic LLM Chat vs BriefReady Quadra V3 on This Exact Brief</h3>
          </div>
        </div>

        <div className={q.compareGrid}>
          <div className={q.compareColBad}>
            <h4>Generic Chatbot (Silent Risk)</h4>
            <ul>
              <li>Politely says &ldquo;Yes, we can build that by your deadline&rdquo; without checking hours.</li>
              <li>Assumes {counts.missing} missing answers (ownership, pages, QA) for free.</li>
              <li>Ignores +{depHours}h of hidden auth/payment/webhook prerequisites.</li>
            </ul>
          </div>
          <div className={q.compareColGood}>
            <h4>BriefReady Quadra V3 (Verified)</h4>
            <ul>
              <li>
                Locked {counts.confirmed} confirmed quotes verbatim; blocked{" "}
                {ins.verifier?.blockedHallucinations ?? 0} unsupported AI hallucinations.
              </li>
              <li>Kept {counts.missing} unstated specs inside strict TBC / Questions list.</li>
              <li>
                Caught {feas?.conflicts.length ?? 0} Iron-Triangle conflict(s) +{" "}
                {mining ? `trained on ${mining.source_10k_rows.toLocaleString()} mined CSV reviews` : "verified offline"}.
              </li>
            </ul>
          </div>
        </div>

        {topStyles.length > 0 && (
          <div className={q.styleBars} aria-label="10k CSV Mined Failure Style Recovery">
            {topStyles.map((st) => (
              <div key={st.style} className={q.styleBarItem}>
                <div className={q.styleBarItemTop}>
                  <span>{st.style.replace(/_/g, " ").toUpperCase()}</span>
                  <span>
                    {st.v1_pass_pct.toFixed(0)}% → {st.v3_pass_pct.toFixed(0)}%
                  </span>
                </div>
                <div className={q.barTrack}>
                  <div className={q.barFillDeps} style={{ width: `${Math.min(100, st.v1_pass_pct)}%` }} />
                  <div
                    className={q.barFillOk}
                    style={{ width: `${Math.max(0, Math.min(100, st.v3_pass_pct - st.v1_pass_pct))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
