"""Authentication, session, CSRF, and current-user endpoints (PRD Section 10)."""

from __future__ import annotations

import re

from flask import Blueprint, current_app, g, request, session

from backend.extensions import db
from backend.models import DoctorProfile, PatientProfile, User
from backend.services.audit_service import record_audit_event
from backend.utils.auth import (
    clear_rate_hits,
    ensure_csrf_token,
    hash_password,
    is_rate_limited,
    login_required,
    record_rate_hit,
    verify_password,
)
from backend.utils.responses import api_error, api_success


auth_bp = Blueprint("auth", __name__)

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SELF_REGISTER_ROLES = {"patient", "doctor"}


def serialize_user(user: User) -> dict:
    """Serialize user without exposing password_hash or internal secrets."""
    payload: dict = {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "created_at": user.created_at.isoformat() + "Z" if user.created_at else None,
    }
    if user.role == "patient":
        profile = PatientProfile.query.filter_by(user_id=user.id).first()
        if profile:
            payload["patient_profile"] = {
                "target_systolic": profile.target_systolic,
                "target_diastolic": profile.target_diastolic,
                "sex": profile.sex,
            }
    elif user.role == "doctor":
        profile = DoctorProfile.query.filter_by(user_id=user.id).first()
        if profile:
            payload["doctor_profile"] = {
                "license_number": profile.license_number,
                "specialization": profile.specialization,
                "clinic_name": profile.clinic_name,
                "verification_status": profile.verification_status,
            }
    return payload


@auth_bp.get("/api/auth/csrf")
def get_csrf_token():
    token = ensure_csrf_token()
    return api_success(data={"csrf_token": token}, message="CSRF token ready")


@auth_bp.post("/api/auth/register")
def register():
    body = request.get_json(silent=True) or {}
    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))
    role = str(body.get("role", "patient")).strip().lower()

    if len(name) < 2 or len(name) > 120:
        return api_error("Name must be between 2 and 120 characters.", status_code=400, code="validation_error")

    if not EMAIL_REGEX.match(email) or len(email) > 255:
        return api_error("Please provide a valid email address.", status_code=400, code="validation_error")

    if len(password) < 8:
        return api_error(
            "Password must be at least 8 characters long.",
            status_code=400,
            code="validation_error",
        )

    if role not in SELF_REGISTER_ROLES:
        return api_error(
            "Self-registration is only permitted for 'patient' or 'doctor' accounts.",
            status_code=403,
            code="role_not_allowed",
        )

    if role == "doctor":
        license_number = str(body.get("license_number", "")).strip()
        if len(license_number) < 3:
            return api_error(
                "Medical license number is required for doctor registration.",
                status_code=400,
                code="validation_error",
            )
    else:
        license_number = ""

    if User.query.filter_by(email=email).first() is not None:
        return api_error(
            "An account with this email already exists.",
            status_code=409,
            code="email_exists",
        )

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        status="active",
    )
    db.session.add(user)
    db.session.flush()  # Populate user.id inside transaction

    if role == "patient":
        db.session.add(PatientProfile(user_id=user.id))
    else:
        db.session.add(
            DoctorProfile(
                user_id=user.id,
                license_number=license_number[:80],
                specialization=str(body.get("specialization", "")).strip()[:120] or None,
                clinic_name=str(body.get("clinic_name", "")).strip()[:160] or None,
                verification_status="pending",
            )
        )

    db.session.commit()
    record_audit_event(
        action="user.register",
        resource_type="user",
        resource_id=user.id,
        metadata={"role": role},
        actor_id=user.id,
    )

    return api_success(
        data={"user": serialize_user(user)},
        message="Account registered successfully.",
        status_code=201,
    )


@auth_bp.post("/api/auth/login")
def login():
    client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    max_attempts = current_app.config.get("LOGIN_RATE_LIMIT_MAX", 10)
    window_sec = current_app.config.get("LOGIN_RATE_LIMIT_WINDOW_SEC", 60)

    if is_rate_limited("login", client_ip, max_attempts=max_attempts, window_seconds=window_sec):
        return api_error(
            "Too many login attempts. Please wait a minute and try again.",
            status_code=429,
            code="rate_limited",
        )

    body = request.get_json(silent=True) or {}
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if not email or not password:
        return api_error("Email and password are required.", status_code=400, code="validation_error")

    user = User.query.filter_by(email=email).first()
    if user is None or not verify_password(password, user.password_hash):
        record_rate_hit("login", client_ip)
        record_audit_event(
            action="auth.login_failed",
            resource_type="user",
            resource_id=user.id if user else None,
            metadata={"email": email},
            actor_id=user.id if user else None,
        )
        return api_error("Invalid email or password.", status_code=401, code="invalid_credentials")

    if user.status != "active":
        return api_error("Account is suspended.", status_code=403, code="account_suspended")

    clear_rate_hits("login", client_ip)

    # Rotate CSRF token on login while establishing session
    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role
    csrf_token = ensure_csrf_token()

    record_audit_event(
        action="auth.login_success",
        resource_type="user",
        resource_id=user.id,
        metadata={"role": user.role},
        actor_id=user.id,
    )

    return api_success(
        data={
            "user": serialize_user(user),
            "csrf_token": csrf_token,
        },
        message="Signed in successfully.",
    )


@auth_bp.post("/api/auth/logout")
@login_required
def logout():
    uid = g.current_user.id
    record_audit_event(
        action="auth.logout",
        resource_type="user",
        resource_id=uid,
        actor_id=uid,
    )
    session.clear()
    return api_success(data={}, message="Signed out successfully.")


@auth_bp.get("/api/users/me")
@login_required
def get_current_user():
    return api_success(
        data={"user": serialize_user(g.current_user)},
        message="Profile loaded.",
    )
