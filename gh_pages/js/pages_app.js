/* Controller for the GitHub Pages interactive static edition. */

const STORAGE_KEY = "bp_trend_gh_pages_readings_v1";
const GROQ_SESSION_KEY = "bp_trend_gh_pages_groq_key";

let allReadings = [];
let currentContract = null;
let explorer3D = null;
let bpChart = null;
let pulseChart = null;
let catChart = null;
let aiHistory = [];

const SAMPLE_DESCRIPTIONS = {
  sample_csv: "Loads the bundled 90-day sample_bp_data.csv dataset (166 readings).",
  gradual_rise: "90-day synthetic dataset with gradual upward systolic drift and evening spikes.",
  stable: "60-day synthetic healthy baseline centered near 116/75 mmHg.",
  crisis: "45-day synthetic demo including an acute >180/120 reading for crisis alert testing.",
};

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

function catBadgeClass(cat) {
  if (cat === "Normal") return "cat-normal";
  if (cat === "Elevated") return "cat-elevated";
  if (cat === "Hypertension Stage 1") return "cat-stage1";
  if (cat === "Hypertension Stage 2") return "cat-stage2";
  if (cat === "Hypertensive Crisis") return "cat-crisis";
  return "";
}

function showStatus(msg, isError = false) {
  const el = document.getElementById("statusBanner");
  el.textContent = msg;
  el.className = isError ? "banner banner-error" : "banner banner-success";
}

function saveReadings() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(allReadings));
}

function getFilteredReadings() {
  const start = document.getElementById("startDate").value;
  const end = document.getElementById("endDate").value;
  return allReadings.filter((r) => {
    const d = r.recorded_at.slice(0, 10);
    if (start && d < start) return false;
    if (end && d > end) return false;
    return true;
  });
}

function applyPresetDates(preset) {
  const s = document.getElementById("startDate");
  const e = document.getElementById("endDate");
  if (preset === "all") {
    s.value = "";
    e.value = "";
    return;
  }
  const days = Number(preset);
  const end = new Date();
  const start = new Date();
  start.setDate(end.getDate() - days);
  s.value = start.toISOString().slice(0, 10);
  e.value = end.toISOString().slice(0, 10);
}

function renderCharts(contract) {
  if (typeof Chart === "undefined") return;
  const series = contract.series || [];
  const anomalyIds = new Set((contract.anomalies || []).map((a) => a.id));
  const labels = series.map((p) =>
    new Date(p.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" })
  );

  if (bpChart) bpChart.destroy();
  bpChart = new Chart(document.getElementById("bpTrendChart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Systolic (mmHg)",
          data: series.map((p) => p.systolic),
          borderColor: "rgba(198, 40, 40, 0.42)",
          borderWidth: 1.4,
          pointRadius: 2.8,
          tension: 0.15,
        },
        {
          label: `Systolic ${contract.window}-pt MA`,
          data: series.map((p) => p.sys_ma),
          borderColor: "#c62828",
          borderWidth: 2.6,
          pointRadius: 0,
          tension: 0.25,
        },
        {
          label: "Diastolic (mmHg)",
          data: series.map((p) => p.diastolic),
          borderColor: "rgba(21, 87, 153, 0.42)",
          borderWidth: 1.4,
          pointRadius: 2.8,
          tension: 0.15,
        },
        {
          label: `Diastolic ${contract.window}-pt MA`,
          data: series.map((p) => p.dia_ma),
          borderColor: "#155799",
          borderWidth: 2.6,
          pointRadius: 0,
          tension: 0.25,
        },
        {
          label: "Flagged Anomaly",
          data: series.map((p) => (anomalyIds.has(p.id) ? p.systolic : null)),
          borderColor: "#0b2239",
          backgroundColor: "#d99b26",
          pointRadius: 6,
          pointStyle: "rectRot",
          showLine: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      scales: { y: { title: { display: true, text: "mmHg" } } },
    },
  });

  if (pulseChart) pulseChart.destroy();
  pulseChart = new Chart(document.getElementById("pulseChart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        { label: "Pulse (bpm)", data: series.map((p) => p.pulse), borderColor: "rgba(21, 87, 153, 0.45)", borderWidth: 1.4, pointRadius: 2.5 },
        { label: `Pulse ${contract.window}-pt MA`, data: series.map((p) => p.pulse_ma), borderColor: "#0e4277", borderWidth: 2.4, pointRadius: 0 },
      ],
    },
    options: { responsive: true, maintainAspectRatio: false },
  });

  const dist = contract.category_distribution || {};
  const cats = window.BPEngine.AHA_CATEGORIES;
  if (catChart) catChart.destroy();
  catChart = new Chart(document.getElementById("categoryChart"), {
    type: "bar",
    data: {
      labels: cats,
      datasets: [
        {
          data: cats.map((k) => dist[k] || 0),
          backgroundColor: ["#1b7a4b", "#d99b26", "#e0701b", "#c62828", "#8e1313"],
          borderRadius: 5,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
}

async function refreshAI(question = null) {
  const key = sessionStorage.getItem(GROQ_SESSION_KEY) || "";
  const badge = document.getElementById("aiProviderBadge");
  const summaryCard = document.getElementById("aiSummaryCard");
  const chatLog = document.getElementById("aiChatLog");

  if (!question) {
    summaryCard.textContent = "Generating trend summary...";
  } else {
    const uDiv = document.createElement("div");
    uDiv.className = "chat-msg user";
    uDiv.textContent = question;
    chatLog.appendChild(uDiv);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  const res = await window.BPEngine.askBrowserAI(currentContract, question, key, aiHistory);
  badge.textContent = res.provider === "groq" ? `Groq AI (${res.model})` : "Deterministic Engine";
  badge.className = res.provider === "groq" ? "badge" : "badge badge-red";

  if (!question) {
    summaryCard.textContent = res.answer;
  } else {
    aiHistory.push({ role: "user", content: question });
    aiHistory.push({ role: "assistant", content: res.answer });
    const aDiv = document.createElement("div");
    aDiv.className = "chat-msg assistant";
    aDiv.textContent = res.answer;
    chatLog.appendChild(aDiv);
    chatLog.scrollTop = chatLog.scrollHeight;
  }
}

function renderAll(refreshAiSummary = true) {
  const win = Number(document.getElementById("maWindow").value) || 7;
  const filtered = getFilteredReadings();
  currentContract = window.BPEngine.analyzeReadings(filtered, win);

  const c = currentContract;
  const latest = c.series.length ? c.series[c.series.length - 1] : null;
  if (latest) {
    document.getElementById("kpiLatest").textContent = `${latest.systolic}/${latest.diastolic} mmHg`;
    document.getElementById("kpiLatestSub").innerHTML =
      `<span class="badge ${catBadgeClass(latest.bp_category)}">${escapeHtml(latest.bp_category)}</span> &middot; ${escapeHtml(new Date(latest.recorded_at).toLocaleDateString())}`;
  } else {
    document.getElementById("kpiLatest").textContent = "--";
    document.getElementById("kpiLatestSub").textContent = "No readings";
  }

  if (c.readings_count > 0) {
    document.getElementById("kpiAvg").textContent = `${c.systolic.average}/${c.diastolic.average} mmHg`;
    const delta = c.period_delta ? ` | Shift ${c.period_delta.systolic_delta >= 0 ? "+" : ""}${c.period_delta.systolic_delta} mmHg` : "";
    document.getElementById("kpiAvgSub").textContent = `${c.readings_count} reading(s)${delta}`;
  } else {
    document.getElementById("kpiAvg").textContent = "--";
    document.getElementById("kpiAvgSub").textContent = "0 readings";
  }

  const sysT = c.systolic ? c.systolic.trend.charAt(0).toUpperCase() + c.systolic.trend.slice(1) : "Insufficient data";
  const diaT = c.diastolic ? c.diastolic.trend.charAt(0).toUpperCase() + c.diastolic.trend.slice(1) : "Insufficient data";
  document.getElementById("kpiTrend").textContent = sysT;
  document.getElementById("kpiTrendSub").textContent =
    c.data_sufficiency === "sufficient"
      ? `Sys ${c.systolic.slope_per_week >= 0 ? "+" : ""}${c.systolic.slope_per_week}/wk | Dia: ${diaT}`
      : "Need >= 5 readings across 3+ days";

  document.getElementById("kpiAnomalies").textContent = `${c.anomaly_count} flagged`;
  document.getElementById("kpiAnomaliesSub").textContent = `Engine v${c.algorithm_version}`;

  const crisisEl = document.getElementById("crisisBanner");
  if (c.has_crisis) {
    crisisEl.textContent = c.safety_notice;
    crisisEl.classList.remove("hidden");
  } else {
    crisisEl.classList.add("hidden");
  }

  document.getElementById("chartTextSummary").textContent =
    `Period: ${c.period.start} to ${c.period.end} (${c.readings_count} readings) | Systolic: ${sysT} | Diastolic: ${diaT}.`;

  if (explorer3D) {
    const anomIds = new Set(c.anomalies.map((a) => a.id));
    explorer3D.setData(c.series, anomIds);
  }

  renderCharts(c);

  const anomBody = document.getElementById("anomaliesBody");
  const anomEmpty = document.getElementById("anomaliesEmpty");
  anomBody.innerHTML = "";
  if (!c.anomalies.length) {
    anomEmpty.classList.remove("hidden");
  } else {
    anomEmpty.classList.add("hidden");
    c.anomalies.forEach((a) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${escapeHtml(new Date(a.recorded_at).toLocaleString())}</td>
        <td><strong>${a.systolic}/${a.diastolic}</strong></td>
        <td>${a.pulse} bpm</td>
        <td><span class="badge ${catBadgeClass(a.bp_category)}">${escapeHtml(a.bp_category)}</span></td>
        <td>${escapeHtml(a.reason)}</td>
      `;
      anomBody.appendChild(tr);
    });
  }

  const rBody = document.getElementById("readingsBody");
  rBody.innerHTML = "";
  [...c.series].reverse().slice(0, 25).forEach((r) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${escapeHtml(new Date(r.recorded_at).toLocaleString())}</td>
      <td><strong>${r.systolic}/${r.diastolic}</strong></td>
      <td>${r.pulse} bpm</td>
      <td><span class="badge ${catBadgeClass(r.bp_category)}">${escapeHtml(r.bp_category)}</span></td>
      <td>${escapeHtml(r.notes || "-")}</td>
      <td class="no-print"><button class="btn btn-danger btn-sm" data-del-id="${r.id}">Delete</button></td>
    `;
    rBody.appendChild(tr);
  });

  if (refreshAiSummary) {
    aiHistory = [];
    document.getElementById("aiChatLog").innerHTML = "";
    refreshAI(null);
  }
}

async function loadSample(key) {
  try {
    if (key === "sample_csv") {
      const resp = await fetch("./data/sample_bp_data.csv");
      if (!resp.ok) throw new Error("Could not load bundled sample_bp_data.csv.");
      const text = await resp.text();
      const parsed = window.BPEngine.parseCSVText(text);
      allReadings = parsed.rows;
    } else {
      allReadings = window.BPEngine.generateSampleRows(key);
    }
    saveReadings();
    applyPresetDates("all");
    document.getElementById("presetRange").value = "all";
    showStatus(`Loaded sample dataset (${allReadings.length} readings).`);
    renderAll(true);
  } catch (err) {
    showStatus(err.message, true);
  }
}

function handleCsvFile(file) {
  if (!file) {
    showStatus("Please choose a CSV file first.", true);
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const parsed = window.BPEngine.parseCSVText(String(reader.result || ""));
      allReadings = parsed.rows;
      saveReadings();
      applyPresetDates("all");
      document.getElementById("presetRange").value = "all";
      const warn = parsed.warnings.length ? ` (${parsed.warnings.join(" ")})` : "";
      showStatus(`Imported ${allReadings.length} reading(s) from ${file.name}.${warn}`);
      renderAll(true);
    } catch (err) {
      showStatus(err.message, true);
    }
  };
  reader.readAsText(file);
}

// Bindings
document.getElementById("sampleSelect").addEventListener("change", (e) => {
  document.getElementById("sampleDesc").textContent = SAMPLE_DESCRIPTIONS[e.target.value] || "";
});

document.getElementById("loadSampleBtn").addEventListener("click", () => {
  loadSample(document.getElementById("sampleSelect").value);
});

document.getElementById("uploadCsvBtn").addEventListener("click", () => {
  handleCsvFile(document.getElementById("csvFileInput").files[0]);
});

const dz = document.getElementById("csvDropzone");
dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("dragover"); });
dz.addEventListener("dragleave", () => dz.classList.remove("dragover"));
dz.addEventListener("drop", (e) => {
  e.preventDefault();
  dz.classList.remove("dragover");
  if (e.dataTransfer.files && e.dataTransfer.files[0]) handleCsvFile(e.dataTransfer.files[0]);
});

document.getElementById("manualForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const sys = Number(document.getElementById("mSys").value);
  const dia = Number(document.getElementById("mDia").value);
  const pulse = Number(document.getElementById("mPulse").value);
  const dt = new Date(document.getElementById("mDateTime").value);
  const notes = document.getElementById("mNotes").value.trim();

  if (sys <= dia) {
    showStatus("Systolic must be strictly greater than diastolic.", true);
    return;
  }
  const nextId = allReadings.reduce((m, r) => Math.max(m, Number(r.id) || 0), 0) + 1;
  allReadings.push({ id: nextId, recorded_at: dt.toISOString(), systolic: sys, diastolic: dia, pulse, notes });
  saveReadings();
  document.getElementById("mNotes").value = "";
  showStatus(`Added reading ${sys}/${dia} mmHg.`);
  renderAll(true);
});

document.getElementById("readingsBody").addEventListener("click", (e) => {
  const btn = e.target.closest("[data-del-id]");
  if (!btn) return;
  const id = Number(btn.getAttribute("data-del-id"));
  allReadings = allReadings.filter((r) => Number(r.id) !== id);
  saveReadings();
  renderAll(true);
});

document.getElementById("clearAllBtn").addEventListener("click", () => {
  if (!window.confirm("Clear all locally stored readings?")) return;
  allReadings = [];
  saveReadings();
  renderAll(true);
});

document.getElementById("presetRange").addEventListener("change", (e) => {
  applyPresetDates(e.target.value);
  renderAll(true);
});
document.getElementById("filterForm").addEventListener("submit", (e) => {
  e.preventDefault();
  renderAll(true);
});

document.querySelectorAll("[data-ai-q]").forEach((btn) => {
  btn.addEventListener("click", () => refreshAI(btn.getAttribute("data-ai-q")));
});
document.getElementById("aiChatForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const inp = document.getElementById("aiQuestionInput");
  const q = inp.value.trim();
  if (!q) return;
  inp.value = "";
  refreshAI(q);
});

document.getElementById("openAiKeyBtn").addEventListener("click", () => {
  document.getElementById("aiKeyDrawer").classList.toggle("hidden");
});
document.getElementById("saveGroqKeyBtn").addEventListener("click", () => {
  const k = document.getElementById("groqKeyInput").value.trim();
  if (k) {
    sessionStorage.setItem(GROQ_SESSION_KEY, k);
    document.getElementById("aiKeyDrawer").classList.add("hidden");
    showStatus("Groq API key saved in browser session.");
    refreshAI(null);
  }
});
document.getElementById("clearGroqKeyBtn").addEventListener("click", () => {
  sessionStorage.removeItem(GROQ_SESSION_KEY);
  document.getElementById("groqKeyInput").value = "";
  showStatus("Cleared session Groq key; using deterministic engine.");
  refreshAI(null);
});

document.getElementById("exportCsvBtn").addEventListener("click", () => {
  const rows = currentContract ? currentContract.series : [];
  const header = "timestamp,systolic,diastolic,pulse,bp_category,notes\n";
  const body = rows
    .map((r) => `${r.recorded_at},${r.systolic},${r.diastolic},${r.pulse},"${r.bp_category}","${(r.notes || "").replace(/"/g, '""')}"`)
    .join("\n");
  const blob = new Blob([header + body], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "bp_trend_analysis.csv";
  a.click();
  URL.revokeObjectURL(url);
});

document.getElementById("printReportBtn").addEventListener("click", () => window.print());

// Boot
(function boot() {
  window.initHeroPulse3D("heroPulse3D");
  explorer3D = window.createBP3DExplorer("bp3dCanvas", "bp3dTooltip");
  document.getElementById("zoomIn3d").addEventListener("click", () => explorer3D.zoomIn());
  document.getElementById("zoomOut3d").addEventListener("click", () => explorer3D.zoomOut());
  document.getElementById("reset3d").addEventListener("click", () => explorer3D.resetView());

  const dtInput = document.getElementById("mDateTime");
  const now = new Date();
  dtInput.value = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      allReadings = JSON.parse(saved);
    }
  } catch (_err) {}

  if (!allReadings.length) {
    loadSample("sample_csv");
  } else {
    renderAll(true);
  }
})();
