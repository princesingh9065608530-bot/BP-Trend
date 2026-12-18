"""Administrator account management, doctor verification, and operational audit routes."""

from __future__ import annotations

from flask import Blueprint, g, request

from backend.extensions import db
from backend.models import AuditLog, DoctorAccess, DoctorProfile, User, utc_now
from backend.routes.auth import serialize_user
from backend.services.audit_service import record_audit_event
from backend.utils.auth import roles_required
from backend.utils.responses import api_error, api_success


admin_bp = Blueprint("admin", __name__)


@admin_bp.get("/api/admin/stats")
@roles_required("admin")
def admin_operational_stats():
    """Return aggregate operational counts with zero identifiable patient BP records."""
    return api_success(
        data={
            "total_users": User.query.count(),
            "patients_count": User.query.filter_by(role="patient").count(),
            "doctors_count": User.query.filter_by(role="doctor").count(),
            "pending_doctors_count": DoctorProfile.query.filter_by(verification_status="pending").count(),
            "verified_doctors_count": DoctorProfile.query.filter_by(verification_status="verified").count(),
            "active_consents_count": DoctorAccess.query.filter_by(permission_status="active").count(),
        },
        message="Operational statistics retrieved.",
    )


@admin_bp.get("/api/admin/users")
@roles_required("admin")
def admin_list_users():
    role_filter = request.args.get("role")
    query = User.query.order_by(User.created_at.desc(), User.id.desc())
    if role_filter in {"patient", "doctor", "admin"}:
        query = query.filter_by(role=role_filter)

    users = query.limit(200).all()
    return api_success(
        data={"users": [serialize_user(u) for u in users]},
        message="Users retrieved.",
    )


@admin_bp.patch("/api/admin/users/<int:user_id>/status")
@roles_required("admin")
def admin_update_user_status(user_id: int):
    body = request.get_json(silent=True) or {}
    new_status = str(body.get("status", "")).strip().lower()
    if new_status not in {"active", "suspended"}:
        return api_error("Status must be 'active' or 'suspended'.", status_code=400, code="validation_error")

    if user_id == g.current_user.id and new_status == "suspended":
        return api_error("Administrators cannot suspend their own account.", status_code=400, code="invalid_operation")

    target = db.session.get(User, user_id)
    if target is None:
        return api_error("User not found.", status_code=404, code="not_found")

    target.status = new_status
    target.updated_at = utc_now()
    db.session.commit()

    record_audit_event(
        action="admin.user_status_update",
        resource_type="user",
        resource_id=target.id,
        metadata={"new_status": new_status},
    )
    return api_success(
        data={"user": serialize_user(target)},
        message=f"User account set to {new_status}.",
    )


@admin_bp.patch("/api/admin/doctors/<int:doctor_user_id>/verification")
@roles_required("admin")
def admin_verify_doctor(doctor_user_id: int):
    body = request.get_json(silent=True) or {}
    decision = str(body.get("verification_status", "")).strip().lower()
    if decision not in {"verified", "rejected", "pending"}:
        return api_error(
            "verification_status must be 'verified', 'rejected', or 'pending'.",
            status_code=400,
            code="validation_error",
        )

    doctor_user = User.query.filter_by(id=doctor_user_id, role="doctor").first()
    if doctor_user is None:
        return api_error("Doctor account not found.", status_code=404, code="not_found")

    profile = DoctorProfile.query.filter_by(user_id=doctor_user.id).first()
    if profile is None:
        return api_error("Doctor profile missing.", status_code=404, code="not_found")

    profile.verification_status = decision
    profile.verified_by = g.current_user.id
    profile.verified_at = utc_now() if decision == "verified" else None
    profile.updated_at = utc_now()
    db.session.commit()

    record_audit_event(
        action="admin.doctor_verification",
        resource_type="doctor_profile",
        resource_id=doctor_user.id,
        metadata={"verification_status": decision},
    )
    return api_success(
        data={"user": serialize_user(doctor_user)},
        message=f"Doctor verification updated to '{decision}'.",
    )


@admin_bp.get("/api/admin/audit-logs")
@roles_required("admin")
def admin_list_audit_logs():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(100).all()
    items = [
        {
            "id": log.id,
            "actor_id": log.actor_id,
            "action": log.action,
            "resource_type": log.resource_type,
            "resource_id": log.resource_id,
            "metadata": log.metadata_json,
            "ip_address": log.ip_address,
            "created_at": log.created_at.isoformat() + "Z" if log.created_at else None,
        }
        for log in logs
    ]
    return api_success(data={"audit_logs": items}, message="Audit logs retrieved.")
