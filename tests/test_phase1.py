"""Phase 1 tests: Registration, authentication, CSRF, rate limiting, RBAC, and audit logs."""

from __future__ import annotations

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import AuditLog, DoctorProfile, User
from backend.utils.auth import hash_password, reset_rate_limits, roles_required, verified_doctor_required
from backend.utils.responses import api_success


@pytest.fixture()
def auth_client():
    reset_rate_limits()
    app = create_app("testing")

    # Register temporary test-only protected routes to verify RBAC decorators directly
    @app.get("/api/_test/doctor-only")
    @verified_doctor_required
    def _doc_only():
        return api_success(data={"ok": True})

    @app.get("/api/_test/admin-only")
    @roles_required("admin")
    def _admin_only():
        return api_success(data={"ok": True})

    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _get_csrf(client) -> dict[str, str]:
    resp = client.get("/api/auth/csrf")
    token = resp.get_json()["data"]["csrf_token"]
    return {"X-CSRFToken": token}


def test_tc01_register_patient_and_doctor_and_blocks_admin_self_signup(auth_client) -> None:
    headers = _get_csrf(auth_client)

    # Patient registration succeeds
    resp = auth_client.post(
        "/api/auth/register",
        json={"name": "Asha Patel", "email": "asha@example.com", "password": "StrongPass123", "role": "patient"},
        headers=headers,
    )
    assert resp.status_code == 201
    user_data = resp.get_json()["data"]["user"]
    assert user_data["role"] == "patient"
    assert "password_hash" not in user_data

    # Duplicate email rejected (409)
    dup = auth_client.post(
        "/api/auth/register",
        json={"name": "Asha Clone", "email": "asha@example.com", "password": "StrongPass123"},
        headers=headers,
    )
    assert dup.status_code == 409

    # Self-registering as admin is forbidden (403)
    admin_try = auth_client.post(
        "/api/auth/register",
        json={"name": "Sneaky Admin", "email": "admin@example.com", "password": "StrongPass123", "role": "admin"},
        headers=headers,
    )
    assert admin_try.status_code == 403

    # Doctor registration requires license_number and defaults to pending
    doc_missing_lic = auth_client.post(
        "/api/auth/register",
        json={"name": "Dr. Mehta", "email": "mehta@example.com", "password": "StrongPass123", "role": "doctor"},
        headers=headers,
    )
    assert doc_missing_lic.status_code == 400

    doc_ok = auth_client.post(
        "/api/auth/register",
        json={
            "name": "Dr. Mehta",
            "email": "mehta@example.com",
            "password": "StrongPass123",
            "role": "doctor",
            "license_number": "MCI-99881",
        },
        headers=headers,
    )
    assert doc_ok.status_code == 201
    assert doc_ok.get_json()["data"]["user"]["doctor_profile"]["verification_status"] == "pending"


def test_tc02_login_logout_csrf_and_me(auth_client) -> None:
    headers = _get_csrf(auth_client)
    auth_client.post(
        "/api/auth/register",
        json={"name": "Rohan Verma", "email": "rohan@example.com", "password": "Password123!"},
        headers=headers,
    )

    # Unauthenticated /api/users/me -> 401
    assert auth_client.get("/api/users/me").status_code == 401

    # Wrong password -> 401
    bad_login = auth_client.post(
        "/api/auth/login",
        json={"email": "rohan@example.com", "password": "WrongPassword"},
        headers=headers,
    )
    assert bad_login.status_code == 401

    # Missing CSRF token -> 403
    no_csrf = auth_client.post(
        "/api/auth/login",
        json={"email": "rohan@example.com", "password": "Password123!"},
    )
    assert no_csrf.status_code == 403

    # Valid login succeeds and returns rotated csrf_token
    ok_login = auth_client.post(
        "/api/auth/login",
        json={"email": "rohan@example.com", "password": "Password123!"},
        headers=headers,
    )
    assert ok_login.status_code == 200
    rotated_csrf = ok_login.get_json()["data"]["csrf_token"]

    # /api/users/me succeeds cleanly
    me = auth_client.get("/api/users/me")
    assert me.status_code == 200
    assert me.get_json()["data"]["user"]["email"] == "rohan@example.com"

    # Patient blocked from doctor-only & admin-only routes (403)
    assert auth_client.get("/api/_test/doctor-only").status_code == 403
    assert auth_client.get("/api/_test/admin-only").status_code == 403

    # Logout without CSRF -> 403; with rotated CSRF -> 200
    assert auth_client.post("/api/auth/logout").status_code == 403
    out = auth_client.post("/api/auth/logout", headers={"X-CSRFToken": rotated_csrf})
    assert out.status_code == 200
    assert auth_client.get("/api/users/me").status_code == 401


def test_login_rate_limiting_and_unverified_doctor_gate(auth_client) -> None:
    headers = _get_csrf(auth_client)
    auth_client.post(
        "/api/auth/register",
        json={
            "name": "Dr. Rao",
            "email": "rao@example.com",
            "password": "DoctorPass123",
            "role": "doctor",
            "license_number": "NMC-5511",
        },
        headers=headers,
    )

    # Doctor logs in while pending -> blocked from verified_doctor_required
    login_res = auth_client.post(
        "/api/auth/login",
        json={"email": "rao@example.com", "password": "DoctorPass123"},
        headers=headers,
    )
    assert login_res.status_code == 200
    assert auth_client.get("/api/_test/doctor-only").status_code == 403

    # Verify doctor in DB -> now allowed
    doc_user = User.query.filter_by(email="rao@example.com").first()
    doc_profile = DoctorProfile.query.filter_by(user_id=doc_user.id).first()
    doc_profile.verification_status = "verified"
    db.session.commit()
    assert auth_client.get("/api/_test/doctor-only").status_code == 200

    # Rate limit after 10 failed attempts
    for _ in range(10):
        r = auth_client.post(
            "/api/auth/login",
            json={"email": "rao@example.com", "password": "Bad"},
            headers={"X-CSRFToken": login_res.get_json()["data"]["csrf_token"]},
        )
        assert r.status_code == 401

    limited = auth_client.post(
        "/api/auth/login",
        json={"email": "rao@example.com", "password": "Bad"},
        headers={"X-CSRFToken": login_res.get_json()["data"]["csrf_token"]},
    )
    assert limited.status_code == 429

    # Audit logs exist without storing plaintext password
    logs = AuditLog.query.all()
    assert len(logs) >= 3
    assert all("DoctorPass123" not in str(l.metadata_json) for l in logs)


def test_suspended_user_and_auth_pages_served(auth_client) -> None:
    admin = User(
        name="System Admin",
        email="sysadmin@example.com",
        password_hash=hash_password("AdminPass123"),
        role="admin",
        status="suspended",
    )
    db.session.add(admin)
    db.session.commit()

    headers = _get_csrf(auth_client)
    res = auth_client.post(
        "/api/auth/login",
        json={"email": "sysadmin@example.com", "password": "AdminPass123"},
        headers=headers,
    )
    assert res.status_code == 403

    for page in ("/login.html", "/register.html", "/patient-dashboard.html", "/doctor-dashboard.html", "/admin-dashboard.html"):
        assert auth_client.get(page).status_code == 200
