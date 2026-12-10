"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { ApiErrorBody } from "@/lib/contract";
import { formatBrief, formatQuestions, formatReview } from "@/lib/format";
import {
  buildOfflineRecommendationPlan,
  calculateCostEstimate,
  createInitialEstimatorInputs,
  formatMoney,
  formatQuoteSummaryMarkdown,
  type EstimatorInputs,
  type RecommendationPlan,
} from "@/lib/planner";
import { buildReportMarkdown } from "@/lib/report";
import { exportWorkspacePdf, type ServerHealth } from "@/lib/server";
import { COPY } from "@/lib/strings";
import { countByLabel, type Workspace, type WorkspaceAction, type WorkspacePoint, type WorkspaceQuestion } from "@/lib/workspace";
import { BriefTab } from "./BriefTab";
import { CopyControl } from "./bits";
import { OriginalRequest } from "./OriginalRequest";
import { PlannerTab } from "./PlannerTab";
import { QuestionsTab } from "./QuestionsTab";
import { ReviewSkeleton, ReviewTab } from "./ReviewTab";
import { VerdictTab } from "./VerdictTab";
import styles from "./workspace.module.css";

export type AnalyseStatus =
  | { kind: "loading"; step: string; slow: boolean }
  | { kind: "error"; error: ApiErrorBody; retryIn: number }
  | { kind: "ready" };

type Tab = "review" | "brief" | "questions" | "verdict" | "planner";
const TABS: { id: Tab; name: string }[] = [
  { id: "review", name: "Review" },
  { id: "brief", name: "Brief" },
  { id: "questions", name: "Questions" },
  { id: "verdict", name: "Verdict" },
  { id: "planner", name: "Recommend & Cost" },
];
const COPY_WHAT: Record<Tab, string> = {
  review: "Review",
  brief: "Brief",
  questions: "Questions",
  verdict: "Report",
  planner: "Quote",
};

const UNDO_MS = 6000;

interface Props {
  request: string;
  ws: Workspace | null;
  dispatch: (action: WorkspaceAction) => void;
  status: AnalyseStatus;
  offline: boolean;
  onRetry: () => void;
  onCancel: () => void;
  onNewRequest: () => void;
  onEditText: () => void;
  server: ServerHealth | null;
  onReplace: (ws: Workspace) => void;
  /** Back to the landing page; the review stays available to reopen. */
  onHome: () => void;
}

interface Toast {
  message: string;
  undo?: () => void;
  key: number;
}

export function WorkspaceView(props: Props) {
  const { ws, status, dispatch } = props;
  const [tab, setTab] = useState<Tab>("review");
  const [activePointId, setActivePointId] = useState<string | null>(null);
  const [showOriginal, setShowOriginal] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const [pdfBusy, setPdfBusy] = useState(false);
  const [planState, setPlanState] = useState<{ request: string; plan: RecommendationPlan } | null>(null);
  const [inputsState, setInputsState] = useState<{ request: string; inputs: EstimatorInputs } | null>(null);

  const activePlanForReq = ws && planState?.request === ws.request ? planState.plan : null;
  const activeInputsForReq = ws && inputsState?.request === ws.request ? inputsState.inputs : null;

  const handleExportPdf = async () => {
    if (!ws || pdfBusy) return;
    setPdfBusy(true);
    const curPlan = activePlanForReq ?? buildOfflineRecommendationPlan(ws);
    const curInputs =
      activeInputsForReq ?? createInitialEstimatorInputs(curPlan.estimatorSeed, curPlan.recommendedPathId, "INR");
    const chosen = curPlan.paths.find((p) => p.id === curInputs.pathId) ?? curPlan.paths[0];
    const calc = calculateCostEstimate(curInputs, chosen);

    const res = await exportWorkspacePdf(ws, {
      pathName: chosen.name,
      stack: chosen.recommendedStack,
      currency: curInputs.currency,
      quoteRange: `${formatMoney(calc.totalMinCost, curInputs.currency)} - ${formatMoney(calc.totalMaxCost, curInputs.currency)}`,
      recommendedQuote: formatMoney(calc.recommendedQuote, curInputs.currency),
      effortHours: `${calc.totalHoursLow}-${calc.totalHoursHigh} hrs`,
      estimatedWeeks: calc.estimatedWeeks,
      guidance: curPlan.primaryGuidance,
      milestones: calc.milestones.map((m) => `${m.label}: ${formatMoney(m.amount, curInputs.currency)}`),
    });
    setPdfBusy(false);
    notify(
      res.via === "server"
        ? "Branded Triple-Verification PDF downloaded."
        : "PDF report downloaded (browser fallback).",
    );
  };

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), UNDO_MS);
    return () => clearTimeout(t);
  }, [toast]);

  const notify = (message: string, undo?: () => void) => {
    setToast({ message, undo, key: Date.now() });
    setAnnouncement(message);
  };

  const deletePoint = (point: WorkspacePoint) => {
    if (!ws) return;
    const index = ws.points.findIndex((p) => p.id === point.id);
    dispatch({ type: "delete", id: point.id });
    notify(`Deleted "${point.text}".`, () => dispatch({ type: "restore", point, index }));
  };

  const deleteQuestion = (question: WorkspaceQuestion) => {
    if (!ws) return;
    const index = ws.questions.findIndex((q) => q.id === question.id);
    dispatch({ type: "deleteQuestion", id: question.id });
    notify("Question deleted.", () => dispatch({ type: "restoreQuestion", question, index }));
  };

  const counts = ws ? countByLabel(ws) : null;
  const ready = status.kind === "ready" && ws !== null;
  const copyWhat = COPY_WHAT[tab];
  const copyText = (format: "text" | "markdown") => {
    if (!ws) return "";
    if (tab === "planner") {
      const p = activePlanForReq ?? buildOfflineRecommendationPlan(ws);
      const i = activeInputsForReq ?? createInitialEstimatorInputs(p.estimatorSeed, p.recommendedPathId, "INR");
      const chosen = p.paths.find((item) => item.id === i.pathId) ?? p.paths[0];
      return formatQuoteSummaryMarkdown(ws, p, i, calculateCostEstimate(i, chosen));
    }
    if (tab === "verdict") return buildReportMarkdown(ws);
    if (tab === "brief") return formatBrief(ws, format);
    if (tab === "questions") return formatQuestions(ws, format);
    return formatReview(ws, format);
  };

  return (
    <div className={styles.page}>
      <header className={styles.topbar}>
        <div className={styles.topbarInner}>
          <Link
            href="/"
            className={styles.brand}
            onClick={(e) => {
              e.preventDefault();
              props.onHome();
            }}
          >
            BriefReady
          </Link>
          <nav className={styles.tabs} aria-label="Workspace">
            <div role="tablist" className={styles.tabList}>
              {TABS.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  role="tab"
                  id={`tab-${t.id}`}
                  aria-selected={tab === t.id}
                  aria-controls="workspace-panel"
                  className={styles.tab}
                  onClick={() => setTab(t.id)}
                >
                  {t.name}
                </button>
              ))}
            </div>
          </nav>
          {counts && (
            <div className={`${styles.counts} num`}>
              <span>
                <b className="ink-confirmed">{counts.confirmed}</b> confirmed
              </span>
              <span>
                <b className="ink-unclear">{counts.unclear}</b> unclear
              </span>
              <span>
                <b className="ink-missing">{counts.missing}</b> missing
              </span>
            </div>
          )}
          <div className={styles.topActions}>
            <button type="button" className="btn" onClick={props.onNewRequest}>
              New request
            </button>
            {ready && <CopyControl what={copyWhat} getText={copyText} onCopied={(m) => setAnnouncement(m)} />}
            {ready && ws && (
              <button
                type="button"
                className={`btn ${styles.exportPdfBtn}`}
                onClick={handleExportPdf}
                disabled={pdfBusy}
                aria-label="Export branded PDF report"
              >
                <svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
                  <path d="M8 2v8M4.5 6.5L8 10l3.5-3.5M3 13.5h10" />
                </svg>
                {pdfBusy ? "Exporting PDF…" : "Export PDF"}
              </button>
            )}
          </div>
        </div>
      </header>

      {props.offline && (
        <div className={styles.offline} role="status">
          {COPY.offline}
        </div>
      )}

      <button
        type="button"
        className={styles.showOriginal}
        aria-expanded={showOriginal}
        onClick={() => setShowOriginal((s) => !s)}
      >
        {showOriginal ? "Hide original" : "Show original"}
      </button>

      <main className={styles.main}>
        <aside className={styles.left} data-open={showOriginal || undefined} aria-label="Original request">
          <OriginalRequest
            request={ws?.request ?? props.request}
            points={ws?.points ?? []}
            vagueWords={ws?.vagueWords ?? []}
            activePointId={activePointId}
            onActivate={setActivePointId}
          />
        </aside>

        <section id="workspace-panel" role="tabpanel" aria-labelledby={`tab-${tab}`} className={styles.right}>
          {status.kind === "loading" && (
            <ReviewSkeleton step={status.step} slow={status.slow} onCancel={props.onCancel} />
          )}
          {status.kind === "error" && (
            <div className={styles.errorBanner} role="alert">
              <p>
                <strong>{status.error.message}</strong> Your pasted text is safe.
              </p>
              <div className={styles.askActions}>
                {status.error.retryable && (
                  <button type="button" className="btn btn-primary" disabled={status.retryIn > 0} onClick={props.onRetry}>
                    {status.retryIn > 0 ? `Retry in ${status.retryIn}s` : "Retry"}
                  </button>
                )}
                <button type="button" className="btn" onClick={props.onEditText}>
                  Edit text
                </button>
              </div>
            </div>
          )}
          {ready && ws && tab === "review" && (
            <ReviewTab
              ws={ws}
              dispatch={dispatch}
              activePointId={activePointId}
              onActivate={setActivePointId}
              onDeletePoint={deletePoint}
              onShowQuestions={() => setTab("questions")}
              onEditText={props.onEditText}
            />
          )}
          {ready && ws && tab === "brief" && <BriefTab ws={ws} onShowQuestions={() => setTab("questions")} />}
          {ready && ws && tab === "questions" && (
            <QuestionsTab ws={ws} dispatch={dispatch} onDeleteQuestion={deleteQuestion} onCopied={setAnnouncement} />
          )}
          {ready && ws && tab === "verdict" && (
            <VerdictTab
              ws={ws}
              dispatch={dispatch}
              server={props.server}
              onRecheckResult={props.onReplace}
              onAnnounce={setAnnouncement}
              onOpenPlanner={() => setTab("planner")}
            />
          )}
          {ready && ws && tab === "planner" && (
            <PlannerTab
              ws={ws}
              server={props.server}
              plan={activePlanForReq}
              inputs={activeInputsForReq}
              onPlanChange={(nextPlan) => setPlanState({ request: ws.request, plan: nextPlan })}
              onInputsChange={(nextInputs) => setInputsState({ request: ws.request, inputs: nextInputs })}
              onShowQuestions={() => setTab("questions")}
              onAnnounce={setAnnouncement}
            />
          )}
        </section>
      </main>

      <footer className={styles.partnerFooter} aria-label="Triple Verification Engine and hackathon partners">
        <div className={styles.partnerInner}>
          <div className={styles.partnerMeta}>
            <span className={styles.triplePill}>TRIPLE VERIFICATION ENGINE</span>
            <span className={styles.partnerDesc}>
              Engine A DB · Engine B Adaption AI · Engine C DL Verifier
            </span>
          </div>
          <div className={styles.partnerLogos}>
            <span className={styles.brandBadge}>
              <span className={styles.badgeCaption}>Powered by</span>
              <Image src="/brand/adaption-logo.png" alt="Adaption AI" width={78} height={27} unoptimized />
            </span>
            <span className={styles.brandBadge}>
              <Image src="/brand/wecoders-logo.png" alt="WeCode Coders" width={38} height={26} unoptimized />
              <span className={styles.badgeCaption}>CodeEncoders</span>
            </span>
            <span className={`${styles.brandBadge} ${styles.codeArceusBadge}`}>
              <Image src="/brand/codearceus-logo.png" alt="CodeArceus" width={29} height={30} unoptimized />
              <span className={styles.arceusMeta}>
                <span className={styles.arceusKicker}>Made by</span>
                <strong className={styles.arceusName}>CodeArceus</strong>
              </span>
            </span>
          </div>
        </div>
      </footer>

      {toast && (
        <div key={toast.key} className={styles.toast} role="status">
          <span>{toast.message}</span>
          {toast.undo && (
            <button
              type="button"
              className={styles.toastUndo}
              onClick={() => {
                toast.undo?.();
                setToast(null);
                setAnnouncement("Restored.");
              }}
            >
              Undo
            </button>
          )}
        </div>
      )}

      <div className="visually-hidden" aria-live="polite">
        {announcement}
      </div>
    </div>
  );
}
