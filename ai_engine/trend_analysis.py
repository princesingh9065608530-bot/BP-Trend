"""Pure-Python moving averages and OLS linear-regression trend classification."""

from __future__ import annotations

from typing import Any

from backend.config import ANALYSIS_RULES, AnalysisRules


def compute_moving_average(
    records: list[dict[str, Any]],
    window: int = ANALYSIS_RULES.moving_average_window,
) -> list[dict[str, Any]]:
    """Compute rolling moving averages for systolic, diastolic, and pulse."""
    if not records:
        return []

    w = max(1, int(window))
    ordered = sorted(records, key=lambda r: r["recorded_at"])
    out: list[dict[str, Any]] = []
    for idx, row in enumerate(ordered):
        start = max(0, idx - w + 1)
        chunk = ordered[start : idx + 1]
        out.append(
            {
                **row,
                "sys_ma": round(sum(r["systolic"] for r in chunk) / len(chunk), 1),
                "dia_ma": round(sum(r["diastolic"] for r in chunk) / len(chunk), 1),
                "pulse_ma": round(sum(r["pulse"] for r in chunk) / len(chunk), 1),
            }
        )
    return out


def _ols_slope(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom <= 1e-12:
        return 0.0
    numer = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return numer / denom


def _label_slope(slope_per_week: float, tolerance: float) -> str:
    if slope_per_week > tolerance:
        return "Increasing"
    if slope_per_week < -tolerance:
        return "Decreasing"
    return "Stable"


def analyze_trends(records: list[dict[str, Any]], rules: AnalysisRules = ANALYSIS_RULES) -> dict:
    """Fit independent OLS slopes for systolic and diastolic readings over time."""
    if not records or len(records) < rules.min_readings_for_trend:
        return {
            "data_sufficiency": "insufficient",
            "systolic_trend": "Insufficient data",
            "diastolic_trend": "Insufficient data",
            "systolic_slope_per_week": 0.0,
            "diastolic_slope_per_week": 0.0,
        }

    ordered = sorted(records, key=lambda r: r["recorded_at"])
    t0 = ordered[0]["recorded_at"]
    elapsed_days = [(r["recorded_at"] - t0).total_seconds() / 86400.0 for r in ordered]
    span_days = max(elapsed_days)

    if span_days < rules.min_span_days_for_trend:
        return {
            "data_sufficiency": "insufficient",
            "systolic_trend": "Insufficient data",
            "diastolic_trend": "Insufficient data",
            "systolic_slope_per_week": 0.0,
            "diastolic_slope_per_week": 0.0,
        }

    sys_slope_wk = _ols_slope(elapsed_days, [float(r["systolic"]) for r in ordered]) * 7.0
    dia_slope_wk = _ols_slope(elapsed_days, [float(r["diastolic"]) for r in ordered]) * 7.0

    return {
        "data_sufficiency": "sufficient",
        "systolic_trend": _label_slope(sys_slope_wk, rules.trend_slope_tolerance_per_week),
        "diastolic_trend": _label_slope(dia_slope_wk, rules.trend_slope_tolerance_per_week),
        "systolic_slope_per_week": round(sys_slope_wk, 2),
        "diastolic_slope_per_week": round(dia_slope_wk, 2),
    }
