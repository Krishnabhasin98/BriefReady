/**
 * Must-know items per project type. The brief has one row per item, so the
 * frontend needs the labels even though the backend decides which are
 * Missing.
 *
 * DRAFT: the website list is the 9 items from the Round 1 technical deck.
 * The research member owns the final lists (checklist v1). When those land
 * as JSON, replace this file's data and keep the shape.
 */
import type { Group, ProjectType } from "./contract";

export interface ChecklistItem {
  id: string;
  group: Group;
  /** Field name in the brief. */
  label: string;
  /** Template question, used when no AI question covers the item. */
  question: string;
  blocking: boolean;
}

const WEBSITE_V1: ChecklistItem[] = [
  { id: "deliverable", group: "deliverables", label: "Deliverable", question: "What exactly should I build for you?", blocking: true },
  { id: "pages", group: "features", label: "Pages", question: "Which pages do you need?", blocking: true },
  { id: "features", group: "features", label: "Features", question: "What should visitors be able to do on the site?", blocking: true },
  { id: "content_owner", group: "responsibilities", label: "Text and photos", question: "Who will provide the text and photos?", blocking: true },
  { id: "design_reference", group: "constraints", label: "Style", question: "Could you share two or three sites whose look you like?", blocking: false },
  { id: "deadline", group: "dates", label: "Deadline", question: "What date do you need it live, and is it fixed?", blocking: true },
  { id: "budget", group: "constraints", label: "Budget", question: "What budget range should I quote within?", blocking: false },
  { id: "hosting", group: "responsibilities", label: "Hosting and domain", question: "Who will host the site and own the domain?", blocking: false },
  { id: "done", group: "deliverables", label: "Definition of done", question: "How will we both know the project is finished?", blocking: false },
];

/** Generic list until the research member writes the other types. */
const GENERIC_V1: ChecklistItem[] = [
  { id: "deliverable", group: "deliverables", label: "Deliverable", question: "What exactly should I make for you?", blocking: true },
  { id: "features", group: "features", label: "Scope", question: "What should it include?", blocking: true },
  { id: "content_owner", group: "responsibilities", label: "Materials", question: "Who will provide the content and materials?", blocking: true },
  { id: "design_reference", group: "constraints", label: "Style", question: "Could you share two or three examples you like?", blocking: false },
  { id: "deadline", group: "dates", label: "Deadline", question: "What date do you need it, and is it fixed?", blocking: true },
  { id: "budget", group: "constraints", label: "Budget", question: "What budget range should I quote within?", blocking: false },
  { id: "done", group: "deliverables", label: "Definition of done", question: "How will we both know the project is finished?", blocking: false },
];

export function checklistFor(projectType: ProjectType): ChecklistItem[] {
  return projectType === "website" ? WEBSITE_V1 : GENERIC_V1;
}

export function checklistVersion(projectType: ProjectType): string {
  return projectType === "website" ? "website-v1-draft" : "generic-v1-draft";
}
