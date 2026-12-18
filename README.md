# BP Trend Analyzer — AI-Based Blood Pressure Trend Monitoring & Analysis

An educational full-stack health-analytics project built in Python that records blood pressure readings, computes moving averages and linear regression trends, classifies readings under 2017 AHA/ACC guidelines, flags statistical anomalies, generates deterministic plain-language summaries, and exports PDF reports with embedded charts.

> **Educational Safety Boundary:** This project is for academic/educational demonstration only. It is **not** a medical device, does **not** diagnose or prescribe treatment, and is **not** a substitute for professional medical advice.

---

## Two Included Interfaces

1. **Multi-Role Web Platform (PRD v1.1 — Flask + MySQL/SQLite + Vanilla JS + Chart.js):**
   - **Patient Portal:** Secure login/registration, BP CRUD (`Log Reading`, `History` with date filters & soft delete), interactive Chart.js dashboard, AI plain-language summary, patient-controlled Doctor Consent management, and PDF report export.
   - **Doctor Portal:** Admin verification gate, authorized-only patient list, trend review, clinical observation notes, and authorized PDF download.
   - **Admin Portal:** Operational stats, doctor verification queue, user status management, and security audit logs (zero access to private BP readings).
2. **Standalone Analytics Workbench (Streamlit — `app.py` + `src/`):**
   - Single-user interactive Streamlit dashboard with CSV upload, synthetic multi-scenario demo generator, Plotly charts, Isolation Forest + Z-score anomaly detection, and 7-day Ridge Regression forecasting.

---

## Project Structure

```text
├── backend/                   # Flask REST API (app.py, config.py, models/, routes/, services/, utils/)
├── ai_engine/                 # Pure-Python deterministic AI & statistics engine (PRD Section 6)
├── frontend/                  # HTML5 / CSS3 / Vanilla JS + Chart.js multi-role UI
├── database/
│   ├── schema.sql             # MySQL 8.x DDL
│   └── seed_demo.py           # Idempotent synthetic demo accounts & readings seeder
├── docs/
│   └── ARCHITECTURE.md        # Mermaid ER, 3-tier architecture, and consent sequence diagrams
├── src/                       # Standalone Streamlit analytics modules
├── app.py                     # Standalone Streamlit app
├── tests/                     # Pytest suite (test_phase0.py .. test_phase7_e2e.py & test_pipeline.py)
├── .env.example               # Environment & MySQL DATABASE_URL template
└── requirements.txt           # Python dependencies
```

---

## Quick Start (Flask + MySQL / SQLite Web Platform)

### 1. Create and activate virtual environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure Database (MySQL or Default Local SQLite)
- **Local SQLite (out of the box):** No extra setup required; creates `instance/bp_trend_dev.db`.
- **MySQL 8.x:** Create the database using `database/schema.sql`, copy `.env.example` to `.env`, and set `DATABASE_URL=mysql+pymysql://bp_user:bp_password@localhost:3306/bp_trend_analyzer`.

### 3. Seed Synthetic Demo Data
```powershell
python -m database.seed_demo
```

**Synthetic Demo Accounts (Educational Demo Only):**

| Role | Email | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Patient** | `asha@bpanalyzer.local` | `PatientDemo123!` | 90 synthetic readings + active doctor consent |
| **Verified Doctor** | `dr.mehta@bpanalyzer.local` | `DoctorDemo123!` | Verified by Admin; authorized for Asha |
| **Pending Doctor** | `dr.pending@bpanalyzer.local` | `DoctorDemo123!` | Pending Admin verification |
| **Administrator** | `admin@bpanalyzer.local` | `AdminDemo123!` | Account/verification & audit logs only |

### 4. Run the Flask Web Application
```powershell
python -m backend.app
```
Open `http://127.0.0.1:5000` in your browser.

---

## Running the Standalone Streamlit App

```powershell
pip install -r requirements-streamlit.txt
streamlit run app.py
```
Open `http://localhost:8501` in your browser.

---

## Deploying to Vercel

This repository includes `vercel.json` and `api/index.py` for Python serverless deployment on Vercel (using lightweight pure-Python `ai_engine/` and `fpdf2` dependencies in `requirements.txt`).

Set the following optional environment variables in your Vercel Project Settings:
- `SECRET_KEY`: Random Flask session secret
- `GROQ_API_KEY`: Your Groq API key for interactive AI summaries
- `GROQ_MODEL`: `openai/gpt-oss-20b`
- `DATABASE_URL`: External MySQL/Postgres URI (optional; defaults to ephemeral `/tmp/bp_trend_vercel.db` auto-seeded with demo accounts)

---

## Running Automated Tests

```powershell
pytest -v
```

---

## Known Limitations
- Built for academic demonstration using synthetic data; real-world clinical deployment requires HTTPS, production WSGI (`gunicorn`/`waitress`), database backups, and applicable health/data-protection compliance review (e.g., India's DPDP Act).
- Chart.js in the Vanilla JS frontend loads via CDN; offline environments display an informational fallback notice while keeping tables and summaries functional.

---

## Screenshots (Placeholders)
- **Patient Dashboard & Chart.js Trends:** `docs/screenshots/patient_dashboard.png`
- **Doctor Clinical Review Portal:** `docs/screenshots/doctor_portal.png`
- **Admin Verification & Audit Logs:** `docs/screenshots/admin_portal.png`
- **Generated PDF Report with Embedded Chart:** `docs/screenshots/pdf_report.png`
