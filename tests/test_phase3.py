"""Phase 3 tests: Analysis summary, trend labels, moving average series, anomalies, and safety notices."""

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


def _create_user_client(app, email: str, role: str = "patient"):
    client = app.test_client()
    csrf = {"X-CSRFToken": client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]}
    payload = {"name": "Test User", "email": email, "password": "Password123!", "role": role}
    if role == "doctor":
        payload["license_number"] = "MCI-7788"
    assert client.post("/api/auth/register", json=payload, headers=csrf).status_code == 201
    login_r = client.post("/api/auth/login", json={"email": email, "password": "Password123!"}, headers=csrf)
    assert login_r.status_code == 200
    headers = {"X-CSRFToken": login_r.get_json()["data"]["csrf_token"]}
    return client, headers


def _seed_readings(client, headers, items: list[tuple[datetime, int, int, int]]) -> None:
    for dt, sys_v, dia_v, pulse_v in items:
        res = client.post(
            "/api/bp/readings",
            json={
                "systolic": sys_v,
                "diastolic": dia_v,
                "pulse": pulse_v,
                "recorded_at": dt.isoformat() + "Z",
            },
            headers=headers,
        )
        assert res.status_code == 201


def test_tc09_insufficient_data_states(app_ctx) -> None:
    client, headers = _create_user_client(app_ctx, "empty@example.com")

    # 0 readings
    empty_sum = client.get("/api/analysis/summary").get_json()["data"]
    assert empty_sum["readings_count"] == 0
    assert empty_sum["data_sufficiency"] == "insufficient"
    assert "No blood pressure readings" in empty_sum["explanation"]

    # 3 readings (<5)
    base = datetime(2026, 11, 1, 8, 0)
    _seed_readings(
        client,
        headers,
        [
            (base, 120, 78, 70),
            (base + timedelta(days=1), 122, 80, 72),
            (base + timedelta(days=2), 124, 79, 71),
        ],
    )
    short_sum = client.get("/api/analysis/summary").get_json()["data"]
    assert short_sum["readings_count"] == 3
    assert short_sum["data_sufficiency"] == "insufficient"
    assert short_sum["systolic"]["trend"] == "insufficient data"

    short_trends = client.get("/api/analysis/trends?window=5").get_json()["data"]
    assert short_trends["data_sufficiency"] == "insufficient"
    assert short_trends["moving_average_sufficiency"] == "insufficient"
    assert len(short_trends["series"]) == 3


def test_tc07_tc08_tc10_summary_trends_and_anomalies(app_ctx) -> None:
    client, headers = _create_user_client(app_ctx, "trend@example.com")
    base = datetime(2026, 11, 1, 8, 0)

    # 10 readings over 18 days: systolic rising steadily, diastolic stable around 78, plus 1 crisis spike in middle
    rows = []
    for i in range(10):
        rows.append((base + timedelta(days=i * 2), 116 + i * 2, 78, 70))
    rows.append((base + timedelta(days=9), 186, 122, 96))  # Hypertensive Crisis spike
    _seed_readings(client, headers, rows)

    summary_resp = client.get("/api/analysis/summary?start=2026-11-01&end=2026-11-30")
    assert summary_resp.status_code == 200
    data = summary_resp.get_json()["data"]

    # TC-07: Exact independent math check
    expected_sys_mean = round((sum(116 + i * 2 for i in range(10)) + 186) / 11, 1)
    expected_dia_mean = round((78 * 10 + 122) / 11, 1)
    assert data["readings_count"] == 11
    assert data["systolic"]["average"] == expected_sys_mean
    assert data["diastolic"]["average"] == expected_dia_mean
    assert data["systolic"]["max"] == 186
    assert data["diastolic"]["min"] == 78
    assert data["category_distribution"]["Hypertensive Crisis"] == 1

    # TC-08: Trend classification
    assert data["data_sufficiency"] == "sufficient"
    assert data["systolic"]["trend"] == "increasing"
    assert data["diastolic"]["trend"] == "stable"
    assert data["algorithm_version"] == "1.0"

    # TC-10: Explanation reflects calculated values + safety notice triggers on crisis
    assert "11 readings" in data["explanation"]
    assert "increasing" in data["explanation"]
    assert data["has_crisis"] is True
    assert "URGENT" in data["safety_notice"]

    # Trends endpoint returns moving-average series
    trends = client.get("/api/analysis/trends?window=4").get_json()["data"]
    assert trends["moving_average_sufficiency"] == "sufficient"
    assert len(trends["series"]) == 11
    assert "sys_ma" in trends["series"][0]

    # Anomalies endpoint flags crisis spike
    anomalies = client.get("/api/analysis/anomalies").get_json()["data"]
    assert anomalies["anomaly_count"] >= 1
    assert anomalies["has_crisis"] is True
    assert any(a["systolic"] == 186 for a in anomalies["anomalies"])


def test_decreasing_trend_and_endpoint_security(app_ctx) -> None:
    client, headers = _create_user_client(app_ctx, "drop@example.com")
    base = datetime(2026, 11, 1, 8, 0)
    rows = [(base + timedelta(days=i * 2), 144 - i * 3, 90 - i, 74) for i in range(7)]
    _seed_readings(client, headers, rows)

    res = client.get("/api/analysis/summary").get_json()["data"]
    assert res["systolic"]["trend"] == "decreasing"
    assert res["diastolic"]["trend"] == "decreasing"
    assert res["period_delta"]["systolic_delta"] < 0

    # Invalid parameters rejected with 400
    assert client.get("/api/analysis/summary?start=not-a-date").status_code == 400
    assert client.get("/api/analysis/trends?window=1").status_code == 400
    assert client.get("/api/analysis/trends?window=abc").status_code == 400

    # Doctor cannot call patient-only /api/analysis/* directly
    doc_client, _ = _create_user_client(app_ctx, "doc3@example.com", role="doctor")
    assert doc_client.get("/api/analysis/summary").status_code == 403
    assert doc_client.get("/api/analysis/trends").status_code == 403
    assert doc_client.get("/api/analysis/anomalies").status_code == 403
