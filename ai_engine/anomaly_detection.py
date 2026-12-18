"""Pure-Python transparent Z-score, multi-vital distance, and crisis anomaly flagging."""

from __future__ import annotations

import math
import statistics
from typing import Any

from backend.config import ANALYSIS_RULES, AnalysisRules


def _z_scores(values: list[float]) -> list[float]:
    if len(values) <= 1:
        return [0.0 for _ in values]
    mean = sum(values) / len(values)
    std = statistics.stdev(values)
    if std <= 1e-6:
        return [0.0 for _ in values]
    return [round((v - mean) / std, 2) for v in values]


def detect_anomalies(records: list[dict[str, Any]], rules: AnalysisRules = ANALYSIS_RULES) -> dict:
    """Flag unusual readings using personal Z-scores, multi-vital distance, and crisis rules."""
    if not records:
        return {"anomaly_count": 0, "anomalies": []}

    ordered = sorted(records, key=lambda r: r["recorded_at"])
    sys_z = _z_scores([float(r["systolic"]) for r in ordered])
    dia_z = _z_scores([float(r["diastolic"]) for r in ordered])
    pulse_z = _z_scores([float(r["pulse"]) for r in ordered])

    flagged_items: list[dict] = []
    for idx, row in enumerate(ordered):
        reasons: list[str] = []
        if (
            row["systolic"] > rules.crisis_systolic_threshold
            or row["diastolic"] > rules.crisis_diastolic_threshold
        ):
            reasons.append("Exceeds crisis safety threshold (>180/120)")
        if abs(sys_z[idx]) >= rules.anomaly_z_threshold:
            reasons.append(f"Systolic Z-score {sys_z[idx]:+.1f}")
        if abs(dia_z[idx]) >= rules.anomaly_z_threshold:
            reasons.append(f"Diastolic Z-score {dia_z[idx]:+.1f}")
        if abs(pulse_z[idx]) >= rules.anomaly_z_threshold:
            reasons.append(f"Pulse Z-score {pulse_z[idx]:+.1f}")

        # Multivariate Euclidean Z-distance across vitals catches combined spikes
        combined_dist = math.sqrt(sys_z[idx] ** 2 + dia_z[idx] ** 2 + pulse_z[idx] ** 2)
        if len(ordered) >= rules.isolation_forest_min_samples and combined_dist >= 3.2 and not reasons:
            reasons.append("Unusual multi-vital combination (combined Z-distance)")

        if reasons:
            flagged_items.append(
                {
                    "id": row.get("id"),
                    "recorded_at": row["recorded_at"].isoformat(),
                    "systolic": int(row["systolic"]),
                    "diastolic": int(row["diastolic"]),
                    "pulse": int(row["pulse"]),
                    "reason": "; ".join(reasons),
                }
            )

    return {
        "anomaly_count": len(flagged_items),
        "anomalies": flagged_items,
    }
