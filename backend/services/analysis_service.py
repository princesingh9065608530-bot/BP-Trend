"""Service layer connecting persisted BP readings to the pure-Python ai_engine."""

from __future__ import annotations

from typing import Any

from ai_engine.ai_assistant import build_analysis_contract
from ai_engine.anomaly_detection import detect_anomalies
from ai_engine.preprocessing import readings_to_records
from ai_engine.statistics import classify_bp_aha
from ai_engine.trend_analysis import analyze_trends, compute_moving_average
from backend.config import ANALYSIS_RULES
from backend.models import BPReading
from backend.services.bp_service import list_readings
from backend.services.groq_ai_service import ask_groq_assistant


def _readings_to_dicts(readings: list[BPReading]) -> list[dict[str, Any]]:
    return [
        {
            "id": r.id,
            "recorded_at": r.recorded_at,
            "systolic": r.systolic,
            "diastolic": r.diastolic,
            "pulse": r.pulse,
            "notes": r.notes or "",
        }
        for r in readings
    ]


def _resolve_period_bounds(
    readings: list[BPReading],
    start: str | None,
    end: str | None,
) -> tuple[str, str]:
    if start and end:
        return start, end
    if readings:
        ordered = sorted(readings, key=lambda r: r.recorded_at)
        s = start or ordered[0].recorded_at.date().isoformat()
        e = end or ordered[-1].recorded_at.date().isoformat()
        return s, e
    return start or "all", end or "all"


def get_patient_summary(
    patient_id: int,
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    """Compute Appendix B summary contract for `patient_id` over the selected period."""
    readings = list_readings(
        patient_id,
        start=start,
        end=end,
        sort="recorded_asc",
        limit=500,
    )
    p_start, p_end = _resolve_period_bounds(readings, start, end)
    contract = build_analysis_contract(
        _readings_to_dicts(readings),
        period_start=p_start,
        period_end=p_end,
        rules=ANALYSIS_RULES,
    )
    contract.pop("anomalies", None)
    return contract


def get_patient_trends(
    patient_id: int,
    start: str | None = None,
    end: str | None = None,
    window: int | None = None,
) -> dict[str, Any]:
    """Compute moving-average time series and OLS regression trend labels."""
    ma_window = ANALYSIS_RULES.moving_average_window if window is None else window
    if not (2 <= ma_window <= 30):
        raise ValueError("Moving average window must be between 2 and 30.")

    readings = list_readings(
        patient_id,
        start=start,
        end=end,
        sort="recorded_asc",
        limit=500,
    )
    p_start, p_end = _resolve_period_bounds(readings, start, end)
    records = readings_to_records(_readings_to_dicts(readings))
    trends = analyze_trends(records, rules=ANALYSIS_RULES)
    ma_rows = compute_moving_average(records, window=ma_window)

    series = [
        {
            "id": int(row["id"]),
            "recorded_at": row["recorded_at"].isoformat() + "Z",
            "systolic": int(row["systolic"]),
            "diastolic": int(row["diastolic"]),
            "pulse": int(row["pulse"]),
            "sys_ma": float(row["sys_ma"]),
            "dia_ma": float(row["dia_ma"]),
            "pulse_ma": float(row["pulse_ma"]),
            "bp_category": classify_bp_aha(int(row["systolic"]), int(row["diastolic"])),
        }
        for row in ma_rows
    ]

    ma_sufficiency = "sufficient" if len(series) >= ma_window else "insufficient"

    return {
        "period": {"start": p_start, "end": p_end},
        "readings_count": len(series),
        "window": ma_window,
        "moving_average_sufficiency": ma_sufficiency,
        "data_sufficiency": trends["data_sufficiency"],
        "systolic": {
            "trend": trends["systolic_trend"].lower(),
            "slope_per_week": trends["systolic_slope_per_week"],
        },
        "diastolic": {
            "trend": trends["diastolic_trend"].lower(),
            "slope_per_week": trends["diastolic_slope_per_week"],
        },
        "series": series,
        "algorithm_version": ANALYSIS_RULES.algorithm_version,
    }


def get_patient_anomalies(
    patient_id: int,
    start: str | None = None,
    end: str | None = None,
) -> dict[str, Any]:
    """Return flagged anomalous readings and clinical safety notice for `patient_id`."""
    readings = list_readings(
        patient_id,
        start=start,
        end=end,
        sort="recorded_asc",
        limit=500,
    )
    p_start, p_end = _resolve_period_bounds(readings, start, end)
    records = readings_to_records(_readings_to_dicts(readings))
    res = detect_anomalies(records, rules=ANALYSIS_RULES)

    enriched_anomalies: list[dict[str, Any]] = []
    has_crisis = False
    for item in res["anomalies"]:
        cat = classify_bp_aha(item["systolic"], item["diastolic"])
        if cat == "Hypertensive Crisis":
            has_crisis = True
        enriched_anomalies.append(
            {
                **item,
                "recorded_at": item["recorded_at"].rstrip("Z") + "Z",
                "bp_category": cat,
            }
        )

    safety_notice = (
        "URGENT: One or more readings exceeded 180 systolic and/or 120 diastolic mmHg. "
        "Re-check after resting and seek prompt medical guidance (or emergency care if symptoms are present)."
        if has_crisis
        else "Statistical anomaly flags highlight unusual variations for review and are not a medical diagnosis."
    )

    return {
        "period": {"start": p_start, "end": p_end},
        "readings_count": len(readings),
        "anomaly_count": res["anomaly_count"],
        "anomalies": enriched_anomalies,
        "has_crisis": has_crisis,
        "safety_notice": safety_notice,
        "algorithm_version": ANALYSIS_RULES.algorithm_version,
    }


def get_patient_ai_response(
    patient_id: int,
    question: str | None = None,
    start: str | None = None,
    end: str | None = None,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Compute grounded analysis contract and ask Groq AI (with safe deterministic fallback)."""
    readings = list_readings(
        patient_id,
        start=start,
        end=end,
        sort="recorded_asc",
        limit=500,
    )
    p_start, p_end = _resolve_period_bounds(readings, start, end)
    contract = build_analysis_contract(
        _readings_to_dicts(readings),
        period_start=p_start,
        period_end=p_end,
        rules=ANALYSIS_RULES,
    )
    ai_res = ask_groq_assistant(contract, question=question, history=history)
    return {
        **ai_res,
        "period": contract["period"],
        "readings_count": contract["readings_count"],
        "has_crisis": contract["has_crisis"],
        "algorithm_version": contract["algorithm_version"],
    }
