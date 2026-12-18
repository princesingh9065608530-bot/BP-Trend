"""Server-side Groq AI integration strictly grounded in deterministic analysis output.

Security & Safety Rules:
- API key is read exclusively from environment configuration (.env / GROQ_API_KEY)
  and never exposed to the browser or client JS.
- Every AI prompt is constrained to the verified structured JSON contract produced
  by `ai_engine`, ensuring no fabricated numbers, diagnoses, or prescriptions.
- Falls back cleanly to deterministic template summaries if offline or unavailable.
"""

from __future__ import annotations

import json
import os
from typing import Any

from flask import current_app
import requests


GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

SYSTEM_PROMPT = (
    "You are an educational cardiovascular health-analytics assistant inside BP Trend Analyzer. "
    "You will receive a verified JSON summary of a user's blood pressure logs computed by our "
    "deterministic analysis engine. Rules you MUST follow:\n"
    "1. Only cite numbers, dates, categories, and trends present in the provided JSON.\n"
    "2. Never diagnose a medical condition, prescribe medication, or tell the user to stop/change meds.\n"
    "3. Keep responses concise, calm, structured, and easy for a patient to understand.\n"
    "4. If has_crisis is true (any reading >180 systolic or >120 diastolic), clearly advise re-checking "
    "after 5 minutes of rest and seeking prompt medical attention (emergency care if symptomatic).\n"
    "5. End with a one-line reminder that this is an educational trend summary, not medical advice."
)


def _fallback_response(contract: dict[str, Any], question: str | None) -> dict[str, Any]:
    """Deterministic safe response when Groq API is unavailable or unconfigured."""
    n = contract.get("readings_count", 0)
    if n == 0:
        answer = (
            "No readings are loaded yet for this period. Upload a CSV file, load one of the built-in "
            "sample datasets, or add a reading manually to generate your trend summary."
        )
    elif question:
        q_low = question.lower()
        parts = [contract.get("explanation", "")]
        if "anomal" in q_low or "spike" in q_low or "unusual" in q_low:
            anom_cnt = contract.get("anomaly_count", 0)
            parts.append(
                f"Anomaly check: {anom_cnt} unusual reading(s) were flagged using personal Z-scores and multi-vital checks."
            )
        elif "category" in q_low or "aha" in q_low or "stage" in q_low or "risk" in q_low:
            dist = contract.get("category_distribution", {})
            non_zero = [f"{k}: {v}" for k, v in dist.items() if v > 0]
            if non_zero:
                parts.append("AHA/ACC category breakdown: " + ", ".join(non_zero) + ".")
        elif "doctor" in q_low:
            parts.append(
                "For a doctor visit, share your period average, trend direction, morning-vs-evening pattern, "
                "and any flagged spikes (you can export a PDF from the Reports page)."
            )
        if contract.get("has_crisis"):
            parts.append(contract.get("safety_notice", ""))
        answer = " ".join(p for p in parts if p)
    else:
        answer = f"{contract.get('explanation', '')} {contract.get('safety_notice', '')}".strip()

    return {
        "answer": answer,
        "provider": "deterministic_fallback",
        "model": "rule-template-v1",
        "safety_disclaimer": "Educational trend summary only; not a substitute for professional medical advice.",
    }


def ask_groq_assistant(
    contract: dict[str, Any],
    question: str | None = None,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Generate a grounded AI trend summary or answer a user question via Groq."""
    api_key = (
        current_app.config.get("GROQ_API_KEY")
        or os.getenv("GROQ_API_KEY", "")
    ).strip()
    model = (
        current_app.config.get("GROQ_MODEL")
        or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    ).strip()

    if not api_key or contract.get("readings_count", 0) == 0:
        return _fallback_response(contract, question)

    # Compact grounded context (keep anomalies trimmed to top 8 so prompt stays focused)
    compact_contract = {
        "period": contract.get("period"),
        "readings_count": contract.get("readings_count"),
        "systolic": contract.get("systolic"),
        "diastolic": contract.get("diastolic"),
        "pulse": contract.get("pulse"),
        "period_delta": contract.get("period_delta"),
        "category_distribution": contract.get("category_distribution"),
        "anomaly_count": contract.get("anomaly_count"),
        "sample_anomalies": (contract.get("anomalies") or [])[:8],
        "has_crisis": contract.get("has_crisis"),
        "data_sufficiency": contract.get("data_sufficiency"),
    }

    user_prompt = (
        f"Verified BP Analysis JSON:\n```json\n{json.dumps(compact_contract, indent=2)}\n```\n\n"
        + (
            f"User Question: {question.strip()}"
            if question and question.strip()
            else "Provide a clear, structured 3-4 bullet diagnostic-style trend summary (overview, trend direction, category/anomaly highlights, and practical next discussion points for a doctor)."
        )
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        for msg in history[-4:]:
            role = msg.get("role")
            content = str(msg.get("content", "")).strip()
            if role in {"user", "assistant"} and content:
                messages.append({"role": role, "content": content[:800]})
    messages.append({"role": "user", "content": user_prompt})

    try:
        resp = requests.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "temperature": 0.25,
                "max_tokens": 450,
            },
            timeout=15,
        )
        if resp.status_code != 200:
            return _fallback_response(contract, question)
        payload = resp.json()
        text = payload["choices"][0]["message"]["content"].strip()
        if not text:
            return _fallback_response(contract, question)
        return {
            "answer": text,
            "provider": "groq",
            "model": model,
            "safety_disclaimer": "Educational AI trend summary grounded in your logged data; not a medical diagnosis.",
        }
    except Exception:
        return _fallback_response(contract, question)
