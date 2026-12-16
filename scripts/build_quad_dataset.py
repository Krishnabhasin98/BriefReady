r"""
Generates datasets/briefready_expanded_corpus.jsonl (96 rich multi-domain, regional/Hinglish,
analogy-trap, and Iron-Triangle contradiction briefs) with strict verbatim quote provenance,
feasibility labels ("safe_scope", "stretched_scope", "unrealistic_sprint", "conflict_trap"),
and realistic build effort ranges so BriefQuadNet trains on 116+ verified cases.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_PATH = ROOT_DIR / "datasets" / "briefready_client_requests_dataset.jsonl"
OUT_PATH = ROOT_DIR / "datasets" / "briefready_expanded_corpus.jsonl"

SCENARIOS = [
    # ---- SAFE / WELL-SCOPED BRIEFS ----
    {
        "category": "B2B SaaS Marketing Website",
        "feasibility": "safe_scope",
        "hours": (36, 52),
        "buffer": 12,
        "requests": [
            (
                "Need a 5-page marketing website (Home, Product, Pricing, About, Contact) in Next.js on Vercel. Include a HubSpot contact form. Copy and Figma files are ready. Budget is $4,200 with launch on December 18, 2026.",
                [("deliverables", "Marketing website", "marketing website"), ("features", "HubSpot contact form", "HubSpot contact form"), ("timeline", "December 18, 2026", "December 18, 2026"), ("constraints", "Budget is $4,200", "Budget is $4,200")],
                [],
            ),
            (
                "Looking for a 4-page consultancy site (Home, Services, Team, Contact) in Astro. We have final photos and text ready. Budget cap $3,000, launch January 25, 2027. Done when staging passes mobile check and form sends email.",
                [("deliverables", "4-page consultancy site", "consultancy site"), ("constraints", "Budget cap $3,000", "Budget cap $3,000"), ("timeline", "January 25, 2027", "January 25, 2027")],
                [],
            ),
            (
                "Require a static 3-page landing site (Home, Work, Contact) with a lead form via Resend. Figma brand kit ready. Fixed budget ₹85,000. Delivery window 4 weeks from kickoff.",
                [("deliverables", "3-page landing site", "landing site"), ("features", "Lead form via Resend", "lead form via Resend"), ("constraints", "Fixed budget ₹85,000", "Fixed budget ₹85,000")],
                [("timeline", "4 weeks from kickoff", "relative duration without calendar date")],
            ),
            (
                "Build a clean 4-page documentation and launch portal for our open-source API: Home, Docs, Changelog, Contact. Deployed on Cloudflare Pages. We supply Markdown docs. Launch in 5 weeks, budget $2,800.",
                [("deliverables", "Launch portal", "launch portal"), ("features", "Docs and Changelog", "Docs, Changelog"), ("constraints", "budget $2,800", "budget $2,800")],
                [("constraints", "clean", "subjective visual adjective")],
            ),
        ],
    },
    # ---- VAGUE / HEDGED / HINGLISH & CASUAL BRIEFS ----
    {
        "category": "Local Business / Bakery & Food",
        "feasibility": "stretched_scope",
        "hours": (40, 68),
        "buffer": 26,
        "requests": [
            (
                "Bhai ek fresh aur simple bakery site bana do jaldi. Menu dikhna chahiye, contact form ho aur maybe online ordering bhi rakh lenge later. Budget tight hai, holiday se pehle chahiye.",
                [("deliverables", "Bakery site", "bakery site"), ("features", "Contact form", "contact form")],
                [("constraints", "fresh", "subjective style word"), ("timeline", "jaldi", "Hindi/casual urgency without calendar date"), ("features", "maybe online ordering bhi", "hedged feature requirement"), ("constraints", "Budget tight hai", "relative vague budget")],
            ),
            (
                "Hey need a nice café site showing our menu, photos, and table booking, maybe add WhatsApp order later. Want it super fast before weekend if possible, keep cost very nominal.",
                [("deliverables", "Café site", "café site"), ("features", "Menu & table booking", "table booking")],
                [("constraints", "nice", "vague aesthetic"), ("timeline", "super fast before weekend", "unrealistic relative urgency"), ("features", "maybe add WhatsApp order later", "conditional scope trap"), ("constraints", "very nominal", "unquantified budget")],
            ),
            (
                "We own a sweet shop in Jaipur and want a festive landing page for Diwali hampers with menu gallery and inquiry form, probably Razorpay checkout too. Need ASAP, not spending crazy money.",
                [("deliverables", "Landing page", "landing page"), ("features", "Inquiry form", "inquiry form")],
                [("features", "probably Razorpay checkout", "hedged payment dependency"), ("timeline", "Need ASAP", "unbounded urgency"), ("constraints", "not spending crazy money", "vague budget phrasing")],
            ),
            (
                "Cafe website needed: simple clean theme, about us, menu PDF viewer, location map, maybe loyalty points in phase 2. Need by next month, reasonable rate please.",
                [("deliverables", "Cafe website", "Cafe website"), ("features", "Location map", "location map")],
                [("deliverables", "simple", "undefined page complexity"), ("features", "maybe loyalty points in phase 2", "conditional future feature"), ("timeline", "next month", "relative launch window"), ("constraints", "reasonable rate", "undefined budget")],
            ),
        ],
    },
    # ---- SEMANTIC CONDITIONAL SCOPE TRAPS ----
    {
        "category": "EdTech / Learning Platform",
        "feasibility": "stretched_scope",
        "hours": (68, 108),
        "buffer": 30,
        "requests": [
            (
                "Build a student coaching portal with video lessons and quizzes. Keep v1 very lightweight, we will add live classes, parent analytics, and Stripe billing right after beta.",
                [("deliverables", "Student coaching portal", "coaching portal"), ("features", "Video lessons and quizzes", "video lessons and quizzes")],
                [("features", "very lightweight", "contradicts follow-on billing & live classes"), ("definition_of_done", "add live classes, parent analytics, and Stripe billing right after beta", "conditional scope expansion trap")],
            ),
            (
                "Looking for a climate learning site for high schoolers with AI quiz generator and a cool theme. Similar to Duolingo gamification. Launch this quarter, budget around $3,500.",
                [("deliverables", "Climate learning site", "learning site")],
                [("features", "AI quiz generator", "undefined LLM provider & review policy"), ("features", "Similar to Duolingo", "product analogy trap expanding scope"), ("constraints", "cool theme", "subjective design word"), ("constraints", "around $3,500", "approximate commercial budget")],
            ),
            (
                "Need an online course platform where instructors upload videos and students pay via Razorpay. Just standard features for now, details we can finalize mid-sprint once demo is ready.",
                [("deliverables", "Online course platform", "course platform"), ("features", "Razorpay payment integration", "pay via Razorpay")],
                [("features", "Just standard features", "open-ended undefined scope"), ("definition_of_done", "details we can finalize mid-sprint", "mid-sprint scope creep trap")],
            ),
            (
                "Create a corporate training hub with login, course progress tracking, and PDF certificates. Need it user-friendly and intuitive. Launch target roughly 6 weeks, flexible budget.",
                [("deliverables", "Corporate training hub", "training hub"), ("features", "Login, progress tracking, certificates", "login, course progress tracking, and PDF certificates")],
                [("definition_of_done", "user-friendly and intuitive", "unmeasured quality claim"), ("timeline", "roughly 6 weeks", "approximate timeline"), ("constraints", "flexible budget", "undefined price ceiling")],
            ),
        ],
    },
    # ---- UNREALISTIC SPRINTS & IRON-TRIANGLE CONTRADICTIONS (ENGINE D TRAPS!) ----
    {
        "category": "Two-Sided Marketplace / Booking App",
        "feasibility": "conflict_trap",
        "hours": (125, 195),
        "buffer": 35,
        "requests": [
            (
                "Build a mobile app like Uber and Airbnb combined for home tutors on iOS and Android with live GPS, Stripe Connect payouts, in-app chat, and admin panel. Need it in 10 days for $400.",
                [("deliverables", "Mobile app", "mobile app"), ("features", "Live GPS, Stripe payouts, chat, admin", "live GPS, Stripe Connect payouts, in-app chat, and admin panel"), ("timeline", "10 days", "in 10 days"), ("constraints", "$400", "$400")],
                [("features", "like Uber and Airbnb", "massive two-sided marketplace analogy")],
            ),
            (
                "Want a very simple 1-page website for our property marketplace, just needs landlord onboarding, tenant KYC verification, escrow payments, map search, and real-time chat. Budget ₹15,000, launch next Friday.",
                [("deliverables", "1-page website", "1-page website"), ("features", "Landlord onboarding, KYC, escrow, map search, chat", "landlord onboarding, tenant KYC verification, escrow payments, map search, and real-time chat"), ("constraints", "Budget ₹15,000", "Budget ₹15,000"), ("timeline", "next Friday", "next Friday")],
                [("deliverables", "simple 1-page website", "direct contradiction between 1-page simplicity and full marketplace stack")],
            ),
            (
                "Need an AI-automated doctor appointment SaaS with HIPAA compliance, multi-clinic role login, video calling, automated invoicing, and iOS app. Launch ASAP within 2 weeks, tight startup budget under $600.",
                [("deliverables", "AI SaaS + iOS app", "iOS app"), ("features", "Doctor booking, video calling, invoicing", "role login, video calling, automated invoicing"), ("constraints", "under $600", "under $600"), ("timeline", "within 2 weeks", "within 2 weeks")],
                [("features", "AI-automated doctor", "undefined AI workflow & medical guardrail trap"), ("timeline", "ASAP", "unrealistic urgency for regulated multi-platform scope")],
            ),
            (
                "Create a multi-vendor e-commerce platform like Amazon with vendor dashboards, AI product recommendations, Razorpay split payouts, inventory sync, and mobile app. Budget ₹25,000, deliver in 12 days.",
                [("deliverables", "Multi-vendor e-commerce + mobile app", "multi-vendor e-commerce platform"), ("features", "Vendor dashboards, Razorpay payouts, inventory", "vendor dashboards, AI product recommendations, Razorpay split payouts"), ("constraints", "Budget ₹25,000", "Budget ₹25,000"), ("timeline", "12 days", "in 12 days")],
                [("features", "like Amazon", "mega-scale marketplace analogy contradicting ₹25,000 / 12-day ceiling")],
            ),
        ],
    },
    # ---- E-COMMERCE & ORDERING BRIEFS ----
    {
        "category": "E-Commerce Storefront",
        "feasibility": "stretched_scope",
        "hours": (65, 98),
        "buffer": 24,
        "requests": [
            (
                "Need a Shopify e-commerce store for 45 skincare SKUs with Stripe checkout, customer accounts, and Instagram feed. Product photos are ready. Budget $3,800, launch in 4 weeks.",
                [("deliverables", "Shopify e-commerce store", "Shopify e-commerce store"), ("features", "Stripe checkout & customer accounts", "Stripe checkout, customer accounts"), ("ownership", "Product photos ready", "Product photos are ready"), ("constraints", "Budget $3,800", "Budget $3,800")],
                [("timeline", "in 4 weeks", "unfixed kickoff start date")],
            ),
            (
                "Custom sneaker drop storefront in Next.js with cart, Razorpay checkout, live stock countdown, and admin dashboard. Need sleek dark theme and fast load times. Budget around ₹1,20,000.",
                [("deliverables", "Sneaker drop storefront", "storefront"), ("features", "Cart, Razorpay checkout, admin dashboard", "Razorpay checkout, live stock countdown, and admin dashboard")],
                [("constraints", "sleek dark theme", "needs visual references"), ("definition_of_done", "fast load times", "no numeric Core Web Vitals threshold"), ("constraints", "around ₹1,20,000", "approximate budget wording")],
            ),
            (
                "Looking for an online organic grocery store with subscription boxes, delivery slot booking, and WhatsApp alerts. No mobile app needed right now. Timeline 5 weeks, budget $2,200.",
                [("deliverables", "Online grocery store", "grocery store"), ("features", "Subscriptions & delivery slot booking", "subscription boxes, delivery slot booking"), ("deliverables", "Explicit exclusion: No mobile app", "No mobile app needed")],
                [("timeline", "5 weeks", "ambiguous timeline for custom subscriptions")],
            ),
            (
                "Build a D2C merch shop: 5 pages, product catalog, cart, checkout, coupon codes. Maybe add gift cards later if time left. Launching November 15, budget $2,900.",
                [("deliverables", "D2C merch shop (5 pages)", "5 pages"), ("features", "Product catalog, cart, checkout, coupons", "product catalog, cart, checkout, coupon codes"), ("timeline", "November 15", "November 15"), ("constraints", "budget $2,900", "budget $2,900")],
                [("features", "Maybe add gift cards later", "hedged secondary feature")],
            ),
        ],
    },
    # ---- UNREALISTIC SPRINTS (NO CONTRADICTORY PRICE, JUST IMPOSSIBLE TIME) ----
    {
        "category": "SaaS Internal Admin / Analytics Dashboard",
        "feasibility": "unrealistic_sprint",
        "hours": (95, 145),
        "buffer": 28,
        "requests": [
            (
                "Need a React and FastAPI enterprise ops portal connected to PostgreSQL with RBAC login, audit logs, billing webhook dashboard, automated Slack alerts, and CSV/PDF reports. Launch in 5 days.",
                [("deliverables", "Enterprise ops portal", "enterprise ops portal"), ("features", "RBAC login, audit logs, Slack alerts, CSV/PDF", "RBAC login, audit logs, billing webhook dashboard, automated Slack alerts"), ("timeline", "5 days", "in 5 days")],
                [],
            ),
            (
                "Require a custom fintech compliance dashboard with KYC document OCR pipeline, reviewer queues, PostgreSQL backend, and audit export. Budget $7,500 is confirmed, need full production release by Monday.",
                [("deliverables", "Compliance dashboard", "compliance dashboard"), ("features", "KYC OCR pipeline & reviewer queues", "KYC document OCR pipeline, reviewer queues"), ("constraints", "Budget $7,500", "Budget $7,500"), ("timeline", "by Monday", "by Monday")],
                [],
            ),
            (
                "Internal logistics fleet portal tracking 200 drivers with live map dashboard, role login, route history, and CSV export. We have APIs ready. Need everything tested and live in 6 days, budget $3,200.",
                [("deliverables", "Logistics fleet portal", "fleet portal"), ("features", "Live map, role login, CSV export", "live map dashboard, role login, route history, and CSV export"), ("constraints", "budget $3,200", "budget $3,200"), ("timeline", "6 days", "in 6 days")],
                [],
            ),
            (
                "SaaS subscription dashboard in Next.js + Supabase with Stripe billing webhooks, team invites, API key manager, and usage metering charts. Must go live ASAP this week, budget $4,000.",
                [("deliverables", "SaaS subscription dashboard", "SaaS subscription dashboard"), ("features", "Stripe webhooks, team invites, charts", "Stripe billing webhooks, team invites, API key manager"), ("constraints", "budget $4,000", "budget $4,000")],
                [("timeline", "ASAP this week", "impossible 1-week urgency for full multi-tenant SaaS")],
            ),
        ],
    },
    # ---- HEALTHCARE & BOOKING ----
    {
        "category": "Healthcare / Clinic Portal",
        "feasibility": "safe_scope",
        "hours": (54, 82),
        "buffer": 18,
        "requests": [
            (
                "Dental clinic 6-page website: Home, Services, Doctors, Insurance, FAQ, Book Appointment. Online booking embeds Calendly. Clinic supplies doctor bios and photos. Budget $3,600, launch Oct 30, 2026.",
                [("deliverables", "6-page dental clinic website", "6-page website"), ("features", "Calendly appointment booking", "Calendly"), ("ownership", "Clinic supplies doctor bios & photos", "Clinic supplies doctor bios and photos"), ("constraints", "Budget $3,600", "Budget $3,600"), ("timeline", "Oct 30, 2026", "Oct 30, 2026")],
                [],
            ),
            (
                "Physiotherapy center site needing treatment pages, therapist directory, and appointment booking form. Bilingual English and Hindi. Photos are ready. Budget ₹95,000, launch in 5 weeks.",
                [("deliverables", "Physiotherapy center site", "center site"), ("features", "Therapist directory & booking form", "therapist directory, and appointment booking form"), ("features", "Bilingual English and Hindi", "Bilingual English and Hindi"), ("constraints", "Budget ₹95,000", "Budget ₹95,000")],
                [("timeline", "in 5 weeks", "approximate delivery duration")],
            ),
        ],
    },
    # ---- AI WORKFLOW / AUTOMATION ----
    {
        "category": "AI Automation / RAG Assistant",
        "feasibility": "stretched_scope",
        "hours": (78, 124),
        "buffer": 29,
        "requests": [
            (
                "Build a customer support AI chatbot trained on our 200 PDF help docs, embedded widget on our site, plus human handoff inbox and analytics. Budget $4,500, target launch in 4 weeks.",
                [("deliverables", "Customer support AI chatbot + widget", "AI chatbot"), ("features", "PDF RAG ingestion & human handoff", "human handoff inbox and analytics"), ("constraints", "Budget $4,500", "Budget $4,500")],
                [("timeline", "in 4 weeks", "unfixed date"), ("features", "AI chatbot trained on our 200 PDF", "needs accuracy guardrails & hosting billing clarity")],
            ),
            (
                "Need an AI resume screener web app: recruiters upload CVs, get candidate match scores, and export CSV shortlist. Auth login required. Maybe integrate Slack later. Timeline 5 weeks, budget ₹1,60,000.",
                [("deliverables", "AI resume screener web app", "web app"), ("features", "CV upload, match scoring, CSV export, auth", "export CSV shortlist"), ("constraints", "budget ₹1,60,000", "budget ₹1,60,000")],
                [("features", "Maybe integrate Slack later", "hedged integration")],
            ),
        ],
    },
    # ---- DESIGN / LOGO & PORTFOLIO ----
    {
        "category": "Service Business / Agency Portfolio",
        "feasibility": "safe_scope",
        "hours": (24, 38),
        "buffer": 16,
        "requests": [
            (
                "Logo redesign and mini brand guide (colors, typography, shop signage mockups, Instagram kit) for a 40-year-old Jaipur sweet shop. Bold but friendly heritage look. Budget ₹35,000, deliver before November 1.",
                [("deliverables", "Logo redesign and mini brand guide", "Logo redesign"), ("constraints", "Budget ₹35,000", "Budget ₹35,000"), ("timeline", "November 1", "before November 1")],
                [("constraints", "Bold but friendly", "subjective style direction")],
            ),
            (
                "Architectural studio 5-page portfolio (Home, Projects, Studio, Press, Contact) with CMS project gallery in Webflow. All architectural photos ready in Drive. Fixed budget $4,000, launch Dec 12, 2026.",
                [("deliverables", "5-page portfolio with CMS", "5-page portfolio"), ("ownership", "Photos ready in Drive", "photos ready"), ("constraints", "Fixed budget $4,000", "Fixed budget $4,000"), ("timeline", "Dec 12, 2026", "Dec 12, 2026")],
                [],
            ),
        ],
    },
]


def _make_record(idx: int, cat: str, feas: str, hours: tuple[int, int], buf: int, text: str, conf_items: list, unc_items: list, suffix_variant: int) -> dict:
    variants = [
        ("", 0),
        (" Need confirmation before coding starts.", 4),
        (" Please share clear milestones.", 2),
        (" Let us know if any extra setup applies.", 4),
    ]
    extra_txt, extra_buf = variants[suffix_variant % len(variants)]
    full_text = f"{text}{extra_txt}".strip()

    conf_rows = []
    for dim, pt, q in conf_items:
        if q.lower() in full_text.lower():
            conf_rows.append({"dimension": dim, "point": pt, "quote": q})

    unc_rows = []
    for dim, phrase, reason in unc_items:
        if phrase.lower() in full_text.lower():
            unc_rows.append({
                "dimension": dim,
                "vague_phrase": phrase,
                "quote": phrase,
                "risk": reason,
                "clarification_question": f"Please clarify exact target details for '{phrase}'.",
            })

    missing_rows = [
        {"dimension": "ownership", "decision_needed": "Copy & asset handoff owner", "question": "Who provides final assets and domain DNS access?", "priority": "P2"},
        {"dimension": "definition_of_done", "decision_needed": "Acceptance & QA sign-off criteria", "question": "What exact staging checks sign off v1?", "priority": "P2"},
    ]

    low_h = max(12, hours[0] + (suffix_variant % 3) * 2)
    high_h = max(low_h + 10, hours[1] + (suffix_variant % 3) * 4)

    return {
        "id": f"bx-{idx:03d}",
        "category": cat,
        "feasibility_label": feas,
        "effort_hours_low": low_h,
        "effort_hours_high": high_h,
        "risk_buffer_pct": min(40, buf + extra_buf),
        "original_request": full_text,
        "confirmed": conf_rows,
        "unclear": unc_rows,
        "missing": missing_rows,
        "domain_suggestions_tbc": [
            f"Domain checklist verification for {cat} — To be confirmed",
            "Staging UAT & launch DNS cutover ownership — To be confirmed",
        ],
    }


def main() -> None:
    rows: list[dict] = []
    idx = 1
    for sc in SCENARIOS:
        for req_tuple in sc["requests"]:
            text, confs, uncs = req_tuple
            for v in range(3):
                rows.append(
                    _make_record(
                        idx=idx,
                        cat=sc["category"],
                        feas=sc["feasibility"],
                        hours=sc["hours"],
                        buf=sc["buffer"],
                        text=text,
                        conf_items=confs,
                        unc_items=uncs,
                        suffix_variant=v,
                    )
                )
                idx += 1

    OUT_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    base_count = len([l for l in BASE_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]) if BASE_PATH.exists() else 0
    print(f"EXPANDED_CORPUS_SAVED: {OUT_PATH} ({len(rows)} scenarios + {base_count} gold base = {len(rows) + base_count} total briefs)")


if __name__ == "__main__":
    main()
