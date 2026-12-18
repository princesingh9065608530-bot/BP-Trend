"""Vercel serverless WSGI entrypoint for BP Trend Analyzer."""

from __future__ import annotations

import os
from pathlib import Path
import sys


ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app import create_app  # noqa: E402


app = create_app(os.getenv("APP_CONFIG", "production" if os.getenv("VERCEL") == "1" else "development"))
