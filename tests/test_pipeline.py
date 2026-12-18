"""Automated unit and integration tests for the BP Trend Analysis pipeline."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

from src.analysis import (
    add_moving_averages,
    analyze_trend_direction,
    compute_summary_stats,
    enrich_bp_features,
)
from src.data_handler import (
    DataValidationError,
    append_manual_reading,
    generate_sample_data,
    load_bp_csv,
)
from src.insights import generate_insights
from src.models import classify_bp_reading, classify_dataframe, detect_anomalies, forecast_next_7_days
from src.report_generator import export_analysis_pdf, export_readings_csv


def test_csv_validation_handles_errors_and_bad_rows() -> None:
    with pytest.raises(DataValidationError):
        load_bp_csv(b"")

    with pytest.raises(DataValidationError):
        load_bp_csv(b"foo,bar\n1,2\n")

    # Separate date + time columns + 1 invalid row (systolic <= diastolic) + 1 bad date
    csv_bytes = (
        b"Date,Time,Sys,Dia,HR,Note\n"
        b"2026-01-01,08:00,120,78,70,Normal morning\n"
        b"2026-01-02,20:00,80,90,72,Impossible BP\n"
        b"not-a-date,08:00,125,80,71,Bad date\n"
        b"2026-01-03,08:15,126,82,74,Good\n"
    )
    res = load_bp_csv(csv_bytes)
    assert len(res.dataframe) == 2
    assert len(res.warnings) == 2
    assert list(res.dataframe["systolic"]) == [120, 126]


def test_manual_reading_validation() -> None:
    df = generate_sample_data(days=10, seed=1)
    updated = append_manual_reading(df, datetime.now(), 124, 80, 71, "Test note")
    assert len(updated) == len(df) + 1

    with pytest.raises(DataValidationError):
        append_manual_reading(df, datetime.now(), 80, 95, 70)


def test_aha_classification_boundaries() -> None:
    assert classify_bp_reading(115, 75) == "Normal"
    assert classify_bp_reading(125, 78) == "Elevated"
    assert classify_bp_reading(132, 76) == "Hypertension Stage 1"
    assert classify_bp_reading(118, 84) == "Hypertension Stage 1"
    assert classify_bp_reading(145, 82) == "Hypertension Stage 2"
    assert classify_bp_reading(128, 94) == "Hypertension Stage 2"
    assert classify_bp_reading(185, 110) == "Hypertensive Crisis"
    assert classify_bp_reading(175, 122) == "Hypertensive Crisis"


def test_end_to_end_pipeline_and_exports() -> None:
    df = generate_sample_data(days=45, seed=42, scenario="With Hypertensive Crisis Alert")
    enriched = enrich_bp_features(df)
    enriched = add_moving_averages(enriched, window=7)
    enriched = classify_dataframe(enriched)
    enriched = detect_anomalies(enriched, contamination=0.06, z_threshold=2.2)

    stats = compute_summary_stats(enriched)
    trend = analyze_trend_direction(enriched)
    forecast = forecast_next_7_days(enriched, horizon_days=7)
    insights = generate_insights(enriched, stats, trend, forecast)

    assert stats["count"] == len(df)
    assert trend.direction in {"Going Up", "Going Down", "Stable"}
    assert insights.has_crisis is True
    assert forecast is not None
    assert len(forecast.forecast_df) == 7

    csv_out = export_readings_csv(enriched)
    assert b"bp_category" in csv_out

    pdf_out = export_analysis_pdf(enriched, stats, trend, insights, forecast)
    assert pdf_out.startswith(b"%PDF")
    # Embedded trend + forecast PNG charts produce a substantially richer PDF (>30 KB)
    assert len(pdf_out) > 30_000


def test_small_dataset_forecast_fallback() -> None:
    base = datetime(2026, 2, 1, 8, 0)
    rows = [
        {"timestamp": base + timedelta(days=i), "systolic": 120 + i, "diastolic": 78, "pulse": 70, "notes": ""}
        for i in range(4)
    ]
    df = pd.DataFrame(rows)
    res = forecast_next_7_days(df)
    assert res is not None
    assert len(res.forecast_df) == 7


def test_streamlit_app_renders_without_exceptions() -> None:
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path, default_timeout=20)
    at.run()
    assert not at.exception
    assert len(at.metric) == 9

    # Switch scenario to Hypertensive Crisis Alert and click Regenerate
    at.sidebar.selectbox[0].select("With Hypertensive Crisis Alert")
    at.sidebar.button[0].click().run()
    assert not at.exception
    assert len(at.error) >= 1

