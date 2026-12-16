"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import type { Insights } from "@/lib/adapter";
import { ENGINE_NOTE } from "@/lib/report";
import {
  exportWorkspacePdf,
  fetchFeedbackMiningStats,
  retrainFeedbackModel,
  type FeedbackMiningSummary,
  type ServerHealth,
} from "@/lib/server";
import type { Workspace, WorkspaceAction } from "@/lib/workspace";
import { VerdictActions } from "./VerdictActions";
import { QuadraVisualLab } from "./QuadraVisualLab";
import v from "./verdict.module.css";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  dispatch: (action: WorkspaceAction) => void;
  server: ServerHealth | null;
  onRecheckResult: (ws: Workspace) => void;
  onAnnounce: (message: string) => void;
  onOpenPlanner?: () => void;
}

/** Backend lists can repeat a line; show each once so React keys stay unique. */
const unique = (xs: readonly string[]) => [...new Set(xs)];

const STATUS_WORD = { confirmed: "Confirmed", unclear: "Unclear", missing: "Missing" } as const;
const TRACE_WORD: Record<string, string> = {
  hit: "Matched",
  miss: "No match",
  triggered: "Ran",
  cached: "From cache",
  verified: "Verified",
  skipped: "Did not run",
};

function EngineStatus({ ins }: { ins: Insights }) {
  const header = (
    <div className={v.engineHead}>
      <div className={v.engineTitleRow}>
        <span className={v.tripleTag}>QUADRA POWER ENGINE</span>
        <span className={v.engineSub}>4-Stage Neuro-Symbolic · Zero Hallucinations</span>
      </div>
      <div className={v.engineBrands}>
        <span className={v.miniLogo}>
          <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={72} height={25} unoptimized />
        </span>
        <span className={v.miniLogo}>
          <Image src="/brand/inkloom-logo.png" alt="Inkloom" width={84} height={21} unoptimized />
        </span>
        <span className={v.miniLogo}>
          <Image src="/brand/wecoders-logo.png" alt="WeCode Coders" width={34} height={23} unoptimized />
        </span>
      </div>
    </div>
  );

  if (ins.engine === "browser") {
    return (
      <div className={v.engine} data-engine="browser">
        {header}
        <p className={v.engineLead}>{ENGINE_NOTE.browser}</p>
        <ul className={v.engineList}>
          <li>
            <b>01 · Rule &amp; Quote Engine (Engine A)</b> <span>Ran in your browser: verbatim quotes, vague words, and gaps.</span>
          </li>
          <li data-off>
            <b>02 · Adaption AI Web Discovery (Engine B)</b> <span>Did not run offline. Start the Python server to activate.</span>
          </li>
          <li data-off>
            <b>03 · PyTorch DL Verifier (Engine C)</b> <span>Did not run offline. Start the Python server to activate.</span>
          </li>
          <li data-off>
            <b>04 · Dependency Graph &amp; Feasibility (Engine D)</b> <span>Did not run offline. Start the Python server to activate.</span>
          </li>
        </ul>
      </div>
    );
  }
  return (
    <div className={v.engine} data-engine="server">
      {header}
      <p className={v.engineLead}>
        {ENGINE_NOTE.server}
        {ins.verifier &&
          ` Engine C: ${ins.verifier.modelName} (${ins.verifier.validationAccuracy.toFixed(1)}% val)${
            ins.verifier.feasibilityAccuracy
              ? ` · Engine D BriefQuadNet: ${ins.verifier.feasibilityAccuracy.toFixed(1)}% risk acc, ±${(ins.verifier.effortMaeHours ?? 0).toFixed(1)}h MAE`
              : ""
          }.`}
      </p>
      {ins.traces.length > 0 && (
        <ul className={v.engineList}>
          {ins.traces.map((t, idx) => (
            <li key={t.engineId} data-off={t.status === "skipped" || t.status === "miss" || undefined}>
              <b>0{idx + 1} · {t.name}</b> <span>{TRACE_WORD[t.status] ?? t.status}: {t.summary}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function VerdictTab({ ws, dispatch, server, onRecheckResult, onAnnounce, onOpenPlanner }: Props) {
  const ins = ws.insights ?? null;
  const [mining, setMining] = useState<FeedbackMiningSummary | null>(null);
  const [retraining, setRetraining] = useState(false);

  useEffect(() => {
    let active = true;
    if (server?.online) {
      fetchFeedbackMiningStats().then((res) => {
        if (active && res) setMining(res);
      });
    }
    return () => {
      active = false;
    };
  }, [server?.online]);

  if (!ins) {
    return (
      <p className={styles.intro}>
        This review was saved before the verdict existed. Run the request again to see the verdict, roadmap and checklist.
      </p>
    );
  }
  const verdict = ins.verdict;
  const feas = ins.feasibilitySummary;
  const deps = ins.dependencyInsights ?? [];
  const sprints = ins.agileSprints ?? [];
  const checked = new Set(ws.checked ?? []);

  const handleRetrain = async () => {
    if (retraining) return;
    setRetraining(true);
    const out = await retrainFeedbackModel();
    setRetraining(false);
    if (out?.mining) {
      setMining(out.mining);
      onAnnounce(`CSV feedback mined: V3 predicted ${out.mining.v3_predicted_mean_rating.toFixed(2)}/5 (+${out.mining.rating_lift_points.toFixed(2)}★ vs V1).`);
    } else {
      onAnnounce("Could not retrain right now; check Python backend.");
    }
  };

  return (
    <>
      <p className={styles.intro}>
        Everything here builds on the review. Suggestions and the roadmap are market defaults, not things the client
        agreed to: confirm them before they go in a quote.
      </p>

      <div className={v.head}>
        <div className={v.headTop}>
          <h2 className={styles.briefTitle}>{ins.title}</h2>
          <div className={styles.askActions}>
            {onOpenPlanner && (
              <button type="button" className="btn" onClick={onOpenPlanner}>
                Path &amp; Cost Calculator →
              </button>
            )}
            <button
              type="button"
              className="btn btn-primary"
              onClick={async () => {
                const res = await exportWorkspacePdf(ws);
                onAnnounce(res.via === "server" ? "Branded Quadra Power Agile Spec PDF downloaded." : "PDF downloaded.");
              }}
            >
              Download PDF
            </button>
          </div>
        </div>
        <div className={v.dualScoreRow}>
          <p className={v.score}>
            <span className={`${v.scoreNum} num`}>{ins.clarityScore}</span>
            <span className={v.scoreOf}>/100 clarity</span>
            <span className={v.readiness} data-level={ins.readiness}>
              {ins.readiness}
            </span>
          </p>
          {feas && (
            <div className={v.feasBadge} data-tier={feas.riskTier}>
              <span className={`${v.feasNum} num`}>{feas.score}/100</span>
              <span className={v.feasLabel}>Feasibility · {feas.riskTier}</span>
              <span className={v.feasHours}>
                ML Effort {feas.mlEffortHoursLow}–{feas.mlEffortHoursHigh}h
                {feas.hiddenDependencyHours > 0 ? ` (+${feas.hiddenDependencyHours}h deps)` : ""}
              </span>
            </div>
          )}
        </div>
        <ul className={v.pillars}>
          {ins.pillars.map((p) => (
            <li key={p.key} data-status={p.status}>
              <span>{p.label}</span>
              <b>{STATUS_WORD[p.status]}</b>
            </li>
          ))}
        </ul>
      </div>

      <EngineStatus ins={ins} />

      <QuadraVisualLab key={ws.request} ws={ws} ins={ins} mining={mining} onAnnounce={onAnnounce} />

      {feas && (feas.conflicts.length > 0 || feas.tradeOffOptions.length > 0) && (
        <section className={v.section} aria-label="Engine D Feasibility Conflicts">
          <h3 className={styles.subTitle}>Engine D · Feasibility &amp; Reality Traps</h3>
          <div className={v.conflictList}>
            {feas.conflicts.map((c) => (
              <article key={c.id} className={v.conflictCard} data-severity={c.severity}>
                <div className={v.conflictTop}>
                  <span className={v.conflictTag}>{c.severity.toUpperCase()}</span>
                  <strong>{c.title}</strong>
                </div>
                <p className={v.conflictDetail}>{c.detail}</p>
                <p className={v.conflictMitigation}>Action: {c.mitigation}</p>
              </article>
            ))}
          </div>
          {feas.tradeOffOptions.length > 0 && (
            <ul className={v.tradeList}>
              {feas.tradeOffOptions.map((opt) => (
                <li key={opt}>{opt}</li>
              ))}
            </ul>
          )}
        </section>
      )}

      {deps.length > 0 && (
        <section className={v.section} aria-label="Technical Dependency Knowledge Graph">
          <h3 className={styles.subTitle}>Inferred Technical Dependencies (+{feas?.hiddenDependencyHours ?? 0}h Hidden Effort)</h3>
          <div className={v.depGrid}>
            {deps.map((d) => (
              <article key={`${d.sourceFeature}-${d.prerequisite}`} className={v.depCard}>
                <div className={v.depTop}>
                  <span className={v.depEdge}>
                    {d.sourceFeature} → {d.prerequisite}
                  </span>
                  <span className={v.depMeta}>{d.likelihoodPct}% · +{d.hiddenHours}h</span>
                </div>
                <p className={v.depRationale}>{d.rationale}</p>
                <p className={v.depQ}>Ask: {d.clarificationQuestion}</p>
              </article>
            ))}
          </div>
        </section>
      )}

      {verdict && (
        <>
          <section className={v.section}>
            <h3 className={styles.subTitle}>What the client asked for</h3>
            <p className={v.lead}>{verdict.clientDemandSummary}</p>
          </section>

          {verdict.unavailableInfo.length > 0 && (
            <section className={v.section}>
              <h3 className={styles.subTitle}>Still to be confirmed</h3>
              <ul className={styles.plainList}>
                {unique(verdict.unavailableInfo).map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            </section>
          )}

          {verdict.precautionaryLines.length > 0 && (
            <section className={v.section}>
              <h3 className={styles.subTitle}>Before you build</h3>
              <div className={v.advisories}>
                {verdict.precautionaryLines.map((p) => (
                  <article key={p.id} className={v.advisory} data-severity={p.severity}>
                    <p className={v.advTopic}>
                      <span className={v.sev}>{p.severity === "high" ? "Ask first" : "Worth checking"}</span>
                      {p.missingTopic}
                    </p>
                    <p>{p.clientGapStatement}</p>
                    <p className={v.advAction}>{p.developerAction.replace(/^CAUTION:\s*/i, "")}</p>
                  </article>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      {ins.checklist.length > 0 && (
        <section className={v.section}>
          <h3 className={styles.subTitle}>Delivery checklist</h3>
          {ins.checklist.map((item) => (
            <label key={item.id} className={styles.check} data-open={item.status === "tbc" || undefined}>
              <input type="checkbox" checked={checked.has(item.id)} onChange={() => dispatch({ type: "toggleCheck", id: item.id })} />
              {item.label}
            </label>
          ))}
        </section>
      )}

      {verdict && verdict.clusteredSuggestions.length > 0 && (
        <section className={v.section}>
          <h3 className={styles.subTitle}>Suggestions</h3>
          <div className={v.clusters}>
            {verdict.clusteredSuggestions.map((c) => (
              <article key={c.cluster} className={v.cluster}>
                <p className={v.clusterTag}>Suggestion · not agreed</p>
                <h4>{c.cluster}</h4>
                <ul>
                  {unique(c.items).map((i) => (
                    <li key={i}>{i.replace(/\s*\(To be confirmed\)$/i, "")}</li>
                  ))}
                </ul>
                <p className={v.clusterNote}>{c.note}</p>
              </article>
            ))}
          </div>
        </section>
      )}

      {verdict && verdict.roadmap.length > 0 && (
        <section className={v.section}>
          <h3 className={styles.subTitle}>Suggested roadmap</h3>
          <ol className={v.roadmap}>
            {verdict.roadmap.map((r) => (
              <li key={r.phase}>
                <p className={v.phase}>
                  {r.phase} <span>{r.timeframe}</span>
                </p>
                <h4>{r.title}</h4>
                <ul>
                  {unique(r.deliverables).map((d) => (
                    <li key={d}>{d}</li>
                  ))}
                </ul>
                <p className={v.gate}>Gate: {r.gate}</p>
              </li>
            ))}
          </ol>
        </section>
      )}

      {sprints.length > 0 && (
        <section className={v.section} aria-label="Agile Sprint and Definition of Done Plan">
          <h3 className={styles.subTitle}>Agile Delivery Sprints &amp; Definition of Done</h3>
          <div className={v.sprintGrid}>
            {sprints.map((sp) => (
              <article key={sp.sprint} className={v.sprintCard}>
                <p className={v.phase}>{sp.sprint}</p>
                <h4>{sp.goal}</h4>
                <ul>
                  {sp.deliverables.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
                <p className={v.sprintDod}>DoD: {sp.definitionOfDone}</p>
                <p className={v.gate}>Gate: {sp.riskGate}</p>
              </article>
            ))}
          </div>
        </section>
      )}

      {mining && (
        <section className={v.section} aria-label="Second MVP CSV Feedback Data Mining">
          <div className={v.miningCard}>
            <div className={v.miningHead}>
              <div>
                <span className={v.tripleTag}>SECOND MVP · CSV FEEDBACK ML MINING</span>
                <h4>Feedback-Driven Efficiency Gain ({mining.source_10k_rows.toLocaleString()} CSV Reviews Mined)</h4>
              </div>
              <div className={styles.askActions}>
                <button type="button" className="btn" onClick={handleRetrain} disabled={retraining}>
                  {retraining ? "Re-mining CSV…" : "Re-mine CSV & Benchmark"}
                </button>
                <a href="/api/feedback/csv" className="btn" download="briefready_feedback_submissions.csv">
                  Export CSV
                </a>
              </div>
            </div>
            <div className={v.miningStats}>
              <div>
                <span>V1 Mean Rating</span>
                <b>{mining.baseline_mean_rating.toFixed(2)}★</b>
              </div>
              <div>
                <span>V3 Est. Rating</span>
                <b>{mining.v3_predicted_mean_rating.toFixed(2)}★ (+{mining.rating_lift_points.toFixed(2)})</b>
              </div>
              <div>
                <span>Holdout Accuracy</span>
                <b>{mining.v3_reserved_pct.toFixed(1)}% ({mining.v3_reserved_passed}/{mining.v3_reserved_total})</b>
              </div>
              <div>
                <span>10k Stratified Pass</span>
                <b>{mining.v3_sample_total_pct.toFixed(1)}% (vs {mining.baseline_confirmed_pct.toFixed(1)}%)</b>
              </div>
              <div>
                <span>Live CSV Submissions</span>
                <b>{mining.live_user_csv_feedback_rows} rows</b>
              </div>
            </div>
          </div>
        </section>
      )}

      <VerdictActions ws={ws} ins={ins} server={server} onRecheckResult={onRecheckResult} onAnnounce={onAnnounce} />
    </>
  );
}
