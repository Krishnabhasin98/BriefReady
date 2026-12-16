from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class TextClause:
    text: str
    start: int
    end: int
    line_index: int


@dataclass
class CandidateExtraction:
    candidate_id: str
    dimension: str
    brief_field_key: str
    title: str
    summary: str
    quote: Optional[str]
    start: Optional[int]
    end: Optional[int]
    vague_terms: list[str]
    clarification_needed: Optional[str]
    source_origin: str  # "client" | "domain_benchmark"
    is_negated: bool = False
    is_hedged: bool = False
    has_vague: bool = False
    has_concrete_value: bool = False
    proposed_status: str = "confirmed"  # "confirmed" | "unclear" | "missing"
    checklist_category: Optional[str] = None
    checklist_label: Optional[str] = None
    page_items: Optional[list[str]] = None
    page_count: Optional[int] = None


NEGATION_CUE_RE = re.compile(
    r"\b(no|not|without|don't need|do not need|doesn't need|won't need|will not need|exclude|excluding|skip|no need for)\b",
    re.I,
)

HEDGE_CUE_RE = re.compile(
    r"\b(maybe|possibly|might|perhaps|probably|thinking about|potentially|eventually|if possible|nice to have|ideally|could add|later on)\b",
    re.I,
)

VAGUE_RULES = [
    ("vague-modern", re.compile(r"\bmodern\b", re.I), "aesthetic", "constraints", "technicalConstraints",
     '"modern" is subjective and gives no visual direction, palette, or reference sites.',
     'Could you share 2–3 reference websites whose look and feel reflect what "modern" means for your brand?'),
    ("vague-simple", re.compile(r"\bsimple\b", re.I), "scope", "deliverables", "pagesAndScope",
     '"simple" does not define the number of pages, user flows, or technical complexity.',
     'When you say "simple", which specific pages and user actions are essential for day one?'),
    ("vague-nice-cool", re.compile(r"\b(?:nice,?\s+cool(?:\s+theme)?|cool\s+theme|nice|cool|clean|minimal|minimalist|sleek|polished|stylish|fresh|professional|attractive|warm and professional)\b", re.I),
     "aesthetic", "constraints", "technicalConstraints",
     "Subjective visual descriptor without brand guidelines, UI kit, or layout examples.",
     "Do you have existing brand guidelines or example sites that illustrate your preferred visual style?"),
    ("vague-ai-auto", re.compile(r"\bai[- ]automated(?:\s+platform)?|\bai[- ]powered\b", re.I),
     "quality", "features", "features",
     '"AI-automated" does not specify which workflows AI performs (tutor, quiz generation, grading, or search).',
     "Which exact user or admin workflows should AI automate, and who reviews AI outputs?"),
    ("vague-quickly", re.compile(r"\b(quickly|asap|as soon as possible|soon|urgent|urgently|rush|rushed|right away|immediately|fast turnaround|jaldi)\b", re.I),
     "timeline", "timeline", "timeline",
     "Expresses urgency without specifying a calendar launch date, milestone window, or hard deadline.",
     "What exact target launch date or week are you aiming for, and is that tied to a fixed event?"),
    ("vague-relative-time", re.compile(r"\b(before the holiday rush|before black friday|next month|this month|this week|later this year|flexible before q[1-4]|in a bit|shortly)\b", re.I),
     "timeline", "timeline", "timeline",
     "Relative timeframe without an exact calendar deadline or review buffer.",
     "What specific calendar date do you need the project live, including time for review and revisions?"),
    ("vague-few-pages", re.compile(r"\b(a few|some|several|couple of|multiple|various|probably\s+\d+)\s+(pages|screens|sections|features|views)\b", re.I),
     "scope", "deliverables", "pagesAndScope",
     "Unbounded or hedged page/screen count leaves scope size open to interpretation.",
     "Can we confirm the exact pages or screens required in Scope v1?"),
    ("vague-analogy", re.compile(r"\b(like|similar to)\s+(?!(?:I|We|You|It|They|This|That|A|An|The)\b)[A-Z][a-zA-Z0-9]{2,}(?:\s+[A-Z][a-zA-Z0-9]{2,})?\b"),
     "scope", "features", "features",
     "Product analogies imply complex subsystems (search, payments, moderation, messaging) unless scoped explicitly.",
     "Which specific workflows from that comparison are must-haves for v1, and which stay out of scope?"),
    ("vague-etc", re.compile(r"\b(etc\.?|and more|and so on|standard features|basic functionality|nothing too complex|the usual)\b", re.I),
     "scope", "features", "features",
     "Open-ended phrasing leaves features undefined and unquoted.",
     "Are there specific features implied by that open-ended phrasing that must be included in v1?"),
    ("vague-deferred", re.compile(r"\b(sort out the details as we go|figure (?:it|that|the details) out later|details to follow|tbd)\b", re.I),
     "scope", "definition_of_done", "definitionOfDone",
     "Deferring scope decisions prevents fixed estimates and creates conflicting completion expectations.",
     "Which key scope decisions should we lock before kickoff versus handle as a separate scoped phase?"),
    ("vague-budget", re.compile(r"\b(not trying to spend a fortune|don't have much budget|on a budget|affordable|cheap|inexpensive|reasonable price|reasonable budget|tight budget|not too expensive|low cost|cost-effective)\b", re.I),
     "budget", "constraints", "budget",
     "Relative budget wording does not establish a target price range or ceiling.",
     "What target budget range are you working within so we can prioritize scope accordingly?"),
    ("vague-budget-approx", re.compile(r"\b(around|roughly|approx\.?|approximately)\s+(?:[$€£]\s?\d[\d,]*(?:\.\d+)?(?:\s?[kKmM])?|\d[\d,]*\s?(?:USD|EUR|GBP|dollars))\b", re.I),
     "budget", "constraints", "budget",
     "Approximate budget figure needs confirmation on ceiling, payment milestones, and scope boundaries.",
     "Is that figure a hard budget ceiling, and does it cover third-party subscriptions or assets?"),
    ("vague-seo", re.compile(r"\b(basic\s+(?:on-page\s+)?seo|good\s+seo|seo[- ]friendly)\b", re.I),
     "quality", "features", "features",
     '"SEO" can mean basic meta tags and sitemap, or keyword research, schema markup, and copywriting.',
     "For SEO, do you only need technical meta tags and sitemap, or also keyword research and copy optimization?"),
    ("vague-quality", re.compile(r"\b(scalable|fast loading|fast|user-friendly|easy to use|intuitive|seamless|robust|convert well|cool animations)\b", re.I),
     "quality", "definition_of_done", "definitionOfDone",
     "Non-functional quality term without measurable criteria (e.g., load-time target, Lighthouse score, or acceptance test).",
     "Are there concrete performance, conversion, or accessibility targets we should use as launch acceptance criteria?"),
]

DELIVERABLE_RULES = [
    ("deliv-logo", "Logo", re.compile(r"\blogo\b", re.I)),
    ("deliv-learning", "Learning platform", re.compile(r"\blearning platform\b", re.I)),
    ("deliv-landing", "Landing page", re.compile(r"\b(landing page|landing site|one[- ]pager|single[- ]page (?:website|site|landing site))\b", re.I)),
    ("deliv-ecommerce", "E-commerce storefront", re.compile(r"\b(e-?commerce (?:store|site|website|platform)|online store|shopify store|web shop)\b", re.I)),
    ("deliv-mobile-app", "Mobile application", re.compile(r"\b(mobile app|ios app|android app|ios and android app|react native app|flutter app)\b", re.I)),
    ("deliv-web-app", "Web application / dashboard", re.compile(r"\b(client portal web app|analytics dashboard|web app(?:lication)?|saas (?:platform|app|dashboard)|client portal|admin panel|dashboard)\b", re.I)),
    ("deliv-app", "App", re.compile(r"\bapps?\b(?!\s+store)", re.I)),
    ("deliv-marketing", "Marketing website", re.compile(r"\b((?:b2b\s+)?(?:saas\s+)?marketing\s+(?:website|site)|corporate site|company website|business website|portfolio (?:website|site))\b", re.I)),
    ("deliv-website", "Website", re.compile(r"\b(website|web site|site)\b", re.I)),
    ("deliv-redesign", "Website redesign", re.compile(r"\b(redesign|rebrand|refresh(?:ed)?)\b", re.I)),
]

FEATURE_RULES = [
    ("feat-contact-form", "Contact form", re.compile(r"\b(contact form|inquiry form|lead form|feedback form|rsvp registration form)\b", re.I)),
    ("feat-hubspot", "CRM / HubSpot form integration", re.compile(r"\b(hubspot form integration|hubspot integration|hubspot|salesforce integration|crm integration)\b", re.I)),
    ("feat-email", "Transactional email delivery", re.compile(r"\b(sending email via [a-z0-9._-]+|email delivery|resend|sendgrid|postmark|smtp)\b", re.I)),
    ("feat-spam", "Form spam protection", re.compile(r"\b(spam protection|recaptcha|turnstile|honeypot|captcha)\b", re.I)),
    ("feat-menu", "Menu display", re.compile(r"\b(menu(?:\s+page|\s+section)?)\b", re.I)),
    ("feat-ordering", "Online ordering", re.compile(r"\b(online ordering|food ordering|order online|online food delivery)\b", re.I)),
    ("feat-auth", "User registration & authentication", re.compile(r"\b(role-based login|github oauth login|sign ?up|log ?in|user accounts?|customer accounts?|authentication|auth|sso)\b", re.I)),
    ("feat-browse", "Browse, search & filtering", re.compile(r"\b(property search|map view|browse|search(?:ing)?|filter(?:ing)?|directory|catalog)\b", re.I)),
    ("feat-booking", "Booking / scheduling flow", re.compile(r"\b(book online|opentable|calendly link|book(?:ing)?(?:\s+calendar|\s+system)?|appointments?|reservations?|scheduling)\b", re.I)),
    ("feat-payments", "Payments / checkout", re.compile(r"\b(stripe checkout|payment processing|buy courses via stripe|donate|donations?|pay(?:ments?)?|checkout|shopping cart|stripe|paypal|subscriptions?)\b", re.I)),
    ("feat-reviews", "User reviews & testimonials", re.compile(r"\b((?:leave\s+)?reviews?(?:\s+and\s+ratings)?|ratings|testimonials)\b", re.I)),
    ("feat-case-studies", "Case studies showcase", re.compile(r"\b(markdown case studies|case studies)\b", re.I)),
    ("feat-blog-cms", "Blog / CMS publishing", re.compile(r"\b(blog|cms|content management|changelog)\b", re.I)),
    ("feat-static", "Static service pages", re.compile(r"\b(static service pages|service pages)\b", re.I)),
    ("feat-newsletter", "Newsletter / waitlist signup", re.compile(r"\b(newsletter(?:\s+signup)?|waitlist(?:\s+form)?|email list)\b", re.I)),
    ("feat-charts", "Charts & CSV export", re.compile(r"\b(daily revenue charts|csv export|analytics|charts)\b", re.I)),
    ("feat-multilang", "Multi-language / localization", re.compile(r"\b(bilingual(?:\s*\([^)]+\))?|multi-?language|multilingual|localization|i18n|translations?)\b", re.I)),
    ("feat-rss", "RSS feed integration", re.compile(r"\b(rss(?:\s+episode)?\s+feed)\b", re.I)),
]

TECH_STACK_RE = re.compile(
    r"\b(Next\.js|React Native|React|Vue|Svelte|Astro|Webflow|WordPress|Shopify|Framer|Squarespace|Wix|Vercel|Netlify|Cloudflare|AWS|Supabase|Firebase|PostgreSQL|Tailwind(?:\s+CSS)?|Figma|Stripe|Resend|HubSpot|TypeScript|Flutter|OpenTable|Calendly)\b",
    re.I,
)

WORD_TO_NUM = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


def overlaps_any(start: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    return any(start < r_end and end > r_start for r_start, r_end in ranges)


def split_clauses(text: str) -> list[TextClause]:
    clauses: list[TextClause] = []
    if not text:
        return clauses
    clause_start = 0
    line_index = 0

    def push(end_idx: int):
        nonlocal clause_start
        s, e = clause_start, end_idx
        while s < e and text[s].isspace():
            s += 1
        while e > s and text[e - 1].isspace():
            e -= 1
        if e > s:
            clauses.append(TextClause(text=text[s:e], start=s, end=e, line_index=line_index))
        clause_start = end_idx

    for i, ch in enumerate(text):
        if ch == "\n":
            push(i)
            clause_start = i + 1
            line_index += 1
        elif ch in ";!?":
            push(i + 1)
        elif ch == ".":
            prev = text[max(0, i - 6) : i]
            nxt = text[i + 1] if i + 1 < len(text) else ""
            is_dec = bool(re.search(r"\d$", prev) and re.match(r"\d", nxt))
            is_js = bool(re.search(r"\.(?:js|ts|io|ai|com|org|net)$", text[max(0, i - 6) : i + 4], re.I))
            is_abbr = bool(re.search(r"\b(?:etc|approx|e\.g|i\.e|vs|mr|mrs|dr)$", prev, re.I))
            if not is_dec and not is_js and not is_abbr and (nxt == "" or nxt.isspace()):
                push(i + 1)
    push(len(text))
    return clauses


def find_clause(clauses: list[TextClause], start: int, end: int) -> Optional[TextClause]:
    for c in clauses:
        if start >= c.start and end <= c.end:
            return c
    for c in clauses:
        if start < c.end and end > c.start:
            return c
    return None


def is_negated_in_clause(clause_text: str, match_idx: int) -> bool:
    before = clause_text[:match_idx]
    low = before.lower()
    boundary = max(before.rfind(";"), low.rfind(", but "), low.rfind(" but "), low.rfind(" however "))
    local_prefix = before[boundary:] if boundary >= 0 else before
    return bool(NEGATION_CUE_RE.search(local_prefix))


def is_hedged_in_clause(clause_text: str, match_idx: int) -> tuple[bool, Optional[str]]:
    before = clause_text[:match_idx]
    last_boundary = 0
    for m in re.finditer(r"(?:,|;|\band\b|\bbut\b|\bplus\b|:|\n)", before, re.I):
        last_boundary = m.end()
    local_prefix = before[last_boundary:]
    hm = HEDGE_CUE_RE.search(local_prefix)
    if hm:
        return True, hm.group(0)
    approx = re.search(r"\b(around|roughly|approximately|approx\.?)\s*$", local_prefix, re.I)
    if approx:
        return True, approx.group(1)
    # Also check trailing "maybe" / "if possible" right after the match within the same short sub-clause
    after = clause_text[match_idx : match_idx + 40]
    trailing = re.search(r"^\s*[^,.;\n]{0,25}\b(maybe|if possible)\b", after, re.I)
    if trailing and not re.search(r"\b(?:and|but|with|plus)\b", trailing.group(0), re.I):
        return True, trailing.group(1)
    return False, None


def extract_candidates(original_request: str) -> tuple[list[CandidateExtraction], list[dict]]:
    clauses = split_clauses(original_request)
    candidates: list[CandidateExtraction] = []
    vague_hits: list[dict] = []
    vague_ranges: list[tuple[int, int]] = []
    cid = 1

    def next_cid(prefix: str) -> str:
        nonlocal cid
        val = f"{prefix}-{cid}"
        cid += 1
        return val

    # 1. Vague terms
    raw_vague = []
    for rid, pat, cat, dim, bfield, reason, quest in VAGUE_RULES:
        for m in pat.finditer(original_request):
            raw_vague.append((rid, m.group(0), m.start(), m.end(), cat, dim, bfield, reason, quest))

    raw_vague.sort(key=lambda x: (-(x[3] - x[2]), x[2]))
    title_by_cat = {
        "aesthetic": 'Subjective visual direction ("{term}")',
        "timeline": 'Unspecified timeline phrasing ("{term}")',
        "scope": 'Open-ended scope wording ("{term}")',
        "budget": 'Unclear budget expectation ("{term}")',
        "quality": 'Unmeasured quality requirement ("{term}")',
        "hedging": 'Tentative wording ("{term}")',
    }

    for rid, term, start, end, cat, dim, bfield, reason, quest in raw_vague:
        if overlaps_any(start, end, vague_ranges):
            continue
        vague_ranges.append((start, end))
        cand_id = next_cid("cand")
        hit_id = next_cid("vague")
        vague_hits.append({
            "id": hit_id,
            "findingId": cand_id,
            "term": term,
            "category": cat,
            "start": start,
            "end": end,
            "reason": reason,
            "suggestedQuestion": quest,
            "dimension": dim,
        })
        candidates.append(CandidateExtraction(
            candidate_id=cand_id,
            dimension=dim,
            brief_field_key=bfield,
            title=title_by_cat[cat].format(term=term),
            summary=reason,
            quote=term,
            start=start,
            end=end,
            vague_terms=[term],
            clarification_needed=quest,
            source_origin="client",
            has_vague=True,
            proposed_status="unclear",
        ))

    vague_hits.sort(key=lambda h: h["start"])

    # 2. Deliverables
    raw_delivs = []
    for rid, label, pat in DELIVERABLE_RULES:
        for m in pat.finditer(original_request):
            raw_delivs.append((rid, label, m.group(0), m.start(), m.end()))
    raw_delivs.sort(key=lambda x: (-(x[4] - x[3]), x[3]))
    deliv_ranges: list[tuple[int, int]] = []
    seen_delivs: set[str] = set()

    for rid, label, text_m, start, end in raw_delivs:
        if overlaps_any(start, end, deliv_ranges):
            continue
        deliv_ranges.append((start, end))
        cl = find_clause(clauses, start, end)
        lidx = start - cl.start if cl else 0
        neg = is_negated_in_clause(cl.text, lidx) if cl else False
        hedged, cue = is_hedged_in_clause(cl.text, lidx) if cl else (False, None)
        if neg:
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="deliverables",
                brief_field_key="pagesAndScope",
                title=f"Explicit exclusion: {label}",
                summary="Client explicitly stated this deliverable is out of scope.",
                quote=cl.text if cl else text_m,
                start=cl.start if cl else start,
                end=cl.end if cl else end,
                vague_terms=[],
                clarification_needed=None,
                source_origin="client",
                is_negated=True,
                has_concrete_value=True,
                proposed_status="confirmed",
            ))
        elif hedged:
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="deliverables",
                brief_field_key="projectType",
                title=f"Tentative deliverable: {label}",
                summary=f'Mentioned with hedging ("{cue or "maybe"}"), so v1 inclusion is not confirmed.',
                quote=text_m,
                start=start,
                end=end,
                vague_terms=[cue] if cue else [],
                clarification_needed=f'Should "{label}" be included in Phase 1 or deferred?',
                source_origin="client",
                is_hedged=True,
                proposed_status="unclear",
            ))
        elif label not in seen_delivs:
            seen_delivs.add(label)
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="deliverables",
                brief_field_key="projectType",
                title=f"Project format: {label}",
                summary=f'Primary deliverable format "{text_m}" is explicitly requested.',
                quote=text_m,
                start=start,
                end=end,
                vague_terms=[],
                clarification_needed=None,
                source_origin="client",
                has_concrete_value=True,
                proposed_status="confirmed",
                checklist_category="deliverable",
                checklist_label=label,
            ))

    # 3. Page count & named pages
    page_re = re.compile(
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)[- ](pages?|screens?|views?)(?:\s+(?:marketing|restaurant|dental\s+clinic|podcast)?\s*(?:website|site|app))?(?:\s*[:(\-]\s*([^.)\n]+)\)?)?",
        re.I,
    )
    for pm in page_re.finditer(original_request):
        raw_num = pm.group(1).lower()
        num = int(raw_num) if raw_num.isdigit() else WORD_TO_NUM.get(raw_num)
        unit = pm.group(2).lower()
        list_part = pm.group(3)
        start, end = pm.start(), pm.end()
        cl = find_clause(clauses, start, end)
        lidx = start - cl.start if cl else 0
        hedged, cue = is_hedged_in_clause(cl.text, lidx) if cl else (False, None)
        if num and not hedged:
            pages = []
            if list_part:
                pages = [
                    re.sub(r"^[:\-\s(]+|[\s).]+$", "", p).strip()
                    for p in re.split(r",|\band\b", list_part, flags=re.I)
                ]
                pages = [p for p in pages if 0 < len(p) <= 36]
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="deliverables",
                brief_field_key="pagesAndScope",
                title=f"{num} named {unit}: {', '.join(pages)}" if pages else f"Scope size: {num} {unit}",
                summary=(
                    f"Exact count ({num} {unit}) and named page list explicitly provided."
                    if pages
                    else f"Page/screen count ({num} {unit}) stated; exact page titles should be confirmed."
                ),
                quote=pm.group(0),
                start=start,
                end=end,
                vague_terms=[],
                clarification_needed=None if pages else "Which specific pages or screens make up that count?",
                source_origin="client",
                has_concrete_value=True,
                proposed_status="confirmed",
                page_items=pages,
                page_count=num,
            ))

    sp_match = re.search(r"\b(single[- ]page|one[- ]pager)\b", original_request, re.I)
    if sp_match:
        candidates.append(CandidateExtraction(
            candidate_id=next_cid("cand"),
            dimension="deliverables",
            brief_field_key="pagesAndScope",
            title="Scope size: Single-page layout (1 page)",
            summary="Single-page format explicitly requested.",
            quote=sp_match.group(0),
            start=sp_match.start(),
            end=sp_match.end(),
            vague_terms=[],
            clarification_needed=None,
            source_origin="client",
            has_concrete_value=True,
            proposed_status="confirmed",
            page_count=1,
            page_items=[],
        ))

    # 4. Features
    feat_ranges: list[tuple[int, int]] = []
    seen_feats: set[str] = set()
    for rid, label, pat in FEATURE_RULES:
        for fm in pat.finditer(original_request):
            s, e = fm.start(), fm.end()
            if overlaps_any(s, e, feat_ranges):
                continue
            feat_ranges.append((s, e))
            cl = find_clause(clauses, s, e)
            lidx = s - cl.start if cl else 0
            neg = is_negated_in_clause(cl.text, lidx) if cl else False
            hedged, cue = is_hedged_in_clause(cl.text, lidx) if cl else (False, None)
            mq = fm.group(0)
            if neg:
                before=original_request[cl.start:s] if cl else ""
                neg_cues=list(NEGATION_CUE_RE.finditer(before))
                ex_start=cl.start+neg_cues[-1].start() if cl and neg_cues else s
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="features",
                    brief_field_key="features",
                    title=f"Explicit exclusion: {label}",
                    summary=f'Client explicitly excluded "{label}" from scope.',
                    quote=original_request[ex_start:e],
                    start=ex_start,
                    end=e,
                    vague_terms=[],
                    clarification_needed=None,
                    source_origin="client",
                    is_negated=True,
                    has_concrete_value=True,
                    proposed_status="confirmed",
                ))
            elif hedged:
                cue_pos = cl.text.lower().rfind(cue.lower(), 0, lidx) if (cl and cue) else -1
                span_s = (cl.start + cue_pos) if (cue_pos >= 0 and cl) else s
                span_e = e
                if cue and cue.lower() in ("maybe", "if possible") and cue_pos < 0:
                    trail_m = re.search(rf"\b{re.escape(cue)}\b", original_request[e : e + 30], re.I)
                    if trail_m:
                        span_e = e + trail_m.end()
                hq = original_request[span_s:span_e]
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="features",
                    brief_field_key="features",
                    title=f"Tentative feature: {label}",
                    summary=f'Prefaced with "{cue or "hedging"}" — confirm whether included in base launch scope.',
                    quote=hq,
                    start=span_s,
                    end=span_e,
                    vague_terms=[cue] if cue else [],
                    clarification_needed=f'Is "{label}" required for launch, or should it be quoted separately as Phase 2?',
                    source_origin="client",
                    is_hedged=True,
                    proposed_status="unclear",
                ))
            elif label not in seen_feats:
                seen_feats.add(label)
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="features",
                    brief_field_key="features",
                    title=f"Feature: {label}",
                    summary="Explicitly requested in the client message.",
                    quote=mq,
                    start=s,
                    end=e,
                    vague_terms=[],
                    clarification_needed=None,
                    source_origin="client",
                    has_concrete_value=True,
                    proposed_status="confirmed",
                    checklist_category="feature",
                    checklist_label=label,
                ))

    # Feature counts ("50 features") and learning topics ("learn climate change")
    for pat, label in [
        (r"\b\d+\s+features\b", "Feature count"),
        (r"\b(?:learn|study)\s+(?:about\s+)?(?!(?:more|how|to|the|it)\b)(?P<q>[a-z]+(?:\s+(?!(?:and|or|with|for|in|on|by)\b)[a-z]+){0,2})", "Learning topic"),
    ]:
        for m in re.finditer(pat, original_request, re.I):
            g = "q" if "q" in m.re.groupindex else 0
            s, e = m.start(g), m.end(g)
            cl = find_clause(clauses, s, e)
            lidx = s - cl.start if cl else 0
            if cl and (is_negated_in_clause(cl.text, lidx) or is_hedged_in_clause(cl.text, lidx)[0]):
                continue
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"), dimension="features", brief_field_key="features",
                title=f"{label}: {m.group(g)}", summary="Explicitly stated in the client message.",
                quote=m.group(g), start=s, end=e, vague_terms=[], clarification_needed=None,
                source_origin="client", has_concrete_value=True, proposed_status="confirmed",
            ))

    # Responsive constraint
    dm_match = re.search(r"\bdesktop and mobile\b", original_request, re.I)
    resp_match = re.search(r"\b(responsive|mobile-friendly)\b", original_request, re.I)
    if dm_match or resp_match:
        m_obj = dm_match or resp_match
        assert m_obj is not None
        candidates.append(CandidateExtraction(
            candidate_id=next_cid("cand"),
            dimension="constraints",
            brief_field_key="technicalConstraints",
            title="Device targets: Desktop & mobile" if dm_match else "Responsive layout constraint",
            summary="Target device responsiveness stated in request.",
            quote=m_obj.group(0),
            start=m_obj.start(),
            end=m_obj.end(),
            vague_terms=[],
            clarification_needed=None,
            source_origin="client",
            has_concrete_value=True,
            proposed_status="confirmed",
        ))

    # 5. Dates & timelines
    date_pats = [
        re.compile(r"(?<!Black\s)(?<!Cyber\s)\b(?:(?:next|this|coming)\s+)?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)(?:\s+\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?))?\b", re.I),
        re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)(?:,?\s*\d{4})?\b", re.I),
        re.compile(r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s*\d{4})?\b", re.I),
        re.compile(r"\b20\d{2}-\d{2}-\d{2}\b"),
        re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b"),
        re.compile(r"\b(?:within|in)\s+\d+\s+(?:business\s+)?(?:days?|weeks?|months?)\b", re.I),
    ]
    date_ranges: list[tuple[int, int]] = []
    for dpat in date_pats:
        for dm in dpat.finditer(original_request):
            s, e = dm.start(), dm.end()
            if overlaps_any(s, e, date_ranges):
                continue
            date_ranges.append((s, e))
            cl = find_clause(clauses, s, e)
            lidx = s - cl.start if cl else 0
            hedged, cue = is_hedged_in_clause(cl.text, lidx) if cl else (False, None)
            ctx = original_request[max(0, s - 90) : s].lower()
            is_asset = bool(re.search(r"\b(supply|provide|send|deliver|share|copy|photography|photos|dns|assets)\b", ctx)) and not bool(
                re.search(r"\b(launch|live|website by|project by|target launch)\b", ctx)
            )
            if hedged:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="timeline",
                    brief_field_key="timeline",
                    title=f"Tentative date: {dm.group(0)}",
                    summary=f'Date is qualified by uncertain wording ("{cue or "around"}").',
                    quote=dm.group(0),
                    start=s,
                    end=e,
                    vague_terms=[cue] if cue else [],
                    clarification_needed=f"Is {dm.group(0)} a firm deadline or an approximate target?",
                    source_origin="client",
                    is_hedged=True,
                    proposed_status="unclear",
                ))
            elif is_asset:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="ownership",
                    brief_field_key="contentOwnership",
                    title=f"Client asset deadline: {dm.group(0)}",
                    summary=f"Client committed to supplying required inputs/access by {dm.group(0)}.",
                    quote=dm.group(0),
                    start=s,
                    end=e,
                    vague_terms=[],
                    clarification_needed=None,
                    source_origin="client",
                    has_concrete_value=True,
                    proposed_status="confirmed",
                ))
            else:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="timeline",
                    brief_field_key="timeline",
                    title=f"Target deadline / timeframe: {dm.group(0)}",
                    summary="Explicit target date or delivery window stated in request.",
                    quote=dm.group(0),
                    start=s,
                    end=e,
                    vague_terms=[],
                    clarification_needed=None,
                    source_origin="client",
                    has_concrete_value=True,
                    proposed_status="confirmed",
                ))

    # 6. Budgets (exact amounts are Confirmed; approximate amounts like "around 20k" are Unclear)
    _num = r"\d+(?:,\d{2,3})*(?:\.\d+)?"
    _suf = r"(?:\s?(?:k|m|lakhs?|lacs?|crores?)\b)?"
    _cur = r"(?:[$€£₹]|\bRs\.?|\bINR\b)"
    budget_pats = [
        # a currency sign or word with an amount: Rs 5000, $20k, 5000 INR, 20,000 rupees
        re.compile(
            r"(?:(?:fixed\s+)?budget(?:\s*(?::|is|of|capped at))?\s*)?(?:" + _cur + r"\s?" + _num + _suf + r"|\b" + _num + _suf + r"\s?(?:USD|EUR|GBP|INR|rupees?|dollars)\b)",
            re.I,
        ),
        # a bare amount right after the word "budget": budget 20k, budget is around 20k
        re.compile(
            r"\bbudget\b[\s:\-]*(?:(?:is|of)\s+)?(?P<amt>(?:(?:about|around|roughly|approx\.?|approximately|nearly|under|up to|upto|max|maximum|capped at)\s+)?"
            + _num + _suf + r")(?!\w|[.,]\d)(?!\s*(?:months?|weeks?|days?|hours?|pages?|users?|people|%))",
            re.I,
        ),
    ]
    budget_ranges: list[tuple[int, int]] = []
    for bpat in budget_pats:
        for bm in bpat.finditer(original_request):
            if "amt" in bpat.groupindex:
                s, e = bm.start("amt"), bm.end("amt")
            else:
                s, e = bm.start(), bm.end()
            if overlaps_any(s, e, vague_ranges) or overlaps_any(s, e, budget_ranges):
                continue
            if "amt" in bpat.groupindex:
                _amt = bm.group("amt")
                _digits = re.search(_num, _amt)
                _val = float(_digits.group(0).replace(",", "")) if _digits else 0
                if _val < 100 and not re.search(r"\d\s?(?:k|m|lakhs?|lacs?|crores?)\b", _amt, re.I):
                    continue
            prev = original_request[max(0, s - 20) : s]
            cue = None
            am = re.search(r"\b(around|roughly|approx\.?|approximately|about|nearly)\s*$", prev, re.I)
            if am:
                s = s - (len(prev) - am.start())
                cue = am.group(1)
            q = original_request[s:e].strip()
            if cue is None:
                inner = re.search(r"\b(around|roughly|approx\.?|approximately|about|nearly)\b", q, re.I)
                if inner:
                    cue = inner.group(1)
            if cue is None:
                cl = find_clause(clauses, s, e)
                if cl:
                    h, c2 = is_hedged_in_clause(cl.text, s - cl.start)
                    if h:
                        cue = c2
            budget_ranges.append((s, e))
            if cue:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="constraints",
                    brief_field_key="budget",
                    title=f"Budget (approximate): {q}",
                    summary=f'Budget is qualified by uncertain wording ("{cue}").',
                    quote=q,
                    start=s,
                    end=e,
                    vague_terms=[cue],
                    clarification_needed=f"Is {q} a firm limit or an approximate figure?",
                    source_origin="client",
                    is_hedged=True,
                    proposed_status="unclear",
                ))
            else:
                candidates.append(CandidateExtraction(
                    candidate_id=next_cid("cand"),
                    dimension="constraints",
                    brief_field_key="budget",
                    title=f"Budget constraint: {q}",
                    summary="Explicit monetary budget stated in request.",
                    quote=q,
                    start=s,
                    end=e,
                    vague_terms=[],
                    clarification_needed=None,
                    source_origin="client",
                    has_concrete_value=True,
                    proposed_status="confirmed",
                ))

    # 7. Tech stack
    seen_tech: set[str] = set()
    for tm in TECH_STACK_RE.finditer(original_request):
        s, e = tm.start(), tm.end()
        cl = find_clause(clauses, s, e)
        lidx = s - cl.start if cl else 0
        if cl and is_negated_in_clause(cl.text, lidx):
            continue
        canon = tm.group(0)
        if canon.lower() not in seen_tech:
            seen_tech.add(canon.lower())
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="constraints",
                brief_field_key="technicalConstraints",
                title=f"Platform / tool constraint: {canon}",
                summary="Explicit platform, framework, hosting, or integration tool named.",
                quote=canon,
                start=s,
                end=e,
                vague_terms=[],
                clarification_needed=None,
                source_origin="client",
                has_concrete_value=True,
                proposed_status="confirmed",
            ))

    # 8. Ownership
    for cl in clauses:
        cm = re.search(
            r"\b(?:client(?:\s*\([^)]+\))?|we|i)\s+(?:will\s+|already\s+)?(?:supply|provide|send|deliver|share|have|write)\b[^.!?\n]*",
            cl.text,
            re.I,
        )
        if cm:
            matched = cm.group(0)
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="ownership",
                brief_field_key="contentOwnership",
                title="Client responsibility stated",
                summary="Client explicitly takes responsibility for supplying listed inputs.",
                quote=matched,
                start=cl.start + cm.start(),
                end=cl.start + cm.end(),
                vague_terms=[],
                clarification_needed=None,
                source_origin="client",
                has_concrete_value=True,
                proposed_status="confirmed",
            ))
        bm = re.search(
            r"\b(?:you|developer|agency|team)\s+(?:will\s+)?(?:handle|build|provide|manage|set up|deploy)\b[^.!?\n]*",
            cl.text,
            re.I,
        )
        if bm:
            matched = bm.group(0)
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="ownership",
                brief_field_key="contentOwnership",
                title="Builder responsibility stated",
                summary="Builder/developer deliverable responsibility is explicitly assigned.",
                quote=matched,
                start=cl.start + bm.start(),
                end=cl.start + bm.end(),
                vague_terms=[],
                clarification_needed=None,
                source_origin="client",
                has_concrete_value=True,
                proposed_status="confirmed",
            ))

    # 9. Business purpose & Acceptance criteria
    for pat in [
        re.compile(r"\b(?:B2B\s+SaaS|SaaS)\b", re.I),
        re.compile(r"\bfor\s+students(?:\s+(?:where|to)\s+[^,.!?\n]{3,60})?", re.I),
        re.compile(r"\bfor\s+(?:my|our|a|local|handmade)\s+[a-z](?:(?!\s+(?:and|but|with)\b)[a-z\s]){2,32}\b(?!-)", re.I),
        re.compile(r"\bClient\s*\([^)]+\)", re.I),
    ]:
        pm = pat.search(original_request)
        if pm:
            pq = pm.group(0).strip()
            candidates.append(CandidateExtraction(
                candidate_id=next_cid("cand"),
                dimension="definition_of_done",
                brief_field_key="goalAndAudience",
                title=f"Business context / audience: {pq}",
                summary="Business domain or target audience cue stated in the request.",
                quote=pq,
                start=pm.start(),
                end=pm.start() + len(pq),  # Exclude trailing whitespace removed by strip().
                vague_terms=[],
                clarification_needed=None,
                source_origin="client",
                has_concrete_value=True,
                proposed_status="confirmed",
            ))
            break

    for dm in re.finditer(
        r"\b(?:acceptance criteria\s*:[^.\n]+|passes lighthouse[^.\n]+|qa sign-off|verified in staging|staging link for qa sign-off)\b",
        original_request,
        re.I,
    ):
        dq = dm.group(0).strip()
        candidates.append(CandidateExtraction(
            candidate_id=next_cid("cand"),
            dimension="definition_of_done",
            brief_field_key="definitionOfDone",
            title="Acceptance / QA criteria stated",
            summary="Measurable verification or sign-off gate explicitly defined.",
            quote=dq,
            start=dm.start(),
            end=dm.end(),
            vague_terms=[],
            clarification_needed=None,
            source_origin="client",
            has_concrete_value=True,
            proposed_status="confirmed",
        ))

    from .scope_review import refine
    refine(original_request, clauses, candidates, vague_hits, CandidateExtraction, next_cid)
    return candidates, vague_hits
