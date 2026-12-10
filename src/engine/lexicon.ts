import type { BriefDimension, BriefFieldKey, VagueCategory } from './types';

export interface VagueRule {
  id: string;
  pattern: RegExp;
  category: VagueCategory;
  dimension: BriefDimension;
  reason: string;
  suggestedQuestion: string;
  priority: 'P1' | 'P2' | 'P3';
  briefFieldKey?: BriefFieldKey;
}

export interface PatternRule {
  id: string;
  label: string;
  dimension: BriefDimension;
  briefFieldKey: BriefFieldKey;
  pattern: RegExp;
  category?: 'deliverable' | 'feature' | 'content' | 'handoff';
  needsDetailNote?: string;
}

export const VAGUE_TERM_RULES: VagueRule[] = [
  // Aesthetic / Visual Direction
  {
    id: 'vague-modern',
    pattern: /\bmodern\b/gi,
    category: 'aesthetic',
    dimension: 'constraints',
    reason: '"modern" is subjective and gives no visual direction, typography, color palette, or reference sites.',
    suggestedQuestion: 'Could you share 2–3 reference websites whose look and feel reflect what "modern" means for your brand?',
    priority: 'P2',
    briefFieldKey: 'technicalConstraints',
  },
  {
    id: 'vague-simple',
    pattern: /\bsimple\b/gi,
    category: 'scope',
    dimension: 'deliverables',
    reason: '"simple" does not define the number of pages, user flows, or technical complexity.',
    suggestedQuestion: 'When you say "simple", which specific pages and user actions are essential for day one?',
    priority: 'P1',
    briefFieldKey: 'pagesAndScope',
  },
  {
    id: 'vague-clean',
    pattern: /\b(?:nice,?\s+cool(?:\s+theme)?|cool\s+theme|clean|minimal|minimalist|sleek|polished|stylish|fresh|nice|cool|professional|attractive)\b/gi,
    category: 'aesthetic',
    dimension: 'constraints',
    reason: 'Subjective visual descriptor without brand guidelines, UI kit, or layout examples.',
    suggestedQuestion: 'Do you have existing brand guidelines or example sites that illustrate your preferred visual style?',
    priority: 'P2',
    briefFieldKey: 'technicalConstraints',
  },
  {
    id: 'vague-ai-auto',
    pattern: /\bai[- ]automated(?:\s+platform)?|\bai[- ]powered\b/gi,
    category: 'quality',
    dimension: 'features',
    reason: '"AI-automated" does not specify which workflows AI performs (tutor, quiz generator, grading, or search).',
    suggestedQuestion: 'Which exact user or admin workflows should AI automate, and who reviews AI outputs?',
    priority: 'P1',
    briefFieldKey: 'features',
  },
  // Timeline & Urgency
  {
    id: 'vague-quickly',
    pattern: /\b(quickly|asap|as soon as possible|soon|urgent|urgently|rush|rushed|right away|immediately|fast turnaround)\b/gi,
    category: 'timeline',
    dimension: 'timeline',
    reason: 'Expresses urgency without specifying a calendar launch date, milestone window, or hard deadline.',
    suggestedQuestion: 'What exact target launch date or week are you aiming for, and is that tied to a fixed event?',
    priority: 'P1',
    briefFieldKey: 'timeline',
  },
  {
    id: 'vague-relative-time',
    pattern: /\b(before the holiday rush|next month|this month|this week|later this year|in a bit|shortly)\b/gi,
    category: 'timeline',
    dimension: 'timeline',
    reason: 'Relative timeframe without an exact calendar deadline or review buffer.',
    suggestedQuestion: 'What specific calendar date do you need the project live, including time for your review and revisions?',
    priority: 'P1',
    briefFieldKey: 'timeline',
  },
  // Scope / Quantity
  {
    id: 'vague-few-pages',
    pattern: /\b(a few|some|several|couple of|multiple|various)\s+(pages|screens|sections|features|views)\b/gi,
    category: 'scope',
    dimension: 'deliverables',
    reason: 'Unbounded count leaves exact page or screen count open to interpretation.',
    suggestedQuestion: 'Can we list the exact pages or screens needed in Scope v1 so there are no surprises?',
    priority: 'P1',
    briefFieldKey: 'pagesAndScope',
  },
  {
    id: 'vague-analogy',
    pattern: /\b(like|similar to)\s+(?!(?:I|We|You|It|They|This|That|A|An|The)\b)[A-Z][a-zA-Z0-9]{2,}(?:\s+[A-Z][a-zA-Z0-9]{2,})?\b/g,
    category: 'scope',
    dimension: 'features',
    reason: 'Product analogies imply dozens of complex subsystems (search, payments, moderation, messaging) unless scoped explicitly.',
    suggestedQuestion: 'Which specific workflows from that comparison are must-haves for v1, and which ones should stay out of scope for now?',
    priority: 'P1',
    briefFieldKey: 'features',
  },
  {
    id: 'vague-etc',
    pattern: /\b(etc\.?|and more|and so on|standard features|basic functionality|the usual)\b/gi,
    category: 'scope',
    dimension: 'features',
    reason: 'Open-ended phrasing leaves additional features undefined and unquoted.',
    suggestedQuestion: 'Are there any specific features implied by that open-ended phrasing that must be included in the initial build?',
    priority: 'P1',
    briefFieldKey: 'features',
  },
  {
    id: 'vague-deferred',
    pattern: /\b(sort out the details as we go|figure (?:it|that|the details) out later|details to follow|tbd)\b/gi,
    category: 'scope',
    dimension: 'definition_of_done',
    reason: 'Deferring scope decisions prevents fixed estimates and creates conflicting expectations on completion.',
    suggestedQuestion: 'Which key scope decisions should we lock before kickoff versus handle as a separate scoped phase?',
    priority: 'P1',
    briefFieldKey: 'definitionOfDone',
  },
  // Budget
  {
    id: 'vague-budget',
    pattern: /\b(not trying to spend a fortune|on a budget|affordable|cheap|inexpensive|reasonable price|reasonable budget|tight budget|not too expensive|low cost|cost-effective)\b/gi,
    category: 'budget',
    dimension: 'constraints',
    reason: 'Relative budget wording does not establish a target price range or ceiling.',
    suggestedQuestion: 'What target budget range are you working within so we can prioritize scope accordingly?',
    priority: 'P1',
    briefFieldKey: 'budget',
  },
  {
    id: 'vague-budget-approx',
    pattern: /\b(around|roughly|approx\.?|approximately)\s+(?:[$€£]\s?\d[\d,]*(?:\.\d+)?(?:\s?[kKmM])?|\d[\d,]*\s?(?:USD|EUR|GBP|dollars))\b/gi,
    category: 'budget',
    dimension: 'constraints',
    reason: 'Approximate budget figure needs confirmation on ceiling, payment milestones, and what happens if scope grows.',
    suggestedQuestion: 'Is that figure a hard budget ceiling, and does it cover third-party tool subscriptions or assets?',
    priority: 'P2',
    briefFieldKey: 'budget',
  },
  // Quality / Tech Buzzwords
  {
    id: 'vague-seo',
    pattern: /\b(basic\s+(?:on-page\s+)?seo|good\s+seo|seo[- ]friendly)\b/gi,
    category: 'quality',
    dimension: 'features',
    reason: '"SEO" can mean basic title/meta tags and sitemap, or full keyword research, schema markup, and copywriting.',
    suggestedQuestion: 'For SEO, do you only need technical meta tags, sitemap, and headings, or also keyword research and copy optimization?',
    priority: 'P3',
    briefFieldKey: 'features',
  },
  {
    id: 'vague-perf-scalable',
    pattern: /\b(scalable|fast|user-friendly|easy to use|intuitive|seamless|robust|ai[- ]powered)\b/gi,
    category: 'quality',
    dimension: 'definition_of_done',
    reason: 'Non-functional quality term without measurable criteria (e.g., load-time target, user volume, or acceptance test).',
    suggestedQuestion: 'Are there concrete performance, traffic, or accessibility targets we should use as launch acceptance criteria?',
    priority: 'P3',
    briefFieldKey: 'definitionOfDone',
  },
];

export const DELIVERABLE_RULES: PatternRule[] = [
  {
    id: 'deliv-learning-platform',
    label: 'Learning platform',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\blearning platform\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-landing-page',
    label: 'Landing page',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b(landing page|one[- ]pager|single[- ]page (?:website|site))\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-ecommerce',
    label: 'E-commerce storefront',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b(e-?commerce (?:store|site|website|platform)|online store|shopify store|web shop)\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-mobile-app',
    label: 'Mobile application',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b(mobile app|ios app|android app|ios and android app|react native app|flutter app)\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-web-app',
    label: 'Web application / dashboard',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b(web app(?:lication)?|saas (?:platform|app|dashboard)|client portal|admin panel|dashboard)\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-marketing-site',
    label: 'Marketing website',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b((?:b2b\s+)?(?:saas\s+)?marketing\s+(?:website|site)|company website|business website|portfolio (?:website|site))\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-website-generic',
    label: 'Website',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b(website|web site|site)\b/gi,
    category: 'deliverable',
  },
  {
    id: 'deliv-redesign',
    label: 'Website / product redesign',
    dimension: 'deliverables',
    briefFieldKey: 'projectType',
    pattern: /\b(redesign|rebrand|refresh)\b/gi,
    category: 'deliverable',
  },
];

export const FEATURE_RULES: PatternRule[] = [
  {
    id: 'feat-contact-form',
    label: 'Contact form',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(contact form|inquiry form|lead form|feedback form)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-hubspot-crm',
    label: 'CRM / HubSpot form integration',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(hubspot form integration|hubspot integration|hubspot|salesforce integration|crm integration)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-email-resend',
    label: 'Transactional form email delivery',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(sending email via [a-z0-9._-]+|email delivery|resend|sendgrid|postmark|smtp)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-spam-protection',
    label: 'Form spam protection',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(spam protection|recaptcha|turnstile|honeypot|captcha)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-menu',
    label: 'Menu display',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(menu(?:\s+page|\s+section)?)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-online-ordering',
    label: 'Online ordering',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(online ordering|food ordering|order online)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-auth',
    label: 'User registration & authentication',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(sign ?up|login|log ?in|user accounts?|authentication|auth|sso|role-based access)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-browse-search',
    label: 'Browse, search & filtering',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(browse|search(?:ing)?|filter(?:ing)?|directory|catalog)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-booking',
    label: 'Booking / scheduling flow',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(book(?:ing)?(?:\s+calendar|\s+system)?|appointments?|reservations?|scheduling)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-payments',
    label: 'Payments / checkout',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(pay(?:ments?)?|checkout|shopping cart|stripe|paypal|subscriptions?|billing)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-reviews',
    label: 'User reviews & ratings',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b((?:leave\s+)?reviews?(?:\s+and\s+ratings)?|ratings|testimonials)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-case-studies',
    label: 'Case studies showcase',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(markdown case studies|case studies)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-blog-cms',
    label: 'Blog / CMS publishing',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(blog|cms|content management)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-static-pages',
    label: 'Static service/content pages',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(static service pages|service pages)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-newsletter',
    label: 'Newsletter signup',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(newsletter(?:\s+signup)?|email list|waitlist)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-analytics',
    label: 'Analytics tracking',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(google analytics|plausible|posthog|analytics)\b/gi,
    category: 'feature',
  },
  {
    id: 'feat-multilang',
    label: 'Multi-language / localization',
    dimension: 'features',
    briefFieldKey: 'features',
    pattern: /\b(multi-?language|multilingual|localization|i18n|translations?)\b/gi,
    category: 'feature',
  },
];

export const TECH_STACK_PATTERN =
  /\b(Next\.js|React Native|React|Vue|Svelte|Astro|Webflow|WordPress|Shopify|Framer|Squarespace|Wix|Vercel|Netlify|Cloudflare|AWS|Supabase|Firebase|PostgreSQL|Tailwind(?:\s+CSS)?|Figma|Stripe|Resend|HubSpot|TypeScript|Flutter)\b/gi;

export const NEGATION_CUE_PATTERN =
  /\b(no|not|without|don't need|do not need|doesn't need|won't need|will not need|exclude|excluding|skip|no need for)\b/i;

export const HEDGE_CUE_PATTERN =
  /\b(maybe|possibly|might|perhaps|probably|thinking about|potentially|eventually|if possible|nice to have|ideally|could add|later on)\b/i;
