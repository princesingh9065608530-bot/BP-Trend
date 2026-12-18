"""AI / Machine Learning models for BP classification, anomaly detection, and forecasting.

Model Choices (for educational clarity and viva explanation):
1. AHA/ACC Classification: Deterministic clinical threshold rules (2017 ACC/AHA
   guideline). Rule-based classification is 100% transparent and medically
   standardized—no ML black box should override established diagnostic thresholds.
2. Anomaly Detection: Isolation Forest + Z-score hybrid.
   - Isolation Forest isolates rare combinations across multiple vitals
     (systolic, diastolic, pulse, pulse pressure) without assuming normality.
   - Z-scores quantify how many standard deviations each vital lies from the
     user's personal baseline, providing human-readable reasons for each flag.
3. 7-Day Forecasting: Ridge Regression (L2-regularized Linear Regression) on
   daily averages with time + cyclic day-of-week features.
   - Chosen over ARIMA/Prophet because personal BP datasets are typically small
     (weeks to a few months) and may have irregular gaps. Ridge Regression is
     stable on small data, fast, interpretable, and avoids exploding extrapolations.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.preprocessing import StandardScaler

from src.analysis import build_daily_averages


AHA_CATEGORIES = (
    "Normal",
    "Elevated",
    "Hypertension Stage 1",
    "Hypertension Stage 2",
    "Hypertensive Crisis",
)

CATEGORY_COLORS = {
    "Normal": "#2E8B57",
    "Elevated": "#D4A017",
    "Hypertension Stage 1": "#E67E22",
    "Hypertension Stage 2": "#D35400",
    "Hypertensive Crisis": "#C0392B",
}

CATEGORY_SEVERITY = {
    "Normal": 0,
    "Elevated": 1,
    "Hypertension Stage 1": 2,
    "Hypertension Stage 2": 3,
    "Hypertensive Crisis": 4,
}


@dataclass
class ForecastResult:
    """7-day blood pressure forecast and diagnostic fit metrics."""

    forecast_df: pd.DataFrame
    sys_mae: float
    dia_mae: float
    sys_rmse: float
    dia_rmse: float
    model_note: str


def classify_bp_reading(systolic: float, diastolic: float) -> str:
    """Classify a single reading using standard 2017 AHA/ACC blood pressure categories.

    Checked from highest severity to lowest so mixed systolic/diastolic values
    correctly map to the higher-risk category as recommended by AHA/ACC.
    """
    if systolic > 180 or diastolic > 120:
        return "Hypertensive Crisis"
    if systolic >= 140 or diastolic >= 90:
        return "Hypertension Stage 2"
    if (130 <= systolic <= 139) or (80 <= diastolic <= 89):
        return "Hypertension Stage 1"
    if (120 <= systolic <= 129) and diastolic < 80:
        return "Elevated"
    return "Normal"


def classify_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Add `bp_category` and `severity_rank` columns to a BP DataFrame."""
    if df.empty:
        out = df.copy()
        out["bp_category"] = pd.Series(dtype="object")
        out["severity_rank"] = pd.Series(dtype="int64")
        return out

    out = df.copy()
    out["bp_category"] = [
        classify_bp_reading(s, d) for s, d in zip(out["systolic"], out["diastolic"])
    ]
    out["severity_rank"] = out["bp_category"].map(CATEGORY_SEVERITY)
    return out


def detect_anomalies(
    df: pd.DataFrame,
    contamination: float = 0.06,
    z_threshold: float = 2.2,
    random_state: int = 42,
) -> pd.DataFrame:
    """Detect unusual BP/pulse readings using Isolation Forest + Z-score attribution.

    Returns a copy of `df` with:
    - `is_anomaly` (bool)
    - `anomaly_score` (float; lower/more negative = more unusual in Isolation Forest)
    - `sys_z`, `dia_z`, `pulse_z` (personal Z-scores)
    - `anomaly_reason` (plain-English explanation when flagged)
    """
    out = df.copy()
    if out.empty:
        out["is_anomaly"] = pd.Series(dtype="bool")
        out["anomaly_score"] = pd.Series(dtype="float64")
        out["sys_z"] = pd.Series(dtype="float64")
        out["dia_z"] = pd.Series(dtype="float64")
        out["pulse_z"] = pd.Series(dtype="float64")
        out["anomaly_reason"] = pd.Series(dtype="object")
        return out

    out["pulse_pressure"] = out["systolic"] - out["diastolic"]

    # Calculate safe Z-scores (avoid division by zero if all readings are identical)
    for col, z_col in (("systolic", "sys_z"), ("diastolic", "dia_z"), ("pulse", "pulse_z")):
        std = float(out[col].std(ddof=1)) if len(out) > 1 else 0.0
        mean = float(out[col].mean())
        if std > 1e-6:
            out[z_col] = ((out[col] - mean) / std).round(2)
        else:
            out[z_col] = 0.0

    # Need at least 8 samples for Isolation Forest to learn a meaningful baseline
    if len(out) >= 8:
        features = out[["systolic", "diastolic", "pulse", "pulse_pressure"]].to_numpy(dtype=float)
        scaler = StandardScaler()
        scaled = scaler.fit_transform(features)

        safe_contamination = float(np.clip(contamination, 0.01, 0.25))
        iso = IsolationForest(
            n_estimators=150,
            contamination=safe_contamination,
            random_state=random_state,
        )
        preds = iso.fit_predict(scaled)
        scores = iso.decision_function(scaled)
        out["anomaly_score"] = np.round(scores, 4)
        iso_flagged = preds == -1
    else:
        out["anomaly_score"] = 0.0
        iso_flagged = np.zeros(len(out), dtype=bool)

    z_flagged = (
        (out["sys_z"].abs() >= z_threshold)
        | (out["dia_z"].abs() >= z_threshold)
        | (out["pulse_z"].abs() >= z_threshold)
    )
    out["is_anomaly"] = iso_flagged | z_flagged

    reasons: list[str] = []
    for idx, row in out.iterrows():
        if not row["is_anomaly"]:
            reasons.append("")
            continue
        parts: list[str] = []
        if abs(row["sys_z"]) >= z_threshold:
            parts.append(f"Systolic z={row['sys_z']:+.1f}")
        if abs(row["dia_z"]) >= z_threshold:
            parts.append(f"Diastolic z={row['dia_z']:+.1f}")
        if abs(row["pulse_z"]) >= z_threshold:
            parts.append(f"Pulse z={row['pulse_z']:+.1f}")
        if not parts:
            parts.append("Unusual combination of BP & pulse (Isolation Forest)")
        reasons.append("; ".join(parts))

    out["anomaly_reason"] = reasons
    return out


def _build_time_features(day_offsets: np.ndarray, dates: pd.Series, include_weekly: bool) -> np.ndarray:
    """Create interpretable feature matrix: scaled day index + optional weekly sine/cosine."""
    cols = [day_offsets.reshape(-1, 1)]
    if include_weekly:
        dow = dates.dt.day_of_week.to_numpy(dtype=float)
        cols.append(np.sin(2.0 * np.pi * dow / 7.0).reshape(-1, 1))
        cols.append(np.cos(2.0 * np.pi * dow / 7.0).reshape(-1, 1))
    return np.hstack(cols)


def forecast_next_7_days(df: pd.DataFrame, horizon_days: int = 7) -> ForecastResult | None:
    """Forecast daily average systolic, diastolic, and pulse for the next `horizon_days`.

    Uses Ridge Regression on daily averages with a linear time trend plus
    cyclic day-of-week features (when >= 10 unique days are available).
    Returns `None` if fewer than 3 unique days of data exist.
    """
    daily = build_daily_averages(df)
    if len(daily) < 3:
        return None

    # Use recent window (up to last 60 days) so old baseline shifts don't distort short-term forecast
    if len(daily) > 60:
        daily = daily.iloc[-60:].reset_index(drop=True)

    first_day = daily["date"].min()
    day_offsets = (daily["date"] - first_day).dt.days.to_numpy(dtype=float)
    include_weekly = len(daily) >= 10

    X_raw = _build_time_features(day_offsets, daily["date"], include_weekly=include_weekly)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_raw)

    last_day = daily["date"].max()
    future_dates = pd.Series(
        [last_day + pd.Timedelta(days=i) for i in range(1, horizon_days + 1)]
    )
    future_offsets = (future_dates - first_day).dt.days.to_numpy(dtype=float)
    X_future_raw = _build_time_features(future_offsets, future_dates, include_weekly=include_weekly)
    X_future_scaled = scaler.transform(X_future_raw)

    # Stronger regularization for small datasets keeps slope conservative and realistic
    alpha = 5.0 if len(daily) < 14 else 2.0

    predictions: dict[str, np.ndarray] = {}
    lowers: dict[str, np.ndarray] = {}
    uppers: dict[str, np.ndarray] = {}
    metrics: dict[str, tuple[float, float]] = {}

    bounds = {"systolic": (75.0, 230.0), "diastolic": (45.0, 145.0), "pulse": (40.0, 160.0)}

    for target in ("systolic", "diastolic", "pulse"):
        y = daily[target].to_numpy(dtype=float)
        model = Ridge(alpha=alpha)
        model.fit(X_scaled, y)
        y_hat_in = model.predict(X_scaled)
        residuals = y - y_hat_in

        # Residual standard error adjusted for degrees of freedom
        dof = max(1, len(y) - X_scaled.shape[1] - 1)
        rse = float(np.sqrt(np.sum(residuals**2) / dof))
        # Widen interval mildly with forecast horizon (uncertainty grows over 7 days)
        horizon_scale = 1.0 + 0.05 * np.arange(1, horizon_days + 1)
        margin = 1.645 * rse * horizon_scale  # ~90% prediction band

        y_future = model.predict(X_future_scaled)
        lo, hi = bounds[target]
        predictions[target] = np.clip(y_future, lo, hi)
        lowers[target] = np.clip(y_future - margin, lo, hi)
        uppers[target] = np.clip(y_future + margin, lo, hi)

        mae = float(mean_absolute_error(y, y_hat_in))
        rmse = float(root_mean_squared_error(y, y_hat_in))
        metrics[target] = (round(mae, 1), round(rmse, 1))

    # Ensure predicted systolic stays strictly above diastolic
    predictions["diastolic"] = np.minimum(predictions["diastolic"], predictions["systolic"] - 10.0)

    forecast_df = pd.DataFrame(
        {
            "date": future_dates,
            "pred_systolic": np.round(predictions["systolic"], 1),
            "sys_lower": np.round(lowers["systolic"], 1),
            "sys_upper": np.round(uppers["systolic"], 1),
            "pred_diastolic": np.round(predictions["diastolic"], 1),
            "dia_lower": np.round(lowers["diastolic"], 1),
            "dia_upper": np.round(uppers["diastolic"], 1),
            "pred_pulse": np.round(predictions["pulse"], 1),
        }
    )

    feature_desc = (
        "linear time trend + weekly (day-of-week) seasonality"
        if include_weekly
        else "linear time trend (weekly seasonality disabled due to <10 days of data)"
    )
    model_note = (
        f"Ridge Regression trained on {len(daily)} daily averages using {feature_desc}. "
        "Bands show approximate 90% forecast uncertainty."
    )

    return ForecastResult(
        forecast_df=forecast_df,
        sys_mae=metrics["systolic"][0],
        dia_mae=metrics["diastolic"][0],
        sys_rmse=metrics["systolic"][1],
        dia_rmse=metrics["diastolic"][1],
        model_note=model_note,
    )
