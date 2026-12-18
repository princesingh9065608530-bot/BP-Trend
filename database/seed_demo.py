"""Idempotent synthetic demo data seeder for BP Trend Analyzer (PRD Section 15).

Run from project root:
    python -m database.seed_demo
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
import random

from backend.app import create_app
from backend.extensions import db
from backend.models import (
    BPReading,
    DoctorAccess,
    DoctorNote,
    DoctorProfile,
    PatientProfile,
    User,
)
from backend.utils.auth import hash_password


def _get_or_create_user(name: str, email: str, password: str, role: str) -> tuple[User, bool]:
    existing = User.query.filter_by(email=email).first()
    if existing is not None:
        return existing, False
    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        status="active",
    )
    db.session.add(user)
    db.session.flush()
    return user, True


def seed_demo_data() -> dict[str, int]:
    """Populate synthetic Admin, Doctors, Patient, BP readings, consent, and note idempotently."""
    admin, _ = _get_or_create_user(
        "System Admin", "admin@bpanalyzer.local", "AdminDemo123!", "admin"
    )

    doc_verified, _ = _get_or_create_user(
        "Dr. Vikram Mehta", "dr.mehta@bpanalyzer.local", "DoctorDemo123!", "doctor"
    )
    if DoctorProfile.query.filter_by(user_id=doc_verified.id).first() is None:
        db.session.add(
            DoctorProfile(
                user_id=doc_verified.id,
                license_number="NMC-20481",
                specialization="Cardiology",
                clinic_name="City Heart Care",
                verification_status="verified",
                verified_by=admin.id,
                verified_at=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )

    doc_pending, _ = _get_or_create_user(
        "Dr. Ananya Rao", "dr.pending@bpanalyzer.local", "DoctorDemo123!", "doctor"
    )
    if DoctorProfile.query.filter_by(user_id=doc_pending.id).first() is None:
        db.session.add(
            DoctorProfile(
                user_id=doc_pending.id,
                license_number="NMC-30912",
                specialization="Internal Medicine",
                clinic_name="Sunrise Clinic",
                verification_status="pending",
            )
        )

    patient, _ = _get_or_create_user(
        "Asha Patel (Demo)", "asha@bpanalyzer.local", "PatientDemo123!", "patient"
    )
    if PatientProfile.query.filter_by(user_id=patient.id).first() is None:
        db.session.add(
            PatientProfile(
                user_id=patient.id,
                target_systolic=120,
                target_diastolic=80,
                notes="Synthetic educational demo profile",
            )
        )

    readings_added = 0
    existing_count = BPReading.query.filter_by(user_id=patient.id).count()
    if existing_count == 0:
        rng = random.Random(42)
        base_day = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None) - timedelta(days=44)
        for day in range(45):
            progress = day / 44.0
            drift_sys = 9.0 * max(0.0, (progress - 0.45) / 0.55)
            drift_dia = 4.5 * max(0.0, (progress - 0.45) / 0.55)
            weekly = 2.0 * math.sin(2.0 * math.pi * (day % 7) / 7.0)

            for period, hour_utc, offset_s, offset_d in (("morning", 2, -1.5, -1.0), ("evening", 14, 4.5, 2.0)):
                ts = base_day + timedelta(days=day, hours=hour_utc, minutes=rng.randint(10, 45))
                sys_val = 120 + drift_sys + weekly + offset_s + rng.gauss(0, 3.2)
                dia_val = 78 + drift_dia + 0.5 * weekly + offset_d + rng.gauss(0, 2.4)
                pulse_val = 72 + (3 if period == "evening" else -2) + rng.gauss(0, 3.5)
                note = "Synthetic demo reading"
                if period == "evening" and day in (18, 33, 41):
                    sys_val += 24
                    dia_val += 13
                    pulse_val += 12
                    note = "Synthetic evening stress spike"

                db.session.add(
                    BPReading(
                        user_id=patient.id,
                        systolic=int(round(max(85, min(210, sys_val)))),
                        diastolic=int(round(max(55, min(130, dia_val)))),
                        pulse=int(round(max(50, min(140, pulse_val)))),
                        recorded_at=ts,
                        notes=note,
                        source="manual",
                    )
                )
                readings_added += 1

    if (
        DoctorAccess.query.filter_by(
            patient_id=patient.id,
            doctor_id=doc_verified.id,
            permission_status="active",
        ).first()
        is None
    ):
        db.session.add(
            DoctorAccess(
                patient_id=patient.id,
                doctor_id=doc_verified.id,
                permission_status="active",
            )
        )

    if DoctorNote.query.filter_by(patient_id=patient.id, doctor_id=doc_verified.id).first() is None:
        db.session.add(
            DoctorNote(
                doctor_id=doc_verified.id,
                patient_id=patient.id,
                note="Demo observation: Mild evening elevation over the past 2 weeks. Continue consistent morning/evening logs.",
            )
        )

    db.session.commit()
    return {
        "users": User.query.count(),
        "readings_added": readings_added,
        "total_patient_readings": BPReading.query.filter_by(user_id=patient.id).count(),
    }


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
        summary = seed_demo_data()
        print("Demo seed complete:", summary)
