/**
 * The API contract between the frontend and POST /api/analyse.
 *
 * Source of truth: the backend design doc (8 Dec), section "API contract".
 * Field names are the agreed proposal. If the backend changes a field,
 * change it here and the type errors will show every place that needs work.
 *
 * The frontend validates every response with these schemas before showing
 * it, and also checks that each quote really sits at its offsets. A response
 * that fails either check is never shown (see lib/api.ts).
 */
import { z } from "zod";

export const GROUPS = [
  "deliverables",
  "features",
  "constraints",
  "dates",
  "responsibilities",
] as const;
export const LABELS = ["confirmed", "unclear", "missing"] as const;
export const PRIORITIES = ["blocking", "important", "optional"] as const;
export const PROJECT_TYPES = [
  "website",
  "mobile_app",
  "design",
  "content",
  "other",
] as const;

export const groupSchema = z.enum(GROUPS);
export const labelSchema = z.enum(LABELS);
export const prioritySchema = z.enum(PRIORITIES);
export const projectTypeSchema = z.enum(PROJECT_TYPES);

/** "user" is added by the frontend for human edits; the server never sends it. */
export const serverSourceSchema = z.enum(["ai", "checklist", "rule"]);

export const pointSchema = z.object({
  id: z.string().min(1),
  group: groupSchema,
  label: labelSchema,
  text: z.string(),
  quote: z.string().nullable(),
  start: z.number().int().nonnegative().nullable(),
  end: z.number().int().nonnegative().nullable(),
  source: serverSourceSchema,
  checklistId: z.string().nullable().optional(),
});

export const vagueWordSchema = z.object({
  word: z.string().min(1),
  start: z.number().int().nonnegative(),
  end: z.number().int().nonnegative(),
  why: z.string(),
});

export const questionSchema = z.object({
  id: z.string().min(1),
  priority: prioritySchema,
  text: z.string().min(1),
  pointIds: z.array(z.string()),
});

export const analyseResponseSchema = z.object({
  request: z.string(),
  projectType: projectTypeSchema,
  points: z.array(pointSchema),
  vagueWords: z.array(vagueWordSchema),
  questions: z.array(questionSchema),
  dropped: z.number().int().nonnegative(),
  degraded: z.boolean(),
  notARequest: z.boolean(),
  meta: z
    .object({
      model: z.string(),
      checklistVersion: z.string(),
      ms: z.number(),
    })
    .partial()
    .optional(),
});

export const apiErrorSchema = z.object({
  error: z.object({
    code: z.string(),
    message: z.string(),
    retryable: z.boolean(),
    retryAfter: z.number().optional(),
  }),
});

export type Group = z.infer<typeof groupSchema>;
export type Label = z.infer<typeof labelSchema>;
export type Priority = z.infer<typeof prioritySchema>;
export type ProjectType = z.infer<typeof projectTypeSchema>;
export type ServerPoint = z.infer<typeof pointSchema>;
export type VagueWord = z.infer<typeof vagueWordSchema>;
export type Question = z.infer<typeof questionSchema>;
export type AnalyseResponse = z.infer<typeof analyseResponseSchema>;
export type ApiErrorBody = z.infer<typeof apiErrorSchema>["error"];

export interface AnalyseRequest {
  text: string;
  projectType?: ProjectType;
}

/** Limits shared with the backend (MAX_INPUT_CHARS on the server). */
export const MIN_INPUT_CHARS = 20;
export const MAX_INPUT_CHARS = 4000;

/**
 * Checks the one invariant the UI depends on: every Confirmed or Unclear
 * point has a quote that sits exactly at [start, end) in the request, and
 * every Missing point has no quote. Returns the ids that break it.
 */
export function findOffsetViolations(res: AnalyseResponse): string[] {
  const bad: string[] = [];
  for (const p of res.points) {
    if (p.label === "missing") {
      if (p.quote !== null || p.start !== null || p.end !== null) bad.push(p.id);
      continue;
    }
    if (p.quote === null || p.start === null || p.end === null) {
      bad.push(p.id);
      continue;
    }
    if (res.request.slice(p.start, p.end) !== p.quote) bad.push(p.id);
  }
  for (const v of res.vagueWords) {
    if (res.request.slice(v.start, v.end).length === 0) bad.push(`vague:${v.word}`);
  }
  return bad;
}
