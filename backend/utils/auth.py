"""Password hashing, CSRF protection, rate limiting, and server-side RBAC decorators."""

from __future__ import annotations

from collections import defaultdict, deque
from functools import wraps
import secrets
import time
from typing import Callable

import bcrypt
from flask import current_app, g, request, session

from backend.models import DoctorProfile, User
from backend.utils.responses import api_error


# Simple sliding-window rate limiter keyed by (bucket, ip)
_RATE_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear rate-limit buckets (used by automated tests)."""
    _RATE_BUCKETS.clear()


def is_rate_limited(bucket: str, key: str, max_attempts: int, window_seconds: int) -> bool:
    """Return True if `key` exceeded `max_attempts` within `window_seconds`."""
    now = time.monotonic()
    q = _RATE_BUCKETS[(bucket, key)]
    while q and (now - q[0]) > window_seconds:
        q.popleft()
    return len(q) >= max_attempts


def record_rate_hit(bucket: str, key: str) -> None:
    _RATE_BUCKETS[(bucket, key)].append(time.monotonic())


def clear_rate_hits(bucket: str, key: str) -> None:
    _RATE_BUCKETS.pop((bucket, key), None)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Constant-time verification of a password against its bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def ensure_csrf_token() -> str:
    """Return the active session CSRF token, creating one if absent."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def validate_csrf_request() -> bool:
    """Verify the X-CSRFToken header matches the session token."""
    if not current_app.config.get("CSRF_ENABLED", True):
        return True
    session_token = session.get("csrf_token")
    header_token = request.headers.get("X-CSRFToken", "")
    if not session_token or not header_token:
        return False
    return secrets.compare_digest(session_token, header_token)


def login_required(fn: Callable) -> Callable:
    """Authenticate session user from DB and verify active account status."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            return api_error("Authentication required.", status_code=401, code="unauthorized")

        user = User.query.filter_by(id=user_id).first()
        if user is None:
            session.clear()
            return api_error("Authentication required.", status_code=401, code="unauthorized")

        if user.status != "active":
            session.clear()
            return api_error("Account is suspended.", status_code=403, code="account_suspended")

        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def roles_required(*allowed_roles: str) -> Callable:
    """Enforce server-side role authorization after authentication."""

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if g.current_user.role not in allowed_roles:
                return api_error(
                    "You do not have permission to perform this action.",
                    status_code=403,
                    code="forbidden",
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def verified_doctor_required(fn: Callable) -> Callable:
    """Require an authenticated doctor whose verification_status == 'verified'."""

    @wraps(fn)
    @roles_required("doctor")
    def wrapper(*args, **kwargs):
        profile = DoctorProfile.query.filter_by(user_id=g.current_user.id).first()
        if profile is None or profile.verification_status != "verified":
            return api_error(
                "Doctor account must be verified by an administrator before accessing patient records.",
                status_code=403,
                code="doctor_unverified",
            )
        g.doctor_profile = profile
        return fn(*args, **kwargs)

    return wrapper
