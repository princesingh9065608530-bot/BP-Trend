"""Phase 7 release-readiness tests: idempotent demo seed, security headers, and E2E roles."""

from __future__ import annotations

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.utils.auth import reset_rate_limits
from database.seed_demo import seed_demo_data


@pytest.fixture()
def seeded_client():
    reset_rate_limits()
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        first = seed_demo_data()
        second = seed_demo_data()  # Must be idempotent
        assert first["users"] == 4
        assert second["users"] == 4
        assert second["readings_added"] == 0
        assert second["total_patient_readings"] == 90
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def test_security_headers_and_seeded_e2e_workflows(seeded_client) -> None:
    health = seeded_client.get("/api/health")
    assert health.status_code == 200
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "SAMEORIGIN"

    # Method not allowed returns JSON envelope
    bad_method = seeded_client.post("/api/health")
    assert bad_method.status_code in (403, 405)

    # Seeded Patient logs in and retrieves summary + PDF
    csrf = {"X-CSRFToken": seeded_client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]}
    p_login = seeded_client.post(
        "/api/auth/login",
        json={"email": "asha@bpanalyzer.local", "password": "PatientDemo123!"},
        headers=csrf,
    )
    assert p_login.status_code == 200
    summary = seeded_client.get("/api/analysis/summary").get_json()["data"]
    assert summary["readings_count"] == 90
    assert summary["data_sufficiency"] == "sufficient"

    pdf_r = seeded_client.get("/api/reports")
    assert pdf_r.status_code == 200
    assert pdf_r.data.startswith(b"%PDF")

    # Logout and sign in as Verified Doctor
    p_csrf = {"X-CSRFToken": p_login.get_json()["data"]["csrf_token"]}
    assert seeded_client.post("/api/auth/logout", headers=p_csrf).status_code == 200

    d_login = seeded_client.post(
        "/api/auth/login",
        json={"email": "dr.mehta@bpanalyzer.local", "password": "DoctorDemo123!"},
        headers={"X-CSRFToken": seeded_client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]},
    )
    assert d_login.status_code == 200
    pts = seeded_client.get("/api/doctor/patients").get_json()["data"]["patients"]
    assert len(pts) == 1
    assert pts[0]["readings_count"] == 90
