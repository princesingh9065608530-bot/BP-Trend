"""Phase 4 tests: Patient dashboard assets and end-to-end Chart.js payload contract."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.utils.auth import reset_rate_limits


@pytest.fixture()
def app_ctx():
    reset_rate_limits()
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def test_patient_dashboard_assets_and_api_bundle(app_ctx) -> None:
    client = app_ctx.test_client()

    # Static assets served cleanly
    for path in ("/patient-dashboard.html", "/js/patient_dashboard.js", "/js/api.js", "/css/styles.css"):
        r = client.get(path)
        assert r.status_code == 200

    dash_html = client.get("/patient-dashboard.html").data.decode("utf-8")
    assert "bpTrendChart" in dash_html
    assert "pulseChart" in dash_html
    assert "categoryChart" in dash_html
    assert "Educational Safety Notice" in dash_html

    # Register & login patient
    csrf = {"X-CSRFToken": client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]}
    assert (
        client.post(
            "/api/auth/register",
            json={"name": "Priya Nair", "email": "priya@example.com", "password": "Password123!"},
            headers=csrf,
        ).status_code
        == 201
    )
    login_r = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "Password123!"},
        headers=csrf,
    )
    headers = {"X-CSRFToken": login_r.get_json()["data"]["csrf_token"]}

    # Seed 8 readings over 14 days
    base = datetime(2026, 11, 1, 8, 0)
    for i in range(8):
        res = client.post(
            "/api/bp/readings",
            json={
                "systolic": 118 + i * 2,
                "diastolic": 76 + (i % 3),
                "pulse": 70 + i,
                "recorded_at": (base + timedelta(days=i * 2)).isoformat() + "Z",
                "notes": f"Day {i + 1}",
            },
            headers=headers,
        )
        assert res.status_code == 201

    # Verify the 4 endpoints consumed by patient_dashboard.js
    summary = client.get("/api/analysis/summary").get_json()["data"]
    trends = client.get("/api/analysis/trends?window=7").get_json()["data"]
    anomalies = client.get("/api/analysis/anomalies").get_json()["data"]
    recent = client.get("/api/bp/readings?limit=5&sort=recorded_desc").get_json()["data"]

    assert summary["readings_count"] == 8
    assert summary["data_sufficiency"] == "sufficient"
    assert "explanation" in summary and "safety_notice" in summary
    assert len(trends["series"]) == 8
    assert all("sys_ma" in pt and "dia_ma" in pt and "pulse_ma" in pt for pt in trends["series"])
    assert "anomalies" in anomalies
    assert len(recent["readings"]) == 5
