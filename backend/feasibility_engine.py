from __future__ import annotations

import re
import time
from typing import Optional

from .dl_verifier import ProjectNeuralPrediction
from .schemas import (
    DependencyInsight,
    EngineTrace,
    FeasibilityConflict,
    FeasibilitySummary,
    ReviewFinding,
)

_SIMPLICITY_RE = re.compile(
    r"\b(just a simple|just simple|small basic|very simple|quick simple|minimal|lightweight|just something clean|"
    r"chota sa|simple website|simple app|basic page|just a basic)\b",
    re.I,
)
_URGENCY_RE = re.compile(
    r"\b(asap|urgent|urgently|immediately|quickly|fast|rush|this week|next friday|by friday|by monday|"
    r"tomorrow|this weekend|2 days|3 days|48 hours|72 hours|kal tak|jaldi|in a few days)\b",
    re.I,
)
_TIGHT_QUAL_RE = re.compile(
    r"\b(tight budget|low budget|not trying to spend a ton|not spending much|on a budget|cheap|low cost|nominal|"
    r"kam budget|sasta|minimal spend|limited budget)\b",
    re.I,
)


def _extract_timeline_days(text: str) -> tuple[Optional[int], str]:
    low = text.lower()
    m = re.search(r"\b(\d{1,2})\s*(working\s+)?days?\b", low)
    if m:
        d = max(1, int(m.group(1)))
        return d, f"{d} days"
    m_hr = re.search(r"\b(24|36|48|72)\s*hours?\b", low)
    if m_hr:
        d = max(1, round(int(m_hr.group(1)) / 24))
        return d, f"{m_hr.group(1)} hours"
    m_wk = re.search(r"\b(\d{1,2})\s*weeks?\b", low)
    if m_wk:
        w = max(1, int(m_wk.group(1)))
        return w * 5, f"{w} week(s)"
    m_mo = re.search(r"\b(\d{1,2})\s*months?\b", low)
    if m_mo:
        mo = max(1, int(m_mo.group(1)))
        return mo * 20, f"{mo} month(s)"
    if re.search(r"\b(tomorrow|kal tak)\b", low):
        return 1, "tomorrow"
    if re.search(r"\b(weekend|this weekend)\b", low):
        return 2, "this weekend"
    if re.search(r"\b(this week|next friday|by friday|by monday|in a week)\b", low):
        return 5, "this week / ~5 days"
    if _URGENCY_RE.search(low):
        return 4, "urgent / ASAP (~4 working days)"
    return None, ""


def _extract_budget(text: str) -> tuple[Optional[float], Optional[str], str]:
    """Returns (amount_numeric, 'USD'|'INR'|None, display_str)."""
    low = text.lower()
    usd = re.search(r"\$\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\b", low)
    if usd:
        val = float(usd.group(1).replace(",", "")) * (1000.0 if usd.group(2) else 1.0)
        return val, "USD", f"${int(val):,}"

    inr_lakh = re.search(r"(?:₹|\brs\.?)\s*(\d+(?:\.\d+)?)\s*lakh", low)
    if inr_lakh:
        val = float(inr_lakh.group(1)) * 100000.0
        return val, "INR", f"₹{int(val):,}"

    inr = re.search(r"(?:₹|\brs\.?)\s*(\d[\d,]*)\s*(k)?\b", low)
    if inr:
        val = float(inr.group(1).replace(",", "")) * (1000.0 if inr.group(2) else 1.0)
        return val, "INR", f"₹{int(val):,}"

    return None, None, ""


def evaluate_feasibility(
    request_text: str,
    user_specifications: str,
    findings: list[ReviewFinding],
    dependency_insights: list[DependencyInsight],
    dependency_hours: int,
    ml_pred: ProjectNeuralPrediction,
) -> tuple[FeasibilitySummary, EngineTrace]:
    """
    Task 2 & Task 3: Engine D — Feasibility, Conflict & Iron-Triangle Engine.
    Blends learned PyTorch BriefQuadNet feasibility + effort heads with
    deterministic Iron-Triangle engineering rules (Scope vs Timeline vs Budget + Dependencies).
    """
    t0 = time.perf_counter()
    combined = f"{request_text} {user_specifications}".lower()

    # 1. Count distinct complexity & feature modules requested
    module_specs = [
        ("auth_roles", r"\b(login|auth|accounts?|rbac|roles?|teacher|parent|student portal|admin|member)\b", 12),
        ("payments_checkout", r"\b(payment|stripe|razorpay|upi|checkout|billing|subscription|paid|ecommerce|cart)\b", 14),
        ("ai_llm", r"\b(ai|chatbot|gpt|llm|tutor|recommendation engine|analytics|personalized)\b", 16),
        ("booking_calendar", r"\b(booking|appointment|reservation|calendar|slot|order|delivery)\b", 10),
        ("marketplace_multi", r"\b(multi-vendor|marketplace|logistics|gst|inventory|dispatch)\b", 22),
        ("dashboard_cms", r"\b(dashboard|admin panel|cms|crm|reports|export|menu)\b", 12),
        ("realtime_notif", r"\b(real-?time|live tracking|websocket|whatsapp|sms|push notification)\b", 12),
        ("mobile_app", r"\b(mobile app|ios|android|react native|flutter|native app)\b", 24),
    ]
    matched_modules: list[str] = []
    module_hours = 18  # base setup + core UI
    for mod_name, pattern, hrs in module_specs:
        if re.search(pattern, combined):
            matched_modules.append(mod_name)
            module_hours += hrs

    # Adjust by unclear/missing scope items (each unresolved ambiguity adds buffer)
    unclear_count = sum(1 for f in findings if not f.dismissed and f.status == "unclear")
    missing_count = sum(1 for f in findings if not f.dismissed and f.status == "missing")
    trap_count = sum(1 for f in findings if not f.dismissed and ("TRAP" in (f.verifierLabel or "")))

    base_low = max(16, int(round(module_hours * 0.85)))
    base_high = max(base_low + 10, int(round(module_hours * 1.25 + unclear_count * 2)))
    total_low = base_low + dependency_hours
    total_high = base_high + dependency_hours
    total_mid = (total_low + total_high) / 2.0

    # Learned PyTorch BriefQuadNet regression output calibrated safely with detected modules
    ml_low = max(14, int(round((ml_pred.ml_hours_low + total_low) * 0.5)) if abs(ml_pred.ml_hours_low - total_low) > 65 else ml_pred.ml_hours_low)
    ml_high = max(ml_low + 8, int(round((ml_pred.ml_hours_high + total_high) * 0.5)) if abs(ml_pred.ml_hours_high - total_high) > 85 else ml_pred.ml_hours_high)
    ml_buf = min(40, max(12, ml_pred.ml_risk_buffer_pct))

    conflicts: list[FeasibilityConflict] = []
    penalty = 0

    # 2. Timeline Compression Check
    days, timeline_label = _extract_timeline_days(request_text)
    pressure_idx = 1.0
    if days is not None:
        capacity_hours = max(6.5, days * 6.5)  # realistic 6.5 engineering hrs/day solo
        effective_mid = max(total_mid, (ml_low + ml_high) / 2.0)
        pressure_idx = round(effective_mid / capacity_hours, 2)
        if pressure_idx >= 1.9:
            sev = "critical" if pressure_idx >= 2.6 else "high"
            penalty += 34 if sev == "critical" else 22
            conflicts.append(FeasibilityConflict(
                id="conf-timeline",
                type="timeline_compression",
                severity=sev,
                title=f"Timeline Compression Alert ({pressure_idx}x developer capacity)",
                detail=f'Client asks for "{timeline_label}" (~{int(capacity_hours)} build hrs available), while full scope + hidden prerequisites require ~{ml_low}–{ml_high} hrs.',
                mitigation="Propose a Phased MVP (core flow first in 5–7 days) and move secondary modules to Phase 2.",
            ))
        elif pressure_idx >= 1.35:
            penalty += 14
            conflicts.append(FeasibilityConflict(
                id="conf-timeline",
                type="timeline_compression",
                severity="medium",
                title=f"Tight Delivery Window ({pressure_idx}x load)",
                detail=f'Requested window "{timeline_label}" leaves zero QA buffer for the {len(matched_modules)} core modules requested.',
                mitigation="Lock copy/assets 48h prior and freeze scope changes after wireframe sign-off.",
            ))

    # 3. Budget vs Scope Ratio Check
    amt, curr, budget_display = _extract_budget(request_text)
    if amt is not None and curr is not None:
        floor_rate = 22.0 if curr == "USD" else 900.0
        min_realistic_cost = max(ml_low, total_low) * floor_rate
        ratio = amt / max(1.0, min_realistic_cost)
        if ratio < 0.72:
            sev = "critical" if ratio < 0.48 else "high"
            penalty += 32 if sev == "critical" else 20
            sym = "$" if curr == "USD" else "₹"
            conflicts.append(FeasibilityConflict(
                id="conf-budget",
                type="budget_mismatch",
                severity=sev,
                title=f"Budget-to-Scope Mismatch ({budget_display} vs. ~{sym}{int(min_realistic_cost):,} floor)",
                detail=f"{len(matched_modules)} complex features + {dependency_hours}h hidden dependencies typically need ~{ml_low}–{ml_high} hrs, exceeding {budget_display}.",
                mitigation=f"Recommend a {budget_display} Phase-1 Starter MVP (no custom backend/AI) or itemized quote for Phase 2.",
            ))
    elif _TIGHT_QUAL_RE.search(request_text.lower()) and (len(matched_modules) >= 2 or total_low >= 42):
        penalty += 22
        conflicts.append(FeasibilityConflict(
            id="conf-budget-qual",
            type="budget_mismatch",
            severity="high",
            title="Qualitative Low-Cost Expectation vs. Multi-Module Scope",
            detail="Client emphasized 'low cost / tight budget' while requesting multi-role or custom automation features.",
            mitigation="Present 3 modular pricing paths (MVP Starter vs. Recommended Modular vs. Phased Enterprise) before quoting.",
        ))

    # 4. Scope-vs-Simplicity Contradiction Check
    if _SIMPLICITY_RE.search(request_text.lower()) and (len(matched_modules) >= 3 or ml_low >= 65):
        penalty += 22
        conflicts.append(FeasibilityConflict(
            id="conf-contradiction",
            type="contradiction",
            severity="high",
            title='Scope-vs-Simplicity Contradiction ("Simple" brief with multi-system modules)',
            detail=f"Client framed the project as 'simple / minimal' while expecting {', '.join(matched_modules[:4]).replace('_', ' ')} ({ml_low}–{ml_high} hrs).",
            mitigation="Walk client through the Dependency Knowledge Graph so they see why auth, dashboards, and payments add real engineering weeks.",
        ))

    # 5. Hidden Dependency & Semantic Trap Load
    if dependency_hours >= 14 or trap_count >= 1:
        penalty += min(18, 6 + trap_count * 4 + (dependency_hours // 6) * 2)
        conflicts.append(FeasibilityConflict(
            id="conf-dependency",
            type="dependency_load",
            severity="high" if dependency_hours >= 22 else "medium",
            title=f"+{dependency_hours} hrs Hidden Prerequisite Scope & {trap_count} Semantic Scope Trap(s)",
            detail=f"Requested features trigger {len(dependency_insights)} unstated dependencies plus {trap_count} implicit 'free scope' expectations caught by BriefQuadNet.",
            mitigation="Convert each prerequisite and semantic trap into an explicit paid line item or client responsibility.",
        ))

    # Ambiguity drag (many unclear/missing pillars lowers certainty)
    penalty += min(16, unclear_count * 2 + (missing_count // 3) * 2)

    # Neural score signal from BriefQuadNet.feasibility_head
    neural_score_map = {
        "Feasible": 88.0,
        "Stretched": 66.0,
        "Unrealistic": 36.0,
        "Conflict Trap": 22.0,
    }
    neural_base = neural_score_map.get(ml_pred.feasibility_label, 70.0)
    rule_score = max(8.0, 96.0 - penalty)
    combined_score = int(round(max(8.0, min(96.0, 0.72 * rule_score + 0.28 * neural_base))))

    has_critical = any(c.severity == "critical" for c in conflicts)
    has_contradiction = any(c.type == "contradiction" for c in conflicts)
    has_budget_and_time = any(c.type == "budget_mismatch" for c in conflicts) and any(c.type == "timeline_compression" for c in conflicts)

    if (has_critical and (has_contradiction or has_budget_and_time)) or (
        ml_pred.feasibility_label == "Conflict Trap" and combined_score < 48
    ) or combined_score < 32:
        risk_tier = "Conflict Trap"
    elif combined_score < 52 or has_critical:
        risk_tier = "Unrealistic"
    elif combined_score < 74 or len(conflicts) >= 1:
        risk_tier = "Stretched"
    else:
        risk_tier = "Feasible"

    # Build developer trade-off pivots
    trade_offs: list[str] = []
    if risk_tier in ("Conflict Trap", "Unrealistic"):
        trade_offs.append(f"Cut to Phase-1 MVP ({max(18, total_low // 2)}–{max(28, total_high // 2)} hrs): ship core workflow first, defer AI/Admin/Payments to Phase 2.")
        trade_offs.append(f"Keep full scope at realistic timeline ({max(2, round(ml_high / 30))}–{max(3, round(ml_high / 22))} weeks) and modular pricing.")
        trade_offs.append(f"Include +{ml_buf}% neural risk buffer in quote until client answers all [To be confirmed] questions in writing.")
    elif risk_tier == "Stretched":
        trade_offs.append(f"Lock client copy, brand assets & API credentials upfront to protect the {ml_low}–{ml_high} hrs delivery estimate.")
        trade_offs.append("Separate mandatory v1 deliverables from optional add-ons in the Cost & Effort Calculator.")
    else:
        trade_offs.append(f"Scope aligns with single-sprint/modular execution ({ml_low}–{ml_high} hrs); confirm minor missing details before kickoff.")

    t_d = round((time.perf_counter() - t0) * 1000.0, 2)
    trace_d = EngineTrace(
        engineId="engine_d_feasibility",
        name="Engine D · Feasibility & Iron-Triangle",
        role="Detects timeline, budget, contradiction & dependency feasibility risks",
        status="verified",
        latencyMs=t_d,
        summary=(
            f"Feasibility {combined_score}/100 ({risk_tier}) · Neural Head: {ml_pred.feasibility_label} "
            f"({int(ml_pred.feasibility_confidence * 100)}%) · {len(conflicts)} conflict(s) · ML Effort: {ml_low}–{ml_high} hrs."
        ),
        highlights=[
            f"Feasibility Score: {combined_score}/100 ({risk_tier})",
            f"Neural Head: {ml_pred.feasibility_label} ({int(ml_pred.feasibility_confidence * 100)}% conf.)",
            f"Timeline Load: {pressure_idx}x | Hidden Deps: +{dependency_hours} hrs",
            f"ML Effort Forecast: {ml_low}–{ml_high} hrs (+{ml_buf}% buffer)",
        ],
    )

    summary = FeasibilitySummary(
        score=combined_score,
        riskTier=risk_tier,  # type: ignore[arg-type]
        neuralRiskLabel=ml_pred.feasibility_label,
        neuralRiskConfidence=ml_pred.feasibility_confidence,
        conflicts=conflicts,
        tradeOffOptions=trade_offs,
        timelinePressureIndex=pressure_idx,
        estimatedBaseHoursLow=base_low,
        estimatedBaseHoursHigh=base_high,
        hiddenDependencyHours=dependency_hours,
        mlEffortHoursLow=ml_low,
        mlEffortHoursHigh=ml_high,
        mlRiskBufferPct=ml_buf,
    )
    return summary, trace_d
