"""Pure-Python deterministic statistics and 2017 AHA/ACC classification."""

from __future__ import annotations

import statistics
from typing import Any

from backend.config import ANALYSIS_RULES, AnalysisRules


AHA_CATEGORIES = (
    "Normal",
    "Elevated",
    "Hypertension Stage 1",
    "Hypertension Stage 2",
    "Hypertensive Crisis",
)


def classify_bp_aha(
    systolic: float,
    diastolic: float,
    rules: AnalysisRules = ANALYSIS_RULES,
) -> str:
    """Classify one BP reading using 2017 ACC/AHA adult guideline thresholds."""
    if systolic > rules.crisis_systolic_threshold or diastolic > rules.crisis_diastolic_threshold:
        return "Hypertensive Crisis"
    if systolic >= 140 or diastolic >= 90:
        return "Hypertension Stage 2"
    if (130 <= systolic <= 139) or (80 <= diastolic <= 89):
        return "Hypertension Stage 1"
    if (120 <= systolic <= 129) and diastolic < 80:
        return "Elevated"
    return "Normal"


def _metric_summary(values: list[int]) -> dict[str, float | int]:
    return {
        "average": round(sum(values) / len(values), 1),
        "min": int(min(values)),
        "max": int(max(values)),
        "std": round(statistics.stdev(values), 1) if len(values) > 1 else 0.0,
    }


def compute_period_delta(records: list[dict[str, Any]]) -> dict[str, float] | None:
    """Compare second half vs. first half averages when >= 6 readings exist."""
    if len(records) < 6:
        return None
    ordered = sorted(records, key=lambda r: r["recorded_at"])
    mid = len(ordered) // 2
    first = ordered[:mid]
    second = ordered[mid:]
    sys_delta = (sum(r["systolic"] for r in second) / len(second)) - (
        sum(r["systolic"] for r in first) / len(first)
    )
    dia_delta = (sum(r["diastolic"] for r in second) / len(second)) - (
        sum(r["diastolic"] for r in first) / len(first)
    )
    return {
        "systolic_delta": round(sys_delta, 1),
        "diastolic_delta": round(dia_delta, 1),
    }


def compute_statistics(records: list[dict[str, Any]], rules: AnalysisRules = ANALYSIS_RULES) -> dict:
    """Compute independent systolic, diastolic, and pulse summary statistics."""
    if not records:
        return {
            "readings_count": 0,
            "systolic": None,
            "diastolic": None,
            "pulse": None,
            "category_distribution": {cat: 0 for cat in AHA_CATEGORIES},
            "has_crisis": False,
            "period_delta": None,
        }

    counts = {cat: 0 for cat in AHA_CATEGORIES}
    for r in records:
        cat = classify_bp_aha(r["systolic"], r["diastolic"], rules=rules)
        counts[cat] += 1

    return {
        "readings_count": len(records),
        "systolic": _metric_summary([int(r["systolic"]) for r in records]),
        "diastolic": _metric_summary([int(r["diastolic"]) for r in records]),
        "pulse": _metric_summary([int(r["pulse"]) for r in records]),
        "category_distribution": counts,
        "has_crisis": counts["Hypertensive Crisis"] > 0,
        "period_delta": compute_period_delta(records),
    }
