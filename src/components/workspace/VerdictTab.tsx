"use client";

import Image from "next/image";
import type { Insights } from "@/lib/adapter";
import { ENGINE_NOTE } from "@/lib/report";
import { exportWorkspacePdf, type ServerHealth } from "@/lib/server";
import type { Workspace, WorkspaceAction } from "@/lib/workspace";
import { VerdictActions } from "./VerdictActions";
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
        <span className={v.tripleTag}>TRIPLE VERIFICATION ENGINE</span>
        <span className={v.engineSub}>Zero-Assumption Pipeline · No Hallucinations</span>
      </div>
      <div className={v.engineBrands}>
        <span className={v.miniLogo}>
          <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={72} height={25} unoptimized />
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
            <b>01 · Rule &amp; Quote Engine</b> <span>Ran in your browser: verbatim quotes, vague words, and gaps.</span>
          </li>
          <li data-off>
            <b>02 · Curated DB &amp; Adaption AI Web Discovery</b> <span>Did not run offline. Start the Python server to activate.</span>
          </li>
          <li data-off>
            <b>03 · PyTorch DL Verifier</b> <span>Did not run offline. Start the Python server to activate.</span>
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
          ` Engine 3 Verifier: ${ins.verifier.modelName}, ${ins.verifier.validationAccuracy.toFixed(1)}% validation accuracy.`}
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
  if (!ins) {
    return (
      <p className={styles.intro}>
        This review was saved before the verdict existed. Run the request again to see the verdict, roadmap and checklist.
      </p>
    );
  }
  const verdict = ins.verdict;
  const checked = new Set(ws.checked ?? []);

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
                onAnnounce(res.via === "server" ? "Branded Triple-Verification PDF downloaded." : "PDF downloaded.");
              }}
            >
              Download PDF
            </button>
          </div>
        </div>
        <p className={v.score}>
          <span className={`${v.scoreNum} num`}>{ins.clarityScore}</span>
          <span className={v.scoreOf}>/100 clarity</span>
          <span className={v.readiness} data-level={ins.readiness}>
            {ins.readiness}
          </span>
        </p>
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

      <VerdictActions ws={ws} ins={ins} server={server} onRecheckResult={onRecheckResult} onAnnounce={onAnnounce} />
    </>
  );
}
