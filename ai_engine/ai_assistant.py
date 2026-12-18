"""Template-based AI explanation layer strictly grounded in structured analysis output."""

from __future__ import annotations

from typing import Any, Iterable

from ai_engine.anomaly_detection import detect_anomalies
from ai_engine.preprocessing import readings_to_dataframe
from ai_engine.statistics import compute_statistics
from ai_engine.trend_analysis import analyze_trends
from backend.config import ANALYSIS_RULES, AnalysisRules


def build_analysis_contract(
    records: Iterable[dict[str, Any]],
    period_start: str,
    period_end: str,
    rules: AnalysisRules = ANALYSIS_RULES,
) -> dict[str, Any]:
    """Build the standardized PRD Appendix B analysis payload + safe template summary."""
    df = readings_to_dataframe(records)
    stats = compute_statistics(df, rules=rules)
    trends = analyze_trends(df, rules=rules)
    anomalies = detect_anomalies(df, rules=rules)

    n = stats["readings_count"]
    sufficiency = trends["data_sufficiency"]

    if n == 0:
        explanation = (
            f"No blood pressure readings were found between {period_start} and {period_end}. "
            "Log readings to view statistics and trend analysis."
        )
    elif sufficiency == "insufficient":
        explanation = (
            f"Only {n} reading(s) were recorded between {period_start} and {period_end}. "
            f"At least {rules.min_readings_for_trend} readings across {int(rules.min_span_days_for_trend)}+ days "
            f"are needed to classify a trend. Current average is "
            f"{stats['systolic']['average']:.0f}/{stats['diastolic']['average']:.0f} mmHg."
        )
    else:
        explanation = (
            f"Across {n} readings ({period_start} to {period_end}), your average blood pressure is "
            f"{stats['systolic']['average']:.0f}/{stats['diastolic']['average']:.0f} mmHg "
            f"(pulse {stats['pulse']['average']:.0f} bpm). "
            f"Systolic trend is {trends['systolic_trend'].lower()} "
            f"({trends['systolic_slope_per_week']:+.1f} mmHg/week) and diastolic trend is "
            f"{trends['diastolic_trend'].lower()} ({trends['diastolic_slope_per_week']:+.1f} mmHg/week). "
            f"{anomalies['anomaly_count']} unusual reading(s) were flagged for review."
        )

    safety_notice = (
        "URGENT: One or more readings exceeded 180 systolic and/or 120 diastolic mmHg. "
        "Re-check after resting and seek prompt medical guidance (or emergency care if symptoms are present)."
        if stats["has_crisis"]
        else "Informational summary only; not a medical diagnosis or treatment recommendation."
    )

    return {
        "period": {"start": period_start, "end": period_end},
        "readings_count": n,
        "systolic": {
            **(stats["systolic"] or {}),
            "trend": trends["systolic_trend"].lower(),
            "slope_per_week": trends["systolic_slope_per_week"],
        }
        if stats["systolic"]
        else None,
        "diastolic": {
            **(stats["diastolic"] or {}),
            "trend": trends["diastolic_trend"].lower(),
            "slope_per_week": trends["diastolic_slope_per_week"],
        }
        if stats["diastolic"]
        else None,
        "pulse": stats["pulse"],
        "period_delta": stats.get("period_delta"),
        "category_distribution": stats["category_distribution"],
        "anomaly_count": anomalies["anomaly_count"],
        "anomalies": anomalies["anomalies"],
        "has_crisis": stats["has_crisis"],
        "data_sufficiency": sufficiency,
        "algorithm_version": rules.algorithm_version,
        "explanation": explanation,
        "safety_notice": safety_notice,
    }
