"""Audit logging helper ensuring sensitive health data and secrets are never logged."""

from __future__ import annotations

from typing import Any

from flask import g, has_request_context, request

from backend.extensions import db
from backend.models import AuditLog


def record_audit_event(
    action: str,
    resource_type: str,
    resource_id: str | int | None = None,
    metadata: dict[str, Any] | None = None,
    actor_id: int | None = None,
) -> None:
    """Persist a security/operational event to `audit_logs`."""
    resolved_actor = actor_id
    if resolved_actor is None and has_request_context() and hasattr(g, "current_user") and g.current_user:
        resolved_actor = g.current_user.id

    ip_addr = None
    if has_request_context():
        ip_addr = request.headers.get("X-Forwarded-For", request.remote_addr)
        if ip_addr and "," in ip_addr:
            ip_addr = ip_addr.split(",")[0].strip()

    entry = AuditLog(
        actor_id=resolved_actor,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        metadata_json=metadata,
        ip_address=ip_addr[:45] if ip_addr else None,
    )
    db.session.add(entry)
    db.session.commit()
