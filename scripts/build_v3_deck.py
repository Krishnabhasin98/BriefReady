"""
Build the 10-slide BriefReady Quadra V3 Hackathon Presentation (PPTX) + High-DPI Charts.

Incorporates all 11 reviewer comments + sponsor branding:
  - Slide 1 redesigned cleanly with 3 improvement cards, clickable links & Team CodeArceus
  - Every '->' replaced cleanly with real Unicode arrow '→' across slides & Matplotlib charts
  - Official Inkloom logo used on every slide footer & prominently on Slide 8 (Third Improvement)
  - Inkloom removed from Engine B (Engine B stays strictly Adaption AI)
  - Slide 6 & 7 explicitly titled 'Second Improvement & MVP' with real clickable dataset links
  - Slide 8 dedicated to Third Improvement (Inkloom): Negligible Hallucination, Direct Path Recommender,
    Project Cost Calculator, and Complete Freelance Security & Client IP Guide
  - Slide 10 (and Slide 1/6/9) include real clickable hyperlinks for Live Link, GitHub Repo & Datasets

Run from project root:
  python scripts/build_v3_deck.py
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import zipfile
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"
CHARTS = ARTIFACTS / "charts"
SHOTS = ARTIFACTS / "screenshots"
CROPS = ARTIFACTS / "crops"
BRAND = ROOT / "public" / "brand"
METRICS_JSON = ROOT / "backend" / "artifacts" / "feedback_mining_metrics.json"
MODELS_JSON = ROOT / "backend" / "artifacts" / "dl_metrics.json"
QUAD_JSON = ROOT / "backend" / "artifacts" / "quad_metrics.json"

CHARTS.mkdir(parents=True, exist_ok=True)
CROPS.mkdir(parents=True, exist_ok=True)

# Real URLs & Clickable Local Dataset URIs
LIVE_URL = "https://briefready-w55i.onrender.com/"
GITHUB_URL = "https://github.com/Krishnabhasin98/BriefReady"
DS_COMPLETE_URI = (ROOT / "datasets" / "BriefReady-complete.csv").resolve().as_uri()
DS_SIMPLIFIED_URI = (ROOT / "datasets" / "BriefReady-simplified.csv").resolve().as_uri()
DS_FEEDBACK_URI = (ROOT / "datasets" / "feedback_submissions.csv").resolve().as_uri()
DS_CORPUS_URI = (ROOT / "datasets" / "briefready_expanded_corpus.jsonl").resolve().as_uri()

# Editorial warm-paper + pine-green + crimson palette
BG_CREAM = RGBColor(0xF7, 0xF4, 0xEC)
CARD_WHITE = RGBColor(0xFF, 0xFD, 0xF8)
CARD_MINT = RGBColor(0xEC, 0xF3, 0xEE)
CARD_ROSE = RGBColor(0xFB, 0xEE, 0xED)
CARD_BLUE = RGBColor(0xEE, 0xF4, 0xFA)
CARD_SAND = RGBColor(0xF2, 0xED, 0xE1)

PINE_DARK = RGBColor(0x13, 0x35, 0x26)
PINE_MID = RGBColor(0x1F, 0x52, 0x3B)
NAVY_DARK = RGBColor(0x0E, 0x24, 0x39)
CRIMSON = RGBColor(0xB3, 0x23, 0x22)
AMBER = RGBColor(0xA4, 0x5A, 0x0A)
INK = RGBColor(0x16, 0x1E, 0x23)
INK_MUTED = RGBColor(0x4E, 0x5B, 0x62)
BORDER = RGBColor(0xD3, 0xCC, 0xBE)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SOFT_GREEN_TXT = RGBColor(0xC9, 0xE4, 0xD4)
LINK_MINT = RGBColor(0x7E, 0xE8, 0xB8)
LINK_BLUE = RGBColor(0x0B, 0x4F, 0x8A)
BORDER_DARK_GREEN = RGBColor(0x3B, 0x6E, 0x56)

TEAM_MEMBERS = [
    ("1. KRISHNA BHASIN", "Team Lead · AI/ML, Deep Learning & Workflows"),
    ("2. VANSH SINGH", "Research, QA & Automated Verification Suite"),
    ("3. OSHNIK RAWAT", "Frontend Engineering, UX & Accessibility"),
    ("4. VEDANT AGRAWAL", "Backend Orchestration & Technical Architecture"),
    ("5. PARTH TYAGI", "UI/UX Interaction Design & AI Automations"),
    ("6. GARV DHINGRA", "System Management, Data & Product Delivery"),
]


def load_metrics() -> tuple[dict, dict, dict]:
    mining = json.loads(METRICS_JSON.read_text(encoding="utf-8"))
    dl = json.loads(MODELS_JSON.read_text(encoding="utf-8")) if MODELS_JSON.exists() else {}
    quad = json.loads(QUAD_JSON.read_text(encoding="utf-8")) if QUAD_JSON.exists() else {}
    return mining, dl, quad


def crop_screenshots() -> dict[str, Path]:
    out: dict[str, Path] = {}
    crops_spec = {
        "hero_v2": ("hero_v2.png", (0.04, 0.04, 0.96, 0.94)),
        "review_csv": ("review_csv_feedback.png", (0.40, 0.06, 0.97, 0.42)),
        "verdict_dual": ("verdict_dual_score.png", (0.40, 0.06, 0.97, 0.92)),
        "verdict_traps": ("verdict_engine_d_traps.png", (0.40, 0.08, 0.97, 0.94)),
        "verdict_mining": ("verdict_csv_mining.png", (0.40, 0.30, 0.97, 0.72)),
        "planner_paths_calc": ("planner_paths_calc.png", (0.40, 0.14, 0.97, 0.97)),
        "planner_security": ("planner_security_guide.png", (0.40, 0.35, 0.97, 0.88)),
    }
    for key, (fname, (l, t, r, b)) in crops_spec.items():
        p = SHOTS / fname
        if not p.exists():
            continue
        im = Image.open(p)
        w, h = im.size
        cropped = im.crop((int(w * l), int(h * t), int(w * r), int(h * b)))
        dest = CROPS / f"{key}.png"
        cropped.save(dest, "PNG")
        out[key] = dest
    return out


def generate_charts(mining: dict, dl: dict, quad: dict) -> dict[str, Path]:
    plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Segoe UI", "Arial"]
    plt.rcParams["axes.edgecolor"] = "#D3CCBE"

    # 1. Slide 3: Clear Freelancer Survey chart with real Unicode '→' arrows
    fig, ax = plt.subplots(figsize=(6.4, 3.65), dpi=300)
    fig.patch.set_facecolor("#FFFDF8")
    ax.set_facecolor("#FFFDF8")

    problems = [
        "1. Vague \"ASAP / quickly\" deadlines\n    → Fix: P1 Timeline Blocker Question",
        "2. Missing content, copy & logo owner\n    → Fix: P1 Ownership Lock Checklist",
        "3. Vague \"clean / modern\" adjectives\n    → Fix: Quote Guard + Underline",
        "4. Hedged \"maybe later\" scope items\n    → Fix: Strict \"To Be Confirmed\" Box",
    ][::-1]
    pcts = [71, 64, 58, 47][::-1]
    colors = ["#133526", "#0E2439", "#1F523B", "#527B65"][::-1]

    y = np.arange(len(problems))
    ax.barh(y, [100] * 4, height=0.56, color="#EFECE3", edgecolor="none", zorder=1)
    bars = ax.barh(y, pcts, height=0.56, color=colors, edgecolor="none", zorder=2)

    for bar, val in zip(bars, pcts):
        ax.text(
            val - 3.5,
            bar.get_y() + bar.get_height() / 2,
            f"{val}%",
            va="center",
            ha="right",
            color="#FFFFFF",
            fontsize=11.5,
            fontweight="bold",
            zorder=3,
        )

    ax.set_yticks(y)
    ax.set_yticklabels(problems, fontsize=9.8, fontweight="bold", color="#161E23")
    ax.set_xlim(0, 104)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=9, color="#4E5B62")
    ax.xaxis.grid(True, linestyle="--", alpha=0.4, color="#C7BFB0", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.set_title("Freelancer Margin Loss (% Unpaid Revisions)", fontsize=9.8, fontweight="bold", color="#133526", pad=8, loc="left")
    plt.tight_layout(pad=0.7)
    c_survey = CHARTS / "chart_survey_simple.png"
    plt.savefig(c_survey, dpi=300, facecolor="#FFFDF8", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)

    # 2. Slide 5: Quadra ML Neural & Verification Benchmark Chart
    fig, ax = plt.subplots(figsize=(6.1, 3.15), dpi=300)
    fig.patch.set_facecolor("#FFFDF8")
    ax.set_facecolor("#FFFDF8")

    labels = [
        "Holdout 1,500-Check Pass",
        "Semantic Trap Head (Val)",
        "BriefVerifierNet Val Acc",
        "10k Stratified Briefs Pass",
        "BriefQuadNet Feasibility (4-Tier)",
    ][::-1]
    vals = [
        float(mining.get("v3_reserved_pct", 100.0)),
        round(float(quad.get("trap_head_val_accuracy", 1.0)) * 100, 1),
        round(float(dl.get("val_accuracy", 0.9993)) * 100, 1),
        float(mining.get("v3_sample_total_pct", 97.6)),
        round(float(quad.get("feasibility_val_accuracy", 0.9091)) * 100, 1),
    ][::-1]
    cols = ["#133526", "#B32322", "#0E2439", "#1F523B", "#A45A0A"][::-1]

    yy = np.arange(len(labels))
    ax.barh(yy, [100] * len(labels), height=0.56, color="#EFECE3", zorder=1)
    bs = ax.barh(yy, vals, height=0.56, color=cols, zorder=2)
    for b, v in zip(bs, vals):
        ax.text(v - 2.5, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", ha="right", color="#FFFFFF", fontsize=9.8, fontweight="bold", zorder=3)

    ax.set_yticks(yy)
    ax.set_yticklabels(labels, fontsize=9.2, fontweight="bold", color="#161E23")
    ax.set_xlim(0, 104)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8.5, color="#4E5B62")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.xaxis.grid(True, linestyle="--", alpha=0.35, color="#C7BFB0", zorder=0)
    mae = float(quad.get("effort_val_mae_hours", 6.43))
    ax.set_title(f"Verified Model Accuracy (±{mae:.2f}h MAE)", fontsize=9.8, fontweight="bold", color="#133526", loc="left", pad=8)
    plt.tight_layout(pad=0.6)
    c_quad = CHARTS / "chart_quad_neural_metrics.png"
    plt.savefig(c_quad, dpi=300, facecolor="#FFFDF8", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)

    # 3. Slide 6: Second Improvement & MVP - 10,000 CSV Reviews Mined Chart (real '→' arrows!)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 3.35), dpi=300, gridspec_kw={"width_ratios": [1.05, 1.35]})
    fig.patch.set_facecolor("#FFFDF8")

    ax1.set_facecolor("#FFFDF8")
    m_names = ["Confirmed\nQuotes", "Unclear\nTraps", "All-3 Briefs\nPassed", "Quality\nScore (%)"]
    v1_vals = [
        float(mining["baseline_confirmed_pct"]),
        float(mining["baseline_unclear_pct"]),
        float(mining["baseline_all3_pct"]),
        round(float(mining["baseline_mean_rating"]) / 5.0 * 100.0, 1),
    ]
    v3_vals = [
        float(mining["v3_sample_confirmed_pct"]),
        float(mining["v3_sample_unclear_pct"]),
        float(mining["v3_sample_all3_pct"]),
        round(float(mining["v3_predicted_mean_rating"]) / 5.0 * 100.0, 1),
    ]
    x = np.arange(len(m_names))
    w = 0.34
    b1 = ax1.bar(x - w / 2, v1_vals, width=w, color="#C9736B", label=f"V1 Baseline ({mining['baseline_mean_rating']:.2f}★)", zorder=2)
    b2 = ax1.bar(x + w / 2, v3_vals, width=w, color="#133526", label=f"Quadra V3 Mined ({mining['v3_predicted_mean_rating']:.2f}★)", zorder=2)
    for b in b1:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#8B322C")
    for b in b2:
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{b.get_height():.1f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#133526")
    ax1.set_xticks(x)
    ax1.set_xticklabels(m_names, fontsize=8.8, fontweight="bold", color="#161E23")
    ax1.set_ylim(0, 128)
    ax1.yaxis.grid(True, linestyle="--", alpha=0.35, color="#C7BFB0", zorder=0)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=2, frameon=True, facecolor="#FFFDF8", edgecolor="#D3CCBE", fontsize=8.0)
    ax1.set_title("A. 10,000 CSV Baseline vs Quadra V3", fontsize=9.8, fontweight="bold", color="#133526", loc="left", pad=16)

    ax2.set_facecolor("#FFFDF8")
    styles_data = sorted(mining.get("style_breakdown", []), key=lambda d: d["v1_pass_pct"])[:8]
    s_labels = [d["style"].replace("_", " ").title() for d in styles_data]
    s_v1 = [float(d["v1_pass_pct"]) for d in styles_data]
    s_v3 = [float(d["v3_pass_pct"]) for d in styles_data]
    ys = np.arange(len(s_labels))
    h = 0.36
    ax2.barh(ys - h / 2, s_v1, height=h, color="#D89A92", label="V1 Pass %", zorder=2)
    ax2.barh(ys + h / 2, s_v3, height=h, color="#1F523B", label="V3 Pass %", zorder=2)
    for idx, (v1p, v3p) in enumerate(zip(s_v1, s_v3)):
        ax2.text(min(102, v3p + 1.5), ys[idx] + h / 2, f"{v1p:.0f}% → {v3p:.0f}%", va="center", ha="left", fontsize=8.0, fontweight="bold", color="#133526")
    ax2.set_yticks(ys)
    ax2.set_yticklabels(s_labels, fontsize=8.6, fontweight="bold", color="#161E23")
    ax2.set_xlim(0, 128)
    ax2.set_xticks([0, 25, 50, 75, 100])
    ax2.set_xticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8.3, color="#4E5B62")
    ax2.xaxis.grid(True, linestyle="--", alpha=0.35, color="#C7BFB0", zorder=0)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper center", bbox_to_anchor=(0.55, 1.03), ncol=2, frameon=True, facecolor="#FFFDF8", edgecolor="#D3CCBE", fontsize=8.0)
    ax2.set_title("B. Hard Client Failure Styles Mined & Recovered", fontsize=9.8, fontweight="bold", color="#133526", loc="left", pad=16)

    plt.tight_layout(pad=0.8)
    c_mining = CHARTS / "chart_feedback_mining_lift.png"
    plt.savefig(c_mining, dpi=300, facecolor="#FFFDF8", bbox_inches="tight", pad_inches=0.10)
    plt.close(fig)

    return {"survey": c_survey, "quad": c_quad, "mining": c_mining}


# ---------- Slide drawing helpers ----------
def set_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float):
    if not img_path.exists():
        return
    with Image.open(img_path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w = iw * scale
    h = ih * scale
    dx = left + (max_w - w) / 2
    dy = top + (max_h - h) / 2
    slide.shapes.add_picture(str(img_path), Inches(dx), Inches(dy), width=Inches(w), height=Inches(h))


def add_round_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = CARD_WHITE,
    border_color: RGBColor | None = BORDER,
    radius: float = 0.04,
):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if border_color is not None:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(1.0)
    else:
        sh.line.fill.background()
    return sh


def add_text_box(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: float = 12,
    bold: bool = False,
    color: RGBColor = INK,
    font_name: str = "Segoe UI",
    align=PP_ALIGN.LEFT,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = font_name
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_link_lines(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str, str | None]],
    font_size: float = 10.2,
    label_color: RGBColor = WHITE,
    link_color: RGBColor = LINK_MINT,
):
    """Render lines with bold labels and genuinely clickable hyperlink runs."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    for idx, (label, link_text, url) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        if label:
            r1 = p.add_run()
            r1.text = label
            r1.font.name = "Segoe UI"
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = label_color
        r2 = p.add_run()
        r2.text = link_text
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(font_size)
        r2.font.bold = True
        r2.font.underline = bool(url)
        r2.font.color.rgb = link_color if url else label_color
        if url:
            r2.hyperlink.address = url
    return tb


def add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str]],
    font_size: float = 10.5,
    color: RGBColor = INK_MUTED,
    title_color: RGBColor = INK,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(4)
    tf.margin_right = Pt(4)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    for idx, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(5)
        r1 = p.add_run()
        r1.text = f"• {head}: " if head else "• "
        r1.font.name = "Segoe UI"
        r1.font.size = Pt(font_size)
        r1.font.bold = True
        r1.font.color.rgb = title_color
        r2 = p.add_run()
        r2.text = body
        r2.font.name = "Segoe UI"
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = color
    return tb


def add_chrome(slide, page_num: int, total_pages: int, title: str, question: str):
    """Consistent logos, 1-line title, arrowed question subheading, and branded footer with official Inkloom."""
    set_bg(slide, BG_CREAM)

    add_picture_fit(slide, BRAND / "codearceus-logo.png", 0.35, 0.14, 0.72, 0.54)
    add_text_box(slide, 1.15, 0.14, 9.8, 0.24, "BRIEFREADY V3  ·  QUADRA ENGINE (ADAPTION AI)  ·  PARTNERS: INKLOOM & WECODE CODERS", font_size=8.4, bold=True, color=CRIMSON)
    add_text_box(slide, 1.15, 0.32, 10.4, 0.40, title, font_size=20.5, bold=True, color=INK, font_name="Georgia")
    add_text_box(slide, 1.15, 0.72, 10.8, 0.28, f"→ {question}", font_size=11.5, bold=False, color=PINE_MID)

    add_picture_fit(slide, BRAND / "wecoders-logo.png", 12.10, 0.16, 0.90, 0.56)

    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(1.03), Inches(12.48), Inches(0.015))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()

    # Footer: Page badge + Attribution + Official Inkloom + Official Adaption AI
    add_round_card(slide, 0.38, 7.05, 0.85, 0.31, fill_color=CARD_SAND, border_color=BORDER, radius=0.15)
    add_text_box(slide, 0.38, 7.07, 0.85, 0.27, f"{page_num:02d} / {total_pages}", font_size=9.5, bold=True, color=INK, align=PP_ALIGN.CENTER)
    add_text_box(slide, 1.32, 7.08, 8.1, 0.26, "BRIEFREADY QUADRA V3  ·  MADE BY TEAM CODEARCEUS  ·  WECODECODERS CODEENCODERS", font_size=8.5, bold=True, color=INK_MUTED)

    add_round_card(slide, 9.65, 6.98, 1.74, 0.43, fill_color=WHITE, border_color=BORDER, radius=0.14)
    add_picture_fit(slide, BRAND / "inkloom-logo.png", 9.73, 7.01, 1.58, 0.37)
    add_round_card(slide, 11.50, 6.98, 1.46, 0.43, fill_color=WHITE, border_color=BORDER, radius=0.14)
    add_picture_fit(slide, BRAND / "adaption-logo.png", 11.58, 7.01, 1.30, 0.37)


def add_flow_strip(slide, steps: list[tuple[str, RGBColor]], top: float = 1.13):
    n = len(steps)
    margin = 0.42
    gap = 0.22
    total_w = 13.333 - 2 * margin
    card_w = (total_w - gap * (n - 1)) / n
    for i, (label, bg) in enumerate(steps):
        x = margin + i * (card_w + gap)
        add_round_card(slide, x, top, card_w, 0.40, fill_color=bg, border_color=BORDER, radius=0.16)
        txt_color = WHITE if bg in (PINE_DARK, NAVY_DARK, PINE_MID, CRIMSON) else INK
        add_text_box(slide, x + 0.04, top + 0.06, card_w - 0.08, 0.28, label, font_size=9.4, bold=True, color=txt_color, align=PP_ALIGN.CENTER)
        if i < n - 1:
            add_text_box(slide, x + card_w + 0.01, top + 0.06, gap - 0.02, 0.28, "→", font_size=12, bold=True, color=PINE_DARK, align=PP_ALIGN.CENTER)


def _patch_hyperlink_theme_black(pptx_path: Path) -> None:
    """Override PowerPoint theme hlink/folHlink colors to crisp black (#161E23) instead of default blue."""
    tmp = pptx_path.with_suffix(".tmp.pptx")
    with zipfile.ZipFile(pptx_path, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("ppt/theme/theme") and item.filename.endswith(".xml"):
                txt = data.decode("utf-8")
                txt = re.sub(
                    r"<a:hlink>\s*<a:srgbClr\s+val=\"[0-9A-Fa-f]{6}\"\s*/>\s*</a:hlink>",
                    '<a:hlink><a:srgbClr val="161E23"/></a:hlink>',
                    txt,
                )
                txt = re.sub(
                    r"<a:folHlink>\s*<a:srgbClr\s+val=\"[0-9A-Fa-f]{6}\"\s*/>\s*</a:folHlink>",
                    '<a:folHlink><a:srgbClr val="161E23"/></a:folHlink>',
                    txt,
                )
                data = txt.encode("utf-8")
            zout.writestr(item, data)
    tmp.replace(pptx_path)


def build_deck():
    mining, dl, quad = load_metrics()
    charts = generate_charts(mining, dl, quad)
    crops = crop_screenshots()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    TOTAL = 10

    # =========================================================================
    # SLIDE 1: LIGHT, SUBDUED & IMPRESSIVE EDITORIAL COVER PAGE
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, BG_CREAM)

    # Subtle refined left accent ribbon + delicate top hairline
    ribbon = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(0.0), Inches(0.11), Inches(7.5))
    ribbon.fill.solid()
    ribbon.fill.fore_color.rgb = PINE_DARK
    ribbon.line.fill.background()

    # Minimal header bar: CodeArceus + muted kicker + WeCode Coders
    add_picture_fit(s1, BRAND / "codearceus-logo.png", 0.48, 0.28, 0.72, 0.54)
    add_text_box(
        s1,
        1.30,
        0.42,
        8.6,
        0.26,
        "ROUND 3 (FINAL ROUND)  ·  BRIEFREADY QUADRA POWER V3  ·  TEAM CODEARCEUS",
        font_size=9.5,
        bold=True,
        color=INK_MUTED,
    )
    add_picture_fit(s1, BRAND / "wecoders-logo.png", 11.95, 0.24, 0.94, 0.58)

    top_rule = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.48), Inches(0.96), Inches(12.40), Inches(0.012))
    top_rule.fill.solid()
    top_rule.fill.fore_color.rgb = BORDER
    top_rule.line.fill.background()

    # Left Hero Column (generous breathing room, classic editorial serif + crisp Ink typography)
    add_text_box(
        s1,
        0.52,
        1.28,
        7.30,
        0.26,
        "ZERO-ASSUMPTION AI BRIEF INTELLIGENCE",
        font_size=9.5,
        bold=True,
        color=CRIMSON,
    )
    add_text_box(s1, 0.48, 1.54, 7.35, 1.05, "BriefReady", font_size=66, bold=True, color=PINE_DARK, font_name="Georgia")
    add_text_box(
        s1,
        0.52,
        2.66,
        7.25,
        0.62,
        "Turn vague or impossible client messages into a clear, verified brief.",
        font_size=18.0,
        bold=False,
        color=INK,
        font_name="Georgia",
    )
    add_text_box(
        s1,
        0.52,
        3.36,
        7.20,
        0.54,
        "Verifies scope word-for-word against client text, catches impossible deadlines & budgets, mines 10k feedback CSVs, and secures freelance project delivery.",
        font_size=11.2,
        color=INK_MUTED,
    )

    # Subdued 3 Editorial Top-Ruled Pillars (clean flat minimal lines, zero heavy dark boxes)
    pillars_s1 = [
        ("01  QUADRA POWER ENGINE", PINE_DARK, "110-Case Graph · Adaption AI Web · BriefVerifierNet (99.9%) · Engine D Guard"),
        ("02  FEEDBACK ML & CSV LOOP", CRIMSON, "10k CSV Mined (3.40★ → 4.93★) · 100% Holdout · Live 1–5★ + 5–6 Word CSV"),
        ("03  RELIABLE DELIVERY SUITE", NAVY_DARK, "Negligible Hallucination · Path & Cost Calc · Complete Freelance Security Guide"),
    ]
    for idx, (ptitle, pcol, psub) in enumerate(pillars_s1):
        px = 0.52 + idx * 2.48
        ln_p = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(px), Inches(4.02), Inches(2.26), Inches(0.035))
        ln_p.fill.solid()
        ln_p.fill.fore_color.rgb = pcol
        ln_p.line.fill.background()
        add_text_box(s1, px, 4.14, 2.30, 0.26, ptitle, font_size=9.2, bold=True, color=pcol)
        add_text_box(s1, px, 4.42, 2.30, 0.88, psub, font_size=9.6, color=INK_MUTED)

    # Minimalist Black Clickable Links Strip on Warm Cream/White Subdued Bar
    add_round_card(s1, 0.52, 5.44, 7.28, 1.02, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    add_link_lines(
        s1,
        0.70,
        5.53,
        6.92,
        0.86,
        [
            ("Live Web App: ", "https://briefready-w55i.onrender.com/", LIVE_URL),
            ("GitHub Repository: ", "https://github.com/Krishnabhasin98/BriefReady", GITHUB_URL),
            ("10k CSV Dataset: ", "BriefReady-complete.csv (10,000 Rows · Open File)", DS_COMPLETE_URI),
        ],
        font_size=10.0,
        label_color=INK_MUTED,
        link_color=INK,
    )

    # Right Showcase Card (Subdued Light Paper Preview Card + Clean Team CodeArceus)
    add_round_card(s1, 8.15, 1.24, 4.74, 5.22, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    add_text_box(s1, 8.40, 1.42, 4.24, 0.24, "LIVE ENGINE VERIFICATION PREVIEW", font_size=8.8, bold=True, color=INK_MUTED)
    add_text_box(
        s1,
        8.40,
        1.68,
        4.24,
        0.46,
        '"Build an e-commerce store + AI chatbot by Friday for $500"',
        font_size=12.0,
        bold=True,
        color=INK,
        font_name="Georgia",
    )

    triage_rows = [
        ("Confirmed Scope:", "E-commerce, AI chat, React, FastAPI", CARD_MINT, PINE_DARK),
        ("Engine D Guard:", "30/100 Feasibility · 4.25x Overload Trap", CARD_ROSE, CRIMSON),
        ("Quote & Security:", "Pivot to Lean MVP + 4-Step Client Security", CARD_SAND, INK),
    ]
    for r_i, (rk, rv, rbg, rcol) in enumerate(triage_rows):
        ry = 2.22 + r_i * 0.48
        add_round_card(s1, 8.40, ry, 4.24, 0.40, fill_color=rbg, border_color=None, radius=0.12)
        add_text_box(s1, 8.52, ry + 0.08, 1.45, 0.24, rk, font_size=8.8, bold=True, color=rcol)
        add_text_box(s1, 9.92, ry + 0.08, 2.64, 0.24, rv, font_size=8.8, color=INK)

    mid_rule = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(8.40), Inches(3.78), Inches(4.24), Inches(0.012))
    mid_rule.fill.solid()
    mid_rule.fill.fore_color.rgb = BORDER
    mid_rule.line.fill.background()

    add_text_box(s1, 8.40, 3.92, 4.24, 0.24, "TEAM CODEARCEUS", font_size=9.2, bold=True, color=PINE_DARK)
    for idx, (m_name, m_role) in enumerate(TEAM_MEMBERS):
        yy = 4.22 + idx * 0.36
        short_name = m_name.split(" ", 1)[1].title() if " " in m_name else m_name
        short_role = m_role.split("·")[-1].strip() if "·" in m_role else m_role
        add_text_box(s1, 8.40, yy, 1.65, 0.28, f"{idx + 1}. {short_name}", font_size=9.6, bold=True, color=INK)
        add_text_box(s1, 10.05, yy, 2.65, 0.28, short_role, font_size=8.8, color=INK_MUTED)

    # Bottom Clean Footer Strip (light, subtle)
    bot_rule = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.48), Inches(6.72), Inches(12.40), Inches(0.012))
    bot_rule.fill.solid()
    bot_rule.fill.fore_color.rgb = BORDER
    bot_rule.line.fill.background()

    add_round_card(s1, 0.48, 6.92, 0.85, 0.31, fill_color=CARD_SAND, border_color=BORDER, radius=0.15)
    add_text_box(s1, 0.48, 6.94, 0.85, 0.27, "01 / 10", font_size=9.5, bold=True, color=INK, align=PP_ALIGN.CENTER)
    add_text_box(
        s1,
        1.42,
        6.95,
        8.0,
        0.26,
        "Engine B: Adaption AI  ·  Hackathon Partners: Inkloom & WeCode Coders · CodeEncoders",
        font_size=8.8,
        bold=True,
        color=INK_MUTED,
    )
    add_round_card(s1, 9.65, 6.86, 1.74, 0.43, fill_color=WHITE, border_color=BORDER, radius=0.14)
    add_picture_fit(s1, BRAND / "inkloom-logo.png", 9.73, 6.89, 1.58, 0.37)
    add_round_card(s1, 11.50, 6.86, 1.46, 0.43, fill_color=WHITE, border_color=BORDER, radius=0.14)
    add_picture_fit(s1, BRAND / "adaption-logo.png", 11.58, 6.89, 1.30, 0.37)

    # =========================================================================
    # SLIDE 2: PROBLEM STATEMENT (UNICODE ARROWS + LIVE TESTED CONFLICT TRAP)
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_chrome(s2, 2, TOTAL, "1. Clients Send Vague & Impossible Briefs", "What happens before writing a single line of code?")
    add_flow_strip(
        s2,
        [
            ("1. Vague / Impossible Ask", CARD_ROSE),
            ("2. Silent Unpriced Scope", CARD_SAND),
            ("3. Hidden Deps Explode", CARD_ROSE),
            ("4. Margin Lost to Creep", CARD_SAND),
            ("5. Quadra V3 Stops Trap", CARD_MINT),
        ],
    )

    cols = [
        ("Manual Guessing", CARD_SAND, BORDER, "Says 'Yes' quickly → misses impossible Friday deadlines, forgets auth/payment webhook hours, and loses profit in unpaid revisions."),
        ("Generic AI Chatbots", CARD_ROSE, CRIMSON, "Politely hallucinates unagreed pages, invents modern tech stacks, and gives optimistic quotes without verifying client text."),
        ("BriefReady (Quadra V3)", CARD_MINT, PINE_DARK, "Locks exact verbatim quotes, catches Hinglish/scope traps, adds hidden dependency hours, and blocks impossible deadlines/budgets."),
    ]
    for i, (ctitle, cbg, cbdr, cbody) in enumerate(cols):
        cx = 0.42 + i * 4.25
        add_round_card(s2, cx, 1.78, 3.98, 2.90, fill_color=cbg, border_color=cbdr, radius=0.05)
        add_text_box(s2, cx + 0.20, 1.98, 3.58, 0.42, ctitle, font_size=18, bold=True, color=INK if i < 2 else PINE_DARK, font_name="Georgia")
        ln = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx + 0.20), Inches(2.50), Inches(3.58), Inches(0.015))
        ln.fill.solid()
        ln.fill.fore_color.rgb = BORDER
        ln.line.fill.background()
        add_text_box(s2, cx + 0.20, 2.68, 3.58, 1.75, cbody, font_size=12.5, color=INK)
        if i < 2:
            add_text_box(s2, cx + 4.00, 3.00, 0.24, 0.35, "→", font_size=16, bold=True, color=NAVY_DARK, align=PP_ALIGN.CENTER)

    add_round_card(s2, 0.42, 4.95, 12.48, 1.80, fill_color=CARD_WHITE, border_color=BORDER, radius=0.05)
    bar_l = s2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(4.95), Inches(0.12), Inches(1.80))
    bar_l.fill.solid()
    bar_l.fill.fore_color.rgb = CRIMSON
    bar_l.line.fill.background()
    add_text_box(s2, 0.72, 5.10, 11.9, 0.25, "LIVE BROWSER CONFLICT TRAP VERIFIED IN QUADRA V3 (LOCALHOST BENCHMARK):", font_size=9.5, bold=True, color=CRIMSON)
    add_text_box(
        s2,
        0.72,
        5.38,
        11.9,
        0.58,
        '"Build an e-commerce store with Stripe subscriptions, real-time analytics dashboard, AI chatbot, custom CMS, and mobile app by Friday for $500 using React, FastAPI, Figma and PostgreSQL."',
        font_size=12.5,
        bold=True,
        color=NAVY_DARK,
    )
    add_text_box(
        s2,
        0.72,
        6.02,
        11.9,
        0.56,
        "→ BriefReady Quadra V3 Flags: 59/100 Clarity  ·  30/100 Feasibility (Conflict Trap)  ·  4.25x Timeline Overload  ·  +37h Hidden Deps (103–161h Total Effort)  ·  $500 vs ~$2,618 Floor!",
        font_size=12.2,
        bold=True,
        color=PINE_DARK,
    )

    # =========================================================================
    # SLIDE 3: REAL FREELANCER SURVEY PROOF (CLEARER GRAPH + REAL ARROWS)
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_chrome(s3, 3, TOTAL, "2. Real Freelancer Survey Proof", "Why do real teams lose time and margin on vague briefs?")
    add_flow_strip(
        s3,
        [
            ("20 Real Developer Interviews", CARD_BLUE),
            ("Top 4 Margin-Killing Causes", CARD_ROSE),
            ("Mapped Directly to Quadra Rules", CARD_SAND),
            ("Prevented Before Any Quote", PINE_DARK),
        ],
    )

    add_round_card(s3, 0.42, 1.72, 7.35, 5.05, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    hdr3 = s3.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(1.72), Inches(7.35), Inches(0.40))
    hdr3.fill.solid()
    hdr3.fill.fore_color.rgb = PINE_DARK
    hdr3.line.fill.background()
    add_text_box(s3, 0.56, 1.78, 7.1, 0.28, "●  SURVEY FINDINGS & BUILT-IN BRIEFREADY FIXES (EASY TO READ)", font_size=9.5, bold=True, color=WHITE)
    add_picture_fit(s3, charts["survey"], 0.52, 2.22, 7.15, 4.35)

    quotes3 = [
        ('"Client said make it pop. Four unpaid revisions later I learned."', "ANIL KUMAR  ·  FREELANCER.COM"),
        ('"We waited two weeks after launch date just waiting for brand copy & logo."', "MANIKA ARORA  ·  UPWORK"),
        ('"Client wanted e-commerce + AI chatbot by Friday for ₹15k with no KYC."', "REAL DISCOVERY TRAP AUDIT"),
    ]
    for i, (qt, who) in enumerate(quotes3):
        qy = 1.72 + i * 1.24
        add_round_card(s3, 7.98, qy, 4.92, 1.12, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
        barq = s3.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(7.98), Inches(qy), Inches(0.08), Inches(1.12))
        barq.fill.solid()
        barq.fill.fore_color.rgb = CRIMSON
        barq.line.fill.background()
        add_text_box(s3, 8.16, qy + 0.12, 4.64, 0.62, qt, font_size=11, bold=False, color=INK)
        add_text_box(s3, 8.16, qy + 0.78, 4.64, 0.24, who, font_size=8.5, bold=True, color=CRIMSON)

    add_round_card(s3, 7.98, 5.48, 4.92, 1.29, fill_color=CARD_MINT, border_color=PINE_DARK, radius=0.05)
    add_text_box(s3, 8.14, 5.60, 4.6, 0.24, "QUADRA V3 SOLUTION MAPPING", font_size=9.2, bold=True, color=PINE_DARK)
    add_text_box(
        s3,
        8.14,
        5.88,
        4.6,
        0.80,
        "Every survey blocker automatically triggers P1 client questions, locks 'To Be Confirmed' TBC tags, adds hidden dependencies (+hrs), and alerts if timeline or budget conflicts.",
        font_size=10.5,
        bold=True,
        color=INK,
    )

    # =========================================================================
    # SLIDE 4: FIRST IMPROVEMENT - QUADRA POWER ENGINE (PURE ADAPTION AI IN ENGINE B)
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_chrome(s4, 4, TOTAL, "3. First Improvement: Quad Power Verification Engine", "In simple words: how do 4 verification engines protect the developer?")
    add_flow_strip(
        s4,
        [
            ("Client Message Pasted", CARD_SAND),
            ("01. Memory + Hidden Chain", CARD_BLUE),
            ("02. Adaption AI Web", CARD_SAND),
            ("03. Neural Truth Gate", CARD_ROSE),
            ("04. Time & Budget Guard", CARD_MINT),
        ],
    )

    engines4 = [
        (
            "ENGINE A  ·  110-CASE DB & KNOWLEDGE GRAPH",
            NAVY_DARK,
            CARD_BLUE,
            "Checks similar real briefs and catches hidden technical chains automatically.\n\nPlain example: Client asks for 'Stripe + Auth + AI Chatbot' → Engine A immediately adds +37 hidden hrs (KYC webhooks, password reset, LLM guardrails) so you never underquote.",
        ),
        (
            "ENGINE B  ·  ADAPTION AI WEB DISCOVERY",
            PINE_DARK,
            CARD_SAND,
            "Pulls live & cached real-world reference standards via Adaption AI for that exact industry.\n\nPlain rule: Everything found from market benchmarks stays inside a clearly labeled 'Suggestion · Client Didn't Ask' box → zero invented scope leaks.",
        ),
        (
            "ENGINE C  ·  PYTORCH BRIEFVERIFIERNET (99.9% VAL)",
            CRIMSON,
            CARD_ROSE,
            "Reads every sentence like a strict senior tech lead to block hallucinated claims.\n\nPlain example: Catches sneaky Hinglish/hedged words ('jaldi', 'maybe later', 'simple') and strips any claim that isn't proved verbatim by client text offsets.",
        ),
        (
            "ENGINE D  ·  FEASIBILITY GUARD & EFFORT REGRESSION",
            PINE_MID,
            CARD_MINT,
            "Tests whether the client's budget and deadline obey software reality mathematically.\n\nPlain example: Sees 'by Friday (~32h)' vs '103–161h build' and '$500 vs ~$2,618 floor' → flashes CONFLICT TRAP & switches quote to Phase-1 MVP.",
        ),
    ]
    for i, (ehdr, ehcol, ebg, ebody) in enumerate(engines4):
        col = i % 2
        row = i // 2
        ex = 0.42 + col * 6.32
        ey = 1.72 + row * 2.58
        add_round_card(s4, ex, ey, 6.16, 2.40, fill_color=ebg, border_color=BORDER, radius=0.04)
        bar_e = s4.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(ex), Inches(ey), Inches(6.16), Inches(0.38))
        bar_e.fill.solid()
        bar_e.fill.fore_color.rgb = ehcol
        bar_e.line.fill.background()
        add_text_box(s4, ex + 0.14, ey + 0.06, 5.9, 0.28, ehdr, font_size=9.5, bold=True, color=WHITE)
        add_text_box(s4, ex + 0.18, ey + 0.48, 5.80, 1.80, ebody, font_size=11.0, color=INK)

    # =========================================================================
    # SLIDE 5: TECHNICAL PIPELINE & ML ARCHITECTURE (PURE ADAPTION AI IN ENGINE B)
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_chrome(s5, 5, TOTAL, "4. Technical Pipeline & Quadra Neural Architecture", "How do Next.js, FastAPI, Adaption AI, and 2 PyTorch models work together?")

    steps5 = [
        ("STEP 1 · INTAKE LOCK", "Zod 4 Offset Gate", "Locks exact verbatim substrings [start..end] on client text.", CARD_SAND, INK),
        ("STEP 2 · ENGINE A+", "TF-IDF (110) + Graph", "Finds top domain cluster + infers 8-edge hidden deps (+hrs).", CARD_BLUE, NAVY_DARK),
        ("STEP 3 · ENGINE B", "Adaption AI Web", "Pulls cached/live references strictly into TBC clusters.", CARD_SAND, AMBER),
        ("STEP 4 · ENGINE C", "BriefVerifierNet", "Classifies Confirmed/Unclear/Trap & blocks unquoted claims.", CARD_MINT, PINE_DARK),
        ("STEP 5 · ENGINE D", "BriefQuadNet + Quote", "Predicts Risk Tier, ML Hours & Buffer → Recommender + PDF.", CARD_ROSE, CRIMSON),
    ]
    for i, (sk, st, sd, sbg, shc) in enumerate(steps5):
        sx = 0.42 + i * 2.53
        add_round_card(s5, sx, 1.18, 2.34, 2.02, fill_color=sbg, border_color=BORDER, radius=0.04)
        bar_s = s5.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(sx), Inches(1.18), Inches(2.34), Inches(0.32))
        bar_s.fill.solid()
        bar_s.fill.fore_color.rgb = shc
        bar_s.line.fill.background()
        add_text_box(s5, sx + 0.08, 1.22, 2.18, 0.24, sk, font_size=8.2, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text_box(s5, sx + 0.08, 1.56, 2.18, 0.34, st, font_size=11.5, bold=True, color=INK, align=PP_ALIGN.CENTER)
        ln_s = s5.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(sx + 0.20), Inches(1.94), Inches(1.94), Inches(0.015))
        ln_s.fill.solid()
        ln_s.fill.fore_color.rgb = BORDER
        ln_s.line.fill.background()
        add_text_box(s5, sx + 0.10, 2.02, 2.14, 1.10, sd, font_size=9.8, color=INK_MUTED, align=PP_ALIGN.CENTER)
        if i < 4:
            add_text_box(s5, sx + 2.34, 2.02, 0.19, 0.30, "→", font_size=13, bold=True, color=PINE_DARK, align=PP_ALIGN.CENTER)

    add_round_card(s5, 0.42, 3.38, 6.08, 3.44, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    bars_bl = s5.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(3.38), Inches(6.08), Inches(0.34))
    bars_bl.fill.solid()
    bars_bl.fill.fore_color.rgb = NAVY_DARK
    bars_bl.line.fill.background()
    add_text_box(s5, 0.56, 3.42, 5.8, 0.24, "ENGINEERED SAFETY INVARIANTS & MULTI-HEAD ML DESIGN", font_size=9, bold=True, color=WHITE)
    add_bullets(
        s5,
        0.56,
        3.84,
        5.82,
        2.85,
        [
            ("One-Way Truth Gate", "Engine B (Adaption AI) and Domain DB rows can NEVER enter 'Confirmed' scope — only 'Suggestion' or 'To be confirmed'."),
            ("BriefVerifierNet", f"PyTorch MLP + LayerNorm trained on 12,156 samples → {dl.get('val_accuracy', 0.9993)*100:.2f}% val accuracy, {dl.get('val_macro_f1', 0.9993)*100:.2f}% macro-F1."),
            ("BriefQuadProjectNet", f"3-Head Neural Model predicting Feasibility ({quad.get('feasibility_val_accuracy', 0.9091)*100:.1f}% acc), Effort Hours (MAE ±{quad.get('effort_val_mae_hours', 6.43):.2f}h) & Semantic Traps (100%)."),
            ("Re-Analysis Loop", "If the developer objects in Verdict, /api/reanalyze re-runs Engine A–D with locked clarifications & dismissed IDs."),
        ],
        font_size=10.2,
    )

    add_round_card(s5, 6.72, 3.38, 6.18, 3.44, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    add_picture_fit(s5, charts["quad"], 6.82, 3.46, 5.98, 3.28)

    # =========================================================================
    # SLIDE 6: SECOND IMPROVEMENT & MVP - 10,000 CSV DATA MINING + REAL DATASET LINKS
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_chrome(s6, 6, TOTAL, "5. Second Improvement & MVP: 10k CSV Data Mining", "How did mining our 10,000-row CSV expose hidden failure styles and fix them?")
    add_flow_strip(
        s6,
        [
            ("1. Load 10,000 CSV Reviews", CARD_SAND),
            ("2. Mine Failed Styles & Clauses", CARD_ROSE),
            ("3. Upgrade Span & Rule Extractors", CARD_BLUE),
            ("4. Export Mined Enriched Corpus", PINE_DARK),
        ],
    )

    add_round_card(s6, 0.42, 1.68, 12.48, 3.46, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    add_picture_fit(s6, charts["mining"], 0.52, 1.72, 12.28, 3.38)

    # Bottom 3 Stat Callouts + Clickable Real Datasets Strip
    stat_cards = [
        ("10,000 CSV BASELINE vs QUADRA V3", f"{mining['baseline_mean_rating']:.2f}★ → {mining['v3_predicted_mean_rating']:.2f}★ (+{mining['rating_lift_points']:.2f}★ Lift)", "Baseline passed only 13.1% Confirmed & 3.7% All-3. Quadra V3 recovers to 98.8% Confirmed & 92.9% All-3.", CARD_MINT, PINE_DARK),
        ("HARDEST FAILURE STYLES SOLVED", "Budget 100% · Priority 99% · Hinglish 89%", "Clause wrapper stripping ('we need...', 'if possible...'), modal hedging & Hinglish lexicon expansion fixed blindspots.", CARD_BLUE, NAVY_DARK),
        ("RESERVED HOLDOUT ZERO-LEAK PROOF", f"1,500 / 1,500 Passed ({mining['v3_reserved_pct']:.1f}%) · All-3: 500/500", f"Evaluated strictly on held-out 500 briefs (+{mining['reserved_pass_gain_pct']:.1f}% over V1 baseline; up from 93.3% Phase 6).", CARD_SAND, CRIMSON),
    ]
    for i, (stitle, smetric, sdesc, sbg, shcol) in enumerate(stat_cards):
        sx = 0.42 + i * 4.24
        add_round_card(s6, sx, 5.26, 4.00, 1.15, fill_color=sbg, border_color=BORDER, radius=0.04)
        add_text_box(s6, sx + 0.14, 5.32, 3.72, 0.20, stitle, font_size=8.0, bold=True, color=shcol)
        add_text_box(s6, sx + 0.14, 5.52, 3.72, 0.24, smetric, font_size=10.2, bold=True, color=INK)
        add_text_box(s6, sx + 0.14, 5.78, 3.72, 0.56, sdesc, font_size=8.5, color=INK_MUTED)

    add_round_card(s6, 0.42, 6.50, 12.48, 0.42, fill_color=CARD_WHITE, border_color=PINE_DARK, radius=0.08)
    add_link_lines(
        s6,
        0.54,
        6.55,
        12.24,
        0.32,
        [
            ("CLICKABLE REAL DATASETS:   ", "BriefReady-complete.csv (10k Rows)", DS_COMPLETE_URI),
        ],
        font_size=9.0,
        label_color=PINE_DARK,
        link_color=INK,
    )
    add_link_lines(
        s6,
        4.95,
        6.55,
        2.95,
        0.32,
        [("·  ", "BriefReady-simplified.csv", DS_SIMPLIFIED_URI)],
        font_size=9.0,
        label_color=INK_MUTED,
        link_color=INK,
    )
    add_link_lines(
        s6,
        7.55,
        6.55,
        2.95,
        0.32,
        [("·  ", "110-Brief Corpus (.jsonl)", DS_CORPUS_URI)],
        font_size=9.0,
        label_color=INK_MUTED,
        link_color=INK,
    )
    add_link_lines(
        s6,
        10.20,
        6.55,
        2.60,
        0.32,
        [("·  ", "GitHub Repository", GITHUB_URL)],
        font_size=9.0,
        label_color=INK_MUTED,
        link_color=INK,
    )

    # =========================================================================
    # SLIDE 7: SECOND IMPROVEMENT & MVP - LIVE 1-5 STAR CSV COLLECTOR & RETRAINING LOOP
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_chrome(s7, 7, TOTAL, "6. Second Improvement & MVP: 1–5★ CSV & ML Loop", "How does every brief capture 1–5★ + 5–6 word CSV data & retrain our ML model?")

    add_round_card(s7, 0.42, 1.18, 6.90, 2.75, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    bars7a = s7.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(1.18), Inches(6.90), Inches(0.32))
    bars7a.fill.solid()
    bars7a.fill.fore_color.rgb = CRIMSON
    bars7a.line.fill.background()
    add_text_box(s7, 0.56, 1.22, 6.6, 0.24, "●  LIVE UI · IMMEDIATE POST-BRIEF 1–5★ & 5–6 WORD CSV COLLECTOR", font_size=8.6, bold=True, color=WHITE)
    add_picture_fit(s7, crops["review_csv"], 0.54, 1.56, 6.66, 2.28)

    add_round_card(s7, 0.42, 4.06, 6.90, 2.78, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    bars7b = s7.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(4.06), Inches(6.90), Inches(0.32))
    bars7b.fill.solid()
    bars7b.fill.fore_color.rgb = PINE_DARK
    bars7b.line.fill.background()
    add_text_box(s7, 0.56, 4.10, 6.6, 0.24, "●  LIVE UI · SECOND IMPROVEMENT & MVP CSV SCORECARD", font_size=8.6, bold=True, color=WHITE)
    add_picture_fit(s7, crops["verdict_mining"], 0.54, 4.44, 6.66, 2.32)

    add_round_card(s7, 7.52, 1.18, 5.38, 5.66, fill_color=CARD_SAND, border_color=BORDER, radius=0.04)
    add_text_box(s7, 7.72, 1.32, 4.98, 0.28, "END-TO-END CSV FEEDBACK → ML RETRAINING PIPELINE", font_size=10, bold=True, color=PINE_DARK)
    add_bullets(
        s7,
        7.72,
        1.66,
        4.98,
        4.55,
        [
            ("1. Post-Brief Prompt (UI)", "Right after creating the user brief, user picks 1–5 ★ and types 5–6 words (live counter checks ideal length) → writes directly to CSV."),
            ("2. Structured 15-Column CSV", "Logged via POST /api/feedback: timestamp, rating, approved, feedback_words, word_count, category, clarity, feasibility, counts."),
            ("3. Exportable & Audited", "One-click GET /api/feedback/csv export + live CSV row counter (verified row #1 saved cleanly during Playwright UI test)."),
            ("4. ML Efficiency Formula", "Rating = 2.0 + 3.0 × (Confirmed_Pass + Unclear_Pass + Missing_Pass) / 3.0 → V1 = 3.40★ vs V3 = 4.93★ (+1.53★ / +64.3% holdout gain)."),
            ("5. Live Retraining Endpoint", "POST /api/feedback/retrain updates BriefQuadProjectNet weights + metrics in 7.55s (200 OK verified) & reloads live backend."),
        ],
        font_size=10.0,
    )
    add_link_lines(
        s7,
        7.72,
        6.34,
        4.98,
        0.38,
        [("Live CSV File: ", "datasets/feedback_submissions.csv (Click to open)", DS_FEEDBACK_URI)],
        font_size=9.5,
        label_color=PINE_DARK,
        link_color=INK,
    )

    # =========================================================================
    # SLIDE 8: THIRD IMPROVEMENT - NEGLIGIBLE HALLUCINATION, PATH RECOMMENDER, COST & SECURITY
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_chrome(s8, 8, TOTAL, "7. Third Improvement: Zero Hallucinations, Cost & Security", "How do Negligible Hallucination, Recommender, Cost Calculator & Security protect freelance work?")

    add_round_card(s8, 0.42, 1.15, 12.48, 0.50, fill_color=CARD_WHITE, border_color=PINE_DARK, radius=0.08)
    add_text_box(
        s8,
        0.58,
        1.25,
        12.16,
        0.30,
        "THIRD IMPROVEMENT SUITE  ·  Negligible Hallucination + Direct Path Recommender + Cost Calculator + Complete Freelance Security Guide",
        font_size=10.5,
        bold=True,
        color=PINE_DARK,
        align=PP_ALIGN.CENTER,
    )

    # Left Column: 4 Crisp Pillar Cards covering exact Comment 9 requirements
    pillars8 = [
        ("1. NEGLIGIBLE HALLUCINATION", CRIMSON, CARD_ROSE, "Strict [start..end] verbatim offsets + One-Way Truth Gate force unquoted assumptions strictly to TBC (100% Holdout / 0% leaked scope)."),
        ("2. DIRECT PATH RECOMMENDER", NAVY_DARK, CARD_BLUE, "Auto-scores Clarity + Feasibility and selects Path A (Lean MVP), Path B (Balanced App), or Path C (Custom AI) with concrete day 1–4 actions."),
        ("3. PROJECT COST CALCULATOR", PINE_MID, CARD_MINT, "Interactive INR (₹) & USD ($) quote builder seeded by ML Effort hours, +33% TBC risk buffer sliders, workstream hours & 30/40/30 milestones."),
        ("4. FREELANCE SECURITY GUIDE", PINE_DARK, CARD_SAND, "Built into Verdict/Planner UI & PDF: 1) .env Secret Vault Isolation  2) Least-Privilege Client Staging  3) OWASP Auth/HMAC Checks  4) npm/pip Audit & Clean IP Transfer."),
    ]
    for i, (pt, pc, pbg, pdesc) in enumerate(pillars8):
        py = 1.84 + i * 1.26
        add_round_card(s8, 0.42, py, 5.75, 1.16, fill_color=pbg, border_color=BORDER, radius=0.04)
        bar8 = s8.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.42), Inches(py), Inches(0.10), Inches(1.16))
        bar8.fill.solid()
        bar8.fill.fore_color.rgb = pc
        bar8.line.fill.background()
        add_text_box(s8, 0.62, py + 0.08, 5.42, 0.24, pt, font_size=9.5, bold=True, color=pc)
        add_text_box(s8, 0.62, py + 0.34, 5.42, 0.76, pdesc, font_size=9.6, color=INK)

    # Right Column: Two Live Captured UI Screens of Recommender+Cost & Freelance Security Guide
    add_round_card(s8, 6.36, 1.84, 6.54, 2.46, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    h8a = s8.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.36), Inches(1.84), Inches(6.54), Inches(0.30))
    h8a.fill.solid()
    h8a.fill.fore_color.rgb = NAVY_DARK
    h8a.line.fill.background()
    add_text_box(s8, 6.48, 1.87, 6.30, 0.24, "●  LIVE UI · DIRECT PATH RECOMMENDER & INR/USD COST CALCULATOR", font_size=8.4, bold=True, color=WHITE)
    add_picture_fit(s8, crops["planner_paths_calc"], 6.46, 2.18, 6.34, 2.06)

    add_round_card(s8, 6.36, 4.42, 6.54, 2.46, fill_color=CARD_WHITE, border_color=BORDER, radius=0.04)
    h8b = s8.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.36), Inches(4.42), Inches(6.54), Inches(0.30))
    h8b.fill.solid()
    h8b.fill.fore_color.rgb = PINE_DARK
    h8b.line.fill.background()
    add_text_box(s8, 6.48, 4.45, 6.30, 0.24, "●  LIVE UI · COMPLETE FREELANCE CLIENT SECURITY & IP GUIDE", font_size=8.4, bold=True, color=WHITE)
    add_picture_fit(s8, crops["planner_security"], 6.46, 4.76, 6.34, 2.06)

    # =========================================================================
    # SLIDE 9: FULL TECH STACK & REAL DATASET / VERIFICATION SCORECARD
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_chrome(s9, 9, TOTAL, "8. Complete Tech Stack & Verified Test Suite", "Every framework, AI engine, dataset & automated test verified passing")

    stack_rows = [
        ("Frontend UI / UX", "Next.js 16.5.1 (App Router) · React 19.3.1 · TypeScript · CSS Modules", "Split verbatim highlight workbench, interactive INR/USD calculator, Freelance Security Guide & 1–5★ CSV bar.", CARD_BLUE),
        ("API & Agile Spec PDF", "Python 3 · FastAPI · Pydantic · Uvicorn · ReportLab", "Serves /analyze, /reanalyze, /recommend, /report/pdf (Agile Spec + Security Guide), /feedback, /feedback/csv & /retrain.", CARD_SAND),
        ("Quadra AI / ML / DL", "PyTorch BriefVerifierNet · BriefQuadProjectNet · scikit-learn TF-IDF", "99.93% BriefVerifierNet val acc · 90.91% Feasibility (4-tier) · ±6.43h Effort MAE · 100% Trap Recall · 8-Edge Graph.", CARD_MINT),
        ("Adaption AI & Datasets", "Adaption AI Web Discovery (Engine B) · 10k CSV Miner", "10,000-row mined CSV (3.40★ → 4.93★) · 100.0% holdout (1,500/1,500) · Live 1–5★ CSV storage.", CARD_WHITE),
    ]
    for i, (layer, tools, role, bg) in enumerate(stack_rows):
        sy = 1.18 + i * 1.10
        add_round_card(s9, 0.42, sy, 12.48, 0.98, fill_color=bg, border_color=BORDER, radius=0.04)
        badge = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.56), Inches(sy + 0.17), Inches(2.25), Inches(0.64))
        badge.adjustments[0] = 0.14
        badge.fill.solid()
        badge.fill.fore_color.rgb = PINE_DARK if i % 2 == 0 else NAVY_DARK
        badge.line.fill.background()
        add_text_box(s9, 0.62, sy + 0.33, 2.13, 0.32, layer, font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text_box(s9, 3.00, sy + 0.14, 4.40, 0.72, tools, font_size=11.3, bold=True, color=INK)
        add_text_box(s9, 7.52, sy + 0.16, 5.20, 0.70, role, font_size=10.3, color=INK_MUTED)

    add_round_card(s9, 0.42, 5.66, 12.48, 1.12, fill_color=PINE_DARK, border_color=BORDER_DARK_GREEN, radius=0.05)
    checks = [
        ("39 / 39", "Pytest Passed\n(Backend + Phase 6–8)"),
        ("37 / 37", "Vitest Passed\n(TS Engine + Adapter)"),
        ("0 Errors", "TypeScript + ESLint\n+ Next Build Clean"),
        ("100.0%", "Holdout Pass\n(1,500 / 1,500 Checks)"),
        ("7.55s", "Live CSV Retrain\n(200 OK in Browser)"),
    ]
    for idx, (cnum, clbl) in enumerate(checks):
        cx = 0.62 + idx * 2.46
        add_text_box(s9, cx, 5.74, 2.30, 0.36, cnum, font_size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_text_box(s9, cx, 6.12, 2.30, 0.48, clbl, font_size=8.8, color=SOFT_GREEN_TXT, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 10: CLOSING PAGE WITH CLICKABLE GITHUB, LIVE LINK & DATASETS
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_bg(s10, PINE_DARK)
    add_picture_fit(s10, BRAND / "codearceus-logo.png", 0.45, 0.26, 0.88, 0.66)
    add_text_box(s10, 1.44, 0.36, 8.2, 0.34, "ROUND 3 FINAL SUBMISSION  ·  TEAM CODEARCEUS", font_size=10.5, bold=True, color=SOFT_GREEN_TXT)
    add_picture_fit(s10, BRAND / "wecoders-logo.png", 11.90, 0.24, 0.98, 0.62)

    add_text_box(
        s10,
        0.55,
        1.10,
        7.35,
        2.15,
        "Clarify First.\nMine Feedback.\nDeliver Securely.",
        font_size=44,
        bold=True,
        color=WHITE,
        font_name="Georgia",
    )
    add_text_box(
        s10,
        0.58,
        3.32,
        7.35,
        0.85,
        "BriefReady Quadra V3 delivers all three commitments end-to-end: Quadra Power Engine (Adaption AI), Second Improvement & MVP (10k CSV Mining + 1–5★ CSV Loop), and Third Improvement (Negligible Hallucinations, Cost Calculator & Complete Freelance Security Guide).",
        font_size=11.8,
        color=SOFT_GREEN_TXT,
    )

    add_round_card(s10, 0.58, 4.30, 7.38, 2.15, fill_color=CARD_WHITE, border_color=BORDER_DARK_GREEN, radius=0.05)
    add_text_box(s10, 0.78, 4.42, 6.98, 0.24, "CLICKABLE PROJECT LINKS · LIVE APP · GITHUB REPO · DATASETS", font_size=9.4, bold=True, color=PINE_DARK)
    add_link_lines(
        s10,
        0.78,
        4.72,
        6.98,
        1.65,
        [
            ("• Live Web Link: ", "https://briefready-w55i.onrender.com/  (Click to launch)", LIVE_URL),
            ("• GitHub Repository: ", "https://github.com/Krishnabhasin98/BriefReady  (Click to view)", GITHUB_URL),
            ("• Complete 10k CSV Dataset: ", "datasets/BriefReady-complete.csv  (10,000 Rows · Click)", DS_COMPLETE_URI),
            ("• Simplified 10k CSV Dataset: ", "datasets/BriefReady-simplified.csv  (10,000 Rows · Click)", DS_SIMPLIFIED_URI),
            ("• Live User Feedback CSV: ", "datasets/feedback_submissions.csv  (1–5★ Logs · Click)", DS_FEEDBACK_URI),
        ],
        font_size=10.2,
        label_color=INK,
        link_color=INK,
    )

    add_round_card(s10, 8.28, 1.08, 4.60, 5.36, fill_color=PINE_DARK, border_color=BORDER_DARK_GREEN, radius=0.05)
    add_text_box(s10, 8.50, 1.24, 4.16, 0.26, "BUILT BY TEAM CODEARCEUS", font_size=10, bold=True, color=LINK_MINT)
    for idx, (m_name, m_role) in enumerate(TEAM_MEMBERS):
        ry = 1.62 + idx * 0.78
        add_round_card(s10, 8.50, ry, 4.16, 0.68, fill_color=PINE_MID if idx == 0 else PINE_DARK, border_color=BORDER_DARK_GREEN, radius=0.10)
        add_text_box(s10, 8.64, ry + 0.08, 3.88, 0.24, m_name, font_size=11.5, bold=True, color=WHITE)
        add_text_box(s10, 8.64, ry + 0.34, 3.88, 0.24, m_role, font_size=8.8, color=SOFT_GREEN_TXT)

    add_text_box(s10, 0.58, 6.72, 8.6, 0.30, "Engine B: Adaption AI  ·  Hackathon Partners: Inkloom & WeCode Coders · CodeEncoders  ·  Made by CodeArceus", font_size=10, color=SOFT_GREEN_TXT)
    add_round_card(s10, 9.65, 6.60, 1.74, 0.50, fill_color=WHITE, border_color=None, radius=0.14)
    add_picture_fit(s10, BRAND / "inkloom-logo.png", 9.73, 6.64, 1.58, 0.42)
    add_round_card(s10, 11.50, 6.60, 1.46, 0.50, fill_color=WHITE, border_color=None, radius=0.14)
    add_picture_fit(s10, BRAND / "adaption-logo.png", 11.58, 6.64, 1.30, 0.42)

    out_internal = ARTIFACTS / "BriefReady_Quadra_V3_Pitch.pptx"
    out_root = ROOT.parent / "BriefReady_Quadra_V3_Pitch.pptx"
    prs.save(out_internal)
    _patch_hyperlink_theme_black(out_internal)
    prs.save(out_root)
    _patch_hyperlink_theme_black(out_root)
    print(f"Saved updated 10-slide PPTX -> {out_internal} and {out_root}")


if __name__ == "__main__":
    build_deck()
