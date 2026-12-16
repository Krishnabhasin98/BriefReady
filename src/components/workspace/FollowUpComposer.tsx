"use client";

import { useState } from "react";
import { buildClientFollowUp, type FollowUpChannel, type FollowUpTone } from "@/lib/deliverables";
import type { Workspace } from "@/lib/workspace";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  onCopied?: (message: string) => void;
  onShowQuestions?: () => void;
  compact?: boolean;
}

/**
 * Interactive WhatsApp/Email client follow-up message builder shared by Review and Questions tabs.
 */
export function FollowUpComposer({ ws, onCopied, onShowQuestions, compact }: Props) {
  const [tone, setTone] = useState<FollowUpTone>("warm");
  const [channel, setChannel] = useState<FollowUpChannel>("whatsapp");
  const [copiedHere, setCopiedHere] = useState(false);

  const { composedMessage, mailHref, whatsappHref } = buildClientFollowUp(ws, tone, channel);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(composedMessage);
      setCopiedHere(true);
      onCopied?.("Polite client follow-up message copied.");
      setTimeout(() => setCopiedHere(false), 2000);
    } catch {
      onCopied?.("Follow-up preview ready above.");
    }
  };

  return (
    <section
      className={compact ? `${styles.composerBox} ${styles.composerCompact}` : styles.composerBox}
      aria-label="Client Follow-Up Composer for WhatsApp and Email"
    >
      <div className={styles.composerHead}>
        <div>
          <span className={styles.composerKicker}>CLIENT FOLLOW-UP COMPOSER</span>
          <h3 className={styles.composerTitle}>
            Ready-to-Send Clarifications ({channel === "whatsapp" ? "WhatsApp / Slack" : "Email"})
          </h3>
        </div>
        <div className={styles.composerSwitches}>
          <div className={styles.switchGroup} role="group" aria-label="Tone">
            <button
              type="button"
              className={styles.switchBtn}
              data-on={tone === "warm" || undefined}
              onClick={() => setTone("warm")}
            >
              Warm Freelancer
            </button>
            <button
              type="button"
              className={styles.switchBtn}
              data-on={tone === "formal" || undefined}
              onClick={() => setTone("formal")}
            >
              Formal SOW
            </button>
          </div>
          <div className={styles.switchGroup} role="group" aria-label="Channel">
            <button
              type="button"
              className={styles.switchBtn}
              data-on={channel === "whatsapp" || undefined}
              onClick={() => setChannel("whatsapp")}
            >
              WhatsApp
            </button>
            <button
              type="button"
              className={styles.switchBtn}
              data-on={channel === "email" || undefined}
              onClick={() => setChannel("email")}
            >
              Email
            </button>
          </div>
        </div>
      </div>

      <pre className={compact ? `${styles.composerPreview} ${styles.composerPreviewCompact}` : styles.composerPreview}>
        {composedMessage}
      </pre>

      <div className={styles.askActions}>
        <button type="button" className="btn btn-primary" onClick={handleCopy}>
          {copiedHere ? "Copied Follow-Up ✓" : "Copy Follow-Up Message"}
        </button>
        <a href={whatsappHref} target="_blank" rel="noreferrer" className="btn">
          Open WhatsApp ↗
        </a>
        <a href={mailHref} className="btn">
          Open Mail App ↗
        </a>
        {onShowQuestions && (
          <button type="button" className="link-btn" onClick={onShowQuestions}>
            Edit all questions →
          </button>
        )}
      </div>
    </section>
  );
}
