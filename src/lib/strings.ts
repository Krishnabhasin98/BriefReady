/**
 * Interface words in one place, so other languages can follow (P2) and the
 * wording stays plain for people who read English as a second language.
 */
import type { Group, Label, Priority, ProjectType } from "./contract";

export const LABEL_NAMES: Record<Label, string> = {
  confirmed: "Confirmed",
  unclear: "Unclear",
  missing: "Missing",
};

export const LABEL_HINTS: Record<Label, string> = {
  confirmed: "The client said it clearly",
  unclear: "Mentioned, but vague",
  missing: "Needed, but not mentioned",
};

export const GROUP_NAMES: Record<Group, string> = {
  deliverables: "Deliverables",
  features: "Features",
  constraints: "Constraints",
  dates: "Dates",
  responsibilities: "Responsibilities",
};

export const PRIORITY_NAMES: Record<Priority, string> = {
  blocking: "Blocking",
  important: "Important",
  optional: "Nice to know",
};

export const PROJECT_TYPE_NAMES: Record<ProjectType, string> = {
  website: "Website",
  mobile_app: "Mobile app",
  design: "Design",
  content: "Content",
  other: "Other",
};

export const COPY = {
  promise: "Turn a vague client message into what was actually agreed, and what to ask next.",
  privacyNote:
    "Your text is analysed on the BriefReady server when it's running, and in this browser when it isn't. If web discovery is switched on, a short search query based on it goes to a web search service. Hide names, emails and phone numbers if you like, but keep dates and budgets: the brief needs them.",
  tooShort: "Paste the full message, even if it's short. We need a sentence or more.",
  aiDraft: "Draft from AI. Every quote below was found word for word in the request. Check each point before you send anything.",
  nothingConfirmed: "Nothing in this request is confirmed yet. Start with the questions.",
  notARequest: "This doesn't look like a project request.",
  slow: "Still working. Long requests take longer.",
  offline: "You're offline. Your review is saved in this browser.",
  noQuestions: "No open questions. Everything needed is confirmed.",
  briefIntro: "Built only from Confirmed points. Anything else reads To be confirmed, with the question that settles it.",
  questionsIntro: "Most blocking first. Edit any line, then copy them all as one message.",
  mockBanner: "Mock data · showing a fixed sample for this ?mock= state",
  serverOffline: "Python server offline · analysis runs in your browser with the rule engine",
  degraded: "The Python server is offline, so this came from the rule engine in your browser. The trained verifier and web discovery did not run.",
} as const;

export const LOADING_STEPS = ["Reading the request", "Checking quotes", "Building questions"] as const;
