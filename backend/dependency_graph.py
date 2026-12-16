"""
Task 4 · Feature Dependency Knowledge Graph Engine (Augments Engine A).

Maps client-named or tentatively hedged features (e.g., "Payments", "Online Ordering",
"Booking", "Authentication", "AI Automation") to unmentioned technical prerequisites
with conditional failure probabilities and hidden effort hours.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .extractor import CandidateExtraction
from .schemas import DependencyInsight


@dataclass(frozen=True)
class DependencyEdge:
    trigger_pattern: re.Pattern[str]
    source_feature: str
    prerequisite: str
    probability: float
    added_hours: int
    rationale: str
    clarification_question: str
    check_present: re.Pattern[str]


DEPENDENCY_EDGES: list[DependencyEdge] = [
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(online ordering|food ordering|order online|cart|checkout|stripe|razorpay|pay(?:ments?)?|subscriptions?)\b", re.I),
        source_feature="Payments / Online Ordering",
        prerequisite="Payment Gateway KYC, Webhook Idempotency & Tax Rules",
        probability=0.94,
        added_hours=8,
        rationale="Checkout fails in production without merchant KYC approval, server-side webhook signature checks, and regional tax/shipping rules.",
        clarification_question="Which payment gateway account (Stripe/Razorpay) will we integrate, and how should taxes and failed webhook retries behave?",
        check_present=re.compile(r"\b(webhook|tax|kyc|refund|idempot)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(online ordering|e-?commerce|storefront|online store|inventory|catalog|sku)\b", re.I),
        source_feature="Ordering / E-Commerce",
        prerequisite="Inventory State, Order Notifications & Cancellation Policy",
        probability=0.89,
        added_hours=6,
        rationale="Ordering portals stall post-launch when stock limits, kitchen/fulfillment status updates, and cancellation cutoffs aren't defined.",
        clarification_question="How will stock availability and order cancellation/refund requests be managed after checkout?",
        check_present=re.compile(r"\b(inventory|stock|cancel|refund|fulfill)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(book(?:ing)?|appointment|reservation|calendly|opentable|schedule|slot)\b", re.I),
        source_feature="Booking / Scheduling",
        prerequisite="Availability Slot Locking, Timezone & Reminder Emails",
        probability=0.92,
        added_hours=7,
        rationale="Double-bookings and timezone bugs occur if atomic slot locks and confirmation/reminder notifications aren't scoped upfront.",
        clarification_question="Should booking connect to an existing calendar/EHR API with conflict locking and automated email/SMS reminders?",
        check_present=re.compile(r"\b(timezone|reminder|conflict|ical|calendar sync)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(log ?in|sign ?up|auth(?:entication)?|user accounts?|customer accounts?|role-?based|rbac|portal|oauth)\b", re.I),
        source_feature="Accounts / Auth",
        prerequisite="Password Reset, Email Verification & Role Access Boundaries",
        probability=0.95,
        added_hours=6,
        rationale="Authentication almost always expands silently when forgot-password emails, session expiry, and admin-vs-user permissions are assumed.",
        clarification_question="Which login method (email/password vs OAuth), email verification flow, and exact user roles are mandatory for v1?",
        check_present=re.compile(r"\b(password reset|forgot password|email verification|rbac|permissions list)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(ai[- ]automated|ai[- ]powered|chatbot|llm|rag|gpt|recommend|resume screener)\b", re.I),
        source_feature="AI / LLM Workflow",
        prerequisite="LLM API Cost Ownership, Latency Guardrails & Output Fallback",
        probability=0.96,
        added_hours=10,
        rationale="AI features cause budget overruns and hallucination incidents without API billing ownership, rate caps, and human-review fallbacks.",
        clarification_question="Who pays ongoing LLM API usage fees, what accuracy/citation bar is needed, and what fallback handles timeouts?",
        check_present=re.compile(r"\b(api cost|token|guardrail|rate limit|fallback|hallucination)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(mobile app|ios app|android app|react native|flutter)\b", re.I),
        source_feature="Mobile App Delivery",
        prerequisite="Apple / Google Developer Accounts, Push Keys & Store Review Buffer",
        probability=0.91,
        added_hours=8,
        rationale="App Store and Play Store approvals routinely add 5–10 days plus privacy disclosure requirements not accounted for in web timelines.",
        clarification_question="Do you already hold active Apple Developer and Google Play Store organization accounts with review time budgeted?",
        check_present=re.compile(r"\b(app store|play store|developer account|testflight|apk)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(marketplace|multi[- ]?vendor|two[- ]?sided|like airbnb|like uber|like amazon|payout)\b", re.I),
        source_feature="Multi-Sided Marketplace",
        prerequisite="Seller Onboarding, Split Payouts & Dispute Moderation",
        probability=0.97,
        added_hours=18,
        rationale="Marketplace analogies conceal dual onboarding flows, split payouts/escrow KYC, and buyer-seller dispute resolution.",
        clarification_question="How will providers get vetted, split payouts settled, and disputes handled in v1 without manual ops breakdown?",
        check_present=re.compile(r"\b(split payout|stripe connect|escrow|moderation|dispute)\b", re.I),
    ),
    DependencyEdge(
        trigger_pattern=re.compile(r"\b(cms|blog|menu(?:\s+management)?|admin panel|dashboard)\b", re.I),
        source_feature="CMS / Admin Panel",
        prerequisite="Editor Permissions, Rich-Text Image Uploads & Backup Flow",
        probability=0.84,
        added_hours=5,
        rationale="Content admin panels require image hosting/CDN sizing limits and non-technical editor guardrails before client handoff.",
        clarification_question="What content items must non-technical staff edit themselves after launch, and who stores uploaded media?",
        check_present=re.compile(r"\b(cloudinary|s3|cdn|upload limit|markdown)\b", re.I),
    ),
]


def infer_dependency_insights(
    request_text: str,
    user_specifications: str,
    candidates: list[CandidateExtraction],
) -> tuple[list[DependencyInsight], int]:
    """
    Infers ranked unmentioned prerequisite dependencies from confirmed + hedged prompt signals.
    Returns (sorted_dependencies[:6], total_hidden_hours).
    """
    combined = f"{request_text}\n{user_specifications}".strip()
    active_cands_text = " ".join(
        f"{c.title} {c.quote or ''}" for c in candidates if not c.is_negated
    )
    corpus = f"{combined} {active_cands_text}"

    seen_prereqs: set[str] = set()
    results: list[DependencyInsight] = []
    hidden_hours = 0

    for edge in DEPENDENCY_EDGES:
        if edge.trigger_pattern.search(corpus) and not edge.check_present.search(combined):
            if edge.prerequisite in seen_prereqs:
                continue
            seen_prereqs.add(edge.prerequisite)
            hidden_hours += edge.added_hours
            results.append(
                DependencyInsight(
                    sourceFeature=edge.source_feature,
                    prerequisite=edge.prerequisite,
                    likelihoodPct=int(round(edge.probability * 100)),
                    hiddenHours=edge.added_hours,
                    rationale=edge.rationale,
                    clarificationQuestion=edge.clarification_question,
                )
            )

    results.sort(key=lambda d: (-d.likelihoodPct, -d.hiddenHours))
    return results[:6], hidden_hours
