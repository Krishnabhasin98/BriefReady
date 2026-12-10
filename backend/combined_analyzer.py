from __future__ import annotations

from .extractor import CandidateExtraction
from .schemas import DomainContextSummary


def merge_candidates(
    client_candidates: list[CandidateExtraction],
    domain_ctx: DomainContextSummary,
    original_request: str,
) -> list[CandidateExtraction]:
    """
    Stage 3: Combined Analysis Engine.
    Merges Stage 1 client-extracted items with:
      (a) Core missing-decision checks across all 6 brief dimensions, and
      (b) Domain benchmark suggestions (strictly tagged source_origin='domain_benchmark').
    """
    merged = list(client_candidates)
    cid = len(merged) + 100

    def next_id(prefix: str) -> str:
        nonlocal cid
        cid += 1
        return f"{prefix}-{cid}"

    has_project_type = any(c.brief_field_key == "projectType" and not c.is_negated and not c.is_hedged for c in client_candidates)
    has_page_scope = any(c.brief_field_key == "pagesAndScope" and not c.is_negated for c in client_candidates)
    has_unclear_scope = any(c.dimension == "deliverables" and c.has_vague for c in client_candidates)
    has_features = any(c.dimension == "features" and c.proposed_status == "confirmed" and not c.is_negated for c in client_candidates)
    has_deadline = any(c.dimension == "timeline" and c.proposed_status == "confirmed" for c in client_candidates)
    has_unclear_time = any(c.dimension == "timeline" and (c.has_vague or c.is_hedged) for c in client_candidates)
    has_budget = any(c.brief_field_key == "budget" and c.proposed_status == "confirmed" for c in client_candidates)
    has_unclear_budget = any(c.brief_field_key == "budget" and (c.has_vague or c.is_hedged) for c in client_candidates)
    has_tech = any(c.brief_field_key == "technicalConstraints" and c.proposed_status == "confirmed" for c in client_candidates)

    low_req = original_request.lower()
    has_content_owner = any(
        c.brief_field_key == "contentOwnership" and any(w in (c.quote or "").lower() for w in ("copy", "content", "photo", "logo", "figma", "bio", "video", "rss"))
        for c in client_candidates
    )
    has_builder_or_dns = any(
        c.brief_field_key == "contentOwnership" and any(w in (c.quote or "").lower() for w in ("dns", "domain", "build", "handle", "deploy"))
        for c in client_candidates
    )
    has_purpose = any(c.brief_field_key == "goalAndAudience" for c in client_candidates)
    has_dod = any(c.brief_field_key == "definitionOfDone" and c.proposed_status == "confirmed" for c in client_candidates)
    has_deferred_dod = any(c.brief_field_key == "definitionOfDone" and c.has_vague for c in client_candidates)

    missing_specs = []
    if not has_project_type:
        missing_specs.append((
            "deliverables", "projectType", "Missing: Core deliverable format",
            "Request does not specify whether the deliverable is a marketing site, web app, mobile app, or store.",
            "What exact product or deliverable are we building (e.g., marketing website, web app, mobile app)?",
        ))
    if not has_page_scope and not has_unclear_scope:
        missing_specs.append((
            "deliverables", "pagesAndScope", "Missing: Page count & site structure",
            "No page count, screen list, or sitemap is specified, so scope size cannot be estimated.",
            "How many pages or screens are needed, and what should each page cover?",
        ))
    if not has_features:
        missing_specs.append((
            "features", "features", "Missing: Required features & user actions",
            "Request does not state what visitors or users must actually do (e.g., form, booking, checkout, CMS).",
            "What core actions must users or admins perform on launch day?",
        ))
    if not has_deadline and not has_unclear_time:
        missing_specs.append((
            "timeline", "timeline", "Missing: Target launch date & milestones",
            "No delivery timeline, deadline, or review window is mentioned.",
            "When do you aim to launch, and are there key intermediate review dates?",
        ))
    if not has_content_owner:
        missing_specs.append((
            "ownership", "contentOwnership", "Missing: Content, copy & brand asset ownership",
            "Request does not say who writes the copy or supplies photography, logo files, and brand assets.",
            "Will you supply final text, photos, and brand assets, or should content creation be included in scope?",
        ))
    if not has_builder_or_dns and not has_tech:
        missing_specs.append((
            "constraints", "technicalConstraints", "Missing: Platform, hosting & domain setup",
            "No CMS, tech stack, hosting provider, or domain ownership preference is stated.",
            "Do you have an existing domain, hosting account, or preferred platform (e.g., Webflow, Shopify, Next.js)?",
        ))
    if not has_budget and not has_unclear_budget:
        missing_specs.append((
            "constraints", "budget", "Missing: Budget range & commercial expectations",
            "No budget ceiling, range, or pricing model is mentioned.",
            "What budget range have you allocated for this project?",
        ))
    if not has_purpose:
        missing_specs.append((
            "definition_of_done", "goalAndAudience", "Missing: Target audience & primary business goal",
            "Request does not identify who the users are or what business outcome defines success.",
            "Who is the primary audience, and what is the main goal visitors should complete?",
        ))
    if not has_dod and not has_deferred_dod:
        missing_specs.append((
            "definition_of_done", "definitionOfDone", "Missing: Definition of done & launch sign-off",
            "No acceptance criteria, QA sign-off process, or post-launch support expectation is settled.",
            "What QA checks, browser/device targets, and sign-off steps mark the project ready for launch?",
        ))

    for dim, bkey, title, summ, quest in missing_specs:
        merged.append(CandidateExtraction(
            candidate_id=next_id("miss"),
            dimension=dim,
            brief_field_key=bkey,
            title=title,
            summary=summ,
            quote=None,
            start=None,
            end=None,
            vague_terms=[],
            clarification_needed=quest,
            source_origin="client",
            proposed_status="missing",
        ))

    # Inject up to 2 high-signal domain benchmark gap candidates from Stage 2 (NEVER allowed to become Confirmed!)
    for idx, q in enumerate(domain_ctx.suggestedQuestions[:2]):
        already_covered = any(q.lower()[:28] in (c.clarification_needed or "").lower() for c in merged)
        if already_covered:
            continue
        # Only suggest if topic isn't already explicitly answered in the request
        key_tokens = [t for t in q.lower().split() if len(t) > 5][:3]
        if key_tokens and all(tok in low_req for tok in key_tokens):
            continue
        merged.append(CandidateExtraction(
            candidate_id=next_id("dom"),
            dimension="features" if idx == 0 else "ownership",
            brief_field_key="features" if idx == 0 else "contentOwnership",
            title=f"Domain gap check ({domain_ctx.matchedCategory})",
            summary=f"Unconfirmed industry benchmark check from {domain_ctx.matchedCategory} templates—requires client answer.",
            quote=None,
            start=None,
            end=None,
            vague_terms=[],
            clarification_needed=q,
            source_origin="domain_benchmark",
            proposed_status="missing",
        ))

    return merged
