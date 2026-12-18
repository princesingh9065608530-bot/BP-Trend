"""Pure-Python PDF clinical summary report builder with vector trend chart (fpdf2)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from fpdf import FPDF

from ai_engine.preprocessing import parse_utc_timestamp
from ai_engine.statistics import AHA_CATEGORIES
from backend.extensions import db
from backend.models import DoctorNote, ReportRecord, User
from backend.services.analysis_service import (
    get_patient_anomalies,
    get_patient_summary,
    get_patient_trends,
)
from backend.services.bp_service import list_readings, serialize_reading


def _pdf_safe(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2265": ">=",
        "\u2264": "<=",
        "\u00b1": "+/-",
        "\u2022": "-",
        "\u2019": "'",
        "\u2018": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2248": "~",
    }
    out = str(text)
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out.encode("latin-1", errors="replace").decode("latin-1")


class _PatientReportPDF(FPDF):
    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(
            0,
            8,
            _pdf_safe(
                f"BP Trend Analyzer - Educational Report (Not a medical diagnosis) | Page {self.page_no()}"
            ),
            align="C",
        )


def _ensure_space(pdf: FPDF, needed_mm: float) -> None:
    if pdf.get_y() + needed_mm > (pdf.h - pdf.b_margin):
        pdf.add_page()


def _draw_vector_trend_chart(pdf: FPDF, series: list[dict], anomalies: list[dict]) -> None:
    """Draw a crisp vector Systolic & Diastolic trend chart directly in fpdf2."""
    chart_x = 22.0
    chart_y = pdf.get_y() + 2.0
    chart_w = 172.0
    chart_h = 60.0

    # Chart background & frame
    pdf.set_fill_color(250, 252, 255)
    pdf.set_draw_color(210, 220, 232)
    pdf.rect(chart_x, chart_y, chart_w, chart_h, style="DF")

    all_vals = [pt["systolic"] for pt in series] + [pt["diastolic"] for pt in series]
    y_min = max(40.0, min(50.0, min(all_vals) - 10.0))
    y_max = min(240.0, max(160.0, max(all_vals) + 12.0))

    def map_x(idx: int) -> float:
        if len(series) <= 1:
            return chart_x + chart_w / 2.0
        return chart_x + 4.0 + (idx / (len(series) - 1)) * (chart_w - 8.0)

    def map_y(val: float) -> float:
        ratio = (val - y_min) / max(1.0, y_max - y_min)
        return chart_y + chart_h - 4.0 - ratio * (chart_h - 8.0)

    # Horizontal grid + AHA reference lines
    pdf.set_font("Helvetica", "", 7)
    for ref_val, color, label in (
        (80, (190, 210, 230), "80"),
        (120, (46, 139, 87), "120"),
        (130, (217, 155, 38), "130"),
        (140, (198, 40, 40), "140"),
    ):
        if y_min <= ref_val <= y_max:
            ry = map_y(ref_val)
            pdf.set_draw_color(*color)
            pdf.set_line_width(0.2)
            pdf.line(chart_x, ry, chart_x + chart_w, ry)
            pdf.set_text_color(100, 115, 130)
            pdf.set_xy(chart_x - 10, ry - 2.5)
            pdf.cell(9, 5, label, align="R")

    # Plot Diastolic & Systolic Moving Averages + raw points
    if len(series) >= 2:
        # Raw systolic (soft red)
        pdf.set_draw_color(230, 165, 165)
        pdf.set_line_width(0.25)
        for i in range(len(series) - 1):
            pdf.line(map_x(i), map_y(series[i]["systolic"]), map_x(i + 1), map_y(series[i + 1]["systolic"]))

        # Raw diastolic (soft blue)
        pdf.set_draw_color(165, 196, 230)
        for i in range(len(series) - 1):
            pdf.line(map_x(i), map_y(series[i]["diastolic"]), map_x(i + 1), map_y(series[i + 1]["diastolic"]))

        # Systolic Moving Average (bold red)
        pdf.set_draw_color(198, 40, 40)
        pdf.set_line_width(0.65)
        for i in range(len(series) - 1):
            pdf.line(map_x(i), map_y(series[i]["sys_ma"]), map_x(i + 1), map_y(series[i + 1]["sys_ma"]))

        # Diastolic Moving Average (bold blue)
        pdf.set_draw_color(21, 87, 153)
        pdf.set_line_width(0.65)
        for i in range(len(series) - 1):
            pdf.line(map_x(i), map_y(series[i]["dia_ma"]), map_x(i + 1), map_y(series[i + 1]["dia_ma"]))

    # Highlight anomaly markers
    anom_ids = {a.get("id") for a in anomalies}
    pdf.set_fill_color(217, 155, 38)
    pdf.set_draw_color(11, 34, 57)
    pdf.set_line_width(0.25)
    for idx, pt in enumerate(series):
        if pt.get("id") in anom_ids:
            px, py = map_x(idx), map_y(pt["systolic"])
            pdf.rect(px - 1.1, py - 1.1, 2.2, 2.2, style="DF")

    # Legend & date endpoints
    pdf.set_line_width(0.2)
    pdf.set_text_color(70, 85, 100)
    pdf.set_font("Helvetica", "", 7.5)
    start_lbl = parse_utc_timestamp(series[0]["recorded_at"]).strftime("%Y-%m-%d")
    end_lbl = parse_utc_timestamp(series[-1]["recorded_at"]).strftime("%Y-%m-%d")
    pdf.set_xy(chart_x, chart_y + chart_h + 1)
    pdf.cell(
        chart_w,
        5,
        _pdf_safe(
            f"Period: {start_lbl} to {end_lbl} | Red = Systolic MA | Blue = Diastolic MA | Squares = Flagged Anomalies"
        ),
        align="C",
    )
    pdf.set_y(chart_y + chart_h + 8)


def generate_patient_pdf_report(
    patient_id: int,
    start: str | None = None,
    end: str | None = None,
    record_metadata: bool = True,
) -> tuple[bytes, str]:
    """Build PDF bytes and download filename for `patient_id` over `[start, end]`."""
    patient = db.session.get(User, patient_id)
    patient_name = patient.name if patient else f"Patient #{patient_id}"

    summary = get_patient_summary(patient_id, start=start, end=end)
    trends = get_patient_trends(patient_id, start=start, end=end)
    anomalies_res = get_patient_anomalies(patient_id, start=start, end=end)
    readings = list_readings(patient_id, start=start, end=end, sort="recorded_desc", limit=25)
    notes = (
        DoctorNote.query.filter_by(patient_id=patient_id)
        .order_by(DoctorNote.created_at.desc())
        .limit(10)
        .all()
    )

    p_start_str = summary["period"]["start"]
    p_end_str = summary["period"]["end"]

    today_utc = datetime.now(timezone.utc).date()
    try:
        meta_start = date.fromisoformat(p_start_str[:10])
    except ValueError:
        meta_start = today_utc - timedelta(days=30)
    try:
        meta_end = date.fromisoformat(p_end_str[:10])
    except ValueError:
        meta_end = today_utc

    file_name = f"bp_report_{meta_start.isoformat()}_to_{meta_end.isoformat()}.pdf"
    if record_metadata:
        db.session.add(
            ReportRecord(
                user_id=patient_id,
                period_start=meta_start,
                period_end=meta_end,
                file_name=file_name,
            )
        )
        db.session.commit()

    pdf = _PatientReportPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Header Banner
    pdf.set_fill_color(21, 87, 153)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 11, _pdf_safe("BP Trend Analyzer - Health Summary Report"), new_x="LMARGIN", new_y="NEXT", fill=True)

    pdf.set_text_color(55, 55, 55)
    pdf.set_font("Helvetica", "", 9.5)
    gen_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    pdf.ln(2)
    pdf.cell(
        0,
        6,
        _pdf_safe(
            f"Patient: {patient_name} | Period: {p_start_str} to {p_end_str} | "
            f"Readings: {summary['readings_count']} | Engine v{summary['algorithm_version']}"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.cell(0, 5, _pdf_safe(f"Generated: {gen_utc}"), new_x="LMARGIN", new_y="NEXT")

    # Safety Disclaimer Box
    pdf.ln(2)
    pdf.set_fill_color(255, 248, 225)
    pdf.set_draw_color(224, 173, 56)
    pdf.set_font("Helvetica", "B", 8.8)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            "IMPORTANT SAFETY BOUNDARY: This educational trend report is NOT a medical device "
            "and does not diagnose, prescribe treatment, or replace a qualified healthcare professional."
        ),
        border=1,
        fill=True,
    )

    if summary["has_crisis"]:
        pdf.ln(2.5)
        pdf.set_fill_color(253, 236, 234)
        pdf.set_draw_color(198, 40, 40)
        pdf.set_text_color(160, 30, 20)
        pdf.set_font("Helvetica", "B", 9)
        pdf.multi_cell(0, 5, _pdf_safe(summary["safety_notice"]), border=1, fill=True)
        pdf.set_text_color(40, 40, 40)

    # Section 1: Summary Statistics
    pdf.ln(3.5)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(11, 34, 57)
    pdf.cell(0, 7, "1. Period Summary & Statistics", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)

    if summary["readings_count"] == 0:
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 6, _pdf_safe(summary["explanation"]), new_x="LMARGIN", new_y="NEXT")
    else:
        headers = ["Metric", "Average", "Min", "Max", "Std Dev", "Trend"]
        widths = [38, 26, 22, 22, 26, 46]
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(235, 241, 247)
        for h, w in zip(headers, widths):
            pdf.cell(w, 6.5, h, border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 9)
        metric_rows = [
            ("Systolic (mmHg)", summary["systolic"], summary["systolic"]["trend"].title()),
            ("Diastolic (mmHg)", summary["diastolic"], summary["diastolic"]["trend"].title()),
            ("Pulse (bpm)", summary["pulse"], "-"),
        ]
        for label, m, trend_lbl in metric_rows:
            vals = [label, f"{m['average']:.1f}", str(m["min"]), str(m["max"]), f"{m['std']:.1f}", trend_lbl]
            for idx, (val, w) in enumerate(zip(vals, widths)):
                pdf.cell(w, 6, _pdf_safe(val), border=1, align="L" if idx == 0 else "C")
            pdf.ln()

        # Section 2: AI Explanation
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(11, 34, 57)
        pdf.cell(0, 7, "2. AI Plain-Language Summary", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(40, 40, 40)
        pdf.set_font("Helvetica", "", 9.5)
        pdf.multi_cell(0, 5.5, _pdf_safe(summary["explanation"]), new_x="LMARGIN", new_y="NEXT")

        # Section 3: Embedded Vector Trend Chart
        if trends["series"]:
            _ensure_space(pdf, 78)
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 11.5)
            pdf.set_text_color(11, 34, 57)
            pdf.cell(0, 7, "3. Blood Pressure Trend Chart", new_x="LMARGIN", new_y="NEXT")
            _draw_vector_trend_chart(pdf, trends["series"], anomalies_res["anomalies"])

        # Section 4: AHA Distribution
        _ensure_space(pdf, 48)
        pdf.ln(2)
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(11, 34, 57)
        pdf.cell(0, 7, "4. AHA/ACC Category Distribution", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(40, 40, 40)

        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(235, 241, 247)
        pdf.cell(90, 6, "Category", border=1, fill=True)
        pdf.cell(45, 6, "Count", border=1, fill=True, align="C")
        pdf.cell(45, 6, "Share (%)", border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 9)
        dist = summary["category_distribution"]
        for cat in AHA_CATEGORIES:
            cnt = int(dist.get(cat, 0))
            pct = 100.0 * cnt / summary["readings_count"]
            pdf.cell(90, 5.8, _pdf_safe(cat), border=1)
            pdf.cell(45, 5.8, str(cnt), border=1, align="C")
            pdf.cell(45, 5.8, f"{pct:.1f}%", border=1, align="C")
            pdf.ln()

        # Section 5: Flagged Anomalies
        if anomalies_res["anomalies"]:
            _ensure_space(pdf, 40)
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 11.5)
            pdf.set_text_color(11, 34, 57)
            pdf.cell(0, 7, "5. Flagged Unusual Readings", new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(40, 40, 40)

            pdf.set_font("Helvetica", "", 8.5)
            for item in anomalies_res["anomalies"][:10]:
                ts = parse_utc_timestamp(item["recorded_at"]).strftime("%Y-%m-%d %H:%M")
                line = f"- {ts}: {item['systolic']}/{item['diastolic']} mmHg (Pulse {item['pulse']}) - {item['reason']}"
                pdf.multi_cell(0, 5, _pdf_safe(line), new_x="LMARGIN", new_y="NEXT")

        # Section 6: Doctor Observations
        if notes:
            _ensure_space(pdf, 35)
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 11.5)
            pdf.set_text_color(11, 34, 57)
            pdf.cell(0, 7, "6. Doctor Observations", new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(40, 40, 40)
            pdf.set_font("Helvetica", "", 8.8)
            for n in notes:
                doc = db.session.get(User, n.doctor_id)
                doc_name = doc.name if doc else "Doctor"
                dt_str = n.created_at.strftime("%Y-%m-%d") if n.created_at else ""
                pdf.multi_cell(0, 5, _pdf_safe(f"- [{dt_str}] {doc_name}: {n.note}"), new_x="LMARGIN", new_y="NEXT")

        # Section 7: Recent Readings Table
        _ensure_space(pdf, 45)
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(11, 34, 57)
        pdf.cell(0, 7, "7. Recent Readings in Period", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(40, 40, 40)

        r_headers = ["Recorded (UTC)", "BP (mmHg)", "Pulse", "Category", "Notes"]
        r_widths = [38, 26, 18, 44, 54]
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_fill_color(235, 241, 247)
        for h, w in zip(r_headers, r_widths):
            pdf.cell(w, 6, h, border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for r in readings[:20]:
            s = serialize_reading(r)
            ts = r.recorded_at.strftime("%Y-%m-%d %H:%M")
            bp_str = f"{s['systolic']}/{s['diastolic']}"
            p_str = str(s["pulse"])
            cat_str = s["bp_category"]
            note_str = (s["notes"] or "-")[:32]
            for idx, (val, w) in enumerate(zip([ts, bp_str, p_str, cat_str, note_str], r_widths)):
                pdf.cell(w, 5.5, _pdf_safe(val), border=1, align="C" if idx in (1, 2) else "L")
            pdf.ln()

    return bytes(pdf.output()), file_name
