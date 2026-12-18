"""Phase 6 tests: PDF report generation with embedded chart, consent gating, and history."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import User
from backend.utils.auth import hash_password, reset_rate_limits


@pytest.fixture()
def app_ctx():
    reset_rate_limits()
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _setup_user(app, email: str, role: str = "patient", license_no: str = "MCI-901"):
    client = app.test_client()
    csrf = {"X-CSRFToken": client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]}
    if role == "admin":
        db.session.add(
            User(
                name="Admin",
                email=email,
                password_hash=hash_password("Password123!"),
                role="admin",
                status="active",
            )
        )
        db.session.commit()
    else:
        payload = {"name": email.split("@")[0].title(), "email": email, "password": "Password123!", "role": role}
        if role == "doctor":
            payload["license_number"] = license_no
        assert client.post("/api/auth/register", json=payload, headers=csrf).status_code == 201

    login_r = client.post("/api/auth/login", json={"email": email, "password": "Password123!"}, headers=csrf)
    data = login_r.get_json()["data"]
    return client, {"X-CSRFToken": data["csrf_token"]}, data["user"]["id"]


def test_tc14_pdf_report_with_embedded_chart_and_access_controls(app_ctx) -> None:
    p_client, hp, p_id = _setup_user(app_ctx, "rep_patient@example.com", role="patient")
    doc_client, hdoc, doc_id = _setup_user(app_ctx, "rep_doc@example.com", role="doctor")
    admin_client, hadmin, _ = _setup_user(app_ctx, "rep_admin@example.com", role="admin")

    # Seed 7 readings across November
    base = datetime(2026, 11, 1, 8, 0)
    for i in range(7):
        r = p_client.post(
            "/api/bp/readings",
            json={
                "systolic": 120 + i * 2,
                "diastolic": 78 + (i % 2),
                "pulse": 70 + i,
                "recorded_at": (base + timedelta(days=i * 3)).isoformat() + "Z",
                "notes": "Report test",
            },
            headers=hp,
        )
        assert r.status_code == 201

    # Verify doctor via admin, then grant consent & add a doctor note
    assert (
        admin_client.patch(
            f"/api/admin/doctors/{doc_id}/verification",
            json={"verification_status": "verified"},
            headers=hadmin,
        ).status_code
        == 200
    )

    # Unconsented doctor cannot download patient PDF
    assert doc_client.get(f"/api/reports?patient_id={p_id}").status_code == 403

    assert p_client.post("/api/doctor/access", json={"doctor_id": doc_id}, headers=hp).status_code == 201
    assert (
        doc_client.post(
            "/api/doctor/notes",
            json={"patient_id": p_id, "note": "Keep monitoring morning values."},
            headers=hdoc,
        ).status_code
        == 201
    )

    # TC-14: Patient generates date-filtered PDF report
    pdf_resp = p_client.get("/api/reports?start=2026-11-01&end=2026-11-30")
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
    assert pdf_resp.data.startswith(b"%PDF")
    assert len(pdf_resp.data) > 3_500  # Valid PDF with embedded vector trend chart

    # Report history metadata recorded
    hist = p_client.get("/api/reports/history").get_json()["data"]["reports"]
    assert len(hist) == 1
    assert hist[0]["period_start"] == "2026-11-01"
    assert hist[0]["period_end"] == "2026-11-30"

    # /api/reports/monthly alias also works cleanly
    monthly = p_client.get("/api/reports/monthly?start=2026-11-01&end=2026-11-30")
    assert monthly.status_code == 200
    assert monthly.data.startswith(b"%PDF")

    # Authorized doctor can download patient PDF
    doc_pdf = doc_client.get(f"/api/reports?patient_id={p_id}&start=2026-11-01&end=2026-11-30")
    assert doc_pdf.status_code == 200
    assert doc_pdf.data.startswith(b"%PDF")

    # Admin strictly blocked from patient reports
    assert admin_client.get("/api/reports").status_code == 403

    # Invalid date rejected with 400
    assert p_client.get("/api/reports?start=invalid-date").status_code == 400

    # reports.html served cleanly
    assert p_client.get("/reports.html").status_code == 200
