"""Phase 5 tests: Doctor consent, revocation, doctor verification, notes, and admin privacy boundaries."""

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


def _create_client_and_login(app, email: str, role: str = "patient", license_no: str = "MCI-100"):
    client = app.test_client()
    csrf = {"X-CSRFToken": client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]}
    if role == "admin":
        admin = User(
            name="Admin User",
            email=email,
            password_hash=hash_password("Password123!"),
            role="admin",
            status="active",
        )
        db.session.add(admin)
        db.session.commit()
    else:
        payload = {"name": email.split("@")[0].title(), "email": email, "password": "Password123!", "role": role}
        if role == "doctor":
            payload["license_number"] = license_no
        assert client.post("/api/auth/register", json=payload, headers=csrf).status_code == 201

    login_r = client.post("/api/auth/login", json={"email": email, "password": "Password123!"}, headers=csrf)
    assert login_r.status_code == 200
    data = login_r.get_json()["data"]
    return client, {"X-CSRFToken": data["csrf_token"]}, data["user"]["id"]


def test_tc11_tc12_tc13_tc15_consent_revocation_verification_and_admin_privacy(app_ctx) -> None:
    p1, hp1, p1_id = _create_client_and_login(app_ctx, "patient_a@example.com", role="patient")
    p2, hp2, p2_id = _create_client_and_login(app_ctx, "patient_b@example.com", role="patient")
    doc, hdoc, doc_id = _create_client_and_login(app_ctx, "dr_sharma@example.com", role="doctor", license_no="MCI-888")
    admin, hadmin, _ = _create_client_and_login(app_ctx, "admin@example.com", role="admin")

    # Seed BP readings for Patient A
    base = datetime(2026, 11, 1, 8, 0)
    for i in range(6):
        r = p1.post(
            "/api/bp/readings",
            json={
                "systolic": 122 + i * 2,
                "diastolic": 78,
                "pulse": 72,
                "recorded_at": (base + timedelta(days=i * 2)).isoformat() + "Z",
            },
            headers=hp1,
        )
        assert r.status_code == 201

    # TC-13: Pending (unverified) doctor is blocked from doctor portal routes
    assert doc.get("/api/doctor/patients").status_code == 403
    assert doc.get(f"/api/doctor/patients/{p1_id}/readings").status_code == 403

    # Patient cannot grant access to an unverified doctor
    bad_grant = p1.post("/api/doctor/access", json={"doctor_id": doc_id}, headers=hp1)
    assert bad_grant.status_code == 400

    # Admin verifies the doctor
    ver = admin.patch(
        f"/api/admin/doctors/{doc_id}/verification",
        json={"verification_status": "verified"},
        headers=hadmin,
    )
    assert ver.status_code == 200
    assert ver.get_json()["data"]["user"]["doctor_profile"]["verification_status"] == "verified"

    # TC-11: Verified doctor still cannot open unshared patient's records
    assert doc.get("/api/doctor/patients").get_json()["data"]["patients"] == []
    assert doc.get(f"/api/doctor/patients/{p1_id}/readings").status_code == 403
    assert doc.get(f"/api/doctor/patients/{p1_id}/analysis").status_code == 403
    assert doc.post("/api/doctor/notes", json={"patient_id": p1_id, "note": "Unauthorized"}, headers=hdoc).status_code == 403

    # Patient A grants access to verified doctor
    grant = p1.post("/api/doctor/access", json={"doctor_email": "dr_sharma@example.com"}, headers=hp1)
    assert grant.status_code == 201
    access_id = grant.get_json()["data"]["access"]["id"]

    # Duplicate active grant -> 409
    assert p1.post("/api/doctor/access", json={"doctor_id": doc_id}, headers=hp1).status_code == 409

    # Doctor sees Patient A (and NOT Patient B)
    pts = doc.get("/api/doctor/patients").get_json()["data"]["patients"]
    assert [p["patient_id"] for p in pts] == [p1_id]
    assert doc.get(f"/api/doctor/patients/{p2_id}/readings").status_code == 403

    # Doctor can review readings, analysis, and add observation
    assert doc.get(f"/api/doctor/patients/{p1_id}/readings").get_json()["data"]["count"] == 6
    doc_analysis = doc.get(f"/api/doctor/patients/{p1_id}/analysis").get_json()["data"]
    assert doc_analysis["summary"]["readings_count"] == 6

    note_res = doc.post(
        "/api/doctor/notes",
        json={"patient_id": p1_id, "note": "Mild upward trend; continue home monitoring twice daily."},
        headers=hdoc,
    )
    assert note_res.status_code == 201

    # Patient A sees the doctor's observation
    p_notes = p1.get("/api/patient/doctor-notes").get_json()["data"]["notes"]
    assert len(p_notes) == 1
    assert "twice daily" in p_notes[0]["note"]

    # Patient B cannot revoke Patient A's grant
    assert p2.delete(f"/api/doctor/access/{access_id}", headers=hp2).status_code == 403

    # TC-12: Patient A revokes access -> subsequent doctor requests immediately denied
    rev = p1.delete(f"/api/doctor/access/{access_id}", headers=hp1)
    assert rev.status_code == 200
    assert rev.get_json()["data"]["access"]["permission_status"] == "revoked"

    assert doc.get("/api/doctor/patients").get_json()["data"]["patients"] == []
    assert doc.get(f"/api/doctor/patients/{p1_id}/readings").status_code == 403
    assert doc.get(f"/api/doctor/patients/{p1_id}/analysis").status_code == 403
    assert doc.get(f"/api/doctor/patients/{p1_id}/notes").status_code == 403
    assert doc.post("/api/doctor/notes", json={"patient_id": p1_id, "note": "After revoke"}, headers=hdoc).status_code == 403

    # Re-granting consent works cleanly without UNIQUE constraint collision
    regrant = p1.post("/api/doctor/access", json={"doctor_id": doc_id}, headers=hp1)
    assert regrant.status_code == 201
    assert doc.get(f"/api/doctor/patients/{p1_id}/readings").status_code == 200

    # TC-15: Admin can view operational stats, manage user status & audit logs, but CANNOT view private BP data
    stats = admin.get("/api/admin/stats").get_json()["data"]
    assert stats["patients_count"] == 2
    assert stats["verified_doctors_count"] == 1
    assert stats["active_consents_count"] == 1

    assert admin.get("/api/bp/readings").status_code == 403
    assert admin.get("/api/analysis/summary").status_code == 403
    assert admin.get("/api/doctor/patients").status_code == 403
    assert admin.get(f"/api/doctor/patients/{p1_id}/readings").status_code == 403

    # Admin can suspend Patient B and inspect audit logs
    susp = admin.patch(f"/api/admin/users/{p2_id}/status", json={"status": "suspended"}, headers=hadmin)
    assert susp.status_code == 200
    assert p2.get("/api/bp/readings").status_code == 403
    assert len(admin.get("/api/admin/audit-logs").get_json()["data"]["audit_logs"]) >= 5

    # Frontend pages served cleanly
    for page in ("/doctor-access.html", "/doctor-dashboard.html", "/admin-dashboard.html"):
        assert admin.get(page).status_code == 200
