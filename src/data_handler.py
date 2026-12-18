"""Data loading, validation, manual entry, and realistic sample generation.

This module handles all CSV parsing, schema normalization, physiological
sanity checks, manual reading insertion, and synthetic demo data creation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import io
from typing import Iterable

import numpy as np
import pandas as pd


REQUIRED_COLUMNS = ("timestamp", "systolic", "diastolic", "pulse")

# Reasonable physiological bounds (used to catch typos/corrupted CSV rows).
SYSTOLIC_BOUNDS = (50, 300)
DIASTOLIC_BOUNDS = (30, 200)
PULSE_BOUNDS = (30, 240)

# Flexible column aliases so users can upload CSVs from common BP monitors/apps.
COLUMN_ALIASES = {
    "timestamp": {"timestamp", "datetime", "date_time", "recorded_at", "time_stamp"},
    "date": {"date", "day", "reading_date"},
    "time": {"time", "reading_time"},
    "systolic": {"systolic", "sys", "sbp", "systolic_bp", "systolic_mmhg"},
    "diastolic": {"diastolic", "dia", "dbp", "diastolic_bp", "diastolic_mmhg"},
    "pulse": {"pulse", "hr", "heart_rate", "bpm", "pulse_bpm", "heartrate"},
    "notes": {"notes", "note", "comment", "comments", "tag", "tags"},
}


class DataValidationError(ValueError):
    """Raised when uploaded or input blood pressure data cannot be parsed."""


@dataclass
class LoadResult:
    """Container returned by CSV loading with cleaned data and non-fatal warnings."""

    dataframe: pd.DataFrame
    warnings: list[str]


def _normalize_column_name(col: str) -> str:
    cleaned = str(col).strip().lower()
    for ch in ("(", ")", "[", "]", "-", "/", " "):
        cleaned = cleaned.replace(ch, "_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return cleaned.strip("_")


def _map_columns(columns: Iterable[str]) -> dict[str, str]:
    """Map raw CSV column names to canonical field names."""
    mapping: dict[str, str] = {}
    used_targets: set[str] = set()

    for raw_col in columns:
        norm = _normalize_column_name(raw_col)
        # Strip unit suffixes like _mmhg or _bpm if present
        norm_no_units = norm.replace("_mmhg", "").replace("_bpm", "")
        for canonical, aliases in COLUMN_ALIASES.items():
            if canonical in used_targets:
                continue
            if norm in aliases or norm_no_units in aliases:
                mapping[raw_col] = canonical
                used_targets.add(canonical)
                break
    return mapping


def validate_single_reading(
    systolic: float,
    diastolic: float,
    pulse: float,
) -> list[str]:
    """Validate physiological constraints for one reading; return list of error strings."""
    errors: list[str] = []
    if not (SYSTOLIC_BOUNDS[0] <= systolic <= SYSTOLIC_BOUNDS[1]):
        errors.append(
            f"Systolic ({systolic}) must be between {SYSTOLIC_BOUNDS[0]} and {SYSTOLIC_BOUNDS[1]} mmHg."
        )
    if not (DIASTOLIC_BOUNDS[0] <= diastolic <= DIASTOLIC_BOUNDS[1]):
        errors.append(
            f"Diastolic ({diastolic}) must be between {DIASTOLIC_BOUNDS[0]} and {DIASTOLIC_BOUNDS[1]} mmHg."
        )
    if not (PULSE_BOUNDS[0] <= pulse <= PULSE_BOUNDS[1]):
        errors.append(
            f"Pulse ({pulse}) must be between {PULSE_BOUNDS[0]} and {PULSE_BOUNDS[1]} bpm."
        )
    if systolic <= diastolic:
        errors.append(
            f"Systolic ({systolic}) must be strictly greater than diastolic ({diastolic})."
        )
    return errors


def load_bp_csv(file_source: str | bytes | io.IOBase) -> LoadResult:
    """Load, validate, and clean a blood pressure CSV file.

    Supports either a combined `timestamp`/`datetime` column or separate
    `date` and `time` columns. Raises `DataValidationError` on fatal issues
    (empty file, missing required columns, or zero valid rows remaining) and
    collects non-fatal row-level warnings in `LoadResult.warnings`.
    """
    warnings: list[str] = []

    try:
        if isinstance(file_source, bytes):
            if len(file_source.strip()) == 0:
                raise DataValidationError("The uploaded CSV file is empty.")
            raw_df = pd.read_csv(io.BytesIO(file_source))
        elif hasattr(file_source, "read"):
            content = file_source.read()
            if isinstance(content, str):
                if not content.strip():
                    raise DataValidationError("The uploaded CSV file is empty.")
                raw_df = pd.read_csv(io.StringIO(content))
            else:
                if not content or not content.strip():
                    raise DataValidationError("The uploaded CSV file is empty.")
                raw_df = pd.read_csv(io.BytesIO(content))
        else:
            raw_df = pd.read_csv(file_source)
    except DataValidationError:
        raise
    except pd.errors.EmptyDataError as exc:
        raise DataValidationError("The uploaded CSV file contains no data.") from exc
    except Exception as exc:
        raise DataValidationError(f"Could not read CSV file: {exc}") from exc

    if raw_df.empty:
        raise DataValidationError("The CSV file has headers but zero rows.")

    col_map = _map_columns(raw_df.columns)
    df = raw_df.rename(columns=col_map).copy()

    # Combine separate date + time columns if no combined timestamp column exists.
    if "timestamp" not in df.columns:
        if "date" in df.columns and "time" in df.columns:
            df["timestamp"] = df["date"].astype(str).str.strip() + " " + df["time"].astype(str).str.strip()
        elif "date" in df.columns:
            df["timestamp"] = df["date"].astype(str).str.strip()
            warnings.append("No 'time' column found; defaulted reading times to 00:00.")

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        found_cols = ", ".join(str(c) for c in raw_df.columns)
        raise DataValidationError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected columns for timestamp (or date + time), systolic, diastolic, and pulse. "
            f"Found: [{found_cols}]."
        )

    initial_count = len(df)

    # Parse timestamps safely.
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    bad_ts = int(df["timestamp"].isna().sum())
    if bad_ts > 0:
        warnings.append(f"Dropped {bad_ts} row(s) with unparseable date/time values.")
        df = df.dropna(subset=["timestamp"])

    # Coerce numeric vitals.
    for col in ("systolic", "diastolic", "pulse"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    missing_vitals = int(df[["systolic", "diastolic", "pulse"]].isna().any(axis=1).sum())
    if missing_vitals > 0:
        warnings.append(
            f"Dropped {missing_vitals} row(s) with missing or non-numeric systolic/diastolic/pulse values."
        )
        df = df.dropna(subset=["systolic", "diastolic", "pulse"])

    if df.empty:
        raise DataValidationError(
            f"All {initial_count} row(s) were invalid after checking dates and numeric readings."
        )

    # Enforce physiological bounds and systolic > diastolic.
    valid_mask = (
        df["systolic"].between(*SYSTOLIC_BOUNDS)
        & df["diastolic"].between(*DIASTOLIC_BOUNDS)
        & df["pulse"].between(*PULSE_BOUNDS)
        & (df["systolic"] > df["diastolic"])
    )
    out_of_bounds = int((~valid_mask).sum())
    if out_of_bounds > 0:
        warnings.append(
            f"Dropped {out_of_bounds} physiologically implausible row(s) "
            f"(e.g., systolic <= diastolic or out-of-range values)."
        )
        df = df.loc[valid_mask].copy()

    if df.empty:
        raise DataValidationError("No valid blood pressure readings remained after validation.")

    if "notes" not in df.columns:
        df["notes"] = ""
    else:
        df["notes"] = df["notes"].fillna("").astype(str)

    # Keep canonical columns, round vitals to integers, sort chronologically.
    df = df[["timestamp", "systolic", "diastolic", "pulse", "notes"]].copy()
    for col in ("systolic", "diastolic", "pulse"):
        df[col] = df[col].round().astype(int)

    df = df.sort_values("timestamp").reset_index(drop=True)
    return LoadResult(dataframe=df, warnings=warnings)


def append_manual_reading(
    df: pd.DataFrame | None,
    timestamp: datetime | pd.Timestamp,
    systolic: int,
    diastolic: int,
    pulse: int,
    notes: str = "",
) -> pd.DataFrame:
    """Validate and append a single manual reading, returning a sorted DataFrame."""
    errors = validate_single_reading(systolic, diastolic, pulse)
    if errors:
        raise DataValidationError(" ".join(errors))

    ts = pd.to_datetime(timestamp, errors="coerce")
    if pd.isna(ts):
        raise DataValidationError("Invalid date/time provided for reading.")

    new_row = pd.DataFrame(
        [
            {
                "timestamp": ts,
                "systolic": int(round(systolic)),
                "diastolic": int(round(diastolic)),
                "pulse": int(round(pulse)),
                "notes": str(notes).strip(),
            }
        ]
    )

    if df is None or df.empty:
        return new_row

    combined = pd.concat([df, new_row], ignore_index=True)
    combined = combined.sort_values("timestamp").reset_index(drop=True)
    return combined


def generate_sample_data(
    days: int = 90,
    seed: int = 42,
    scenario: str = "Gradual Rise + Evening Spikes",
) -> pd.DataFrame:
    """Generate realistic multi-month synthetic blood pressure readings.

    Produces morning and evening readings per day with:
    - Circadian variation (evening readings slightly elevated vs. morning)
    - Natural day-to-day fluctuations (noise + mild weekly wave)
    - Scenario-specific trend drift and occasional spikes for demoing ML alerts
    """
    rng = np.random.default_rng(seed)
    end_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    start_date = end_date - timedelta(days=days - 1)

    records: list[dict] = []

    for day_idx in range(days):
        current_day = start_date + timedelta(days=day_idx)
        progress = day_idx / max(days - 1, 1)

        # Weekly cyclical effect (e.g., midweek stress vs weekend)
        weekly_wave = 2.0 * np.sin(2 * np.pi * (day_idx % 7) / 7.0)

        if scenario == "Stable / Well-Controlled":
            sys_trend = 0.5 * np.sin(progress * np.pi)
            dia_trend = 0.3 * np.sin(progress * np.pi)
            base_sys, base_dia, base_pulse = 116.0, 75.0, 70.0
        elif scenario == "With Hypertensive Crisis Alert":
            # Stronger upward drift + higher baseline
            sys_trend = 14.0 * max(0.0, (progress - 0.45) / 0.55)
            dia_trend = 8.0 * max(0.0, (progress - 0.45) / 0.55)
            base_sys, base_dia, base_pulse = 128.0, 82.0, 74.0
        else:
            # Default: "Gradual Rise + Evening Spikes"
            # Stable first half, then realistic upward drift (~11 mmHg over final ~6 weeks)
            sys_trend = 11.0 * max(0.0, (progress - 0.50) / 0.50)
            dia_trend = 6.0 * max(0.0, (progress - 0.50) / 0.50)
            base_sys, base_dia, base_pulse = 119.0, 77.0, 72.0

        # Two readings most days (skip ~8% randomly to mirror real-world missed logs)
        sessions = [("morning", 7, 45), ("evening", 20, 15)]
        for period, base_hour, base_min in sessions:
            if rng.random() < 0.08 and day_idx not in (days - 1, days - 2):
                continue

            jitter_minutes = int(rng.integers(-35, 45))
            ts = current_day + timedelta(hours=base_hour, minutes=base_min + jitter_minutes)

            # Circadian difference: evening typically ~4-5 mmHg higher here
            period_sys_offset = 4.5 if period == "evening" else -1.5
            period_dia_offset = 2.5 if period == "evening" else -1.0
            period_pulse_offset = 4.0 if period == "evening" else -2.0

            sys_val = base_sys + sys_trend + weekly_wave + period_sys_offset + rng.normal(0, 3.8)
            dia_val = base_dia + dia_trend + 0.5 * weekly_wave + period_dia_offset + rng.normal(0, 2.6)
            pulse_val = base_pulse + period_pulse_offset + rng.normal(0, 4.2)

            note = ""
            # Inject realistic occasional spikes (predominantly evening)
            if scenario == "Gradual Rise + Evening Spikes":
                if period == "evening" and day_idx in (
                    int(days * 0.28),
                    int(days * 0.62),
                    int(days * 0.84),
                    days - 4,
                ):
                    sys_val += rng.uniform(22, 30)
                    dia_val += rng.uniform(12, 16)
                    pulse_val += rng.uniform(10, 16)
                    note = "High stress / salty meal"
                elif period == "morning" and day_idx == int(days * 0.48):
                    sys_val += 20
                    dia_val += 10
                    pulse_val += 9
                    note = "Poor sleep"
            elif scenario == "With Hypertensive Crisis Alert":
                if period == "evening" and day_idx in (int(days * 0.55), days - 6):
                    sys_val += 26
                    dia_val += 15
                    pulse_val += 12
                    note = "Stress spike"
                if period == "evening" and day_idx == days - 2:
                    # Explicit hypertensive crisis demonstration point
                    sys_val = 184
                    dia_val = 122
                    pulse_val = 96
                    note = "Severe headache / acute spike"

            sys_int = int(np.clip(round(sys_val), 85, 220))
            dia_int = int(np.clip(round(dia_val), 50, min(140, sys_int - 15)))
            pulse_int = int(np.clip(round(pulse_val), 48, 145))

            records.append(
                {
                    "timestamp": ts,
                    "systolic": sys_int,
                    "diastolic": dia_int,
                    "pulse": pulse_int,
                    "notes": note,
                }
            )

    df = pd.DataFrame(records).sort_values("timestamp").reset_index(drop=True)
    return df
