"""
Generates an executive-grade, branded PDF report using ReportLab
featuring BriefReady, official Adaption AI & WeCode Coders (Team CodeEncoders) logos,
Triple Verification Engine branding (Engine A Database, Engine B Adaption AI Web, Engine C PyTorch DL Verifier),
and all 5 Final Verdict sections.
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
WECODERS_LOGO_PATH = ROOT_DIR / "public" / "brand" / "wecoders-logo.png"
CODEARCEUS_LOGO_PATH = ROOT_DIR / "public" / "brand" / "codearceus-logo-pdf.png"

NAVY = colors.HexColor("#003049")
CRIMSON = colors.HexColor("#C1121F")
VARDEN_BG = colors.HexColor("#FDF0D5")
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
        leftMargin=0.55 * inch,
        rightMargin=0.55 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.55 * inch,
        title=f"BriefReady Triple Verification Report — {analysis.projectTitle}",
    )

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("BRTitle", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=16, textColor=colors.white, leading=20)
    s_sub = ParagraphStyle("BRSub", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, textColor=colors.HexColor("#E2E8F0"), leading=13)
    s_h2 = ParagraphStyle("BRH2", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, textColor=NAVY, spaceBefore=8, spaceAfter=4, leading=15)
    s_body = ParagraphStyle("BRBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, textColor=SLATE, leading=13.5)
    s_bold = ParagraphStyle("BRBold", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9.2, textColor=NAVY, leading=13)
    s_warn = ParagraphStyle("BRWarn", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=9.2, textColor=ROSE, leading=13)
    s_small = ParagraphStyle("BRSmall", parent=styles["Normal"], fontName="Helvetica", fontSize=8.3, textColor=colors.HexColor("#475569"), leading=11.5)

    story: list = []

    # 1. Branded Header Banner (BriefReady + Official Adaption AI & WeCode Coders Logos)
    brand_rows: list = [
        [Paragraph("<b>BriefReady</b> <font size='7.5' color='#C1121F'>ZERO-ASSUMPTION</font>", ParagraphStyle("BRWord", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=13.5, textColor=NAVY, leading=15))],
    ]
    logo_pair: list = []
    if ADAPTION_LOGO_PATH.exists():
        # 172x59 -> aspect ~2.915:1
        logo_pair.append(RLImage(str(ADAPTION_LOGO_PATH), width=1.02 * inch, height=0.35 * inch))
    else:
        logo_pair.append(Paragraph("<b>adaption AI</b>", s_small))
    if WECODERS_LOGO_PATH.exists():
        # 470x319 -> aspect ~1.473:1
        logo_pair.append(RLImage(str(WECODERS_LOGO_PATH), width=0.56 * inch, height=0.38 * inch))
    else:
        logo_pair.append(Paragraph("<b>WECODE CODERS</b>", s_small))

    pair_tbl = Table([logo_pair], colWidths=[1.12 * inch, 0.72 * inch])
    pair_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    brand_rows.append([pair_tbl])
    left_brand = Table(brand_rows, colWidths=[1.92 * inch])
    left_brand.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))

    banner_right = Paragraph(
        f"<b>TRIPLE VERIFICATION ENGINE REPORT</b><br/>"
        f"<font size='8.4' color='#FDF0D5'>Engine A: Curated DB  •  Engine B: Adaption AI Web  •  Engine C: PyTorch DL Verifier</font><br/>"
        f"<font size='7.8' color='#CBD5E1'>Powered by Adaption AI   |   WeCode Coders · Team CodeEncoders</font>",
        ParagraphStyle("BannerR", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10.5, textColor=colors.white, leading=13.5),
    )
    header_tbl = Table([[left_brand, banner_right]], colWidths=[2.08 * inch, 5.32 * inch])
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), colors.white),
        ("BACKGROUND", (1, 0), (1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("BOX", (0, 0), (-1, -1), 1.5, NAVY),
        ("LINEBELOW", (0, 0), (-1, 0), 3, CRIMSON),
    ]))
    story.append(header_tbl)
    story.append(Spacer(1, 8))

    # Project Title & Clarity Summary Bar
    summary_bar = Table(
        [[
            Paragraph(f"<b>{escape(analysis.projectTitle)}</b>", ParagraphStyle("ProjT", parent=s_bold, fontSize=11, textColor=NAVY)),
            Paragraph(
                f"<b>Clarity: {analysis.clarityScore}% ({escape(analysis.readinessLabel)})</b><br/>"
                f"<font size='8'>Confirmed: {analysis.counts.confirmed} | Unclear: {analysis.counts.unclear} | Missing: {analysis.counts.missing}</font>",
                ParagraphStyle("ClarityR", parent=s_small, alignment=2, textColor=EMERALD if analysis.clarityScore >= 75 else AMBER),
            ),
        ]],
        colWidths=[4.7 * inch, 2.7 * inch],
    )
    summary_bar.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(summary_bar)
    story.append(Spacer(1, 8))

    # Three-Engine Status Row
    if analysis.engineTraces:
        eng_cells = []
        for tr in analysis.engineTraces[:3]:
            eng_cells.append(
                Paragraph(
                    f"<b>{escape(tr.name)}</b> [{escape(tr.status.upper())}]<br/>"
                    f"<font size='7.8' color='#475569'>{escape(tr.summary[:120])}</font>",
                    s_small,
                )
            )
        while len(eng_cells) < 3:
            eng_cells.append(Paragraph("", s_small))
        eng_tbl = Table([eng_cells], colWidths=[2.46 * inch, 2.47 * inch, 2.47 * inch])
        eng_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), INDIGO_BG),
            ("BACKGROUND", (1, 0), (1, 0), GOLD_BG),
            ("BACKGROUND", (2, 0), (2, 0), EMERALD_BG),
            ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.75, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(eng_tbl)
        story.append(Spacer(1, 8))

    # Original Verbatim Client Quote
    story.append(Paragraph("ORIGINAL CLIENT REQUEST (VERBATIM QUOTE)", s_h2))
    quote_box = Table(
        [[Paragraph(f'“{escape(analysis.originalRequest)}”', ParagraphStyle("Q", parent=s_body, fontName="Helvetica-Oblique", textColor=NAVY))]],
        colWidths=[7.4 * inch],
    )
    quote_box.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GOLD_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, GOLD),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(quote_box)

    verdict = analysis.finalVerdict
    if verdict:
        # Section 1: Final Verdict — Client Demand Explained
        story.append(Paragraph("1. FINAL VERDICT: CLIENT DEMAND EXPLAINED", s_h2))
        story.append(Paragraph(escape(verdict.clientDemandSummary), s_body))
        story.append(Spacer(1, 4))

        # Section 2: Unavailable / Missing Information
        story.append(Paragraph("2. UNAVAILABLE & UNCLEAR INFORMATION (TO BE CONFIRMED)", s_h2))
        if verdict.unavailableInfo:
            miss_rows = [[Paragraph(f"• {escape(item)}", s_body)] for item in verdict.unavailableInfo[:8]]
            miss_tbl = Table(miss_rows, colWidths=[7.4 * inch])
            miss_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), ROSE_BG),
                ("LINEBEFORE", (0, 0), (0, -1), 3, ROSE),
                ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(miss_tbl)
        else:
            story.append(Paragraph("All major project fields were confirmed in the client request.", s_body))
        story.append(Spacer(1, 4))

        # Section 3: Triple Verification Engine Clustered Suggestions
        story.append(Paragraph("3. TRIPLE VERIFICATION ENGINE SUGGESTIONS (MARKET STANDARDS)", s_h2))
        sugg_rows = [[Paragraph("<b>Cluster</b>", ParagraphStyle("H", parent=s_bold, textColor=colors.white)),
                      Paragraph("<b>Source Engine</b>", ParagraphStyle("H2", parent=s_bold, textColor=colors.white)),
                      Paragraph("<b>Recommendations (Confirm Before Locking)</b>", ParagraphStyle("H3", parent=s_bold, textColor=colors.white))]]
        for cl in verdict.clusteredSuggestions:
            sugg_rows.append([
                Paragraph(escape(cl.cluster), s_bold),
                Paragraph(escape(cl.sourceTag), s_small),
                Paragraph("<br/>".join(f"• {escape(it)}" for it in cl.items), s_small),
            ])
        sugg_tbl = Table(sugg_rows, colWidths=[1.85 * inch, 1.55 * inch, 4.0 * inch])
        sugg_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), INDIGO),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, INDIGO_BG]),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(sugg_tbl)
        story.append(Spacer(1, 6))

        # Section 4: Phased Development Roadmap
        story.append(Paragraph("4. RECOMMENDED PHASED DEVELOPMENT ROADMAP", s_h2))
        rm_rows = [[
            Paragraph("<b>Phase</b>", ParagraphStyle("RH1", parent=s_bold, textColor=colors.white)),
            Paragraph("<b>Focus & Deliverables</b>", ParagraphStyle("RH2", parent=s_bold, textColor=colors.white)),
            Paragraph("<b>Exit Gate</b>", ParagraphStyle("RH3", parent=s_bold, textColor=colors.white)),
        ]]
        for ph in verdict.roadmap:
            rm_rows.append([
                Paragraph(f"<b>{escape(ph.phase)}</b><br/><font size='7.8'>{escape(ph.timeframe)}</font>", s_bold),
                Paragraph(f"<b>{escape(ph.title)}</b><br/>" + "<br/>".join(f"• {escape(d)}" for d in ph.deliverables), s_small),
                Paragraph(escape(ph.gate), s_small),
            ])
        rm_tbl = Table(rm_rows, colWidths=[1.25 * inch, 4.25 * inch, 1.9 * inch])
        rm_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), EMERALD),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, EMERALD_BG]),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(rm_tbl)
        story.append(Spacer(1, 6))

        # Section 5: Precautionary Advisories (Do Not Blindly Rely!)
        story.append(Paragraph("5. PRECAUTIONARY DEVELOPER ADVISORIES (DO NOT BLINDLY RELY)", s_h2))
        prec_rows = []
        for pr in verdict.precautionaryLines:
            prec_rows.append([
                Paragraph(
                    f"<b>[{escape(pr.severity.upper())}] {escape(pr.missingTopic)}</b><br/>"
                    f"<b>Gap:</b> {escape(pr.clientGapStatement)}<br/>"
                    f"<b>Market Standard Suggestion:</b> {escape(pr.marketSuggestion)}<br/>"
                    f"<b>Action:</b> {escape(pr.developerAction)}",
                    s_small,
                )
            ])
        if prec_rows:
            prec_tbl = Table(prec_rows, colWidths=[7.4 * inch])
            prec_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
                ("LINEBEFORE", (0, 0), (0, -1), 4, AMBER),
                ("BOX", (0, 0), (-1, -1), 0.75, GOLD),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, GOLD),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(prec_tbl)
            story.append(Spacer(1, 6))

    # Deliverables Checklist & Prioritised Client Questions
    story.append(Paragraph("DELIVERABLES CHECKLIST & PRIORITISED QUESTIONS FOR CLIENT", s_h2))
    chk_text = "<br/>".join(
        f"{'[x]' if c.checked else '[ ]'} <b>[{escape('Confirmed' if c.status == 'confirmed' else 'To be confirmed')}]</b> {escape(c.label)}"
        for c in analysis.checklist[:8]
    )
    q_text = "<br/>".join(
        f"<b>{i+1}. [{escape(q.priority)}]</b> {escape(q.question)}"
        for i, q in enumerate([qu for qu in analysis.questions if qu.included][:6])
    ) or "No open questions."
    cq_tbl = Table(
        [[
            Paragraph("<b>Deliverables Checklist</b>", ParagraphStyle("CH", parent=s_bold, textColor=colors.white)),
            Paragraph("<b>Prioritised Questions for Client</b>", ParagraphStyle("QH", parent=s_bold, textColor=colors.white)),
        ], [
            Paragraph(chk_text, s_small),
            Paragraph(q_text, s_small),
        ]],
        colWidths=[3.55 * inch, 3.85 * inch],
    )
    cq_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("BACKGROUND", (0, 1), (-1, 1), colors.white),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(cq_tbl)
    story.append(Spacer(1, 10))

    if analysis.costEstimate:
        ce = analysis.costEstimate
        story.append(Paragraph(f"6. RECOMMENDED PATH &amp; COST ESTIMATE ({escape(ce.currency)})", s_h2))
        ce_tbl = Table(
            [
                [
                    Paragraph("<b>Selected Build Path &amp; Stack</b>", ParagraphStyle("CEH1", parent=s_bold, textColor=colors.white)),
                    Paragraph("<b>Quote Range &amp; Milestones</b>", ParagraphStyle("CEH2", parent=s_bold, textColor=colors.white)),
                ],
                [
                    Paragraph(
                        f"<b>{escape(ce.pathName)}</b><br/>"
                        f"Stack: {escape(', '.join(ce.stack) or 'Confirmed baseline stack')}<br/>"
                        f"Guidance: {escape(ce.guidance)}",
                        s_small,
                    ),
                    Paragraph(
                        f"<b>Quote Range: {escape(ce.quoteRange)}</b> (Target: {escape(ce.recommendedQuote)})<br/>"
                        f"Effort: {escape(ce.effortHours)} · Timeline: {escape(ce.estimatedWeeks)}<br/>"
                        + "<br/>".join(f"• {escape(m)}" for m in ce.milestones[:3]),
                        s_small,
                    ),
                ],
            ],
            colWidths=[3.55 * inch, 3.85 * inch],
        )
        ce_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), INDIGO),
            ("BACKGROUND", (0, 1), (-1, 1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(ce_tbl)
        story.append(Spacer(1, 10))

    # Closing Sign-off Band: Made by CodeArceus
    arceus_cell = Paragraph("<b>Made by CodeArceus</b>", s_bold)
    if CODEARCEUS_LOGO_PATH.exists():
        # 555x578 -> aspect ~0.96
        arceus_cell = RLImage(str(CODEARCEUS_LOGO_PATH), width=0.50 * inch, height=0.52 * inch)
    closing_tbl = Table(
        [[
            arceus_cell,
            Paragraph(
                "<b>Made by CodeArceus</b><br/>"
                "<font size='8.2' color='#475569'>Built with BriefReady Triple Verification Engine · Powered by Adaption AI · WeCode Coders · CodeEncoders</font>",
                s_small,
            ),
        ]],
        colWidths=[0.72 * inch, 6.68 * inch],
    )
    closing_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
        ("LINEBEFORE", (0, 0), (0, -1), 3, NAVY),
        ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(closing_tbl)

    def add_footer(canvas, _doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(0.55 * inch, 0.32 * inch, "Made by CodeArceus  |  BriefReady × Adaption AI × WeCode Coders (CodeEncoders)")
        canvas.drawRightString(7.95 * inch, 0.32 * inch, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
    return buf.getvalue()
