/* Zero-dependency Interactive 3D Telemetry & BP Space Explorer (HTML5 3D Canvas).
 * Designed in clinical blue (#155799), crisp white, and subtle red (#c62828)
 * so 3D visuals always render smoothly even in offline evaluation environments.
 */

(function () {
  function project3D(x, y, z, rotX, rotY, cx, cy, scale, camDist) {
    // Rotate around Y then X
    const cosY = Math.cos(rotY);
    const sinY = Math.sin(rotY);
    const x1 = x * cosY - z * sinY;
    const z1 = x * sinY + z * cosY;

    const cosX = Math.cos(rotX);
    const sinX = Math.sin(rotX);
    const y2 = y * cosX - z1 * sinX;
    const z2 = y * sinX + z1 * cosX;

    const depth = camDist + z2;
    const perspective = scale / Math.max(0.8, depth);
    return {
      sx: cx + x1 * perspective,
      sy: cy - y2 * perspective,
      z: z2,
      scale: perspective,
    };
  }

  window.initHeroPulse3D = function initHeroPulse3D(canvasId) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    let rotX = 0.35;
    let rotY = 0.4;
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    let beatPhase = 0;

    // Build Fibonacci sphere nodes
    const nodes = [];
    const N = 46;
    const golden = Math.PI * (3 - Math.sqrt(5));
    for (let i = 0; i < N; i++) {
      const y = 1 - (i / (N - 1)) * 2;
      const r = Math.sqrt(1 - y * y);
      const theta = golden * i;
      nodes.push({
        x: Math.cos(theta) * r * 1.15,
        y: y * 1.15,
        z: Math.sin(theta) * r * 1.15,
        isPulseNode: i % 5 === 0,
      });
    }

    canvas.addEventListener("pointerdown", (e) => {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
    });
    window.addEventListener("pointerup", () => { dragging = false; });
    window.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      rotY += (e.clientX - lastX) * 0.008;
      rotX += (e.clientY - lastY) * 0.008;
      rotX = Math.max(-1.2, Math.min(1.2, rotX));
      lastX = e.clientX;
      lastY = e.clientY;
    });

    function resize() {
      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      canvas.width = Math.max(300, Math.floor(rect.width * dpr));
      canvas.height = Math.max(260, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }
    resize();
    window.addEventListener("resize", resize);

    function frame() {
      const w = canvas.clientWidth || 420;
      const h = canvas.clientHeight || 310;
      ctx.clearRect(0, 0, w, h);

      if (!dragging) rotY += 0.0045;
      beatPhase += 0.055;
      const pulseFactor = 1 + 0.045 * Math.pow(Math.max(0, Math.sin(beatPhase)), 4);

      const cx = w / 2;
      const cy = h / 2;
      const scale = Math.min(w, h) * 0.85;

      // Project orbiting arterial ring
      ctx.beginPath();
      for (let a = 0; a <= 64; a++) {
        const ang = (a / 64) * Math.PI * 2;
        const p = project3D(Math.cos(ang) * 1.55, Math.sin(ang) * 0.25, Math.sin(ang) * 1.55, rotX + 0.2, rotY, cx, cy, scale, 4.2);
        if (a === 0) ctx.moveTo(p.sx, p.sy);
        else ctx.lineTo(p.sx, p.sy);
      }
      ctx.strokeStyle = "rgba(21, 87, 153, 0.22)";
      ctx.lineWidth = 1.4;
      ctx.stroke();

      const projected = nodes.map((n, idx) => ({
        idx,
        isPulseNode: n.isPulseNode,
        ...project3D(n.x * pulseFactor, n.y * pulseFactor, n.z * pulseFactor, rotX, rotY, cx, cy, scale, 4.2),
      }));

      // Connect nearby nodes
      ctx.lineWidth = 0.8;
      for (let i = 0; i < projected.length; i++) {
        for (let j = i + 1; j < projected.length; j++) {
          const dx = nodes[i].x - nodes[j].x;
          const dy = nodes[i].y - nodes[j].y;
          const dz = nodes[i].z - nodes[j].z;
          if (dx * dx + dy * dy + dz * dz < 0.62) {
            const alpha = projected[i].z > 0 && projected[j].z > 0 ? 0.1 : 0.24;
            ctx.strokeStyle = `rgba(21, 87, 153, ${alpha})`;
            ctx.beginPath();
            ctx.moveTo(projected[i].sx, projected[i].sy);
            ctx.lineTo(projected[j].sx, projected[j].sy);
            ctx.stroke();
          }
        }
      }

      // Draw depth-sorted spheres
      projected.sort((a, b) => b.z - a.z);
      for (const pt of projected) {
        const radius = Math.max(2.2, (pt.isPulseNode ? 5.2 : 3.4) * (pt.scale / (scale * 0.25)));
        ctx.beginPath();
        ctx.arc(pt.sx, pt.sy, radius, 0, Math.PI * 2);
        if (pt.isPulseNode) {
          ctx.fillStyle = pt.z < 0.1 ? "#c62828" : "rgba(198, 40, 40, 0.45)";
        } else {
          ctx.fillStyle = pt.z < 0.1 ? "#155799" : "rgba(21, 87, 153, 0.35)";
        }
        ctx.fill();
      }

      requestAnimationFrame(frame);
    }

    requestAnimationFrame(frame);
  };

  window.createBP3DExplorer = function createBP3DExplorer(canvasId, tooltipId) {
    const canvas = document.getElementById(canvasId);
    const tooltip = document.getElementById(tooltipId);
    if (!canvas) return { setData: () => {} };
    const ctx = canvas.getContext("2d");

    let rotX = 0.38;
    let rotY = -0.62;
    let zoom = 1.0;
    let dragging = false;
    let lastX = 0;
    let lastY = 0;
    let hoverMouse = null;
    let points = [];

    function categoryColor(cat) {
      if (cat === "Normal") return "#1b7a4b";
      if (cat === "Elevated") return "#d99b26";
      if (cat === "Hypertension Stage 1") return "#e0701b";
      if (cat === "Hypertension Stage 2" || cat === "Hypertensive Crisis") return "#c62828";
      return "#155799";
    }

    function resize() {
      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;
      canvas.width = Math.max(320, Math.floor(rect.width * dpr));
      canvas.height = Math.max(260, Math.floor(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();
    }

    canvas.addEventListener("pointerdown", (e) => {
      dragging = true;
      lastX = e.clientX;
      lastY = e.clientY;
    });
    window.addEventListener("pointerup", () => { dragging = false; });
    canvas.addEventListener("pointermove", (e) => {
      const rect = canvas.getBoundingClientRect();
      hoverMouse = { x: e.clientX - rect.left, y: e.clientY - rect.top };
      if (dragging) {
        rotY += (e.clientX - lastX) * 0.008;
        rotX += (e.clientY - lastY) * 0.008;
        rotX = Math.max(-1.25, Math.min(1.25, rotX));
        lastX = e.clientX;
        lastY = e.clientY;
      }
      draw();
    });
    canvas.addEventListener("pointerleave", () => {
      hoverMouse = null;
      if (tooltip) tooltip.classList.add("hidden");
      draw();
    });

    function draw() {
      const w = canvas.clientWidth || 500;
      const h = canvas.clientHeight || 310;
      ctx.clearRect(0, 0, w, h);

      const cx = w / 2;
      const cy = h / 2 + 6;
      const scale = Math.min(w, h) * 0.78 * zoom;
      const camDist = 4.1;

      // Wireframe bounding cube (-1..1)
      const cubeCorners = [
        [-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1],
        [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1],
      ].map(([x, y, z]) => project3D(x, y, z, rotX, rotY, cx, cy, scale, camDist));

      const edges = [
        [0, 1], [1, 2], [2, 3], [3, 0],
        [4, 5], [5, 6], [6, 7], [7, 4],
        [0, 4], [1, 5], [2, 6], [3, 7],
      ];
      ctx.strokeStyle = "rgba(21, 87, 153, 0.16)";
      ctx.lineWidth = 1;
      for (const [a, b] of edges) {
        ctx.beginPath();
        ctx.moveTo(cubeCorners[a].sx, cubeCorners[a].sy);
        ctx.lineTo(cubeCorners[b].sx, cubeCorners[b].sy);
        ctx.stroke();
      }

      // Axis labels
      ctx.fillStyle = "#52677c";
      ctx.font = "600 11px Segoe UI, sans-serif";
      const axTime = project3D(1.08, -1.08, -1.0, rotX, rotY, cx, cy, scale, camDist);
      const axSys = project3D(-1.08, 1.08, -1.0, rotX, rotY, cx, cy, scale, camDist);
      const axDia = project3D(-1.08, -1.08, 1.08, rotX, rotY, cx, cy, scale, camDist);
      ctx.fillText("Time", axTime.sx - 12, axTime.sy);
      ctx.fillText("Systolic", axSys.sx - 18, axSys.sy);
      ctx.fillText("Diastolic", axDia.sx - 20, axDia.sy);

      if (!points.length) {
        ctx.fillStyle = "#52677c";
        ctx.font = "500 13px Segoe UI, sans-serif";
        ctx.fillText("Upload CSV or load a sample dataset to inspect readings in 3D.", cx - 185, cy);
        return;
      }

      // Project points
      const projected = points.map((pt) => ({
        raw: pt,
        ...project3D(pt.nx, pt.ny, pt.nz, rotX, rotY, cx, cy, scale, camDist),
      }));

      // Moving average / sequence trajectory line
      ctx.beginPath();
      projected.forEach((p, idx) => {
        if (idx === 0) ctx.moveTo(p.sx, p.sy);
        else ctx.lineTo(p.sx, p.sy);
      });
      ctx.strokeStyle = "rgba(21, 87, 153, 0.32)";
      ctx.lineWidth = 1.5;
      ctx.stroke();

      // Depth-sort back to front
      projected.sort((a, b) => b.z - a.z);
      let hovered = null;

      for (const p of projected) {
        const radius = p.raw.isAnomaly ? 6.5 : 4.5;
        ctx.beginPath();
        ctx.arc(p.sx, p.sy, radius, 0, Math.PI * 2);
        ctx.fillStyle = categoryColor(p.raw.bp_category);
        ctx.fill();
        if (p.raw.isAnomaly) {
          ctx.lineWidth = 2;
          ctx.strokeStyle = "#0b2239";
          ctx.stroke();
        }
        if (hoverMouse) {
          const dx = hoverMouse.x - p.sx;
          const dy = hoverMouse.y - p.sy;
          if (dx * dx + dy * dy <= 100) hovered = p;
        }
      }

      if (tooltip) {
        if (hovered) {
          const r = hovered.raw;
          tooltip.textContent = `${r.dateLabel} | ${r.systolic}/${r.diastolic} mmHg | Pulse ${r.pulse} | ${r.bp_category}${r.isAnomaly ? " (Anomaly)" : ""}`;
          tooltip.style.left = `${Math.min(w - 220, Math.max(8, hovered.sx + 10))}px`;
          tooltip.style.top = `${Math.max(8, hovered.sy - 28)}px`;
          tooltip.classList.remove("hidden");
        } else {
          tooltip.classList.add("hidden");
        }
      }
    }

    window.addEventListener("resize", resize);
    resize();

    return {
      setData(series, anomalyIds) {
        if (!series || !series.length) {
          points = [];
          draw();
          return;
        }
        const sysVals = series.map((s) => s.systolic);
        const diaVals = series.map((s) => s.diastolic);
        const minSys = Math.min(90, ...sysVals);
        const maxSys = Math.max(185, ...sysVals);
        const minDia = Math.min(55, ...diaVals);
        const maxDia = Math.max(115, ...diaVals);
        const n = Math.max(1, series.length - 1);

        points = series.map((s, idx) => ({
          ...s,
          isAnomaly: anomalyIds.has(s.id),
          dateLabel: new Date(s.recorded_at).toLocaleDateString(),
          nx: (idx / n) * 1.8 - 0.9,
          ny: ((s.systolic - minSys) / Math.max(1, maxSys - minSys)) * 1.8 - 0.9,
          nz: ((s.diastolic - minDia) / Math.max(1, maxDia - minDia)) * 1.8 - 0.9,
        }));
        draw();
      },
      zoomIn() { zoom = Math.min(1.65, zoom + 0.15); draw(); },
      zoomOut() { zoom = Math.max(0.65, zoom - 0.15); draw(); },
      resetView() { rotX = 0.38; rotY = -0.62; zoom = 1.0; draw(); },
    };
  };
})();
