/* Pure Browser-Side BP Analytics Engine for GitHub Pages Edition.
 * Mirrors ai_engine/ and backend/ deterministic rules with zero backend required.
 */

(function () {
  const RULES = {
    algorithmVersion: "1.0",
    systolicMin: 50,
    systolicMax: 300,
    diastolicMin: 30,
    diastolicMax: 200,
    pulseMin: 30,
    pulseMax: 240,
    minReadingsForTrend: 5,
    minSpanDaysForTrend: 3,
    slopeTolerancePerWeek: 0.8,
    zThreshold: 2.2,
    crisisSys: 180,
    crisisDia: 120,
  };

  const AHA_CATEGORIES = [
    "Normal",
    "Elevated",
    "Hypertension Stage 1",
    "Hypertension Stage 2",
    "Hypertensive Crisis",
  ];

  const COLUMN_ALIASES = {
    timestamp: new Set(["timestamp", "datetime", "date_time", "recorded_at", "time_stamp"]),
    date: new Set(["date", "day", "reading_date"]),
    time: new Set(["time", "reading_time"]),
    systolic: new Set(["systolic", "sys", "sbp", "systolic_bp", "systolic_mmhg"]),
    diastolic: new Set(["diastolic", "dia", "dbp", "diastolic_bp", "diastolic_mmhg"]),
    pulse: new Set(["pulse", "hr", "heart_rate", "bpm", "pulse_bpm", "heartrate"]),
    notes: new Set(["notes", "note", "comment", "comments", "tag", "tags"]),
  };

  function classifyBP(sys, dia) {
    if (sys > RULES.crisisSys || dia > RULES.crisisDia) return "Hypertensive Crisis";
    if (sys >= 140 || dia >= 90) return "Hypertension Stage 2";
    if ((sys >= 130 && sys <= 139) || (dia >= 80 && dia <= 89)) return "Hypertension Stage 1";
    if (sys >= 120 && sys <= 129 && dia < 80) return "Elevated";
    return "Normal";
  }

  function normCol(c) {
    return String(c || "")
      .trim()
      .toLowerCase()
      .replace(/[()[\]\-\/\s]+/g, "_")
      .replace(/^_+|_+$/g, "");
  }

  function parseCsvLine(line) {
    const out = [];
    let cur = "";
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if (ch === "," && !inQuotes) {
        out.push(cur);
        cur = "";
      } else {
        cur += ch;
      }
    }
    out.push(cur);
    return out;
  }

  function parseCSVText(text) {
    const lines = String(text || "")
      .replace(/\r\n/g, "\n")
      .replace(/\r/g, "\n")
      .split("\n")
      .filter((l) => l.trim().length > 0);
    if (lines.length < 2) {
      throw new Error("CSV file must contain a header row and at least one data row.");
    }

    const rawHeaders = parseCsvLine(lines[0]);
    const headerMap = {};
    const used = new Set();
    rawHeaders.forEach((raw, idx) => {
      const n = normCol(raw);
      const nNoUnit = n.replace(/_mmhg$|_bpm$/g, "");
      for (const [canon, aliases] of Object.entries(COLUMN_ALIASES)) {
        if (!used.has(canon) && (aliases.has(n) || aliases.has(nNoUnit))) {
          headerMap[idx] = canon;
          used.add(canon);
          break;
        }
      }
    });

    const hasTs = used.has("timestamp") || used.has("date");
    if (!hasTs || !used.has("systolic") || !used.has("diastolic") || !used.has("pulse")) {
      throw new Error(
        `Missing required columns. Expected timestamp (or date), systolic, diastolic, and pulse. Found: [${rawHeaders.join(", ")}]`
      );
    }

    const warnings = [];
    if (!used.has("timestamp") && !used.has("time")) {
      warnings.push("No 'time' column found; defaulted times to 00:00.");
    }

    const rows = [];
    let badTs = 0;
    let badVitals = 0;

    for (let i = 1; i < lines.length; i++) {
      const cols = parseCsvLine(lines[i]);
      const rec = {};
      Object.entries(headerMap).forEach(([idx, canon]) => {
        rec[canon] = (cols[Number(idx)] || "").trim();
      });

      const tsRaw = rec.timestamp || `${rec.date || ""} ${rec.time || ""}`.trim();
      const dt = new Date(tsRaw.includes("T") ? tsRaw : tsRaw.replace(" ", "T"));
      if (Number.isNaN(dt.getTime())) {
        badTs++;
        continue;
      }

      const sys = Math.round(Number(rec.systolic));
      const dia = Math.round(Number(rec.diastolic));
      const pulse = Math.round(Number(rec.pulse));
      if (
        !Number.isFinite(sys) ||
        !Number.isFinite(dia) ||
        !Number.isFinite(pulse) ||
        sys < RULES.systolicMin ||
        sys > RULES.systolicMax ||
        dia < RULES.diastolicMin ||
        dia > RULES.diastolicMax ||
        pulse < RULES.pulseMin ||
        pulse > RULES.pulseMax ||
        sys <= dia
      ) {
        badVitals++;
        continue;
      }

      rows.push({
        id: i,
        recorded_at: dt.toISOString(),
        systolic: sys,
        diastolic: dia,
        pulse,
        notes: rec.notes || "",
      });
    }

    if (badTs) warnings.push(`Dropped ${badTs} row(s) with invalid date/time.`);
    if (badVitals) warnings.push(`Dropped ${badVitals} row(s) with invalid BP or pulse values.`);
    if (!rows.length) {
      throw new Error("No valid readings remained after validation.");
    }

    rows.sort((a, b) => new Date(a.recorded_at) - new Date(b.recorded_at));
    return { rows, warnings };
  }

  function generateSampleRows(scenario) {
    const days = scenario === "stable" ? 60 : scenario === "crisis" ? 45 : 90;
    const now = new Date();
    now.setHours(0, 0, 0, 0);
    const start = new Date(now.getTime() - (days - 1) * 86400000);

    // Deterministic LCG PRNG
    let seed = 42;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) % 4294967296;
      return seed / 4294967296;
    };
    const randn = () => {
      const u = Math.max(1e-6, rand());
      const v = rand();
      return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
    };

    const rows = [];
    let idCounter = 1;
    for (let d = 0; d < days; d++) {
      const curDay = new Date(start.getTime() + d * 86400000);
      const progress = d / Math.max(1, days - 1);
      const weekly = 2.0 * Math.sin((2 * Math.PI * (d % 7)) / 7);

      let baseS = 119;
      let baseD = 77;
      let baseP = 72;
      let sysTrend = 11 * Math.max(0, (progress - 0.5) / 0.5);
      let diaTrend = 6 * Math.max(0, (progress - 0.5) / 0.5);

      if (scenario === "stable") {
        baseS = 116;
        baseD = 75;
        baseP = 70;
        sysTrend = 0.5 * Math.sin(progress * Math.PI);
        diaTrend = 0.3 * Math.sin(progress * Math.PI);
      } else if (scenario === "crisis") {
        baseS = 128;
        baseD = 82;
        baseP = 74;
        sysTrend = 14 * Math.max(0, (progress - 0.45) / 0.55);
        diaTrend = 8 * Math.max(0, (progress - 0.45) / 0.55);
      }

      for (const [period, hour] of [["morning", 7], ["evening", 20]]) {
        if (rand() < 0.08 && d < days - 2) continue;
        const ts = new Date(curDay.getTime());
        ts.setHours(hour, 15 + Math.floor(rand() * 40), 0, 0);

        let sVal = baseS + sysTrend + weekly + (period === "evening" ? 4.5 : -1.5) + randn() * 3.5;
        let dVal = baseD + diaTrend + 0.5 * weekly + (period === "evening" ? 2.5 : -1.0) + randn() * 2.4;
        let pVal = baseP + (period === "evening" ? 4.0 : -2.0) + randn() * 3.8;
        let note = "";

        if (scenario === "gradual_rise" && period === "evening" && [25, 55, 75, days - 4].includes(d)) {
          sVal += 25;
          dVal += 14;
          pVal += 12;
          note = "Evening stress / high-sodium meal";
        } else if (scenario === "crisis") {
          if (period === "evening" && [24, days - 6].includes(d)) {
            sVal += 26;
            dVal += 14;
            pVal += 12;
            note = "Acute stress spike";
          }
          if (period === "evening" && d === days - 2) {
            sVal = 184;
            dVal = 122;
            pVal = 96;
            note = "Acute spike (Crisis demo)";
          }
        }

        const sys = Math.max(85, Math.min(220, Math.round(sVal)));
        const dia = Math.max(50, Math.min(sys - 15, Math.round(dVal)));
        const pulse = Math.max(48, Math.min(145, Math.round(pVal)));

        rows.push({
          id: idCounter++,
          recorded_at: ts.toISOString(),
          systolic: sys,
          diastolic: dia,
          pulse,
          notes: note,
        });
      }
    }
    rows.sort((a, b) => new Date(a.recorded_at) - new Date(b.recorded_at));
    return rows;
  }

  function mean(arr) {
    return arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0;
  }

  function stdev(arr) {
    if (arr.length <= 1) return 0;
    const m = mean(arr);
    const variance = arr.reduce((acc, v) => acc + (v - m) ** 2, 0) / (arr.length - 1);
    return Math.sqrt(variance);
  }

  function olsSlopePerWeek(xsDays, ys) {
    const n = xsDays.length;
    if (n < 2) return 0;
    const mx = mean(xsDays);
    const my = mean(ys);
    let num = 0;
    let den = 0;
    for (let i = 0; i < n; i++) {
      num += (xsDays[i] - mx) * (ys[i] - my);
      den += (xsDays[i] - mx) ** 2;
    }
    return den <= 1e-12 ? 0 : (num / den) * 7;
  }

  function analyzeReadings(rawRows, windowSize = 7) {
    const ordered = [...rawRows].sort((a, b) => new Date(a.recorded_at) - new Date(b.recorded_at));
    const n = ordered.length;
    if (!n) {
      return {
        readings_count: 0,
        period: { start: "none", end: "none" },
        systolic: null,
        diastolic: null,
        pulse: null,
        category_distribution: Object.fromEntries(AHA_CATEGORIES.map((c) => [c, 0])),
        anomaly_count: 0,
        anomalies: [],
        has_crisis: false,
        data_sufficiency: "insufficient",
        series: [],
        explanation: "No readings loaded yet. Upload a CSV, add a manual reading, or load a sample dataset.",
        safety_notice: "Educational trend monitoring only; not a substitute for professional medical advice.",
      };
    }

    const sysArr = ordered.map((r) => r.systolic);
    const diaArr = ordered.map((r) => r.diastolic);
    const pulseArr = ordered.map((r) => r.pulse);

    const catDist = Object.fromEntries(AHA_CATEGORIES.map((c) => [c, 0]));
    ordered.forEach((r) => {
      const cat = classifyBP(r.systolic, r.diastolic);
      r.bp_category = cat;
      catDist[cat]++;
    });

    const t0 = new Date(ordered[0].recorded_at).getTime();
    const xsDays = ordered.map((r) => (new Date(r.recorded_at).getTime() - t0) / 86400000);
    const spanDays = Math.max(...xsDays);
    const sufficient = n >= RULES.minReadingsForTrend && spanDays >= RULES.minSpanDaysForTrend;

    const sysSlope = sufficient ? Number(olsSlopePerWeek(xsDays, sysArr).toFixed(2)) : 0;
    const diaSlope = sufficient ? Number(olsSlopePerWeek(xsDays, diaArr).toFixed(2)) : 0;

    const labelSlope = (s) => {
      if (!sufficient) return "insufficient data";
      if (s > RULES.slopeTolerancePerWeek) return "increasing";
      if (s < -RULES.slopeTolerancePerWeek) return "decreasing";
      return "stable";
    };

    const sysTrend = labelSlope(sysSlope);
    const diaTrend = labelSlope(diaSlope);

    // Moving average series
    const w = Math.max(2, Number(windowSize) || 7);
    const series = ordered.map((r, idx) => {
      const slice = ordered.slice(Math.max(0, idx - w + 1), idx + 1);
      return {
        ...r,
        sys_ma: Number(mean(slice.map((x) => x.systolic)).toFixed(1)),
        dia_ma: Number(mean(slice.map((x) => x.diastolic)).toFixed(1)),
        pulse_ma: Number(mean(slice.map((x) => x.pulse)).toFixed(1)),
      };
    });

    // Z-score + multi-vital anomaly flags
    const sMean = mean(sysArr);
    const sStd = stdev(sysArr);
    const dMean = mean(diaArr);
    const dStd = stdev(diaArr);
    const pMean = mean(pulseArr);
    const pStd = stdev(pulseArr);

    const anomalies = [];
    ordered.forEach((r) => {
      const sz = sStd > 1e-6 ? (r.systolic - sMean) / sStd : 0;
      const dz = dStd > 1e-6 ? (r.diastolic - dMean) / dStd : 0;
      const pz = pStd > 1e-6 ? (r.pulse - pMean) / pStd : 0;
      const reasons = [];
      if (r.systolic > RULES.crisisSys || r.diastolic > RULES.crisisDia) {
        reasons.push("Exceeds crisis safety threshold (>180/120)");
      }
      if (Math.abs(sz) >= RULES.zThreshold) reasons.push(`Systolic Z-score ${sz >= 0 ? "+" : ""}${sz.toFixed(1)}`);
      if (Math.abs(dz) >= RULES.zThreshold) reasons.push(`Diastolic Z-score ${dz >= 0 ? "+" : ""}${dz.toFixed(1)}`);
      if (Math.abs(pz) >= RULES.zThreshold) reasons.push(`Pulse Z-score ${pz >= 0 ? "+" : ""}${pz.toFixed(1)}`);
      const combined = Math.sqrt(sz * sz + dz * dz + pz * pz);
      if (n >= 12 && combined >= 3.2 && !reasons.length) {
        reasons.push("Unusual multi-vital combination (combined Z-distance)");
      }
      if (reasons.length) {
        anomalies.push({ ...r, reason: reasons.join("; ") });
      }
    });

    const pStart = ordered[0].recorded_at.slice(0, 10);
    const pEnd = ordered[n - 1].recorded_at.slice(0, 10);
    const sysAvg = Number(sMean.toFixed(1));
    const diaAvg = Number(dMean.toFixed(1));
    const pulseAvg = Number(pMean.toFixed(1));
    const hasCrisis = catDist["Hypertensive Crisis"] > 0;

    let periodDelta = null;
    if (n >= 6) {
      const mid = Math.floor(n / 2);
      periodDelta = {
        systolic_delta: Number((mean(sysArr.slice(mid)) - mean(sysArr.slice(0, mid))).toFixed(1)),
        diastolic_delta: Number((mean(diaArr.slice(mid)) - mean(diaArr.slice(0, mid))).toFixed(1)),
      };
    }

    const explanation = sufficient
      ? `Across ${n} readings (${pStart} to ${pEnd}), your average BP is ${Math.round(sysAvg)}/${Math.round(diaAvg)} mmHg (pulse ${Math.round(pulseAvg)} bpm). Systolic trend is ${sysTrend} (${sysSlope >= 0 ? "+" : ""}${sysSlope} mmHg/week) and diastolic trend is ${diaTrend} (${diaSlope >= 0 ? "+" : ""}${diaSlope} mmHg/week). ${anomalies.length} unusual reading(s) flagged.`
      : `Only ${n} reading(s) logged (${pStart} to ${pEnd}). At least ${RULES.minReadingsForTrend} readings across ${RULES.minSpanDaysForTrend}+ days are needed to classify trend direction. Current average is ${Math.round(sysAvg)}/${Math.round(diaAvg)} mmHg.`;

    const safetyNotice = hasCrisis
      ? "URGENT SAFETY NOTICE: One or more readings exceeded 180 systolic and/or 120 diastolic mmHg. Re-check after resting 5 minutes and consult a doctor promptly (seek emergency care if symptomatic)."
      : "Informational summary only; not a medical diagnosis or treatment recommendation.";

    return {
      readings_count: n,
      period: { start: pStart, end: pEnd },
      window: w,
      systolic: { average: sysAvg, min: Math.min(...sysArr), max: Math.max(...sysArr), std: Number(stdev(sysArr).toFixed(1)), trend: sysTrend, slope_per_week: sysSlope },
      diastolic: { average: diaAvg, min: Math.min(...diaArr), max: Math.max(...diaArr), std: Number(stdev(diaArr).toFixed(1)), trend: diaTrend, slope_per_week: diaSlope },
      pulse: { average: pulseAvg, min: Math.min(...pulseArr), max: Math.max(...pulseArr), std: Number(stdev(pulseArr).toFixed(1)) },
      period_delta: periodDelta,
      category_distribution: catDist,
      anomaly_count: anomalies.length,
      anomalies,
      has_crisis: hasCrisis,
      data_sufficiency: sufficient ? "sufficient" : "insufficient",
      series,
      explanation,
      safety_notice: safetyNotice,
      algorithm_version: RULES.algorithmVersion,
    };
  }

  function answerQuestionDeterministic(contract, question) {
    if (!contract.readings_count) return contract.explanation;
    if (!question) {
      return `${contract.explanation}\n\n${contract.safety_notice}`;
    }
    const q = question.toLowerCase();
    const parts = [contract.explanation];
    if (q.includes("anomal") || q.includes("spike") || q.includes("unusual")) {
      if (contract.anomaly_count === 0) {
        parts.push("No sudden statistical spikes were flagged beyond your personal baseline.");
      } else {
        const top = contract.anomalies.slice(0, 3).map(
          (a) => `${a.recorded_at.slice(0, 10)}: ${a.systolic}/${a.diastolic} (${a.reason})`
        );
        parts.push(`Top flagged spikes: ${top.join(" | ")}.`);
      }
    } else if (q.includes("aha") || q.includes("risk") || q.includes("category") || q.includes("stage")) {
      const dist = Object.entries(contract.category_distribution)
        .filter(([, cnt]) => cnt > 0)
        .map(([k, cnt]) => `${k}: ${cnt}`);
      parts.push(`2017 AHA/ACC distribution: ${dist.join(", ")}.`);
    } else if (q.includes("doctor")) {
      parts.push(
        "Useful points to share with your doctor: your period average, whether systolic is rising/stable, evening vs. morning readings, and any flagged spikes (you can use Print / Save PDF above)."
      );
    }
    if (contract.has_crisis) parts.push(contract.safety_notice);
    return parts.join("\n\n");
  }

  async function askBrowserAI(contract, question, groqKey, history) {
    if (!groqKey || !contract.readings_count) {
      return {
        answer: answerQuestionDeterministic(contract, question),
        provider: "deterministic",
        model: "rule-template-v1",
      };
    }

    const compact = {
      period: contract.period,
      readings_count: contract.readings_count,
      systolic: contract.systolic,
      diastolic: contract.diastolic,
      pulse: contract.pulse,
      period_delta: contract.period_delta,
      category_distribution: contract.category_distribution,
      anomaly_count: contract.anomaly_count,
      sample_anomalies: contract.anomalies.slice(0, 6).map((a) => ({
        date: a.recorded_at.slice(0, 16),
        bp: `${a.systolic}/${a.diastolic}`,
        pulse: a.pulse,
        reason: a.reason,
      })),
      has_crisis: contract.has_crisis,
    };

    const messages = [
      {
        role: "system",
        content:
          "You are an educational BP trend assistant. Cite only numbers from the JSON summary. Never diagnose or prescribe. If has_crisis is true, advise resting 5 minutes, re-checking, and consulting a doctor promptly.",
      },
      ...(history || []).slice(-4),
      {
        role: "user",
        content: `Verified JSON:\n${JSON.stringify(compact)}\n\n${
          question || "Give a clear 3-bullet diagnostic trend summary and doctor discussion points."
        }`,
      },
    ];

    try {
      const resp = await fetch("https://api.groq.com/openai/v1/chat/completions", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${groqKey}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          model: "openai/gpt-oss-20b",
          messages,
          temperature: 0.25,
          max_tokens: 420,
        }),
      });
      if (!resp.ok) throw new Error("Groq request failed");
      const json = await resp.json();
      const text = json.choices?.[0]?.message?.content?.trim();
      if (!text) throw new Error("Empty response");
      return { answer: text, provider: "groq", model: "openai/gpt-oss-20b" };
    } catch (_err) {
      return {
        answer: answerQuestionDeterministic(contract, question),
        provider: "deterministic",
        model: "rule-template-v1",
      };
    }
  }

  window.BPEngine = {
    AHA_CATEGORIES,
    classifyBP,
    parseCSVText,
    generateSampleRows,
    analyzeReadings,
    askBrowserAI,
  };
})();
