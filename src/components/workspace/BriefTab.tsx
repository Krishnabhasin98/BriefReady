"use client";

import { useState } from "react";
import { TO_BE_CONFIRMED } from "@/lib/brief";
import { computeBriefReadiness, downloadClientReceiptHtml } from "@/lib/deliverables";
import { COPY } from "@/lib/strings";
import type { Workspace } from "@/lib/workspace";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  onShowQuestions: () => void;
}

export function BriefTab({ ws, onShowQuestions }: Props) {
  const [ticked, setTicked] = useState<Set<string>>(new Set());
  const { brief, totalFields, resolvedCount, readinessPct } = computeBriefReadiness(ws, ticked);

  const downloadHtmlReceipt = () => {
    downloadClientReceiptHtml(ws, ticked);
  };

  return (
    <>
      <p className={styles.intro}>{COPY.briefIntro}</p>
      <div className={styles.briefHeaderBar}>
        <div>
          <h2 className={styles.briefTitle}>{brief.title ?? "Project brief"}</h2>
          <p className={styles.readinessText}>
            Live Scope Readiness: <strong className="num">{readinessPct}%</strong> ({resolvedCount}/{totalFields} items verified or ticked)
          </p>
        </div>
        <button type="button" className="btn" onClick={downloadHtmlReceipt}>
          Export Printable HTML Receipt
        </button>
      </div>
      <div className={styles.readinessBar} aria-hidden="true">
        <div className={styles.readinessFill} style={{ width: `${readinessPct}%` }} />
      </div>
      <dl className={styles.briefRows}>
        {brief.rows.map((row) => (
          <div key={row.checklistId} className={styles.briefRow}>
            <dt>{row.field}</dt>
            <dd data-open={row.value === null || undefined}>{row.value ?? TO_BE_CONFIRMED}</dd>
            <div className={styles.briefQ}>
              {row.questionNumber !== null && (
                <button type="button" className="link-btn" onClick={onShowQuestions}>
                  Question {row.questionNumber}
                </button>
              )}
            </div>
          </div>
        ))}
      </dl>

      {brief.alsoConfirmed.length > 0 && (
        <>
          <h3 className={styles.subTitle}>Also confirmed</h3>
          <ul className={styles.plainList}>
            {brief.alsoConfirmed.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </>
      )}

      {brief.checklist.length > 0 && (
        <>
          <h3 className={styles.subTitle}>Deliverables checklist</h3>
          {brief.checklist.map((item) => (
            <label key={item.text} className={styles.check} data-open={!item.confirmed || undefined}>
              <input
                type="checkbox"
                checked={ticked.has(item.text)}
                onChange={() =>
                  setTicked((prev) => {
                    const next = new Set(prev);
                    if (next.has(item.text)) next.delete(item.text);
                    else next.add(item.text);
                    return next;
                  })
                }
              />
              {item.confirmed ? item.text : `${item.text}: ${TO_BE_CONFIRMED.toLowerCase()}`}
            </label>
          ))}
        </>
      )}
    </>
  );
}
