"""CSV and PDF report export utilities with embedded matplotlib charts."""

from __future__ import annotations

from datetime import datetime
import io

from fpdf import FPDF
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import pandas as pd

from src.analysis import TrendSummary, build_daily_averages
from src.insights import InsightsBundle
from src.models import AHA_CATEGORIES, ForecastResult


def _pdf_safe(text: str) -> str:
    """Sanitize strings to Latin-1 compatible ASCII so core PDF fonts never fail."""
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


def _render_trend_chart_png(df: pd.DataFrame) -> io.BytesIO:
    """Render a publication-clean Systolic/Diastolic trend chart to PNG bytes."""
    work = df.sort_values("timestamp").copy()
    work["timestamp"] = pd.to_datetime(work["timestamp"])

    fig = Figure(figsize=(7.6, 3.2), dpi=180)
    ax = fig.add_subplot(111)

    # AHA threshold reference lines
    ax.axhline(120, color="#2E8B57", linestyle=":", linewidth=0.9, alpha=0.55)
    ax.axhline(130, color="#E67E22", linestyle=":", linewidth=0.9, alpha=0.6)
    ax.axhline(140, color="#C0392B", linestyle=":", linewidth=0.9, alpha=0.6)

    ax.plot(
        work["timestamp"],
        work["systolic"],
        color="#D64541",
        alpha=0.35,
        linewidth=1.0,
        marker="o",
        markersize=2.5,
        label="Systolic",
    )
    if "sys_ma" in work.columns:
        ax.plot(
            work["timestamp"],
            work["sys_ma"],
            color="#C0392B",
            linewidth=2.0,
            label="Systolic Moving Avg",
        )

    ax.plot(
        work["timestamp"],
        work["diastolic"],
        color="#2980B9",
        alpha=0.35,
        linewidth=1.0,
        marker="o",
        markersize=2.5,
        label="Diastolic",
    )
    if "dia_ma" in work.columns:
        ax.plot(
            work["timestamp"],
            work["dia_ma"],
            color="#1F618D",
            linewidth=2.0,
            label="Diastolic Moving Avg",
        )

    if "is_anomaly" in work.columns:
        anomalies = work[work["is_anomaly"]]
        if not anomalies.empty:
            ax.scatter(
                anomalies["timestamp"],
                anomalies["systolic"],
                color="#F1C40F",
                edgecolor="#7D3C98",
                marker="D",
                s=36,
                zorder=5,
                label="Flagged Anomaly",
            )

    ax.set_title("Blood Pressure Trend & Moving Averages", fontsize=10.5, fontweight="bold", color="#1C3F60")
    ax.set_ylabel("mmHg", fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.25)
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.tick_params(axis="both", labelsize=8)
    ax.legend(loc="upper left", fontsize=7.5, ncol=3, frameon=True, framealpha=0.85)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180)
    buf.seek(0)
    return buf


def _render_forecast_chart_png(df: pd.DataFrame, forecast: ForecastResult) -> io.BytesIO:
    """Render recent daily averages and the 7-day Ridge Regression forecast to PNG bytes."""
    daily = build_daily_averages(df).tail(28)
    fdf = forecast.forecast_df

    fig = Figure(figsize=(7.6, 3.0), dpi=180)
    ax = fig.add_subplot(111)

    ax.plot(
        daily["date"],
        daily["systolic"],
        color="#C0392B",
        linewidth=1.6,
        marker="o",
        markersize=3.5,
        label="Historical Daily Avg Systolic",
    )
    ax.plot(
        daily["date"],
        daily["diastolic"],
        color="#1F618D",
        linewidth=1.6,
        marker="o",
        markersize=3.5,
        label="Historical Daily Avg Diastolic",
    )

    last_date = daily["date"].iloc[-1]
    f_dates = pd.concat([pd.Series([last_date]), fdf["date"]], ignore_index=True)
    f_sys = pd.concat([pd.Series([daily["systolic"].iloc[-1]]), fdf["pred_systolic"]], ignore_index=True)
    f_dia = pd.concat([pd.Series([daily["diastolic"].iloc[-1]]), fdf["pred_diastolic"]], ignore_index=True)

    ax.fill_between(
        fdf["date"],
        fdf["sys_lower"],
        fdf["sys_upper"],
        color="#E74C3C",
        alpha=0.16,
        label="Systolic 90% Interval",
    )
    ax.plot(
        f_dates,
        f_sys,
        color="#E74C3C",
        linestyle="--",
        linewidth=2.0,
        marker="o",
        markersize=4,
        markerfacecolor="white",
        label="7-Day Forecast Systolic",
    )

    ax.fill_between(
        fdf["date"],
        fdf["dia_lower"],
        fdf["dia_upper"],
        color="#2980B9",
        alpha=0.16,
        label="Diastolic 90% Interval",
    )
    ax.plot(
        f_dates,
        f_dia,
        color="#2980B9",
        linestyle="--",
        linewidth=2.0,
        marker="o",
        markersize=4,
        markerfacecolor="white",
        label="7-Day Forecast Diastolic",
    )

    ax.set_title("Recent Daily Averages & 7-Day Forecast", fontsize=10.5, fontweight="bold", color="#1C3F60")
    ax.set_ylabel("mmHg", fontsize=9)
    ax.grid(True, linestyle="--", alpha=0.25)
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=8))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    ax.tick_params(axis="both", labelsize=8)
    ax.legend(loc="upper left", fontsize=7.0, ncol=3, frameon=True, framealpha=0.85)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=180)
    buf.seek(0)
    return buf


def export_readings_csv(df: pd.DataFrame) -> bytes:
    """Serialize analyzed blood pressure readings to UTF-8 CSV bytes."""
    export_cols = [
        col
        for col in (
            "timestamp",
            "systolic",
            "diastolic",
            "pulse",
            "pulse_pressure",
            "map",
            "time_of_day",
            "bp_category",
            "is_anomaly",
            "anomaly_reason",
            "notes",
        )
        if col in df.columns
    ]
    return df[export_cols].to_csv(index=False).encode("utf-8")


class _BPReportPDF(FPDF):
    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(
            0,
            8,
            _pdf_safe(
                f"Educational Demo Report - Not a medical diagnosis | Page {self.page_no()}"
            ),
            align="C",
        )


def _ensure_space(pdf: FPDF, needed_mm: float) -> None:
    """Add a new page if remaining vertical space is smaller than `needed_mm`."""
    if pdf.get_y() + needed_mm > (pdf.h - pdf.b_margin):
        pdf.add_page()


def export_analysis_pdf(
    df: pd.DataFrame,
    stats: dict,
    trend: TrendSummary,
    insights: InsightsBundle,
    forecast: ForecastResult | None = None,
) -> bytes:
    """Build a structured PDF summary report with embedded trend and forecast charts."""
    pdf = _BPReportPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Title Banner
    pdf.set_fill_color(28, 63, 96)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(
        0,
        12,
        _pdf_safe("AI-Based Blood Pressure Trend Analysis Report"),
        new_x="LMARGIN",
        new_y="NEXT",
        fill=True,
    )

    pdf.set_text_color(60, 60, 60)
    pdf.set_font("Helvetica", "", 9.5)
    start_str = pd.to_datetime(stats["start_date"]).strftime("%Y-%m-%d")
    end_str = pd.to_datetime(stats["end_date"]).strftime("%Y-%m-%d")
    gen_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    pdf.ln(2)
    pdf.cell(
        0,
        6,
        _pdf_safe(
            f"Generated: {gen_str} | Period: {start_str} to {end_str} | "
            f"Total Readings: {stats['count']} ({stats['span_days']} days)"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    # Disclaimer Box
    pdf.ln(2)
    pdf.set_fill_color(255, 248, 225)
    pdf.set_draw_color(230, 180, 60)
    pdf.set_font("Helvetica", "B", 9)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            "EDUCATIONAL DISCLAIMER: This report is generated by a student educational project "
            "and is NOT a medical device or a substitute for professional medical advice, diagnosis, or treatment."
        ),
        border=1,
        fill=True,
    )

    # Crisis Alert Box if triggered
    if insights.has_crisis and insights.crisis_message:
        pdf.ln(3)
        pdf.set_fill_color(253, 236, 234)
        pdf.set_draw_color(192, 57, 43)
        pdf.set_text_color(150, 30, 20)
        pdf.set_font("Helvetica", "B", 9)
        pdf.multi_cell(0, 5, _pdf_safe(insights.crisis_message), border=1, fill=True)
        pdf.set_text_color(40, 40, 40)

    # Section 1: Summary Statistics
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(28, 63, 96)
    pdf.cell(0, 7, "1. Summary Statistics", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)

    headers = ["Metric", "Mean", "Median", "Min", "Max", "Std Dev", "CV (%)"]
    col_widths = [42, 24, 24, 22, 22, 26, 26]

    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_fill_color(235, 241, 247)
    for header, w in zip(headers, col_widths):
        pdf.cell(w, 7, header, border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 9.5)
    rows = [
        ("Systolic (mmHg)", stats["systolic"]),
        ("Diastolic (mmHg)", stats["diastolic"]),
        ("Pulse (bpm)", stats["pulse"]),
    ]
    for label, m in rows:
        vals = [
            label,
            f"{m['mean']:.1f}",
            f"{m['median']:.1f}",
            f"{m['min']}",
            f"{m['max']}",
            f"{m['std']:.1f}",
            f"{m['cv_pct']:.1f}%",
        ]
        for idx, (val, w) in enumerate(zip(vals, col_widths)):
            pdf.cell(w, 6.5, _pdf_safe(val), border=1, align="L" if idx == 0 else "C")
        pdf.ln()

    pdf.ln(1.5)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.cell(
        0,
        6,
        _pdf_safe(
            f"Mean Pulse Pressure: {stats['mean_pulse_pressure']:.1f} mmHg | "
            f"Mean Arterial Pressure (MAP): {stats['mean_map']:.1f} mmHg | "
            f"Overall Trend: {trend.direction}"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )

    # Section 2: Key Insights
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(28, 63, 96)
    pdf.cell(0, 7, "2. Trend & AI Insights", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)
    pdf.set_font("Helvetica", "", 9.5)
    for bullet in insights.bullets:
        pdf.multi_cell(0, 5.5, _pdf_safe(f"- {bullet}"), new_x="LMARGIN", new_y="NEXT")

    # Section 3: Embedded Trend Chart
    _ensure_space(pdf, 88)
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(28, 63, 96)
    pdf.cell(0, 7, "3. Blood Pressure Trend Chart", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)
    trend_img = _render_trend_chart_png(df)
    pdf.image(trend_img, x=11, w=188)

    # Section 4: AHA/ACC Category Distribution
    _ensure_space(pdf, 50)
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(28, 63, 96)
    pdf.cell(0, 7, "4. AHA/ACC Category Breakdown", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(40, 40, 40)

    cat_counts = df["bp_category"].value_counts()
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_fill_color(235, 241, 247)
    pdf.cell(90, 6.5, "Category", border=1, fill=True)
    pdf.cell(45, 6.5, "Readings", border=1, fill=True, align="C")
    pdf.cell(45, 6.5, "Share (%)", border=1, fill=True, align="C")
    pdf.ln()

    pdf.set_font("Helvetica", "", 9.5)
    for cat in AHA_CATEGORIES:
        cnt = int(cat_counts.get(cat, 0))
        pct = 100.0 * cnt / len(df)
        pdf.cell(90, 6, _pdf_safe(cat), border=1)
        pdf.cell(45, 6, str(cnt), border=1, align="C")
        pdf.cell(45, 6, f"{pct:.1f}%", border=1, align="C")
        pdf.ln()

    # Section 5: 7-Day Forecast (Chart + Table)
    if forecast is not None and not forecast.forecast_df.empty:
        _ensure_space(pdf, 130)
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(28, 63, 96)
        pdf.cell(0, 7, "5. 7-Day Forecast (Ridge Regression)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(40, 40, 40)
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.multi_cell(
            0,
            5,
            _pdf_safe(
                f"{forecast.model_note} In-sample MAE: Systolic {forecast.sys_mae} mmHg, "
                f"Diastolic {forecast.dia_mae} mmHg."
            ),
            new_x="LMARGIN",
            new_y="NEXT",
        )
        pdf.ln(1)

        forecast_img = _render_forecast_chart_png(df, forecast)
        pdf.image(forecast_img, x=11, w=188)
        pdf.ln(2)

        f_headers = ["Date", "Pred Systolic (Range)", "Pred Diastolic (Range)", "Pred Pulse"]
        f_widths = [36, 56, 56, 32]
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(235, 241, 247)
        for h, w in zip(f_headers, f_widths):
            pdf.cell(w, 6.5, h, border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 9)
        for _, row in forecast.forecast_df.iterrows():
            d_str = pd.to_datetime(row["date"]).strftime("%Y-%m-%d (%a)")
            s_str = f"{row['pred_systolic']:.1f} ({row['sys_lower']:.0f}-{row['sys_upper']:.0f})"
            d_val = f"{row['pred_diastolic']:.1f} ({row['dia_lower']:.0f}-{row['dia_upper']:.0f})"
            p_str = f"{row['pred_pulse']:.1f} bpm"
            for idx, (val, w) in enumerate(zip([d_str, s_str, d_val, p_str], f_widths)):
                pdf.cell(w, 6, _pdf_safe(val), border=1, align="L" if idx == 0 else "C")
            pdf.ln()

    # Section 6: Flagged Anomalies (up to 12)
    anomalies = df[df["is_anomaly"]].sort_values("timestamp", ascending=False).head(12)
    if not anomalies.empty:
        _ensure_space(pdf, 45)
        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(28, 63, 96)
        pdf.cell(0, 7, "6. Detected Anomalies (Most Recent)", new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(40, 40, 40)

        a_headers = ["Timestamp", "BP (mmHg)", "Pulse", "Category", "Reason"]
        a_widths = [36, 26, 18, 42, 64]
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_fill_color(235, 241, 247)
        for h, w in zip(a_headers, a_widths):
            pdf.cell(w, 6, h, border=1, fill=True, align="C")
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        for _, row in anomalies.iterrows():
            ts_str = pd.to_datetime(row["timestamp"]).strftime("%Y-%m-%d %H:%M")
            bp_str = f"{int(row['systolic'])}/{int(row['diastolic'])}"
            p_str = f"{int(row['pulse'])}"
            cat_str = str(row["bp_category"])
            reason_str = str(row["anomaly_reason"])[:42]
            for idx, (val, w) in enumerate(zip([ts_str, bp_str, p_str, cat_str, reason_str], a_widths)):
                pdf.cell(w, 5.5, _pdf_safe(val), border=1, align="C" if idx in (1, 2) else "L")
            pdf.ln()

    return bytes(pdf.output())
