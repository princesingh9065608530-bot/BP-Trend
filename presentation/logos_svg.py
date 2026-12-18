"""Official tech-stack & institutional SVG logo definitions for both Web PPT and PPTX assets."""

from __future__ import annotations


TECH_LOGOS_SVG: dict[str, dict[str, str]] = {
    "python": {
        "label": "Python 3.14",
        "color": "#3776AB",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <path fill="#3776AB" d="M31.9 6C19 6 19.8 11.6 19.8 11.6v5.8h12.3v1.7H15S6 18.1 6 31.3s7.9 12.7 7.9 12.7h4.7v-6.1s-.3-7.9 7.8-7.9h13.4s7.5.1 7.5-7.3V13.4S48.4 6 31.9 6zm-6.8 4.4a2.3 2.3 0 1 1 0 4.6 2.3 2.3 0 0 1 0-4.6z"/>
  <path fill="#FFD43B" d="M32.1 58c12.9 0 12.1-5.6 12.1-5.6v-5.8H31.9v-1.7H49s9 1 9-12.2-7.9-12.7-7.9-12.7h-4.7v6.1s.3 7.9-7.8 7.9H24.2s-7.5-.1-7.5 7.3v9.3S15.6 58 32.1 58zm6.8-4.4a2.3 2.3 0 1 1 0-4.6 2.3 2.3 0 0 1 0 4.6z"/>
</svg>""",
    },
    "flask": {
        "label": "Flask REST",
        "color": "#111111",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="6" y="6" width="52" height="52" rx="10" fill="#111111"/>
  <path fill="#FFFFFF" d="M26 16h12v4h-3v10l10 16c1.1 1.8-.2 4-2.3 4H21.3c-2.1 0-3.4-2.2-2.3-4l10-16V20h-3v-4zm5 16l-7.2 12h16.4L33 32V20h-2v12z"/>
  <circle cx="32" cy="40" r="2.2" fill="#E53935"/>
</svg>""",
    },
    "html5": {
        "label": "HTML5",
        "color": "#E34F26",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <polygon fill="#E34F26" points="10,8 54,8 50,50 32,56 14,50"/>
  <polygon fill="#EF652A" points="32,12 50,12 46.8,47 32,51.5"/>
  <polygon fill="#FFFFFF" points="32,22 21,22 21.7,29 32,29 32,35 22.3,35 23,41.5 32,44 32,49.5 18.5,45.5 16.5,17 32,17"/>
  <polygon fill="#EBEBEB" points="32,22 43,22 42.4,27 32,27 32,31 42,31 40.5,45.5 32,49.5 32,44 37.5,42 38,35 32,35"/>
</svg>""",
    },
    "css3": {
        "label": "CSS3",
        "color": "#1572B6",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <polygon fill="#1572B6" points="10,8 54,8 50,50 32,56 14,50"/>
  <polygon fill="#33A9DC" points="32,12 50,12 46.8,47 32,51.5"/>
  <polygon fill="#FFFFFF" points="18,19 46,19 45,25 32,30 44.5,30 42.5,45 32,48.5 21.5,45 20.8,38 26.5,38 27,41.5 32,43 37,41.5 37.6,35 20,35 19.5,29.5 32,24.5 18.5,24.5"/>
</svg>""",
    },
    "javascript": {
        "label": "JavaScript",
        "color": "#F7DF1E",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="6" y="6" width="52" height="52" rx="4" fill="#F7DF1E" stroke="#111111" stroke-width="2.5"/>
  <path fill="#111111" d="M29 31v15.5c0 4.2-2.2 6.5-5.8 6.5-2.6 0-4.5-1.1-5.6-2.9l3.3-2c.6 1 1.3 1.5 2.2 1.5 1.3 0 2-.7 2-2.6V31H29zm11.2 18.4c2.4 0 3.7-1.1 3.7-2.6 0-1.6-1.2-2.3-3.4-3.2l-1.2-.5c-3.5-1.5-5.6-3.4-5.6-7.2 0-3.6 2.8-6.3 7.1-6.3 3.1 0 5.3 1.1 6.9 3.9l-3.6 2.3c-.8-1.4-1.7-2-3.2-2-1.5 0-2.4.9-2.4 2 0 1.4.9 2 3 2.9l1.2.5c4.1 1.7 6.3 3.5 6.3 7.5 0 4.3-3.4 6.7-8 6.7-4.5 0-7.4-2.1-8.8-4.9l3.8-2.2c.8 1.6 2 3.1 4.2 3.1z"/>
</svg>""",
    },
    "chartjs": {
        "label": "Chart.js",
        "color": "#FF6384",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <polygon fill="#FFFFFF" stroke="#111111" stroke-width="2.5" points="32,6 55,19 55,45 32,58 9,45 9,19"/>
  <path fill="#FF6384" fill-opacity="0.85" d="M12 42 L22 26 L34 34 L52 18 L52 43 L32 54 L12 43 Z"/>
  <path fill="#36A2EB" fill-opacity="0.72" d="M12 44 L26 35 L39 22 L52 30 L52 43 L32 54 Z"/>
</svg>""",
    },
    "mysql": {
        "label": "MySQL 8",
        "color": "#00758F",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="6" y="10" width="52" height="44" rx="8" fill="#00758F"/>
  <path fill="none" stroke="#F29111" stroke-width="3.5" stroke-linecap="round" d="M16 41c4-11 11-19 20-19 6 0 10 3 12 8-3 0-6 2-7 5-4-4-11-3-16 6z"/>
  <text x="32" y="50" text-anchor="middle" font-family="Arial, sans-serif" font-weight="bold" font-size="11" fill="#FFFFFF">MySQL</text>
</svg>""",
    },
    "sqlalchemy": {
        "label": "SQLAlchemy",
        "color": "#D71F00",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="6" y="10" width="52" height="44" rx="6" fill="#1F2937"/>
  <ellipse cx="32" cy="24" rx="16" ry="5" fill="#D71F00"/>
  <path fill="#FFFFFF" d="M16 26v13c0 2.8 7.2 5 16 5s16-2.2 16-5V26c-3.5 2.1-9.5 3.2-16 3.2S19.5 28.1 16 26z"/>
  <text x="32" y="39" text-anchor="middle" font-family="Arial, sans-serif" font-weight="bold" font-size="9" fill="#111111">ORM</text>
</svg>""",
    },
    "groq": {
        "label": "Groq AI",
        "color": "#F55036",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="6" y="6" width="52" height="52" rx="12" fill="#F55036"/>
  <circle cx="32" cy="30" r="14" fill="none" stroke="#FFFFFF" stroke-width="5"/>
  <path fill="#FFFFFF" d="M32 28h14v11c0 7-5 12-12 12v-5c4 0 7-2.5 7-7v-6H32v-5z"/>
</svg>""",
    },
    "scikitlearn": {
        "label": "Scikit-learn",
        "color": "#F7931E",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <circle cx="24" cy="34" r="15" fill="#3499CD" fill-opacity="0.88"/>
  <circle cx="40" cy="30" r="15" fill="#F7931E" fill-opacity="0.88"/>
  <text x="32" y="37" text-anchor="middle" font-family="Arial, sans-serif" font-weight="bold" font-size="11" fill="#111111">sklearn</text>
</svg>""",
    },
    "pytest": {
        "label": "Pytest",
        "color": "#0A9EDC",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="10" y="10" width="9" height="44" rx="2" fill="#0A9EDC"/>
  <rect x="23" y="10" width="9" height="34" rx="2" fill="#46B949"/>
  <rect x="36" y="10" width="9" height="24" rx="2" fill="#F7DF1E"/>
  <rect x="49" y="10" width="9" height="16" rx="2" fill="#E53935"/>
  <rect x="8" y="10" width="52" height="6" rx="2" fill="#111111"/>
</svg>""",
    },
    "github": {
        "label": "GitHub + Pages",
        "color": "#181717",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <path fill="#181717" d="M32 7C18.2 7 7 18.2 7 32c0 11 7.2 20.4 17.1 23.7 1.2.2 1.7-.5 1.7-1.2v-4.3c-7 1.5-8.4-3-8.4-3-1.1-2.9-2.8-3.7-2.8-3.7-2.3-1.5.2-1.5.2-1.5 2.5.2 3.8 2.6 3.8 2.6 2.2 3.8 5.9 2.7 7.3 2.1.2-1.6.9-2.7 1.6-3.3-5.6-.6-11.4-2.8-11.4-12.3 0-2.7 1-5 2.6-6.7-.3-.6-1.1-3.2.2-6.6 0 0 2.1-.7 6.9 2.6 2-.6 4.1-.8 6.2-.8s4.3.3 6.2.8c4.8-3.2 6.9-2.6 6.9-2.6 1.4 3.4.5 6 .2 6.6 1.6 1.8 2.6 4 2.6 6.7 0 9.6-5.8 11.7-11.4 12.3.9.8 1.7 2.3 1.7 4.7v6.9c0 .7.4 1.5 1.7 1.2C49.8 52.4 57 43 57 32 57 18.2 45.8 7 32 7z"/>
</svg>""",
    },
    "streamlit": {
        "label": "Streamlit",
        "color": "#FF4B4B",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <polygon fill="#FF4B4B" points="32,14 56,30 48,50 16,50 8,30"/>
  <polygon fill="#FF8C8C" points="32,14 48,50 16,50"/>
  <circle cx="32" cy="14" r="3.5" fill="#111111"/>
  <circle cx="8" cy="30" r="3.5" fill="#111111"/>
  <circle cx="56" cy="30" r="3.5" fill="#111111"/>
</svg>""",
    },
    "vercel": {
        "label": "Vercel",
        "color": "#000000",
        "svg": """<svg viewBox="0 0 64 64" xmlns="http://www.w3.org/2000/svg">
  <rect x="6" y="6" width="52" height="52" rx="10" fill="#FFFFFF" stroke="#111111" stroke-width="2.5"/>
  <polygon fill="#111111" points="32,15 51,48 13,48"/>
</svg>""",
    },
}


TIT_HEADER_SVG = """<svg viewBox="0 0 820 82" xmlns="http://www.w3.org/2000/svg">
  <rect width="820" height="82" fill="#FFFFFF"/>
  <!-- TIT Gear Emblem -->
  <circle cx="46" cy="36" r="24" fill="none" stroke="#B80000" stroke-width="4" stroke-dasharray="6 3"/>
  <circle cx="46" cy="36" r="16" fill="#FFFFFF" stroke="#B80000" stroke-width="2.5"/>
  <path d="M46 22 L49 32 L59 32 L51 38 L54 48 L46 42 L38 48 L41 38 L33 32 L43 32 Z" fill="#B80000"/>
  <text x="46" y="72" text-anchor="middle" font-family="Georgia, serif" font-weight="700" font-size="10" fill="#111111">Estd. : 1999</text>
  <line x1="88" y1="10" x2="88" y2="72" stroke="#888888" stroke-width="2"/>
  <!-- T I T Wordmark -->
  <text x="108" y="56" font-family="Georgia, serif" font-weight="900" font-size="52" fill="#B80000" letter-spacing="10">TIT</text>
  <text x="108" y="74" font-family="Arial, sans-serif" font-weight="700" font-size="11" fill="#111111">Autonomous Institute by UGC</text>
  <line x1="330" y1="10" x2="330" y2="72" stroke="#888888" stroke-width="2"/>
  <!-- NBA Accredited -->
  <text x="390" y="46" text-anchor="middle" font-family="Arial Black, sans-serif" font-weight="900" font-size="30" fill="#0099D8">NBA</text>
  <text x="390" y="66" text-anchor="middle" font-family="Arial, sans-serif" font-weight="800" font-size="11" fill="#0099D8">ACCREDITED</text>
  <line x1="452" y1="10" x2="452" y2="72" stroke="#888888" stroke-width="2"/>
  <!-- NIRF -->
  <text x="514" y="44" text-anchor="middle" font-family="Arial Black, sans-serif" font-weight="900" font-size="27" fill="#1D2951">nirf</text>
  <path d="M472 52 Q514 44 556 52" fill="none" stroke="#B80000" stroke-width="3"/>
  <text x="514" y="68" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="10" fill="#111111">2021-22 Ranking</text>
  <line x1="574" y1="10" x2="574" y2="72" stroke="#888888" stroke-width="2"/>
  <!-- 27 Years + Unbeatable Placements -->
  <circle cx="614" cy="40" r="24" fill="#FFF8E1" stroke="#D97706" stroke-width="3"/>
  <text x="614" y="44" text-anchor="middle" font-family="Arial Black, sans-serif" font-weight="900" font-size="18" fill="#B80000">27</text>
  <text x="614" y="56" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="6.5" fill="#111111">YEARS</text>
  <text x="650" y="37" font-family="Arial Black, sans-serif" font-weight="900" font-size="19" fill="#B80000">UNBEATABLE</text>
  <text x="650" y="59" font-family="Arial Black, sans-serif" font-weight="900" font-size="19" fill="#111111">PLACEMENTS</text>
</svg>"""
