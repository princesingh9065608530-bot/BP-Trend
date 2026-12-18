"""Generate the elaborated 11-slide PPTX preserving the official TIT Main template
with Neo-Brutalist elaborated content cards and official tech-stack logos.

Run:
    python -m presentation.build_pptx
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from presentation.render_assets import (
    export_svg_files,
    render_architecture_diagram,
    render_brutalist_logo_cards,
    render_real_trend_chart,
    render_test_metrics_chart,
    render_tit_headers,
)


# Official TIT Template Colors + Neo-Brutalist Accents
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x0D, 0x0D, 0x0D)
TIT_RED = RGBColor(0xC0, 0x00, 0x00)
TIT_NAVY = RGBColor(0x00, 0x20, 0x60)
TIT_GREEN = RGBColor(0x38, 0x57, 0x23)
GRAY_LINE = RGBColor(0x88, 0x88, 0x88)
GRAY_NUM = RGBColor(0x7F, 0x7F, 0x7F)

BLUE = RGBColor(0x15, 0x57, 0x99)
BLUE_SOFT = RGBColor(0xE8, 0xF1, 0xFB)
RED_SOFT = RGBColor(0xFD, 0xF2, 0xF2)
YELLOW = RGBColor(0xFF, 0xD6, 0x0A)
GREEN = RGBColor(0x16, 0x65, 0x34)
GREEN_SOFT = RGBColor(0xEE, 0xF8, 0xF2)
SLATE = RGBColor(0x33, 0x41, 0x55)

OUT_PPTX = Path(__file__).resolve().parent.parent / "BP_Trend_Analysis_TIT_Official.pptx"


def _set_bg(slide, color: RGBColor = WHITE) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def _brutalist_box(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    fill_color: RGBColor = WHITE,
    border_pt: float = 2.25,
    shadow_offset: float = 0.06,
):
    if shadow_offset > 0:
        sh = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(x + shadow_offset),
            Inches(y + shadow_offset),
            Inches(w),
            Inches(h),
        )
        sh.fill.solid()
        sh.fill.fore_color.rgb = BLACK
        sh.line.fill.background()

    box = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE,
        Inches(x),
        Inches(y),
        Inches(w),
        Inches(h),
    )
    box.fill.solid()
    box.fill.fore_color.rgb = fill_color
    box.line.color.rgb = BLACK
    box.line.width = Pt(border_pt)
    return box


def _add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    font_size: int = 13,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = BLACK,
    align=PP_ALIGN.LEFT,
    font_name: str = "Segoe UI",
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return tb


def _add_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: list[tuple[str, str]],
    font_size: int = 11.5,
    space_after: int = 6,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)

    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r_lead = p.add_run()
        r_lead.text = f"▪ {lead}: " if lead else "▪ "
        r_lead.font.name = "Segoe UI"
        r_lead.font.size = Pt(font_size)
        r_lead.font.bold = True
        r_lead.font.color.rgb = TIT_NAVY

        r_body = p.add_run()
        r_body.text = body
        r_body.font.name = "Segoe UI"
        r_body.font.size = Pt(font_size)
        r_body.font.bold = False
        r_body.font.color.rgb = SLATE
    return tb


def _add_official_header(slide, strip_path: Path, title: str, subtitle: str, page_num: int) -> None:
    """Apply the exact white official TIT Main inner-slide template."""
    _set_bg(slide, WHITE)

    # Top-right official TIT/NBA/NIRF/27 Years/Unbeatable Placements strip
    slide.shapes.add_picture(str(strip_path), Inches(5.30), Inches(0.08), width=Inches(7.45))

    # Official thin gray divider line across the top
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.76), Inches(12.23), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = GRAY_LINE
    line.line.fill.background()

    # Exact Red Official Slide Title (left aligned)
    _add_text(slide, 0.55, 0.84, 9.8, 0.50, title, font_size=26, bold=True, color=TIT_RED, font_name="Segoe UI")
    _add_text(slide, 0.55, 1.32, 12.2, 0.30, subtitle, font_size=11.5, bold=True, color=TIT_NAVY)

    # Official Footer (www.tit.edu.in on left, gray page number on right)
    _add_text(slide, 0.55, 7.10, 4.0, 0.28, "www.tit.edu.in", font_size=10, bold=False, color=BLACK)
    _add_text(slide, 12.10, 7.06, 0.68, 0.32, str(page_num), font_size=12, bold=False, color=GRAY_NUM, align=PP_ALIGN.RIGHT)


def build_presentation() -> Path:
    export_svg_files()
    cover_hdr, inner_strip = render_tit_headers()
    logos = render_brutalist_logo_cards()
    trend_chart = render_real_trend_chart()
    test_chart = render_test_metrics_chart()
    arch_diagram = render_architecture_diagram()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: OFFICIAL COVER SLIDE (Preserved Template + Brutalist Cards)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, WHITE)

    # Official centered TIT Main | NBA | NIRF header
    s1.shapes.add_picture(str(cover_hdr), Inches(2.05), Inches(0.28), width=Inches(9.23))

    # Official Red Centered Project Title
    _add_text(
        s1, 0.8, 1.80, 11.73, 0.68,
        "AI-Based Blood Pressure Trend Analysis",
        font_size=32, bold=True, color=TIT_RED, align=PP_ALIGN.CENTER, font_name="Segoe UI",
    )
    _add_text(
        s1, 1.2, 2.46, 10.93, 0.36,
        "Longitudinal Monitoring, 2017 AHA/ACC Staging, Anomaly Detection, Grounded Groq AI & 3D Telemetry",
        font_size=12.5, bold=True, color=TIT_NAVY, align=PP_ALIGN.CENTER,
    )

    # Left & Right Presenter Blocks (matching official two-column layout in brutalist cards)
    _brutalist_box(s1, 1.05, 3.18, 5.25, 2.38, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s1, 1.22, 3.33, 2.1, 0.30, fill_color=TIT_RED, border_pt=1.5, shadow_offset=0.0)
    _add_text(s1, 1.22, 3.34, 2.1, 0.28, "PRESENTED BY // 01", font_size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_text(
        s1, 1.22, 3.74, 4.9, 1.70,
        "Name: PRINCE KUMAR\nEnrolment No: 0111AS241101\nSemester: 5th\nCourse/Branch: CSE(AIDS)\nCollege: TIT MAIN",
        font_size=15, bold=True, color=TIT_NAVY, font_name="Segoe UI",
    )

    _brutalist_box(s1, 7.03, 3.18, 5.25, 2.38, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s1, 7.20, 3.33, 2.1, 0.30, fill_color=TIT_NAVY, border_pt=1.5, shadow_offset=0.0)
    _add_text(s1, 7.20, 3.34, 2.1, 0.28, "PRESENTED BY // 02", font_size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_text(
        s1, 7.20, 3.74, 4.9, 1.70,
        "Name: PRINCE RAGUWANSHI\nEnrolment No: 0111AS241102\nSemester: 5th\nCourse/Branch: CSE(AIDS)\nCollege: TIT MAIN",
        font_size=15, bold=True, color=TIT_NAVY, font_name="Segoe UI",
    )

    # Bottom Centered Olive-Green Guided By Block (exact template color #385723)
    _brutalist_box(s1, 3.35, 5.95, 6.63, 1.02, fill_color=BLUE_SOFT, border_pt=2.5, shadow_offset=0.06)
    _add_text(
        s1, 3.5, 6.08, 6.33, 0.78,
        "Guided By: Prof. Ritu Patel\nDepartment: CSE (AI & Data Science) — TIT MAIN",
        font_size=17, bold=True, color=TIT_GREEN, align=PP_ALIGN.CENTER, font_name="Segoe UI",
    )

    # =========================================================================
    # SLIDE 2: TABLE OF CONTENTS
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_official_header(s2, inner_strip, "Table of Contents", "Comprehensive 8-section walkthrough covering clinical framing, design, implementation & testing.", 2)

    toc_items = [
        ("1", "Introduction", "Clinical context, problem statement, objectives, scope & safety boundary", BLUE_SOFT),
        ("2", "Literature Review", "Paper logs, cuff apps, black-box ML & research gaps solved", WHITE),
        ("3", "System Design / Methodology", "3-tier RBAC architecture, 8-table schema, AHA, OLS & Z-score math", RED_SOFT),
        ("4", "Technologies Used", "Official SVG tech stack: Python, Flask, MySQL, HTML/CSS/JS, Chart.js, Groq AI", WHITE),
        ("5", "Implementation", "Pure-Python ai_engine, Flask REST API, 3D Canvas & GitHub Pages UI", WHITE),
        ("6", "Testing, Results", "26/26 local Pytest suite, 20/20 GitHub Actions CI & TC-01..TC-15 matrix", BLUE_SOFT),
        ("7", "Conclusion & Future Enhancement Scope", "Key takeaways, BLE cuff sync, lifestyle tags & cloud scaling", WHITE),
        ("8", "References / Bibliography", "2017 ACC/AHA Guidelines, Isolation Forest, Flask, Groq & DPDP Act 2023", YELLOW),
    ]
    for idx, (num, head, desc, col) in enumerate(toc_items):
        col_idx = idx % 2
        row_idx = idx // 2
        bx = 0.55 + col_idx * 6.22
        by = 1.78 + row_idx * 1.25
        _brutalist_box(s2, bx, by, 5.98, 1.08, fill_color=col, border_pt=2.25, shadow_offset=0.06)
        _brutalist_box(s2, bx + 0.16, by + 0.20, 0.66, 0.66, fill_color=TIT_NAVY, border_pt=1.5, shadow_offset=0.0)
        _add_text(s2, bx + 0.16, by + 0.28, 0.66, 0.48, num, font_size=18, bold=True, color=YELLOW, align=PP_ALIGN.CENTER, font_name="Consolas")
        _add_text(s2, bx + 0.96, by + 0.14, 4.88, 0.36, head, font_size=15, bold=True, color=TIT_NAVY)
        _add_text(s2, bx + 0.96, by + 0.52, 4.88, 0.46, desc, font_size=10.5, bold=False, color=SLATE)

    # =========================================================================
    # SLIDE 3: INTRODUCTION
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_official_header(s3, inner_strip, "Introduction", "Context, problem statement, objectives, scope, and project roadmap.", 3)

    _brutalist_box(s3, 0.55, 1.78, 5.95, 3.75, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    _brutalist_box(s3, 0.72, 1.94, 2.7, 0.32, fill_color=TIT_RED, border_pt=1.5, shadow_offset=0.0)
    _add_text(s3, 0.72, 1.96, 2.7, 0.28, "PROBLEM STATEMENT", font_size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s3, 0.72, 2.40, 5.6, 3.0, [
        ("Isolated Readings Mislead", "Single BP measurements swing due to posture, anxiety, or white-coat effects, hiding slow upward drift."),
        ("Fragmented Manual Diaries", "Paper logs and spreadsheets lack moving averages, circadian splits, or 2017 AHA/ACC staging."),
        ("No Anomaly Attribution", "Conventional trackers do not distinguish normal daily fluctuation from acute hypertensive spikes."),
        ("Doctor Sharing Friction", "Consolidating historical trends with privacy consent prior to medical visits requires manual effort."),
    ], font_size=11.5, space_after=8)

    _brutalist_box(s3, 6.80, 1.78, 5.98, 3.75, fill_color=BLUE_SOFT, border_pt=2.25, shadow_offset=0.06)
    _brutalist_box(s3, 6.98, 1.94, 3.1, 0.32, fill_color=TIT_NAVY, border_pt=1.5, shadow_offset=0.0)
    _add_text(s3, 6.98, 1.96, 3.1, 0.28, "OBJECTIVES & ROADMAP", font_size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s3, 6.98, 2.40, 5.6, 3.0, [
        ("Frictionless Input", "Drag-and-drop CSV upload, 4 built-in clinical demo scenarios, and validated manual entry."),
        ("Deterministic Engine", "2017 AHA/ACC staging, rolling moving averages, OLS regression slopes & Z-score anomaly flags."),
        ("Grounded AI Assistant", "Plain-English trend summaries & interactive Q&A via Groq LLM constrained to verified metrics."),
        ("RBAC & Vector PDF Export", "Patient, Doctor & Admin roles with instant consent revocation and embedded-chart PDF reports."),
    ], font_size=11.5, space_after=8)

    _brutalist_box(s3, 0.55, 5.78, 12.23, 1.05, fill_color=YELLOW, border_pt=2.25, shadow_offset=0.06)
    _add_text(s3, 0.75, 5.88, 11.8, 0.30, "SCOPE & MEDICAL SAFETY BOUNDARY", font_size=11.5, bold=True, color=BLACK, font_name="Consolas")
    _add_text(s3, 0.75, 6.20, 11.8, 0.50, "Educational trend-analysis platform — NOT a diagnostic medical device. Automatically flags readings >180/120 mmHg with urgent medical-guidance notices and never prescribes medication.", font_size=11, bold=True, color=BLACK)

    # =========================================================================
    # SLIDE 4: LITERATURE REVIEW
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    _add_official_header(s4, inner_strip, "Literature Review", "Existing work, comparative analysis, and identified research/product gaps.", 4)

    headers = ["Approach / Existing System", "Capabilities", "Key Limitations & Gaps", "Our Platform Solution"]
    rows = [
        ("Paper Diaries & Spreadsheets", "Manual date & BP recording", "No AHA staging, no moving averages, hard to share cleanly", "Automated stats, 7-pt MA & 1-click PDF reports"),
        ("Device Companion Apps (Omron)", "BLE cuff sync & basic history", "Vendor lock-in, no regression slope, no interactive AI Q&A", "Open CSV import + 3D explorer + Groq AI Q&A"),
        ("Black-Box Deep Learning (LSTM)", "Pattern learning on huge ICU sets", "Needs thousands of points; unexplainable in clinical viva", "Transparent OLS slope + Z-score stable on small logs"),
        ("Generic LLM Health Chatbots", "Conversational responses", "Prone to numeric hallucinations & unsafe medical advice", "Strict deterministic JSON contract grounds every answer"),
    ]
    col_w = [2.6, 2.5, 3.65, 3.48]
    col_x = [0.55]
    for w in col_w[:-1]:
        col_x.append(col_x[-1] + w)

    for cx, cw, htxt in zip(col_x, col_w, headers):
        _brutalist_box(s4, cx, 1.82, cw, 0.52, fill_color=TIT_NAVY, border_pt=2.0, shadow_offset=0.0)
        _add_text(s4, cx + 0.08, 1.92, cw - 0.16, 0.34, htxt, font_size=11, bold=True, color=YELLOW, align=PP_ALIGN.CENTER)

    for r_idx, row in enumerate(rows):
        ry = 2.38 + r_idx * 0.90
        bg = WHITE if r_idx % 2 == 0 else BLUE_SOFT
        for c_idx, (cx, cw, val) in enumerate(zip(col_x, col_w, row)):
            cell_bg = GREEN_SOFT if c_idx == 3 else bg
            _brutalist_box(s4, cx, ry, cw, 0.88, fill_color=cell_bg, border_pt=2.0, shadow_offset=0.0)
            _add_text(s4, cx + 0.08, ry + 0.12, cw - 0.16, 0.68, val, font_size=10, bold=(c_idx == 0), color=TIT_NAVY if c_idx == 0 else SLATE)

    _brutalist_box(s4, 0.55, 6.18, 12.23, 0.68, fill_color=RED_SOFT, border_pt=2.25, shadow_offset=0.05)
    _add_text(s4, 0.75, 6.32, 11.8, 0.42, "RESEARCH GAP SOLVED: Unifying small-data statistical explainability, deterministic AHA safety bounds, patient-controlled doctor consent, and zero-hallucination AI summaries.", font_size=10.5, bold=True, color=TIT_RED)

    # =========================================================================
    # SLIDE 5: SYSTEM DESIGN / METHODOLOGY
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    _add_official_header(s5, inner_strip, "System Design / Methodology", "Three-tier web architecture, 8-table relational schema, and mathematical trend pipeline.", 5)

    _brutalist_box(s5, 0.55, 1.78, 6.65, 5.05, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    s5.shapes.add_picture(str(arch_diagram), Inches(0.68), Inches(1.90), width=Inches(6.38))
    _add_text(s5, 0.70, 5.78, 6.35, 0.92, "8-Table Schema: users, patient_profiles, doctor_profiles, bp_readings (with created_at, updated_at, deleted_at), doctor_access (grant/revoke history), doctor_notes, reports, audit_logs.", font_size=10, bold=True, color=TIT_NAVY)

    methods = [
        ("1. 2017 AHA/ACC CLASSIFICATION", BLUE_SOFT,
         "Top-down clinical threshold rules: Crisis (>180 or >120) -> Stage 2 (>=140 or >=90) -> Stage 1 (130-139 or 80-89) -> Elevated (120-129 & <80) -> Normal."),
        ("2. OLS TREND & MOVING AVERAGE", WHITE,
         "Rolling N-pt MA smooths daily swings. OLS slope = Sum((x-mx)(y-my))/Sum((x-mx)^2)*7 (mmHg/wk) with +/-0.8 neutral band; returns Insufficient data if <5 pts."),
        ("3. ANOMALY & SPIKE DETECTION", RED_SOFT,
         "Personal Z-score |z| >= 2.2 on SBP, DBP, or Pulse + multivariate Z-distance >= 3.2 (+ Isolation Forest in Streamlit) + immediate >180/120 safety escalation."),
        ("4. GROUNDED AI EXPLANATION", YELLOW,
         "Deterministic engine outputs Appendix-B JSON contract. Groq LLM (openai/gpt-oss-20b) explains verified numbers; falls back to rule templates if offline."),
    ]
    for idx, (m_title, m_col, m_body) in enumerate(methods):
        my = 1.78 + idx * 1.28
        _brutalist_box(s5, 7.45, my, 5.33, 1.15, fill_color=m_col, border_pt=2.25, shadow_offset=0.06)
        _add_text(s5, 7.62, my + 0.08, 5.0, 0.28, m_title, font_size=10.5, bold=True, color=TIT_NAVY if m_col != YELLOW else BLACK, font_name="Consolas")
        _add_text(s5, 7.62, my + 0.36, 5.0, 0.72, m_body, font_size=9.8, bold=False, color=BLACK if m_col == YELLOW else SLATE)

    # =========================================================================
    # SLIDE 6: TECHNOLOGIES USED (OFFICIAL LOGOS)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    _add_official_header(s6, inner_strip, "Technologies Used", "Official tech stack across AI/ML, Generative AI, full-stack web APIs, 3D graphics, testing & deployment.", 6)

    logo_order = [
        "python", "flask", "sqlalchemy", "mysql",
        "html5", "css3", "javascript", "chartjs",
        "groq", "scikitlearn", "pytest", "github",
    ]
    for idx, key in enumerate(logo_order):
        c_i = idx % 4
        r_i = idx // 4
        lx = 0.60 + c_i * 3.10
        ly = 1.84 + r_i * 1.24
        s6.shapes.add_picture(str(logos[key]), Inches(lx), Inches(ly), width=Inches(2.85))

    _brutalist_box(s6, 0.60, 5.66, 12.15, 1.18, fill_color=BLUE_SOFT, border_pt=2.25, shadow_offset=0.06)
    s6.shapes.add_picture(str(logos["streamlit"]), Inches(0.80), Inches(5.82), width=Inches(2.65))
    s6.shapes.add_picture(str(logos["vercel"]), Inches(3.65), Inches(5.82), width=Inches(2.65))
    _add_text(s6, 6.55, 5.84, 6.0, 0.88, "ADDITIONAL CORE LIBRARIES:\n• FPDF2: Pure-vector PDF report generation\n• Bcrypt: Salted password hashing + CSRF token security\n• Custom HTML5 3D Canvas: Interactive 360-deg BP Space Explorer", font_size=10.5, bold=True, color=TIT_NAVY)

    # =========================================================================
    # SLIDE 7: IMPLEMENTATION
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    _add_official_header(s7, inner_strip, "Implementation", "Modules, key logic, security setup, 3D UI integration, and real 90-day analytics output.", 7)

    _brutalist_box(s7, 0.55, 1.78, 5.75, 5.05, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    _brutalist_box(s7, 0.72, 1.94, 2.8, 0.32, fill_color=TIT_NAVY, border_pt=1.5, shadow_offset=0.0)
    _add_text(s7, 0.72, 1.96, 2.8, 0.28, "MODULES & INTEGRATION", font_size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s7, 0.72, 2.40, 5.4, 4.3, [
        ("ai_engine/", "Pure-Python preprocessing, AHA staging, moving averages, OLS regression & Z-score anomaly detector."),
        ("backend/routes/", "REST APIs for Auth/CSRF, BP CRUD + CSV import, Sample loader, Groq AI chat, Doctor consent, Admin & PDF."),
        ("frontend/ & gh_pages/", "Minimalist clinical UI, custom graphic SVGs, Chart.js & zero-dependency Interactive 3D BP Explorer."),
        ("database/", "MySQL 8.x DDL (schema.sql) + idempotent demo seeder (seed_demo.py) for 4 roles & 90 readings."),
        ("Security Controls", "Bcrypt hashing, HttpOnly SameSite cookies, X-CSRFToken, login rate-limiter & soft deletes."),
    ], font_size=11, space_after=8)

    _brutalist_box(s7, 6.55, 1.78, 6.23, 3.95, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    s7.shapes.add_picture(str(trend_chart), Inches(6.68), Inches(1.88), width=Inches(5.96))

    _brutalist_box(s7, 6.55, 5.90, 6.23, 0.92, fill_color=YELLOW, border_pt=2.25, shadow_offset=0.06)
    _add_text(s7, 6.72, 6.02, 5.9, 0.70, "MULTI-MODE DEPLOYMENT:\n1) GitHub Pages Static Edition (gh_pages/)   2) Flask + MySQL/SQLite + Vercel (api/index.py)   3) Streamlit Workbench (app.py)", font_size=10, bold=True, color=BLACK)

    # =========================================================================
    # SLIDE 8: TESTING, RESULTS
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    _add_official_header(s8, inner_strip, "Testing, Results", "Automated test cases, RBAC/consent verification, metrics, and edge-case error analysis.", 8)

    kpis = [
        ("26 / 26", "LOCAL PYTEST PASSED", TIT_NAVY, WHITE),
        ("20 / 20", "GITHUB ACTIONS CI PASSED", GREEN, WHITE),
        ("15 / 15", "PRD CASES (TC-01..15)", TIT_RED, WHITE),
        ("0 LEAKS", "SECRET SCAN CLEAN", YELLOW, BLACK),
    ]
    for idx, (val, lbl, bgc, fgc) in enumerate(kpis):
        kx = 0.55 + idx * 3.12
        _brutalist_box(s8, kx, 1.78, 2.88, 0.96, fill_color=bgc, border_pt=2.25, shadow_offset=0.05)
        _add_text(s8, kx + 0.1, 1.84, 2.68, 0.44, val, font_size=21, bold=True, color=fgc, align=PP_ALIGN.CENTER, font_name="Arial Black")
        _add_text(s8, kx + 0.1, 2.32, 2.68, 0.30, lbl, font_size=9.5, bold=True, color=fgc, align=PP_ALIGN.CENTER, font_name="Consolas")

    _brutalist_box(s8, 0.55, 2.95, 6.25, 3.88, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    _add_text(s8, 0.72, 3.05, 5.9, 0.32, "VERIFIED ACCEPTANCE & ERROR-ANALYSIS MATRIX", font_size=11.5, bold=True, color=TIT_NAVY, font_name="Consolas")
    _add_bullets(s8, 0.72, 3.42, 5.9, 3.3, [
        ("TC-01 / TC-02 (Auth)", "Patient/Doctor signup, admin self-signup denied (403), CSRF & login rate-limit (429) verified."),
        ("TC-03 – TC-06 (CRUD)", "Rejects SBP <= DBP, missing CSV columns, empty files; blocks cross-user edits (403); 2-min dup guard."),
        ("TC-07 – TC-10 (AI/Trend)", "Exact mean/min/max verified; <5 pts returns Insufficient data; >180/120 triggers crisis banner."),
        ("TC-11 – TC-13 (Consent)", "Unverified & unshared doctors blocked (403); consent revocation blocks immediately."),
        ("TC-14 / TC-15 (PDF/Admin)", "Date-filtered PDF with vector chart verified; Admin strictly denied private BP access."),
    ], font_size=10, space_after=6)

    _brutalist_box(s8, 7.05, 2.95, 5.73, 3.88, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    s8.shapes.add_picture(str(test_chart), Inches(7.16), Inches(3.08), width=Inches(5.50))

    # =========================================================================
    # SLIDE 9: CONCLUSION & FUTURE ENHANCEMENT SCOPE
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    _add_official_header(s9, inner_strip, "Conclusion & Future Enhancement Scope", "Key takeaways, platform limitations, and next steps for clinical integration.", 9)

    _brutalist_box(s9, 0.55, 1.78, 5.95, 5.05, fill_color=BLUE_SOFT, border_pt=2.25, shadow_offset=0.06)
    _brutalist_box(s9, 0.72, 1.94, 2.5, 0.32, fill_color=TIT_NAVY, border_pt=1.5, shadow_offset=0.0)
    _add_text(s9, 0.72, 1.96, 2.5, 0.28, "KEY CONCLUSIONS", font_size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s9, 0.72, 2.42, 5.6, 4.2, [
        ("Pattern Visibility", "Converts disconnected daily BP logs into clear multi-week trends, moving averages & AHA clinical stages."),
        ("Zero-Hallucination AI", "Separating deterministic math from Groq LLM narration guarantees factual, safe explanations."),
        ("Privacy-First Consent", "Patient-controlled doctor access and zero-BP-access Admin roles mirror healthcare privacy standards."),
        ("Accessible Multi-Platform", "Runs locally via Flask/Streamlit and in the cloud via GitHub Pages & Vercel."),
    ], font_size=11.5, space_after=10)

    _brutalist_box(s9, 6.80, 1.78, 5.98, 5.05, fill_color=WHITE, border_pt=2.25, shadow_offset=0.06)
    _brutalist_box(s9, 6.98, 1.94, 3.0, 0.32, fill_color=TIT_RED, border_pt=1.5, shadow_offset=0.0)
    _add_text(s9, 6.98, 1.96, 3.0, 0.28, "FUTURE ENHANCEMENTS", font_size=10.5, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s9, 6.98, 2.42, 5.6, 4.2, [
        ("BLE Device Sync", "Direct Web Bluetooth integration with smart BP cuffs to automate reading capture."),
        ("Lifestyle & Med Tagging", "Medication adherence, sodium, sleep & stress tags to quantify correlation deltas."),
        ("Walk-Forward Backtesting", "Rolling holdout validation comparing Ridge Regression against exponential smoothing."),
        ("Production Cloud & DPDP", "Managed MySQL/Postgres persistence, TLS enforcement & India DPDP Act consent exports."),
    ], font_size=11.5, space_after=10)

    # =========================================================================
    # SLIDE 10: REFERENCES / BIBLIOGRAPHY
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    _add_official_header(s10, inner_strip, "References / Bibliography", "Cited clinical guidelines, research papers, technical documentation, and regulatory standards.", 10)

    refs = [
        ("[1] 2017 ACC/AHA Blood Pressure Guideline", "P. K. Whelton et al., 'Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults,' Journal of the American College of Cardiology (JACC), vol. 71, no. 19, 2018."),
        ("[2] Isolation Forest Anomaly Detection", "F. T. Liu, K. M. Ting, and Z.-H. Zhou, 'Isolation Forest,' in Proceedings of the 8th IEEE International Conference on Data Mining (ICDM), Pisa, Italy, 2008, pp. 413–422."),
        ("[3] Flask, SQLAlchemy & MySQL Stack", "Pallets Projects, Flask 3.1 Documentation (flask.palletsprojects.com); SQLAlchemy 2.x ORM Documentation; Oracle MySQL 8.0 Reference Manual."),
        ("[4] Groq Inference & Grounded AI Design", "Groq Cloud OpenAI-Compatible API Documentation (console.groq.com/docs) — openai/gpt-oss-20b structured context grounding."),
        ("[5] Chart.js, FPDF2 & Pytest Tooling", "Chart.js v4 Documentation (chartjs.org); fpdf2 Vector PDF Library (py-pdf.github.io/fpdf2); Pytest Testing Framework."),
        ("[6] Healthcare Data Protection Context", "Government of India, 'The Digital Personal Data Protection (DPDP) Act, 2023,' Ministry of Electronics & Information Technology (MeitY)."),
    ]
    for idx, (r_title, r_desc) in enumerate(refs):
        ry = 1.78 + idx * 0.85
        col = WHITE if idx % 2 == 0 else BLUE_SOFT
        _brutalist_box(s10, 0.55, ry, 12.23, 0.74, fill_color=col, border_pt=2.0, shadow_offset=0.04)
        _add_text(s10, 0.72, ry + 0.05, 11.9, 0.26, r_title, font_size=11, bold=True, color=TIT_NAVY)
        _add_text(s10, 0.72, ry + 0.32, 11.9, 0.38, r_desc, font_size=9.8, bold=False, color=SLATE)

    # =========================================================================
    # SLIDE 11: OFFICIAL THANK YOU SLIDE (White Background, Centered Italic Red)
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    _set_bg(s11, WHITE)

    _add_text(
        s11, 2.2, 2.65, 8.93, 1.55,
        "Thank you!",
        font_size=64, bold=False, italic=True, color=TIT_RED, align=PP_ALIGN.CENTER, font_name="Segoe UI",
    )

    _brutalist_box(s11, 2.2, 4.85, 8.93, 1.25, fill_color=BLUE_SOFT, border_pt=2.25, shadow_offset=0.06)
    _add_text(
        s11, 2.4, 4.98, 8.53, 1.0,
        "PRINCE KUMAR (0111AS241101)  &  PRINCE RAGUWANSHI (0111AS241102)  |  Guided By: PROF. RITU PATEL\nCSE (AIDS) • 5th Semester • TIT MAIN  |  github.com/princesingh9065608530-bot/BP-Trend",
        font_size=11.5, bold=True, color=TIT_NAVY, align=PP_ALIGN.CENTER,
    )

    prs.save(OUT_PPTX)
    return OUT_PPTX


if __name__ == "__main__":
    out = build_presentation()
    print("Generated Official-Template PPTX:", out)
