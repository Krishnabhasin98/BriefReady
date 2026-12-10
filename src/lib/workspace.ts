/**
 * Workspace state: the analysis result plus the user's edits.
 *
 * Pure functions only, so every rule here is unit-tested. The UI holds this
 * in a useReducer and saves it to localStorage (lib/storage.ts).
 *
 * Rules from the frontend spec that live here:
 * - A point can only become Confirmed with a quote, or when the user says
 *   "Confirmed by me". Nothing is Confirmed on the AI's word alone.
 * - Every human change sets `edited`, and points the user adds get
 *   source "user", so the UI can always show who wrote what.
 * - New points start as Missing.
 */
import type {
  AnalyseResponse,
  Group,
  Label,
  Priority,
  ProjectType,
  Question,
  ServerPoint,
  VagueWord,
} from "./contract";
import { PRIORITIES } from "./contract";
import type { Insights } from "./adapter";

export type PointSource = ServerPoint["source"] | "user";

export interface WorkspacePoint extends Omit<ServerPoint, "source" | "checklistId"> {
  source: PointSource;
  checklistId: string | null;
  edited: boolean;
  /** The user confirmed this without a quote from the client. */
  confirmedByUser: boolean;
}

export interface WorkspaceQuestion extends Question {
  edited: boolean;
  source: "ai" | "user";
}

export interface Workspace {
  request: string;
  projectType: ProjectType;
  points: WorkspacePoint[];
  questions: WorkspaceQuestion[];
  vagueWords: VagueWord[];
  dropped: number;
  degraded: boolean;
  notARequest: boolean;
  /** Counter for ids of user-added points (u1, u2…) and questions (uq1…). */
  nextUserId: number;
  /** Verdict, roadmap, checklist and engine status from the team's engine. Absent in old drafts. */
  insights?: Insights | null;
  /** Checklist items (from insights) the user ticked. */
  checked?: string[];
}

export function fromResponse(res: AnalyseResponse, insights: Insights | null = null): Workspace {
  return {
    request: res.request,
    projectType: res.projectType,
    points: res.points.map((p) => ({
      ...p,
      checklistId: p.checklistId ?? null,
      edited: false,
      confirmedByUser: false,
    })),
    questions: res.questions.map((q) => ({ ...q, edited: false, source: "ai" })),
    vagueWords: res.vagueWords,
    dropped: res.dropped,
    degraded: res.degraded,
    notARequest: res.notARequest,
    nextUserId: 1,
    insights,
    checked: [],
  };
}

export type WorkspaceAction =
  | { type: "relabel"; id: string; label: Label; confirmedByUser?: boolean }
  | { type: "editText"; id: string; text: string }
  | { type: "delete"; id: string }
  | { type: "restore"; point: WorkspacePoint; index: number }
  | { type: "add"; group: Group; text: string }
  | { type: "editQuestion"; id: string; text: string }
  | { type: "deleteQuestion"; id: string }
  | { type: "restoreQuestion"; question: WorkspaceQuestion; index: number }
  | { type: "addQuestion"; text: string }
  | { type: "toggleCheck"; id: string };

/** True when relabelling to Confirmed needs the user to vouch for it. */
export function needsUserConfirmation(point: WorkspacePoint): boolean {
  return point.quote === null;
}

function updatePoint(
  ws: Workspace,
  id: string,
  change: (p: WorkspacePoint) => WorkspacePoint,
): Workspace {
  return { ...ws, points: ws.points.map((p) => (p.id === id ? change(p) : p)) };
}

export function workspaceReducer(ws: Workspace, action: WorkspaceAction): Workspace {
  switch (action.type) {
    case "relabel":
      return updatePoint(ws, action.id, (p) => {
        if (p.label === action.label) return p;
        if (action.label === "confirmed" && needsUserConfirmation(p) && !action.confirmedByUser) {
          return p;
        }
        return {
          ...p,
          label: action.label,
          edited: true,
          confirmedByUser: action.label === "confirmed" && needsUserConfirmation(p),
        };
      });
    case "editText": {
      const text = action.text.trim();
      if (!text) return ws;
      return updatePoint(ws, action.id, (p) => (p.text === text ? p : { ...p, text, edited: true }));
    }
    case "delete":
      return { ...ws, points: ws.points.filter((p) => p.id !== action.id) };
    case "restore": {
      if (ws.points.some((p) => p.id === action.point.id)) return ws;
      const points = [...ws.points];
      points.splice(Math.min(action.index, points.length), 0, action.point);
      return { ...ws, points };
    }
    case "add": {
      const text = action.text.trim();
      if (!text) return ws;
      const point: WorkspacePoint = {
        id: `u${ws.nextUserId}`,
        group: action.group,
        label: "missing",
        text,
        quote: null,
        start: null,
        end: null,
        source: "user",
        checklistId: null,
        edited: true,
        confirmedByUser: false,
      };
      return { ...ws, points: [...ws.points, point], nextUserId: ws.nextUserId + 1 };
    }
    case "editQuestion": {
      const text = action.text.trim();
      if (!text) return ws;
      return {
        ...ws,
        questions: ws.questions.map((q) =>
          q.id === action.id && q.text !== text ? { ...q, text, edited: true } : q,
        ),
      };
    }
    case "deleteQuestion":
      return { ...ws, questions: ws.questions.filter((q) => q.id !== action.id) };
    case "restoreQuestion": {
      if (ws.questions.some((q) => q.id === action.question.id)) return ws;
      const questions = [...ws.questions];
      questions.splice(Math.min(action.index, questions.length), 0, action.question);
      return { ...ws, questions };
    }
    case "toggleCheck": {
      const checked = ws.checked ?? [];
      return {
        ...ws,
        checked: checked.includes(action.id) ? checked.filter((c) => c !== action.id) : [...checked, action.id],
      };
    }
    case "addQuestion": {
      const text = action.text.trim();
      if (!text) return ws;
      const question: WorkspaceQuestion = {
        id: `uq${ws.nextUserId}`,
        priority: "important",
        text,
        pointIds: [],
        edited: true,
        source: "user",
      };
      return { ...ws, questions: [...ws.questions, question], nextUserId: ws.nextUserId + 1 };
    }
  }
}

export function pointsInGroup(ws: Workspace, group: Group): WorkspacePoint[] {
  return ws.points.filter((p) => p.group === group);
}

export function countByLabel(ws: Workspace): Record<Label, number> {
  const counts: Record<Label, number> = { confirmed: 0, unclear: 0, missing: 0 };
  for (const p of ws.points) counts[p.label] += 1;
  return counts;
}

/**
 * Questions still worth asking, most blocking first. A question drops out
 * once every point it settles is Confirmed or deleted. Questions the user
 * wrote (no linked points) always stay.
 */
export function openQuestions(ws: Workspace): WorkspaceQuestion[] {
  const byId = new Map(ws.points.map((p) => [p.id, p]));
  const stillOpen = ws.questions.filter((q) => {
    if (q.pointIds.length === 0) return true;
    return q.pointIds.some((id) => {
      const p = byId.get(id);
      return p !== undefined && p.label !== "confirmed";
    });
  });
  const rank = (p: Priority) => PRIORITIES.indexOf(p);
  return stillOpen
    .map((q, i) => ({ q, i }))
    .sort((a, b) => rank(a.q.priority) - rank(b.q.priority) || a.i - b.i)
    .map(({ q }) => q);
}

/** The points a question settles, for the "Settles:" line. */
export function pointsForQuestion(ws: Workspace, q: Question): WorkspacePoint[] {
  return q.pointIds
    .map((id) => ws.points.find((p) => p.id === id))
    .filter((p): p is WorkspacePoint => p !== undefined);
}
