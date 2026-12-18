"""Phase 8 tests: CSV import, sample datasets, 3D/SVG frontend assets, and Groq AI chat/fallback."""

from __future__ import annotations

import io
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from backend.app import create_app
from backend.extensions import db
from backend.utils.auth import reset_rate_limits


@pytest.fixture()
def app_ctx():
    reset_rate_limits()
    app = create_app("testing")
    app.config["GROQ_API_KEY"] = ""  # Default deterministic offline mode for unit tests
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def _patient_client(app):
    client = app.test_client()
    csrf = {"X-CSRFToken": client.get("/api/auth/csrf").get_json()["data"]["csrf_token"]}
    assert (
        client.post(
            "/api/auth/register",
            json={"name": "Demo Tester", "email": "tester@example.com", "password": "Password123!"},
            headers=csrf,
        ).status_code
        == 201
    )
    login_r = client.post(
        "/api/auth/login",
        json={"email": "tester@example.com", "password": "Password123!"},
        headers=csrf,
    )
    return client, {"X-CSRFToken": login_r.get_json()["data"]["csrf_token"]}


def test_samples_catalog_loader_and_csv_import(app_ctx) -> None:
    client, headers = _patient_client(app_ctx)

    # All 4 sample datasets listed
    catalog = client.get("/api/bp/samples").get_json()["data"]["samples"]
    keys = [s["key"] for s in catalog]
    assert keys == ["sample_csv", "gradual_rise", "stable", "crisis"]

    # Load bundled sample_bp_data.csv
    res_csv = client.post(
        "/api/bp/readings/load-sample",
        json={"sample_key": "sample_csv", "replace_existing": True},
        headers=headers,
    )
    assert res_csv.status_code == 201
    assert res_csv.get_json()["data"]["imported_count"] == 166

    # Load crisis scenario -> summary detects crisis
    res_crisis = client.post(
        "/api/bp/readings/load-sample",
        json={"sample_key": "crisis", "replace_existing": True},
        headers=headers,
    )
    assert res_crisis.status_code == 201
    summary = client.get("/api/analysis/summary").get_json()["data"]
    assert summary["has_crisis"] is True

    # Download sample CSV works
    dl = client.get("/api/bp/samples/download")
    assert dl.status_code == 200
    assert b"systolic" in dl.data

    # Multipart CSV upload (valid rows + 1 bad row)
    csv_payload = (
        b"timestamp,systolic,diastolic,pulse,notes\n"
        b"2026-12-01 08:00:00,121,79,70,Clean row\n"
        b"2026-12-02 08:00:00,70,95,70,Invalid SBP<=DBP\n"
    )
    up = client.post(
        "/api/bp/readings/import",
        data={"file": (io.BytesIO(csv_payload), "upload.csv")},
        content_type="multipart/form-data",
        headers=headers,
    )
    assert up.status_code == 201
    up_data = up.get_json()["data"]
    assert up_data["imported_count"] == 1
    assert len(up_data["warnings"]) == 1

    # Bad CSV rejected with 400
    bad_up = client.post(
        "/api/bp/readings/import",
        data={"file": (io.BytesIO(b"col1,col2\n1,2\n"), "bad.csv")},
        content_type="multipart/form-data",
        headers=headers,
    )
    assert bad_up.status_code == 400


def test_ai_chat_fallback_and_mocked_groq(app_ctx) -> None:
    client, headers = _patient_client(app_ctx)
    client.post(
        "/api/bp/readings/load-sample",
        json={"sample_key": "gradual_rise", "replace_existing": True},
        headers=headers,
    )

    # Deterministic fallback when GROQ_API_KEY is empty
    fb = client.post(
        "/api/analysis/ai-chat",
        json={"question": "Why were spikes flagged?"},
        headers=headers,
    )
    assert fb.status_code == 200
    fb_data = fb.get_json()["data"]
    assert fb_data["provider"] == "deterministic_fallback"
    assert "Anomaly check" in fb_data["answer"]

    # Mocked Groq response when GROQ_API_KEY is configured
    app_ctx.config["GROQ_API_KEY"] = "test-groq-key"
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "choices": [{"message": {"content": "Your systolic average shows a mild upward trend."}}]
    }
    with patch("backend.services.groq_ai_service.requests.post", return_value=mock_resp) as mocked:
        ai_r = client.post(
            "/api/analysis/ai-chat",
            json={"question": "Summarize my trend"},
            headers=headers,
        )
        assert ai_r.status_code == 200
        ai_data = ai_r.get_json()["data"]
        assert ai_data["provider"] == "groq"
        assert "upward trend" in ai_data["answer"]
        mocked.assert_called_once()


def test_frontend_3d_svg_assets_and_no_secret_leak(app_ctx) -> None:
    client = app_ctx.test_client()
    for path in ("/index.html", "/login.html", "/patient-dashboard.html", "/js/scene3d.js"):
        r = client.get(path)
        assert r.status_code == 200

    # Ensure API key is never exposed in frontend, backend, or gh_pages source files
    root = Path(__file__).resolve().parent.parent
    for folder in ("frontend", "backend", "ai_engine", "gh_pages"):
        for file_path in (root / folder).rglob("*"):
            if file_path.is_file():
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                assert "gsk_" not in content, f"Secret key found in {file_path}"

    # Verify GitHub Pages static bundle exists and uses relative paths
    gh_html = (root / "gh_pages" / "index.html").read_text(encoding="utf-8")
    assert "./css/styles.css" in gh_html
    assert "./js/bp_engine.js" in gh_html
    assert "./js/scene3d.js" in gh_html
    assert (root / "gh_pages" / "data" / "sample_bp_data.csv").is_file()

    # Verify Vercel entrypoint imports cleanly and serves /api/health
    from api.index import app as vercel_app

    vc = vercel_app.test_client()
    assert vc.get("/api/health").status_code == 200
