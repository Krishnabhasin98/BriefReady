"""
Recommender Engine + Credit-Frugal Adaption AI Web Intelligence + Cost Estimator Seed.
Helps developers decide WHAT to do next, WHICH build path to follow, and seeds
transparent Cost & Effort Estimate parameters without assuming unconfirmed client commitments.
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

from .schemas import (
    EstimatorSeed,
    ExecutionPathOption,
    RecommendationPlanResponse,
    RecommenderActionItem,
    RecommendRequestPayload,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
WEB_BENCHMARKS_PATH = ROOT_DIR / "datasets" / "briefready_domain_benchmarks_web.json"
RECOMMENDER_CACHE_PATH = ROOT_DIR / "datasets" / "recommender_web_cache.json"


class ProjectRecommenderEngine:
    def __init__(self) -> None:
        self.curated_refs: list[dict] = []
        if WEB_BENCHMARKS_PATH.exists():
            try:
                self.curated_refs = json.loads(WEB_BENCHMARKS_PATH.read_text(encoding="utf-8"))
            except Exception:
                self.curated_refs = []

    def _load_cache(self) -> dict:
        if RECOMMENDER_CACHE_PATH.exists():
            try:
                return json.loads(RECOMMENDER_CACHE_PATH.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_cache(self, cache: dict) -> None:
        RECOMMENDER_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECOMMENDER_CACHE_PATH.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")

    def _get_api_key(self) -> str:
        return (
            os.environ.get("TINYFISH_API_KEY", "").strip()
            or os.environ.get("ADAPTION_WEB_API_KEY", "").strip()
        )

    def _query_web_cached(
        self,
        category: str,
        keywords_text: str,
        allow_live_web: bool,
    ) -> tuple[list[str], list[str], str]:
        """
        Reads cached Adaption AI web architecture recommendations first.
        Only hits live web search when allow_live_web=True AND
        not yet cached for this domain/topic (max 1 lightweight query per unique domain).
        """
        cat_key = re.sub(r"[^a-z0-9]+", "_", category.lower()).strip("_") or "general"
        top_terms = "_".join(re.findall(r"[a-z0-9]{3,}", keywords_text.lower())[:4])
        cache_key = f"rec::{cat_key}::{top_terms}"

        cache = self._load_cache()
        if cache_key in cache:
            entry = cache[cache_key]
            return entry.get("benchmarks", []), entry.get("urls", []), "cached_adaption"

        # Reuse curated offline web benchmark dataset if already indexed for category
        curated = next(
            (r for r in self.curated_refs if cat_key.split("_")[0] in r.get("category", "").lower()),
            None,
        )

        api_key = self._get_api_key()
        if allow_live_web and api_key:
            q = re.sub(r"\s+", " ", f"{category} {keywords_text} tech stack mvp implementation cost architecture").strip()[:130]
            url = f"https://api.search.tinyfish.ai?query={urllib.parse.quote_plus(q)}"
            try:
                req = urllib.request.Request(
                    url,
                    headers={"X-API-Key": api_key, "User-Agent": "BriefReady-Recommender/2.0"},
                    method="GET",
                )
                with urllib.request.urlopen(req, timeout=14) as resp:
                    raw = json.loads(resp.read().decode("utf-8"))
                items = raw if isinstance(raw, list) else raw.get("results") or raw.get("data") or []
                urls: list[str] = []
                notes: list[str] = []
                for it in items[:4]:
                    if not isinstance(it, dict):
                        continue
                    u = it.get("url") or it.get("link") or ""
                    title = it.get("title") or ""
                    snip = it.get("snippet") or it.get("description") or ""
                    if u and u not in urls:
                        urls.append(u)
                    summary = f"{title}: {snip}".strip(": ").strip()
                    if summary:
                        notes.append(summary[:180])
                if notes or urls:
                    cache[cache_key] = {"benchmarks": notes, "urls": urls}
                    self._save_cache(cache)
                    return notes, urls, "live_adaption"
            except Exception:
                pass

        if curated:
            headings = ", ".join(curated.get("observed_headings", [])[:4])
            notes = [
                f"Curated reference ({curated.get('category')}): {curated.get('reference_url')} — key sections observed: {headings}.",
                "Market benchmark: keep secondary flows optional until core user journey is locked.",
            ]
            urls = [curated["reference_url"]] if curated.get("reference_url") else []
            return notes, urls, "curated_offline"

        return [
            f"Architecture benchmark for {category}: separate confirmed v1 deliverables from 'To be confirmed' add-ons before fixed-price quoting.",
            "Delivery benchmark: ship an interactive clickable prototype in Week 1 so vague styling words ('modern', 'clean') get validated early.",
        ], [], "curated_offline"

    def recommend(self, payload: RecommendRequestPayload) -> RecommendationPlanResponse:
        combined = f"{payload.request_text} {payload.user_specifications}".lower()
        open_gaps = payload.unclear_count + payload.missing_count

        has_ai = bool(re.search(r"\b(ai|llm|chatbot|gpt|automat|ml|tutor|recommend)\b", combined))
        has_payments = bool(re.search(r"\b(pay|stripe|razorpay|checkout|order|billing|subscription|cart|booking)\b", combined))
        has_auth = bool(re.search(r"\b(login|auth|account|student|portal|role|dashboard|admin|teacher|member)\b", combined))
        has_admin_cms = bool(re.search(r"\b(cms|blog|admin|studio|manage|catalog|menu|inventory|upload)\b", combined))
        is_design_only = payload.project_type == "design" or bool(re.search(r"\b(logo|brand identity|flyer|poster|banner|figma)\b", combined))
        tight_budget = bool(re.search(r"\b(cheap|low budget|not trying to spend|minimal|simple|student project|mvp|fast|asap)\b", combined))

        # Select smartest path based on signals + Engine D Feasibility (Zero-Assumption heuristic)
        low_feasibility = payload.feasibility_score is not None and payload.feasibility_score < 55
        if is_design_only or low_feasibility or (tight_budget and not has_ai and payload.clarity_score < 45):
            best_path: str = "lean_mvp"
        elif has_ai or (has_auth and has_payments) or "marketplace" in combined:
            best_path = "custom_scale" if (has_ai and has_auth and has_payments) else "balanced_prod"
        else:
            best_path = "balanced_prod"

        if low_feasibility:
            primary_guidance = (
                f"Engine D Feasibility Alert ({payload.feasibility_score}/100) — Timeline, budget, or dependency load conflicts with full scope. "
                "Recommend Phase-1 Lean MVP first or itemized modular pricing."
            )
        elif payload.clarity_score < 45:
            primary_guidance = (
                f"Hold fixed-price quote — Clarity is {payload.clarity_score}% with {open_gaps} open gaps. "
                "Follow a Discovery-First Sprint or quote a bounded range with client sign-off gates."
            )
        else:
            primary_guidance = (
                f"Clarity is {payload.clarity_score}% — strong base to scope v1. "
                "Lock any remaining 'To be confirmed' items as priced optional add-ons."
            )

        rationale = (
            "Lean MVP avoids over-building before vague scope clears."
            if best_path == "lean_mvp"
            else "Balanced Production gives real database + API extensibility without enterprise bloat."
            if best_path == "balanced_prod"
            else "Custom Scalable architecture is advised because AI automation, accounts, and transactional logic interact."
        )

        # Infer custom user stack mention if provided
        custom_spec_hint = payload.user_specifications.strip()
        lean_stack = (
            ["Figma + Illustrator Vector System", "Brand Guidelines PDF + Social Export Kit"]
            if is_design_only
            else ["Webflow / Framer or Next.js Starter", "Tailwind CSS", "Tally / Formspree / Calendly Embed"]
        )
        balanced_stack = (
            [custom_spec_hint] if custom_spec_hint else []
        ) + (
            ["Next.js / React + TypeScript", "FastAPI or Supabase Postgres", "Tailwind UI + Vercel"]
            if not is_design_only
            else ["Figma Design System + Interactive Prototype", "React / Storybook Component Handoff"]
        )
        custom_stack = [
            "Next.js App Router + TypeScript",
            "Python FastAPI + PostgreSQL + Auth",
            *(["AI Orchestration + Adaption Web Cache + Cost Guardrails"] if has_ai else ["Stripe / Razorpay + Role RBAC + CI/CD"]),
        ]

        paths = [
            ExecutionPathOption(
                id="lean_mvp",
                name="Path A · Lean MVP / Fast Launch",
                tagline="Fastest way to validate vague requests without engineering waste",
                isRecommended=(best_path == "lean_mvp"),
                recommendedStack=lean_stack[:3],
                whenToChoose="Best when clarity < 40%, launch is ASAP, or client hasn't locked custom backend requirements yet.",
                whatToDoSteps=[
                    "Send the top 3 P1 Blocking Questions first to confirm exact pages and content owner.",
                    "Build a single high-converting landing / core flow prototype within Days 1–4 for visual sign-off.",
                    "Use managed forms/checkout embeds instead of custom auth dashboards for v1.",
                    "Defer unclear features ('maybe online ordering', vague AI automation) to Phase 2.",
                ],
                watchOuts=[
                    "Limited custom business logic or multi-role portals if client expands scope mid-build.",
                ],
                baseHoursLow=18 if is_design_only else 28,
                baseHoursHigh=30 if is_design_only else 46,
                estimatedWeeks="1–2 weeks",
                rateMultiplier=0.85,
            ),
            ExecutionPathOption(
                id="balanced_prod",
                name="Path B · Balanced Production App (Standard)",
                tagline="Clean modern frontend + structured backend built for long-term client growth",
                isRecommended=(best_path == "balanced_prod"),
                recommendedStack=balanced_stack[:3],
                whenToChoose="Ideal for confirmed business sites, SaaS products, booking portals, and EdTech hubs with clear deliverables.",
                whatToDoSteps=[
                    "Lock sitemap, brand visual references (2–3 sites), and copy/asset delivery dates in Phase 1.",
                    "Separate v1 Confirmed Core from 'To be confirmed' items on your Deliverables Checklist.",
                    "Ship Staging Build #1 by Week 2 so client approves layout before deep integrations.",
                    "Bill in 3 milestones (30% Kickoff · 40% Staging Sign-off · 30% Launch).",
                ],
                watchOuts=[
                    "Never absorb unconfirmed features under a fixed price—attach itemized add-on estimates.",
                ],
                baseHoursLow=45 if is_design_only else 64,
                baseHoursHigh=72 if is_design_only else 96,
                estimatedWeeks="2–4 weeks",
                rateMultiplier=1.0,
            ),
            ExecutionPathOption(
                id="custom_scale",
                name="Path C · Full Custom & AI-Native System",
                tagline="Multi-role dashboards, custom backend workflows, LLM/verification pipelines",
                isRecommended=(best_path == "custom_scale"),
                recommendedStack=custom_stack[:3],
                whenToChoose="Choose when brief demands user/student portals, AI automation with cost caps, payments, or custom admin studios.",
                whatToDoSteps=[
                    "Run a paid Discovery & Architecture Workshop (3–5 days) to define roles, AI guardrails, and API cost ownership.",
                    "Design schema & RBAC permissions first so student/admin/customer boundaries don't rewrite Week 3.",
                    "Wrap external AI/payment calls with caching, rate caps, and automated Pytest/Vitest gates.",
                    "Mandate written UAT acceptance criteria before production DNS launch.",
                ],
                watchOuts=[
                    "Highest risk if client hasn't provided content, API billing keys, or compliance rules upfront.",
                ],
                baseHoursLow=95,
                baseHoursHigh=155,
                estimatedWeeks="4–8 weeks",
                rateMultiplier=1.35,
            ),
        ]

        checklist: list[RecommenderActionItem] = [
            RecommenderActionItem(
                stage="Now (Pre-Quote)",
                title="Resolve top 'To be confirmed' blockers via Questions tab",
                reason=f"{open_gaps} unclear/missing scope items create estimate variance until client replies in writing.",
            ),
            RecommenderActionItem(
                stage="Build First (MVP)",
                title=f"Ship confirmed core flow ({', '.join(payload.confirmed_features[:2]) or payload.matched_category})",
                reason="Delivers visible client value immediately without guessing unstated features.",
            ),
            RecommenderActionItem(
                stage="Confirm Before Upsell",
                title="Price AI, Online Payments, and Admin Dashboard as modular line items",
                reason="Shows transparent pricing upfront so client opts in consciously instead of expecting free scope.",
            ),
        ]

        web_notes, web_urls, web_status = self._query_web_cached(
            category=payload.matched_category,
            keywords_text=" ".join(payload.confirmed_features[:3]) + " " + payload.request_text[:120],
            allow_live_web=payload.allow_live_web,
        )

        # Compute realistic Estimator Seed from analyzed signals
        suggested_pages = 3 if is_design_only else (7 if (has_auth or has_ai or has_admin_cms) else 5)
        if re.search(r"\b(\d{1,2})\s*(pages?|screens?)\b", combined):
            m = re.search(r"\b(\d{1,2})\s*(pages?|screens?)\b", combined)
            if m:
                suggested_pages = max(1, min(20, int(m.group(1))))

        risk_pct = min(40, max(10, 10 + payload.unclear_count * 3 + (payload.missing_count // 2) * 3))
        if payload.ml_risk_buffer is not None:
            risk_pct = min(45, max(risk_pct, int(payload.ml_risk_buffer)))

        detected_reasons = []
        if payload.ml_effort_low and payload.ml_effort_high:
            detected_reasons.append(
                f"Quadra BriefQuadNet seeded {payload.ml_effort_low}–{payload.ml_effort_high}h effort + {payload.dependency_hours}h dependency load"
            )
        if has_ai:
            detected_reasons.append("AI / Automation module pre-selected from prompt signals (confirm exact scope)")
        if has_payments:
            detected_reasons.append("Payments / Booking module detected (confirm gateway & tentative vs mandatory status)")
        if has_auth:
            detected_reasons.append("Accounts / Role portal detected (verify user roles before fixed pricing)")
        if has_admin_cms:
            detected_reasons.append("CMS / Menu / Content management detected (confirm who maintains updates)")
        if not detected_reasons:
            detected_reasons.append("Base website/deliverable scope seeded from confirmed brief; toggle optional modules to price scenarios")

        seed = EstimatorSeed(
            suggestedPages=suggested_pages,
            designComplexity="interactive" if (has_ai or "modern" in combined or "cool" in combined) else ("starter" if is_design_only else "custom"),
            riskBufferPercent=risk_pct,
            defaultHourlyUsd=35,
            defaultHourlyInr=1400,
            hasAuth=has_auth,
            hasPayments=has_payments,
            hasAi=has_ai,
            hasAdminCms=has_admin_cms,
            hasSeoAnalytics=(not is_design_only),
            detectedReasons=detected_reasons,
            mlPredictedHoursLow=payload.ml_effort_low,
            mlPredictedHoursHigh=payload.ml_effort_high,
            dependencyHours=payload.dependency_hours,
        )

        return RecommendationPlanResponse(
            primaryGuidance=primary_guidance,
            recommendedPathId=best_path,  # type: ignore[arg-type]
            rationale=rationale,
            paths=paths,
            actionChecklist=checklist,
            webBenchmarks=web_notes,
            referenceUrls=web_urls,
            webSourceStatus=web_status,  # type: ignore[arg-type]
            estimatorSeed=seed,
        )
