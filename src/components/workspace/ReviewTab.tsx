"use client";

import { useState } from "react";
import { GROUPS, type Group, type Label } from "@/lib/contract";
import { computeBriefReadiness, downloadClientReceiptHtml } from "@/lib/deliverables";
import { COPY, GROUP_NAMES } from "@/lib/strings";
import { countByLabel, openQuestions, pointsInGroup, type Workspace, type WorkspaceAction, type WorkspacePoint } from "@/lib/workspace";
import { InlineEdit, PlusIcon } from "./bits";
import { FollowUpComposer } from "./FollowUpComposer";
import { PointRow } from "./PointRow";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  dispatch: (action: WorkspaceAction) => void;
  activePointId: string | null;
  onActivate: (id: string | null) => void;
  onDeletePoint: (point: WorkspacePoint) => void;
  onShowBrief: () => void;
  onShowQuestions: () => void;
  onShowVerdict?: () => void;
  onAnnounce: (message: string) => void;
  onEditText: () => void;
}

export function ReviewTab({ ws, dispatch, activePointId, onActivate, onDeletePoint, onShowBrief, onShowQuestions, onShowVerdict, onAnnounce, onEditText }: Props) {
  const [adding, setAdding] = useState<Group | null>(null);
  const [notARequestDismissed, setNotARequestDismissed] = useState(false);
  const counts = countByLabel(ws);
  const readiness = computeBriefReadiness(ws);
  const blocking = openQuestions(ws).filter((q) => q.priority === "blocking").length;
  const ins = ws.insights;
  const feas = ins?.feasibilitySummary ?? null;
  const topConflict = feas?.conflicts?.[0] ?? null;
  const confirmedList = ws.points.filter((p) => p.label === "confirmed").slice(0, 4);
  const missingList = ws.points.filter((p) => p.label === "missing").slice(0, 4);

  if (ws.notARequest && !notARequestDismissed) {
    return (
      <div className={styles.stateBlock}>
        <h2 className={styles.verdictTitle}>{COPY.notARequest}</h2>
        <p className={styles.verdictText}>
          We couldn&rsquo;t find anything the client is asking for. If this is a project request, you can analyse it
          anyway, or go back and paste the full message.
        </p>
        <div className={styles.askActions}>
          <button type="button" className="btn btn-primary" onClick={() => setNotARequestDismissed(true)}>
            Show the review anyway
          </button>
          <button type="button" className="btn" onClick={onEditText}>
            Edit text
          </button>
        </div>
      </div>
    );
  }

  return (
    <>
      <div className={styles.verdict}>
        <div>
          <h2 className={styles.verdictTitle}>{blocking > 0 ? "Hold Quote — Clarify Scope First" : "Scope Clear — Ready for Quote"}</h2>
          <p className={styles.verdictText}>
            {blocking > 0
              ? `We locked ${counts.confirmed} confirmed quotes, flagged ${counts.unclear} unclear wording traps, and found ${counts.missing} missing details (${blocking} blocking question${blocking === 1 ? "" : "s"}).`
              : `All ${counts.confirmed} scope points are grounded in the client's exact words with zero open blockers.`}
          </p>
        </div>
        <div className={styles.askActions}>
          {blocking > 0 && (
            <button type="button" className="btn" onClick={onShowQuestions}>
              Ask {blocking} blocking question{blocking === 1 ? "" : "s"}
            </button>
          )}
          {onShowVerdict && (
            <button type="button" className="btn btn-primary" onClick={onShowVerdict}>
              Graphs &amp; Simulator →
            </button>
          )}
        </div>
      </div>

      {/* Crystal-Clear Plain Summary Cards right after clicking Analyse */}
      <div className={styles.claritySummaryGrid} aria-label="Clear breakdown of client brief">
        <article className={styles.summaryCard} data-tone="confirmed">
          <span className={styles.summaryKicker}>1. WHAT CLIENT ACTUALLY CONFIRMED ({counts.confirmed})</span>
          {confirmedList.length > 0 ? (
            <ul>
              {confirmedList.map((pt) => (
                <li key={pt.id}>
                  <strong>{pt.text}</strong>
                  {pt.quote ? ` — “${pt.quote}”` : ""}
                </li>
              ))}
            </ul>
          ) : (
            <p>No concrete deliverables or dates were explicitly confirmed yet.</p>
          )}
        </article>

        <article className={styles.summaryCard} data-tone={topConflict ? "danger" : "missing"}>
          <span className={styles.summaryKicker}>
            2. {topConflict ? `REALITY ALERT · ${feas?.riskTier.toUpperCase()}` : `MISSING / TO BE CONFIRMED (${counts.missing})`}
          </span>
          {topConflict ? (
            <>
              <p className={styles.summaryAlertTitle}>{topConflict.title}</p>
              <p>{topConflict.detail}</p>
              <p className={styles.summaryAction}>Fix: {topConflict.mitigation}</p>
            </>
          ) : missingList.length > 0 ? (
            <ul>
              {missingList.map((pt) => (
                <li key={pt.id}>{pt.text}</li>
              ))}
            </ul>
          ) : (
            <p>Zero feasibility traps or unstated blocking gaps found.</p>
          )}
        </article>
      </div>

      {/* Prominent upfront Client-Ready Pack (Zero Hunting Needed) */}
      <section className={styles.upfrontDeck} aria-label="Live Scope Readiness and Client Follow-Up Pack">
        <div className={styles.readinessSpotlight}>
          <div className={styles.briefHeaderBar}>
            <div>
              <span className={styles.spotlightKicker}>LIVE SCOPE READINESS &amp; CLIENT RECEIPT</span>
              <p className={styles.readinessText}>
                <strong className="num">{readiness.readinessPct}% ready</strong> ({readiness.resolvedCount}/{readiness.totalFields} items verified)
              </p>
            </div>
            <div className={styles.askActions}>
              <button
                type="button"
                className="btn"
                onClick={() => {
                  downloadClientReceiptHtml(ws);
                  onAnnounce("Printable HTML Client Receipt downloaded.");
                }}
              >
                Export Printable HTML Receipt
              </button>
              <button type="button" className="link-btn" onClick={onShowBrief}>
                Checklist ({readiness.totalFields - readiness.resolvedCount} open) →
              </button>
            </div>
          </div>
          <div className={styles.readinessBar} aria-hidden="true">
            <div className={styles.readinessFill} style={{ width: `${readiness.readinessPct}%` }} />
          </div>
        </div>

        <FollowUpComposer ws={ws} onCopied={onAnnounce} onShowQuestions={onShowQuestions} compact />
      </section>

      {ws.degraded && (
        <div className={styles.banner} role="status">
          {COPY.degraded} Every Confirmed point still quotes the client word for word.
        </div>
      )}
      {counts.confirmed === 0 && !ws.degraded && (
        <p className={styles.calm}>
          {COPY.nothingConfirmed}{" "}
          <button type="button" className="link-btn" onClick={onShowQuestions}>
            Go to questions
          </button>
        </p>
      )}

      <p className={styles.draftNote}>
        {ws.degraded
          ? "Rule-based draft. Check each point before you send anything."
          : COPY.aiDraft}
        {ws.dropped > 0 &&
          ` ${ws.dropped} point${ws.dropped === 1 ? " was" : "s were"} removed because the quote wasn't in your text.`}
      </p>

      {ws.vagueWords.length > 0 && (
        <div className={styles.vagueStrip}>
          <span className={styles.vagueTitle}>Vague words</span>
          {ws.vagueWords.map((v) => (
            <span key={`${v.word}-${v.start}`} className={styles.vagueItem}>
              <b>{v.word}</b> <span>{v.why}</span>
            </span>
          ))}
        </div>
      )}

      {GROUPS.map((group) => {
        const points = pointsInGroup(ws, group);
        return (
          <section key={group} className={styles.group} aria-labelledby={`group-${group}`}>
            <h3 id={`group-${group}`} className={styles.groupTitle}>
              {GROUP_NAMES[group]} <span className="num">{points.length}</span>
            </h3>
            {points.length === 0 && <p className={styles.empty}>Nothing found</p>}
            {points.map((p) => (
              <PointRow
                key={p.id}
                point={p}
                active={activePointId === p.id}
                onActivate={onActivate}
                onRelabel={(label: Label, confirmedByUser?: boolean) =>
                  dispatch({ type: "relabel", id: p.id, label, confirmedByUser })
                }
                onEdit={(text) => dispatch({ type: "editText", id: p.id, text })}
                onDelete={() => onDeletePoint(p)}
              />
            ))}
            {adding === group ? (
              <div className={styles.addRow}>
                <InlineEdit
                  initial=""
                  label={`New point in ${GROUP_NAMES[group]}`}
                  onSave={(text) => {
                    dispatch({ type: "add", group, text });
                    setAdding(null);
                  }}
                  onCancel={() => setAdding(null)}
                />
                <span className={styles.addHint}>Starts as Missing. Enter to add, Esc to cancel.</span>
              </div>
            ) : (
              <button type="button" className={styles.addBtn} onClick={() => setAdding(group)}>
                <PlusIcon />
                Add a point
              </button>
            )}
          </section>
        );
      })}
    </>
  );
}

export function ReviewSkeleton({ step, slow, onCancel }: { step: string; slow: boolean; onCancel: () => void }) {
  const stages = [
    { id: "01", title: "Engine A+ · 10k DB & Graph", desc: "Matching 110 domain benchmarks & hidden dependencies" },
    { id: "02", title: "Engine B · Adaption AI Web", desc: "Checking reference site structure (isolated to TBC)" },
    { id: "03", title: "Engine C · BriefVerifierNet", desc: "Verifying verbatim [start..end] offsets & Hinglish traps" },
    { id: "04", title: "Engine D · Feasibility Guard", desc: "Computing ML hours, timeline overload & budget floor" },
  ];
  return (
    <div aria-busy="true">
      <p className={styles.stepLine} role="status" aria-live="polite">
        <span className={styles.pulse} aria-hidden="true" />
        {step}
        {slow && (
          <>
            <span className={styles.slow}> {COPY.slow}</span>
            <button type="button" className="link-btn" onClick={onCancel}>
              Cancel
            </button>
          </>
        )}
      </p>
      <div className={styles.scanGrid} aria-hidden="true">
        {stages.map((st, idx) => (
          <div key={st.id} className={styles.scanNode} style={{ animationDelay: `${idx * 0.35}s` }}>
            <span className={styles.scanTag}>{st.id}</span>
            <div>
              <strong>{st.title}</strong>
              <p>{st.desc}</p>
            </div>
          </div>
        ))}
      </div>
      {GROUPS.map((group, i) => (
        <section key={group} className={styles.group}>
          <h3 className={styles.groupTitle}>{GROUP_NAMES[group]}</h3>
          {Array.from({ length: i % 2 === 0 ? 2 : 1 }, (_, j) => (
            <div key={j} className={styles.skelRow} aria-hidden="true">
              <span className={styles.skel} style={{ width: 96 }} />
              <span className={styles.skel} style={{ width: `${55 + ((i + j) % 3) * 12}%` }} />
            </div>
          ))}
        </section>
      ))}
    </div>
  );
}
