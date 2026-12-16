from __future__ import annotations

import re
from typing import Optional

from .schemas import (
    DependencyInsight,
    DomainContextSummary,
    FeasibilitySummary,
    FinalVerdictReport,
    PrecautionaryLine,
    ReviewFinding,
    RoadmapPhase,
    SuggestionCluster,
)


def build_final_verdict(
    original_request: str,
    user_specifications: str,
    findings: list[ReviewFinding],
    domain_ctx: DomainContextSummary,
    feasibility_summary: Optional[FeasibilitySummary] = None,
    dependency_insights: Optional[list[DependencyInsight]] = None,
) -> FinalVerdictReport:
    active = [f for f in findings if not f.dismissed]
    confirmed = [f for f in active if f.status == "confirmed" and not f.title.startswith("Explicit exclusion")]
    exclusions = [f for f in active if f.status == "confirmed" and f.title.startswith("Explicit exclusion")]
    unclear = [f for f in active if f.status == "unclear"]
    missing = [f for f in active if f.status == "missing"]

    # 1. Client Demand Explained
    proj_type = next((f.title.replace("Project format: ", "") for f in confirmed if f.briefFieldKey == "projectType"), None)
    purpose = next((f.quote for f in confirmed if f.briefFieldKey == "goalAndAudience" and f.quote), None)
    feats = [f.title.replace("Feature: ", "") for f in confirmed if f.dimension == "features"]
    timeline = next((f.quote for f in confirmed if f.dimension == "timeline" and f.quote), None)
    budget = next((f.quote for f in confirmed if f.briefFieldKey == "budget" and f.quote), None)

    parts = []
    if proj_type:
        parts.append(f"The client explicitly requested a {proj_type}")
    else:
        parts.append("The client requested a digital product/website build")
    if purpose:
        parts.append(f'focused on "{purpose}"')
    demand_text = " ".join(parts) + "."
    if feats:
        demand_text += f" Explicitly confirmed features: {', '.join(feats)}."
    else:
        demand_text += " No concrete functional features were explicitly named yet."
    if timeline or budget:
        tb = []
        if timeline:
            tb.append(f'target timing "{timeline}"')
        if budget:
            tb.append(f'stated budget "{budget}"')
        demand_text += f" Stated constraints include {' and '.join(tb)}."
    if exclusions:
        demand_text += " Explicit exclusions: " + ", ".join(e.title.replace("Explicit exclusion: ", "") for e in exclusions) + "."
    if user_specifications.strip():
        demand_text += f' Additional builder notes provided: "{user_specifications.strip()}".'

    # 2. Unavailable / Missing Information
    unavailable_items: list[str] = []
    for u in unclear:
        q_str = f' ("{u.quote}")' if u.quote else ""
        unavailable_items.append(f"Unclear{q_str}: {u.title} — {u.summary}")
    for m in missing:
        unavailable_items.append(f"Missing: {m.title.replace('Missing: ', '')} — {m.summary}")

    # 3. Quadra Power Engine Clustered & DL-Verified Suggestions
    clusters: list[SuggestionCluster] = []
    clusters.append(SuggestionCluster(
        cluster="UI & Experience Direction (Market Standard)",
        sourceTag="Engine A (Database) + Engine B (Inkloom AI)",
        items=domain_ctx.uiThemes or ["Clean responsive layout", "Accessible contrast & clear primary CTA"],
        note="Use only as visual starting points until the client shares brand guidelines or reference URLs.",
    ))
    clusters.append(SuggestionCluster(
        cluster="Recommended Architecture & Tech Stack",
        sourceTag="Engine A (Database) + Engine C (BriefQuadNet)",
        items=domain_ctx.recommendedStacks or ["React + TypeScript frontend", "Python FastAPI backend"],
        note="Suggested stack aligned to current market standards—confirm hosting/CMS preferences with client.",
    ))
    if domain_ctx.suggestedPagesTbc:
        clusters.append(SuggestionCluster(
            cluster=f"Commonly Expected Pages ({domain_ctx.matchedCategory})",
            sourceTag="Engine A + Engine B (Adaption AI × Inkloom AI)" if domain_ctx.adaptionWebTriggered else "Engine A (Database)",
            items=domain_ctx.suggestedPagesTbc,
            note="Not stated by client — present to client for confirmation before including in quote.",
        ))
    if domain_ctx.adaptionWebNotes:
        clusters.append(SuggestionCluster(
            cluster="Live Web Market Insights",
            sourceTag="Engine B (Adaption AI × Inkloom AI Web)",
            items=domain_ctx.adaptionWebNotes,
            note="Fetched from live reference benchmarks; validate applicability with client.",
        ))

    if dependency_insights:
        clusters.append(SuggestionCluster(
            cluster=f"Dependency Knowledge Graph Prerequisites (+{sum(d.hiddenHours for d in dependency_insights)}h Hidden Scope)",
            sourceTag="Engine A+ Graph (Unstated Prerequisites)",
            items=[
                f"{d.prerequisite} ({d.likelihoodPct}% likely, +{d.hiddenHours}h) — {d.rationale}"
                for d in dependency_insights[:4]
            ],
            note="Engineering prerequisites implied by requested modules — convert to explicit paid items or Agile sprints before quoting.",
        ))

    # 4. Phased Development Roadmap
    has_deadline = bool(timeline)
    p1_window = "Days 1–3 (Pre-Build Gate)"
    p2_window = "Week 1" if not has_deadline else "Phase 2"
    p3_window = "Weeks 2–3" if not has_deadline else "Phase 3"
    p4_window = "Week 4 / Launch" if not has_deadline else f"Before {timeline}"

    roadmap = [
        RoadmapPhase(
            phase="Phase 1",
            title="Discovery, Clarification & Scope Lock",
            timeframe=p1_window,
            deliverables=[
                "Send prioritised client counter-questions (confirm audience sub-type, page count, copy owner & deadline)",
                "Lock 'To be confirmed' items into signed Deliverables Checklist",
                "Collect existing logo, copy, photos, or domain credentials",
            ],
            gate="Client confirms unresolved scope items in writing",
        ),
        RoadmapPhase(
            phase="Phase 2",
            title="Information Architecture & Visual Prototype",
            timeframe=p2_window,
            deliverables=[
                f"Design wireframe & UI direction ({domain_ctx.uiThemes[0] if domain_ctx.uiThemes else 'accessible modern layout'})",
                f"Provision core stack ({domain_ctx.recommendedStacks[0] if domain_ctx.recommendedStacks else 'React + FastAPI'}) & staging environment",
                "Review interactive layout with client before full build",
            ],
            gate="Visual & sitemap sign-off from client",
        ),
        RoadmapPhase(
            phase="Phase 3",
            title="Core Feature Engineering & Integrations",
            timeframe=p3_window,
            deliverables=[
                *(f"Implement confirmed feature: {ft}" for ft in feats[:3]),
                *(["Build confirmed core user workflows after Phase 1 sign-off"] if not feats else []),
                "Integrate real content/copy supplied by designated owner",
            ],
            gate="All confirmed deliverables working on staging",
        ),
        RoadmapPhase(
            phase="Phase 4",
            title="QA Verification, Accessibility & Launch",
            timeframe=p4_window,
            deliverables=[
                "Verify mobile & desktop responsiveness, forms, and error handling",
                "Run Lighthouse accessibility/performance audit & staging UAT",
                "Connect domain DNS, monitor launch, and hand over documentation",
            ],
            gate="Client staging QA sign-off & go-live",
        ),
    ]

    # 5. Precautionary Advisories (Critical: warn developer NOT to blindly trust unstated guesses!)
    precautions: list[PrecautionaryLine] = []
    req_low = original_request.lower()

    if feasibility_summary and feasibility_summary.conflicts:
        for cf in feasibility_summary.conflicts[:2]:
            precautions.append(PrecautionaryLine(
                id=f"prec-{cf.id}",
                severity="high" if cf.severity in ("critical", "high") else "medium",
                missingTopic=f"[{feasibility_summary.riskTier.upper()}] {cf.title}",
                clientGapStatement=cf.detail,
                marketSuggestion=f"Engine D Feasibility Score: {feasibility_summary.score}/100 · ML Effort: {feasibility_summary.mlEffortHoursLow}–{feasibility_summary.mlEffortHoursHigh} hrs (+{feasibility_summary.mlRiskBufferPct}% buffer).",
                developerAction=f"FEASIBILITY GUARD: {cf.mitigation}",
            ))

    if "student" in req_low and not re.search(r"\b(k-?12|high school|middle school|college|university|grade \d|elementary|kids|adults)\b", req_low):
        precautions.append(PrecautionaryLine(
            id="prec-students",
            severity="high",
            missingTopic="Specific Student Audience / Grade Level",
            clientGapStatement='The client mentioned "students" without specifying age group, grade level (K-12 vs. university), or teacher/parent accounts.',
            marketSuggestion=f"Engine A/B/C suggests {domain_ctx.matchedCategory} standards (age-adapted UI, progress cards, and clear reading contrast).",
            developerAction="CAUTION: Do NOT assume student age or build complex LMS roles blindly—ask the client first, or confirm they approve the market-standard modular layout above.",
        ))

    if any(w in req_low for w in ("ai-automated", "ai automated", "ai-powered", "ai powered", "ai platform")):
        precautions.append(PrecautionaryLine(
            id="prec-ai",
            severity="high",
            missingTopic="Exact AI Automation Scope & Guardrails",
            clientGapStatement='Client wrote "AI-automated" without specifying what AI actually automates (chat tutor, quiz generation, grading) or who pays LLM/API costs.',
            marketSuggestion="Market standard: scoped Q&A assistant with curated curriculum grounding and cost caps.",
            developerAction="CAUTION: Ask the client to define exact v1 AI behaviors and API billing ownership before committing fixed pricing.",
        ))

    vague_style = [u for u in unclear if u.briefFieldKey == "technicalConstraints" or u.dimension == "constraints"]
    for idx, vs in enumerate(vague_style[:2]):
        precautions.append(PrecautionaryLine(
            id=f"prec-style-{idx}",
            severity="medium",
            missingTopic=f'Subjective Style / Constraint ("{vs.quote}")',
            clientGapStatement=f'Client wrote "{vs.quote}", which does not define colors, typography, layout references, or budget ceiling.',
            marketSuggestion=f"Suggested direction: {', '.join(domain_ctx.uiThemes[:2])}.",
            developerAction="CAUTION: Never finalize visual design solely on scraped trends—confirm 2–3 reference sites with the client first.",
        ))

    if not timeline:
        precautions.append(PrecautionaryLine(
            id="prec-timeline",
            severity="high",
            missingTopic="Unconfirmed Launch Deadline",
            clientGapStatement="The client did not provide a concrete calendar launch date (or used relative urgency like 'quickly' / 'ASAP').",
            marketSuggestion="Roadmap above uses a standard 4-week discovery-to-launch cadence as a baseline estimate only.",
            developerAction="CAUTION: Confirm exact go-live date and client review turnaround before promising delivery timelines.",
        ))

    missing_own = next((m for m in missing if m.briefFieldKey == "contentOwnership"), None)
    if missing_own:
        precautions.append(PrecautionaryLine(
            id="prec-ownership",
            severity="medium",
            missingTopic="Content, Copy & Brand Asset Ownership",
            clientGapStatement="Client did not state who writes text, provides images/curriculum, or supplies domain DNS access.",
            marketSuggestion="Industry standard: client supplies raw copy/assets before Phase 3; builder integrates into templates.",
            developerAction="CAUTION: Explicitly ask who delivers copy/media and by what date—otherwise Phase 3 will stall.",
        ))

    if not precautions:
        precautions.append(PrecautionaryLine(
            id="prec-general",
            severity="medium",
            missingTopic="Market Benchmark Boundary",
            clientGapStatement="Any benchmark ideas shown in Section 3 come from domain references rather than explicit client text.",
            marketSuggestion="Use domain suggestions only as optional discovery talking points.",
            developerAction="CAUTION: Lock client sign-off on staging acceptance criteria before starting implementation.",
        ))

    return FinalVerdictReport(
        clientDemandSummary=demand_text,
        userSpecificationsUsed=user_specifications.strip() or None,
        unavailableInfo=unavailable_items,
        clusteredSuggestions=clusters,
        roadmap=roadmap,
        precautionaryLines=precautions,
        referenceUrls=domain_ctx.referenceUrls,
    )
