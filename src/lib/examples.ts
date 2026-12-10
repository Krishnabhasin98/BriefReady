/**
 * "Try an example" requests. Each click gives the next one from a shuffled
 * deck, so the same example never repeats until all have been shown.
 *
 * Sources: the café request from the design mockups (lib/mock.ts), the six
 * benchmark requests in the team's engine (src/engine/samples.ts), and
 * extra requests written for this list to cover every project type.
 */
import { SAMPLE_REQUESTS } from "../engine/samples";
import type { ProjectType } from "./contract";
import { EXAMPLE_REQUEST } from "./mock";

export interface Example {
  text: string;
  projectType: ProjectType;
}

const EXTRA: Example[] = [
  {
    projectType: "design",
    text: "Can you redo our logo? Something bold but friendly, works on the shop sign and Instagram. We're a family sweet shop in Jaipur, been around 40 years. Need it before Diwali if possible.",
  },
  {
    projectType: "mobile_app",
    text: "We want an app for our gym members to book classes and track workouts. Android first, iPhone later maybe. Should feel premium. Our trainer will add the workout plans.",
  },
  {
    projectType: "content",
    text: "Need 8 blog posts a month for our accounting firm's website. SEO friendly, not too technical, our clients are small business owners. Can start next week?",
  },
  {
    projectType: "website",
    text: "Hi, I'm a wedding photographer. I need a portfolio site that looks elegant and loads fast, with a gallery and an enquiry form. My current site is on Wix and I hate it. Budget around ₹40,000.",
  },
  {
    projectType: "other",
    text: "Our team needs an internal dashboard that pulls sales numbers from Google Sheets and shows them by region. Nothing fancy, just clear. The sheet is updated every Monday.",
  },
  {
    projectType: "website",
    text: "We're a dental clinic opening in Bengaluru on 1 March. Need a website where patients can see services, our doctors and book appointments online. Must look trustworthy and clean. We have photos already.",
  },
  {
    projectType: "mobile_app",
    text: "Build something like Swiggy but for home bakers in our city. Customers order, bakers accept, delivery by the baker. Keep it simple for v1, we'll grow later.",
  },
];

const ENGINE: Example[] = SAMPLE_REQUESTS.map((s) => ({
  text: s.text,
  projectType: /mobile app|\bapp\b/i.test(s.text) ? "mobile_app" : "website",
}));

export const EXAMPLES: Example[] = [{ text: EXAMPLE_REQUEST, projectType: "website" }, ...ENGINE, ...EXTRA];

function shuffled<T>(items: T[]): T[] {
  const out = [...items];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

let deck: Example[] = [];

/** The next example, never the same as `current` (the text already in the box). */
export function nextExample(current = ""): Example {
  if (deck.length === 0) deck = shuffled(EXAMPLES);
  let next = deck.pop()!;
  if (next.text === current.trim()) {
    if (deck.length === 0) deck = shuffled(EXAMPLES.filter((e) => e.text !== next.text));
    next = deck.pop()!;
  }
  return next;
}
