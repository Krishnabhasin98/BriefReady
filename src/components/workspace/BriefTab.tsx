"use client";

import { useState } from "react";
import { buildBrief, TO_BE_CONFIRMED } from "@/lib/brief";
import { COPY } from "@/lib/strings";
import type { Workspace } from "@/lib/workspace";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  onShowQuestions: () => void;
}

export function BriefTab({ ws, onShowQuestions }: Props) {
  const brief = buildBrief(ws);
  const [ticked, setTicked] = useState<Set<string>>(new Set());

  return (
    <>
      <p className={styles.intro}>{COPY.briefIntro}</p>
      <h2 className={styles.briefTitle}>{brief.title ?? "Project brief"}</h2>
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
