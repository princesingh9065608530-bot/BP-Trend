"""Generate the interactive Neo-Brutalist Web Presentation (gh_pages/presentation.html)
using official graphic SVG logos from presentation/logos_svg.py.
"""

from __future__ import annotations

from pathlib import Path

from presentation.logos_svg import TECH_LOGOS_SVG, TIT_HEADER_SVG


OUT_HTML = Path(__file__).resolve().parent.parent / "gh_pages" / "presentation.html"


def _logo_card(key: str) -> str:
    info = TECH_LOGOS_SVG[key]
    return f"""
      <div class="brutal-logo-card">
        <div class="logo-svg-wrap">{info["svg"]}</div>
        <div class="logo-meta">
          <div class="logo-title">{info["label"]}</div>
          <div class="logo-tag">{key.upper()}</div>
        </div>
      </div>"""


def build_web_deck() -> Path:
    logos_grid_html = "\n".join(
        _logo_card(k)
        for k in (
            "python", "flask", "sqlalchemy", "mysql",
            "html5", "css3", "javascript", "chartjs",
            "groq", "scikitlearn", "pytest", "github",
            "streamlit", "vercel",
        )
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PPT — AI-Based Blood Pressure Trend Analysis | TIT MAIN</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js" defer></script>
  <style>
    :root {{
      --cream: #faf8f2;
      --black: #0d0d0d;
      --blue: #155799;
      --blue-soft: #e8f1fb;
      --red: #c62828;
      --red-soft: #fdf2f2;
      --yellow: #ffd60a;
      --green-soft: #eef8f2;
      --slate: #334155;
      --white: #ffffff;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: #18181b;
      color: var(--black);
      display: flex;
      flex-direction: column;
      min-height: 100vh;
    }}
    .deck-bar {{
      background: var(--black);
      color: var(--white);
      padding: 0.65rem 1.25rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      border-bottom: 3px solid var(--yellow);
      flex-wrap: wrap;
    }}
    .deck-bar a, .deck-btn {{
      background: var(--yellow);
      color: var(--black);
      border: 2px solid var(--black);
      padding: 0.35rem 0.78rem;
      font-weight: 800;
      font-size: 0.84rem;
      text-decoration: none;
      cursor: pointer;
      box-shadow: 3px 3px 0 #ffffff40;
      font-family: Consolas, monospace;
    }}
    .deck-btn.secondary {{ background: var(--white); }}
    .deck-stage {{
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1.25rem;
    }}
    .slide {{
      display: none;
      width: 100%;
      max-width: 1180px;
      min-height: 660px;
      background: var(--cream);
      border: 4px solid var(--black);
      box-shadow: 10px 10px 0 var(--black);
      padding: 1.65rem 2rem 3.2rem;
      position: relative;
      flex-direction: column;
      gap: 1rem;
    }}
    .slide.active {{ display: flex; }}
    .slide.dark {{ background: var(--black); color: var(--white); }}
    .top-accent {{
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 8px;
      background: var(--blue);
    }}
    .slide.dark .top-accent {{ background: var(--red); }}
    .slide-header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      flex-wrap: wrap;
      margin-top: 0.2rem;
    }}
    .tag {{
      display: inline-block;
      background: var(--yellow);
      border: 2.5px solid var(--black);
      box-shadow: 3px 3px 0 var(--black);
      padding: 0.22rem 0.65rem;
      font-family: Consolas, monospace;
      font-weight: 800;
      font-size: 0.82rem;
    }}
    .tag.red {{ background: var(--red); color: var(--white); }}
    .tag.blue {{ background: var(--blue); color: var(--white); }}
    .inst-badge {{
      background: var(--white);
      border: 2.5px solid var(--black);
      box-shadow: 3px 3px 0 var(--black);
      padding: 0.22rem 0.7rem;
      font-family: Consolas, monospace;
      font-weight: 800;
      font-size: 0.82rem;
      color: var(--red);
    }}
    h1 {{ margin: 0.2rem 0 0; font-size: 2rem; font-weight: 900; letter-spacing: -0.02em; }}
    .sub {{ margin: -0.5rem 0 0.2rem; color: var(--blue); font-weight: 600; font-size: 0.98rem; }}
    .divider {{ height: 3px; background: var(--black); width: 100%; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem; }}
    .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.85rem; }}
    .b-box {{
      background: var(--white);
      border: 3px solid var(--black);
      box-shadow: 6px 6px 0 var(--black);
      padding: 1rem 1.15rem;
    }}
    .b-box.blue-soft {{ background: var(--blue-soft); }}
    .b-box.red-soft {{ background: var(--red-soft); }}
    .b-box.yellow {{ background: var(--yellow); }}
    .b-box.blue {{ background: var(--blue); color: var(--white); }}
    .b-box.green-soft {{ background: var(--green-soft); }}
    .b-box h3 {{ margin: 0 0 0.5rem; font-size: 1.05rem; font-weight: 900; }}
    ul.b-list {{ margin: 0.35rem 0 0; padding-left: 1.1rem; }}
    ul.b-list li {{ margin-bottom: 0.55rem; font-size: 0.94rem; color: var(--slate); }}
    ul.b-list li strong {{ color: var(--black); }}
    .brutal-logo-card {{
      display: flex;
      align-items: center;
      gap: 0.7rem;
      background: var(--white);
      border: 3px solid var(--black);
      box-shadow: 5px 5px 0 var(--black);
      padding: 0.55rem 0.75rem;
    }}
    .logo-svg-wrap {{ width: 42px; height: 42px; flex-shrink: 0; }}
    .logo-svg-wrap svg {{ width: 100%; height: 100%; display: block; }}
    .logo-title {{ font-weight: 800; font-size: 0.92rem; }}
    .logo-tag {{ font-family: Consolas, monospace; font-size: 0.72rem; color: var(--slate); font-weight: 700; }}
    table.b-table {{ width: 100%; border-collapse: collapse; font-size: 0.88rem; }}
    table.b-table th, table.b-table td {{
      border: 2.5px solid var(--black);
      padding: 0.55rem 0.7rem;
      text-align: left;
      vertical-align: top;
    }}
    table.b-table th {{ background: var(--black); color: var(--yellow); font-family: Consolas, monospace; }}
    .slide-footer {{
      position: absolute;
      bottom: 0.75rem; left: 2rem; right: 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-family: Consolas, monospace;
      font-size: 0.8rem;
      font-weight: 700;
      color: var(--slate);
    }}
    .page-pill {{
      background: var(--black);
      color: var(--yellow);
      padding: 0.15rem 0.55rem;
      border: 2px solid var(--black);
    }}
    .tit-header-svg svg {{ width: 100%; height: auto; display: block; }}
    @media (max-width: 900px) {{
      .grid-2, .grid-4 {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header class="deck-bar">
    <div style="display:flex; align-items:center; gap:0.75rem;">
      <a href="./index.html">&larr; Back to Live App</a>
      <span style="font-family:Consolas,monospace; font-weight:700;">BRUTALIST DECK // TIT MAIN CSE(AIDS)</span>
    </div>
    <div style="display:flex; align-items:center; gap:0.5rem;">
      <button class="deck-btn secondary" id="prevBtn" type="button">&larr; Prev</button>
      <span id="slideCounter" style="font-family:Consolas,monospace; font-weight:800; padding:0 0.5rem;">1 / 11</span>
      <button class="deck-btn" id="nextBtn" type="button">Next &rarr;</button>
      <button class="deck-btn secondary" id="fsBtn" type="button">Fullscreen</button>
    </div>
  </header>

  <main class="deck-stage">
    <!-- SLIDE 1: COVER -->
    <section class="slide active" data-slide="1">
      <div class="top-accent"></div>
      <div class="tit-header-svg">{TIT_HEADER_SVG}</div>

      <div class="b-box blue" style="padding: 1.4rem 1.6rem;">
        <span class="tag">ACADEMIC MINOR PROJECT // 5TH SEMESTER</span>
        <h1 style="color:#fff; font-size:2.3rem; margin-top:0.65rem;">AI-Based Blood Pressure Trend Analysis</h1>
        <p style="margin:0.45rem 0 0; color:var(--yellow); font-weight:600;">
          Longitudinal BP Monitoring, 2017 AHA/ACC Staging, Anomaly Detection, Grounded Groq AI &amp; Interactive 3D Telemetry
        </p>
      </div>

      <div class="grid-2">
        <div class="b-box">
          <span class="tag red">PRESENTED BY // 01</span>
          <h2 style="margin:0.65rem 0 0.45rem; font-weight:900;">PRINCE KUMAR</h2>
          <div style="font-family:Consolas,monospace; font-size:0.9rem; color:var(--slate); line-height:1.6;">
            <strong>Enrolment No :</strong> 0111AS241101<br/>
            <strong>Semester     :</strong> 5th Semester<br/>
            <strong>Course/Branch:</strong> CSE (AIDS)<br/>
            <strong>College      :</strong> TIT MAIN
          </div>
        </div>
        <div class="b-box">
          <span class="tag blue">PRESENTED BY // 02</span>
          <h2 style="margin:0.65rem 0 0.45rem; font-weight:900;">PRINCE RAGUWANSHI</h2>
          <div style="font-family:Consolas,monospace; font-size:0.9rem; color:var(--slate); line-height:1.6;">
            <strong>Enrolment No :</strong> 0111AS241102<br/>
            <strong>Semester     :</strong> 5th Semester<br/>
            <strong>Course/Branch:</strong> CSE (AIDS)<br/>
            <strong>College      :</strong> TIT MAIN
          </div>
        </div>
      </div>

      <div class="b-box yellow" style="text-align:center; padding:0.85rem;">
        <div style="font-size:1.15rem; font-weight:900;">GUIDED BY: PROF. RITU PATEL</div>
        <div style="font-size:0.88rem; font-weight:700;">Department of Computer Science &amp; Engineering (AI &amp; Data Science) &bull; TIT MAIN</div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-pill">01</span></div>
    </section>

    <!-- SLIDE 2: TABLE OF CONTENTS -->
    <section class="slide" data-slide="2">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[00 // ROADMAP]</span><span class="inst-badge">TIT MAIN &bull; NBA &bull; NIRF</span></div>
      <h1>Table of Contents</h1>
      <p class="sub">Complete 8-section technical walkthrough from problem framing to verified deployment.</p>
      <div class="divider"></div>
      <div class="grid-2">
        <div class="b-box blue-soft"><h3>01. Introduction</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">Problem statement, clinical context, objectives, scope &amp; medical safety boundary.</p></div>
        <div class="b-box"><h3>02. Literature Review</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">Comparison of diaries, cuff apps, black-box ML, and research gaps solved.</p></div>
        <div class="b-box red-soft"><h3>03. System Design / Methodology</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">3-tier architecture, 8-table MySQL schema, OLS math, AHA &amp; Z-score rules.</p></div>
        <div class="b-box"><h3>04. Technologies Used</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">Official SVG tech stack: Python, Flask, MySQL, Chart.js, Groq AI, Pytest.</p></div>
        <div class="b-box"><h3>05. Implementation</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">Modular backend, ai_engine, Interactive 3D Canvas &amp; GitHub Pages edition.</p></div>
        <div class="b-box blue-soft"><h3>06. Testing &amp; Results</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">26/26 local Pytest suite, 20/20 GitHub Actions CI &amp; TC-01..TC-15 acceptance matrix.</p></div>
        <div class="b-box"><h3>07. Conclusion &amp; Future Scope</h3><p style="margin:0;color:var(--slate);font-size:0.9rem;">Takeaways, BLE cuff integration, lifestyle tagging &amp; cloud DB scaling.</p></div>
        <div class="b-box yellow"><h3>08. References / Bibliography</h3><p style="margin:0;color:var(--black);font-size:0.9rem;">2017 ACC/AHA Guideline, Isolation Forest, Flask, Groq &amp; India DPDP Act 2023.</p></div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">02</span></div>
    </section>

    <!-- SLIDE 3: INTRODUCTION -->
    <section class="slide" data-slide="3">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[01 // INTRODUCTION]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>Introduction &amp; Problem Statement</h1>
      <p class="sub">Shifting personal BP tracking from isolated readings to longitudinal pattern intelligence.</p>
      <div class="divider"></div>
      <div class="grid-2">
        <div class="b-box">
          <span class="tag red">PROBLEM STATEMENT</span>
          <ul class="b-list" style="margin-top:0.75rem;">
            <li><strong>Isolated Snapshots Mislead:</strong> Single BP readings swing due to posture, stress, or white-coat effects, masking slow upward drift.</li>
            <li><strong>Fragmented Manual Logs:</strong> Notebooks and raw spreadsheets lack moving averages, AHA staging, or circadian separation.</li>
            <li><strong>Unexplained Spikes:</strong> Basic apps do not flag statistically anomalous readings relative to the patient's own baseline.</li>
            <li><strong>Sharing Friction:</strong> Exporting organized summaries with explicit doctor consent requires manual effort.</li>
          </ul>
        </div>
        <div class="b-box blue-soft">
          <span class="tag blue">OBJECTIVES &amp; SOLUTION</span>
          <ul class="b-list" style="margin-top:0.75rem;">
            <li><strong>Easy Data Input:</strong> CSV drag-and-drop import, 4 built-in clinical demo scenarios, and validated manual entry.</li>
            <li><strong>Deterministic Engine:</strong> 2017 AHA/ACC classification, rolling moving averages, OLS regression slope &amp; Z-score anomalies.</li>
            <li><strong>Grounded AI Assistant:</strong> Groq LLM (<code>openai/gpt-oss-20b</code>) answers user questions strictly from verified metrics.</li>
            <li><strong>Consent &amp; PDF Reports:</strong> Role-based access (Patient, Doctor, Admin) with instant revocation &amp; vector-chart PDFs.</li>
          </ul>
        </div>
      </div>
      <div class="b-box yellow">
        <strong>CLINICAL SAFETY BOUNDARY:</strong> Educational monitoring and trend-analysis tool — NOT a medical device. Automatically flags readings &gt;180/120 mmHg with urgent medical guidance and never prescribes medication.
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">03</span></div>
    </section>

    <!-- SLIDE 4: LITERATURE REVIEW -->
    <section class="slide" data-slide="4">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[02 // LITERATURE REVIEW]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>Literature Review &amp; Gap Analysis</h1>
      <p class="sub">Evaluating current clinical diaries, device apps, and deep-learning approaches.</p>
      <div class="divider"></div>
      <table class="b-table">
        <thead>
          <tr><th>Existing System / Paper</th><th>Strengths</th><th>Identified Limitations &amp; Gaps</th><th>Our Platform Solution</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Paper BP Diaries &amp; Excel</strong></td><td>Simple manual entry</td><td>No AHA staging, no moving averages, difficult doctor sharing</td><td style="background:var(--green-soft);">Automated stats, 7-pt MA &amp; 1-click PDF export</td></tr>
          <tr><td><strong>Device Companion Apps</strong></td><td>BLE cuff sync &amp; storage</td><td>Vendor lock-in, no trend slope math, no interactive AI Q&amp;A</td><td style="background:var(--green-soft);">Open CSV import + 3D explorer + Groq AI Q&amp;A</td></tr>
          <tr><td><strong>Black-Box Deep Learning (LSTM/CNN)</strong></td><td>Strong on large ICU datasets</td><td>Needs thousands of samples; unexplainable in clinical viva</td><td style="background:var(--green-soft);">Transparent OLS regression + Z-score on small logs</td></tr>
          <tr><td><strong>Generic LLM Health Bots</strong></td><td>Fluent natural language</td><td>Prone to numeric hallucinations &amp; unsafe diagnostic claims</td><td style="background:var(--green-soft);">Strict Appendix-B JSON contract grounds every answer</td></tr>
        </tbody>
      </table>
      <div class="b-box red-soft">
        <strong style="color:var(--red);">RESEARCH GAP ADDRESSED:</strong> Combining small-data statistical explainability, deterministic AHA safety bounds, patient-controlled doctor consent, and zero-hallucination AI narration.
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">04</span></div>
    </section>

    <!-- SLIDE 5: SYSTEM DESIGN & METHODOLOGY -->
    <section class="slide" data-slide="5">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[03 // SYSTEM DESIGN]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>System Design &amp; Methodology</h1>
      <p class="sub">Three-tier RBAC architecture, relational database schema, and deterministic analytical math.</p>
      <div class="divider"></div>
      <div class="grid-2">
        <div class="b-box">
          <h3>3-Tier Architecture &amp; 8-Table Schema</h3>
          <div style="display:flex; flex-direction:column; gap:0.5rem; font-size:0.86rem;">
            <div class="b-box" style="padding:0.55rem; box-shadow:3px 3px 0 #000;"><strong>1. Presentation:</strong> HTML5 / CSS3 / Vanilla JS / Chart.js / 3D Canvas</div>
            <div class="b-box blue-soft" style="padding:0.55rem; box-shadow:3px 3px 0 #000;"><strong>2. Flask API &amp; RBAC:</strong> Bcrypt, HttpOnly Cookie, X-CSRFToken, Rate Limit</div>
            <div class="b-box red-soft" style="padding:0.55rem; box-shadow:3px 3px 0 #000;"><strong>3. Pure-Python AI Engine + Groq:</strong> Deterministic Stats &rarr; Grounded LLM</div>
            <div class="b-box" style="background:var(--black); color:#fff; padding:0.55rem; box-shadow:3px 3px 0 var(--blue);"><strong>4. MySQL / SQLite:</strong> users, patient_profiles, doctor_profiles, bp_readings, doctor_access, doctor_notes, reports, audit_logs</div>
          </div>
        </div>
        <div style="display:flex; flex-direction:column; gap:0.65rem;">
          <div class="b-box blue-soft" style="padding:0.7rem;"><strong>1. 2017 AHA/ACC Rules:</strong> Crisis (&gt;180/&gt;120) &rarr; Stage 2 (&ge;140/&ge;90) &rarr; Stage 1 (130-139/80-89) &rarr; Elevated (120-129 &amp; &lt;80) &rarr; Normal.</div>
          <div class="b-box" style="padding:0.7rem;"><strong>2. OLS Trend Slope:</strong> Fits linear slope (mmHg/week) with neutral tolerance &plusmn;0.8/wk; returns <em>Insufficient data</em> if &lt;5 readings or &lt;3 days.</div>
          <div class="b-box red-soft" style="padding:0.7rem;"><strong>3. Anomaly Detection:</strong> Flags |Z| &ge; 2.2, multi-vital Euclidean Z-distance &ge; 3.2, and Isolation Forest (in Streamlit workbench).</div>
          <div class="b-box yellow" style="padding:0.7rem;"><strong>4. Grounded AI Layer:</strong> Groq <code>openai/gpt-oss-20b</code> receives only verified JSON metrics + automatic deterministic template fallback.</div>
        </div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">05</span></div>
    </section>

    <!-- SLIDE 6: TECHNOLOGIES USED (ALL OFFICIAL SVG LOGOS) -->
    <section class="slide" data-slide="6">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[04 // TECH STACK]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>Technologies Used (Official SVG Stack)</h1>
      <p class="sub">Full-stack open-source technologies across UI, 3D visualization, API security, ML &amp; deployment.</p>
      <div class="divider"></div>
      <div class="grid-4">
        {logos_grid_html}
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">06</span></div>
    </section>

    <!-- SLIDE 7: IMPLEMENTATION -->
    <section class="slide" data-slide="7">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[05 // IMPLEMENTATION]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>Implementation &amp; Interactive Visualizations</h1>
      <p class="sub">Real-time CSV ingestion, 4 integrated clinical demo samples, 3D BP Explorer &amp; vector PDF output.</p>
      <div class="divider"></div>
      <div class="grid-2">
        <div class="b-box">
          <span class="tag blue">CORE MODULES</span>
          <ul class="b-list" style="margin-top:0.7rem;">
            <li><strong><code>ai_engine/</code>:</strong> Pure-Python preprocessing, AHA staging, moving averages, OLS regression &amp; Z-score anomaly detector.</li>
            <li><strong><code>backend/routes/</code>:</strong> Auth/CSRF, BP CRUD + 2-min duplicate guard, CSV import, Sample loader, Groq AI chat, Doctor consent, Admin &amp; PDF.</li>
            <li><strong><code>frontend/</code> &amp; <code>gh_pages/</code>:</strong> Minimalist blue/white/red UI, graphic SVGs, Chart.js &amp; zero-dependency 3D Canvas explorer.</li>
            <li><strong><code>app.py</code> (Streamlit):</strong> Standalone analytics workbench with 7-day Ridge Regression forecast.</li>
          </ul>
        </div>
        <div class="b-box">
          <h3>Sample 90-Day Trend Preview (Chart.js / Live Data)</h3>
          <div style="height:245px;"><canvas id="pptTrendPreview"></canvas></div>
          <p style="margin:0.5rem 0 0; font-size:0.82rem; color:var(--slate);">Shows gradual upward systolic drift, 7-pt moving average smoothing, and flagged evening spikes.</p>
        </div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">07</span></div>
    </section>

    <!-- SLIDE 8: TESTING & RESULTS -->
    <section class="slide" data-slide="8">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[06 // TESTING &amp; RESULTS]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>Testing, Verification &amp; Results</h1>
      <p class="sub">Comprehensive automated validation across unit, integration, RBAC consent, PDF &amp; CI pipelines.</p>
      <div class="divider"></div>
      <div class="grid-4">
        <div class="b-box blue"><div style="font-size:1.6rem;font-weight:900;">26 / 26</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">LOCAL PYTEST PASSED</div></div>
        <div class="b-box green-soft"><div style="font-size:1.6rem;font-weight:900;color:#166534;">20 / 20</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">GITHUB ACTIONS CI</div></div>
        <div class="b-box red-soft"><div style="font-size:1.6rem;font-weight:900;color:var(--red);">15 / 15</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">PRD CASES (TC01-TC15)</div></div>
        <div class="b-box yellow"><div style="font-size:1.6rem;font-weight:900;">0 LEAKS</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">SECRET SCAN CLEAN</div></div>
      </div>
      <div class="b-box">
        <ul class="b-list">
          <li><strong>TC-01 &amp; TC-02 (Security):</strong> Bcrypt hashing verified; admin self-signup denied (403); missing CSRF denied (403); login rate limit triggers 429 after 10 failures.</li>
          <li><strong>TC-03 – TC-06 (Data Integrity):</strong> Rejects impossible BP (SBP &le; DBP), malformed CSVs &amp; cross-user edits (403); soft deletes preserve audit integrity.</li>
          <li><strong>TC-07 – TC-10 (Analytics &amp; AI):</strong> Summary stats match independent math; &lt;5 readings returns <em>Insufficient data</em>; &gt;180/120 triggers crisis banner.</li>
          <li><strong>TC-11 – TC-15 (Consent &amp; PDF):</strong> Unverified/unshared doctors denied (403); revocation blocks immediately; Admin blocked from private BP logs; PDF renders vector chart.</li>
        </ul>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">08</span></div>
    </section>

    <!-- SLIDE 9: CONCLUSION & FUTURE SCOPE -->
    <section class="slide" data-slide="9">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[07 // CONCLUSION]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>Conclusion &amp; Future Enhancement Scope</h1>
      <p class="sub">Key engineering achievements and roadmap for real-world clinical integration.</p>
      <div class="divider"></div>
      <div class="grid-2">
        <div class="b-box blue-soft">
          <span class="tag blue">CONCLUSION</span>
          <ul class="b-list" style="margin-top:0.75rem;">
            <li>Transforms disconnected daily cuff readings into clear longitudinal trends, moving averages &amp; AHA stages.</li>
            <li>Deterministic engine + grounded Groq AI ensures zero hallucinated clinical numbers.</li>
            <li>Server-side RBAC + consent revocation protects sensitive personal health data.</li>
            <li>Deployed across GitHub Pages, Flask + MySQL/SQLite, Vercel &amp; Streamlit.</li>
          </ul>
        </div>
        <div class="b-box">
          <span class="tag red">FUTURE SCOPE</span>
          <ul class="b-list" style="margin-top:0.75rem;">
            <li><strong>BLE Cuff Sync:</strong> Direct Web Bluetooth integration with smart BP monitors.</li>
            <li><strong>Lifestyle Correlation:</strong> Medication, sodium, sleep &amp; exercise tags with quantified delta analytics.</li>
            <li><strong>Walk-Forward Backtesting:</strong> Rolling holdout evaluation of 7-day Ridge / Holt-Winters forecasts.</li>
            <li><strong>Production Compliance:</strong> Managed cloud MySQL/Postgres &amp; India DPDP Act consent export workflows.</li>
          </ul>
        </div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">09</span></div>
    </section>

    <!-- SLIDE 10: REFERENCES -->
    <section class="slide" data-slide="10">
      <div class="top-accent"></div>
      <div class="slide-header"><span class="tag">[08 // REFERENCES]</span><span class="inst-badge">TIT MAIN &bull; CSE(AIDS)</span></div>
      <h1>References &amp; Bibliography</h1>
      <p class="sub">Authoritative clinical guidelines, ML literature, and software documentation.</p>
      <div class="divider"></div>
      <div class="b-box">
        <ul class="b-list">
          <li><strong>[1] 2017 ACC/AHA Hypertension Guideline:</strong> P. K. Whelton et al., <em>JACC</em>, vol. 71, no. 19, 2018.</li>
          <li><strong>[2] Isolation Forest Anomaly Detection:</strong> F. T. Liu, K. M. Ting, Z.-H. Zhou, <em>IEEE ICDM</em>, 2008, pp. 413–422.</li>
          <li><strong>[3] Flask &amp; SQLAlchemy Documentation:</strong> Pallets Projects (flask.palletsprojects.com) &amp; SQLAlchemy 2.x ORM.</li>
          <li><strong>[4] MySQL 8.0 Reference Manual:</strong> Oracle Corporation — InnoDB &amp; UTC Temporal Schema Design.</li>
          <li><strong>[5] Groq Cloud API &amp; Chart.js v4:</strong> console.groq.com/docs &amp; chartjs.org.</li>
          <li><strong>[6] FPDF2 &amp; Pytest Frameworks:</strong> py-pdf.github.io/fpdf2 &amp; docs.pytest.org.</li>
          <li><strong>[7] India DPDP Act, 2023:</strong> Ministry of Electronics &amp; Information Technology (MeitY).</li>
        </ul>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in | AI-Based Blood Pressure Trend Analysis</span><span class="page-pill">10</span></div>
    </section>

    <!-- SLIDE 11: THANK YOU -->
    <section class="slide dark" data-slide="11">
      <div class="top-accent"></div>
      <div class="b-box yellow" style="text-align:center; padding:2rem; margin-top:1.5rem;">
        <h1 style="font-size:3.2rem; margin:0;">THANK YOU!</h1>
        <p style="margin:0.5rem 0 0; font-family:Consolas,monospace; font-weight:800; color:var(--blue); font-size:1.05rem;">
          QUESTIONS, VIVA DISCUSSION &amp; LIVE SYSTEM DEMONSTRATION
        </p>
      </div>
      <div class="grid-2" style="margin-top:0.5rem;">
        <div class="b-box">
          <span class="tag red">TEAM // CSE(AIDS) &bull; 5TH SEM &bull; TIT MAIN</span>
          <p style="margin:0.75rem 0 0; font-weight:800; line-height:1.7;">
            PRINCE KUMAR &mdash; 0111AS241101<br/>
            PRINCE RAGUWANSHI &mdash; 0111AS241102<br/>
            Guided By: PROF. RITU PATEL
          </p>
        </div>
        <div class="b-box blue">
          <span class="tag">LIVE PROJECT LINKS</span>
          <p style="margin:0.75rem 0 0; font-weight:700; line-height:1.7; font-size:0.9rem;">
            GitHub: github.com/princesingh9065608530-bot/BP-Trend<br/>
            Pages : princesingh9065608530-bot.github.io/BP-Trend/<br/>
            Status: 26/26 Local Tests &bull; 20/20 CI Checks Passed
          </p>
        </div>
      </div>
      <div class="slide-footer" style="color:#cbd5e1;"><span>AI-Based Blood Pressure Trend Analysis &bull; TIT Main, Bhopal</span><span class="page-pill">11</span></div>
    </section>
  </main>

  <script>
    const slides = Array.from(document.querySelectorAll(".slide"));
    let current = 0;
    let previewRendered = false;

    function showSlide(idx) {{
      current = Math.max(0, Math.min(slides.length - 1, idx));
      slides.forEach((s, i) => s.classList.toggle("active", i === current));
      document.getElementById("slideCounter").textContent = `${{current + 1}} / ${{slides.length}}`;
      if (current === 6 && !previewRendered && typeof Chart !== "undefined") {{
        previewRendered = true;
        new Chart(document.getElementById("pptTrendPreview"), {{
          type: "line",
          data: {{
            labels: ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8", "W9", "W10", "W11", "W12"],
            datasets: [
              {{ label: "Systolic MA", data: [120, 121, 120, 122, 121, 123, 124, 126, 128, 129, 131, 132], borderColor: "#c62828", borderWidth: 3, tension: 0.25 }},
              {{ label: "Diastolic MA", data: [78, 78, 77, 79, 78, 79, 80, 81, 82, 82, 83, 84], borderColor: "#155799", borderWidth: 3, tension: 0.25 }},
            ],
          }},
          options: {{ responsive: true, maintainAspectRatio: false }},
        }});
      }}
    }}

    document.getElementById("prevBtn").addEventListener("click", () => showSlide(current - 1));
    document.getElementById("nextBtn").addEventListener("click", () => showSlide(current + 1));
    document.getElementById("fsBtn").addEventListener("click", () => {{
      if (!document.fullscreenElement) document.documentElement.requestFullscreen();
      else document.exitFullscreen();
    }});
    document.addEventListener("keydown", (e) => {{
      if (e.key === "ArrowRight" || e.key === " ") showSlide(current + 1);
      else if (e.key === "ArrowLeft") showSlide(current - 1);
      else if (e.key === "Home") showSlide(0);
      else if (e.key === "End") showSlide(slides.length - 1);
    }});
  </script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    return OUT_HTML


if __name__ == "__main__":
    p = build_web_deck()
    print("Generated Web Presentation:", p)
