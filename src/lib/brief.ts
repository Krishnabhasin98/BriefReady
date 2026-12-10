/**
 * Builds the brief and deliverables checklist from Confirmed points only.
 *
 * The backend never writes the brief: the frontend derives it, so every
 * edit or relabel reflows instantly with no second model call. Anything not
 * Confirmed reads "To be confirmed" and points at the question that settles it.
 */
import { checklistFor } from "./checklists";
import { openQuestions, type Workspace, type WorkspacePoint } from "./workspace";

export const TO_BE_CONFIRMED = "To be confirmed";

export interface BriefRow {
  checklistId: string;
  field: string;
  /** Confirmed text, or null when the field is still open. */
  value: string | null;
  /** 1-based number in the Questions tab, when a question settles this row. */
  questionNumber: number | null;
}

export interface ChecklistEntry {
  text: string;
  confirmed: boolean;
}

export interface Brief {
  title: string | null;
  rows: BriefRow[];
  /** Confirmed points that no checklist field covers (incl. ones the user added). */
  alsoConfirmed: string[];
  checklist: ChecklistEntry[];
}

const confirmed = (p: WorkspacePoint) => p.label === "confirmed";

export function buildBrief(ws: Workspace): Brief {
  const items = checklistFor(ws.projectType);
  const itemIds = new Set(items.map((i) => i.id));
  const questions = openQuestions(ws);
  const pointById = new Map(ws.points.map((p) => [p.id, p]));

  const questionNumberFor = (checklistId: string): number | null => {
    const index = questions.findIndex((q) =>
      q.pointIds.some((id) => pointById.get(id)?.checklistId === checklistId),
    );
    return index === -1 ? null : index + 1;
  };

  const rows: BriefRow[] = items.map((item) => {
    const texts = ws.points
      .filter((p) => confirmed(p) && p.checklistId === item.id)
      .map((p) => p.text);
    return {
      checklistId: item.id,
      field: item.label,
      value: texts.length > 0 ? texts.join("; ") : null,
      questionNumber: texts.length > 0 ? null : questionNumberFor(item.id),
    };
  });

  const alsoConfirmed = ws.points
    .filter((p) => confirmed(p) && (p.checklistId === null || !itemIds.has(p.checklistId)))
    .map((p) => p.text);

  const deliverable = ws.points.find((p) => confirmed(p) && p.group === "deliverables");

  const checklist: ChecklistEntry[] = ws.points
    .filter((p) => p.group === "deliverables" || p.group === "features")
    .map((p) => ({ text: p.text, confirmed: confirmed(p) }))
    .sort((a, b) => Number(b.confirmed) - Number(a.confirmed));

  return { title: deliverable?.text ?? null, rows, alsoConfirmed, checklist };
}
