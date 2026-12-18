"""Patient consent management and verified-doctor clinical review endpoints (PRD Section 10)."""

from __future__ import annotations

from flask import Blueprint, g, request

from backend.extensions import db
from backend.models import BPReading, DoctorAccess, DoctorNote, DoctorProfile, User, utc_now
from backend.services.analysis_service import (
    get_patient_anomalies,
    get_patient_summary,
    get_patient_trends,
)
from backend.services.audit_service import record_audit_event
from backend.services.bp_service import list_readings, serialize_reading
from backend.utils.auth import roles_required, verified_doctor_required
from backend.utils.responses import api_error, api_success


doctor_bp = Blueprint("doctor", __name__)


def _require_active_consent(doctor_id: int, patient_id: int) -> tuple[DoctorAccess | None, tuple | None]:
    """Re-verify active patient consent on every doctor request (PRD Section 11.2)."""
    patient = User.query.filter_by(id=patient_id, role="patient", status="active").first()
    if patient is None:
        return None, api_error("Patient not found.", status_code=404, code="not_found")

    access = DoctorAccess.query.filter_by(
        doctor_id=doctor_id,
        patient_id=patient_id,
        permission_status="active",
    ).first()
    if access is None:
        return None, api_error(
            "Patient consent is required to access this record.",
            status_code=403,
            code="consent_required",
        )
    return access, None


def _serialize_access(grant: DoctorAccess) -> dict:
    doc = db.session.get(User, grant.doctor_id)
    doc_prof = DoctorProfile.query.filter_by(user_id=grant.doctor_id).first()
    return {
        "id": grant.id,
        "patient_id": grant.patient_id,
        "doctor_id": grant.doctor_id,
        "doctor_name": doc.name if doc else "Unknown Doctor",
        "doctor_email": doc.email if doc else "",
        "specialization": doc_prof.specialization if doc_prof else None,
        "clinic_name": doc_prof.clinic_name if doc_prof else None,
        "permission_status": grant.permission_status,
        "granted_at": grant.granted_at.isoformat() + "Z" if grant.granted_at else None,
        "revoked_at": grant.revoked_at.isoformat() + "Z" if grant.revoked_at else None,
    }


def _serialize_note(note: DoctorNote) -> dict:
    doc = db.session.get(User, note.doctor_id)
    return {
        "id": note.id,
        "doctor_id": note.doctor_id,
        "doctor_name": doc.name if doc else "Doctor",
        "patient_id": note.patient_id,
        "note": note.note,
        "created_at": note.created_at.isoformat() + "Z" if note.created_at else None,
    }


# -------------------- Patient Consent & Observation Views --------------------

@doctor_bp.get("/api/doctor/verified")
@roles_required("patient")
def list_verified_doctors():
    """List verified, active doctors so patients can grant consent safely."""
    rows = (
        db.session.query(User, DoctorProfile)
        .join(DoctorProfile, DoctorProfile.user_id == User.id)
        .filter(
            User.role == "doctor",
            User.status == "active",
            DoctorProfile.verification_status == "verified",
        )
        .order_by(User.name.asc())
        .all()
    )
    doctors = [
        {
            "doctor_id": u.id,
            "name": u.name,
            "email": u.email,
            "specialization": dp.specialization,
            "clinic_name": dp.clinic_name,
        }
        for u, dp in rows
    ]
    return api_success(data={"doctors": doctors}, message="Verified doctors retrieved.")


@doctor_bp.get("/api/doctor/access")
@roles_required("patient")
def list_patient_consents():
    grants = (
        DoctorAccess.query.filter_by(patient_id=g.current_user.id)
        .order_by(DoctorAccess.created_at.desc(), DoctorAccess.id.desc())
        .all()
    )
    return api_success(
        data={"access_grants": [_serialize_access(gr) for gr in grants]},
        message="Doctor access history retrieved.",
    )


@doctor_bp.post("/api/doctor/access")
@roles_required("patient")
def grant_doctor_access():
    body = request.get_json(silent=True) or {}
    doctor_id = body.get("doctor_id")
    doctor_email = str(body.get("doctor_email", "")).strip().lower()

    doctor_user: User | None = None
    if doctor_id is not None:
        try:
            did = int(doctor_id)
            doctor_user = User.query.filter_by(id=did, role="doctor", status="active").first()
        except (TypeError, ValueError):
            return api_error("Invalid doctor_id.", status_code=400, code="validation_error")
    elif doctor_email:
        doctor_user = User.query.filter_by(email=doctor_email, role="doctor", status="active").first()
    else:
        return api_error(
            "Provide either doctor_id or doctor_email to grant access.",
            status_code=400,
            code="validation_error",
        )

    if doctor_user is None:
        return api_error("Verified doctor account not found.", status_code=404, code="not_found")

    profile = DoctorProfile.query.filter_by(user_id=doctor_user.id).first()
    if profile is None or profile.verification_status != "verified":
        return api_error(
            "Access can only be granted to administrator-verified doctors.",
            status_code=400,
            code="doctor_not_verified",
        )

    existing = DoctorAccess.query.filter_by(
        patient_id=g.current_user.id,
        doctor_id=doctor_user.id,
        permission_status="active",
    ).first()
    if existing is not None:
        return api_error(
            "This doctor already has active access to your records.",
            status_code=409,
            code="already_authorized",
        )

    grant = DoctorAccess(
        patient_id=g.current_user.id,
        doctor_id=doctor_user.id,
        permission_status="active",
        granted_at=utc_now(),
    )
    db.session.add(grant)
    db.session.commit()

    record_audit_event(
        action="doctor_access.grant",
        resource_type="doctor_access",
        resource_id=grant.id,
        metadata={"doctor_id": doctor_user.id},
    )
    return api_success(
        data={"access": _serialize_access(grant)},
        message="Doctor access granted.",
        status_code=201,
    )


@doctor_bp.delete("/api/doctor/access/<int:access_id>")
@roles_required("patient")
def revoke_doctor_access(access_id: int):
    grant = DoctorAccess.query.filter_by(id=access_id).first()
    if grant is None:
        return api_error("Access record not found.", status_code=404, code="not_found")
    if grant.patient_id != g.current_user.id:
        return api_error("You do not have permission to revoke this grant.", status_code=403, code="forbidden")

    if grant.permission_status == "revoked":
        return api_success(data={"access": _serialize_access(grant)}, message="Access was already revoked.")

    grant.permission_status = "revoked"
    grant.revoked_at = utc_now()
    grant.updated_at = utc_now()
    db.session.commit()

    record_audit_event(
        action="doctor_access.revoke",
        resource_type="doctor_access",
        resource_id=grant.id,
        metadata={"doctor_id": grant.doctor_id},
    )
    return api_success(
        data={"access": _serialize_access(grant)},
        message="Doctor access revoked immediately.",
    )


@doctor_bp.get("/api/patient/doctor-notes")
@roles_required("patient")
def patient_view_doctor_notes():
    notes = (
        DoctorNote.query.filter_by(patient_id=g.current_user.id)
        .order_by(DoctorNote.created_at.desc(), DoctorNote.id.desc())
        .all()
    )
    return api_success(
        data={"notes": [_serialize_note(n) for n in notes]},
        message="Doctor observations retrieved.",
    )


# -------------------- Verified Doctor Review Endpoints --------------------

@doctor_bp.get("/api/doctor/patients")
@verified_doctor_required
def list_authorized_patients():
    grants = (
        DoctorAccess.query.filter_by(
            doctor_id=g.current_user.id,
            permission_status="active",
        )
        .order_by(DoctorAccess.granted_at.desc())
        .all()
    )
    patients: list[dict] = []
    for grant in grants:
        patient = User.query.filter_by(id=grant.patient_id, role="patient", status="active").first()
        if patient is None:
            continue
        cnt = BPReading.query.filter(
            BPReading.user_id == patient.id,
            BPReading.deleted_at.is_(None),
        ).count()
        latest = (
            BPReading.query.filter(
                BPReading.user_id == patient.id,
                BPReading.deleted_at.is_(None),
            )
            .order_by(BPReading.recorded_at.desc())
            .first()
        )
        patients.append(
            {
                "patient_id": patient.id,
                "name": patient.name,
                "email": patient.email,
                "granted_at": grant.granted_at.isoformat() + "Z" if grant.granted_at else None,
                "readings_count": cnt,
                "latest_recorded_at": (
                    latest.recorded_at.isoformat() + "Z" if latest and latest.recorded_at else None
                ),
            }
        )

    return api_success(data={"patients": patients}, message="Authorized patients retrieved.")


@doctor_bp.get("/api/doctor/patients/<int:patient_id>/readings")
@verified_doctor_required
def doctor_get_patient_readings(patient_id: int):
    _, err = _require_active_consent(g.current_user.id, patient_id)
    if err is not None:
        return err

    start = request.args.get("start")
    end = request.args.get("end")
    readings = list_readings(patient_id, start=start, end=end, sort="recorded_desc", limit=200)
    return api_success(
        data={"readings": [serialize_reading(r) for r in readings], "count": len(readings)},
        message="Authorized patient readings retrieved.",
    )


@doctor_bp.get("/api/doctor/patients/<int:patient_id>/analysis")
@verified_doctor_required
def doctor_get_patient_analysis(patient_id: int):
    _, err = _require_active_consent(g.current_user.id, patient_id)
    if err is not None:
        return err

    start = request.args.get("start")
    end = request.args.get("end")
    summary = get_patient_summary(patient_id, start=start, end=end)
    trends = get_patient_trends(patient_id, start=start, end=end)
    anomalies = get_patient_anomalies(patient_id, start=start, end=end)
    return api_success(
        data={"summary": summary, "trends": trends, "anomalies": anomalies},
        message="Authorized patient analysis retrieved.",
    )


@doctor_bp.get("/api/doctor/patients/<int:patient_id>/notes")
@verified_doctor_required
def doctor_get_patient_notes(patient_id: int):
    _, err = _require_active_consent(g.current_user.id, patient_id)
    if err is not None:
        return err

    notes = (
        DoctorNote.query.filter_by(patient_id=patient_id)
        .order_by(DoctorNote.created_at.desc(), DoctorNote.id.desc())
        .all()
    )
    return api_success(
        data={"notes": [_serialize_note(n) for n in notes]},
        message="Doctor observations retrieved.",
    )


@doctor_bp.post("/api/doctor/notes")
@verified_doctor_required
def doctor_add_note():
    body = request.get_json(silent=True) or {}
    raw_patient_id = body.get("patient_id")
    note_text = str(body.get("note", "")).strip()

    try:
        patient_id = int(raw_patient_id)
    except (TypeError, ValueError):
        return api_error("Valid patient_id is required.", status_code=400, code="validation_error")

    if len(note_text) < 3 or len(note_text) > 2000:
        return api_error(
            "Observation note must be between 3 and 2000 characters.",
            status_code=400,
            code="validation_error",
        )

    _, err = _require_active_consent(g.current_user.id, patient_id)
    if err is not None:
        return err

    note = DoctorNote(
        doctor_id=g.current_user.id,
        patient_id=patient_id,
        note=note_text,
    )
    db.session.add(note)
    db.session.commit()

    record_audit_event(
        action="doctor_note.create",
        resource_type="doctor_note",
        resource_id=note.id,
        metadata={"patient_id": patient_id},
    )
    return api_success(
        data={"note": _serialize_note(note)},
        message="Observation saved.",
        status_code=201,
    )
