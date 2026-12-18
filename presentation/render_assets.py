"""Render high-DPI PNG assets (official geometric tech logos, architecture diagram, live charts) for PPTX."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import matplotlib.dates as mdates
from matplotlib.figure import Figure

from presentation.logos_svg import TECH_LOGOS_SVG
from src.analysis import add_moving_averages, enrich_bp_features
from src.data_handler import load_bp_csv
from src.models import classify_dataframe, detect_anomalies


OUT_DIR = Path(__file__).resolve().parent / "assets"
LOGO_DIR = OUT_DIR / "logos"
PNG_DIR = OUT_DIR / "png"


def export_svg_files() -> None:
    LOGO_DIR.mkdir(parents=True, exist_ok=True)
    for key, info in TECH_LOGOS_SVG.items():
        (LOGO_DIR / f"{key}.svg").write_text(info["svg"], encoding="utf-8")


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/seguisb.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _draw_tech_emblem(draw: ImageDraw.ImageDraw, key: str, x: int, y: int, s: int) -> None:
    """Draw a crisp recognizable geometric icon inside [x, y, x+s, y+s]."""
    f_sm = _load_font(22, bold=True)
    f_xs = _load_font(16, bold=True)

    if key == "python":
        draw.rounded_rectangle([x + 6, y + 6, x + s - 20, y + s - 24], radius=10, fill="#3776AB", outline="#0D0D0D", width=3)
        draw.rounded_rectangle([x + 20, y + 24, x + s - 6, y + s - 6], radius=10, fill="#FFD43B", outline="#0D0D0D", width=3)
        draw.ellipse([x + 15, y + 14, x + 23, y + 22], fill="#FFFFFF")
        draw.ellipse([x + s - 24, y + s - 22, x + s - 16, y + s - 14], fill="#0D0D0D")
    elif key == "flask":
        draw.rounded_rectangle([x + 4, y + 4, x + s - 4, y + s - 4], radius=10, fill="#111111")
        draw.polygon([(x + 30, y + 16), (x + 48, y + 16), (x + 44, y + 32), (x + 60, y + 58), (x + 18, y + 58), (x + 34, y + 32)], fill="#FFFFFF")
        draw.ellipse([x + 34, y + 46, x + 44, y + 54], fill="#E53935")
    elif key in ("html5", "css3"):
        fill_c = "#E34F26" if key == "html5" else "#1572B6"
        lbl = "5" if key == "html5" else "3"
        draw.polygon([(x + 10, y + 8), (x + s - 10, y + 8), (x + s - 16, y + s - 14), (x + s // 2, y + s - 4), (x + 16, y + s - 14)], fill=fill_c, outline="#0D0D0D", width=3)
        draw.text((x + 31, y + 20), lbl, fill="#FFFFFF", font=_load_font(32, bold=True))
    elif key == "javascript":
        draw.rectangle([x + 6, y + 6, x + s - 6, y + s - 6], fill="#F7DF1E", outline="#0D0D0D", width=3)
        draw.text((x + 28, y + 34), "JS", fill="#0D0D0D", font=_load_font(28, bold=True))
    elif key == "chartjs":
        draw.polygon([(x + s // 2, y + 6), (x + s - 8, y + 22), (x + s - 8, y + s - 22), (x + s // 2, y + s - 6), (x + 8, y + s - 22), (x + 8, y + 22)], fill="#FFFFFF", outline="#0D0D0D", width=3)
        draw.polygon([(x + 14, y + 50), (x + 28, y + 28), (x + 44, y + 38), (x + 62, y + 20), (x + 62, y + 52), (x + 39, y + 64)], fill="#FF6384")
        draw.polygon([(x + 14, y + 52), (x + 32, y + 40), (x + 48, y + 26), (x + 62, y + 36), (x + 62, y + 52), (x + 39, y + 64)], fill="#36A2EB")
    elif key == "mysql":
        draw.rounded_rectangle([x + 4, y + 8, x + s - 4, y + s - 8], radius=10, fill="#00758F", outline="#0D0D0D", width=3)
        draw.arc([x + 12, y + 14, x + s - 12, y + s - 18], start=190, end=350, fill="#F29111", width=5)
        draw.text((x + 16, y + 40), "SQL", fill="#FFFFFF", font=f_xs)
    elif key == "sqlalchemy":
        draw.rounded_rectangle([x + 4, y + 8, x + s - 4, y + s - 8], radius=8, fill="#1F2937", outline="#0D0D0D", width=3)
        draw.ellipse([x + 14, y + 14, x + s - 14, y + 32], fill="#D71F00")
        draw.rectangle([x + 14, y + 34, x + s - 14, y + s - 16], fill="#FFFFFF")
        draw.text((x + 18, y + 37), "ORM", fill="#0D0D0D", font=f_xs)
    elif key == "groq":
        draw.rounded_rectangle([x + 6, y + 6, x + s - 6, y + s - 6], radius=14, fill="#F55036", outline="#0D0D0D", width=3)
        draw.ellipse([x + 18, y + 18, x + s - 18, y + s - 18], outline="#FFFFFF", width=6)
        draw.rectangle([x + s // 2, y + s // 2 - 2, x + s - 16, y + s // 2 + 6], fill="#FFFFFF")
    elif key == "scikitlearn":
        draw.ellipse([x + 8, y + 20, x + 48, y + 60], fill="#3499CD", outline="#0D0D0D", width=2)
        draw.ellipse([x + 30, y + 14, x + 70, y + 54], fill="#F7931E", outline="#0D0D0D", width=2)
        draw.text((x + 22, y + 28), "ML", fill="#0D0D0D", font=f_sm)
    elif key == "pytest":
        draw.rectangle([x + 8, y + 8, x + s - 8, y + 16], fill="#0D0D0D")
        for idx, (bh, bc) in enumerate([(52, "#0A9EDC"), (40, "#46B949"), (28, "#F7DF1E"), (18, "#E53935")]):
            bx = x + 12 + idx * 14
            draw.rectangle([bx, y + 18, bx + 10, y + 18 + bh], fill=bc, outline="#0D0D0D", width=2)
    elif key == "github":
        draw.ellipse([x + 6, y + 6, x + s - 6, y + s - 6], fill="#181717")
        draw.ellipse([x + 20, y + 24, x + s - 20, y + s - 14], fill="#FFFFFF")
        draw.polygon([(x + 22, y + 28), (x + 26, y + 14), (x + 34, y + 24)], fill="#FFFFFF")
        draw.polygon([(x + s - 22, y + 28), (x + s - 26, y + 14), (x + s - 34, y + 24)], fill="#FFFFFF")
    elif key == "streamlit":
        draw.polygon([(x + s // 2, y + 12), (x + s - 8, y + 32), (x + s - 16, y + s - 12), (x + 16, y + s - 12), (x + 8, y + 32)], fill="#FF4B4B", outline="#0D0D0D", width=3)
    elif key == "vercel":
        draw.rounded_rectangle([x + 6, y + 6, x + s - 6, y + s - 6], radius=10, fill="#FFFFFF", outline="#0D0D0D", width=3)
        draw.polygon([(x + s // 2, y + 16), (x + s - 14, y + s - 16), (x + 14, y + s - 16)], fill="#0D0D0D")


def render_brutalist_logo_cards() -> dict[str, Path]:
    """Render crisp 380x120 high-DPI neo-brutalist logo badges with geometric icons."""
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    title_font = _load_font(25, bold=True)

    for key, info in TECH_LOGOS_SVG.items():
        w, h = 380, 120
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        draw.rectangle([10, 10, w - 2, h - 2], fill="#0D0D0D")
        draw.rectangle([2, 2, w - 10, h - 10], fill="#FFFFFF", outline="#0D0D0D", width=5)

        _draw_tech_emblem(draw, key, 14, 16, 78)
        draw.text((108, 42), info["label"], fill="#0D0D0D", font=title_font)

        out_path = PNG_DIR / f"logo_{key}.png"
        img.save(out_path, format="PNG")
        paths[key] = out_path

    return paths


def render_real_trend_chart() -> Path:
    """Render our real sample_bp_data.csv trend & anomaly chart in neo-brutalist style."""
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = Path(__file__).resolve().parent.parent / "data" / "sample_bp_data.csv"
    df = load_bp_csv(csv_path.read_bytes()).dataframe
    df = detect_anomalies(classify_dataframe(add_moving_averages(enrich_bp_features(df), window=7)))

    fig = Figure(figsize=(6.8, 4.0), dpi=220, facecolor="#FFFFFF")
    ax = fig.add_subplot(111, facecolor="#FAF8F2")

    ax.axhline(120, color="#166534", linestyle="--", linewidth=1.1, alpha=0.7)
    ax.axhline(130, color="#D97706", linestyle="--", linewidth=1.1, alpha=0.7)
    ax.axhline(140, color="#C62828", linestyle="--", linewidth=1.1, alpha=0.8)

    ax.plot(df["timestamp"], df["systolic"], color="#C62828", alpha=0.30, linewidth=1.0)
    ax.plot(df["timestamp"], df["sys_ma"], color="#C62828", linewidth=2.6, label="Systolic 7-pt MA")
    ax.plot(df["timestamp"], df["diastolic"], color="#155799", alpha=0.30, linewidth=1.0)
    ax.plot(df["timestamp"], df["dia_ma"], color="#155799", linewidth=2.6, label="Diastolic 7-pt MA")

    anom = df[df["is_anomaly"]]
    ax.scatter(
        anom["timestamp"],
        anom["systolic"],
        color="#FFD60A",
        edgecolor="#0D0D0D",
        linewidth=1.4,
        marker="D",
        s=45,
        zorder=5,
        label="Anomaly (Flagged)",
    )

    ax.set_title("REAL OUTPUT: 90-DAY TREND, 7-PT MA & ANOMALIES", fontsize=11, fontweight="bold", color="#0D0D0D", pad=10)
    ax.set_ylabel("mmHg", fontsize=9.5, fontweight="bold")
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=7))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.tick_params(labelsize=8.5)
    for spine in ax.spines.values():
        spine.set_linewidth(2.0)
        spine.set_color("#0D0D0D")
    ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor="#FFFFFF", edgecolor="#0D0D0D")
    fig.tight_layout()

    out_path = PNG_DIR / "real_trend_chart.png"
    fig.savefig(out_path, format="png", dpi=220)
    return out_path


def render_test_metrics_chart() -> Path:
    """Render verified test & CI summary chart in neo-brutalist style."""
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    fig = Figure(figsize=(6.2, 3.6), dpi=220, facecolor="#FFFFFF")
    ax = fig.add_subplot(111, facecolor="#FAF8F2")

    labels = [
        "Auth & RBAC\n(Phase 1)",
        "BP CRUD\n(Phase 2)",
        "AI & Trends\n(Phase 3)",
        "Consent & Admin\n(Phase 5)",
        "PDF & CSV\n(Phase 6/8)",
        "Full Suite\n(All Phases)",
    ]
    values = [100, 100, 100, 100, 100, 100]
    colors = ["#155799", "#0284C7", "#C62828", "#166534", "#FFD60A", "#0D0D0D"]

    bars = ax.bar(labels, values, color=colors, edgecolor="#0D0D0D", linewidth=2.0, width=0.58)
    for bar, txt in zip(bars, ["4/4", "3/3", "3/3", "1/1 E2E", "4/4", "26/26"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 3,
            f"PASS ({txt})",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color="#0D0D0D",
        )

    ax.set_ylim(0, 122)
    ax.set_ylabel("Pass Rate (%)", fontsize=9, fontweight="bold")
    ax.set_title("VERIFIED AUTOMATED TEST COVERAGE (26/26 LOCAL | 20/20 CI)", fontsize=10, fontweight="bold", pad=10)
    ax.tick_params(axis="x", labelsize=7.5)
    ax.tick_params(axis="y", labelsize=8)
    for spine in ax.spines.values():
        spine.set_linewidth(2.0)
        spine.set_color("#0D0D0D")
    fig.tight_layout()

    out_path = PNG_DIR / "test_results_chart.png"
    fig.savefig(out_path, format="png", dpi=220)
    return out_path


def render_architecture_diagram() -> Path:
    """Render a crisp 3-tier + AI Engine architecture diagram in neo-brutalist style."""
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 1100, 620
    img = Image.new("RGBA", (w, h), "#FAF8F2")
    draw = ImageDraw.Draw(img)

    f_head = _load_font(22, bold=True)
    f_sub = _load_font(17, bold=False)

    def box(x1, y1, x2, y2, fill, title, subtitle, title_color="#0D0D0D", sub_color="#334155"):
        draw.rectangle([x1 + 7, y1 + 7, x2 + 7, y2 + 7], fill="#0D0D0D")
        draw.rectangle([x1, y1, x2, y2], fill=fill, outline="#0D0D0D", width=4)
        draw.text((x1 + 18, y1 + 14), title, fill=title_color, font=f_head)
        draw.text((x1 + 18, y1 + 48), subtitle, fill=sub_color, font=f_sub)

    box(30, 25, 1060, 125, "#FFFFFF", "1. PRESENTATION LAYER (HTML5 / CSS3 / Vanilla JS / Chart.js / 3D Canvas)",
        "Patient Dashboard  |  Doctor Portal  |  Admin Queue  |  GitHub Pages Static Edition")
    draw.line([545, 132, 545, 175], fill="#0D0D0D", width=5)
    draw.polygon([(535, 165), (555, 165), (545, 180)], fill="#0D0D0D")

    box(30, 180, 1060, 290, "#E8F1FB", "2. APPLICATION & SECURITY LAYER (Python Flask REST API)",
        "Bcrypt Auth  |  HttpOnly Cookies + X-CSRFToken  |  Role & Consent RBAC  |  Rate Limiter", title_color="#155799")
    draw.line([280, 297, 280, 345], fill="#0D0D0D", width=5)
    draw.polygon([(270, 335), (290, 335), (280, 350)], fill="#0D0D0D")
    draw.line([810, 297, 810, 345], fill="#0D0D0D", width=5)
    draw.polygon([(800, 335), (820, 335), (810, 350)], fill="#0D0D0D")

    box(30, 350, 520, 470, "#FDF2F2", "3A. PURE-PYTHON AI ENGINE",
        "2017 AHA Staging | OLS Slope | Z-Score Anomalies", title_color="#C62828")
    box(560, 350, 1060, 470, "#FFF8E1", "3B. GROUNDED AI & PDF EXPORTER",
        "Groq LLM (openai/gpt-oss-20b) + FPDF2 Vector Reports")

    draw.line([545, 477, 545, 515], fill="#0D0D0D", width=5)
    draw.polygon([(535, 505), (555, 505), (545, 520)], fill="#0D0D0D")

    box(30, 520, 1060, 600, "#0D0D0D", "4. DATA & AUDIT LAYER (MySQL 8.x / SQLAlchemy / SQLite)",
        "users | bp_readings | doctor_access | doctor_notes | reports | audit_logs", title_color="#FFD60A", sub_color="#FFFFFF")

    out_path = PNG_DIR / "architecture_diagram.png"
    img.save(out_path, format="PNG")
    return out_path


def render_tit_headers() -> tuple[Path, Path]:
    """Render official TIT Slide 1 header and Slides 2-10 top-right strip matching the college template."""
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    f_serif_lg = _load_font(86, bold=True)
    f_nba = _load_font(44, bold=True)
    f_nirf = _load_font(42, bold=True)
    f_sm = _load_font(16, bold=True)
    f_xs = _load_font(13, bold=True)
    f_unb = _load_font(26, bold=True)

    # 1. Cover Header (Gear | T I T | NBA | NIRF)
    w1, h1 = 1280, 155
    img1 = Image.new("RGBA", (w1, h1), "#FFFFFF")
    d1 = ImageDraw.Draw(img1)
    # Gear emblem
    d1.ellipse([40, 16, 140, 116], outline="#B80000", width=6)
    d1.ellipse([54, 30, 126, 102], outline="#B80000", width=3)
    d1.polygon([(90, 38), (97, 56), (116, 56), (101, 67), (106, 86), (90, 75), (74, 86), (79, 67), (64, 56), (83, 56)], fill="#B80000")
    d1.text((48, 124), "Estd. : 1999", fill="#111111", font=f_sm)
    d1.line([185, 14, 185, 140], fill="#999999", width=3)
    # T I T
    d1.text((220, 22), "T  I  T", fill="#B80000", font=f_serif_lg)
    d1.line([625, 14, 625, 140], fill="#999999", width=3)
    # NBA
    d1.text((665, 28), "NBA", fill="#0099D8", font=f_nba)
    d1.text((662, 92), "ACCREDITED", fill="#0099D8", font=f_sm)
    d1.line([835, 14, 835, 140], fill="#999999", width=3)
    # NIRF
    d1.text((885, 24), "nirf", fill="#1D2951", font=f_nirf)
    d1.arc([875, 78, 990, 104], start=190, end=350, fill="#B80000", width=5)
    d1.text((870, 108), "2021-22 Ranking", fill="#111111", font=f_sm)

    cover_path = PNG_DIR / "tit_cover_header.png"
    img1.save(cover_path, format="PNG")

    # 2. Inner Slide Top-Right Strip (TIT Autonomous | NBA | NIRF | 27 Years | Unbeatable Placements)
    w2, h2 = 1350, 115
    img2 = Image.new("RGBA", (w2, h2), "#FFFFFF")
    d2 = ImageDraw.Draw(img2)
    d2.ellipse([18, 14, 78, 74], outline="#B80000", width=4)
    d2.polygon([(48, 24), (53, 38), (67, 38), (56, 47), (60, 61), (48, 52), (36, 61), (40, 47), (29, 38), (43, 38)], fill="#B80000")
    d2.text((16, 78), "Estd.:1999", fill="#111111", font=f_xs)
    d2.line([92, 12, 92, 96], fill="#999999", width=2)
    d2.text((106, 12), "T I T", fill="#B80000", font=_load_font(56, bold=True))
    d2.text((104, 78), "Autonomous Institute by UGC", fill="#111111", font=f_xs)
    d2.line([340, 12, 340, 96], fill="#999999", width=2)
    d2.text((356, 18), "NBA", fill="#0099D8", font=_load_font(34, bold=True))
    d2.text((354, 68), "ACCREDITED", fill="#0099D8", font=f_xs)
    d2.line([480, 12, 480, 96], fill="#999999", width=2)
    d2.text((498, 16), "nirf", fill="#1D2951", font=_load_font(34, bold=True))
    d2.arc([492, 58, 580, 78], start=190, end=350, fill="#B80000", width=3)
    d2.text((490, 78), "2021-22 Ranking", fill="#111111", font=f_xs)
    d2.line([610, 12, 610, 96], fill="#999999", width=2)
    # 27 Years badge
    d2.ellipse([625, 16, 705, 96], fill="#FFF8E1", outline="#D97706", width=4)
    d2.text((645, 32), "27", fill="#B80000", font=_load_font(30, bold=True))
    d2.text((643, 68), "YEARS", fill="#111111", font=_load_font(11, bold=True))
    # Unbeatable Placements
    d2.text((725, 18), "UNBEATABLE", fill="#B80000", font=f_unb)
    d2.text((725, 52), "PLACEMENTS", fill="#0D0D0D", font=f_unb)

    strip_path = PNG_DIR / "tit_inner_strip.png"
    img2.save(strip_path, format="PNG")
    return cover_path, strip_path
