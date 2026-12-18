"""Phase 0 verification tests: Flask app factory, DB schema, and ai_engine contract."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from sqlalchemy import inspect

from ai_engine import build_analysis_contract, validate_reading_payload
from ai_engine.preprocessing import ReadingValidationError
from backend.app import create_app
from backend.extensions import db


def test_flask_app_healthcheck_and_tables() -> None:
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        tables = set(inspect(db.engine).get_table_names())
        expected = {
            "users",
            "patient_profiles",
            "doctor_profiles",
            "bp_readings",
            "doctor_access",
            "doctor_notes",
            "reports",
            "audit_logs",
        }
        assert expected.issubset(tables)

        client = app.test_client()
        resp = client.get("/api/health")
        assert resp.status_code == 200
        payload = resp.get_json()
        assert payload["success"] is True
        assert payload["error"] is None
        assert payload["data"]["status"] == "ok"
        assert payload["data"]["database"] == "connected"
        assert payload["data"]["algorithm_version"] == "1.0"

        # 404 returns structured JSON envelope, not HTML traceback
        missing = client.get("/api/does-not-exist")
        assert missing.status_code == 404
        err_json = missing.get_json()
        assert err_json["success"] is False
        assert err_json["error"]["code"] == "not_found"

        # Landing page serves cleanly
        home = client.get("/")
        assert home.status_code == 200
        assert b"BP Trend Analyzer" in home.data


def test_ai_engine_validation_rules() -> None:
    sys_v, dia_v, pulse_v, ts = validate_reading_payload(122, 78, 70, "2026-11-10T08:30:00Z")
    assert (sys_v, dia_v, pulse_v) == (122, 78, 70)
    assert ts.tzinfo is None

    with pytest.raises(ReadingValidationError):
        validate_reading_payload(80, 95, 70, "2026-11-10T08:30:00Z")

    with pytest.raises(ReadingValidationError):
        validate_reading_payload(120, 80, 70, "not-a-timestamp")

    with pytest.raises(ReadingValidationError):
        validate_reading_payload(400, 80, 70, "2026-11-10T08:30:00Z")


def test_ai_engine_contract_insufficient_and_increasing_and_crisis() -> None:
    base = datetime(2026, 11, 1, 8, 0)

    # Insufficient data (<5 readings)
    short_records = [
        {"id": i, "recorded_at": base + timedelta(days=i), "systolic": 120, "diastolic": 78, "pulse": 70}
        for i in range(3)
    ]
    short_res = build_analysis_contract(short_records, "2026-11-01", "2026-11-30")
    assert short_res["data_sufficiency"] == "insufficient"
    assert short_res["systolic"]["trend"] == "insufficient data"
    assert short_res["algorithm_version"] == "1.0"

    # Sufficient rising series (diastolic flat at 76) + middle crisis spike
    rising_records = [
        {
            "id": i,
            "recorded_at": base + timedelta(days=i * 2),
            "systolic": 116 + i * 2,
            "diastolic": 76,
            "pulse": 72,
        }
        for i in range(10)
    ]
    rising_records.append(
        {
            "id": 99,
            "recorded_at": base + timedelta(days=9),
            "systolic": 186,
            "diastolic": 122,
            "pulse": 95,
        }
    )
    res = build_analysis_contract(rising_records, "2026-11-01", "2026-11-30")
    assert res["data_sufficiency"] == "sufficient"
    assert res["systolic"]["trend"] == "increasing"
    assert res["diastolic"]["trend"] == "stable"
    assert res["has_crisis"] is True
    assert res["anomaly_count"] >= 1
    assert "URGENT" in res["safety_notice"]
