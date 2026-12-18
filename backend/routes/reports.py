"""PDF report generation and report history endpoints (PRD Section 10)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io

from flask import Blueprint, g, request, send_file

from ai_engine.preprocessing import ReadingValidationError
from backend.models import ReportRecord
from backend.routes.doctor import _require_active_consent
from backend.services.audit_service import record_audit_event
from backend.services.report_service import generate_patient_pdf_report
from backend.utils.auth import roles_required, verified_doctor_required
from backend.utils.responses import api_error, api_success


reports_bp = Blueprint("reports", __name__)


def _stream_pdf(pdf_bytes: bytes, file_name: str):
    resp = send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=file_name,
    )
    resp.headers["Cache-Control"] = "no-store"
    return resp


@reports_bp.get("/api/reports")
@roles_required("patient", "doctor")
def download_period_report():
    """Stream a date-filtered PDF report for the patient (or an authorized verified doctor)."""
    start = request.args.get("start") or None
    end = request.args.get("end") or None

    if g.current_user.role == "patient":
        target_patient_id = g.current_user.id
    else:
        # Verified doctor check + active consent check
        from backend.models import DoctorProfile

        prof = DoctorProfile.query.filter_by(user_id=g.current_user.id).first()
        if prof is None or prof.verification_status != "verified":
            return api_error("Doctor verification required.", status_code=403, code="doctor_unverified")

        raw_pid = request.args.get("patient_id")
        try:
            target_patient_id = int(raw_pid)
        except (TypeError, ValueError):
            return api_error("Valid patient_id query parameter is required.", status_code=400, code="validation_error")

        _, err = _require_active_consent(g.current_user.id, target_patient_id)
        if err is not None:
            return err

    try:
        pdf_bytes, file_name = generate_patient_pdf_report(
            target_patient_id,
            start=start,
            end=end,
            record_metadata=(g.current_user.role == "patient"),
        )
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    record_audit_event(
        action="report.generate",
        resource_type="report",
        resource_id=target_patient_id,
        metadata={"start": start, "end": end},
    )
    return _stream_pdf(pdf_bytes, file_name)


@reports_bp.get("/api/reports/monthly")
@roles_required("patient")
def download_monthly_report():
    """PRD Section 10 convenience alias: defaults to the last 30 days if dates are omitted."""
    today = datetime.now(timezone.utc).date()
    start = request.args.get("start") or (today - timedelta(days=30)).isoformat()
    end = request.args.get("end") or today.isoformat()
    try:
        pdf_bytes, file_name = generate_patient_pdf_report(g.current_user.id, start=start, end=end)
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    record_audit_event(
        action="report.generate_monthly",
        resource_type="report",
        resource_id=g.current_user.id,
        metadata={"start": start, "end": end},
    )
    return _stream_pdf(pdf_bytes, file_name)


@reports_bp.get("/api/reports/history")
@roles_required("patient")
def list_report_history():
    rows = (
        ReportRecord.query.filter_by(user_id=g.current_user.id)
        .order_by(ReportRecord.created_at.desc(), ReportRecord.id.desc())
        .limit(30)
        .all()
    )
    items = [
        {
            "id": r.id,
            "period_start": r.period_start.isoformat(),
            "period_end": r.period_end.isoformat(),
            "file_name": r.file_name,
            "created_at": r.created_at.isoformat() + "Z" if r.created_at else None,
        }
        for r in rows
    ]
    return api_success(data={"reports": items}, message="Report history retrieved.")
