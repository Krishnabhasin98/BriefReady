"""
Generates an executive-grade, branded Developer Engineering & Agile Scope Contract PDF
using ReportLab featuring:
  - BriefReady ZERO-ASSUMPTION mark
  - Adaption AI, Inkloom AI, WeCode Coders (Team CodeEncoders) & Made by CodeArceus logos
  - Quadra Power Verification Engine (Engine A+ DB/Graph, Engine B Adaption x Inkloom AI,
    Engine C BriefQuadNet PyTorch + Rules, Engine D Feasibility & Effort Guard)
  - Confirmed vs. Excluded Scope Contract Table, Agile Sprint Backlog & DoD Acceptance Gates,
    ML Cost & Milestone Schedule, and Sign-off Block.
"""

from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .schemas import BriefAnalysisResponse

ROOT_DIR = Path(__file__).resolve().parent.parent
ADAPTION_LOGO_PATH = ROOT_DIR / "public" / "brand" / "adaption-logo.png"
INKLOOM_LOGO_PATH = ROOT_DIR / "public" / "brand" / "inkloom-logo.png"
WECODERS_LOGO_PATH = ROOT_DIR / "public" / "brand" / "wecoders-logo.png"
CODEARCEUS_LOGO_PATH = ROOT_DIR / "public" / "brand" / "codearceus-logo-pdf.png"

NAVY = colors.HexColor("#003049")
CRIMSON = colors.HexColor("#C1121F")
GOLD = colors.HexColor("#C89B3C")
GOLD_BG = colors.HexColor("#FEF9EC")
EMERALD = colors.HexColor("#047857")
EMERALD_BG = colors.HexColor("#ECFDF5")
AMBER = colors.HexColor("#B45309")
AMBER_BG = colors.HexColor("#FFFBEB")
ROSE = colors.HexColor("#BE123C")
ROSE_BG = colors.HexColor("#FFF1F2")
INDIGO = colors.HexColor("#3730A3")
INDIGO_BG = colors.HexColor("#EEF2FF")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")


def generate_branded_pdf(analysis: BriefAnalysisResponse) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.52 * inch,
        rightMargin=0.52 * inch,
        topMargin=0.48 * inch,
        bottomMargin=0.52 * inch,
        title=f"BriefReady Quadra Engineering Contract — {analysis.projectTitle}",
    )

    styles = getSampleStyleSheet()
    s_h2 = ParagraphStyle("BRH2", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.0, textColor=NAVY, spaceBefore=8, spaceAfter=4, leading=14.5)
    s_body = ParagraphStyle("BRBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.0, textColor=SLATE, leading=13.0)
    s_bold = ParagraphStyle("BRBold", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9.0, textColor=NAVY, leading=12.5)
    s_small = ParagraphStyle("BRSmall", parent=styles["Normal"], fontName="Helvetica", fontSize=8.1, textColor=colors.HexColor("#475569"), leading=11.2)
    s_white_b = ParagraphStyle("BRWB", parent=s_bold, textColor=colors.white)

    story: list = []

    # 1. Branded Quadra Header Banner (Adaption AI + Inkloom AI + WeCode Coders)
    logo_cells: list = []
    if ADAPTION_LOGO_PATH.exists():
        logo_cells.append(RLImage(str(ADAPTION_LOGO_PATH), width=0.86 * inch, height=0.29 * inch))
    else:
        logo_cells.append(Paragraph("<b>adaption AI</b>", s_small))
    if INKLOOM_LOGO_PATH.exists():
        logo_cells.append(RLImage(str(INKLOOM_LOGO_PATH), width=0.86 * inch, height=0.22 * inch))
    else:
        logo_cells.append(Paragraph("<b>inkloom.</b>", s_small))
    if WECODERS_LOGO_PATH.exists():
        logo_cells.append(RLImage(str(WECODERS_LOGO_PATH), width=0.45 * inch, height=0.30 * inch))
    else:
        logo_cells.append(Paragraph("<b>WECODE</b>", s_small))

    logo_strip = Table([logo_cells], colWidths=[0.90 * inch, 0.90 * inch, 0.50 * inch])
    logo_strip.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 1),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    left_brand = Table([
        [Paragraph("<b>BriefReady</b> <font size='7.2' color='#C1121F'>QUADRA ZERO-ASSUMPTION</font>", ParagraphStyle("BRW", parent=s_bold, fontSize=12.5, textColor=NAVY))],
        [logo_strip],
    ], colWidths=[2.36 * inch])
    left_brand.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))

    banner_right = Paragraph(
        "<b>QUADRA POWER ENGINE · DEVELOPER &amp; AGILE SPEC</b><br/>"
        "<font size='7.9' color='#FDF0D5'>01 DB+Graph • 02 Adaption AI • 03 BriefQuadNet • 04 Engine D Feasibility</font><br/>"
        "<font size='7.5' color='#CBD5E1'>Adaption AI · Partners: Inkloom &amp; WeCode Coders · Made by CodeArceus</font>",
        ParagraphStyle("BannerR", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10.2, textColor=colors.white, leading=13.2),
    )
    header_tbl = Table([[left_brand, banner_right]], colWidths=[2.52 * inch, 4.94 * inch])
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.white),
        ("BACKGROUND", (1, 0), (1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("BOX", (0, 0), (-1, -1), 1.4, NAVY),
        ("LINEBELOW", (0, 0), (-1, 0), 3, CRIMSON),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 7))

    # 2. Dual Clarity & Feasibility Summary Strip
    feas = analysis.feasibilitySummary
    feas_str = (
        f"  |  Feasibility: <b>{feas.score}/100 ({escape(feas.riskTier)})</b>  |  ML Effort: {feas.mlEffortHoursLow}-{feas.mlEffortHoursHigh}h"
        if feas else ""
    )
    summary_bar = Table([[
        Paragraph(f"<b>{escape(analysis.projectTitle)}</b>", ParagraphStyle("ProjT", parent=s_bold, fontSize=10.5, textColor=NAVY)),
        Paragraph(
            f"<b>Clarity: {analysis.clarityScore}% ({escape(analysis.readinessLabel)})</b><br/>"
            f"<font size='7.6'>Confirmed: {analysis.counts.confirmed} | Unclear: {analysis.counts.unclear} | Missing: {analysis.counts.missing}{feas_str}</font>",
            ParagraphStyle("ClarityR", parent=s_small, alignment=2, textColor=EMERALD if analysis.clarityScore >= 75 else AMBER),
        ),
    ]], colWidths=[4.05 * inch, 3.41 * inch])
    summary_bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(summary_bar)
    story.append(Spacer(1, 7))

    # 3. 2x2 Quadra Verification Engine Status Grid
    if analysis.engineTraces:
        eng_cells = [
            Paragraph(
                f"<b>{escape(tr.name)}</b> [{escape(tr.status.upper())}]<br/>"
                f"<font size='7.6' color='#475569'>{escape(tr.summary[:130])}</font>",
                s_small,
            )
            for tr in analysis.engineTraces[:4]
        ]
        while len(eng_cells) < 4:
            eng_cells.append(Paragraph("", s_small))
        eng_tbl = Table([eng_cells[:2], eng_cells[2:4]], colWidths=[3.73 * inch, 3.73 * inch])
        eng_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), INDIGO_BG),
            ("BACKGROUND", (1, 0), (1, 0), GOLD_BG),
            ("BACKGROUND", (0, 1), (0, 1), EMERALD_BG),
            ("BACKGROUND", (1, 1), (1, 1), ROSE_BG if (feas and feas.riskTier in ("Conflict Trap", "Unrealistic")) else AMBER_BG),
            ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.75, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(eng_tbl)
        story.append(Spacer(1, 7))

    # 4. Original Verbatim Request
    story.append(Paragraph("ORIGINAL CLIENT REQUEST (VERBATIM QUOTE ANCHOR)", s_h2))
    q_box = Table([[Paragraph(f'“{escape(analysis.originalRequest)}”', ParagraphStyle("Q", parent=s_body, fontName="Helvetica-Oblique", textColor=NAVY))]], colWidths=[7.46 * inch])
    q_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GOLD_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, GOLD),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(q_box)

    # 5. Confirmed Scope Contract vs Explicit Exclusions
    confirmed_items = [f for f in analysis.findings if not f.dismissed and f.status == "confirmed" and not f.title.startswith("Explicit exclusion")]
    excluded_items = [f for f in analysis.findings if not f.dismissed and f.status == "confirmed" and f.title.startswith("Explicit exclusion")]
    story.append(Paragraph("1. VERIFIED SCOPE CONTRACT (IN-SCOPE QUOTES VS. EXPLICIT EXCLUSIONS)", s_h2))
    conf_html = "<br/>".join(
        f"• <b>{escape(f.title)}</b>" + (f' <i>("{escape(f.quote)}")</i>' if f.quote else "")
        for f in confirmed_items[:10]
    ) or "• No confirmed requirements locked yet — start with Sprint 0 questions."
    excl_html = "<br/>".join(
        f"• <b>{escape(f.title.replace('Explicit exclusion: ', ''))}</b>" + (f' <i>("{escape(f.quote)}")</i>' if f.quote else "")
        for f in excluded_items[:8]
    ) or "• None explicitly excluded by client in writing."
    contract_tbl = Table([
        [Paragraph("<b>Confirmed In-Scope (Quoted Proof)</b>", s_white_b), Paragraph("<b>Explicitly Excluded (Out-of-Scope)</b>", s_white_b)],
        [Paragraph(conf_html, s_small), Paragraph(excl_html, s_small)],
    ], colWidths=[4.26 * inch, 3.20 * inch])
    contract_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), EMERALD),
        ("BACKGROUND", (0, 1), (-1, 1), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(contract_tbl)
    story.append(Spacer(1, 6))

    # 6. Engine D Feasibility Guard & Dependency Knowledge Graph
    if feas or analysis.dependencyInsights:
        story.append(Paragraph("2. ENGINE D · FEASIBILITY GUARD, CONFLICTS &amp; DEPENDENCY GRAPH", s_h2))
        fd_rows = []
        if feas:
            fd_rows.append([Paragraph(
                f"<b>Feasibility: {feas.score}/100 ({escape(feas.riskTier)})</b> · Neural Head: {escape(feas.neuralRiskLabel)} ({int(feas.neuralRiskConfidence * 100)}%)<br/>"
                f"<b>ML Effort Forecast:</b> {feas.mlEffortHoursLow}–{feas.mlEffortHoursHigh} hrs (+{feas.mlRiskBufferPct}% buffer) · Hidden Prerequisites: +{feas.hiddenDependencyHours} hrs · Timeline Load: {feas.timelinePressureIndex}x",
                s_small,
            )])
            for cf in feas.conflicts[:3]:
                fd_rows.append([Paragraph(
                    f"<b>[{escape(cf.severity.upper())}] {escape(cf.title)}:</b> {escape(cf.detail)}<br/>"
                    f"<i>Recommended Pivot:</i> {escape(cf.mitigation)}",
                    s_small,
                )])
        for dep in analysis.dependencyInsights[:4]:
            fd_rows.append([Paragraph(
                f"<b>[Dependency +{dep.hiddenHours}h · {dep.likelihoodPct}%] {escape(dep.sourceFeature)} → {escape(dep.prerequisite)}:</b> {escape(dep.rationale)}",
                s_small,
            )])
        if fd_rows:
            fd_tbl = Table(fd_rows, colWidths=[7.46 * inch])
            fd_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), ROSE_BG if (feas and feas.conflicts) else INDIGO_BG),
                ("LINEBEFORE", (0, 0), (0, -1), 3.5, ROSE if (feas and feas.conflicts) else INDIGO),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(fd_tbl)
            story.append(Spacer(1, 6))

    # 7. Agile Sprint Execution & Definition of Done (DoD)
    if analysis.agileSprints:
        story.append(Paragraph("3. AGILE SPRINT PLAN &amp; DEFINITION OF DONE (ZERO-REWORK GATES)", s_h2))
        sp_rows = [[
            Paragraph("<b>Sprint</b>", s_white_b),
            Paragraph("<b>Sprint Goal &amp; Deliverables</b>", s_white_b),
            Paragraph("<b>Definition of Done (Acceptance Gate)</b>", s_white_b),
        ]]
        for sp in analysis.agileSprints[:4]:
            sp_rows.append([
                Paragraph(f"<b>{escape(sp.sprint)}</b><br/><font size='7.4' color='#475569'>{escape(sp.riskGate)}</font>", s_small),
                Paragraph(f"<b>{escape(sp.goal)}</b><br/>" + "<br/>".join(f"• {escape(d)}" for d in sp.deliverables[:3]), s_small),
                Paragraph(escape(sp.definitionOfDone), s_small),
            ])
        sp_tbl = Table(sp_rows, colWidths=[1.85 * inch, 3.45 * inch, 2.16 * inch])
        sp_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(sp_tbl)
        story.append(Spacer(1, 6))

    # 8. Unresolved Gaps & Prioritised Client Counter-Questions + Precautions
    verdict = analysis.finalVerdict
    story.append(Paragraph("4. DELIVERABLES CHECKLIST, BLOCKING QUESTIONS &amp; PRECAUTIONS", s_h2))
    chk_text = "<br/>".join(
        f"{'[x]' if c.checked else '[ ]'} <b>[{escape('Confirmed' if c.status == 'confirmed' else 'TBC')}]</b> {escape(c.label)}"
        for c in analysis.checklist[:8]
    )
    q_text = "<br/>".join(
        f"<b>{i + 1}. [{escape(q.priority)}]</b> {escape(q.question)}"
        for i, q in enumerate([qu for qu in analysis.questions if qu.included][:6])
    ) or "No open questions."
    cq_tbl = Table([
        [Paragraph("<b>Deliverables Checklist</b>", s_white_b), Paragraph("<b>Prioritised Questions for Client</b>", s_white_b)],
        [Paragraph(chk_text, s_small), Paragraph(q_text, s_small)],
    ], colWidths=[3.55 * inch, 3.91 * inch])
    cq_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INDIGO),
        ("BACKGROUND", (0, 1), (-1, 1), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(cq_tbl)
    story.append(Spacer(1, 6))

    if verdict and verdict.precautionaryLines:
        prec_rows = [[Paragraph(
            f"<b>[{escape(pr.severity.upper())}] {escape(pr.missingTopic)}:</b> {escape(pr.clientGapStatement)} "
            f"<b>Action:</b> {escape(pr.developerAction)}",
            s_small,
        )] for pr in verdict.precautionaryLines[:4]]
        prec_tbl = Table(prec_rows, colWidths=[7.46 * inch])
        prec_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
            ("LINEBEFORE", (0, 0), (0, -1), 4, AMBER),
            ("BOX", (0, 0), (-1, -1), 0.6, GOLD),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, GOLD),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(prec_tbl)
        story.append(Spacer(1, 6))

    # 9. ML-Seeded Effort & Cost Estimate + Change-Request Sign-Off
    if analysis.costEstimate:
        ce = analysis.costEstimate
        story.append(Paragraph(f"5. RECOMMENDED BUILD PATH &amp; MILESTONE QUOTE ({escape(ce.currency)})", s_h2))
        ce_tbl = Table([
            [Paragraph("<b>Selected Build Path &amp; Stack</b>", s_white_b), Paragraph("<b>Quote Range &amp; Milestones</b>", s_white_b)],
            [
                Paragraph(
                    f"<b>{escape(ce.pathName)}</b><br/>Stack: {escape(', '.join(ce.stack) or 'Confirmed baseline stack')}<br/>Guidance: {escape(ce.guidance)}",
                    s_small,
                ),
                Paragraph(
                    f"<b>Quote Range: {escape(ce.quoteRange)}</b> (Target: {escape(ce.recommendedQuote)})<br/>"
                    f"Effort: {escape(ce.effortHours)} · Timeline: {escape(ce.estimatedWeeks)}<br/>"
                    + "<br/>".join(f"• {escape(m)}" for m in ce.milestones[:3]),
                    s_small,
                ),
            ],
        ], colWidths=[3.55 * inch, 3.91 * inch])
        ce_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), CRIMSON),
            ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(ce_tbl)
        story.append(Spacer(1, 8))

    # 9b. Complete Freelance Client Security & IP Maintenance Guide
    story.append(Paragraph("6. FREELANCE SECURITY & CLIENT IP DELIVERY GUIDE", s_h2))
    sec_rows = [
        [Paragraph("<b>Security Domain</b>", s_white_b), Paragraph("<b>Mandatory Developer Control Before Delivery</b>", s_white_b)],
        [Paragraph("<b>1. Secrets &amp; Env Vault</b>", s_bold), Paragraph("Never commit .env or client API keys to Git; keep sandbox vs client production keys isolated in platform secret managers.", s_small)],
        [Paragraph("<b>2. Least-Privilege Access</b>", s_bold), Paragraph("Request scoped staging roles (never root DB/billing ownership); revoke temporary contractor SSH/tokens upon final handoff.", s_small)],
        [Paragraph("<b>3. Auth &amp; Webhook OWASP</b>", s_bold), Paragraph("Verify Stripe/Razorpay webhook HMAC signatures, enforce server-side Zod/Pydantic schema validation, rate limits, and RBAC.", s_small)],
        [Paragraph("<b>4. Clean IP &amp; Deps Audit</b>", s_bold), Paragraph("Run pip-audit / npm audit, ship LICENSE + README + client-owned Git repository transfer after final milestone clearance.", s_small)],
    ]
    sec_tbl = Table(sec_rows, colWidths=[1.85 * inch, 5.61 * inch])
    sec_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), EMERALD),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, EMERALD_BG]),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(sec_tbl)
    story.append(Spacer(1, 8))

    # Client Sign-off & CodeArceus Footer
    arceus_cell = RLImage(str(CODEARCEUS_LOGO_PATH), width=0.48 * inch, height=0.50 * inch) if CODEARCEUS_LOGO_PATH.exists() else Paragraph("<b>Made by CodeArceus</b>", s_bold)
    closing_tbl = Table([[
        arceus_cell,
        Paragraph(
            "<b>Scope Sign-Off &amp; Attribution — Made by CodeArceus</b><br/>"
            "<font size='7.9' color='#475569'>Zero-Assumption Policy: Items marked TBC or listed as Suggested are excluded from fixed pricing until approved in writing. "
            "Built with BriefReady Quadra Power Engine (Adaption AI) · Partners: Inkloom &amp; WeCode Coders (CodeEncoders).</font>",
            s_small,
        ),
    ]], colWidths=[0.66 * inch, 6.80 * inch])
    closing_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3, NAVY),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(closing_tbl)

    def add_footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(0.52 * inch, 0.30 * inch, "Made by CodeArceus  |  BriefReady Quadra Engine (Adaption AI)  |  Partners: Inkloom & WeCode Coders")
        canvas.drawRightString(7.98 * inch, 0.30 * inch, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    return buf.getvalue()
