"""Flask application factory and Phase 0 healthcheck / error handlers."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, request, send_from_directory
from sqlalchemy import inspect, text

from backend.config import CONFIG_MAP, INSTANCE_DIR, IS_VERCEL
from backend.extensions import db
from backend.routes.admin import admin_bp
from backend.routes.analysis import analysis_bp
from backend.routes.auth import auth_bp
from backend.routes.bp_readings import bp_readings_bp
from backend.routes.doctor import doctor_bp
from backend.routes.reports import reports_bp
from backend.utils.auth import validate_csrf_request
from backend.utils.responses import api_error, api_success


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


def create_app(config_name: str | None = None) -> Flask:
    """Create and configure the Flask REST application."""
    selected = config_name or os.getenv("APP_CONFIG", "production" if IS_VERCEL else "development")
    config_cls = CONFIG_MAP.get(selected, CONFIG_MAP["development"])

    if not IS_VERCEL:
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIR),
        static_url_path="",
    )
    app.config.from_object(config_cls)

    db.init_app(app)

    # Ensure models are imported before create_all / migrations
    import backend.models  # noqa: F401

    app._db_ready = False

    def ensure_sqlite_seeded() -> None:
        if app._db_ready or app.config.get("TESTING"):
            return
        uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
        if uri.startswith("sqlite:///"):
            if not inspect(db.engine).has_table("users"):
                db.create_all()
                from database.seed_demo import seed_demo_data

                seed_demo_data()
        app._db_ready = True

    app.register_blueprint(auth_bp)
    app.register_blueprint(bp_readings_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(doctor_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)

    @app.before_request
    def prepare_and_enforce_csrf():
        ensure_sqlite_seeded()
        if request.path.startswith("/api/") and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            if not validate_csrf_request():
                return api_error(
                    "Invalid or missing CSRF token.",
                    status_code=403,
                    code="csrf_invalid",
                )
        return None

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.get("/")
    def serve_index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/api/health")
    def healthcheck():
        try:
            db.session.execute(text("SELECT 1"))
            db_status = "connected"
        except Exception:
            return api_error(
                "Database connection failed.",
                status_code=503,
                code="database_unavailable",
            )

        rules = app.config["ANALYSIS_RULES"]
        return api_success(
            data={
                "status": "ok",
                "database": db_status,
                "algorithm_version": rules.algorithm_version,
            },
            message="Service healthy",
        )

    @app.errorhandler(400)
    def handle_400(_err):
        return api_error("Invalid request.", status_code=400, code="bad_request")

    @app.errorhandler(401)
    def handle_401(_err):
        return api_error("Authentication required.", status_code=401, code="unauthorized")

    @app.errorhandler(403)
    def handle_403(_err):
        return api_error("Access denied.", status_code=403, code="forbidden")

    @app.errorhandler(404)
    def handle_404(_err):
        return api_error("Resource not found.", status_code=404, code="not_found")

    @app.errorhandler(405)
    def handle_405(_err):
        return api_error("Method not allowed.", status_code=405, code="method_not_allowed")

    @app.errorhandler(500)
    def handle_500(_err):
        return api_error(
            "An internal server error occurred.",
            status_code=500,
            code="internal_error",
        )

    return app


if __name__ == "__main__":
    application = create_app()
    with application.app_context():
        db.create_all()
    application.run(host="127.0.0.1", port=5000, debug=True)
