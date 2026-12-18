# BP Trend Analyzer — System Architecture & Diagrams

## 1. Three-Tier Architecture & Request Flow

```mermaid
flowchart TB
    U["Patient / Doctor / Admin Browser<br/>(HTML5, CSS3, Vanilla JS, Chart.js)"]
    API["Flask REST API<br/>(CSRF, HttpOnly Session, RBAC, Rate Limit)"]
    SVC["Service Layer<br/>(bp_service, analysis_service, report_service, audit_service)"]
    AI["Pure-Python AI Engine (ai_engine/)<br/>preprocessing | statistics | trend_analysis | anomaly_detection | ai_assistant"]
    DB[("MySQL 8.x / SQLAlchemy ORM<br/>users, bp_readings, doctor_access, doctor_notes, reports, audit_logs")]

    U <-->|"HTTPS / JSON + CSRF Header"| API
    API --> SVC
    SVC --> AI
    SVC <--> DB
```

---

## 2. Entity-Relationship Diagram (PRD v1.1 Schema)

```mermaid
erDiagram
    USERS ||--o| PATIENT_PROFILES : has
    USERS ||--o| DOCTOR_PROFILES : has
    USERS ||--o{ BP_READINGS : records
    USERS ||--o{ DOCTOR_ACCESS : grants_or_receives
    USERS ||--o{ DOCTOR_NOTES : authors_or_receives
    USERS ||--o{ REPORTS : generates
    USERS ||--o{ AUDIT_LOGS : triggers

    USERS {
        bigint id PK
        varchar name
        varchar email UK
        varchar password_hash
        enum role
        enum status
    }
    BP_READINGS {
        bigint id PK
        bigint user_id FK
        smallint systolic
        smallint diastolic
        smallint pulse
        datetime recorded_at
        datetime created_at
        datetime updated_at
        datetime deleted_at
    }
    DOCTOR_ACCESS {
        bigint id PK
        bigint patient_id FK
        bigint doctor_id FK
        enum permission_status
        datetime granted_at
        datetime revoked_at
    }
    DOCTOR_NOTES {
        bigint id PK
        bigint doctor_id FK
        bigint patient_id FK
        text note
    }
```

---

## 3. Consent & Verification Access Control Flow

```mermaid
sequenceDiagram
    participant Admin
    participant Doctor
    participant API as Flask API (RBAC)
    participant Patient

    Doctor->>API: POST /api/auth/register (role=doctor, license_number)
    API-->>Doctor: Account created (verification_status=pending)
    Doctor->>API: GET /api/doctor/patients
    API-->>Doctor: 403 Forbidden (doctor_unverified)

    Admin->>API: PATCH /api/admin/doctors/{id}/verification (verified)
    API-->>Admin: 200 Verified

    Doctor->>API: GET /api/doctor/patients/{patient_id}/readings
    API-->>Doctor: 403 Forbidden (consent_required)

    Patient->>API: POST /api/doctor/access (doctor_id)
    API-->>Patient: 201 Active consent granted

    Doctor->>API: GET /api/doctor/patients/{patient_id}/analysis
    API-->>Doctor: 200 Authorized analysis JSON

    Patient->>API: DELETE /api/doctor/access/{access_id}
    API-->>Patient: 200 Revoked immediately

    Doctor->>API: GET /api/doctor/patients/{patient_id}/readings
    API-->>Doctor: 403 Forbidden (consent_required)
```
