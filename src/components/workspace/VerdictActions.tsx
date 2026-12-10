"use client";

import { useState } from "react";
import type { Insights } from "@/lib/adapter";
import { fromServerAnalysis } from "@/lib/api";
import { buildReportMarkdown } from "@/lib/report";
import { exportWorkspacePdf, saveBlob, sendFeedback, serverReanalyse, type ServerHealth } from "@/lib/server";
import { countByLabel, fromResponse, type Workspace } from "@/lib/workspace";
import v from "./verdict.module.css";
import styles from "./workspace.module.css";

interface Props {
  ws: Workspace;
  ins: Insights;
  server: ServerHealth | null;
  onRecheckResult: (ws: Workspace) => void;
  onAnnounce: (message: string) => void;
}

const SERVER_NEEDED = "Needs the Python server, which is offline.";

function slug(title: string): string {
  return title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "briefready-report";
}

export function VerdictActions({ ws, ins, server, onRecheckResult, onAnnounce }: Props) {
  const online = server?.online === true;
  const [busy, setBusy] = useState<"pdf" | "recheck" | "feedback" | null>(null);
  const [note, setNote] = useState("");
  const [rating, setRating] = useState(0);
  const [approved, setApproved] = useState<boolean | null>(null);
  const [feedbackNote, setFeedbackNote] = useState("");
  const [message, setMessage] = useState("");

  const say = (m: string) => {
    setMessage(m);
    onAnnounce(m);
  };

  const downloadMarkdown = () => {
    saveBlob(new Blob([buildReportMarkdown(ws)], { type: "text/markdown" }), `${slug(ins.title)}.md`);
    say("Report downloaded as Markdown.");
  };

  const pdf = async () => {
    setBusy("pdf");
    const res = await exportWorkspacePdf(ws);
    setBusy(null);
    say(
      res.via === "server"
        ? "Branded Triple-Verification PDF downloaded."
        : "Branded PDF downloaded (browser offline builder).",
    );
  };

  const recheck = async () => {
    setBusy("recheck");
    const kept = new Set(ws.points.map((p) => p.id));
    const result = await serverReanalyse({
      originalRequest: ws.request,
      userSpecifications: ins.userSpecifications,
      objectionNote: note.trim(),
      clarifications: ws.points
        .filter((p) => p.confirmedByUser || (p.edited && p.source !== "user"))
        .map((p) => ({ finding_id: p.id, answer: p.text })),
      dismissedIds: ins.analysis.findings.map((f) => f.id).filter((id) => !kept.has(id)),
      referenceUrl: ins.referenceUrl,
    });
    setBusy(null);
    if (!result) return say("The re-check didn't come back. Your review is unchanged.");
    const converted = fromServerAnalysis(result, ws.projectType, {
      userSpecifications: ins.userSpecifications,
      referenceUrl: ins.referenceUrl,
    });
    if (!converted.ok) return say("The re-check failed the quote check, so it wasn't applied.");
    setNote("");
    onRecheckResult(fromResponse(converted.data, converted.insights));
    say("Re-checked. The review now includes your note.");
  };

  const feedback = async () => {
    if (rating === 0 || approved === null) return;
    setBusy("feedback");
    const counts = countByLabel(ws);
    const stats = await sendFeedback({
      requestCategory: ins.domain?.matchedCategory ?? "General",
      clarityScore: ins.clarityScore,
      approved,
      rating,
      note: feedbackNote.trim(),
      manualEdits: ws.points.filter((p) => p.edited).length,
      counts,
    });
    setBusy(null);
    say(stats ? `Thanks. ${stats.totalReviews} reviews rated so far, average ${stats.avgRating.toFixed(1)} of 5.` : "Feedback wasn't sent. Try again in a moment.");
  };

  return (
    <>
      <section className={v.section}>
        <h3 className={styles.subTitle}>Export</h3>
        <div className={styles.askActions}>
          <button type="button" className="btn btn-primary" onClick={pdf} disabled={busy === "pdf"}>
            {busy === "pdf" ? "Building PDF…" : "Download PDF report"}
          </button>
          <button type="button" className="btn" onClick={downloadMarkdown}>
            Download report (.md)
          </button>
        </div>
        <p className={v.hint}>
          {online
            ? "Generates the full branded Triple Verification Engine PDF with Adaption AI & WeCode Coders marks."
            : "Server is offline — Download PDF builds a portable client PDF report, or export Markdown."}
        </p>
      </section>

      <section className={v.section}>
        <h3 className={styles.subTitle}>Disagree? Re-check with a note</h3>
        <p className={v.hint}>
          Say what the review got wrong. Points you confirmed or edited, and points you deleted, are sent along.
        </p>
        <textarea
          className={v.textarea}
          rows={3}
          maxLength={4000}
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="For example: the client already sent the menu as a PDF."
          disabled={!online}
          aria-label="What the review got wrong"
        />
        <div className={styles.askActions}>
          <button type="button" className="btn" onClick={recheck} disabled={!online || busy === "recheck"}>
            {busy === "recheck" ? "Re-checking…" : "Re-check"}
          </button>
        </div>
        {!online && <p className={v.hint}>{SERVER_NEEDED} You can still edit every point in the Review tab.</p>}
      </section>

      <section className={v.section}>
        <h3 className={styles.subTitle}>Was this review right?</h3>
        <div className={v.feedbackRow} role="group" aria-label="Was this review accurate">
          <button type="button" className="btn" aria-pressed={approved === true} onClick={() => setApproved(true)} disabled={!online}>
            Yes, mostly
          </button>
          <button type="button" className="btn" aria-pressed={approved === false} onClick={() => setApproved(false)} disabled={!online}>
            It missed things
          </button>
          <span className={v.stars} role="radiogroup" aria-label="Rating out of 5">
            {[1, 2, 3, 4, 5].map((n) => (
              <button
                key={n}
                type="button"
                role="radio"
                aria-checked={rating === n}
                aria-label={`${n} of 5`}
                className={v.star}
                data-on={n <= rating || undefined}
                onClick={() => setRating(n)}
                disabled={!online}
              >
                ★
              </button>
            ))}
          </span>
        </div>
        <textarea
          className={v.textarea}
          rows={2}
          maxLength={2000}
          value={feedbackNote}
          onChange={(e) => setFeedbackNote(e.target.value)}
          placeholder="Optional: what should it have caught?"
          disabled={!online}
          aria-label="Feedback note"
        />
        <div className={styles.askActions}>
          <button type="button" className="btn" onClick={feedback} disabled={!online || rating === 0 || approved === null || busy === "feedback"}>
            Send feedback
          </button>
        </div>
        {!online && <p className={v.hint}>Feedback is stored by the Python server, which is offline.</p>}
      </section>

      <p className={v.message} role="status">
        {message}
      </p>
    </>
  );
}
