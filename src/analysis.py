"""Descriptive statistics, moving averages, and trend direction analysis."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class TrendSummary:
    """Plain-English and quantitative summary of BP direction over time."""

    direction: str  # "Rising", "Falling", or "Stable"
    systolic_slope_per_week: float
    diastolic_slope_per_week: float
    pulse_slope_per_week: float
    recent_sys_delta: float | None
    recent_dia_delta: float | None
    comparison_label: str
    explanation: str


def _classify_time_of_day(hour: int) -> str:
    if 5 <= hour < 12:
        return "Morning"
    if 12 <= hour < 17:
        return "Afternoon"
    return "Evening/Night"


def enrich_bp_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add derived clinical and temporal columns without mutating the input DataFrame."""
    enriched = df.copy()
    enriched["timestamp"] = pd.to_datetime(enriched["timestamp"])
    enriched = enriched.sort_values("timestamp").reset_index(drop=True)

    enriched["date"] = enriched["timestamp"].dt.date
    enriched["hour"] = enriched["timestamp"].dt.hour
    enriched["time_of_day"] = enriched["hour"].apply(_classify_time_of_day)

    # Pulse pressure = SBP - DBP (normal ~30-50 mmHg; elevated PP can indicate arterial stiffness)
    enriched["pulse_pressure"] = enriched["systolic"] - enriched["diastolic"]
    # Mean Arterial Pressure (MAP) ≈ DBP + 1/3 * (SBP - DBP)
    enriched["map"] = (
        enriched["diastolic"] + (enriched["systolic"] - enriched["diastolic"]) / 3.0
    ).round(1)
    return enriched


def add_moving_averages(df: pd.DataFrame, window: int = 7) -> pd.DataFrame:
    """Compute rolling moving averages across chronologically sorted readings."""
    if df.empty:
        return df.copy()

    window = max(1, int(window))
    result = df.sort_values("timestamp").copy()
    result["sys_ma"] = result["systolic"].rolling(window=window, min_periods=1).mean().round(1)
    result["dia_ma"] = result["diastolic"].rolling(window=window, min_periods=1).mean().round(1)
    result["pulse_ma"] = result["pulse"].rolling(window=window, min_periods=1).mean().round(1)
    return result


def build_daily_averages(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate readings to daily averages (useful for daily forecasting & clean summaries)."""
    if df.empty:
        return pd.DataFrame(columns=["date", "systolic", "diastolic", "pulse", "reading_count"])

    work = df.copy()
    work["date"] = pd.to_datetime(work["timestamp"]).dt.floor("D")
    daily = (
        work.groupby("date", as_index=False)
        .agg(
            systolic=("systolic", "mean"),
            diastolic=("diastolic", "mean"),
            pulse=("pulse", "mean"),
            reading_count=("systolic", "count"),
        )
        .sort_values("date")
        .reset_index(drop=True)
    )
    return daily


def compute_summary_stats(df: pd.DataFrame) -> dict:
    """Calculate summary statistics, variability metrics, and morning/evening splits."""
    if df.empty:
        return {"count": 0}

    work = enrich_bp_features(df)

    def _metric_stats(series: pd.Series) -> dict[str, float]:
        mean_val = float(series.mean())
        std_val = float(series.std(ddof=1)) if len(series) > 1 else 0.0
        cv_val = (std_val / mean_val * 100.0) if mean_val > 0 else 0.0
        q75, q25 = np.percentile(series, [75, 25]) if len(series) >= 4 else (series.max(), series.min())
        return {
            "mean": round(mean_val, 1),
            "median": round(float(series.median()), 1),
            "min": int(series.min()),
            "max": int(series.max()),
            "std": round(std_val, 1),
            "cv_pct": round(cv_val, 1),
            "iqr": round(float(q75 - q25), 1),
        }

    morning = work[work["time_of_day"] == "Morning"]
    evening = work[work["time_of_day"] == "Evening/Night"]

    min_ts = work["timestamp"].min()
    max_ts = work["timestamp"].max()
    span_days = max(1, int((max_ts.normalize() - min_ts.normalize()).days) + 1)

    return {
        "count": int(len(work)),
        "start_date": min_ts,
        "end_date": max_ts,
        "span_days": span_days,
        "systolic": _metric_stats(work["systolic"]),
        "diastolic": _metric_stats(work["diastolic"]),
        "pulse": _metric_stats(work["pulse"]),
        "mean_pulse_pressure": round(float(work["pulse_pressure"].mean()), 1),
        "mean_map": round(float(work["map"].mean()), 1),
        "morning_count": int(len(morning)),
        "evening_count": int(len(evening)),
        "morning_sys": round(float(morning["systolic"].mean()), 1) if not morning.empty else None,
        "morning_dia": round(float(morning["diastolic"].mean()), 1) if not morning.empty else None,
        "evening_sys": round(float(evening["systolic"].mean()), 1) if not evening.empty else None,
        "evening_dia": round(float(evening["diastolic"].mean()), 1) if not evening.empty else None,
    }


def analyze_trend_direction(df: pd.DataFrame) -> TrendSummary:
    """Estimate overall BP trend using OLS slope and recent-vs-prior period change."""
    if df.empty or len(df) < 3:
        return TrendSummary(
            direction="Stable",
            systolic_slope_per_week=0.0,
            diastolic_slope_per_week=0.0,
            pulse_slope_per_week=0.0,
            recent_sys_delta=None,
            recent_dia_delta=None,
            comparison_label="Not enough data",
            explanation="Add at least 3 readings across multiple days to evaluate trend direction.",
        )

    work = df.sort_values("timestamp").copy()
    t0 = work["timestamp"].min()
    elapsed_days = (work["timestamp"] - t0).dt.total_seconds() / 86400.0
    total_days = float(elapsed_days.max())

    if total_days < 0.5:
        return TrendSummary(
            direction="Stable",
            systolic_slope_per_week=0.0,
            diastolic_slope_per_week=0.0,
            pulse_slope_per_week=0.0,
            recent_sys_delta=None,
            recent_dia_delta=None,
            comparison_label="Single day",
            explanation="All readings are from the same day; multi-day logs are needed to detect trends.",
        )

    # Fit simple linear regression slope (units per day * 7 = units per week)
    sys_slope_wk = float(np.polyfit(elapsed_days, work["systolic"], 1)[0] * 7.0)
    dia_slope_wk = float(np.polyfit(elapsed_days, work["diastolic"], 1)[0] * 7.0)
    pulse_slope_wk = float(np.polyfit(elapsed_days, work["pulse"], 1)[0] * 7.0)

    # Recent window comparison: last 14 days vs prior 14 days (or split in half for shorter logs)
    max_ts = work["timestamp"].max()
    recent_sys_delta: float | None = None
    recent_dia_delta: float | None = None
    comparison_label = "last 2 weeks vs. prior 2 weeks"

    if total_days >= 20:
        recent_mask = work["timestamp"] >= (max_ts - pd.Timedelta(days=14))
        prior_mask = (work["timestamp"] < (max_ts - pd.Timedelta(days=14))) & (
            work["timestamp"] >= (max_ts - pd.Timedelta(days=28))
        )
        if recent_mask.any() and prior_mask.any():
            recent_sys_delta = round(
                float(work.loc[recent_mask, "systolic"].mean() - work.loc[prior_mask, "systolic"].mean()),
                1,
            )
            recent_dia_delta = round(
                float(work.loc[recent_mask, "diastolic"].mean() - work.loc[prior_mask, "diastolic"].mean()),
                1,
            )
    if recent_sys_delta is None and len(work) >= 6:
        mid = len(work) // 2
        recent_sys_delta = round(
            float(work.iloc[mid:]["systolic"].mean() - work.iloc[:mid]["systolic"].mean()), 1
        )
        recent_dia_delta = round(
            float(work.iloc[mid:]["diastolic"].mean() - work.iloc[:mid]["diastolic"].mean()), 1
        )
        comparison_label = "second half vs. first half of logs"

    # Decide overall plain-English direction using both long-term slope and recent shift
    # A weekly slope >= 0.8 mmHg/wk (~3.5 mmHg/month) or recent jump >= 4.0 mmHg indicates rising trend.
    if sys_slope_wk >= 0.8 or (recent_sys_delta is not None and recent_sys_delta >= 4.0 and sys_slope_wk > 0.2):
        direction = "Going Up"
        explanation = (
            f"Systolic BP shows an upward trend (+{sys_slope_wk:.1f} mmHg/week on average)."
        )
    elif sys_slope_wk <= -0.8 or (recent_sys_delta is not None and recent_sys_delta <= -4.0 and sys_slope_wk < -0.2):
        direction = "Going Down"
        explanation = (
            f"Systolic BP shows a downward trend ({sys_slope_wk:.1f} mmHg/week on average)."
        )
    else:
        direction = "Stable"
        explanation = (
            f"Overall BP is relatively stable (systolic slope {sys_slope_wk:+.1f} mmHg/week)."
        )

    return TrendSummary(
        direction=direction,
        systolic_slope_per_week=round(sys_slope_wk, 2),
        diastolic_slope_per_week=round(dia_slope_wk, 2),
        pulse_slope_per_week=round(pulse_slope_wk, 2),
        recent_sys_delta=recent_sys_delta,
        recent_dia_delta=recent_dia_delta,
        comparison_label=comparison_label,
        explanation=explanation,
    )
