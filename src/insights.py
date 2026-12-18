"""Plain-English insight generation and clinical safety alerts."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.analysis import TrendSummary
from src.models import ForecastResult


@dataclass
class InsightsBundle:
    """Structured narrative insights and alert banners for the UI and PDF report."""

    has_crisis: bool
    crisis_message: str | None
    elevated_warning: str | None
    summary_headline: str
    bullets: list[str]


def generate_insights(
    df: pd.DataFrame,
    stats: dict,
    trend: TrendSummary,
    forecast: ForecastResult | None = None,
) -> InsightsBundle:
    """Turn statistical, classification, anomaly, and forecast outputs into friendly insights."""
    if df.empty or stats.get("count", 0) == 0:
        return InsightsBundle(
            has_crisis=False,
            crisis_message=None,
            elevated_warning=None,
            summary_headline="No readings loaded yet.",
            bullets=["Upload a CSV, add a manual reading, or load sample data to generate insights."],
        )

    bullets: list[str] = []

    # 1. Hypertensive Crisis detection (>180 systolic OR >120 diastolic)
    crisis_df = df[df["bp_category"] == "Hypertensive Crisis"]
    has_crisis = not crisis_df.empty
    crisis_message: str | None = None

    if has_crisis:
        peak_row = crisis_df.sort_values(["systolic", "diastolic"], ascending=False).iloc[0]
        peak_ts = pd.to_datetime(peak_row["timestamp"]).strftime("%b %d, %Y at %I:%M %p")
        crisis_message = (
            f"URGENT NOTICE: {len(crisis_df)} reading(s) fell into the Hypertensive Crisis range "
            f"(>180 systolic or >120 diastolic mmHg). Peak reading: "
            f"{int(peak_row['systolic'])}/{int(peak_row['diastolic'])} mmHg on {peak_ts}. "
            "If this reflects a real measurement, re-check after resting 5 minutes and consult a "
            "doctor promptly (seek emergency care if experiencing chest pain, shortness of breath, "
            "vision changes, or severe headache)."
        )

    # 2. High proportion of Stage 1 / Stage 2 readings
    elevated_warning: str | None = None
    htn_count = int(
        df["bp_category"].isin(["Hypertension Stage 1", "Hypertension Stage 2", "Hypertensive Crisis"]).sum()
    )
    htn_pct = round(100.0 * htn_count / len(df), 1)
    if not has_crisis and htn_pct >= 50.0 and len(df) >= 5:
        elevated_warning = (
            f"{htn_pct:.0f}% of logged readings ({htn_count} of {len(df)}) fall into Hypertension "
            "Stage 1 or higher. Consider sharing your trend log with a healthcare professional."
        )

    # 3. Trend headline & recent delta bullet
    sys_mean = stats["systolic"]["mean"]
    dia_mean = stats["diastolic"]["mean"]
    summary_headline = (
        f"Trend: {trend.direction} | Overall average: {sys_mean:.0f}/{dia_mean:.0f} mmHg "
        f"across {stats['count']} readings ({stats['span_days']} days)."
    )

    if trend.recent_sys_delta is not None:
        delta = trend.recent_sys_delta
        if abs(delta) >= 2.0:
            verb = "increased" if delta > 0 else "decreased"
            bullets.append(
                f"Your average systolic BP {verb} by {abs(delta):.1f} mmHg ({trend.comparison_label})."
            )
        else:
            bullets.append(
                f"Your average systolic BP stayed steady ({delta:+.1f} mmHg, {trend.comparison_label})."
            )
    else:
        bullets.append(trend.explanation)

    # 4. Anomaly summary (including dominant time of day)
    anomalies = df[df["is_anomaly"]] if "is_anomaly" in df.columns else df.iloc[0:0]
    if len(anomalies) > 0:
        if "time_of_day" in anomalies.columns:
            tod_counts = anomalies["time_of_day"].value_counts()
            top_tod = tod_counts.index[0]
            top_tod_n = int(tod_counts.iloc[0])
            if len(anomalies) == 1:
                row0 = anomalies.iloc[0]
                ts0 = pd.to_datetime(row0["timestamp"]).strftime("%b %d (%I:%M %p)")
                bullets.append(
                    f"1 unusual reading was detected on {ts0}: "
                    f"{int(row0['systolic'])}/{int(row0['diastolic'])} mmHg ({row0['anomaly_reason']})."
                )
            elif top_tod_n > len(anomalies) / 2:
                bullets.append(
                    f"{len(anomalies)} unusual readings were detected, mostly in the {top_tod.lower()} "
                    f"({top_tod_n} of {len(anomalies)})."
                )
            else:
                bullets.append(
                    f"{len(anomalies)} unusual readings were detected across different times of day."
                )
        else:
            bullets.append(f"{len(anomalies)} unusual reading(s) were flagged by the anomaly detector.")
    else:
        bullets.append("No sudden spikes or statistical anomalies were detected in this dataset.")

    # 5. Morning vs. Evening pattern
    m_sys = stats.get("morning_sys")
    e_sys = stats.get("evening_sys")
    if m_sys is not None and e_sys is not None:
        diff = e_sys - m_sys
        if abs(diff) >= 3.0:
            higher_period = "Evening" if diff > 0 else "Morning"
            lower_period = "morning" if diff > 0 else "evening"
            bullets.append(
                f"{higher_period} systolic readings average {abs(diff):.1f} mmHg higher than "
                f"{lower_period} readings ({max(m_sys, e_sys):.0f} vs. {min(m_sys, e_sys):.0f} mmHg)."
            )
        else:
            bullets.append(
                f"Morning ({m_sys:.0f} mmHg) and evening ({e_sys:.0f} mmHg) systolic averages are closely aligned."
            )

    # 6. Category distribution & variability
    normal_elev_count = int(df["bp_category"].isin(["Normal", "Elevated"]).sum())
    normal_elev_pct = 100.0 * normal_elev_count / len(df)
    bullets.append(
        f"{normal_elev_pct:.0f}% of readings are Normal/Elevated, and {htn_pct:.0f}% are "
        "Hypertension Stage 1 or higher."
    )

    sys_std = stats["systolic"]["std"]
    if sys_std >= 12.0:
        bullets.append(
            f"Systolic variability is relatively high (SD = {sys_std:.1f} mmHg, range "
            f"{stats['systolic']['min']}-{stats['systolic']['max']} mmHg)."
        )
    else:
        bullets.append(
            f"Systolic variability is { 'moderate' if sys_std >= 7.0 else 'low' } "
            f"(SD = {sys_std:.1f} mmHg, range {stats['systolic']['min']}-{stats['systolic']['max']} mmHg)."
        )

    # 7. 7-day forecast insight
    if forecast is not None and not forecast.forecast_df.empty:
        fdf = forecast.forecast_df
        avg_pred_sys = fdf["pred_systolic"].mean()
        avg_pred_dia = fdf["pred_diastolic"].mean()
        day7_sys = fdf.iloc[-1]["pred_systolic"]
        day7_dia = fdf.iloc[-1]["pred_diastolic"]
        bullets.append(
            f"7-day outlook: projected daily average is ~{avg_pred_sys:.0f}/{avg_pred_dia:.0f} mmHg "
            f"(reaching ~{day7_sys:.0f}/{day7_dia:.0f} mmHg by day 7)."
        )

    return InsightsBundle(
        has_crisis=has_crisis,
        crisis_message=crisis_message,
        elevated_warning=elevated_warning,
        summary_headline=summary_headline,
        bullets=bullets,
    )
