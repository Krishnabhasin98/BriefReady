"use client";

import { useState } from "react";
import { COPY, LABEL_NAMES, PRIORITY_NAMES } from "@/lib/strings";
import {
  openQuestions,
  pointsForQuestion,
  type Workspace,
  type WorkspaceAction,
  type WorkspaceQuestion,
} from "@/lib/workspace";
import { CrossIcon, InlineEdit, PencilIcon, PlusIcon } from "./bits";
import { FollowUpComposer } from "./FollowUpComposer";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  dispatch: (action: WorkspaceAction) => void;
  onDeleteQuestion: (q: WorkspaceQuestion) => void;
  onCopied: (message: string) => void;
}

export function QuestionsTab({ ws, dispatch, onDeleteQuestion, onCopied }: Props) {
  const [editing, setEditing] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const questions = openQuestions(ws);

  const copyOne = async (q: WorkspaceQuestion) => {
    try {
      await navigator.clipboard.writeText(q.text);
      setCopiedId(q.id);
      onCopied("Question copied.");
      setTimeout(() => setCopiedId((id) => (id === q.id ? null : id)), 2000);
    } catch {
      onCopied("Your browser blocked copying. Select the question and press Ctrl+C.");
    }
  };

  return (
    <>
      <p className={styles.intro}>{COPY.questionsIntro}</p>
      <FollowUpComposer ws={ws} onCopied={onCopied} />
      {questions.length === 0 && <p className={styles.calm}>{COPY.noQuestions}</p>}
      <ol className={styles.questions}>
        {questions.map((q, i) => {
          const settles = pointsForQuestion(ws, q);
          return (
            <li key={q.id} className={styles.question}>
              <span className={`${styles.qNum} num`}>{i + 1}</span>
              <div>
                {editing === q.id ? (
                  <InlineEdit
                    initial={q.text}
                    label={`Edit question ${i + 1}`}
                    multiline
                    onSave={(text) => {
                      dispatch({ type: "editQuestion", id: q.id, text });
                      setEditing(null);
                    }}
                    onCancel={() => setEditing(null)}
                  />
                ) : (
                  <button type="button" className={`${styles.textBtn} ${styles.qText}`} onClick={() => setEditing(q.id)}>
                    {q.text}
                  </button>
                )}
                <p className={styles.settles}>
                  {settles.length > 0
                    ? `Settles: ${settles.map((p) => `${p.text} (${LABEL_NAMES[p.label]})`).join(", ")}`
                    : "Added by you"}
                  {q.edited && q.source === "ai" && " · Edited by you"}
                </p>
              </div>
              <div className={styles.qSide}>
                <span className={styles.priority} data-priority={q.priority}>
                  {PRIORITY_NAMES[q.priority]}
                </span>
                <span className={styles.qActions}>
                  <button type="button" className="link-btn" onClick={() => copyOne(q)}>
                    {copiedId === q.id ? "Copied" : "Copy"}
                  </button>
                  <button type="button" className={styles.iconBtn} aria-label={`Edit question ${i + 1}`} onClick={() => setEditing(q.id)}>
                    <PencilIcon />
                  </button>
                  <button type="button" className={styles.iconBtn} aria-label={`Delete question ${i + 1}`} onClick={() => onDeleteQuestion(q)}>
                    <CrossIcon />
                  </button>
                </span>
              </div>
            </li>
          );
        })}
      </ol>
      {adding ? (
        <div className={styles.addRow}>
          <InlineEdit
            initial=""
            label="New question"
            multiline
            onSave={(text) => {
              dispatch({ type: "addQuestion", text });
              setAdding(false);
            }}
            onCancel={() => setAdding(false)}
          />
        </div>
      ) : (
        <button type="button" className={styles.addBtn} onClick={() => setAdding(true)}>
          <PlusIcon />
          Add a question
        </button>
      )}
    </>
  );
}
