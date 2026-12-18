"""Pure-Python input validation, normalization, and feature preparation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

from backend.config import ANALYSIS_RULES, AnalysisRules


class ReadingValidationError(ValueError):
    """Raised when a blood pressure reading fails clinical/structural validation."""


def parse_utc_timestamp(value: Any) -> datetime:
    """Parse ISO-8601 or common date/time strings into naive UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    else:
        raw = str(value or "").strip()
        if not raw:
            raise ReadingValidationError("Invalid recorded_at timestamp.")
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = None
        try:
            dt = datetime.fromisoformat(raw)
        except ValueError:
            for fmt in (
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
                "%d/%m/%Y %H:%M:%S",
                "%d/%m/%Y %H:%M",
                "%d/%m/%Y",
                "%m/%d/%Y %H:%M:%S",
                "%m/%d/%Y %H:%M",
                "%m/%d/%Y",
            ):
                try:
                    dt = datetime.strptime(raw, fmt)
                    break
                except ValueError:
                    continue
        if dt is None:
            raise ReadingValidationError("Invalid recorded_at timestamp.")

    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def validate_reading_payload(
    systolic: Any,
    diastolic: Any,
    pulse: Any,
    recorded_at: Any,
    rules: AnalysisRules = ANALYSIS_RULES,
) -> tuple[int, int, int, datetime]:
    """Validate and normalize a single reading payload against PRD v1.1 bounds."""
    errors: list[str] = []

    try:
        if isinstance(systolic, bool):
            raise ValueError
        sys_val = int(systolic)
        if float(systolic) != sys_val:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("Systolic must be a valid integer.")
        sys_val = -1

    try:
        if isinstance(diastolic, bool):
            raise ValueError
        dia_val = int(diastolic)
        if float(diastolic) != dia_val:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("Diastolic must be a valid integer.")
        dia_val = -1

    try:
        if isinstance(pulse, bool):
            raise ValueError
        pulse_val = int(pulse)
        if float(pulse) != pulse_val:
            raise ValueError
    except (TypeError, ValueError):
        errors.append("Pulse must be a valid integer.")
        pulse_val = -1

    if sys_val != -1 and not (rules.systolic_min <= sys_val <= rules.systolic_max):
        errors.append(f"Systolic must be between {rules.systolic_min} and {rules.systolic_max} mmHg.")
    if dia_val != -1 and not (rules.diastolic_min <= dia_val <= rules.diastolic_max):
        errors.append(f"Diastolic must be between {rules.diastolic_min} and {rules.diastolic_max} mmHg.")
    if pulse_val != -1 and not (rules.pulse_min <= pulse_val <= rules.pulse_max):
        errors.append(f"Pulse must be between {rules.pulse_min} and {rules.pulse_max} bpm.")
    if sys_val != -1 and dia_val != -1 and sys_val <= dia_val:
        errors.append("Systolic must be strictly greater than diastolic.")

    try:
        ts = parse_utc_timestamp(recorded_at)
    except ReadingValidationError as exc:
        errors.append(str(exc))
        ts = datetime.now(timezone.utc).replace(tzinfo=None)

    if errors:
        raise ReadingValidationError(" ".join(errors))

    return sys_val, dia_val, pulse_val, ts


def _time_of_day(hour: int) -> str:
    if 5 <= hour < 12:
        return "Morning"
    if 12 <= hour < 17:
        return "Afternoon"
    return "Evening/Night"


def readings_to_records(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert raw reading dicts into a sorted, feature-enriched list of dicts."""
    enriched: list[dict[str, Any]] = []
    for item in records:
        ts = parse_utc_timestamp(item["recorded_at"])
        sys_v = int(item["systolic"])
        dia_v = int(item["diastolic"])
        pulse_v = int(item["pulse"])
        pp = sys_v - dia_v
        enriched.append(
            {
                "id": item.get("id"),
                "recorded_at": ts,
                "systolic": sys_v,
                "diastolic": dia_v,
                "pulse": pulse_v,
                "pulse_pressure": pp,
                "map": round(dia_v + pp / 3.0, 1),
                "time_of_day": _time_of_day(ts.hour),
                "notes": item.get("notes") or "",
            }
        )
    enriched.sort(key=lambda r: r["recorded_at"])
    return enriched


# Backwards-compatible alias
readings_to_dataframe = readings_to_records
