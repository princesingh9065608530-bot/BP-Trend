"""Generate the interactive Web Presentation (gh_pages/presentation.html)
matching the official white TIT Main template + Neo-Brutalist content cards + official SVGs.
"""

from __future__ import annotations

from pathlib import Path

from presentation.logos_svg import TECH_LOGOS_SVG, TIT_HEADER_SVG


OUT_HTML = Path(__file__).resolve().parent.parent / "gh_pages" / "presentation.html"

TIT_COVER_SVG = """<svg viewBox="0 0 760 94" xmlns="http://www.w3.org/2000/svg">
  <rect width="760" height="94" fill="#FFFFFF"/>
  <circle cx="56" cy="40" r="24" fill="none" stroke="#B80000" stroke-width="4" stroke-dasharray="6 3"/>
  <circle cx="56" cy="40" r="15" fill="#FFFFFF" stroke="#B80000" stroke-width="2.5"/>
  <path d="M56 26 L59 35 L68 35 L61 41 L64 50 L56 44 L48 50 L51 41 L44 35 L53 35 Z" fill="#B80000"/>
  <text x="56" y="80" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="11" fill="#111111">Estd. : 1999</text>
  <line x1="108" y1="12" x2="108" y2="82" stroke="#888888" stroke-width="2"/>
  <text x="136" y="64" font-family="Georgia, serif" font-weight="900" font-size="58" fill="#B80000" letter-spacing="12">TIT</text>
  <line x1="365" y1="12" x2="365" y2="82" stroke="#888888" stroke-width="2"/>
  <text x="450" y="50" text-anchor="middle" font-family="Arial Black, sans-serif" font-weight="900" font-size="34" fill="#0099D8">NBA</text>
  <text x="450" y="72" text-anchor="middle" font-family="Arial, sans-serif" font-weight="800" font-size="12" fill="#0099D8">ACCREDITED</text>
  <line x1="538" y1="12" x2="538" y2="82" stroke="#888888" stroke-width="2"/>
  <text x="640" y="48" text-anchor="middle" font-family="Arial Black, sans-serif" font-weight="900" font-size="32" fill="#1D2951">nirf</text>
  <path d="M584 58 Q640 48 696 58" fill="none" stroke="#B80000" stroke-width="3.5"/>
  <text x="640" y="76" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="11" fill="#111111">2021-22 Ranking</text>
</svg>"""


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

    inner_hdr = f"""
      <div class="official-top-row">
        <div class="official-strip">{TIT_HEADER_SVG}</div>
      </div>
      <div class="official-divider"></div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>PPT — AI-Based Blood Pressure Trend Analysis | TIT MAIN</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js" defer></script>
  <style>
    :root {{
      --white: #ffffff;
      --black: #0d0d0d;
      --tit-red: #c00000;
      --tit-navy: #002060;
      --tit-green: #385723;
      --blue-soft: #e8f1fb;
      --red-soft: #fdf2f2;
      --yellow: #ffd60a;
      --green-soft: #eef8f2;
      --slate: #334155;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      background: #e5e7eb;
      color: var(--black);
      display: flex;
      flex-direction: column;
      min-height: 100vh;
    }}
    .deck-bar {{
      background: var(--tit-navy);
      color: var(--white);
      padding: 0.6rem 1.25rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      border-bottom: 3px solid var(--tit-red);
      flex-wrap: wrap;
    }}
    .deck-bar a, .deck-btn {{
      background: var(--yellow);
      color: var(--black);
      border: 2px solid var(--black);
      padding: 0.34rem 0.78rem;
      font-weight: 800;
      font-size: 0.84rem;
      text-decoration: none;
      cursor: pointer;
      box-shadow: 3px 3px 0 var(--black);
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
      min-height: 670px;
      background: var(--white);
      border: 3px solid var(--black);
      box-shadow: 9px 9px 0 var(--black);
      padding: 1rem 2rem 3rem;
      position: relative;
      flex-direction: column;
      gap: 0.85rem;
    }}
    .slide.active {{ display: flex; }}
    .official-top-row {{
      display: flex;
      justify-content: flex-end;
      align-items: center;
    }}
    .official-strip {{ width: min(640px, 100%); }}
    .official-strip svg, .tit-cover-wrap svg {{ width: 100%; height: auto; display: block; }}
    .official-divider {{ height: 2px; background: #888888; width: 100%; }}
    h1.tit-title {{
      margin: 0.1rem 0 0;
      font-size: 1.95rem;
      font-weight: 800;
      color: var(--tit-red);
    }}
    .sub {{ margin: -0.45rem 0 0.2rem; color: var(--tit-navy); font-weight: 700; font-size: 0.94rem; }}
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.1rem; }}
    .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.85rem; }}
    .b-box {{
      background: var(--white);
      border: 2.5px solid var(--black);
      box-shadow: 5px 5px 0 var(--black);
      padding: 0.95rem 1.1rem;
    }}
    .b-box.blue-soft {{ background: var(--blue-soft); }}
    .b-box.red-soft {{ background: var(--red-soft); }}
    .b-box.yellow {{ background: var(--yellow); }}
    .b-box.navy {{ background: var(--tit-navy); color: var(--white); }}
    .b-box.green-soft {{ background: var(--green-soft); }}
    .b-box h3 {{ margin: 0 0 0.45rem; font-size: 1.02rem; font-weight: 800; color: var(--tit-navy); }}
    .tag {{
      display: inline-block;
      background: var(--yellow);
      border: 2px solid var(--black);
      padding: 0.18rem 0.6rem;
      font-family: Consolas, monospace;
      font-weight: 800;
      font-size: 0.78rem;
      color: var(--black);
    }}
    .tag.red {{ background: var(--tit-red); color: var(--white); }}
    .tag.navy {{ background: var(--tit-navy); color: var(--white); }}
    ul.b-list {{ margin: 0.35rem 0 0; padding-left: 1.1rem; }}
    ul.b-list li {{ margin-bottom: 0.5rem; font-size: 0.92rem; color: var(--slate); }}
    ul.b-list li strong {{ color: var(--tit-navy); }}
    .brutal-logo-card {{
      display: flex;
      align-items: center;
      gap: 0.7rem;
      background: var(--white);
      border: 2.5px solid var(--black);
      box-shadow: 4px 4px 0 var(--black);
      padding: 0.52rem 0.72rem;
    }}
    .logo-svg-wrap {{ width: 40px; height: 40px; flex-shrink: 0; }}
    .logo-svg-wrap svg {{ width: 100%; height: 100%; display: block; }}
    .logo-title {{ font-weight: 800; font-size: 0.9rem; }}
    .logo-tag {{ font-family: Consolas, monospace; font-size: 0.7rem; color: var(--slate); font-weight: 700; }}
    table.b-table {{ width: 100%; border-collapse: collapse; font-size: 0.87rem; }}
    table.b-table th, table.b-table td {{
      border: 2px solid var(--black);
      padding: 0.52rem 0.68rem;
      text-align: left;
      vertical-align: top;
    }}
    table.b-table th {{ background: var(--tit-navy); color: var(--yellow); font-family: Consolas, monospace; }}
    .slide-footer {{
      position: absolute;
      bottom: 0.65rem; left: 2rem; right: 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 0.85rem;
      color: var(--black);
    }}
    .page-num {{ color: #7f7f7f; font-weight: 600; }}
    @media (max-width: 900px) {{
      .grid-2, .grid-4 {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header class="deck-bar">
    <div style="display:flex; align-items:center; gap:0.75rem;">
      <a href="./index.html">&larr; Back to Live App</a>
      <span style="font-family:Consolas,monospace; font-weight:700;">OFFICIAL TIT TEMPLATE // BRUTALIST EDITION</span>
    </div>
    <div style="display:flex; align-items:center; gap:0.5rem;">
      <button class="deck-btn secondary" id="prevBtn" type="button">&larr; Prev</button>
      <span id="slideCounter" style="font-family:Consolas,monospace; font-weight:800; padding:0 0.5rem;">1 / 11</span>
      <button class="deck-btn" id="nextBtn" type="button">Next &rarr;</button>
      <button class="deck-btn secondary" id="fsBtn" type="button">Fullscreen</button>
    </div>
  </header>

  <main class="deck-stage">
    <!-- SLIDE 1: OFFICIAL COVER -->
    <section class="slide active" data-slide="1">
      <div class="tit-cover-wrap" style="max-width:740px; margin:0.25rem auto 0;">{TIT_COVER_SVG}</div>
      <div style="text-align:center; margin-top:0.5rem;">
        <h1 class="tit-title" style="font-size:2.25rem;">AI-Based Blood Pressure Trend Analysis</h1>
        <p class="sub" style="margin-top:0.35rem;">
          Longitudinal Monitoring, 2017 AHA/ACC Staging, Anomaly Detection, Grounded Groq AI &amp; 3D Telemetry
        </p>
      </div>

      <div class="grid-2" style="margin-top:0.5rem;">
        <div class="b-box">
          <span class="tag red">PRESENTED BY // 01</span>
          <div style="margin-top:0.7rem; font-weight:800; color:var(--tit-navy); line-height:1.65; font-size:1.02rem;">
            Name: PRINCE KUMAR<br/>
            Enrolment No: 0111AS241101<br/>
            Semester: 5th<br/>
            Course/Branch: CSE(AIDS)<br/>
            College: TIT MAIN
          </div>
        </div>
        <div class="b-box">
          <span class="tag navy">PRESENTED BY // 02</span>
          <div style="margin-top:0.7rem; font-weight:800; color:var(--tit-navy); line-height:1.65; font-size:1.02rem;">
            Name: PRINCE RAGUWANSHI<br/>
            Enrolment No: 0111AS241102<br/>
            Semester: 5th<br/>
            Course/Branch: CSE(AIDS)<br/>
            College: TIT MAIN
          </div>
        </div>
      </div>

      <div class="b-box blue-soft" style="max-width:650px; margin:0.5rem auto 0; text-align:center;">
        <div style="font-size:1.15rem; font-weight:800; color:var(--tit-green);">
          Guided By: Prof. Ritu Patel<br/>
          <span style="font-size:0.95rem;">Department: CSE (AI &amp; Data Science) &mdash; TIT MAIN</span>
        </div>
      </div>
    </section>

    <!-- SLIDE 2: TABLE OF CONTENTS -->
    <section class="slide" data-slide="2">
      {inner_hdr}
      <h1 class="tit-title">Table of Contents</h1>
      <p class="sub">Complete 8-section technical walkthrough from problem framing to verified deployment.</p>
      <div class="grid-2">
        <div class="b-box blue-soft"><h3>1. Introduction</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">Problem statement, clinical context, objectives, scope &amp; medical safety boundary.</p></div>
        <div class="b-box"><h3>2. Literature Review</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">Comparison of diaries, cuff apps, black-box ML &amp; research gaps solved.</p></div>
        <div class="b-box red-soft"><h3>3. System Design / Methodology</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">3-tier architecture, 8-table MySQL schema, OLS math, AHA &amp; Z-score rules.</p></div>
        <div class="b-box"><h3>4. Technologies Used</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">Official SVG tech stack: Python, Flask, MySQL, Chart.js, Groq AI, Pytest.</p></div>
        <div class="b-box"><h3>5. Implementation</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">Modular backend, ai_engine, Interactive 3D Canvas &amp; GitHub Pages edition.</p></div>
        <div class="b-box blue-soft"><h3>6. Testing, Results</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">26/26 local Pytest suite, 20/20 GitHub Actions CI &amp; TC-01..TC-15 acceptance matrix.</p></div>
        <div class="b-box"><h3>7. Conclusion &amp; Future Enhancement Scope</h3><p style="margin:0;color:var(--slate);font-size:0.88rem;">Takeaways, BLE cuff integration, lifestyle tagging &amp; cloud DB scaling.</p></div>
        <div class="b-box yellow"><h3>8. References / Bibliography</h3><p style="margin:0;color:var(--black);font-size:0.88rem;">2017 ACC/AHA Guideline, Isolation Forest, Flask, Groq &amp; DPDP Act 2023.</p></div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">2</span></div>
    </section>

    <!-- SLIDE 3: INTRODUCTION -->
    <section class="slide" data-slide="3">
      {inner_hdr}
      <h1 class="tit-title">Introduction</h1>
      <p class="sub">Context, problem statement, objectives, scope, and report roadmap.</p>
      <div class="grid-2">
        <div class="b-box">
          <span class="tag red">PROBLEM STATEMENT</span>
          <ul class="b-list" style="margin-top:0.65rem;">
            <li><strong>Isolated Snapshots Mislead:</strong> Single BP readings swing due to posture, stress, or white-coat effects, hiding upward drift.</li>
            <li><strong>Fragmented Manual Logs:</strong> Notebooks and spreadsheets lack moving averages, AHA staging, or circadian separation.</li>
            <li><strong>Unexplained Spikes:</strong> Basic trackers fail to flag statistically anomalous readings relative to personal baselines.</li>
            <li><strong>Sharing Friction:</strong> Organizing historical summaries with privacy consent prior to medical visits requires manual effort.</li>
          </ul>
        </div>
        <div class="b-box blue-soft">
          <span class="tag navy">OBJECTIVES &amp; SOLUTION</span>
          <ul class="b-list" style="margin-top:0.65rem;">
            <li><strong>Easy Data Input:</strong> CSV drag-and-drop import, 4 built-in clinical demo scenarios, and validated manual entry.</li>
            <li><strong>Deterministic Engine:</strong> 2017 AHA/ACC staging, rolling moving averages, OLS regression slopes &amp; Z-score anomalies.</li>
            <li><strong>Grounded AI Assistant:</strong> Groq LLM (<code>openai/gpt-oss-20b</code>) answers user questions strictly from verified metrics.</li>
            <li><strong>Consent &amp; PDF Reports:</strong> Role-based access (Patient, Doctor, Admin) with instant revocation &amp; vector-chart PDFs.</li>
          </ul>
        </div>
      </div>
      <div class="b-box yellow">
        <strong>CLINICAL SAFETY BOUNDARY:</strong> Educational monitoring and trend-analysis tool — NOT a medical device. Automatically flags readings &gt;180/120 mmHg with urgent medical guidance and never prescribes medication.
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">3</span></div>
    </section>

    <!-- SLIDE 4: LITERATURE REVIEW -->
    <section class="slide" data-slide="4">
      {inner_hdr}
      <h1 class="tit-title">Literature Review</h1>
      <p class="sub">Existing work, papers, comparisons, and research/product gaps.</p>
      <table class="b-table">
        <thead>
          <tr><th>Existing System / Paper</th><th>Strengths</th><th>Identified Limitations &amp; Gaps</th><th>Our Platform Solution</th></tr>
        </thead>
        <tbody>
          <tr><td><strong>Paper BP Diaries &amp; Excel</strong></td><td>Simple manual entry</td><td>No AHA staging, no moving averages, difficult doctor sharing</td><td style="background:var(--green-soft);">Automated stats, 7-pt MA &amp; 1-click PDF export</td></tr>
          <tr><td><strong>Device Companion Apps</strong></td><td>BLE cuff sync &amp; storage</td><td>Vendor lock-in, no trend slope math, no interactive AI Q&amp;A</td><td style="background:var(--green-soft);">Open CSV import + 3D explorer + Groq AI Q&amp;A</td></tr>
          <tr><td><strong>Black-Box Deep Learning (LSTM)</strong></td><td>Strong on large ICU sets</td><td>Needs thousands of samples; unexplainable in clinical viva</td><td style="background:var(--green-soft);">Transparent OLS regression + Z-score on small logs</td></tr>
          <tr><td><strong>Generic LLM Health Bots</strong></td><td>Fluent natural language</td><td>Prone to numeric hallucinations &amp; unsafe diagnostic claims</td><td style="background:var(--green-soft);">Strict Appendix-B JSON contract grounds every answer</td></tr>
        </tbody>
      </table>
      <div class="b-box red-soft">
        <strong style="color:var(--tit-red);">RESEARCH GAP ADDRESSED:</strong> Combining small-data statistical explainability, deterministic AHA safety bounds, patient-controlled doctor consent, and zero-hallucination AI narration.
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">4</span></div>
    </section>

    <!-- SLIDE 5: SYSTEM DESIGN / METHODOLOGY -->
    <section class="slide" data-slide="5">
      {inner_hdr}
      <h1 class="tit-title">System Design / Methodology</h1>
      <p class="sub">Architecture, relational schema, algorithms, and analytical workflow.</p>
      <div class="grid-2">
        <div class="b-box">
          <h3>3-Tier Architecture &amp; 8-Table Schema</h3>
          <div style="display:flex; flex-direction:column; gap:0.48rem; font-size:0.85rem;">
            <div class="b-box" style="padding:0.52rem; box-shadow:3px 3px 0 #000;"><strong>1. Presentation:</strong> HTML5 / CSS3 / Vanilla JS / Chart.js / 3D Canvas</div>
            <div class="b-box blue-soft" style="padding:0.52rem; box-shadow:3px 3px 0 #000;"><strong>2. Flask API &amp; RBAC:</strong> Bcrypt, HttpOnly Cookie, X-CSRFToken, Rate Limit</div>
            <div class="b-box red-soft" style="padding:0.52rem; box-shadow:3px 3px 0 #000;"><strong>3. Pure-Python AI Engine + Groq:</strong> Deterministic Stats &rarr; Grounded LLM</div>
            <div class="b-box navy" style="padding:0.52rem; box-shadow:3px 3px 0 var(--tit-red);"><strong>4. MySQL / SQLite:</strong> users, patient_profiles, doctor_profiles, bp_readings, doctor_access, doctor_notes, reports, audit_logs</div>
          </div>
        </div>
        <div style="display:flex; flex-direction:column; gap:0.6rem;">
          <div class="b-box blue-soft" style="padding:0.68rem;"><strong>1. 2017 AHA/ACC Rules:</strong> Crisis (&gt;180/&gt;120) &rarr; Stage 2 (&ge;140/&ge;90) &rarr; Stage 1 (130-139/80-89) &rarr; Elevated (120-129 &amp; &lt;80) &rarr; Normal.</div>
          <div class="b-box" style="padding:0.68rem;"><strong>2. OLS Trend Slope:</strong> Fits linear slope (mmHg/week) with neutral tolerance &plusmn;0.8/wk; returns <em>Insufficient data</em> if &lt;5 readings or &lt;3 days.</div>
          <div class="b-box red-soft" style="padding:0.68rem;"><strong>3. Anomaly Detection:</strong> Flags |Z| &ge; 2.2, multi-vital Euclidean Z-distance &ge; 3.2, and Isolation Forest (in Streamlit workbench).</div>
          <div class="b-box yellow" style="padding:0.68rem;"><strong>4. Grounded AI Layer:</strong> Groq <code>openai/gpt-oss-20b</code> receives only verified JSON metrics + automatic deterministic template fallback.</div>
        </div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">5</span></div>
    </section>

    <!-- SLIDE 6: TECHNOLOGIES USED -->
    <section class="slide" data-slide="6">
      {inner_hdr}
      <h1 class="tit-title">Technologies Used</h1>
      <p class="sub">Official SVG stack spanning AI/ML, Generative AI, full-stack web APIs, 3D graphics, testing &amp; cloud hosting.</p>
      <div class="grid-4">
        {logos_grid_html}
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">6</span></div>
    </section>

    <!-- SLIDE 7: IMPLEMENTATION -->
    <section class="slide" data-slide="7">
      {inner_hdr}
      <h1 class="tit-title">Implementation</h1>
      <p class="sub">Modules, key logic, security setup, and end-to-end integration.</p>
      <div class="grid-2">
        <div class="b-box">
          <span class="tag navy">CORE MODULES</span>
          <ul class="b-list" style="margin-top:0.65rem;">
            <li><strong><code>ai_engine/</code>:</strong> Pure-Python preprocessing, AHA staging, moving averages, OLS regression &amp; Z-score anomaly detector.</li>
            <li><strong><code>backend/routes/</code>:</strong> Auth/CSRF, BP CRUD + 2-min duplicate guard, CSV import, Sample loader, Groq AI chat, Doctor consent, Admin &amp; PDF.</li>
            <li><strong><code>frontend/</code> &amp; <code>gh_pages/</code>:</strong> Minimalist blue/white/red UI, graphic SVGs, Chart.js &amp; zero-dependency 3D Canvas explorer.</li>
            <li><strong><code>app.py</code> (Streamlit):</strong> Standalone analytics workbench with 7-day Ridge Regression forecast.</li>
          </ul>
        </div>
        <div class="b-box">
          <h3>Sample 90-Day Trend Preview (Chart.js / Live Data)</h3>
          <div style="height:245px;"><canvas id="pptTrendPreview"></canvas></div>
          <p style="margin:0.45rem 0 0; font-size:0.82rem; color:var(--slate);">Shows gradual upward systolic drift, 7-pt moving average smoothing, and flagged evening spikes.</p>
        </div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">7</span></div>
    </section>

    <!-- SLIDE 8: TESTING, RESULTS -->
    <section class="slide" data-slide="8">
      {inner_hdr}
      <h1 class="tit-title">Testing, Results</h1>
      <p class="sub">Test cases, metrics, verification coverage, and error analysis.</p>
      <div class="grid-4">
        <div class="b-box navy"><div style="font-size:1.55rem;font-weight:900;">26 / 26</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">LOCAL PYTEST PASSED</div></div>
        <div class="b-box green-soft"><div style="font-size:1.55rem;font-weight:900;color:#166534;">20 / 20</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">GITHUB ACTIONS CI</div></div>
        <div class="b-box red-soft"><div style="font-size:1.55rem;font-weight:900;color:var(--tit-red);">15 / 15</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">PRD CASES (TC01-TC15)</div></div>
        <div class="b-box yellow"><div style="font-size:1.55rem;font-weight:900;">0 LEAKS</div><div style="font-family:Consolas,monospace;font-size:0.78rem;">SECRET SCAN CLEAN</div></div>
      </div>
      <div class="b-box">
        <ul class="b-list">
          <li><strong>TC-01 &amp; TC-02 (Security):</strong> Bcrypt hashing verified; admin self-signup denied (403); missing CSRF denied (403); login rate limit triggers 429.</li>
          <li><strong>TC-03 – TC-06 (Data Integrity):</strong> Rejects impossible BP (SBP &le; DBP), malformed CSVs &amp; cross-user edits (403); soft deletes preserve audit history.</li>
          <li><strong>TC-07 – TC-10 (Analytics &amp; AI):</strong> Summary stats match independent math; &lt;5 readings returns <em>Insufficient data</em>; &gt;180/120 triggers crisis banner.</li>
          <li><strong>TC-11 – TC-15 (Consent &amp; PDF):</strong> Unverified/unshared doctors denied (403); revocation blocks immediately; Admin blocked from BP logs; PDF renders vector chart.</li>
        </ul>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">8</span></div>
    </section>

    <!-- SLIDE 9: CONCLUSION & FUTURE SCOPE -->
    <section class="slide" data-slide="9">
      {inner_hdr}
      <h1 class="tit-title">Conclusion &amp; Future Enhancement Scope</h1>
      <p class="sub">Key takeaways, limitations, and next steps.</p>
      <div class="grid-2">
        <div class="b-box blue-soft">
          <span class="tag navy">CONCLUSION</span>
          <ul class="b-list" style="margin-top:0.65rem;">
            <li>Transforms disconnected daily cuff readings into clear longitudinal trends, moving averages &amp; AHA stages.</li>
            <li>Deterministic engine + grounded Groq AI ensures zero hallucinated clinical numbers.</li>
            <li>Server-side RBAC + consent revocation protects sensitive personal health data.</li>
            <li>Deployed across GitHub Pages, Flask + MySQL/SQLite, Vercel &amp; Streamlit.</li>
          </ul>
        </div>
        <div class="b-box">
          <span class="tag red">FUTURE SCOPE</span>
          <ul class="b-list" style="margin-top:0.65rem;">
            <li><strong>BLE Cuff Sync:</strong> Direct Web Bluetooth integration with smart BP monitors.</li>
            <li><strong>Lifestyle Correlation:</strong> Medication, sodium, sleep &amp; exercise tags with quantified delta analytics.</li>
            <li><strong>Walk-Forward Backtesting:</strong> Rolling holdout evaluation of 7-day Ridge / exponential-smoothing forecasts.</li>
            <li><strong>Production Compliance:</strong> Managed cloud MySQL/Postgres &amp; India DPDP Act consent export workflows.</li>
          </ul>
        </div>
      </div>
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">9</span></div>
    </section>

    <!-- SLIDE 10: REFERENCES -->
    <section class="slide" data-slide="10">
      {inner_hdr}
      <h1 class="tit-title">References / Bibliography</h1>
      <p class="sub">Cited papers, clinical guidelines, docs, and regulatory standards.</p>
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
      <div class="slide-footer"><span>www.tit.edu.in</span><span class="page-num">10</span></div>
    </section>

    <!-- SLIDE 11: OFFICIAL THANK YOU -->
    <section class="slide" data-slide="11" style="justify-content:center; align-items:center; text-align:center;">
      <div style="font-size:4.4rem; font-style:italic; color:var(--tit-red); font-weight:400; margin-bottom:2rem;">Thank you!</div>
      <div class="b-box blue-soft" style="max-width:760px;">
        <div style="font-weight:800; color:var(--tit-navy); line-height:1.65;">
          PRINCE KUMAR (0111AS241101) &amp; PRINCE RAGUWANSHI (0111AS241102) &bull; Guided By: PROF. RITU PATEL<br/>
          CSE (AIDS) &bull; 5th Semester &bull; TIT MAIN &bull; github.com/princesingh9065608530-bot/BP-Trend
        </div>
      </div>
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
    print("Generated Official-Template Web Presentation:", p)
