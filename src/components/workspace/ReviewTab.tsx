"use client";

import { useState } from "react";
import { GROUPS, type Group, type Label } from "@/lib/contract";
import { COPY, GROUP_NAMES } from "@/lib/strings";
import { countByLabel, openQuestions, pointsInGroup, type Workspace, type WorkspaceAction, type WorkspacePoint } from "@/lib/workspace";
import { InlineEdit, PlusIcon } from "./bits";
import { PointRow } from "./PointRow";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  dispatch: (action: WorkspaceAction) => void;
  activePointId: string | null;
  onActivate: (id: string | null) => void;
  onDeletePoint: (point: WorkspacePoint) => void;
  onShowQuestions: () => void;
  onEditText: () => void;
}

export function ReviewTab({ ws, dispatch, activePointId, onActivate, onDeletePoint, onShowQuestions, onEditText }: Props) {
  const [adding, setAdding] = useState<Group | null>(null);
  const [notARequestDismissed, setNotARequestDismissed] = useState(false);
  const counts = countByLabel(ws);
  const blocking = openQuestions(ws).filter((q) => q.priority === "blocking").length;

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
          <h2 className={styles.verdictTitle}>{blocking > 0 ? "Not ready to quote yet" : "No blocking questions left"}</h2>
          <p className={styles.verdictText}>
            {blocking > 0
              ? `${counts.confirmed} of ${ws.points.length} points are confirmed. ${blocking === 1 ? "One blocking question settles" : `${blocking} blocking questions settle`} what's still open.`
              : "Check the brief, then send any remaining questions."}
          </p>
        </div>
        {blocking > 0 && (
          <button type="button" className="btn" onClick={onShowQuestions}>
            See the {blocking} blocking question{blocking === 1 ? "" : "s"}
          </button>
        )}
      </div>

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
