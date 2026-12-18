"""Centralized application configuration and locked PRD v1.1 clinical/ML constants."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"
IS_VERCEL = os.getenv("VERCEL") == "1"
load_dotenv(BASE_DIR / ".env")


def _default_db_uri() -> str:
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        return env_url
    if IS_VERCEL:
        return "sqlite:////tmp/bp_trend_vercel.db"
    return f"sqlite:///{(INSTANCE_DIR / 'bp_trend_dev.db').as_posix()}"


@dataclass(frozen=True)
class AnalysisRules:
    """Deterministic thresholds documented for PRD Section 6 & Appendix B."""

    algorithm_version: str = "1.0"

    # Physiological validation bounds (Section 5.2)
    systolic_min: int = 50
    systolic_max: int = 300
    diastolic_min: int = 30
    diastolic_max: int = 200
    pulse_min: int = 30
    pulse_max: int = 240
    pulse_required: bool = True
    duplicate_window_minutes: int = 2

    # Trend & Moving Average thresholds (Sections 6.2 - 6.4)
    moving_average_window: int = 7
    min_readings_for_trend: int = 5
    min_span_days_for_trend: float = 3.0
    trend_slope_tolerance_per_week: float = 0.8

    # Anomaly & Safety rules (Sections 6.5 & 11.3)
    anomaly_z_threshold: float = 2.2
    isolation_forest_min_samples: int = 12
    isolation_forest_contamination: float = 0.06
    crisis_systolic_threshold: int = 180
    crisis_diastolic_threshold: int = 120


ANALYSIS_RULES = AnalysisRules()


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "bp-trend-analyzer-default-secret-key-change-me")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = (
        os.getenv("SESSION_COOKIE_SECURE", "true" if IS_VERCEL else "false").lower() == "true"
    )
    CSRF_ENABLED = True
    LOGIN_RATE_LIMIT_MAX = 10
    LOGIN_RATE_LIMIT_WINDOW_SEC = 60
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    JSON_SORT_KEYS = False
    ANALYSIS_RULES = ANALYSIS_RULES


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _default_db_uri()


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


class ProductionConfig(BaseConfig):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = _default_db_uri()


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
