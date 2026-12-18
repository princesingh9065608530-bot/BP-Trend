"""Standardized API response envelope matching PRD Section 10.1."""

from __future__ import annotations

from typing import Any

from flask import Response, jsonify


def api_success(
    data: Any = None,
    message: str = "Request completed",
    status_code: int = 200,
) -> tuple[Response, int]:
    return (
        jsonify(
            {
                "success": True,
                "data": data if data is not None else {},
                "message": message,
                "error": None,
            }
        ),
        status_code,
    )


def api_error(
    message: str,
    status_code: int = 400,
    code: str = "bad_request",
    details: Any = None,
) -> tuple[Response, int]:
    return (
        jsonify(
            {
                "success": False,
                "data": None,
                "message": message,
                "error": {
                    "code": code,
                    "details": details,
                },
            }
        ),
        status_code,
    )
