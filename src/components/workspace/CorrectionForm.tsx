"use client";

import { useState } from "react";
import type { BriefAnalysis } from "@/engine/types";
import { sendCorrection } from "@/lib/server";
import v from "./verdict.module.css";
import styles from "./workspace.module.css";

export function CorrectionForm({ analysis }: { analysis: BriefAnalysis }) {
  const [id, select] = useState("");
  const [evidence, setEvidence] = useState("");
  const [label, setLabel] = useState<"confirmed" | "unclear">("confirmed");
  const [reason, setReason] = useState("");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const options = analysis.findings.filter(f =>
    f.source === "quoted" && !f.dismissed && f.span && f.quote && f.quote.length <= 500 && f.status !== "missing");
  const selected = options.find(f => f.id === id);
  const quote = selected?.quote ?? evidence.trim();
  const corrected = selected ? (selected.status === "confirmed" ? "unclear" : "confirmed") : label;
  const validQuote = !!quote && analysis.originalRequest.includes(quote);

  async function submit() {
    if (!analysis.analysisId || !validQuote || !consent || !id || reason.trim().length < 3 || busy) return;
    setBusy(true);
    const result = await sendCorrection({
      request: analysis.originalRequest, analysis_id: analysis.analysisId, finding_id: id,
      quote, corrected, reason: reason.trim(), consent,
    });
    setMessage(result.message);
    setBusy(false);
    if (result.ok) {
      setConsent(false);
      setReason("");
      setEvidence("");
      select("");
    }
  }

  return (
    <section className={v.section}>
      <h3 className={styles.subTitle}>Suggest a correction</h3>
      <p className={v.hint}>Flag a wrong label or a missed phrase. A reviewer decides whether to use it for training.</p>
      <fieldset className={v.correction} disabled={busy}>
        <label>Finding
          <select className={v.textarea} value={id} onChange={e => {
            select(e.target.value); setConsent(false); setMessage(""); setReason(""); setEvidence("");
          }}>
            <option value="">Choose a finding</option>
            <option value="omitted">A phrase was missed</option>
            {options.map(f => <option key={f.id} value={f.id}>{f.status} · {f.quote}</option>)}
          </select>
        </label>
        {selected && <p className={v.change}>Change “{selected.quote}” from <strong>{selected.status}</strong> to <strong>{corrected}</strong>.</p>}
        {id === "omitted" && <>
          <label>Exact phrase from the client request
            <textarea className={v.textarea} rows={2} value={evidence} maxLength={500}
              onChange={e => setEvidence(e.target.value)} />
          </label>
          {evidence && !validQuote && <p role="alert">Copy the exact wording from the request.</p>}
          <label>Proposed label
            <select className={v.textarea} value={label} onChange={e => setLabel(e.target.value === "confirmed" ? "confirmed" : "unclear")}>
              <option value="confirmed">Confirmed</option><option value="unclear">Unclear</option>
            </select>
          </label>
        </>}
        {id && <>
          <label>Why should this change?
            <textarea className={v.textarea} rows={2} maxLength={500} value={reason} onChange={e => setReason(e.target.value)} />
          </label>
          <p className={v.hint}>Remove private details before sharing. The original request is included in full.</p>
          <label className={v.permission}>
            <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} />
            I have permission to share this request and correction for storage, review and model training.
          </label>
          <button type="button" className="btn" disabled={!consent || !validQuote || reason.trim().length < 3 || busy} onClick={submit}>
            {busy ? "Submitting…" : "Submit correction"}
          </button>
        </>}
      </fieldset>
      <p className={v.message} role="status">{message}</p>
    </section>
  );
}
