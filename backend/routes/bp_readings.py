"""Patient BP reading CRUD endpoints (PRD Section 10)."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, g, request, send_file

from ai_engine.preprocessing import ReadingValidationError
from backend.config import BASE_DIR
from backend.models import BPReading
from backend.services.audit_service import record_audit_event
from backend.services.bp_service import (
    SAMPLE_CATALOG,
    CSVImportError,
    DuplicateReadingError,
    create_reading,
    import_csv_readings,
    list_readings,
    load_sample_dataset,
    serialize_reading,
    soft_delete_reading,
    update_reading,
)
from backend.utils.auth import roles_required
from backend.utils.responses import api_error, api_success


bp_readings_bp = Blueprint("bp_readings", __name__)


def _get_owned_reading(reading_id: int) -> tuple[BPReading | None, tuple | None]:
    """Fetch an active reading and verify ownership server-side."""
    reading = BPReading.query.filter_by(id=reading_id).first()
    if reading is None or reading.deleted_at is not None:
        return None, api_error("Reading not found.", status_code=404, code="not_found")
    if reading.user_id != g.current_user.id:
        return None, api_error(
            "You do not have permission to access this reading.",
            status_code=403,
            code="forbidden",
        )
    return reading, None


@bp_readings_bp.post("/api/bp/readings")
@roles_required("patient")
def create_bp_reading():
    body = request.get_json(silent=True) or {}
    try:
        reading = create_reading(g.current_user.id, body)
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")
    except DuplicateReadingError as exc:
        return api_error(str(exc), status_code=409, code="duplicate_reading")

    record_audit_event(
        action="bp.create",
        resource_type="bp_reading",
        resource_id=reading.id,
        metadata={"source": reading.source},
    )
    return api_success(
        data={"reading": serialize_reading(reading)},
        message="Blood pressure reading recorded.",
        status_code=201,
    )


@bp_readings_bp.get("/api/bp/readings")
@roles_required("patient")
def get_bp_readings():
    start = request.args.get("start")
    end = request.args.get("end")
    sort = request.args.get("sort", "recorded_desc")
    raw_limit = request.args.get("limit", "200")
    try:
        limit = int(raw_limit)
    except ValueError:
        return api_error("Invalid limit parameter.", status_code=400, code="validation_error")

    try:
        readings = list_readings(
            g.current_user.id,
            start=start,
            end=end,
            sort=sort,
            limit=limit,
        )
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    return api_success(
        data={
            "readings": [serialize_reading(r) for r in readings],
            "count": len(readings),
        },
        message="Readings retrieved.",
    )


@bp_readings_bp.get("/api/bp/readings/<int:reading_id>")
@roles_required("patient")
def get_single_bp_reading(reading_id: int):
    reading, err = _get_owned_reading(reading_id)
    if err is not None:
        return err
    return api_success(data={"reading": serialize_reading(reading)}, message="Reading loaded.")


@bp_readings_bp.put("/api/bp/readings/<int:reading_id>")
@roles_required("patient")
def put_bp_reading(reading_id: int):
    reading, err = _get_owned_reading(reading_id)
    if err is not None:
        return err

    body = request.get_json(silent=True) or {}
    try:
        updated = update_reading(reading, body)
    except ReadingValidationError as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    record_audit_event(
        action="bp.update",
        resource_type="bp_reading",
        resource_id=updated.id,
    )
    return api_success(
        data={"reading": serialize_reading(updated)},
        message="Blood pressure reading updated.",
    )


@bp_readings_bp.delete("/api/bp/readings/<int:reading_id>")
@roles_required("patient")
def delete_bp_reading(reading_id: int):
    reading, err = _get_owned_reading(reading_id)
    if err is not None:
        return err

    soft_delete_reading(reading)
    record_audit_event(
        action="bp.delete",
        resource_type="bp_reading",
        resource_id=reading_id,
    )
    return api_success(data={"deleted_id": reading_id}, message="Reading deleted.")


@bp_readings_bp.post("/api/bp/readings/import")
@roles_required("patient")
def import_bp_csv_endpoint():
    """Upload a CSV file (multipart `file` or JSON `csv_text`) and import valid readings."""
    raw_bytes: bytes | None = None
    if "file" in request.files:
        uploaded = request.files["file"]
        raw_bytes = uploaded.read()
    else:
        body = request.get_json(silent=True) or {}
        csv_text = body.get("csv_text")
        if isinstance(csv_text, str):
            raw_bytes = csv_text.encode("utf-8")

    if raw_bytes is None:
        return api_error(
            "Please select a CSV file to upload.",
            status_code=400,
            code="validation_error",
        )

    try:
        result = import_csv_readings(g.current_user.id, raw_bytes)
    except CSVImportError as exc:
        return api_error(str(exc), status_code=400, code="csv_validation_error")

    record_audit_event(
        action="bp.csv_import",
        resource_type="bp_reading",
        metadata={"imported_count": result["imported_count"]},
    )
    return api_success(
        data=result,
        message=f"Imported {result['imported_count']} reading(s).",
        status_code=201,
    )


@bp_readings_bp.get("/api/bp/samples")
@roles_required("patient")
def list_sample_datasets():
    return api_success(data={"samples": SAMPLE_CATALOG}, message="Sample datasets retrieved.")


@bp_readings_bp.post("/api/bp/readings/load-sample")
@roles_required("patient")
def load_sample_dataset_endpoint():
    body = request.get_json(silent=True) or {}
    sample_key = str(body.get("sample_key", "sample_csv")).strip()
    replace_existing = bool(body.get("replace_existing", True))

    try:
        result = load_sample_dataset(
            g.current_user.id,
            sample_key=sample_key,
            replace_existing=replace_existing,
        )
    except (ValueError, CSVImportError) as exc:
        return api_error(str(exc), status_code=400, code="validation_error")

    record_audit_event(
        action="bp.load_sample",
        resource_type="bp_reading",
        metadata={"sample_key": sample_key, "imported_count": result["imported_count"]},
    )
    return api_success(
        data=result,
        message=f"Loaded sample dataset ({result['imported_count']} readings).",
        status_code=201,
    )


@bp_readings_bp.get("/api/bp/samples/download")
@roles_required("patient")
def download_sample_csv():
    csv_path = Path(BASE_DIR) / "data" / "sample_bp_data.csv"
    if not csv_path.is_file():
        return api_error("Sample CSV file not found.", status_code=404, code="not_found")
    return send_file(
        csv_path,
        mimetype="text/csv",
        as_attachment=True,
        download_name="sample_bp_data.csv",
    )
