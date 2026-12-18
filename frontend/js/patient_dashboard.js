/* Patient Dashboard controller: CSV upload, sample integration, 3D Explorer, Chart.js, and Groq AI Q&A. */

let bpTrendChart = null;
let pulseChart = null;
let categoryChart = null;
let explorer3D = null;
let aiChatHistory = [];
let sampleCatalog = [];

function categoryBadgeClass(cat) {
  if (cat === "Normal") return "cat-normal";
  if (cat === "Elevated") return "cat-elevated";
  if (cat === "Hypertension Stage 1") return "cat-stage1";
  if (cat === "Hypertension Stage 2") return "cat-stage2";
  if (cat === "Hypertensive Crisis") return "cat-crisis";
  return "";
}

function formatTrendLabel(label) {
  if (!label) return "Insufficient data";
  return label.charAt(0).toUpperCase() + label.slice(1);
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text == null ? "" : String(text);
  return div.innerHTML;
}

function showStatus(msg, isError = false) {
  const box = document.getElementById("dashStatus");
  box.textContent = msg;
  box.className = isError ? "banner banner-error" : "banner banner-success";
}

function applyPresetDates(preset) {
  const startEl = document.getElementById("startDate");
  const endEl = document.getElementById("endDate");
  if (preset === "all") {
    startEl.value = "";
    endEl.value = "";
    return;
  }
  const days = Number(preset);
  if (!days) return;
  const end = new Date();
  const start = new Date();
  start.setDate(end.getDate() - days);
  startEl.value = start.toISOString().slice(0, 10);
  endEl.value = end.toISOString().slice(0, 10);
}

function getFilterParams() {
  return {
    start: document.getElementById("startDate").value || null,
    end: document.getElementById("endDate").value || null,
    window: document.getElementById("maWindow").value || "7",
  };
}

function renderCharts(summary, trends, anomaliesData) {
  const chartWarning = document.getElementById("chartFallback");
  if (typeof Chart === "undefined") {
    chartWarning.classList.remove("hidden");
    return;
  }
  chartWarning.classList.add("hidden");

  const series = trends.series || [];
  const anomalyIds = new Set((anomaliesData.anomalies || []).map((a) => a.id));

  const labels = series.map((pt) =>
    new Date(pt.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" })
  );

  if (bpTrendChart) bpTrendChart.destroy();
  bpTrendChart = new Chart(document.getElementById("bpTrendChart"), {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Systolic (mmHg)",
          data: series.map((pt) => pt.systolic),
          borderColor: "rgba(198, 40, 40, 0.42)",
          backgroundColor: "rgba(198, 40, 40, 0.08)",
          borderWidth: 1.4,
          pointRadius: 2.8,
          tension: 0.15,
        },
        {
          label: `Systolic ${trends.window}-pt MA`,
          data: series.map((pt) => pt.sys_ma),
          borderColor: "#c62828",
          borderWidth: 2.6,
          pointRadius: 0,
          tension: 0.25,
        },
        {
          label: "Diastolic (mmHg)",
          data: series.map((pt) => pt.diastolic),
          borderColor: "rgba(21, 87, 153, 0.42)",
          backgroundColor: "rgba(21, 87, 153, 0.08)",
          borderWidth: 1.4,
          pointRadius: 2.8,
          tension: 0.15,
        },
        {
          label: `Diastolic ${trends.window}-pt MA`,
          data: series.map((pt) => pt.dia_ma),
          borderColor: "#155799",
          borderWidth: 2.6,
          pointRadius: 0,
          tension: 0.25,
        },
        {
          label: "Flagged Anomaly",
          data: series.map((pt) => (anomalyIds.has(pt.id) ? pt.systolic : null)),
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
        {
          label: "Pulse (bpm)",
          data: series.map((pt) => pt.pulse),
          borderColor: "rgba(21, 87, 153, 0.42)",
          borderWidth: 1.4,
          pointRadius: 2.8,
          tension: 0.15,
        },
        {
          label: `Pulse ${trends.window}-pt MA`,
          data: series.map((pt) => pt.pulse_ma),
          borderColor: "#0e4277",
          borderWidth: 2.5,
          pointRadius: 0,
          tension: 0.25,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: { y: { title: { display: true, text: "bpm" } } },
    },
  });

  const dist = summary.category_distribution || {};
  const catNames = ["Normal", "Elevated", "Hypertension Stage 1", "Hypertension Stage 2", "Hypertensive Crisis"];
  if (categoryChart) categoryChart.destroy();
  categoryChart = new Chart(document.getElementById("categoryChart"), {
    type: "bar",
    data: {
      labels: catNames,
      datasets: [
        {
          label: "Readings",
          data: catNames.map((k) => dist[k] || 0),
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

function renderKpisAndTables(summary, trends, anomaliesData, latestRes) {
  const latestReadings = latestRes.readings || [];
  const latest = latestReadings[0] || null;

  if (latest) {
    document.getElementById("kpiLatest").textContent = `${latest.systolic}/${latest.diastolic} mmHg`;
    document.getElementById("kpiLatestSub").innerHTML =
      `<span class="badge ${categoryBadgeClass(latest.bp_category)}">${escapeHtml(latest.bp_category)}</span> &middot; ${escapeHtml(new Date(latest.recorded_at).toLocaleDateString())}`;
  } else {
    document.getElementById("kpiLatest").textContent = "--";
    document.getElementById("kpiLatestSub").textContent = "No readings logged yet";
  }

  if (summary.readings_count > 0 && summary.systolic && summary.diastolic) {
    document.getElementById("kpiAvg").textContent = `${summary.systolic.average}/${summary.diastolic.average} mmHg`;
    const deltaText = summary.period_delta
      ? ` | Shift ${summary.period_delta.systolic_delta >= 0 ? "+" : ""}${summary.period_delta.systolic_delta} mmHg`
      : "";
    document.getElementById("kpiAvgSub").textContent = `${summary.readings_count} reading(s)${deltaText}`;
  } else {
    document.getElementById("kpiAvg").textContent = "--";
    document.getElementById("kpiAvgSub").textContent = "0 readings in period";
  }

  const sysTrend = summary.systolic ? formatTrendLabel(summary.systolic.trend) : "Insufficient data";
  const diaTrend = summary.diastolic ? formatTrendLabel(summary.diastolic.trend) : "Insufficient data";
  document.getElementById("kpiTrend").textContent = sysTrend;
  if (summary.data_sufficiency === "sufficient" && summary.systolic && summary.diastolic) {
    document.getElementById("kpiTrendSub").textContent =
      `Sys ${summary.systolic.slope_per_week >= 0 ? "+" : ""}${summary.systolic.slope_per_week}/wk | Dia: ${diaTrend}`;
  } else {
    document.getElementById("kpiTrendSub").textContent = "Need >= 5 readings across 3+ days";
  }

  document.getElementById("kpiAnomalies").textContent = `${summary.anomaly_count || 0} flagged`;
  document.getElementById("kpiAnomaliesSub").textContent = `Engine v${summary.algorithm_version || "1.0"}`;

  const crisisBanner = document.getElementById("crisisBanner");
  if (summary.has_crisis) {
    crisisBanner.textContent = summary.safety_notice;
    crisisBanner.classList.remove("hidden");
  } else {
    crisisBanner.classList.add("hidden");
  }

  document.getElementById("chartTextSummary").textContent =
    `Period: ${trends.period.start} to ${trends.period.end} (${trends.readings_count} readings) | ` +
    `Systolic: ${sysTrend} | Diastolic: ${diaTrend}.`;

  // Update 3D explorer
  if (explorer3D) {
    const anomalyIds = new Set((anomaliesData.anomalies || []).map((a) => a.id));
    explorer3D.setData(trends.series || [], anomalyIds);
  }

  // Anomalies table
  const anomBody = document.getElementById("anomaliesBody");
  const anomEmpty = document.getElementById("anomaliesEmpty");
  anomBody.innerHTML = "";
  const anomRows = anomaliesData.anomalies || [];
  if (!anomRows.length) {
    anomEmpty.classList.remove("hidden");
  } else {
    anomEmpty.classList.add("hidden");
    for (const a of anomRows) {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td>${escapeHtml(new Date(a.recorded_at).toLocaleString())}</td>
        <td><strong>${a.systolic}/${a.diastolic}</strong></td>
        <td>${a.pulse} bpm</td>
        <td><span class="badge ${categoryBadgeClass(a.bp_category)}">${escapeHtml(a.bp_category)}</span></td>
        <td>${escapeHtml(a.reason)}</td>
      `;
      anomBody.appendChild(tr);
    }
  }

  // Recent readings table
  const recentBody = document.getElementById("recentBody");
  recentBody.innerHTML = "";
  for (const r of latestReadings.slice(0, 5)) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${escapeHtml(new Date(r.recorded_at).toLocaleString())}</td>
      <td><strong>${r.systolic}/${r.diastolic}</strong></td>
      <td>${r.pulse} bpm</td>
      <td><span class="badge ${categoryBadgeClass(r.bp_category)}">${escapeHtml(r.bp_category)}</span></td>
      <td>${escapeHtml(r.notes || "-")}</td>
    `;
    recentBody.appendChild(tr);
  }
}

async function fetchAISummary(question = null) {
  const { start, end } = getFilterParams();
  const badge = document.getElementById("aiProviderBadge");
  const summaryCard = document.getElementById("aiSummaryCard");
  const chatLog = document.getElementById("aiChatLog");

  if (!question) {
    summaryCard.textContent = "Generating AI diagnostic trend summary...";
  } else {
    const uBubble = document.createElement("div");
    uBubble.className = "chat-msg user";
    uBubble.textContent = question;
    chatLog.appendChild(uBubble);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  try {
    const res = await apiRequest("/api/analysis/ai-chat", {
      method: "POST",
      body: JSON.stringify({
        question,
        start,
        end,
        history: question ? aiChatHistory : [],
      }),
    });
    const data = res.data;
    badge.textContent = data.provider === "groq" ? `Groq AI (${data.model})` : "Deterministic Engine";
    badge.className = data.provider === "groq" ? "badge" : "badge badge-red";

    if (!question) {
      summaryCard.textContent = data.answer;
    } else {
      aiChatHistory.push({ role: "user", content: question });
      aiChatHistory.push({ role: "assistant", content: data.answer });
      const aBubble = document.createElement("div");
      aBubble.className = "chat-msg assistant";
      aBubble.textContent = data.answer;
      chatLog.appendChild(aBubble);
      chatLog.scrollTop = chatLog.scrollHeight;
    }
  } catch (err) {
    if (!question) summaryCard.textContent = err.message;
  }
}

async function loadDashboard(refreshAi = true) {
  const { start, end, window: win } = getFilterParams();
  const qs = new URLSearchParams();
  if (start) qs.set("start", start);
  if (end) qs.set("end", end);

  const trendQs = new URLSearchParams(qs);
  trendQs.set("window", win);

  try {
    const [summaryRes, trendsRes, anomRes, recentRes] = await Promise.all([
      apiRequest(`/api/analysis/summary?${qs.toString()}`),
      apiRequest(`/api/analysis/trends?${trendQs.toString()}`),
      apiRequest(`/api/analysis/anomalies?${qs.toString()}`),
      apiRequest("/api/bp/readings?limit=5&sort=recorded_desc"),
    ]);

    renderKpisAndTables(summaryRes.data, trendsRes.data, anomRes.data, recentRes.data);
    renderCharts(summaryRes.data, trendsRes.data, anomRes.data);
    if (refreshAi) {
      aiChatHistory = [];
      document.getElementById("aiChatLog").innerHTML = "";
      fetchAISummary(null);
    }
  } catch (err) {
    showStatus(err.message, true);
  }
}

async function loadSampleCatalog() {
  try {
    const res = await apiRequest("/api/bp/samples");
    sampleCatalog = res.data.samples || [];
    const sel = document.getElementById("sampleSelect");
    sel.innerHTML = "";
    for (const s of sampleCatalog) {
      const opt = document.createElement("option");
      opt.value = s.key;
      opt.textContent = s.label;
      sel.appendChild(opt);
    }
    if (sampleCatalog[0]) {
      document.getElementById("sampleDesc").textContent = sampleCatalog[0].description;
    }
  } catch (_err) {}
}

async function uploadCsvFile(file) {
  if (!file) {
    showStatus("Please select a .csv file first.", true);
    return;
  }
  const formData = new FormData();
  formData.append("file", file);
  try {
    const res = await apiRequest("/api/bp/readings/import", {
      method: "POST",
      body: formData,
    });
    const d = res.data;
    const warnText = d.warnings && d.warnings.length ? ` Warnings: ${d.warnings.join(" ")}` : "";
    showStatus(`Imported ${d.imported_count} reading(s) (${d.skipped_duplicates} duplicate(s) skipped).${warnText}`);
    await loadDashboard(true);
  } catch (err) {
    showStatus(err.message, true);
  }
}

// Event bindings
document.getElementById("sampleSelect").addEventListener("change", (e) => {
  const found = sampleCatalog.find((s) => s.key === e.target.value);
  if (found) document.getElementById("sampleDesc").textContent = found.description;
});

document.getElementById("loadSampleBtn").addEventListener("click", async () => {
  const key = document.getElementById("sampleSelect").value;
  try {
    const res = await apiRequest("/api/bp/readings/load-sample", {
      method: "POST",
      body: JSON.stringify({ sample_key: key, replace_existing: true }),
    });
    showStatus(`Loaded sample dataset (${res.data.imported_count} readings).`);
    applyPresetDates("all");
    document.getElementById("presetRange").value = "all";
    await loadDashboard(true);
  } catch (err) {
    showStatus(err.message, true);
  }
});

document.getElementById("uploadCsvBtn").addEventListener("click", () => {
  uploadCsvFile(document.getElementById("csvFileInput").files[0]);
});

const dropzone = document.getElementById("csvDropzone");
dropzone.addEventListener("dragover", (e) => {
  e.preventDefault();
  dropzone.classList.add("dragover");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropzone.classList.remove("dragover");
  if (e.dataTransfer.files && e.dataTransfer.files[0]) {
    uploadCsvFile(e.dataTransfer.files[0]);
  }
});

document.getElementById("presetRange").addEventListener("change", (e) => {
  applyPresetDates(e.target.value);
  loadDashboard(true);
});

document.getElementById("dashboardFilterForm").addEventListener("submit", (e) => {
  e.preventDefault();
  loadDashboard(true);
});

document.querySelectorAll("[data-ai-q]").forEach((btn) => {
  btn.addEventListener("click", () => {
    fetchAISummary(btn.getAttribute("data-ai-q"));
  });
});

document.getElementById("aiChatForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = document.getElementById("aiQuestionInput");
  const q = input.value.trim();
  if (!q) return;
  input.value = "";
  fetchAISummary(q);
});

requireRoleSession("patient").then(async (user) => {
  if (!user) return;
  document.getElementById("userLabel").textContent = user.name;
  explorer3D = createBP3DExplorer("bp3dCanvas", "bp3dTooltip");
  document.getElementById("zoomIn3d").addEventListener("click", () => explorer3D.zoomIn());
  document.getElementById("zoomOut3d").addEventListener("click", () => explorer3D.zoomOut());
  document.getElementById("reset3d").addEventListener("click", () => explorer3D.resetView());

  applyPresetDates("all");
  await loadSampleCatalog();
  await loadDashboard(true);
});
