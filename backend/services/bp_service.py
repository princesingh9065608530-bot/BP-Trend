"""Pure-Python service layer for BP reading CRUD, CSV import, and demo sample loading."""

from __future__ import annotations

import csv
from datetime import datetime, time, timedelta, timezone
import io
import math
from pathlib import Path
import random
from typing import Any

from ai_engine.preprocessing import (
    ReadingValidationError,
    parse_utc_timestamp,
    validate_reading_payload,
)
from ai_engine.statistics import classify_bp_aha
from backend.config import ANALYSIS_RULES, BASE_DIR
from backend.extensions import db
from backend.models import BPReading, utc_now


class DuplicateReadingError(ValueError):
    """Raised when a near-identical reading is submitted within the duplicate window."""


class CSVImportError(ValueError):
    """Raised when an uploaded CSV file cannot be parsed or lacks valid rows."""


COLUMN_ALIASES = {
    "timestamp": {"timestamp", "datetime", "date_time", "recorded_at", "time_stamp"},
    "date": {"date", "day", "reading_date"},
    "time": {"time", "reading_time"},
    "systolic": {"systolic", "sys", "sbp", "systolic_bp", "systolic_mmhg"},
    "diastolic": {"diastolic", "dia", "dbp", "diastolic_bp", "diastolic_mmhg"},
    "pulse": {"pulse", "hr", "heart_rate", "bpm", "pulse_bpm", "heartrate"},
    "notes": {"notes", "note", "comment", "comments", "tag", "tags"},
}

SAMPLE_CATALOG = [
    {
        "key": "sample_csv",
        "label": "Existing Sample CSV (90 Days / Gradual Rise)",
        "description": "Loads data/sample_bp_data.csv directly so you can test the bundled CSV dataset.",
    },
    {
        "key": "gradual_rise",
        "label": "Gradual Rise + Evening Spikes (90 Days)",
        "description": "Shows upward systolic drift with evening circadian elevation and occasional stress spikes.",
    },
    {
        "key": "stable",
        "label": "Stable / Well-Controlled (60 Days)",
        "description": "Healthy, low-variability readings centered near 116/75 mmHg.",
    },
    {
        "key": "crisis",
        "label": "Hypertensive Crisis Alert Demo (45 Days)",
        "description": "Includes an acute >180/120 reading to test clinical crisis banners and anomaly detection.",
    },
]


def _normalize_col(col: str) -> str:
    cleaned = str(col).strip().lower()
    for ch in ("(", ")", "[", "]", "-", "/", " "):
        cleaned = cleaned.replace(ch, "_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned.strip("_")


def _map_csv_headers(headers: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    used: set[str] = set()
    for raw in headers:
        norm = _normalize_col(raw)
        norm_no_units = norm.replace("_mmhg", "").replace("_bpm", "")
        for canonical, aliases in COLUMN_ALIASES.items():
            if canonical in used:
                continue
            if norm in aliases or norm_no_units in aliases:
                mapping[raw] = canonical
                used.add(canonical)
                break
    return mapping


def _parse_filter_bound(raw: str, is_end: bool) -> datetime:
    """Parse YYYY-MM-DD or ISO datetime string into naive UTC datetime."""
    text = raw.strip()
    is_date_only = len(text) == 10 and text[4] == "-" and text[7] == "-"
    dt = parse_utc_timestamp(text)
    if is_date_only and is_end:
        return datetime.combine(dt.date(), time(23, 59, 59, 999999))
    if is_date_only:
        return datetime.combine(dt.date(), time(0, 0, 0))
    return dt


def serialize_reading(reading: BPReading) -> dict:
    """Serialize a BPReading row with its deterministic AHA/ACC category."""
    return {
        "id": reading.id,
        "systolic": reading.systolic,
        "diastolic": reading.diastolic,
        "pulse": reading.pulse,
        "recorded_at": reading.recorded_at.isoformat() + "Z",
        "notes": reading.notes or "",
        "source": reading.source,
        "bp_category": classify_bp_aha(reading.systolic, reading.diastolic),
        "created_at": reading.created_at.isoformat() + "Z" if reading.created_at else None,
        "updated_at": reading.updated_at.isoformat() + "Z" if reading.updated_at else None,
    }


def create_reading(user_id: int, payload: dict) -> BPReading:
    """Validate and persist a new BP reading for `user_id`."""
    sys_v, dia_v, pulse_v, recorded_at = validate_reading_payload(
        payload.get("systolic"),
        payload.get("diastolic"),
        payload.get("pulse"),
        payload.get("recorded_at"),
        rules=ANALYSIS_RULES,
    )
    notes = str(payload.get("notes") or "").strip()[:500] or None

    window = timedelta(minutes=ANALYSIS_RULES.duplicate_window_minutes)
    dup = (
        BPReading.query.filter(
            BPReading.user_id == user_id,
            BPReading.deleted_at.is_(None),
            BPReading.systolic == sys_v,
            BPReading.diastolic == dia_v,
            BPReading.pulse == pulse_v,
            BPReading.recorded_at >= recorded_at - window,
            BPReading.recorded_at <= recorded_at + window,
        )
        .first()
    )
    if dup is not None:
        raise DuplicateReadingError(
            "A matching reading was already recorded within the last 2 minutes."
        )

    reading = BPReading(
        user_id=user_id,
        systolic=sys_v,
        diastolic=dia_v,
        pulse=pulse_v,
        recorded_at=recorded_at,
        notes=notes,
        source="manual",
    )
    db.session.add(reading)
    db.session.commit()
    return reading


def list_readings(
    user_id: int,
    start: str | None = None,
    end: str | None = None,
    sort: str = "recorded_desc",
    limit: int = 200,
) -> list[BPReading]:
    """List non-deleted readings owned by `user_id` with optional date bounds."""
    query = BPReading.query.filter(
        BPReading.user_id == user_id,
        BPReading.deleted_at.is_(None),
    )

    if start:
        start_dt = _parse_filter_bound(start, is_end=False)
        query = query.filter(BPReading.recorded_at >= start_dt)
    if end:
        end_dt = _parse_filter_bound(end, is_end=True)
        query = query.filter(BPReading.recorded_at <= end_dt)

    if sort == "recorded_asc":
        query = query.order_by(BPReading.recorded_at.asc(), BPReading.id.asc())
    else:
        query = query.order_by(BPReading.recorded_at.desc(), BPReading.id.desc())

    bounded_limit = max(1, min(int(limit), 500))
    return query.limit(bounded_limit).all()


def update_reading(reading: BPReading, payload: dict) -> BPReading:
    """Validate and update an existing owned BP reading."""
    sys_v, dia_v, pulse_v, recorded_at = validate_reading_payload(
        payload.get("systolic", reading.systolic),
        payload.get("diastolic", reading.diastolic),
        payload.get("pulse", reading.pulse),
        payload.get("recorded_at", reading.recorded_at),
        rules=ANALYSIS_RULES,
    )
    notes = (
        str(payload.get("notes") or "").strip()[:500] or None
        if "notes" in payload
        else reading.notes
    )

    reading.systolic = sys_v
    reading.diastolic = dia_v
    reading.pulse = pulse_v
    reading.recorded_at = recorded_at
    reading.notes = notes
    reading.updated_at = utc_now()
    db.session.commit()
    return reading


def soft_delete_reading(reading: BPReading) -> None:
    """Soft-delete a reading while retaining audit history."""
    reading.deleted_at = utc_now()
    reading.updated_at = utc_now()
    db.session.commit()


def _parse_bp_csv_bytes(csv_bytes: bytes) -> tuple[list[dict[str, Any]], list[str]]:
    if not csv_bytes or not csv_bytes.strip():
        raise CSVImportError("The uploaded CSV file is empty.")

    try:
        text = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = csv_bytes.decode("latin-1", errors="replace")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise CSVImportError("The uploaded CSV file contains no header columns.")

    header_map = _map_csv_headers(list(reader.fieldnames))
    canonical_fields = set(header_map.values())
    has_ts = "timestamp" in canonical_fields or "date" in canonical_fields
    missing = [req for req in ("systolic", "diastolic", "pulse") if req not in canonical_fields]
    if not has_ts:
        missing.insert(0, "timestamp (or date)")

    if missing:
        raise CSVImportError(
            f"Missing required column(s): {', '.join(missing)}. Found: [{', '.join(reader.fieldnames)}]."
        )

    warnings: list[str] = []
    if "timestamp" not in canonical_fields and "time" not in canonical_fields:
        warnings.append("No 'time' column found; defaulted reading times to 00:00.")

    valid_rows: list[dict[str, Any]] = []
    bad_ts_count = 0
    bad_vitals_count = 0
    total_rows = 0

    for raw_row in reader:
        total_rows += 1
        mapped = {header_map[k]: v for k, v in raw_row.items() if k in header_map}
        ts_raw = mapped.get("timestamp")
        if not ts_raw:
            date_part = str(mapped.get("date") or "").strip()
            time_part = str(mapped.get("time") or "").strip()
            ts_raw = f"{date_part} {time_part}".strip()

        try:
            ts = parse_utc_timestamp(ts_raw)
        except ReadingValidationError:
            bad_ts_count += 1
            continue

        try:
            s_float = float(str(mapped.get("systolic", "")).strip())
            d_float = float(str(mapped.get("diastolic", "")).strip())
            p_float = float(str(mapped.get("pulse", "")).strip())
            sys_v, dia_v, pulse_v, ts = validate_reading_payload(
                round(s_float), round(d_float), round(p_float), ts, rules=ANALYSIS_RULES
            )
        except (ValueError, TypeError, ReadingValidationError):
            bad_vitals_count += 1
            continue

        valid_rows.append(
            {
                "recorded_at": ts,
                "systolic": sys_v,
                "diastolic": dia_v,
                "pulse": pulse_v,
                "notes": str(mapped.get("notes") or "").strip(),
            }
        )

    if total_rows == 0:
        raise CSVImportError("The CSV file has headers but zero rows.")
    if bad_ts_count:
        warnings.append(f"Dropped {bad_ts_count} row(s) with unparseable date/time values.")
    if bad_vitals_count:
        warnings.append(f"Dropped {bad_vitals_count} row(s) with missing or invalid BP/pulse values.")
    if not valid_rows:
        raise CSVImportError("No valid blood pressure readings remained after validation.")

    valid_rows.sort(key=lambda r: r["recorded_at"])
    return valid_rows, warnings


def _generate_pure_python_sample(days: int, seed: int, scenario: str) -> list[dict[str, Any]]:
    rng = random.Random(seed)
    end_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
    start_day = end_day - timedelta(days=days - 1)
    rows: list[dict[str, Any]] = []

    for day_idx in range(days):
        cur_day = start_day + timedelta(days=day_idx)
        progress = day_idx / max(days - 1, 1)
        weekly = 2.0 * math.sin(2.0 * math.pi * (day_idx % 7) / 7.0)

        if scenario == "stable":
            sys_trend = 0.5 * math.sin(progress * math.pi)
            dia_trend = 0.3 * math.sin(progress * math.pi)
            base_s, base_d, base_p = 116.0, 75.0, 70.0
        elif scenario == "crisis":
            sys_trend = 14.0 * max(0.0, (progress - 0.45) / 0.55)
            dia_trend = 8.0 * max(0.0, (progress - 0.45) / 0.55)
            base_s, base_d, base_p = 128.0, 82.0, 74.0
        else:
            sys_trend = 11.0 * max(0.0, (progress - 0.50) / 0.50)
            dia_trend = 6.0 * max(0.0, (progress - 0.50) / 0.50)
            base_s, base_d, base_p = 119.0, 77.0, 72.0

        for period, hour, minute in (("morning", 7, 45), ("evening", 20, 15)):
            if rng.random() < 0.08 and day_idx not in (days - 1, days - 2):
                continue
            ts = cur_day + timedelta(hours=hour, minutes=minute + rng.randint(-30, 35))
            s_val = base_s + sys_trend + weekly + (4.5 if period == "evening" else -1.5) + rng.gauss(0, 3.6)
            d_val = base_d + dia_trend + 0.5 * weekly + (2.5 if period == "evening" else -1.0) + rng.gauss(0, 2.5)
            p_val = base_p + (4.0 if period == "evening" else -2.0) + rng.gauss(0, 4.0)
            note = ""

            if scenario == "gradual_rise" and period == "evening" and day_idx in (
                int(days * 0.28),
                int(days * 0.62),
                int(days * 0.84),
                days - 4,
            ):
                s_val += rng.uniform(22, 30)
                d_val += rng.uniform(12, 16)
                p_val += rng.uniform(10, 16)
                note = "High stress / salty meal"
            elif scenario == "crisis":
                if period == "evening" and day_idx in (int(days * 0.55), days - 6):
                    s_val += 26
                    d_val += 15
                    p_val += 12
                    note = "Stress spike"
                if period == "evening" and day_idx == days - 2:
                    s_val, d_val, p_val = 184, 122, 96
                    note = "Acute spike (Crisis demo)"

            sys_int = int(max(85, min(220, round(s_val))))
            dia_int = int(max(50, min(sys_int - 15, round(d_val))))
            pulse_int = int(max(48, min(145, round(p_val))))
            rows.append(
                {
                    "recorded_at": ts,
                    "systolic": sys_int,
                    "diastolic": dia_int,
                    "pulse": pulse_int,
                    "notes": note,
                }
            )
    rows.sort(key=lambda r: r["recorded_at"])
    return rows


def _bulk_insert_rows(
    user_id: int,
    rows: list[dict[str, Any]],
    source: str,
    replace_existing: bool = False,
) -> tuple[int, int]:
    if replace_existing:
        now = utc_now()
        BPReading.query.filter(
            BPReading.user_id == user_id,
            BPReading.deleted_at.is_(None),
        ).update({"deleted_at": now, "updated_at": now}, synchronize_session=False)
        db.session.flush()

    existing = (
        BPReading.query.filter(
            BPReading.user_id == user_id,
            BPReading.deleted_at.is_(None),
        )
        .with_entities(BPReading.recorded_at, BPReading.systolic, BPReading.diastolic, BPReading.pulse)
        .all()
    )
    window = timedelta(minutes=ANALYSIS_RULES.duplicate_window_minutes)
    seen = list(existing)

    imported = 0
    skipped = 0

    for row in rows:
        ts = row["recorded_at"]
        sys_v = int(row["systolic"])
        dia_v = int(row["diastolic"])
        pulse_v = int(row["pulse"])
        note_str = str(row.get("notes") or "").strip()[:500] or None

        is_dup = any(
            s == sys_v and d == dia_v and p == pulse_v and abs(existing_ts - ts) <= window
            for existing_ts, s, d, p in seen
        )
        if is_dup:
            skipped += 1
            continue

        db.session.add(
            BPReading(
                user_id=user_id,
                systolic=sys_v,
                diastolic=dia_v,
                pulse=pulse_v,
                recorded_at=ts,
                notes=note_str,
                source=source,
            )
        )
        seen.append((ts, sys_v, dia_v, pulse_v))
        imported += 1

    db.session.commit()
    return imported, skipped


def import_csv_readings(user_id: int, csv_bytes: bytes) -> dict:
    """Validate and import a CSV upload into `bp_readings` for `user_id`."""
    rows, warnings = _parse_bp_csv_bytes(csv_bytes)
    imported, skipped = _bulk_insert_rows(
        user_id,
        rows,
        source="csv_import",
        replace_existing=False,
    )
    return {
        "imported_count": imported,
        "skipped_duplicates": skipped,
        "warnings": warnings,
    }


def load_sample_dataset(
    user_id: int,
    sample_key: str,
    replace_existing: bool = True,
) -> dict:
    """Load one of the integrated demo datasets into `user_id`'s reading history."""
    if sample_key == "sample_csv":
        csv_path = Path(BASE_DIR) / "data" / "sample_bp_data.csv"
        if not csv_path.is_file():
            raise CSVImportError("Bundled sample_bp_data.csv file was not found.")
        rows, _ = _parse_bp_csv_bytes(csv_path.read_bytes())
    elif sample_key == "gradual_rise":
        rows = _generate_pure_python_sample(days=90, seed=42, scenario="gradual_rise")
    elif sample_key == "stable":
        rows = _generate_pure_python_sample(days=60, seed=42, scenario="stable")
    elif sample_key == "crisis":
        rows = _generate_pure_python_sample(days=45, seed=42, scenario="crisis")
    else:
        raise ValueError(f"Unknown sample dataset key: '{sample_key}'.")

    imported, skipped = _bulk_insert_rows(
        user_id,
        rows,
        source="csv_import",
        replace_existing=replace_existing,
    )
    return {
        "sample_key": sample_key,
        "imported_count": imported,
        "skipped_duplicates": skipped,
    }
