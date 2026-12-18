"""Generate the elaborated 11-slide Neo-Brutalist PPTX for TIT Main CSE(AIDS).

Run:
    python -m presentation.build_pptx
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

from presentation.render_assets import (
    export_svg_files,
    render_architecture_diagram,
    render_brutalist_logo_cards,
    render_real_trend_chart,
    render_test_metrics_chart,
)


# Neo-Brutalist Clinical Palette (Blue, White, Subtle Red, Acid Yellow, Pitch Black)
BG_CREAM = RGBColor(0xFA, 0xF8, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x0D, 0x0D, 0x0D)
BLUE = RGBColor(0x15, 0x57, 0x99)
BLUE_SOFT = RGBColor(0xE8, 0xF1, 0xFB)
RED = RGBColor(0xC6, 0x28, 0x28)
RED_SOFT = RGBColor(0xFD, 0xF2, 0xF2)
YELLOW = RGBColor(0xFF, 0xD6, 0x0A)
GREEN = RGBColor(0x16, 0x65, 0x34)
GREEN_SOFT = RGBColor(0xEE, 0xF8, 0xF2)
SLATE = RGBColor(0x33, 0x41, 0x55)

OUT_PPTX = Path(__file__).resolve().parent.parent / "BP_Trend_Analysis_Presentation.pptx"


def _set_bg(slide, color: RGBColor) -> None:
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
    border_pt: float = 2.5,
    shadow_offset: float = 0.07,
):
    """Draw a neo-brutalist rectangle with a crisp black border and hard offset shadow."""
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
    color: RGBColor = BLACK,
    align=PP_ALIGN.LEFT,
    font_name: str = "Segoe UI",
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _add_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: list[tuple[str, str]],
    font_size: int = 12,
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
        r_lead.font.color.rgb = BLACK

        r_body = p.add_run()
        r_body.text = body
        r_body.font.name = "Segoe UI"
        r_body.font.size = Pt(font_size)
        r_body.font.bold = False
        r_body.font.color.rgb = SLATE
    return tb


def _add_header(slide, section_num: str, title: str, subtitle: str, page_num: int) -> None:
    _set_bg(slide, BG_CREAM)

    # Top brutalist bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.14))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    # Section tag badge
    _brutalist_box(slide, 0.55, 0.34, 2.35, 0.36, fill_color=YELLOW, border_pt=2.0, shadow_offset=0.04)
    _add_text(slide, 0.58, 0.36, 2.30, 0.32, f"[{section_num} // CSE(AIDS)]", font_size=11, bold=True, color=BLACK, align=PP_ALIGN.CENTER, font_name="Consolas")

    # Institutional mini-stamp top right
    _brutalist_box(slide, 9.55, 0.34, 3.22, 0.36, fill_color=WHITE, border_pt=2.0, shadow_offset=0.04)
    _add_text(slide, 9.58, 0.36, 3.16, 0.32, "TIT MAIN • NBA • NIRF", font_size=10, bold=True, color=RED, align=PP_ALIGN.CENTER, font_name="Consolas")

    # Slide title & subtitle
    _add_text(slide, 0.55, 0.80, 12.2, 0.55, title, font_size=26, bold=True, color=BLACK, font_name="Arial Black")
    _add_text(slide, 0.55, 1.32, 12.2, 0.34, subtitle, font_size=12, bold=False, color=BLUE)

    # Horizontal divider line
    div = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(1.68), Inches(12.22), Inches(0.035))
    div.fill.solid()
    div.fill.fore_color.rgb = BLACK
    div.line.fill.background()

    # Footer
    _add_text(slide, 0.55, 7.12, 6.0, 0.28, "www.tit.edu.in  |  AI-Based Blood Pressure Trend Analysis", font_size=9, bold=True, color=SLATE, font_name="Consolas")
    _brutalist_box(slide, 12.15, 7.06, 0.62, 0.30, fill_color=BLACK, border_pt=1.5, shadow_offset=0.0)
    _add_text(slide, 12.15, 7.07, 0.62, 0.28, f"{page_num:02d}", font_size=10, bold=True, color=YELLOW, align=PP_ALIGN.CENTER, font_name="Consolas")


def build_presentation() -> Path:
    export_svg_files()
    logos = render_brutalist_logo_cards()
    trend_chart = render_real_trend_chart()
    test_chart = render_test_metrics_chart()
    arch_diagram = render_architecture_diagram()

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: COVER SLIDE (Neo-Brutalist Institutional + Presenters + Guide)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    _set_bg(s1, BG_CREAM)

    # Institutional Header Strip matching TIT Main / NBA / NIRF
    _brutalist_box(s1, 0.6, 0.35, 12.13, 0.85, fill_color=WHITE, border_pt=3.0, shadow_offset=0.06)
    _brutalist_box(s1, 0.78, 0.48, 2.5, 0.58, fill_color=RED, border_pt=2.0, shadow_offset=0.0)
    _add_text(s1, 0.78, 0.52, 2.5, 0.50, "T I T  MAIN", font_size=22, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Georgia")
    _add_text(s1, 3.45, 0.48, 4.9, 0.58, "TECHNOCRATS INSTITUTE OF TECHNOLOGY\nAutonomous Institute • Estd. 1999 • Bhopal", font_size=11, bold=True, color=BLACK)
    _brutalist_box(s1, 8.55, 0.48, 1.9, 0.58, fill_color=BLUE_SOFT, border_pt=2.0, shadow_offset=0.0)
    _add_text(s1, 8.55, 0.53, 1.9, 0.48, "NBA ACCREDITED", font_size=11, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
    _brutalist_box(s1, 10.60, 0.48, 1.95, 0.58, fill_color=YELLOW, border_pt=2.0, shadow_offset=0.0)
    _add_text(s1, 10.60, 0.53, 1.95, 0.48, "NIRF RANKED", font_size=11, bold=True, color=BLACK, align=PP_ALIGN.CENTER)

    # Main Brutalist Project Title Block
    _brutalist_box(s1, 0.6, 1.48, 12.13, 1.85, fill_color=BLUE, border_pt=3.5, shadow_offset=0.10)
    _brutalist_box(s1, 0.85, 1.65, 3.3, 0.34, fill_color=YELLOW, border_pt=2.0, shadow_offset=0.0)
    _add_text(s1, 0.85, 1.67, 3.3, 0.30, "ACADEMIC MINOR PROJECT • 5TH SEM", font_size=10, bold=True, color=BLACK, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_text(s1, 0.85, 2.08, 11.6, 0.68, "AI-Based Blood Pressure Trend Analysis", font_size=34, bold=True, color=WHITE, font_name="Arial Black")
    _add_text(s1, 0.85, 2.78, 11.6, 0.42, "Longitudinal BP Monitoring, AHA/ACC Staging, Anomaly Detection, Grounded Groq AI & Interactive 3D Telemetry", font_size=13, bold=False, color=YELLOW)

    # Presenter Cards (Side-by-side)
    _brutalist_box(s1, 0.6, 3.65, 5.85, 2.15, fill_color=WHITE, border_pt=3.0, shadow_offset=0.08)
    _brutalist_box(s1, 0.78, 3.80, 2.0, 0.32, fill_color=RED, border_pt=2.0, shadow_offset=0.0)
    _add_text(s1, 0.78, 3.82, 2.0, 0.28, "PRESENTED BY // 01", font_size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_text(s1, 0.78, 4.22, 5.4, 0.40, "PRINCE KUMAR", font_size=20, bold=True, color=BLACK, font_name="Arial Black")
    _add_text(s1, 0.78, 4.68, 5.4, 1.0, "Enrolment No : 0111AS241101\nSemester     : 5th Semester\nCourse/Branch: CSE (AIDS)\nCollege      : TIT MAIN", font_size=12, bold=True, color=SLATE, font_name="Consolas")

    _brutalist_box(s1, 6.88, 3.65, 5.85, 2.15, fill_color=WHITE, border_pt=3.0, shadow_offset=0.08)
    _brutalist_box(s1, 7.06, 3.80, 2.0, 0.32, fill_color=BLUE, border_pt=2.0, shadow_offset=0.0)
    _add_text(s1, 7.06, 3.82, 2.0, 0.28, "PRESENTED BY // 02", font_size=10, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_text(s1, 7.06, 4.22, 5.4, 0.40, "PRINCE RAGUWANSHI", font_size=20, bold=True, color=BLACK, font_name="Arial Black")
    _add_text(s1, 7.06, 4.68, 5.4, 1.0, "Enrolment No : 0111AS241102\nSemester     : 5th Semester\nCourse/Branch: CSE (AIDS)\nCollege      : TIT MAIN", font_size=12, bold=True, color=SLATE, font_name="Consolas")

    # Guided By Card
    _brutalist_box(s1, 0.6, 6.10, 12.13, 0.92, fill_color=YELLOW, border_pt=3.0, shadow_offset=0.07)
    _add_text(s1, 0.85, 6.23, 11.6, 0.36, "GUIDED BY: PROF. RITU PATEL", font_size=18, bold=True, color=BLACK, align=PP_ALIGN.CENTER, font_name="Arial Black")
    _add_text(s1, 0.85, 6.60, 11.6, 0.32, "Department of Computer Science & Engineering (Artificial Intelligence & Data Science) • TIT MAIN", font_size=11, bold=True, color=BLACK, align=PP_ALIGN.CENTER)

    # =========================================================================
    # SLIDE 2: TABLE OF CONTENTS
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    _add_header(s2, "00", "Table of Contents", "Structured 8-section roadmap covering clinical context, architecture, implementation & verification.", 2)

    toc_items = [
        ("01", "Introduction", "Problem statement, clinical context, safety boundary, objectives & scope", BLUE_SOFT),
        ("02", "Literature Review", "Existing manual logs, cuff apps, black-box ML & research gaps solved", WHITE),
        ("03", "System Design & Methodology", "3-tier architecture, 8-table MySQL schema, AHA rules, OLS & Z-score math", RED_SOFT),
        ("04", "Technologies Used", "Official tech stack: Python, Flask, MySQL, HTML/CSS/JS, Chart.js, Groq AI", WHITE),
        ("05", "Implementation", "Pure-Python ai_engine, RBAC APIs, Interactive 3D Canvas & GitHub Pages UI", WHITE),
        ("06", "Testing & Results", "26/26 Pytest cases, 20/20 GitHub Actions CI, TC-01..TC-15 acceptance matrix", BLUE_SOFT),
        ("07", "Conclusion & Future Scope", "Key clinical/engineering takeaways, BLE sync, lifestyle correlations", WHITE),
        ("08", "References / Bibliography", "2017 ACC/AHA Guidelines, Isolation Forest, Flask, Groq & DPDP Act 2023", YELLOW),
    ]
    for idx, (num, head, desc, col) in enumerate(toc_items):
        col_idx = idx % 2
        row_idx = idx // 2
        bx = 0.55 + col_idx * 6.22
        by = 1.92 + row_idx * 1.24
        _brutalist_box(s2, bx, by, 5.98, 1.05, fill_color=col, border_pt=2.5, shadow_offset=0.06)
        _brutalist_box(s2, bx + 0.16, by + 0.18, 0.72, 0.68, fill_color=BLACK, border_pt=1.5, shadow_offset=0.0)
        _add_text(s2, bx + 0.16, by + 0.30, 0.72, 0.44, num, font_size=18, bold=True, color=YELLOW, align=PP_ALIGN.CENTER, font_name="Consolas")
        _add_text(s2, bx + 1.02, by + 0.14, 4.8, 0.36, head, font_size=15, bold=True, color=BLACK)
        _add_text(s2, bx + 1.02, by + 0.52, 4.8, 0.45, desc, font_size=11, bold=False, color=SLATE)

    # =========================================================================
    # SLIDE 3: INTRODUCTION
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    _add_header(s3, "01", "Introduction", "Why longitudinal blood pressure trend analysis matters beyond single isolated readings.", 3)

    # Left: Problem Statement
    _brutalist_box(s3, 0.55, 1.92, 5.95, 3.65, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s3, 0.72, 2.08, 2.9, 0.34, fill_color=RED, border_pt=2.0, shadow_offset=0.0)
    _add_text(s3, 0.72, 2.10, 2.9, 0.30, "PROBLEM STATEMENT", font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s3, 0.72, 2.55, 5.6, 2.9, [
        ("Isolated Snapshots Mislead", "Single BP readings fluctuate due to stress, posture, or white-coat effects, hiding slow upward trends."),
        ("Fragmented Paper Logs", "Patients track BP in notebooks or spreadsheets without moving averages or clinical staging."),
        ("No Spike Attribution", "Existing basic trackers fail to distinguish natural circadian shifts from acute hypertensive spikes."),
        ("Doctor Sharing Friction", "Preparing clear historical summaries with privacy control before a consultation requires manual work."),
    ], font_size=12, space_after=8)

    # Right: Objectives & Solution
    _brutalist_box(s3, 6.80, 1.92, 5.98, 3.65, fill_color=BLUE_SOFT, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s3, 6.98, 2.08, 3.2, 0.34, fill_color=BLUE, border_pt=2.0, shadow_offset=0.0)
    _add_text(s3, 6.98, 2.10, 3.2, 0.30, "OBJECTIVES & SOLUTION", font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s3, 6.98, 2.55, 5.6, 2.9, [
        ("Frictionless Input", "Upload CSV files, test 4 built-in clinical demo scenarios, or log manual readings with validation."),
        ("Deterministic Engine", "Apply 2017 AHA/ACC staging, rolling moving averages, OLS slope trends & Z-score anomaly flags."),
        ("Grounded AI Assistant", "Provide plain-English summaries & interactive Q&A via Groq LLM strictly bounded to verified metrics."),
        ("Consent & PDF Export", "Multi-role RBAC (Patient, Doctor, Admin) with instant consent revocation and vector-chart PDF reports."),
    ], font_size=12, space_after=8)

    # Bottom Safety Boundary Banner
    _brutalist_box(s3, 0.55, 5.82, 12.23, 1.02, fill_color=YELLOW, border_pt=2.5, shadow_offset=0.06)
    _add_text(s3, 0.78, 5.93, 11.8, 0.32, "PROJECT SCOPE & CLINICAL SAFETY BOUNDARY", font_size=12, bold=True, color=BLACK, font_name="Consolas")
    _add_text(s3, 0.78, 6.26, 11.8, 0.48, "Educational monitoring and trend-analysis platform — NOT a medical diagnostic device. Automatically escalates readings >180/120 mmHg with urgent medical-attention guidance and never prescribes treatment.", font_size=11, bold=True, color=BLACK)

    # =========================================================================
    # SLIDE 4: LITERATURE REVIEW
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    _add_header(s4, "02", "Literature Review & Gap Analysis", "Comparing existing BP tracking workflows and academic approaches against our proposed architecture.", 4)

    headers = ["Approach / Existing System", "Capabilities", "Key Limitations & Research Gaps", "Our Solution Advantage"]
    rows = [
        ("Paper Diaries & Spreadsheets", "Manual date/BP logging at home", "No AHA categorization, no moving averages, hard to share with doctors", "Automated stats, moving averages & 1-click PDF reports"),
        ("Device Companion Apps (e.g., Omron)", "Bluetooth cuff sync & basic history", "Vendor lock-in, weak trend slope explanation, no interactive AI Q&A", "CSV import + sample scenarios + grounded Groq AI chat"),
        ("Black-Box Deep Learning (LSTM/CNN)", "High accuracy on large ICU datasets", "Requires thousands of points; unexplainable for patient & clinical viva", "Transparent OLS slope + Z-score rules stable on small logs"),
        ("Generic LLM Health Chatbots", "Natural language answers", "Risk of hallucinated numbers or unsafe medical diagnoses", "Strict deterministic JSON contract grounds every AI answer"),
    ]

    col_w = [2.6, 2.5, 3.65, 3.48]
    col_x = [0.55]
    for w in col_w[:-1]:
        col_x.append(col_x[-1] + w)

    # Table header
    for cx, cw, htxt in zip(col_x, col_w, headers):
        _brutalist_box(s4, cx, 1.92, cw, 0.52, fill_color=BLACK, border_pt=2.0, shadow_offset=0.0)
        _add_text(s4, cx + 0.08, 2.02, cw - 0.16, 0.36, htxt, font_size=11, bold=True, color=YELLOW, align=PP_ALIGN.CENTER)

    for r_idx, row in enumerate(rows):
        ry = 2.48 + r_idx * 0.88
        bg = WHITE if r_idx % 2 == 0 else BLUE_SOFT
        for c_idx, (cx, cw, val) in enumerate(zip(col_x, col_w, row)):
            cell_bg = GREEN_SOFT if c_idx == 3 else bg
            _brutalist_box(s4, cx, ry, cw, 0.86, fill_color=cell_bg, border_pt=2.0, shadow_offset=0.0)
            _add_text(s4, cx + 0.08, ry + 0.12, cw - 0.16, 0.68, val, font_size=10, bold=(c_idx == 0), color=BLACK if c_idx == 0 else SLATE)

    # Bottom Gap Summary Strip
    _brutalist_box(s4, 0.55, 6.18, 12.23, 0.68, fill_color=RED_SOFT, border_pt=2.5, shadow_offset=0.05)
    _add_text(s4, 0.75, 6.32, 11.8, 0.42, "KEY RESEARCH GAP SOLVED: Bridging small-data statistical explainability, deterministic AHA safety bounds, patient-controlled doctor consent, and zero-hallucination AI summaries in one platform.", font_size=11, bold=True, color=RED)

    # =========================================================================
    # SLIDE 5: SYSTEM DESIGN & METHODOLOGY
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    _add_header(s5, "03", "System Design & Methodology", "Modular 3-tier architecture, relational schema, and deterministic mathematical pipeline.", 5)

    # Left: Architecture diagram image
    _brutalist_box(s5, 0.55, 1.92, 6.65, 4.92, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    s5.shapes.add_picture(str(arch_diagram), Inches(0.68), Inches(2.04), width=Inches(6.38))
    _add_text(s5, 0.70, 5.85, 6.35, 0.85, "8-Table Relational Model: users, patient_profiles, doctor_profiles, bp_readings (with created_at/updated_at/deleted_at), doctor_access (grant/revoke history), doctor_notes, reports, audit_logs.", font_size=10, bold=True, color=SLATE)

    # Right: Mathematical & Algorithmic Methodology Cards
    methods = [
        ("1. 2017 AHA/ACC CLASSIFICATION", BLUE_SOFT,
         "Top-down deterministic rules: Crisis (>180 or >120) -> Stage 2 (>=140 or >=90) -> Stage 1 (130-139 or 80-89) -> Elevated (120-129 & <80) -> Normal (<120 & <80)."),
        ("2. OLS TREND & MOVING AVERAGE", WHITE,
         "Rolling N-reading MA smooths noise. OLS slope = Sum((x-mx)(y-my))/Sum((x-mx)^2) * 7 (mmHg/wk). Neutral tolerance +/-0.8/wk separates Stable from Rising/Falling; flags Insufficient data if <5 pts."),
        ("3. ANOMALY & SPIKE DETECTION", RED_SOFT,
         "Personal Z-score |z| >= 2.2 on SBP, DBP, or Pulse + multivariate Z-distance >= 3.2 (and Isolation Forest in Streamlit) + immediate >180/120 clinical safety escalation."),
        ("4. GROUNDED AI EXPLANATION", YELLOW,
         "Analysis engine outputs strict Appendix-B JSON contract. Groq LLM (openai/gpt-oss-20b) narrates only verified metrics; falls back to template engine if offline."),
    ]
    for idx, (m_title, m_col, m_body) in enumerate(methods):
        my = 1.92 + idx * 1.25
        _brutalist_box(s5, 7.45, my, 5.33, 1.12, fill_color=m_col, border_pt=2.5, shadow_offset=0.06)
        _add_text(s5, 7.62, my + 0.08, 5.0, 0.28, m_title, font_size=11, bold=True, color=BLACK, font_name="Consolas")
        _add_text(s5, 7.62, my + 0.36, 5.0, 0.70, m_body, font_size=10, bold=False, color=BLACK if m_col == YELLOW else SLATE)

    # =========================================================================
    # SLIDE 6: TECHNOLOGIES USED (OFFICIAL LOGOS)
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    _add_header(s6, "04", "Technologies Used (Official Stack)", "Production-clean stack spanning frontend 3D visualization, Flask RBAC backend, AI engine & CI/CD hosting.", 6)

    # 12 official rendered logo cards in 4 columns x 3 rows
    logo_order = [
        "python", "flask", "sqlalchemy", "mysql",
        "html5", "css3", "javascript", "chartjs",
        "groq", "scikitlearn", "pytest", "github",
    ]
    for idx, key in enumerate(logo_order):
        c_i = idx % 4
        r_i = idx // 4
        lx = 0.60 + c_i * 3.10
        ly = 1.95 + r_i * 1.22
        s6.shapes.add_picture(str(logos[key]), Inches(lx), Inches(ly), width=Inches(2.85))

    # Bottom bonus strip showing Streamlit + Vercel + FPDF2
    _brutalist_box(s6, 0.60, 5.72, 12.15, 1.15, fill_color=BLUE_SOFT, border_pt=2.5, shadow_offset=0.06)
    s6.shapes.add_picture(str(logos["streamlit"]), Inches(0.80), Inches(5.86), width=Inches(2.65))
    s6.shapes.add_picture(str(logos["vercel"]), Inches(3.65), Inches(5.86), width=Inches(2.65))
    _add_text(s6, 6.55, 5.88, 6.0, 0.88, "ADDITIONAL CORE LIBRARIES:\n• FPDF2: Vector-chart PDF report export    • Bcrypt: Salted password hashing\n• Custom HTML5 3D Canvas Engine: Zero-dependency 360-deg BP Space Explorer", font_size=11, bold=True, color=BLACK)

    # =========================================================================
    # SLIDE 7: IMPLEMENTATION
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    _add_header(s7, "05", "System Implementation & Live Output", "Clean modular implementation across backend services, pure-Python AI, 3D frontend & real analytics plots.", 7)

    # Left: Module Breakdown
    _brutalist_box(s7, 0.55, 1.92, 5.75, 4.92, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s7, 0.72, 2.08, 2.8, 0.34, fill_color=BLUE, border_pt=2.0, shadow_offset=0.0)
    _add_text(s7, 0.72, 2.10, 2.8, 0.30, "IMPLEMENTED MODULES", font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s7, 0.72, 2.54, 5.4, 4.2, [
        ("ai_engine/", "Pure-Python preprocessing, AHA staging, OLS trend slopes, Z-score anomalies & template summaries."),
        ("backend/routes/", "REST APIs for Auth/CSRF, BP CRUD + CSV import, Analysis + Groq AI chat, Doctor consent, Admin & PDF."),
        ("frontend/ & gh_pages/", "Minimalist blue/white/red UI, graphic SVGs, Chart.js, Interactive 3D Pulse & 3D BP Explorer."),
        ("database/", "MySQL 8.x DDL (schema.sql) + idempotent demo seeder (seed_demo.py) for 4 roles & 90 readings."),
        ("Security Controls", "Bcrypt hashing, HttpOnly SameSite cookies, X-CSRFToken, login rate-limiter & soft deletes."),
    ], font_size=11, space_after=8)

    # Right: Real generated trend chart
    _brutalist_box(s7, 6.55, 1.92, 6.23, 3.85, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    s7.shapes.add_picture(str(trend_chart), Inches(6.68), Inches(2.02), width=Inches(5.96))

    _brutalist_box(s7, 6.55, 5.95, 6.23, 0.89, fill_color=YELLOW, border_pt=2.5, shadow_offset=0.06)
    _add_text(s7, 6.72, 6.06, 5.9, 0.68, "LIVE DEPLOYMENT MODES:\n1) GitHub Pages Interactive Static Edition (gh_pages/)   2) Flask + MySQL/SQLite + Vercel (api/index.py)   3) Streamlit Workbench (app.py)", font_size=10, bold=True, color=BLACK)

    # =========================================================================
    # SLIDE 8: TESTING & RESULTS
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    _add_header(s8, "06", "Testing, Verification & Results", "Automated verification across unit, integration, RBAC consent, PDF generation & security boundaries.", 8)

    # Top KPI strip
    kpis = [
        ("26 / 26", "LOCAL PYTEST PASSED", BLUE, WHITE),
        ("20 / 20", "GITHUB ACTIONS CI PASSED", GREEN, WHITE),
        ("15 / 15", "PRD ACCEPTANCE (TC01-15)", RED, WHITE),
        ("0 LEAKS", "SECRET SCAN VERIFIED", YELLOW, BLACK),
    ]
    for idx, (val, lbl, bgc, fgc) in enumerate(kpis):
        kx = 0.55 + idx * 3.12
        _brutalist_box(s8, kx, 1.88, 2.88, 0.96, fill_color=bgc, border_pt=2.5, shadow_offset=0.05)
        _add_text(s8, kx + 0.1, 1.94, 2.68, 0.44, val, font_size=22, bold=True, color=fgc, align=PP_ALIGN.CENTER, font_name="Arial Black")
        _add_text(s8, kx + 0.1, 2.42, 2.68, 0.30, lbl, font_size=10, bold=True, color=fgc, align=PP_ALIGN.CENTER, font_name="Consolas")

    # Left: Test cases table
    _brutalist_box(s8, 0.55, 3.05, 6.25, 3.80, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    _add_text(s8, 0.72, 3.15, 5.9, 0.32, "KEY VERIFIED ACCEPTANCE & ERROR CASES", font_size=12, bold=True, color=BLUE, font_name="Consolas")
    _add_bullets(s8, 0.72, 3.52, 5.9, 3.2, [
        ("TC-01 / TC-02 (Auth)", "Patient/Doctor signup, admin self-signup blocked (403), CSRF & rate-limit (429) verified."),
        ("TC-03 – TC-06 (CRUD)", "Rejects SBP <= DBP, missing cols, empty CSV; blocks cross-user edits (403); 2-min dup guard."),
        ("TC-07 – TC-10 (AI/Trend)", "Exact mean/min/max match; <5 pts returns Insufficient data; crisis >180/120 triggers alert."),
        ("TC-11 – TC-13 (Consent)", "Unverified doctors & unshared patients blocked (403); revocation blocks immediately."),
        ("TC-14 / TC-15 (PDF/Admin)", "Date-filtered PDF >3.5KB with vector chart verified; Admin strictly blocked from BP rows."),
    ], font_size=10, space_after=6)

    # Right: Test metrics chart
    _brutalist_box(s8, 7.05, 3.05, 5.73, 3.80, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    s8.shapes.add_picture(str(test_chart), Inches(7.16), Inches(3.18), width=Inches(5.50))

    # =========================================================================
    # SLIDE 9: CONCLUSION & FUTURE SCOPE
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    _add_header(s9, "07", "Conclusion & Future Enhancement Scope", "Summary of project outcomes and practical roadmap for clinical-grade expansion.", 9)

    _brutalist_box(s9, 0.55, 1.92, 5.95, 4.90, fill_color=BLUE_SOFT, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s9, 0.72, 2.08, 2.5, 0.34, fill_color=BLUE, border_pt=2.0, shadow_offset=0.0)
    _add_text(s9, 0.72, 2.10, 2.5, 0.30, "KEY CONCLUSIONS", font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s9, 0.72, 2.55, 5.6, 4.1, [
        ("Actionable Pattern Visibility", "Successfully shifts focus from isolated BP numbers to multi-week trends, moving averages & circadian shifts."),
        ("Transparent & Safe AI", "Separating deterministic calculations from Groq LLM narration eliminates AI numeric hallucinations."),
        ("Privacy-First Consent", "Patient-controlled doctor access and zero-BP-access Admin roles model real healthcare compliance."),
        ("Multi-Surface Delivery", "Runs seamlessly as a Flask + MySQL app, Vercel serverless app, Streamlit app, and GitHub Pages site."),
    ], font_size=12, space_after=10)

    _brutalist_box(s9, 6.80, 1.92, 5.98, 4.90, fill_color=WHITE, border_pt=2.5, shadow_offset=0.07)
    _brutalist_box(s9, 6.98, 2.08, 3.0, 0.34, fill_color=RED, border_pt=2.0, shadow_offset=0.0)
    _add_text(s9, 6.98, 2.10, 3.0, 0.30, "FUTURE ENHANCEMENTS", font_size=11, bold=True, color=WHITE, align=PP_ALIGN.CENTER, font_name="Consolas")
    _add_bullets(s9, 6.98, 2.55, 5.6, 4.1, [
        ("BLE Cuff Integration", "Direct Web Bluetooth / mobile health sync from Omron & smart BP monitors to eliminate manual typing."),
        ("Lifestyle & Med Tagging", "Track medication adherence, sodium intake, sleep & stress tags to quantify correlation deltas."),
        ("Walk-Forward Backtesting", "Evaluate 7-day Ridge / exponential-smoothing forecasts against rolling holdout windows."),
        ("Production Cloud DB & DPDP", "Managed MySQL/Neon Postgres persistence, TLS enforcement & India DPDP Act consent export."),
    ], font_size=12, space_after=10)

    # =========================================================================
    # SLIDE 10: REFERENCES / BIBLIOGRAPHY
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    _add_header(s10, "08", "References & Bibliography", "Clinical guidelines, machine learning literature, framework documentation & regulatory standards.", 10)

    refs = [
        ("[1] 2017 ACC/AHA Blood Pressure Guideline", "P. K. Whelton et al., 'Guideline for the Prevention, Detection, Evaluation, and Management of High Blood Pressure in Adults,' Journal of the American College of Cardiology (JACC), vol. 71, no. 19, 2018."),
        ("[2] Isolation Forest Anomaly Detection", "F. T. Liu, K. M. Ting, and Z.-H. Zhou, 'Isolation Forest,' in Proceedings of the 8th IEEE International Conference on Data Mining (ICDM), Pisa, Italy, 2008, pp. 413–422."),
        ("[3] Flask, SQLAlchemy & MySQL Stack", "Pallets Projects, Flask 3.1 Documentation (flask.palletsprojects.com); SQLAlchemy 2.x ORM Documentation; Oracle MySQL 8.0 Reference Manual."),
        ("[4] Groq Inference & Grounded AI Design", "Groq Cloud OpenAI-Compatible API Documentation (console.groq.com/docs) — openai/gpt-oss-20b structured context grounding."),
        ("[5] Chart.js, FPDF2 & Pytest Tooling", "Chart.js v4 Documentation (chartjs.org); PyFPDF / fpdf2 Vector PDF Library (py-pdf.github.io/fpdf2); Pytest Testing Framework."),
        ("[6] Healthcare Data Protection Context", "Government of India, 'The Digital Personal Data Protection (DPDP) Act, 2023,' Ministry of Electronics & Information Technology (MeitY)."),
    ]
    for idx, (r_title, r_desc) in enumerate(refs):
        ry = 1.90 + idx * 0.82
        col = WHITE if idx % 2 == 0 else BLUE_SOFT
        _brutalist_box(s10, 0.55, ry, 12.23, 0.72, fill_color=col, border_pt=2.0, shadow_offset=0.04)
        _add_text(s10, 0.72, ry + 0.05, 11.9, 0.26, r_title, font_size=11, bold=True, color=BLUE if idx % 2 == 0 else BLACK)
        _add_text(s10, 0.72, ry + 0.32, 11.9, 0.36, r_desc, font_size=10, bold=False, color=SLATE)

    # =========================================================================
    # SLIDE 11: THANK YOU & Q/A
    # =========================================================================
    s11 = prs.slides.add_slide(blank)
    _set_bg(s11, BLACK)

    # Accent strips
    top_strip = s11.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.20))
    top_strip.fill.solid()
    top_strip.fill.fore_color.rgb = RED
    top_strip.line.fill.background()

    _brutalist_box(s11, 1.1, 1.15, 11.13, 2.35, fill_color=YELLOW, border_pt=3.5, shadow_offset=0.0)
    _add_text(s11, 1.3, 1.35, 10.7, 0.95, "THANK YOU!", font_size=52, bold=True, color=BLACK, align=PP_ALIGN.CENTER, font_name="Arial Black")
    _add_text(s11, 1.3, 2.45, 10.7, 0.55, "QUESTIONS, VIVA DISCUSSION & LIVE SYSTEM DEMONSTRATION", font_size=16, bold=True, color=BLUE, align=PP_ALIGN.CENTER, font_name="Consolas")

    # Team & Guide summary cards
    _brutalist_box(s11, 1.1, 3.85, 5.35, 1.75, fill_color=WHITE, border_pt=3.0, shadow_offset=0.0)
    _add_text(s11, 1.3, 4.02, 4.95, 0.35, "TEAM // CSE (AIDS) • 5TH SEM • TIT MAIN", font_size=11, bold=True, color=RED, font_name="Consolas")
    _add_text(s11, 1.3, 4.42, 4.95, 1.05, "PRINCE KUMAR  —  0111AS241101\nPRINCE RAGUWANSHI  —  0111AS241102\nGuided By: PROF. RITU PATEL", font_size=14, bold=True, color=BLACK)

    _brutalist_box(s11, 6.88, 3.85, 5.35, 1.75, fill_color=BLUE, border_pt=3.0, shadow_offset=0.0)
    _add_text(s11, 7.08, 4.02, 4.95, 0.35, "PROJECT REPOSITORY & LIVE LINKS", font_size=11, bold=True, color=YELLOW, font_name="Consolas")
    _add_text(s11, 7.08, 4.42, 4.95, 1.05, "GitHub: github.com/princesingh9065608530-bot/BP-Trend\nPages : princesingh9065608530-bot.github.io/BP-Trend/\nStatus: 26/26 Local Tests • 20/20 GitHub Actions CI", font_size=12, bold=True, color=WHITE)

    _add_text(s11, 1.1, 6.25, 11.13, 0.50, "AI-Based Blood Pressure Trend Analysis  |  Technocrats Institute of Technology (Main), Bhopal", font_size=12, bold=True, color=WHITE, align=PP_ALIGN.CENTER)

    prs.save(OUT_PPTX)
    return OUT_PPTX


if __name__ == "__main__":
    out = build_presentation()
    print("Generated PPTX:", out)
