"""Phase 2 tests: Patient BP reading CRUD, validation, ownership, filtering, and soft delete."""

from __future__ import annotations

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.models import AuditLog, BPReading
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


def _register_and_login(app, email: str, role: str = "patient", license_no: str = "MCI-101") -> tuple:
    client = app.test_client()
    csrf_resp = client.get("/api/auth/csrf")
    headers = {"X-CSRFToken": csrf_resp.get_json()["data"]["csrf_token"]}

    reg_payload = {"name": email.split("@")[0].title(), "email": email, "password": "Password123!", "role": role}
    if role == "doctor":
        reg_payload["license_number"] = license_no
    r = client.post("/api/auth/register", json=reg_payload, headers=headers)
    assert r.status_code == 201

    login_r = client.post(
        "/api/auth/login",
        json={"email": email, "password": "Password123!"},
        headers=headers,
    )
    assert login_r.status_code == 200
    rotated = {"X-CSRFToken": login_r.get_json()["data"]["csrf_token"]}
    return client, rotated


def test_tc03_tc04_create_validate_and_duplicate_safeguard(app_ctx) -> None:
    client, headers = _register_and_login(app_ctx, "patient1@example.com")

    # TC-03: valid submission
    ok = client.post(
        "/api/bp/readings",
        json={
            "systolic": 124,
            "diastolic": 79,
            "pulse": 71,
            "recorded_at": "2026-11-10T08:30:00Z",
            "notes": "Morning rest",
        },
        headers=headers,
    )
    assert ok.status_code == 201
    reading = ok.get_json()["data"]["reading"]
    assert reading["bp_category"] == "Elevated"
    assert reading["created_at"] is not None
    assert reading["updated_at"] is not None

    # Duplicate safeguard within 2 minutes -> 409
    dup = client.post(
        "/api/bp/readings",
        json={
            "systolic": 124,
            "diastolic": 79,
            "pulse": 71,
            "recorded_at": "2026-11-10T08:31:00Z",
        },
        headers=headers,
    )
    assert dup.status_code == 409

    # TC-04: malformed / impossible / missing inputs -> 400
    for bad_payload in (
        {"systolic": 80, "diastolic": 90, "pulse": 70, "recorded_at": "2026-11-10T09:00:00Z"},
        {"systolic": 450, "diastolic": 80, "pulse": 70, "recorded_at": "2026-11-10T09:00:00Z"},
        {"systolic": "abc", "diastolic": 80, "pulse": 70, "recorded_at": "2026-11-10T09:00:00Z"},
        {"systolic": 120, "diastolic": 80, "pulse": 70, "recorded_at": "bad-date"},
    ):
        bad = client.post("/api/bp/readings", json=bad_payload, headers=headers)
        assert bad.status_code == 400


def test_tc05_ownership_and_role_enforcement(app_ctx) -> None:
    p1, h1 = _register_and_login(app_ctx, "owner@example.com")
    p2, h2 = _register_and_login(app_ctx, "other@example.com")
    doc, hdoc = _register_and_login(app_ctx, "doc@example.com", role="doctor")

    created = p1.post(
        "/api/bp/readings",
        json={"systolic": 135, "diastolic": 85, "pulse": 74, "recorded_at": "2026-11-12T10:00:00Z"},
        headers=h1,
    )
    assert created.status_code == 201
    rid = created.get_json()["data"]["reading"]["id"]

    # TC-05: Patient 2 cannot read, update, or delete Patient 1's reading
    assert p2.get(f"/api/bp/readings/{rid}").status_code == 403
    assert p2.put(f"/api/bp/readings/{rid}", json={"systolic": 120}, headers=h2).status_code == 403
    assert p2.delete(f"/api/bp/readings/{rid}", headers=h2).status_code == 403

    # Doctor cannot create or list via patient BP endpoints
    assert doc.get("/api/bp/readings").status_code == 403
    assert (
        doc.post(
            "/api/bp/readings",
            json={"systolic": 120, "diastolic": 80, "pulse": 70, "recorded_at": "2026-11-12T10:00:00Z"},
            headers=hdoc,
        ).status_code
        == 403
    )


def test_tc06_filter_sort_edit_and_soft_delete(app_ctx) -> None:
    client, headers = _register_and_login(app_ctx, "hist@example.com")

    samples = [
        ("2026-11-01T08:00:00Z", 118, 76, 68),
        ("2026-11-10T20:00:00Z", 132, 84, 75),
        ("2026-11-20T08:00:00Z", 144, 92, 80),
    ]
    ids = []
    for ts, s, d, p in samples:
        r = client.post(
            "/api/bp/readings",
            json={"recorded_at": ts, "systolic": s, "diastolic": d, "pulse": p},
            headers=headers,
        )
        assert r.status_code == 201
        ids.append(r.get_json()["data"]["reading"]["id"])

    # Date filter Nov 5 .. Nov 15 returns only the middle reading
    filtered = client.get("/api/bp/readings?start=2026-11-05&end=2026-11-15")
    assert filtered.status_code == 200
    rows = filtered.get_json()["data"]["readings"]
    assert len(rows) == 1
    assert rows[0]["systolic"] == 132

    # Sort ascending
    asc = client.get("/api/bp/readings?sort=recorded_asc").get_json()["data"]["readings"]
    assert [r["systolic"] for r in asc] == [118, 132, 144]

    # Edit first reading (created_at stays unchanged, updated_at updates)
    upd = client.put(
        f"/api/bp/readings/{ids[0]}",
        json={"systolic": 121, "notes": "Corrected"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.get_json()["data"]["reading"]["systolic"] == 121
    assert upd.get_json()["data"]["reading"]["notes"] == "Corrected"

    # Soft delete second reading -> disappears from list & returns 404 thereafter
    dele = client.delete(f"/api/bp/readings/{ids[1]}", headers=headers)
    assert dele.status_code == 200
    assert client.get(f"/api/bp/readings/{ids[1]}").status_code == 404
    remaining = client.get("/api/bp/readings").get_json()["data"]["readings"]
    assert len(remaining) == 2

    # Verify DB retained row with deleted_at set
    row_db = db.session.get(BPReading, ids[1])
    assert row_db is not None and row_db.deleted_at is not None

    # Verify audit logs recorded actions without copying BP numbers
    bp_logs = AuditLog.query.filter(AuditLog.resource_type == "bp_reading").all()
    assert len(bp_logs) == 5  # 3 creates + 1 update + 1 delete
    for log in bp_logs:
        assert "121" not in str(log.metadata_json)
        assert "144" not in str(log.metadata_json)

    # Frontend pages served cleanly
    assert client.get("/bp-entry.html").status_code == 200
    assert client.get("/history.html").status_code == 200
