from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Optional

from .combined_analyzer import merge_candidates
from .dependency_graph import infer_dependency_insights
from .dl_verifier import DLVerifierEngine
from .domain_discovery import DomainDiscoveryEngine
from .extractor import CandidateExtraction, extract_candidates
from .feasibility_engine import evaluate_feasibility
from .feedback_store import FeedbackStore
from .schemas import (
    AgileSprintItem,
    AnalysisCounts,
    AnnotatedSegment,
    BriefAnalysisResponse,
    BriefField,
    ChecklistItem,
    ClarificationItem,
    ClientQuestion,
    EngineTrace,
    FeasibilitySummary,
    DependencyInsight,
    PillarScore,
    QuoteSpan,
    ReviewFinding,
    VagueTermHit,
    VerifierSummary,
)
from .verdict_builder import build_final_verdict

TBC = "To be confirmed"


class BriefReadyPipeline:
    def __init__(self) -> None:
        self.domain_engine = DomainDiscoveryEngine()
        self.dl_verifier = DLVerifierEngine()
        self.feedback_store = FeedbackStore()

    def _build_annotated_segments(
        self,
        text: str,
        findings: list[ReviewFinding],
        vague_hits: list[VagueTermHit],
    ) -> list[AnnotatedSegment]:
        if not text:
            return []

        entries: list[dict] = []
        for f in findings:
            if f.dismissed or not f.span:
                continue
            if f.span.start < 0 or f.span.end > len(text) or f.span.start >= f.span.end:
                continue
            entries.append({
                "start": f.span.start,
                "end": f.span.end,
                "kind": "confirmed" if f.status == "confirmed" else "unclear",
                "findingId": f.id,
                "tooltip": f"{'Confirmed' if f.status == 'confirmed' else 'Unclear'}: {f.title}",
                "priority": (10000 if f.status == "unclear" else 1000) - (f.span.end - f.span.start),
            })

        for hit in vague_hits:
            if hit.start < 0 or hit.end > len(text) or hit.start >= hit.end:
                continue
            resolved = any(
                (f.dismissed or f.status == "confirmed") and f.vagueTerms and f.span and hit.start >= f.span.start and hit.end <= f.span.end
                for f in findings
            )
            if resolved:
                continue
            match_f = next(
                (f for f in findings if not f.dismissed and f.status == "unclear" and f.span and hit.start >= f.span.start and hit.end <= f.span.end),
                None,
            )
            entries.append({
                "start": hit.start,
                "end": hit.end,
                "kind": "unclear",
                "findingId": match_f.id if match_f else hit.findingId,
                "tooltip": f'Unclear ("{hit.term}"): {hit.reason}',
                "priority": 20000 - (hit.end - hit.start),
            })

        boundaries = sorted({0, len(text), *(e["start"] for e in entries), *(e["end"] for e in entries)})
        raw: list[AnnotatedSegment] = []
        for i in range(len(boundaries) - 1):
            s, e = boundaries[i], boundaries[i + 1]
            if e <= s:
                continue
            cov = [en for en in entries if en["start"] <= s and en["end"] >= e]
            if not cov:
                raw.append(AnnotatedSegment(text=text[s:e], start=s, end=e, kind="plain", findingIds=[]))
                continue
            cov.sort(key=lambda c: -c["priority"])
            primary = cov[0]
            fids = list(dict.fromkeys(c["findingId"] for c in cov))
            raw.append(AnnotatedSegment(
                text=text[s:e],
                start=s,
                end=e,
                kind=primary["kind"],
                findingIds=fids,
                tooltip=primary["tooltip"],
            ))

        merged: list[AnnotatedSegment] = []
        for seg in raw:
            if merged and merged[-1].kind == seg.kind and merged[-1].tooltip == seg.tooltip and merged[-1].findingIds == seg.findingIds:
                merged[-1].text += seg.text
                merged[-1].end = seg.end
            else:
                merged.append(seg)
        return merged

    def _compute_clarity(self, findings: list[ReviewFinding]) -> tuple[int, str, list[PillarScore]]:
        active = [f for f in findings if not f.dismissed]

        def eval_pillar(key: str, label: str, pred) -> PillarScore:
            matching = [f for f in active if pred(f)]
            has_conf = any(f.status == "confirmed" and not f.title.startswith("Explicit exclusion") for f in matching)
            has_unc = any(f.status == "unclear" for f in matching)
            has_miss = any(f.status == "missing" for f in matching)
            if has_conf and not has_unc and not has_miss:
                return PillarScore(key=key, label=label, status="confirmed", points=1.0)
            if has_conf or has_unc:
                return PillarScore(key=key, label=label, status="unclear", points=0.55 if has_conf else 0.3)
            return PillarScore(key=key, label=label, status="missing", points=0.0)

        pillars = [
            eval_pillar("deliverables", "Scope & Pages", lambda f: f.briefFieldKey in ("projectType", "pagesAndScope")),
            eval_pillar("features", "Core Features", lambda f: f.dimension == "features"),
            eval_pillar("timeline", "Timeline & Dates", lambda f: f.dimension == "timeline"),
            eval_pillar("ownership", "Content & Ownership", lambda f: f.dimension == "ownership"),
            eval_pillar("budget", "Budget Range", lambda f: f.briefFieldKey == "budget"),
            eval_pillar("tech", "Platform & Visual Direction", lambda f: f.briefFieldKey == "technicalConstraints"),
            eval_pillar("dod", "Audience & Definition of Done", lambda f: f.dimension == "definition_of_done"),
        ]
        score = round((sum(p.points for p in pillars) / len(pillars)) * 100)
        readiness = "Ready to Scope" if score >= 75 else ("Needs Clarification" if score >= 40 else "High Discovery Risk")
        return score, readiness, pillars

    def analyze(
        self,
        request_text: str,
        user_specifications: str = "",
        reference_url: Optional[str] = None,
        allow_adaption_web: bool = True,
        objection_note: str = "",
        clarifications: Optional[list[ClarificationItem]] = None,
        dismissed_ids: Optional[list[str]] = None,
    ) -> BriefAnalysisResponse:
        now = datetime.now(timezone.utc).isoformat()
        trimmed = request_text.strip()
        if not trimmed:
            return BriefAnalysisResponse(
                originalRequest=request_text,
                userSpecifications=user_specifications,
                analyzedAt=now,
                projectTitle="Untitled Project Brief",
                findings=[],
                vagueHits=[],
                annotatedSegments=[],
                briefFields=[],
                checklist=[],
                questions=[],
                clarityScore=0,
                readinessLabel="High Discovery Risk",
                pillars=[],
                counts=AnalysisCounts(confirmed=0, unclear=0, missing=0, vagueTerms=0),
                feedbackStats=self.feedback_store.get_stats(),
            )

        # Combine client request + user extra specifications for domain lookup while strictly quoting ONLY original_request
        combined_query = f"{request_text}\n{user_specifications}".strip()

        # Parse original client request strictly (so quotes and offsets remain 100% verbatim in original_request)
        raw_candidates, raw_vague_hits = extract_candidates(request_text)

        # Engine A (Database) + Engine B (Adaption AI Web Discovery)
        domain_ctx, trace_a, trace_b = self.domain_engine.run_discovery(
            combined_text=combined_query,
            reference_url=reference_url,
            allow_adaption_web=allow_adaption_web,
        )

        # Merge client extractions + missing checks + domain candidates
        combined = merge_candidates(raw_candidates, domain_ctx, request_text)

        # Merge client extractions + missing checks + domain candidates + Dependency Knowledge Graph
        combined = merge_candidates(raw_candidates, domain_ctx, request_text)
        dependency_insights, dep_hours = infer_dependency_insights(request_text, user_specifications, combined)

        # Engine C: PyTorch BriefVerifierNet + Quadra Semantic Trap Verifier
        t0 = time.perf_counter()
        findings: list[ReviewFinding] = []
        confidences: list[float] = []
        blocked_count = 0
        semantic_traps_caught = 0
        id_map: dict[str, str] = {}

        for idx, cand in enumerate(combined, start=1):
            decision = self.dl_verifier.inspect_candidate(request_text, cand)
            final_status, conf, blocked = decision["final"], decision["final_score"], decision["blocked"]
            sem_tag = decision.get("semantic_tag", "QUOTE-VERIFIED")
            if conf is not None:
                confidences.append(conf)
            if blocked:
                blocked_count += 1
            if "TRAP" in sem_tag or sem_tag == "SEMANTIC-HEDGE":
                semantic_traps_caught += 1
            clar_text = cand.clarification_needed
            if final_status == "unclear" and not clar_text:
                clar_text = f'Client used an implicit phrase ("{cand.quote or cand.title}"); confirm exact v1 inclusion boundaries and billing before quoting.'
            fid = f"f-{idx}"
            id_map[cand.candidate_id] = fid
            span = QuoteSpan(start=cand.start, end=cand.end, quote=cand.quote) if (cand.start is not None and cand.end is not None and cand.quote is not None) else None
            findings.append(ReviewFinding(
                id=fid,
                dimension=cand.dimension,  # type: ignore[arg-type]
                status=final_status,  # type: ignore[arg-type]
                title=cand.title,
                summary=cand.summary,
                quote=cand.quote,
                span=span,
                vagueTerms=cand.vague_terms,
                clarificationNeeded=clar_text,
                source="quoted",
                briefFieldKey=cand.brief_field_key,  # type: ignore[arg-type]
                verifierConfidence=conf,
                verifierLabel=f"Rules:{sem_tag} | Model:{decision['raw'] or 'off'}",
                modelPrediction=decision["raw"],
                modelTopScore=decision["raw_score"],
            ))

        t_c = round((time.perf_counter() - t0) * 1000.0, 2)
        avg_conf = round((sum(confidences) / max(1, len(confidences))) * 100.0, 1)

        trace_c = EngineTrace(
            engineId="engine_c_dl_verifier",
            name="Engine C · BriefQuadNet + Truth Gate" if self.dl_verifier.loaded else "Engine C · Rules only",
            role="Verifies client quotes, detects semantic traps & blocks unquoted assumptions",
            status="verified",
            latencyMs=t_c,
            summary=(
                f"Verified {len(findings)} signals (mean conf {avg_conf}%, caught {semantic_traps_caught} trap/hedge signals, "
                f"blocked {blocked_count} unsupported confirmations)."
                if confidences
                else f"Rule checks on {len(findings)} signals (Model offline)."
            ),
            highlights=[
                f"Confirmed: {sum(1 for f in findings if f.status == 'confirmed')}",
                f"Unclear / Traps: {sum(1 for f in findings if f.status == 'unclear')}",
                f"Missing / TBC: {sum(1 for f in findings if f.status == 'missing')}",
            ],
        )

        vague_hits = [
            VagueTermHit(**{**vh, "findingId": id_map.get(vh["findingId"], vh["findingId"])})
            for vh in raw_vague_hits
        ]

        # Apply Step 2 user specifications as explicit builder-provided context (never altering original client quote!)
        if user_specifications.strip():
            findings.append(ReviewFinding(
                id=f"f-spec-{len(findings) + 1}",
                dimension="constraints",
                status="confirmed",
                title="Builder / User specification added",
                summary=f"Provided during Step 2 intake: {user_specifications.strip()}",
                quote=None,
                span=None,
                vagueTerms=[],
                clarificationNeeded=None,
                source="manual_clarification",
                resolvedAnswer=user_specifications.strip(),
                briefFieldKey="technicalConstraints",
                verifierConfidence=1.0,
                verifierLabel="USER-SPEC",
            ))

        clar_map = {c.finding_id: c.answer.strip() for c in (clarifications or []) if c.answer.strip()}
        dismiss_set = set(dismissed_ids or [])
        for f in findings:
            if f.id in dismiss_set:
                f.dismissed = True
            if f.id in clar_map:
                ans = clar_map[f.id]
                f.status = "confirmed"
                f.source = "manual_clarification"
                f.resolvedAnswer = ans
                f.verifierConfidence = None
                f.verifierLabel = "USER-VERIFIED"
                f.summary = f"Clarified manually: {ans}"
                f.clarificationNeeded = None

        if objection_note.strip():
            findings.append(ReviewFinding(
                id=f"f-obj-{len(findings) + 1}",
                dimension="definition_of_done",
                status="confirmed",
                title="User objection / revised constraint",
                summary=f"Updated after user objection: {objection_note.strip()}",
                quote=None,
                span=None,
                vagueTerms=[],
                clarificationNeeded=None,
                source="manual_clarification",
                resolvedAnswer=objection_note.strip(),
                briefFieldKey="definitionOfDone",
                verifierConfidence=1.0,
                verifierLabel="USER-VERIFIED",
            ))

        brief_fields, checklist, project_title = self._compile_brief_and_checklist(findings, raw_candidates)
        questions = self._build_questions(findings)
        annotated = self._build_annotated_segments(request_text, findings, vague_hits)
        clarity, readiness, pillars = self._compute_clarity(findings)

        # Engine D: Feasibility, Iron-Triangle Guard & ML Effort Predictor
        ml_pred = self.dl_verifier.predict_project_intelligence(request_text)
        feasibility_summary, trace_d = evaluate_feasibility(
            request_text=request_text,
            user_specifications=user_specifications,
            findings=findings,
            dependency_insights=dependency_insights,
            dependency_hours=dep_hours,
            ml_pred=ml_pred,
        )

        # Append top unstated dependency prerequisite questions cleanly
        seen_q = {q.question.lower() for q in questions}
        next_q_idx = len(questions) + 1
        for dep in dependency_insights:
            dq = dep.clarificationQuestion.strip()
            if dq and dq.lower() not in seen_q:
                seen_q.add(dq.lower())
                questions.append(ClientQuestion(
                    id=f"q-{next_q_idx}",
                    priority="P2",
                    priorityLabel="Important",
                    question=dq,
                    reason=f"Dependency Graph: {dep.sourceFeature} -> {dep.prerequisite} (+{dep.hiddenHours}h hidden scope)",
                    triggeredByQuote=None,
                    dimension="features",
                    included=sum(1 for q in questions if q.included) < 6,
                ))
                next_q_idx += 1

        agile_sprints = self._build_agile_sprints(findings, dependency_insights, feasibility_summary)
        final_verdict = build_final_verdict(
            request_text,
            user_specifications,
            findings,
            domain_ctx,
            feasibility_summary=feasibility_summary,
            dependency_insights=dependency_insights,
        )
        fb_stats = self.feedback_store.get_stats()

        verifier_sum = VerifierSummary(
            modelName="Quadra BriefQuadNet (PyTorch + Rules)" if self.dl_verifier.loaded else "Rules only (no model)",
            validationAccuracy=round(self.dl_verifier.validation_accuracy * 100.0, 1),
            avgConfidence=avg_conf,
            verifiedConfirmed=sum(1 for f in findings if f.status == "confirmed" and not f.dismissed),
            flaggedUnclear=sum(1 for f in findings if f.status == "unclear" and not f.dismissed),
            blockedHallucinations=blocked_count,
            scopeMacroF1=round(self.dl_verifier.scope_macro_f1 * 100.0, 1),
            feasibilityAccuracy=round(self.dl_verifier.feasibility_accuracy * 100.0, 1),
            effortMaeHours=round(self.dl_verifier.effort_mae_hours, 2),
            semanticTrapsCaught=semantic_traps_caught,
        )

        return BriefAnalysisResponse(
            originalRequest=request_text,
            userSpecifications=user_specifications,
            analyzedAt=now,
            projectTitle=project_title,
            findings=findings,
            vagueHits=vague_hits,
            annotatedSegments=annotated,
            briefFields=brief_fields,
            checklist=checklist,
            questions=questions,
            clarityScore=clarity,
            readinessLabel=readiness,  # type: ignore[arg-type]
            pillars=pillars,
            counts=AnalysisCounts(
                confirmed=sum(1 for f in findings if f.status == "confirmed" and not f.dismissed),
                unclear=sum(1 for f in findings if f.status == "unclear" and not f.dismissed),
                missing=sum(1 for f in findings if f.status == "missing" and not f.dismissed),
                vagueTerms=sum(1 for f in findings if f.status == "unclear" and not f.dismissed and len(f.vagueTerms) > 0),
            ),
            engineTraces=[trace_a, trace_b, trace_c, trace_d],
            domainContext=domain_ctx,
            verifierSummary=verifier_sum,
            finalVerdict=final_verdict,
            feedbackStats=fb_stats,
            dependencyInsights=dependency_insights,
            feasibilitySummary=feasibility_summary,
            agileSprints=agile_sprints,
        )

    def _build_agile_sprints(
        self,
        findings: list[ReviewFinding],
        deps: list[DependencyInsight],
        feas: FeasibilitySummary,
    ) -> list[AgileSprintItem]:
        conf_feats = [f.title.replace("Feature: ", "").replace("Requested item: ", "") for f in findings if f.status == "confirmed" and f.dimension == "features" and not f.dismissed]
        unclear_titles = [f.quote or f.title for f in findings if f.status == "unclear" and not f.dismissed]
        dep_names = [d.prerequisite for d in deps[:3]]
        return [
            AgileSprintItem(
                sprint="Sprint 0 · Discovery & Scope Lock (Days 1–3)",
                goal="Resolve all P1 blockers and eliminate ambiguity before engineering starts.",
                deliverables=[
                    f"Written answers to P1 questions ({', '.join(unclear_titles[:2]) or 'open scope items'})",
                    "Signed Confirmed vs. Excluded Deliverables Ledger",
                    "API keys, merchant KYC, and brand assets collected from client",
                ],
                definitionOfDone="100% P1 questions answered in writing; TBC buffer agreed.",
                riskGate=f"Engine D Feasibility: {feas.score}/100 ({feas.riskTier})",
            ),
            AgileSprintItem(
                sprint="Sprint 1 · Architecture, Schema & Prototype (Week 1)",
                goal="Validate visual direction and system contracts early with zero rework.",
                deliverables=[
                    "Clickable Figma / Staging UI prototype",
                    "Data schema, API contract & Auth/Role boundaries",
                    "Component sign-off replacing vague styling adjectives",
                ],
                definitionOfDone="Client approves clickable wireframe + responsiveness on desktop/mobile.",
                riskGate="Zero unapproved visual assumptions carried into Sprint 2.",
            ),
            AgileSprintItem(
                sprint="Sprint 2 · Core Confirmed Feature Build (Week 2)",
                goal="Ship confirmed v1 workflows cleanly within ML effort forecast.",
                deliverables=conf_feats[:3] or ["Confirmed core user workflows & landing pages", "Form/action state & error handling"],
                definitionOfDone="All confirmed features pass automated Vitest/Pytest + staging walkthrough.",
                riskGate=f"ML Effort Track: {feas.mlEffortHoursLow}–{feas.mlEffortHoursHigh} hrs",
            ),
            AgileSprintItem(
                sprint="Sprint 3 · Prerequisite Hardenings, UAT & Launch (Week 3–4)",
                goal="Harden hidden dependency edges and execute formal client UAT.",
                deliverables=dep_names or ["Staging security, webhooks & backup verification", "Client UAT checklist sign-off", "Production DNS & rollout"],
                definitionOfDone="Zero P1 bugs open; written UAT sign-off & handover doc complete.",
                riskGate="Protected by change-request clause for out-of-scope additions.",
            ),
        ]

    def _compile_brief_and_checklist(
        self,
        findings: list[ReviewFinding],
        raw_candidates: list[CandidateExtraction],
    ) -> tuple[list[BriefField], list[ChecklistItem], str]:
        active = [f for f in findings if not f.dismissed]

        def conf_for(key: str) -> list[ReviewFinding]:
            return [f for f in active if f.briefFieldKey == key and f.status == "confirmed" and not f.title.startswith("Explicit exclusion")]

        def unc_for(key: str) -> list[ReviewFinding]:
            return [f for f in active if f.briefFieldKey == key and f.status == "unclear"]

        exclusions = [f for f in active if f.status == "confirmed" and f.title.startswith("Explicit exclusion")]

        proj_conf = conf_for("projectType")
        purpose_conf = conf_for("goalAndAudience")
        pages_cand = [c for c in raw_candidates if c.brief_field_key == "pagesAndScope" and c.page_count is not None]
        feat_conf = conf_for("features")
        time_conf = conf_for("timeline")
        budget_conf = conf_for("budget")
        own_conf = conf_for("contentOwnership")
        tech_conf = conf_for("technicalConstraints")
        dod_conf = conf_for("definitionOfDone")

        fields: list[BriefField] = []
        fields.append(BriefField(
            key="projectType",
            label="Deliverable Format",
            value="; ".join(f.resolvedAnswer or f.title.replace("Project format: ", "") for f in proj_conf) if proj_conf else TBC,
            status="confirmed" if proj_conf else "tbc",
            citations=[f.quote for f in proj_conf if f.quote],
        ))

        if purpose_conf:
            first_p = purpose_conf[0]
            p_val = first_p.resolvedAnswer or f"{first_p.quote} (specific sub-audience & conversion goal: {TBC})"
            fields.append(BriefField(
                key="goalAndAudience",
                label="Target Audience & Business Goal",
                value=p_val,
                status="confirmed" if first_p.resolvedAnswer else "partial",
                citations=[f.quote for f in purpose_conf if f.quote],
            ))
        else:
            fields.append(BriefField(key="goalAndAudience", label="Target Audience & Business Goal", value=TBC, status="tbc", citations=[]))

        pages_conf = conf_for("pagesAndScope")
        all_pages: list[str] = []
        page_count: Optional[int] = None
        page_quote: Optional[str] = None
        for pc in pages_cand:
            if pc.page_count:
                page_count = pc.page_count
                page_quote = pc.quote
            for p in (pc.page_items or []):
                if p not in all_pages:
                    all_pages.append(p)
        manual_pages = [f for f in pages_conf if f.resolvedAnswer]
        if manual_pages:
            p_val = "; ".join(f.resolvedAnswer for f in manual_pages if f.resolvedAnswer)
            p_status = "confirmed"
        elif all_pages:
            p_val = f"{page_count or len(all_pages)} pages: {', '.join(all_pages)}"
            p_status = "confirmed"
        elif page_count is not None:
            p_val = f"{page_count} page(s) (exact page titles: {TBC})"
            p_status = "partial"
        else:
            p_val = TBC
            p_status = "tbc"
        if exclusions:
            excl_txt = ", ".join(e.title.replace("Explicit exclusion: ", "") for e in exclusions)
            p_val = f"{p_val} (excluded: {excl_txt})" if p_val != TBC else f"{TBC} (explicitly excluded: {excl_txt})"
        fields.append(BriefField(
            key="pagesAndScope",
            label="Pages & Sitemap Scope",
            value=p_val,
            status=p_status,  # type: ignore[arg-type]
            citations=[page_quote] if page_quote else [],
        ))

        feat_unc = unc_for("features")
        if feat_conf:
            f_val = ", ".join(f.resolvedAnswer or f.title.replace("Feature: ", "") for f in feat_conf)
            if feat_unc:
                f_val += f" — {TBC}: clarify {', '.join(repr(u.quote) for u in feat_unc if u.quote)}"
                f_st = "partial"
            else:
                f_st = "confirmed"
        elif feat_unc:
            f_val = f"{TBC} (unclarified references: {', '.join(repr(u.quote) for u in feat_unc if u.quote)})"
            f_st = "tbc"
        else:
            f_val = TBC
            f_st = "tbc"
        fields.append(BriefField(
            key="features",
            label="Confirmed Features & Integrations",
            value=f_val,
            status=f_st,  # type: ignore[arg-type]
            citations=[f.quote for f in feat_conf if f.quote],
        ))

        time_unc = unc_for("timeline")
        if time_conf:
            t_val = "; ".join(f.resolvedAnswer or (f.quote or f.title) for f in time_conf)
            t_st = "confirmed"
        elif time_unc:
            t_val = f"{TBC} (client wrote {', '.join(repr(u.quote) for u in time_unc if u.quote)})"
            t_st = "tbc"
        else:
            t_val = TBC
            t_st = "tbc"
        fields.append(BriefField(
            key="timeline",
            label="Target Timeline & Launch Date",
            value=t_val,
            status=t_st,  # type: ignore[arg-type]
            citations=[f.quote for f in time_conf if f.quote],
        ))

        bud_unc = unc_for("budget")
        if budget_conf:
            b_val = "; ".join(f.resolvedAnswer or (f.quote or f.title) for f in budget_conf)
            b_st = "confirmed"
        elif bud_unc:
            b_val = f"{TBC} (client wrote {', '.join(repr(u.quote) for u in bud_unc if u.quote)})"
            b_st = "tbc"
        else:
            b_val = TBC
            b_st = "tbc"
        fields.append(BriefField(
            key="budget",
            label="Budget & Commercial Terms",
            value=b_val,
            status=b_st,  # type: ignore[arg-type]
            citations=[f.quote for f in budget_conf if f.quote],
        ))

        if own_conf:
            o_val = "; ".join(f.resolvedAnswer or (f.quote or f.title) for f in own_conf)
            o_st = "confirmed"
        else:
            o_val = TBC
            o_st = "tbc"
        fields.append(BriefField(
            key="contentOwnership",
            label="Content, Assets & Responsibilities",
            value=o_val,
            status=o_st,  # type: ignore[arg-type]
            citations=[f.quote for f in own_conf if f.quote],
        ))

        tech_unc = unc_for("technicalConstraints")
        if tech_conf:
            tc_val = ", ".join(f.resolvedAnswer or (f.quote or f.title) for f in tech_conf)
            tc_st = "partial" if tech_unc else "confirmed"
            if tech_unc:
                tc_val += f" (visual direction {', '.join(repr(u.quote) for u in tech_unc if u.quote)}: {TBC})"
        elif tech_unc:
            tc_val = f"{TBC} (unclarified style wording: {', '.join(repr(u.quote) for u in tech_unc if u.quote)})"
            tc_st = "tbc"
        else:
            tc_val = TBC
            tc_st = "tbc"
        fields.append(BriefField(
            key="technicalConstraints",
            label="Platform, Tech Stack & Visual Direction",
            value=tc_val,
            status=tc_st,  # type: ignore[arg-type]
            citations=[f.quote for f in tech_conf if f.quote],
        ))

        dod_unc = unc_for("definitionOfDone")
        if dod_conf:
            d_val = "; ".join(f.resolvedAnswer or (f.quote or f.title) for f in dod_conf)
            d_st = "confirmed"
        elif dod_unc:
            d_val = f"{TBC} (unmeasured wording: {', '.join(repr(u.quote) for u in dod_unc if u.quote)})"
            d_st = "tbc"
        else:
            d_val = TBC
            d_st = "tbc"
        fields.append(BriefField(
            key="definitionOfDone",
            label="Definition of Done & QA Sign-Off",
            value=d_val,
            status=d_st,  # type: ignore[arg-type]
            citations=[f.quote for f in dod_conf if f.quote],
        ))

        checklist: list[ChecklistItem] = []
        idx = 1
        if all_pages:
            for p in all_pages:
                checklist.append(ChecklistItem(
                    id=f"chk-{idx}", label=f"{p} page", category="deliverable", status="confirmed",
                    citation=page_quote, note="Explicitly listed page in client request.",
                ))
                idx += 1
        elif page_count is not None:
            checklist.append(ChecklistItem(
                id=f"chk-{idx}", label=f"{page_count}-page layout — exact page titles ({TBC})",
                category="deliverable", status="tbc", citation=page_quote,
                note="Confirm page titles before starting wireframes.",
            ))
            idx += 1
        else:
            checklist.append(ChecklistItem(
                id=f"chk-{idx}", label=f"Final sitemap & page list — {TBC}",
                category="deliverable", status="tbc", citation=None,
                note="Request did not settle how many pages or screens are required.",
            ))
            idx += 1

        if feat_conf:
            for ff in feat_conf:
                checklist.append(ChecklistItem(
                    id=f"chk-{idx}", label=ff.resolvedAnswer or ff.title.replace("Feature: ", ""),
                    category="feature", status="confirmed", citation=ff.quote,
                    note="Verified by PyTorch DL Verifier from client request.",
                ))
                idx += 1
        else:
            checklist.append(ChecklistItem(
                id=f"chk-{idx}", label=f"Core features & user flows — {TBC}",
                category="feature", status="tbc", citation=None,
                note="No concrete functionality confirmed yet.",
            ))
            idx += 1

        if tech_conf:
            checklist.append(ChecklistItem(
                id=f"chk-{idx}",
                label=f"Environment & stack ({', '.join(f.resolvedAnswer or f.quote or f.title for f in tech_conf)})",
                category="deliverable", status="confirmed",
                citation=", ".join(f.quote for f in tech_conf if f.quote) or None,
                note="Technical constraints confirmed.",
            ))
            idx += 1
        else:
            checklist.append(ChecklistItem(
                id=f"chk-{idx}", label=f"Platform, hosting & domain setup — {TBC}",
                category="deliverable", status="tbc", citation=None,
                note="Confirm hosting environment and domain DNS access.",
            ))
            idx += 1

        checklist.append(ChecklistItem(
            id=f"chk-{idx}",
            label="Client content & media handoff" if own_conf else f"Copy, photos & brand assets owner — {TBC}",
            category="content", status="confirmed" if own_conf else "tbc",
            citation=own_conf[0].quote if own_conf else None,
            note="Ownership verified." if own_conf else "Confirm who delivers copy and images.",
        ))
        idx += 1

        checklist.append(ChecklistItem(
            id=f"chk-{idx}",
            label="Staging QA & acceptance sign-off" if dod_conf else f"Launch QA, acceptance criteria & sign-off — {TBC}",
            category="handoff", status="confirmed" if dod_conf else "tbc",
            citation=dod_conf[0].quote if dod_conf else None,
            note="Acceptance criteria defined." if dod_conf else "Define launch QA checks and approval process.",
        ))

        proj_name = proj_conf[0].title.replace("Project format: ", "") if proj_conf else "Project Scope Review"
        if purpose_conf and purpose_conf[0].quote:
            ctx_clean = purpose_conf[0].quote.replace("for ", "").strip()
            title = f"{proj_name} ({ctx_clean}) — Draft Brief"
        else:
            title = f"{proj_name} — Draft Brief"

        return fields, checklist, title

    def _build_questions(self, findings: list[ReviewFinding]) -> list[ClientQuestion]:
        candidates = [
            f for f in findings
            if not f.dismissed and f.status in ("unclear", "missing") and f.clarificationNeeded
        ]
        seen: set[str] = set()
        questions: list[ClientQuestion] = []
        q_idx = 1

        for f in candidates:
            q_text = (f.clarificationNeeded or "").strip()
            norm = q_text.lower()
            if norm in seen:
                continue

            if (
                f.dimension == "timeline"
                or f.dimension == "deliverables"
                or (f.dimension == "features" and f.status == "missing")
                or f.briefFieldKey == "budget"
                or "Deferring" in f.title
                or "Open-ended" in f.title
            ):
                prio, plabel = "P1", "Blocker"
            elif (
                f.dimension == "ownership"
                or f.briefFieldKey in ("technicalConstraints", "goalAndAudience")
                or f.status == "unclear"
            ):
                prio, plabel = "P2", "Important"
            else:
                prio, plabel = "P3", "Nice to clarify"

            if f.dimension == "timeline" and prio == "P1":
                existing_tl = next((q for q in questions if q.dimension == "timeline" and q.priority == "P1"), None)
                if existing_tl:
                    if f.quote and f.quote not in existing_tl.reason:
                        existing_tl.reason += f' & "{f.quote}"'
                    continue

            seen.add(norm)
            questions.append(ClientQuestion(
                id=f"q-{q_idx}",
                priority=prio,  # type: ignore[arg-type]
                priorityLabel=plabel,  # type: ignore[arg-type]
                question=q_text,
                reason=f'Triggered by "{f.quote}" ({f.title})' if f.quote else f.title,
                triggeredByQuote=f.quote,
                dimension=f.dimension,
                included=True,
            ))
            q_idx += 1

        order = {"P1": 0, "P2": 1, "P3": 2}
        questions.sort(key=lambda q: order[q.priority])
        for idx, q in enumerate(questions):
            q.included = idx < 6
        return questions
