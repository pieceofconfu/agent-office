(() => {
  const STATUS_COLORS = {
    idle: "#7A8694",
    thinking: "#3B6FD8",
    tool: "#C88D1E",
    done: "#2D8A5B",
    error: "#C94A3F",
  };

  const state = {
    agents: new Map(),
    agentOrder: [],
    selectedAgentId: null,
    hoveredAgentId: null,
    llm: { provider: "demo", mode: "demo", model: "demo-simulator", has_key: false },
    pipeline: null,
    activeTab: "output",
    pulses: [],
    stationHits: [],
    iso: { ox: 0, oy: 0, tw: 44, th: 22, zs: 25, gridSize: 10, hubX: 5.0, hubY: 5.0 },
  };

  const canvas = document.getElementById("office-canvas");
  const ctx = canvas.getContext("2d");

  const el = {
    connectionPill: document.getElementById("connection-pill"),
    officeSummary: document.getElementById("office-summary"),
    llmDot: document.getElementById("llm-dot"),
    llmLabel: document.getElementById("llm-label"),
    inspectorSwatch: document.getElementById("inspector-swatch"),
    inspectorName: document.getElementById("inspector-name"),
    inspectorRole: document.getElementById("inspector-role"),
    inspectorBadge: document.getElementById("inspector-status-badge"),
    inspectorDetail: document.getElementById("inspector-detail"),
    inspectorMeta: document.getElementById("inspector-meta"),
    lastPromptBox: document.getElementById("last-prompt-box"),
    lastPromptText: document.getElementById("last-prompt-text"),
    outputContent: document.getElementById("output-content"),
    logsList: document.getElementById("logs-list"),
    toolsList: document.getElementById("tools-list"),
    pipelineStrip: document.getElementById("pipeline-strip"),
    pipelineStatusTag: document.getElementById("pipeline-status-tag"),
    pipelineRevTag: document.getElementById("pipeline-rev-tag"),
    pipelineStages: document.getElementById("pipeline-stages"),
    pipelineDetail: document.getElementById("pipeline-detail"),
    logCount: document.getElementById("log-count"),
    toolCount: document.getElementById("tool-count"),
    targetSelect: document.getElementById("target-select"),
    promptInput: document.getElementById("prompt-input"),
    dispatchForm: document.getElementById("dispatch-form"),
    sendBtn: document.getElementById("send-btn"),
    resetBtn: document.getElementById("reset-agent-btn"),
    copyBtn: document.getElementById("copy-output-btn"),
    toastBar: document.getElementById("toast-bar"),
    llmModal: document.getElementById("llm-modal"),
    openLlmModal: document.getElementById("open-llm-modal"),
    closeLlmModal: document.getElementById("close-llm-modal"),
    cancelLlmBtn: document.getElementById("cancel-llm-btn"),
    llmForm: document.getElementById("llm-config-form"),
    llmProvider: document.getElementById("llm-provider"),
    llmApiKey: document.getElementById("llm-api-key"),
    llmBaseUrlField: document.getElementById("llm-base-url-field"),
    llmBaseUrl: document.getElementById("llm-base-url"),
    llmModel: document.getElementById("llm-model"),
    llmSaveEnv: document.getElementById("llm-save-env"),
  };

  function showToast(message, isError = false) {
    el.toastBar.textContent = message;
    el.toastBar.className = isError ? "toast-bar error" : "toast-bar";
    if (!message) return;
    window.clearTimeout(showToast._timer);
    showToast._timer = window.setTimeout(() => {
      el.toastBar.textContent = "";
      el.toastBar.className = "toast-bar";
    }, 4500);
  }

  function escapeHtml(raw) {
    return String(raw)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderMarkdown(md) {
    if (!md || !md.trim()) return "";
    const lines = md.split(/\r?\n/);
    const html = [];
    let listTag = null;

    const closeList = () => {
      if (listTag) {
        html.push(`</${listTag}>`);
        listTag = null;
      }
    };

    const inline = (txt) =>
      escapeHtml(txt)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>");

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        closeList();
        continue;
      }
      if (line === "---") {
        closeList();
        html.push("<hr />");
        continue;
      }
      if (line.startsWith("### ")) {
        closeList();
        html.push(`<h3>${inline(line.slice(4))}</h3>`);
        continue;
      }
      if (line.startsWith("## ")) {
        closeList();
        html.push(`<h2>${inline(line.slice(3))}</h2>`);
        continue;
      }
      if (line.startsWith("# ")) {
        closeList();
        html.push(`<h1>${inline(line.slice(2))}</h1>`);
        continue;
      }
      if (line.startsWith("> ")) {
        closeList();
        html.push(`<blockquote>${inline(line.slice(2))}</blockquote>`);
        continue;
      }
      if (/^[-*]\s+/.test(line)) {
        if (listTag !== "ul") {
          closeList();
          listTag = "ul";
          html.push("<ul>");
        }
        html.push(`<li>${inline(line.replace(/^[-*]\s+/, ""))}</li>`);
        continue;
      }
      if (/^\d+[.)]\s+/.test(line)) {
        if (listTag !== "ol") {
          closeList();
          listTag = "ol";
          html.push("<ol>");
        }
        html.push(`<li>${inline(line.replace(/^\d+[.)]\s+/, ""))}</li>`);
        continue;
      }
      closeList();
      html.push(`<p>${inline(line)}</p>`);
    }
    closeList();
    return html.join("\n");
  }

  function applyOfficeState(payload) {
    state.llm = payload.llm || state.llm;
    if ("pipeline" in payload) {
      state.pipeline = payload.pipeline;
    }
    state.agents.clear();
    state.agentOrder = [];
    for (const agent of payload.agents || []) {
      state.agents.set(agent.agent_id, agent);
      state.agentOrder.push(agent.agent_id);
    }
    if (!state.selectedAgentId || !state.agents.has(state.selectedAgentId)) {
      state.selectedAgentId = state.agentOrder[0] || null;
    }
    syncHeader();
    syncTargetSelect();
    renderInspector();
    renderPipelineUI();
  }

  function applyAgentUpdate(agent) {
    const isNew = !state.agents.has(agent.agent_id);
    state.agents.set(agent.agent_id, agent);
    if (isNew) {
      state.agentOrder.push(agent.agent_id);
      syncTargetSelect();
    }
    if (!state.selectedAgentId) {
      state.selectedAgentId = agent.agent_id;
    }
    syncHeader();
    if (state.selectedAgentId === agent.agent_id) {
      renderInspector();
    }
  }

  function spawnPulse(toAgentId, fromAgentId = "hub", isEscalation = false) {
    state.pulses.push({
      fromAgentId,
      toAgentId,
      isEscalation,
      startedAt: performance.now(),
      duration: 920,
    });
  }

  function renderPipelineUI() {
    const pipe = state.pipeline;
    if (!pipe) {
      el.pipelineStrip.classList.add("hidden");
      return;
    }

    el.pipelineStrip.classList.remove("hidden");
    const statusMap = {
      running: "Zincir çalışıyor",
      completed: "Zincir tamamlandı",
      failed: "Zincir durdu (inceleme gerekli)",
      idle: "Zincir hazır",
    };
    el.pipelineStatusTag.textContent = statusMap[pipe.status] || pipe.status;

    if (pipe.revision_count > 0) {
      el.pipelineRevTag.classList.remove("hidden");
      el.pipelineRevTag.textContent = `Revizyon: ${pipe.revision_count}/${pipe.max_revisions}`;
    } else {
      el.pipelineRevTag.classList.add("hidden");
    }

    const order = [
      "planlama",
      "arastirma",
      "cozumleme",
      "kodlama_backend",
      "kodlama_frontend",
      "sadelestirme",
      "test",
      "aciklama",
    ];
    const labels = pipe.stage_labels || {};
    const skippedReasons = (pipe.plan && pipe.plan.skipped_stages) || {};
    el.pipelineStages.innerHTML = "";

    for (const stageId of order) {
      const st = (pipe.stage_statuses && pipe.stage_statuses[stageId]) || "pending";
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `stage-pill stage-${st}`;
      btn.textContent = labels[stageId] || stageId;
      btn.title = skippedReasons[stageId]
        ? `Atlandı: ${skippedReasons[stageId]}`
        : `Durum: ${st}`;
      btn.addEventListener("click", () => selectAgent(stageId, false));
      el.pipelineStages.appendChild(btn);
    }

    // Inspector Pipeline Tab
    const blocks = [];
    blocks.push(
      `<div class="pipeline-block">` +
        `<h4>Durum: ${escapeHtml(statusMap[pipe.status] || pipe.status)}</h4>` +
        `<p>${escapeHtml(pipe.final_summary || "Planlama Ajanı koordinasyonunda ilerliyor...")}</p>` +
        (pipe.output_dir ? `<div class="meta-note">Çıktı klasörü: <code>${escapeHtml(pipe.output_dir)}</code></div>` : "") +
      `</div>`
    );

    if (pipe.plan) {
      const skippedEntries = Object.entries(pipe.plan.skipped_stages || {});
      blocks.push(
        `<div class="pipeline-block">` +
          `<h4>Seçilen Aşamalar</h4>` +
          `<p>${pipe.plan.selected_stages.map((s) => `<code>${escapeHtml(s)}</code>`).join(" → ")}</p>` +
          (skippedEntries.length > 0
            ? `<h4>Atlanan Aşamalar (Planlama Kararı)</h4>` +
              skippedEntries
                .map(([k, v]) => `<div class="handoff-row"><code>${escapeHtml(k)}</code>: ${escapeHtml(v)}</div>`)
                .join("")
            : "") +
        `</div>`
      );
    }

    if (pipe.revision_history && pipe.revision_history.length > 0) {
      blocks.push(
        `<div class="pipeline-block">` +
          `<h4>Hata / Sapma Revizyon Kararları</h4>` +
          pipe.revision_history
            .map(
              (r) =>
                `<div class="handoff-row">` +
                `<strong>Revizyon #${r.revision}:</strong> ${escapeHtml(r.decision.root_cause)}<br />` +
                `<em>Karar:</em> ${escapeHtml(r.decision.action_summary)} (${r.decision.rerun_stages.join(" → ")})` +
                `</div>`
            )
            .join("") +
        `</div>`
      );
    }

    const handoffs = pipe.handoffs || [];
    if (handoffs.length > 0) {
      blocks.push(
        `<div class="pipeline-block">` +
          `<h4>Aktarım (Handoff) Geçmişi</h4>` +
          handoffs
            .slice()
            .reverse()
            .map(
              (h) =>
                `<div class="handoff-row">` +
                `<span class="handoff-route">${escapeHtml(h.from_agent)} → ${escapeHtml(h.to_agent)}</span>` +
                ` — ${escapeHtml(h.reason)}` +
                `</div>`
            )
            .join("") +
        `</div>`
      );
    }

    el.pipelineDetail.className = "pipeline-detail";
    el.pipelineDetail.innerHTML = blocks.join("");
  }

  function syncHeader() {
    const agents = Array.from(state.agents.values());
    const busyCount = agents.filter((a) => a.status === "thinking" || a.status === "tool").length;
    el.officeSummary.textContent =
      busyCount > 0
        ? `${agents.length} ajan · ${busyCount} aktif`
        : `${agents.length} ajan hazır`;

    const isLive = state.llm && state.llm.mode === "live";
    el.llmDot.className = isLive ? "mode-dot live" : "mode-dot";
    el.llmLabel.textContent = isLive
      ? `Canlı: ${state.llm.provider} (${state.llm.model})`
      : "Demo modu (API ekle)";
  }

  function syncTargetSelect() {
    const current = el.targetSelect.value;
    el.targetSelect.innerHTML = "";

    const pipeOpt = document.createElement("option");
    pipeOpt.value = "pipeline";
    pipeOpt.textContent = "Zincir (Planlama Otoritesi)";
    el.targetSelect.appendChild(pipeOpt);

    const allOpt = document.createElement("option");
    allOpt.value = "all";
    allOpt.textContent = `Tüm Ofis (${state.agentOrder.length} ajan)`;
    el.targetSelect.appendChild(allOpt);

    for (const id of state.agentOrder) {
      const agent = state.agents.get(id);
      const opt = document.createElement("option");
      opt.value = id;
      opt.textContent = `${agent.name} (${agent.role})`;
      el.targetSelect.appendChild(opt);
    }

    if (current && (current === "pipeline" || current === "all" || state.agents.has(current))) {
      el.targetSelect.value = current;
    } else {
      el.targetSelect.value = "pipeline";
    }
  }

  function selectAgent(agentId, syncTarget = true) {
    if (!state.agents.has(agentId)) return;
    state.selectedAgentId = agentId;
    if (syncTarget) {
      el.targetSelect.value = agentId;
    }
    renderInspector();
  }

  function formatShortTime(iso) {
    if (!iso) return "";
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return iso.slice(11, 19);
    return d.toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  }

  function renderInspector() {
    const agent = state.agents.get(state.selectedAgentId);
    if (!agent) return;

    el.inspectorSwatch.style.background = agent.accent_color || "#2B5F56";
    el.inspectorName.textContent = agent.name;
    el.inspectorRole.textContent = `${agent.role} — ${agent.specialty}`;
    el.inspectorBadge.textContent = agent.status_label;
    el.inspectorBadge.className = `status-pill status-${agent.status}`;
    el.inspectorDetail.textContent = agent.status_detail || "";
    el.inspectorMeta.textContent = `Çalıştırma: ${agent.run_count}`;
    el.resetBtn.disabled = agent.status === "thinking" || agent.status === "tool";

    if (agent.last_prompt) {
      el.lastPromptBox.classList.remove("hidden");
      el.lastPromptText.textContent = agent.last_prompt;
    } else {
      el.lastPromptBox.classList.add("hidden");
    }

    if (agent.output) {
      el.outputContent.className = "output-viewer";
      el.outputContent.innerHTML = renderMarkdown(agent.output);
    } else {
      el.outputContent.className = "output-viewer empty-state";
      el.outputContent.textContent =
        agent.status === "thinking" || agent.status === "tool"
          ? "Ajan şu an görev üzerinde çalışıyor; tamamlandığında çıktı burada görünecek..."
          : "Bu ajana henüz görev gönderilmedi. Alt çubuktan prompt yazıp gönderebilirsin.";
    }

    const logs = agent.logs || [];
    el.logCount.textContent = String(logs.length);
    if (logs.length === 0) {
      el.logsList.className = "log-stream empty-state";
      el.logsList.textContent = "Henüz log kaydı yok.";
    } else {
      el.logsList.className = "log-stream";
      el.logsList.innerHTML = logs
        .slice()
        .reverse()
        .map(
          (entry) =>
            `<div class="log-row"><span class="log-time">${escapeHtml(formatShortTime(entry.timestamp))}</span>` +
            `<span class="log-level-${escapeHtml(entry.level)}">${escapeHtml(entry.message)}</span></div>`
        )
        .join("");
    }

    const tools = agent.tool_calls || [];
    el.toolCount.textContent = String(tools.length);
    if (tools.length === 0) {
      el.toolsList.className = "tool-list empty-state";
      el.toolsList.textContent = "Henüz araç çağrısı yapılmadı.";
    } else {
      el.toolsList.className = "tool-list";
      el.toolsList.innerHTML = tools
        .slice()
        .reverse()
        .map(
          (call) =>
            `<div class="tool-card">` +
            `<div class="tool-card-head"><span>${escapeHtml(call.tool_name)}</span>` +
            `<span>${escapeHtml(formatShortTime(call.timestamp))}</span></div>` +
            `<div class="tool-card-detail">${escapeHtml(call.detail)}</div>` +
            `</div>`
        )
        .join("");
    }
  }

  /* ========================================================================
   *  2.5D ISOMETRIC ARCHITECTURAL STUDIO ENGINE
   * ======================================================================== */

  function resizeCanvas() {
    const rect = canvas.parentElement.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(320, Math.floor(rect.width * dpr));
    canvas.height = Math.max(280, Math.floor(rect.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function updateIsoMetrics(w, h) {
    const count = state.agentOrder.length;
    const gridSize = count > 8 ? 11 : count > 4 ? 10 : 8;
    const hubX = gridSize * 0.5;
    const hubY = gridSize * 0.5;
    const maxTileW = Math.min((w - 72) / (gridSize * 2), (h - 150) / gridSize);
    const tw = Math.max(18, Math.min(46, maxTileW));
    const th = tw * 0.5;
    const zs = tw * 0.58;
    const roomHeightPx = gridSize * th * 2;
    const wallTopAllowance = zs * 2.3;
    const ox = w * 0.5;
    const oy = Math.max(wallTopAllowance + 42, (h - roomHeightPx) * 0.5 + wallTopAllowance * 0.45);
    state.iso = { ox, oy, tw, th, zs, gridSize, hubX, hubY };
  }

  function iso(gx, gy, gz = 0) {
    const { ox, oy, tw, th, zs } = state.iso;
    return {
      x: ox + (gx - gy) * tw,
      y: oy + (gx + gy) * th - gz * zs,
    };
  }

  function shadeHex(hex, factor) {
    const clean = (hex || "#2B5F56").replace("#", "");
    const num = parseInt(clean, 16);
    if (Number.isNaN(num)) return hex;
    const r = Math.min(255, Math.max(0, Math.round(((num >> 16) & 255) * factor)));
    const g = Math.min(255, Math.max(0, Math.round(((num >> 8) & 255) * factor)));
    const b = Math.min(255, Math.max(0, Math.round((num & 255) * factor)));
    return `rgb(${r}, ${g}, ${b})`;
  }

  function drawPoly(points, fill, stroke = null, lineWidth = 1) {
    ctx.beginPath();
    ctx.moveTo(points[0].x, points[0].y);
    for (let i = 1; i < points.length; i++) {
      ctx.lineTo(points[i].x, points[i].y);
    }
    ctx.closePath();
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill();
    }
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.lineWidth = lineWidth;
      ctx.lineJoin = "round";
      ctx.stroke();
    }
  }

  function drawIsoBox(x, y, z, dx, dy, dz, colors, stroke = "rgba(30,36,43,0.16)") {
    const p000 = iso(x, y, z);
    const p100 = iso(x + dx, y, z);
    const p110 = iso(x + dx, y + dy, z);
    const p010 = iso(x, y + dy, z);

    const p001 = iso(x, y, z + dz);
    const p101 = iso(x + dx, y, z + dz);
    const p111 = iso(x + dx, y + dy, z + dz);
    const p011 = iso(x, y + dy, z + dz);

    // Left visible face (y + dy plane)
    drawPoly([p010, p110, p111, p011], colors.left, stroke, 0.9);
    // Right visible face (x + dx plane)
    drawPoly([p100, p110, p111, p101], colors.right, stroke, 0.9);
    // Top face (z + dz plane)
    drawPoly([p001, p101, p111, p011], colors.top, stroke, 0.9);
  }

  function drawIsoEllipseShadow(gx, gy, rx, ry, alpha = 0.14) {
    const p = iso(gx, gy, 0.01);
    const { tw, th } = state.iso;
    ctx.save();
    ctx.fillStyle = `rgba(30, 36, 43, ${alpha})`;
    ctx.beginPath();
    ctx.ellipse(p.x, p.y, rx * tw, ry * th, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawStudioBackdrop(w, h) {
    ctx.fillStyle = "#E9E5DC";
    ctx.fillRect(0, 0, w, h);

    // Subtle architectural drafting crosshairs in background
    ctx.strokeStyle = "rgba(30, 36, 43, 0.035)";
    ctx.lineWidth = 1;
    const step = 36;
    ctx.beginPath();
    for (let x = step; x < w; x += step) {
      ctx.moveTo(x, 0);
      ctx.lineTo(x, h);
    }
    for (let y = step; y < h; y += step) {
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
    }
    ctx.stroke();
  }

  function drawStudioRoom() {
    const N = state.iso.gridSize;
    const wallH = 2.35;
    const wallT = 0.24;
    const slabH = 0.36;

    // Soft ambient shadow beneath the floating architectural diorama
    const s0 = iso(0.15, 0.15, -slabH - 0.12);
    const s1 = iso(N + 0.25, 0.15, -slabH - 0.12);
    const s2 = iso(N + 0.25, N + 0.25, -slabH - 0.12);
    const s3 = iso(0.15, N + 0.25, -slabH - 0.12);
    drawPoly([s0, s1, s2, s3], "rgba(30, 36, 43, 0.10)");

    // Floor slab sides
    const f01 = iso(0, N, 0);
    const f11 = iso(N, N, 0);
    const f10 = iso(N, 0, 0);
    const b01 = iso(0, N, -slabH);
    const b11 = iso(N, N, -slabH);
    const b10 = iso(N, 0, -slabH);
    drawPoly([f01, f11, b11, b01], "#CFC8B7", "rgba(30,36,43,0.16)", 1);
    drawPoly([f10, f11, b11, b10], "#B9B09E", "rgba(30,36,43,0.16)", 1);

    // Checker parquet studio floor tiles
    for (let gx = 0; gx < N; gx++) {
      for (let gy = 0; gy < N; gy++) {
        const isAlt = (gx + gy) % 2 === 0;
        const fill = isAlt ? "#F3EFE6" : "#ECE7DC";
        drawPoly(
          [iso(gx, gy, 0), iso(gx + 1, gy, 0), iso(gx + 1, gy + 1, 0), iso(gx, gy + 1, 0)],
          fill,
          "rgba(30, 36, 43, 0.055)",
          0.7
        );
      }
    }

    // Back-left architectural wall (along x = 0, y = 0..N)
    drawIsoBox(-wallT, -wallT, 0, wallT, N + wallT, wallH, {
      top: "#F9F7F1",
      left: "#DDD6C8",
      right: "#EFECE3",
    });

    // Back-right architectural wall (along y = 0, x = 0..N)
    drawIsoBox(0, -wallT, 0, N, wallT, wallH, {
      top: "#F9F7F1",
      left: "#E5DFD2",
      right: "#CFC7B6",
    });

    // Baseboard trim on both inner walls
    drawPoly(
      [iso(0, 0, 0), iso(0, N, 0), iso(0, N, 0.14), iso(0, 0, 0.14)],
      "#C8BFAE"
    );
    drawPoly(
      [iso(0, 0, 0), iso(N, 0, 0), iso(N, 0, 0.14), iso(0, 0, 0.14)],
      "#BEB4A2"
    );

    // Daylight Studio Windows on Back-Left Wall (x = 0, y = 1.4..6.2)
    const winSpans = [
      [1.3, 3.4],
      [4.0, 6.1],
    ];
    for (const [wy1, wy2] of winSpans) {
      const z1 = 0.72;
      const z2 = 1.98;
      // Window frame
      drawPoly(
        [iso(0.01, wy1, z1), iso(0.01, wy2, z1), iso(0.01, wy2, z2), iso(0.01, wy1, z2)],
        "#CFE3E1",
        "#8D9D9B",
        1.4
      );
      // Window glass reflection diagonal
      drawPoly(
        [
          iso(0.015, wy1 + 0.18, z1 + 0.12),
          iso(0.015, wy1 + 0.75, z1 + 0.12),
          iso(0.015, wy1 + 1.15, z2 - 0.12),
          iso(0.015, wy1 + 0.58, z2 - 0.12),
        ],
        "rgba(255, 255, 255, 0.5)"
      );
      // Center mullion
      const ym = (wy1 + wy2) / 2;
      ctx.beginPath();
      const m1 = iso(0.02, ym, z1);
      const m2 = iso(0.02, ym, z2);
      ctx.moveTo(m1.x, m1.y);
      ctx.lineTo(m2.x, m2.y);
      ctx.strokeStyle = "#8D9D9B";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      // Warm daylight sunbeam cast onto the studio floor
      drawPoly(
        [
          iso(0.05, wy1, 0.01),
          iso(0.05, wy2, 0.01),
          iso(2.45, wy2 + 0.35, 0.01),
          iso(2.45, wy1 + 0.35, 0.01),
        ],
        "rgba(255, 246, 214, 0.24)"
      );
    }

    // Architectural Whiteboard on Back-Right Wall (y = 0, x = 2.0..5.4)
    const bx1 = 2.0;
    const bx2 = 5.4;
    const bz1 = 0.85;
    const bz2 = 1.95;
    drawPoly(
      [iso(bx1, 0.01, bz1), iso(bx2, 0.01, bz1), iso(bx2, 0.01, bz2), iso(bx1, 0.01, bz2)],
      "#FFFFFF",
      "#9DA5AE",
      1.5
    );
    // Tiny sticky notes on whiteboard
    const notes = [
      { x: 2.35, z: 1.55, c: "#F2CF66" },
      { x: 2.95, z: 1.55, c: "#88C7B7" },
      { x: 3.55, z: 1.55, c: "#E8A28E" },
      { x: 2.65, z: 1.18, c: "#9BBDF2" },
    ];
    for (const n of notes) {
      drawPoly(
        [
          iso(n.x, 0.02, n.z),
          iso(n.x + 0.38, 0.02, n.z),
          iso(n.x + 0.38, 0.02, n.z + 0.24),
          iso(n.x, 0.02, n.z + 0.24),
        ],
        n.c
      );
    }
    // Flowchart line on right side of whiteboard
    const fl1 = iso(4.15, 0.02, 1.65);
    const fl2 = iso(5.1, 0.02, 1.65);
    const fl3 = iso(4.15, 0.02, 1.38);
    const fl4 = iso(4.9, 0.02, 1.38);
    ctx.strokeStyle = "rgba(43, 95, 86, 0.45)";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(fl1.x, fl1.y);
    ctx.lineTo(fl2.x, fl2.y);
    ctx.moveTo(fl3.x, fl3.y);
    ctx.lineTo(fl4.x, fl4.y);
    ctx.stroke();

    // Central woven studio rug under the Dispatch Hub
    const { hubX, hubY } = state.iso;
    drawPoly(
      [
        iso(hubX - 1.2, hubY - 1.2, 0.015),
        iso(hubX + 1.2, hubY - 1.2, 0.015),
        iso(hubX + 1.2, hubY + 1.2, 0.015),
        iso(hubX - 1.2, hubY + 1.2, 0.015),
      ],
      "rgba(43, 95, 86, 0.09)",
      "rgba(43, 95, 86, 0.24)",
      1.1
    );
  }

  function drawIsoPlant(gx, gy) {
    drawIsoEllipseShadow(gx + 0.35, gy + 0.35, 0.42, 0.42, 0.14);
    // Ceramic pot
    drawIsoBox(gx + 0.12, gy + 0.12, 0, 0.46, 0.46, 0.42, {
      top: "#7A5E46",
      left: "#D4B89B",
      right: "#B89A7C",
    });
    // Layered isometric foliage
    const center = iso(gx + 0.35, gy + 0.35, 0.56);
    const r = state.iso.tw * 0.34;
    const leaves = [
      { dx: -r * 0.45, dy: -r * 0.15, rx: r * 0.55, ry: r * 0.34, c: "#437360" },
      { dx: r * 0.42, dy: -r * 0.1, rx: r * 0.52, ry: r * 0.34, c: "#3B6655" },
      { dx: 0, dy: -r * 0.58, rx: r * 0.5, ry: r * 0.38, c: "#548C75" },
      { dx: -r * 0.12, dy: -r * 0.35, rx: r * 0.45, ry: r * 0.3, c: "#67A187" },
    ];
    for (const lf of leaves) {
      ctx.fillStyle = lf.c;
      ctx.beginPath();
      ctx.ellipse(center.x + lf.dx, center.y + lf.dy, lf.rx, lf.ry, 0, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  function drawBookshelf(gx, gy) {
    drawIsoBox(gx, gy, 0, 1.35, 0.44, 1.48, {
      top: "#DFCBB0",
      left: "#C7AE8D",
      right: "#B19674",
    });
    // Colorful books arranged on two shelves
    const bookColors = ["#2B5F56", "#C88D1E", "#3A5A8C", "#B87333", "#6B5B7B"];
    for (let shelf = 0; shelf < 2; shelf++) {
      const sz = 0.22 + shelf * 0.58;
      for (let i = 0; i < 5; i++) {
        const bx = gx + 0.12 + i * 0.22;
        drawIsoBox(bx, gy + 0.08, sz, 0.17, 0.32, 0.36, {
          top: shadeHex(bookColors[i % bookColors.length], 1.15),
          left: bookColors[i % bookColors.length],
          right: shadeHex(bookColors[i % bookColors.length], 0.8),
        }, "rgba(30,36,43,0.12)");
      }
    }
  }

  function drawFloorCables(stations, t) {
    const hx = state.iso.hubX;
    const hy = state.iso.hubY;
    for (const st of stations) {
      const agent = state.agents.get(st.agentId);
      const active = agent && (agent.status === "thinking" || agent.status === "tool");
      const pHub = iso(hx, hy, 0.03);
      const pMid = iso(st.gx, hy, 0.03);
      const pDesk = iso(st.gx, st.gy, 0.03);

      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pHub.x, pHub.y);
      ctx.lineTo(pMid.x, pMid.y);
      ctx.lineTo(pDesk.x, pDesk.y);
      ctx.setLineDash(active ? [6, 5] : [3, 6]);
      ctx.lineDashOffset = active ? -t * 0.035 : 0;
      ctx.strokeStyle = active ? "rgba(43, 95, 86, 0.65)" : "rgba(30, 36, 43, 0.14)";
      ctx.lineWidth = active ? 2.2 : 1.2;
      ctx.stroke();
      ctx.restore();
    }
  }

  function drawDispatchHub(t) {
    const hx = state.iso.hubX;
    const hy = state.iso.hubY;
    const anyBusy = Array.from(state.agents.values()).some(
      (a) => a.status === "thinking" || a.status === "tool"
    );

    // Shadow under central dispatch hub
    drawIsoEllipseShadow(hx, hy, 1.0, 0.95, 0.13);

    // Pedestal base
    drawIsoBox(hx - 0.45, hy - 0.45, 0, 0.9, 0.9, 0.44, {
      top: "#D8D2C5",
      left: "#CFC8B8",
      right: "#B6AF9E",
    });

    // Architectural tabletop
    drawIsoBox(hx - 0.72, hy - 0.72, 0.44, 1.44, 1.44, 0.12, {
      top: "#FFFFFF",
      left: "#E4DFD4",
      right: "#CFC8B8",
    });

    // Center command console pad glowing on top
    const glow = anyBusy ? 0.85 + Math.sin(t * 0.008) * 0.15 : 0.45;
    drawPoly(
      [
        iso(hx - 0.42, hy - 0.42, 0.57),
        iso(hx + 0.42, hy - 0.42, 0.57),
        iso(hx + 0.42, hy + 0.42, 0.57),
        iso(hx - 0.42, hy + 0.42, 0.57),
      ],
      anyBusy ? `rgba(43, 95, 86, ${glow * 0.22})` : "rgba(43, 95, 86, 0.09)",
      anyBusy ? "#2B5F56" : "rgba(43, 95, 86, 0.45)",
      1.3
    );

    // Floating crisp label under hub
    const lbl = iso(hx + 0.55, hy + 0.85, 0);
    ctx.save();
    ctx.textAlign = "center";
    ctx.fillStyle = "#1E242B";
    ctx.font = '700 11px "Plus Jakarta Sans", sans-serif';
    ctx.fillText("Komut Masası", lbl.x, lbl.y + 8);
    ctx.restore();
  }

  function computeStations() {
    const count = state.agentOrder.length;
    const N = state.iso.gridSize;
    const presets = {
      1: [{ gx: 2.2, gy: 2.4, facing: "se" }],
      2: [
        { gx: 1.7, gy: 5.1, facing: "ne" },
        { gx: 5.1, gy: 1.7, facing: "sw" },
      ],
      3: [
        { gx: 1.65, gy: 5.15, facing: "ne" },
        { gx: 5.15, gy: 1.65, facing: "sw" },
        { gx: 6.1, gy: 5.85, facing: "nw" },
      ],
      4: [
        { gx: 1.65, gy: 2.25, facing: "se" },
        { gx: 5.25, gy: 1.65, facing: "sw" },
        { gx: 1.75, gy: 5.75, facing: "ne" },
        { gx: 5.85, gy: 5.75, facing: "nw" },
      ],
      8: [
        { gx: 2.2, gy: 1.75, facing: "sw" },
        { gx: 5.0, gy: 1.55, facing: "sw" },
        { gx: 7.9, gy: 1.85, facing: "sw" },
        { gx: 1.7, gy: 5.0, facing: "ne" },
        { gx: 8.2, gy: 4.95, facing: "nw" },
        { gx: 2.15, gy: 8.1, facing: "ne" },
        { gx: 5.1, gy: 8.25, facing: "nw" },
        { gx: 8.0, gy: 8.0, facing: "nw" },
      ],
      9: [
        { gx: 2.0, gy: 1.7, facing: "sw" },  // planlama
        { gx: 5.5, gy: 1.6, facing: "sw" },  // arastirma
        { gx: 9.0, gy: 1.7, facing: "sw" },  // cozumleme
        { gx: 1.65, gy: 5.2, facing: "ne" }, // kodlama_backend
        { gx: 9.35, gy: 5.2, facing: "nw" }, // kodlama_frontend
        { gx: 1.8, gy: 8.7, facing: "ne" },  // sadelestirme
        { gx: 4.35, gy: 9.15, facing: "nw" }, // test
        { gx: 6.95, gy: 9.15, facing: "nw" }, // aciklama
        { gx: 9.3, gy: 8.7, facing: "nw" },  // editor
      ],
    };

    const slots = presets[count] || [];
    if (slots.length < count) {
      const radius = N * 0.34;
      const cx = state.iso.hubX;
      const cy = state.iso.hubY;
      for (let i = 0; i < count; i++) {
        const angle = -Math.PI * 0.75 + (i * Math.PI * 2) / count;
        const gx = Math.max(1.5, Math.min(N - 1.6, cx + Math.cos(angle) * radius));
        const gy = Math.max(1.5, Math.min(N - 1.6, cy + Math.sin(angle) * radius));
        const facing = gy < cy ? "sw" : gx < cx ? "ne" : "nw";
        slots.push({ gx, gy, facing });
      }
    }

    return state.agentOrder.map((agentId, idx) => ({
      agentId,
      gx: slots[idx].gx,
      gy: slots[idx].gy,
      facing: slots[idx].facing,
      depth: slots[idx].gx + slots[idx].gy,
    }));
  }

  function drawIsometricCharacter(cx, cy, agent, t, facing) {
    const status = agent.status || "idle";
    const isBusy = status === "thinking" || status === "tool";
    const breath = Math.sin(t * 0.004 + cx * 3) * 0.025;
    const bounce = status === "tool" ? Math.abs(Math.sin(t * 0.016)) * 0.035 : breath;
    const shirt = agent.accent_color || "#2B5F56";

    // Ground shadow under chair
    drawIsoEllipseShadow(cx, cy, 0.42, 0.36, 0.16);

    // Swivel chair pedestal + seat
    drawIsoBox(cx - 0.12, cy - 0.12, 0, 0.24, 0.24, 0.28, {
      top: "#555F6B",
      left: "#48525D",
      right: "#363F49",
    });
    drawIsoBox(cx - 0.28, cy - 0.28, 0.28, 0.56, 0.56, 0.11, {
      top: "#4A545F",
      left: "#3B444E",
      right: "#2E363E",
    });

    // Seated lower body (trousers)
    drawIsoBox(cx - 0.22, cy - 0.2, 0.39, 0.44, 0.42, 0.22, {
      top: "#343D48",
      left: "#2B333C",
      right: "#222931",
    });

    // Isometric torso (shirt / jacket in agent's accent color)
    const leanZ = 0.61 + bounce;
    drawIsoBox(cx - 0.24, cy - 0.22, leanZ, 0.48, 0.44, 0.48, {
      top: shadeHex(shirt, 1.15),
      left: shirt,
      right: shadeHex(shirt, 0.78),
    });

    // Distinct collar / scarf / vest accent strip
    drawIsoBox(cx - 0.16, cy - 0.14, leanZ + 0.44, 0.32, 0.28, 0.07, {
      top: "#F8F7F3",
      left: "#E3DED2",
      right: "#CFC8B8",
    }, "rgba(30,36,43,0.08)");

    // Articulated arms (typing animation when running a tool, chin rest when thinking)
    const armOffsetX = facing === "ne" ? 0.24 : facing === "sw" ? -0.24 : 0.0;
    const armOffsetY = facing === "ne" ? -0.24 : facing === "sw" ? 0.24 : -0.24;

    if (status === "tool") {
      const lType = Math.sin(t * 0.028) * 0.06;
      const rType = Math.cos(t * 0.028) * 0.06;
      drawIsoBox(cx + armOffsetX - 0.14, cy + armOffsetY - 0.06, leanZ + 0.16 + lType, 0.14, 0.16, 0.12, {
        top: "#F1D2B6",
        left: "#E4BE9C",
        right: "#D1A986",
      });
      drawIsoBox(cx + armOffsetX + 0.06, cy + armOffsetY + 0.08, leanZ + 0.16 + rType, 0.14, 0.16, 0.12, {
        top: "#F1D2B6",
        left: "#E4BE9C",
        right: "#D1A986",
      });
    } else if (status === "thinking") {
      const handBob = Math.sin(t * 0.007) * 0.04;
      drawIsoBox(cx + 0.14, cy + 0.06, leanZ + 0.38 + handBob, 0.13, 0.13, 0.12, {
        top: "#F1D2B6",
        left: "#E4BE9C",
        right: "#D1A986",
      });
    }

    // 2.5D Isometric Head (rounded-style architectural figure head)
    const headBaseZ = leanZ + 0.51;
    const headTilt = status === "thinking" ? Math.sin(t * 0.005) * 0.03 : 0;
    const hCenter = iso(cx + headTilt, cy, headBaseZ + 0.22);
    const hr = state.iso.tw * 0.26;

    ctx.save();
    // Neck
    ctx.fillStyle = "#DFB895";
    ctx.fillRect(hCenter.x - hr * 0.28, hCenter.y + hr * 0.55, hr * 0.56, hr * 0.38);

    // Head sphere with warm studio shading
    const grad = ctx.createRadialGradient(
      hCenter.x - hr * 0.3,
      hCenter.y - hr * 0.3,
      hr * 0.12,
      hCenter.x,
      hCenter.y,
      hr
    );
    grad.addColorStop(0, "#F9E2CB");
    grad.addColorStop(1, "#DFB792");
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.arc(hCenter.x, hCenter.y, hr, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "rgba(30, 36, 43, 0.55)";
    ctx.lineWidth = 1.1;
    ctx.stroke();

    // Hair cap tailored slightly per agent
    const hairPalette = {
      planlama: "#2D333B",
      arastirma: "#2F353C",
      cozumleme: "#4A334F",
      kodlama_backend: "#3B2F2A",
      kodlama_frontend: "#263B42",
      sadelestirme: "#374737",
      test: "#5A2A2A",
      aciklama: "#5C4326",
      editor: "#5A3B28",
    };
    const hairColor = hairPalette[agent.agent_id] || "#383D45";
    ctx.fillStyle = hairColor;
    ctx.beginPath();
    ctx.arc(hCenter.x, hCenter.y - hr * 0.14, hr * 0.96, Math.PI * 1.05, Math.PI * 2.02);
    ctx.closePath();
    ctx.fill();

    // Glasses for Araştırma Ajanı
    if (agent.agent_id === "arastirma") {
      ctx.strokeStyle = "#1E242B";
      ctx.lineWidth = 1.1;
      const gxOff = facing === "sw" ? -hr * 0.2 : hr * 0.2;
      ctx.strokeRect(hCenter.x + gxOff - 5, hCenter.y - 1.5, 4.5, 3.5);
      ctx.strokeRect(hCenter.x + gxOff + 1, hCenter.y - 1.5, 4.5, 3.5);
    }

    // Subtle expressive eyes facing their workstation
    const eyeShift = facing === "sw" ? -hr * 0.28 : facing === "ne" ? hr * 0.26 : 0;
    ctx.fillStyle = "#1E242B";
    ctx.beginPath();
    ctx.arc(hCenter.x + eyeShift - 2.3, hCenter.y + 0.5, 1.25, 0, Math.PI * 2);
    ctx.arc(hCenter.x + eyeShift + 2.6, hCenter.y + 0.5, 1.25, 0, Math.PI * 2);
    ctx.fill();

    // Chair backrest drawn cleanly if character faces away from camera
    if (facing === "nw" || facing === "ne") {
      const chairTop = iso(cx - 0.18, cy + 0.28, 0.82);
      ctx.fillStyle = "rgba(58, 67, 77, 0.82)";
      ctx.beginPath();
      ctx.roundRect(chairTop.x - hr * 0.85, chairTop.y - hr * 0.2, hr * 1.7, hr * 1.15, 5);
      ctx.fill();
    }

    // Thought bubble / status halo above head when active
    if (status === "thinking") {
      const bubbleY = hCenter.y - hr - 16;
      ctx.fillStyle = "rgba(255, 255, 255, 0.95)";
      ctx.strokeStyle = STATUS_COLORS.thinking;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.roundRect(hCenter.x - 18, bubbleY - 9, 36, 18, 9);
      ctx.fill();
      ctx.stroke();

      for (let i = 0; i < 3; i++) {
        const dy = Math.sin(t * 0.009 + i * 1.2) * 2.2;
        ctx.fillStyle = STATUS_COLORS.thinking;
        ctx.beginPath();
        ctx.arc(hCenter.x - 8 + i * 8, bubbleY + dy, 2.3, 0, Math.PI * 2);
        ctx.fill();
      }
    } else if (status === "tool") {
      const badgeY = hCenter.y - hr - 16;
      const pulse = 0.85 + Math.sin(t * 0.01) * 0.15;
      ctx.fillStyle = `rgba(255, 249, 232, ${pulse})`;
      ctx.strokeStyle = STATUS_COLORS.tool;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.roundRect(hCenter.x - 20, badgeY - 9, 40, 18, 9);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = "#8A5E08";
      ctx.font = '700 9.5px "JetBrains Mono", monospace';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("RUN", hCenter.x, badgeY + 0.5);
    } else if (status === "done") {
      const badgeY = hCenter.y - hr - 16;
      ctx.fillStyle = STATUS_COLORS.done;
      ctx.beginPath();
      ctx.arc(hCenter.x, badgeY, 9, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(hCenter.x - 4, badgeY);
      ctx.lineTo(hCenter.x - 1, badgeY + 3);
      ctx.lineTo(hCenter.x + 4.5, badgeY - 3);
      ctx.stroke();
    } else if (status === "error") {
      const badgeY = hCenter.y - hr - 16;
      ctx.fillStyle = STATUS_COLORS.error;
      ctx.beginPath();
      ctx.arc(hCenter.x, badgeY, 9, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.font = '700 12px "Plus Jakarta Sans", sans-serif';
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("!", hCenter.x, badgeY + 0.5);
    }

    ctx.restore();
    return { x: hCenter.x, y: hCenter.y };
  }

  function drawWorkstation(station, agent, t) {
    const { gx, gy, facing } = station;
    const isSelected = state.selectedAgentId === station.agentId;
    const isHovered = state.hoveredAgentId === station.agentId;
    const status = agent.status || "idle";
    const statusColor = STATUS_COLORS[status] || STATUS_COLORS.idle;
    const isBusy = status === "thinking" || status === "tool";

    // Station floor pad (selection / hover highlight)
    const pad = 1.05;
    const padPts = [
      iso(gx - pad, gy - pad, 0.02),
      iso(gx + pad, gy - pad, 0.02),
      iso(gx + pad, gy + pad, 0.02),
      iso(gx - pad, gy + pad, 0.02),
    ];

    if (isSelected || isHovered || isBusy) {
      const fill = isSelected
        ? "rgba(43, 95, 86, 0.14)"
        : isHovered
        ? "rgba(30, 36, 43, 0.06)"
        : "rgba(212, 163, 56, 0.09)";
      const stroke = isSelected
        ? "#2B5F56"
        : isBusy
        ? statusColor
        : "rgba(30, 36, 43, 0.25)";
      drawPoly(padPts, fill, stroke, isSelected ? 2 : 1.2);
    }

    // Determine desk & character offsets based on facing so painter order stays accurate
    let deskX = gx - 0.72;
    let deskY = gy - 0.42;
    let deskDx = 1.44;
    let deskDy = 0.78;
    let charX = gx;
    let charY = gy + 0.68;
    let drawCharFirst = false;

    if (facing === "ne") {
      deskX = gx - 0.42;
      deskY = gy - 0.72;
      deskDx = 0.78;
      deskDy = 1.44;
      charX = gx - 0.68;
      charY = gy + 0.08;
      drawCharFirst = true;
    } else if (facing === "sw") {
      deskX = gx - 0.72;
      deskY = gy - 0.42;
      deskDx = 1.44;
      deskDy = 0.78;
      charX = gx + 0.05;
      charY = gy - 0.68;
      drawCharFirst = true;
    } else if (facing === "nw") {
      deskX = gx - 0.72;
      deskY = gy - 0.42;
      deskDx = 1.44;
      deskDy = 0.78;
      charX = gx;
      charY = gy + 0.68;
      drawCharFirst = false;
    }

    const drawDeskFurniture = () => {
      // Desk shadow
      drawIsoEllipseShadow(deskX + deskDx * 0.5, deskY + deskDy * 0.5, deskDx * 0.68, deskDy * 0.72, 0.13);

      // 4 Architectural Desk Legs
      const legW = 0.09;
      const legH = 0.68;
      const legColors = { top: "#55606C", left: "#444E58", right: "#333B43" };
      drawIsoBox(deskX + 0.06, deskY + 0.06, 0, legW, legW, legH, legColors, null);
      drawIsoBox(deskX + deskDx - 0.15, deskY + 0.06, 0, legW, legW, legH, legColors, null);
      drawIsoBox(deskX + 0.06, deskY + deskDy - 0.15, 0, legW, legW, legH, legColors, null);
      drawIsoBox(deskX + deskDx - 0.15, deskY + deskDy - 0.15, 0, legW, legW, legH, legColors, null);

      // Warm Oak Tabletop
      drawIsoBox(deskX, deskY, legH, deskDx, deskDy, 0.1, {
        top: "#EEDFC4",
        left: "#D1BA95",
        right: "#B99F78",
      });

      const topZ = legH + 0.1;

      // Monitor stand + widescreen 2.5D monitor
      const mx = deskX + deskDx * 0.5 - 0.28;
      const my = deskY + deskDy * 0.5 - 0.16;
      const mDx = deskDx > deskDy ? 0.56 : 0.16;
      const mDy = deskDx > deskDy ? 0.16 : 0.56;

      drawIsoBox(mx + mDx * 0.3, my + mDy * 0.3, topZ, mDx * 0.4, mDy * 0.4, 0.12, {
        top: "#555F6A",
        left: "#434C56",
        right: "#313840",
      });
      drawIsoBox(mx, my, topZ + 0.12, mDx, mDy, 0.44, {
        top: "#3B444E",
        left: isBusy ? "#1D3236" : "#2D353E",
        right: isBusy ? "#223D42" : "#242B33",
      });

      // Glowing monitor activity bars on visible front face
      if (isBusy || status === "done" || status === "error") {
        const screenColor =
          status === "tool"
            ? "#F2C14E"
            : status === "thinking"
            ? "#7AAAF8"
            : status === "done"
            ? "#5CC98D"
            : "#EA7268";
        const pulse = isBusy ? 0.65 + Math.sin(t * 0.01) * 0.35 : 0.9;
        ctx.save();
        ctx.globalAlpha = pulse;
        if (deskDx > deskDy) {
          drawPoly(
            [
              iso(mx + 0.06, my + mDy + 0.01, topZ + 0.18),
              iso(mx + mDx - 0.06, my + mDy + 0.01, topZ + 0.18),
              iso(mx + mDx - 0.06, my + mDy + 0.01, topZ + 0.49),
              iso(mx + 0.06, my + mDy + 0.01, topZ + 0.49),
            ],
            screenColor
          );
        } else {
          drawPoly(
            [
              iso(mx + mDx + 0.01, my + 0.06, topZ + 0.18),
              iso(mx + mDx + 0.01, my + mDy - 0.06, topZ + 0.18),
              iso(mx + mDx + 0.01, my + mDy - 0.06, topZ + 0.49),
              iso(mx + mDx + 0.01, my + 0.06, topZ + 0.49),
            ],
            screenColor
          );
        }
        ctx.restore();
      }

      // Desk Status Beacon Lamp
      const lampX = deskX + 0.16;
      const lampY = deskY + 0.16;
      drawIsoBox(lampX, lampY, topZ, 0.16, 0.16, 0.24, {
        top: statusColor,
        left: shadeHex(statusColor, 0.9),
        right: shadeHex(statusColor, 0.75),
      });
      if (isBusy) {
        const lp = iso(lampX + 0.08, lampY + 0.08, topZ + 0.26);
        const halo = 7 + Math.sin(t * 0.009) * 3;
        ctx.save();
        ctx.fillStyle = statusColor;
        ctx.globalAlpha = 0.28;
        ctx.beginPath();
        ctx.arc(lp.x, lp.y, halo, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }

      // Small coffee mug on opposite corner
      const mugX = deskX + deskDx - 0.28;
      const mugY = deskY + deskDy - 0.28;
      drawIsoBox(mugX, mugY, topZ, 0.14, 0.14, 0.14, {
        top: "#7A573B",
        left: "#FFFFFF",
        right: "#E5E0D5",
      });

      // Subtle rising coffee steam when working
      if (isBusy) {
        const stPt = iso(mugX + 0.07, mugY + 0.07, topZ + 0.18);
        const rise = ((t * 0.018) % 10);
        ctx.save();
        ctx.strokeStyle = `rgba(120, 115, 105, ${0.42 - rise * 0.038})`;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(stPt.x, stPt.y - rise);
        ctx.quadraticCurveTo(stPt.x + 3, stPt.y - rise - 4, stPt.x - 1, stPt.y - rise - 8);
        ctx.stroke();
        ctx.restore();
      }
    };

    // Painter's ordering between character and desk
    if (drawCharFirst) {
      drawIsometricCharacter(charX, charY, agent, t, facing);
      drawDeskFurniture();
    } else {
      drawDeskFurniture();
      drawIsometricCharacter(charX, charY, agent, t, facing);
    }

    // Crisp nameplate & live status pill anchored below the isometric station
    const anchor = iso(gx + 0.55, gy + 0.85, 0);
    const labelText = agent.name;
    const statusText = agent.status_label;

    ctx.save();
    ctx.font = '700 11.5px "Plus Jakarta Sans", sans-serif';
    const nameW = ctx.measureText(labelText).width;
    ctx.font = '600 10px "Plus Jakarta Sans", sans-serif';
    const stW = ctx.measureText(statusText).width;
    const pillW = Math.max(nameW, stW) + 26;
    const pillH = 34;
    const px = anchor.x - pillW / 2;
    const py = anchor.y + 4;

    ctx.fillStyle = isSelected ? "#FFFFFF" : "rgba(248, 247, 243, 0.94)";
    ctx.strokeStyle = isSelected ? "#2B5F56" : "#CFC8B8";
    ctx.lineWidth = isSelected ? 1.8 : 1;
    ctx.beginPath();
    ctx.roundRect(px, py, pillW, pillH, 8);
    ctx.fill();
    ctx.stroke();

    // Accent dot next to name
    ctx.fillStyle = statusColor;
    ctx.beginPath();
    ctx.arc(px + 10, py + 12, 3.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "#1E242B";
    ctx.font = '700 11.5px "Plus Jakarta Sans", sans-serif';
    ctx.fillText(labelText, px + 18, py + 12);

    ctx.fillStyle = statusColor;
    ctx.font = '600 10px "Plus Jakarta Sans", sans-serif';
    ctx.fillText(statusText, px + 18, py + 25);
    ctx.restore();

    // Record screen-space hitbox for crisp clicking
    const centerScreen = iso(gx, gy, 0.55);
    state.stationHits.push({
      agentId: station.agentId,
      cx: centerScreen.x,
      cy: centerScreen.y,
      rx: state.iso.tw * 1.45,
      ry: state.iso.tw * 1.25,
    });
  }

  function drawArcPulses(stations, now) {
    const activePulses = [];
    for (const pulse of state.pulses) {
      const progress = (now - pulse.startedAt) / pulse.duration;
      if (progress >= 1) continue;
      activePulses.push(pulse);

      const targetSt = stations.find((s) => s.agentId === pulse.toAgentId);
      if (!targetSt) continue;

      const sourceSt =
        pulse.fromAgentId && pulse.fromAgentId !== "hub"
          ? stations.find((s) => s.agentId === pulse.fromAgentId)
          : null;
      const sx = sourceSt ? sourceSt.gx : state.iso.hubX;
      const sy = sourceSt ? sourceSt.gy : state.iso.hubY;

      const ease = 1 - Math.pow(1 - progress, 3);
      const gx = sx + (targetSt.gx - sx) * ease;
      const gy = sy + (targetSt.gy - sy) * ease;
      const gz = 0.72 + Math.sin(ease * Math.PI) * 2.25;
      const pt = iso(gx, gy, gz);
      const ground = iso(gx, gy, 0.04);

      ctx.save();
      ctx.fillStyle = "rgba(30, 36, 43, 0.16)";
      ctx.beginPath();
      ctx.ellipse(ground.x, ground.y, 7, 3.5, 0, 0, Math.PI * 2);
      ctx.fill();

      const cubeColors = pulse.isEscalation
        ? { top: "#EA7268", left: "#C94A3F", right: "#9E342B" }
        : { top: "#F2C14E", left: "#2B5F56", right: "#1F4942" };
      drawIsoBox(gx - 0.14, gy - 0.14, gz, 0.28, 0.28, 0.24, cubeColors);

      ctx.strokeStyle = pulse.isEscalation
        ? "rgba(201, 74, 63, 0.78)"
        : "rgba(212, 163, 56, 0.72)";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(pt.x, pt.y - 4, 11 + progress * 6, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }
    state.pulses = activePulses;
  }

  function renderFrame(now) {
    const rect = canvas.parentElement.getBoundingClientRect();
    const w = rect.width;
    const h = rect.height;

    updateIsoMetrics(w, h);
    drawStudioBackdrop(w, h);
    drawStudioRoom();

    const stations = computeStations();
    drawFloorCables(stations, now);
    state.stationHits = [];

    // Collect all depth-sorted 3D items (plants, bookshelf, hub, workstations)
    const N = state.iso.gridSize;
    const drawables = [
      { depth: 0.7, draw: () => drawIsoPlant(0.25, 0.35) },
      { depth: 1.5, draw: () => drawBookshelf(N - 2.1, 0.16) },
      { depth: N - 0.5, draw: () => drawIsoPlant(0.35, N - 1.0) },
      { depth: state.iso.hubX + state.iso.hubY, draw: () => drawDispatchHub(now) },
    ];

    for (const st of stations) {
      const agent = state.agents.get(st.agentId);
      if (!agent) continue;
      drawables.push({
        depth: st.depth,
        draw: () => drawWorkstation(st, agent, now),
      });
    }

    drawables.sort((a, b) => a.depth - b.depth);
    for (const item of drawables) {
      item.draw();
    }

    drawArcPulses(stations, now);
    requestAnimationFrame(renderFrame);
  }

  function hitTestStation(clientX, clientY) {
    const rect = canvas.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;

    // Reverse order so foreground stations win overlaps
    for (let i = state.stationHits.length - 1; i >= 0; i--) {
      const hit = state.stationHits[i];
      const dx = (x - hit.cx) / hit.rx;
      const dy = (y - hit.cy) / hit.ry;
      if (dx * dx + dy * dy <= 1) {
        return hit.agentId;
      }
    }
    return null;
  }

  canvas.addEventListener("mousemove", (evt) => {
    const hit = hitTestStation(evt.clientX, evt.clientY);
    state.hoveredAgentId = hit;
    canvas.style.cursor = hit ? "pointer" : "default";
  });

  canvas.addEventListener("mouseleave", () => {
    state.hoveredAgentId = null;
    canvas.style.cursor = "default";
  });

  canvas.addEventListener("click", (evt) => {
    const hit = hitTestStation(evt.clientX, evt.clientY);
    if (hit) {
      selectAgent(hit, true);
    }
  });

  /* ---------- Controls & API Interactions ---------- */

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const tab = btn.dataset.tab;
      state.activeTab = tab;
      document.querySelectorAll(".tab-btn").forEach((b) => {
        const active = b.dataset.tab === tab;
        b.classList.toggle("active", active);
        b.setAttribute("aria-selected", String(active));
      });
      document.querySelectorAll(".tab-pane").forEach((pane) => {
        pane.classList.toggle("active", pane.id === `tab-${tab}`);
      });
    });
  });

  el.targetSelect.addEventListener("change", () => {
    if (el.targetSelect.value !== "all" && el.targetSelect.value !== "pipeline") {
      selectAgent(el.targetSelect.value, false);
    }
  });

  el.promptInput.addEventListener("keydown", (evt) => {
    if (evt.key === "Enter" && !evt.shiftKey) {
      evt.preventDefault();
      el.dispatchForm.requestSubmit();
    }
  });

  el.dispatchForm.addEventListener("submit", async (evt) => {
    evt.preventDefault();
    const prompt = el.promptInput.value.trim();
    const target = el.targetSelect.value || "all";
    if (!prompt) {
      showToast("Önce göndermek istediğin promptu yaz.", true);
      return;
    }

    el.sendBtn.disabled = true;
    try {
      const endpoint = target === "pipeline" ? "/api/pipeline/run" : "/api/dispatch";
      const bodyPayload = target === "pipeline" ? { prompt } : { target, prompt };
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyPayload),
      });
      const data = await res.json();
      if (!res.ok) {
        showToast(data.error || "Görev gönderilemedi.", true);
        return;
      }
      el.promptInput.value = "";
      if (target === "pipeline") {
        showToast("Pipeline başlatıldı — Planlama Ajanı kapsam ve aşamaları belirliyor.");
      } else {
        showToast(
          target === "all"
            ? `Görev ${data.dispatched.length} ajana dağıtıldı.`
            : "Görev ilgili ajana iletildi."
        );
      }
    } catch {
      showToast("Sunucuya ulaşılamadı.", true);
    } finally {
      el.sendBtn.disabled = false;
      el.promptInput.focus();
    }
  });

  el.resetBtn.addEventListener("click", async () => {
    if (!state.selectedAgentId) return;
    const res = await fetch(`/api/agents/${encodeURIComponent(state.selectedAgentId)}/reset`, {
      method: "POST",
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.error || "Ajan sıfırlanamadı.", true);
      return;
    }
    showToast("Ajan durumu boşa alındı.");
  });

  el.copyBtn.addEventListener("click", async () => {
    const agent = state.agents.get(state.selectedAgentId);
    if (!agent || !agent.output) return;
    try {
      await navigator.clipboard.writeText(agent.output);
      showToast("Çıktı panoya kopyalandı.");
    } catch {
      showToast("Panoya kopyalama izni alınamadı.", true);
    }
  });

  // API Modal
  const syncProviderFields = () => {
    const isEvren = el.llmProvider.value === "evren";
    el.llmBaseUrlField.classList.toggle("hidden", !isEvren);
    if (isEvren && !el.llmBaseUrl.value.trim()) {
      el.llmBaseUrl.value = "https://evren-llmapi.ssyz.org.tr";
    }
  };

  const openModal = () => {
    el.llmProvider.value = state.llm.provider === "demo" ? "evren" : state.llm.provider;
    el.llmModel.value = state.llm.mode === "live" ? state.llm.model : "";
    el.llmBaseUrl.value = state.llm.base_url || "https://evren-llmapi.ssyz.org.tr";
    el.llmApiKey.value = "";
    syncProviderFields();
    el.llmModal.classList.remove("hidden");
    el.llmApiKey.focus();
  };

  const closeModal = () => {
    el.llmModal.classList.add("hidden");
  };

  el.llmProvider.addEventListener("change", syncProviderFields);
  el.openLlmModal.addEventListener("click", openModal);
  el.closeLlmModal.addEventListener("click", closeModal);
  el.cancelLlmBtn.addEventListener("click", closeModal);
  el.llmModal.addEventListener("click", (evt) => {
    if (evt.target === el.llmModal) closeModal();
  });

  el.llmForm.addEventListener("submit", async (evt) => {
    evt.preventDefault();
    const payload = {
      provider: el.llmProvider.value,
      api_key: el.llmApiKey.value.trim(),
      model: el.llmModel.value.trim(),
      base_url: el.llmBaseUrl.value.trim(),
      save_to_env: el.llmSaveEnv.checked,
    };

    const res = await fetch("/api/config/llm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (!res.ok) {
      showToast(data.error || "API ayarları kaydedilemedi.", true);
      return;
    }
    state.llm = data.llm;
    syncHeader();
    closeModal();
    showToast(
      data.llm.mode === "live"
        ? `Canlı mod etkinleştirildi (${data.llm.provider} / ${data.llm.model}).`
        : "Demo moduna geçildi."
    );
  });

  /* ---------- WebSocket Live Stream ---------- */

  function connectWebSocket() {
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${window.location.host}/ws`);

    ws.addEventListener("open", () => {
      el.connectionPill.textContent = "Canlı bağlı";
      el.connectionPill.className = "status-chip chip-ok";
    });

    ws.addEventListener("message", (evt) => {
      let data;
      try {
        data = JSON.parse(evt.data);
      } catch {
        return;
      }
      if (data.type === "office_state") {
        applyOfficeState(data);
      } else if (data.type === "agent_updated" && data.agent) {
        applyAgentUpdate(data.agent);
      } else if (data.type === "dispatch_pulse" && data.agent_id) {
        spawnPulse(data.agent_id, "hub", false);
      } else if (data.type === "handoff_pulse" && data.to_agent) {
        const isEscalation = data.from_agent === "test" && data.to_agent === "planlama";
        spawnPulse(data.to_agent, data.from_agent || "hub", isEscalation);
      } else if (data.type === "pipeline_updated" && data.pipeline) {
        state.pipeline = data.pipeline;
        renderPipelineUI();
      }
    });

    ws.addEventListener("close", () => {
      el.connectionPill.textContent = "Yeniden bağlanıyor...";
      el.connectionPill.className = "status-chip chip-err";
      window.setTimeout(connectWebSocket, 1800);
    });
  }

  window.addEventListener("resize", resizeCanvas);
  resizeCanvas();
  requestAnimationFrame(renderFrame);
  connectWebSocket();
})();
