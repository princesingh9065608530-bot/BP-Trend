"""Patient statistical, trend, and anomaly analysis endpoints (PRD Section 10)."""

from __future__ import annotations

from flask import Blueprint, g, request

from ai_engine.preprocessing import ReadingValidationError
from backend.services.analysis_service import (
    get_patient_ai_response,
    get_patient_anomalies,
    get_patient_summary,
    get_patient_trends,
)
from backend.utils.auth import roles_required
from backend.utils.responses import api_error, api_success


analysis_bp = Blueprint("analysis", __name__)


@analysis_bp.get("/api/analysis/summary")
@roles_required("patient")
def analysis_summary():
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        data = get_patient_summary(g.current_user.id, start=start, end=end)
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    return api_success(data=data, message="Analysis summary generated.")


@analysis_bp.get("/api/analysis/trends")
@roles_required("patient")
def analysis_trends():
    start = request.args.get("start")
    end = request.args.get("end")
    raw_window = request.args.get("window")
    window: int | None = None
    if raw_window is not None and raw_window != "":
        try:
            window = int(raw_window)
        except ValueError:
            return api_error("Window must be an integer.", status_code=400, code="validation_error")

    try:
        data = get_patient_trends(g.current_user.id, start=start, end=end, window=window)
    except (ReadingValidationError, ValueError) as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    return api_success(data=data, message="Trend analysis generated.")


@analysis_bp.get("/api/analysis/anomalies")
@roles_required("patient")
def analysis_anomalies():
    start = request.args.get("start")
    end = request.args.get("end")
    try:
        data = get_patient_anomalies(g.current_user.id, start=start, end=end)
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    return api_success(data=data, message="Anomaly check completed.")


@analysis_bp.post("/api/analysis/ai-chat")
@roles_required("patient")
def analysis_ai_chat():
    """Interactive AI trend summary and Q&A grounded in deterministic patient metrics."""
    body = request.get_json(silent=True) or {}
    question = body.get("question")
    start = body.get("start") or None
    end = body.get("end") or None
    history = body.get("history") if isinstance(body.get("history"), list) else None

    if question is not None and len(str(question)) > 600:
        return api_error("Question must be 600 characters or fewer.", status_code=400, code="validation_error")

    try:
        data = get_patient_ai_response(
            g.current_user.id,
            question=str(question).strip() if question else None,
            start=start,
            end=end,
            history=history,
        )
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    return api_success(data=data, message="AI summary generated.")
