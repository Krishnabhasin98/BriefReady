import type { SampleRequest } from './types';

export const SAMPLE_REQUESTS: SampleRequest[] = [
  {
    id: 'climate-edtech',
    label: 'Climate Learning App',
    tag: 'Google Doc Benchmark',
    description: 'EdTech platform request with unspecified student age/grade, vague "nice, cool theme", and undefined "AI-automated" scope.',
    text: 'Make a learning platform for students where they can learn about climate change, with an AI-automated platform and a nice, cool theme.',
  },
  {
    id: 'vague-prompt',
    label: 'Vague Chat Message',
    tag: 'Classic Gap Example',
    description: 'Short chat message leaving page count, features, content ownership, and deadline open.',
    text: 'Build a modern website quickly',
  },
  {
    id: 'bakery-chat',
    label: 'Small Business DM',
    tag: 'Unclear & Hedged',
    description: 'Casual client DM with hedged scope ("maybe online ordering"), vague budget, and ASAP urgency.',
    text: 'Hey! Can you make a clean simple site for my bakery? Needs a menu, contact form, and maybe online ordering. Need it ASAP before the holiday rush. Not trying to spend a fortune.',
  },
  {
    id: 'saas-email',
    label: 'Semi-Scoped Email',
    tag: 'Partial Scope',
    description: 'Clear page list, date, and content owner, but leaves SEO scope, budget flexibility, and QA criteria open.',
    text: 'Hi team, we need a B2B SaaS marketing website by October 15, 2026. It should have 5 pages: Home, Features, Pricing, About, and Contact. We will provide all written copy and brand guidelines in Figma, while you handle the Webflow build and basic on-page SEO. Needs to be fast and responsive, with HubSpot form integration. Budget is around $4,500.',
  },
  {
    id: 'app-pitch',
    label: 'Marketplace App Pitch',
    tag: 'High Discovery Risk',
    description: 'Analogy-driven mobile app request ("like Airbnb") with explicit exclusion and deferred decisions.',
    text: "Looking for a mobile app like Airbnb for local photographers. Users should sign up, browse, book, pay, and leave reviews. Keep it simple and scalable, launch next month. No blog needed. We'll sort out the details as we go.",
  },
  {
    id: 'well-scoped',
    label: 'Clear Scope Benchmark',
    tag: 'Mostly Confirmed',
    description: 'Well-defined brief with stack, deliverables, ownership dates, fixed budget, and acceptance criteria.',
    text: 'Build a 4-page marketing website (Home, Services, Case Studies, Contact) in Next.js deployed on Vercel. Features: static service pages, Markdown case studies, and a Contact form sending email via Resend with spam protection. Client (Acme Corp) will supply final copy, photography, and domain DNS access by May 5; developer provides staging link for QA sign-off. Fixed budget: $3,200. Target launch date: May 22, 2026. Acceptance criteria: passes Lighthouse accessibility >= 95 on desktop and mobile, and form submission verified in staging.',
  },
];
