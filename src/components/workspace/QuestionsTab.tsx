"use client";

import { useState } from "react";
import { COPY, LABEL_NAMES, PRIORITY_NAMES } from "@/lib/strings";
import {
  countByLabel,
  openQuestions,
  pointsForQuestion,
  type Workspace,
  type WorkspaceAction,
  type WorkspaceQuestion,
} from "@/lib/workspace";
import { CrossIcon, InlineEdit, PencilIcon, PlusIcon } from "./bits";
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
  const [tone, setTone] = useState<"warm" | "formal">("warm");
  const [channel, setChannel] = useState<"whatsapp" | "email">("whatsapp");
  const questions = openQuestions(ws);
  const counts = countByLabel(ws);
  const confirmedSample = ws.points
    .filter((p) => p.label === "confirmed")
    .slice(0, 3)
    .map((p) => p.text);
  const feas = ws.insights?.feasibilitySummary ?? null;

  const priorityQs = questions.slice(0, 5);
  const introLine =
    tone === "warm"
      ? "Hi! Thanks for sending your project brief — really excited to work on this with you."
      : "Hello, thank you for sharing your requirements. Before we lock milestones and pricing, please confirm the scope items below.";
  const lockedLine =
    confirmedSample.length > 0
      ? `What we've already locked from your note (${counts.confirmed} items): ${confirmedSample.join(", ")}.`
      : `We reviewed your initial request (${counts.missing} details still need written sign-off).`;
  const feasLine =
    feas && feas.conflicts.length > 0
      ? `\nNote on schedule/budget: ${feas.conflicts[0].mitigation}`
      : "";
  const qLines =
    priorityQs.length > 0
      ? priorityQs
          .map((q, idx) =>
            channel === "whatsapp"
              ? `${idx + 1}. *${q.text}*`
              : `${idx + 1}. ${q.text}`,
          )
          .join("\n")
      : "No open questions left — ready for kickoff once confirmed!";
  const closingLine =
    tone === "warm"
      ? "Once you reply on these, I can share a fixed milestone plan right away!"
      : "Kindly confirm in writing so we can finalize the Statement of Work and sprint schedule.";

  const composedMessage = `${introLine}\n\n${lockedLine}${feasLine}\n\nQuick things to confirm:\n${qLines}\n\n${closingLine}`;
  const mailHref = `mailto:?subject=${encodeURIComponent(
    `Quick scope questions — ${ws.insights?.title ?? "Project Brief"}`,
  )}&body=${encodeURIComponent(composedMessage)}`;
  const whatsappHref = `https://wa.me/?text=${encodeURIComponent(composedMessage)}`;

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

      {/* Post-Round 2 Addition: Multi-Channel Client Follow-Up Composer */}
      <section className={styles.composerBox} aria-label="Client Follow-Up Composer for WhatsApp and Email">
        <div className={styles.composerHead}>
          <div>
            <span className={styles.composerKicker}>CLIENT FOLLOW-UP COMPOSER</span>
            <h3 className={styles.composerTitle}>Ready-to-Send Clarifications ({channel === "whatsapp" ? "WhatsApp / Slack" : "Email"})</h3>
          </div>
          <div className={styles.composerSwitches}>
            <div className={styles.switchGroup} role="group" aria-label="Tone">
              <button type="button" className={styles.switchBtn} data-on={tone === "warm" || undefined} onClick={() => setTone("warm")}>
                Warm Freelancer
              </button>
              <button type="button" className={styles.switchBtn} data-on={tone === "formal" || undefined} onClick={() => setTone("formal")}>
                Formal SOW
              </button>
            </div>
            <div className={styles.switchGroup} role="group" aria-label="Channel">
              <button type="button" className={styles.switchBtn} data-on={channel === "whatsapp" || undefined} onClick={() => setChannel("whatsapp")}>
                WhatsApp
              </button>
              <button type="button" className={styles.switchBtn} data-on={channel === "email" || undefined} onClick={() => setChannel("email")}>
                Email
              </button>
            </div>
          </div>
        </div>
        <pre className={styles.composerPreview}>{composedMessage}</pre>
        <div className={styles.askActions}>
          <button
            type="button"
            className="btn btn-primary"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(composedMessage);
                onCopied("Polite client follow-up message copied.");
              } catch {
                onCopied("Follow-up preview ready above.");
              }
            }}
          >
            Copy Follow-Up Message
          </button>
          <a href={whatsappHref} target="_blank" rel="noreferrer" className="btn">
            Open WhatsApp ↗
          </a>
          <a href={mailHref} className="btn">
            Open Mail App ↗
          </a>
        </div>
      </section>
    </>
  );
}
