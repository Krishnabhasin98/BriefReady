"use client";

import { useEffect, useReducer, useRef, useState } from "react";
import { analyse } from "@/lib/api";
import { checkHealth, type ServerHealth } from "@/lib/server";
import type { ProjectType } from "@/lib/contract";
import { nextExample } from "@/lib/examples";
import { clearDraft, loadDraft, saveDraft, type Draft } from "@/lib/storage";
import { COPY, LOADING_STEPS } from "@/lib/strings";
import { fromResponse, workspaceReducer, type Workspace, type WorkspaceAction } from "@/lib/workspace";
import { PasteScreen } from "./PasteScreen";
import { WorkspaceView, type AnalyseStatus } from "./workspace/WorkspaceView";
import styles from "./paste.module.css";

type AppAction = WorkspaceAction | { type: "load"; ws: Workspace } | { type: "clear" };

function appReducer(state: Workspace | null, action: AppAction): Workspace | null {
  if (action.type === "load") return action.ws;
  if (action.type === "clear") return null;
  return state ? workspaceReducer(state, action) : state;
}

const STEP_MS = 1800;
const SLOW_MS = 15000;

export function App() {
  const [hydrated, setHydrated] = useState(false);
  const [screen, setScreen] = useState<"paste" | "workspace">("paste");
  const [text, setText] = useState("");
  const [projectType, setProjectType] = useState<ProjectType>("website");
  const [specs, setSpecs] = useState("");
  const [referenceUrl, setReferenceUrl] = useState("");
  const [ws, dispatch] = useReducer(appReducer, null);
  const [status, setStatus] = useState<AnalyseStatus>({ kind: "ready" });
  const [restorable, setRestorable] = useState<Draft | null>(null);
  const [offline, setOffline] = useState(false);
  const [analysedText, setAnalysedText] = useState("");
  const [server, setServer] = useState<ServerHealth | null>(null);
  const [mockMode, setMockMode] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  // Is the team's Python server running? Decides the status bar; analyse() re-checks on its own.
  useEffect(() => {
    let live = true;
    checkHealth().then((h) => live && setServer(h));
    return () => {
      live = false;
    };
  }, []);

  // Read the browser draft once, after hydration (localStorage is not available on the server).
  useEffect(() => {
    const draft = loadDraft();
    /* eslint-disable react-hooks/set-state-in-effect -- one-time sync from localStorage after mount */
    if (draft) {
      setText(draft.text);
      setProjectType(draft.projectType);
      if (draft.workspace) setRestorable(draft);
    }
    setOffline(!navigator.onLine);
    setMockMode(new URLSearchParams(window.location.search).has("mock"));
    setHydrated(true);
    /* eslint-enable react-hooks/set-state-in-effect */
    const on = () => setOffline(false);
    const off = () => setOffline(true);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);

  // Keep the draft in this browser. Skipped while an older draft is waiting for "Open it or start fresh".
  useEffect(() => {
    if (!hydrated || restorable) return;
    if (!text && !ws) return;
    saveDraft({ text, projectType, workspace: ws });
  }, [hydrated, restorable, text, projectType, ws]);

  // Step line while loading, plus the slow notice after 15 s.
  const loading = status.kind === "loading";
  useEffect(() => {
    if (!loading) return;
    let i = 0;
    const step = setInterval(() => {
      i = Math.min(i + 1, LOADING_STEPS.length - 1);
      setStatus((s) => (s.kind === "loading" ? { ...s, step: LOADING_STEPS[i] } : s));
    }, STEP_MS);
    const slow = setTimeout(() => setStatus((s) => (s.kind === "loading" ? { ...s, slow: true } : s)), SLOW_MS);
    return () => {
      clearInterval(step);
      clearTimeout(slow);
    };
  }, [loading]);

  // Rate-limit countdown.
  const retryIn = status.kind === "error" ? status.retryIn : 0;
  useEffect(() => {
    if (retryIn <= 0) return;
    const t = setTimeout(
      () => setStatus((s) => (s.kind === "error" ? { ...s, retryIn: s.retryIn - 1 } : s)),
      1000,
    );
    return () => clearTimeout(t);
  }, [retryIn]);

  const run = async (requestText: string) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setRestorable(null);
    setAnalysedText(requestText);
    dispatch({ type: "clear" });
    setScreen("workspace");
    window.scrollTo(0, 0);
    setStatus({ kind: "loading", step: LOADING_STEPS[0], slow: false });

    const result = await analyse({ text: requestText, projectType, userSpecifications: specs, referenceUrl }, controller.signal);
    if (controller.signal.aborted) return;
    if (result.ok) {
      dispatch({ type: "load", ws: fromResponse(result.data, result.insights) });
      setServer((s) => (result.insights?.engine === "server" ? { ...(s ?? { verifierLoaded: false, verifierAccuracy: 0, webDiscoveryConfigured: false }), online: true } : s));
      setStatus({ kind: "ready" });
    } else {
      setStatus({ kind: "error", error: result.error, retryIn: result.error.retryAfter ?? 0 });
    }
  };

  const backToPaste = () => {
    abortRef.current?.abort();
    setStatus({ kind: "ready" });
    setScreen("paste");
  };

  return (
    <>
      {mockMode ? (
        <div className={styles.mockBar}>{COPY.mockBanner}</div>
      ) : (
        server && !server.online && <div className={styles.mockBar}>{COPY.serverOffline}</div>
      )}
      {screen === "paste" ? (
        <PasteScreen
          text={text}
          projectType={projectType}
          onTextChange={setText}
          onProjectTypeChange={setProjectType}
          specs={specs}
          referenceUrl={referenceUrl}
          onSpecsChange={setSpecs}
          onReferenceUrlChange={setReferenceUrl}
          onAnalyse={() => run(text)}
          onExample={() => {
            const example = nextExample(text);
            setText(example.text);
            setProjectType(example.projectType);
          }}
          restorable={restorable !== null}
          onRestore={() => {
            if (!restorable?.workspace) return;
            dispatch({ type: "load", ws: restorable.workspace });
            setAnalysedText(restorable.workspace.request);
            setRestorable(null);
            setStatus({ kind: "ready" });
            setScreen("workspace");
          }}
          onDiscard={() => {
            clearDraft();
            setRestorable(null);
            setText("");
          }}
        />
      ) : (
        <WorkspaceView
          request={analysedText}
          ws={ws}
          dispatch={dispatch}
          status={status}
          offline={offline}
          onRetry={() => run(analysedText)}
          server={server}
          onReplace={(next) => dispatch({ type: "load", ws: next })}
          onHome={() => {
            if (ws && status.kind === "ready") {
              setRestorable({ text, projectType, workspace: ws, savedAt: new Date().toISOString() });
            }
            backToPaste();
            window.scrollTo(0, 0);
          }}
          onCancel={backToPaste}
          onEditText={() => {
            dispatch({ type: "clear" });
            backToPaste();
          }}
          onNewRequest={() => {
            dispatch({ type: "clear" });
            clearDraft();
            setText("");
            backToPaste();
          }}
        />
      )}
    </>
  );
}
