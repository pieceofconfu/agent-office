/* Ajan Ofisi v2 — veri akışı, paneller, mobil yerleşim, PWA */
(function () {
  "use strict";

  const $ = (sel, root) => (root || document).querySelector(sel);
  const $$ = (sel, root) => Array.from((root || document).querySelectorAll(sel));

  const els = {
    stage: $("#stage"),
    canvas: $("#scene"),
    minimap: $("#minimap"),
    panel: $("#panel"),
    backdrop: $("#backdrop"),
    panelClose: $("#panelClose"),
    panelGrip: $(".panel-grip"),
    pAvatar: $("#pAvatar"),
    pName: $("#pName"),
    pRole: $("#pRole"),
    pStatus: $("#pStatus"),
    pChips: $("#pChips"),
    pPrompt: $("#pPrompt"),
    pTools: $("#pTools"),
    pToolsCount: $("#pToolsCount"),
    pLogs: $("#pLogs"),
    pOutput: $("#pOutput"),
    pSession: $("#pSession"),
    prompt: $("#prompt"),
    target: $("#target"),
    allAgents: $("#allAgents"),
    send: $("#send"),
    clearBtn: $("#clearBtn"),
    composeBtn: $("#composeBtn"),
    summary: $("#summary"),
    modeBadge: $("#modeBadge"),
    conn: $("#conn"),
    clock: $("#clock"),
    toast: $("#toast"),
    installBtn: $("#installBtn"),
    miniCount: $("#miniCount"),
    miniWrap: $("#minimapWrap"),
    miniToggle: $("#miniToggle"),
    mobileHint: $("#mobileHint"),
    authGate: $("#authGate"),
    gateForm: $("#gateForm"),
    gateToken: $("#gateToken"),
    gateError: $("#gateError")
  };

  const TOKEN_KEY = "ajan-ofisi-v2-token";
  const state = {
    mode: "demo",
    agents: [],
    selected: null,
    token: null,
    connected: false,
    loading: false,
    sending: false
  };
  const panelSigs = { prompt: "", tools: "", logs: "", output: "", chips: "" };
  let scene = null;
  let toastTimer = null;
  let clockTimer = null;
  let pollTimer = null;
  let deferredInstall = null;
  let hintFaded = false;
  const mobileQuery = window.matchMedia("(max-width: 900px)");

  const isMobile = () => mobileQuery.matches;
  const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));

  // ----------------------------------------------------------- toast / conn
  function toast(message, bad) {
    els.toast.textContent = message;
    els.toast.className = "show" + (bad ? " bad" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { els.toast.className = ""; }, 3000);
  }

  function setConn(ok) {
    state.connected = ok;
    els.conn.textContent = ok ? "● bağlı" : "● bağlantı yok";
    els.conn.className = "conn " + (ok ? "ok" : "bad");
  }

  function fatal(message) {
    let el = document.getElementById("jsError");
    if (!el) {
      el = document.createElement("div");
      el.id = "jsError";
      el.style.cssText = "position:fixed;left:8px;right:8px;bottom:8px;z-index:200;" +
        "background:#3b0d0d;border:1px solid #7f1d1d;color:#fecaca;padding:8px 12px;" +
        "border-radius:9px;font:12px/1.4 'Segoe UI',sans-serif;white-space:pre-wrap";
      document.body.appendChild(el);
    }
    el.textContent = "Arayüz hatası: " + message;
  }

  window.addEventListener("error", (e) => { fatal(e.message || "bilinmeyen hata"); });
  window.addEventListener("unhandledrejection", (e) => {
    const msg = e.reason && e.reason.message ? e.reason.message : String(e.reason);
    if (!/auth/i.test(msg)) fatal(msg);
  });

  // ---------------------------------------------------------------- token
  function readToken() {
    const url = new URL(location.href);
    const fromUrl = url.searchParams.get("t");
    if (fromUrl) {
      localStorage.setItem(TOKEN_KEY, fromUrl);
      url.searchParams.delete("t");
      history.replaceState({}, "", url.pathname + (url.search ? url.search : "") + url.hash);
      return fromUrl;
    }
    return localStorage.getItem(TOKEN_KEY) || null;
  }

  function authError() {
    const err = new Error("yetkisiz");
    err.auth = true;
    return err;
  }

  async function api(path, options) {
    const opts = Object.assign({ cache: "no-store" }, options || {});
    const headers = Object.assign({}, opts.headers || {});
    if (opts.body && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
    if (state.token) headers["Authorization"] = "Bearer " + state.token;
    opts.headers = headers;
    const res = await fetch(path, opts);
    if (res.status === 401) throw authError();
    return res;
  }

  function showGate(message) {
    els.authGate.classList.remove("hidden");
    els.gateError.textContent = message || "";
    setTimeout(() => els.gateToken.focus(), 60);
  }

  function hideGate() {
    els.authGate.classList.add("hidden");
    els.gateError.textContent = "";
  }

  els.gateForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const value = els.gateToken.value.trim();
    if (!value) return;
    state.token = value;
    localStorage.setItem(TOKEN_KEY, value);
    try {
      const res = await api("/api/ping");
      if (!res.ok) throw new Error("HTTP " + res.status);
      hideGate();
      els.gateToken.value = "";
      await fetchState();
      toast("Bağlantı kuruldu.");
    } catch (err) {
      state.token = null;
      localStorage.removeItem(TOKEN_KEY);
      els.gateError.textContent = err.auth ? "Anahtar geçersiz." : "Bağlanılamadı.";
    }
  });

  // ---------------------------------------------------------------- scene
  scene = window.AjanScene.create({
    canvas: els.canvas,
    minimap: els.minimap,
    stage: els.stage,
    onSelect: (id) => {
      selectAgent(id, { openSheet: true });
      fadeHint();
    }
  });

  function fadeHint() {
    if (!els.mobileHint || hintFaded) return;
    hintFaded = true;
    els.mobileHint.classList.add("fade");
  }

  // ------------------------------------------------------------ minimap toggle
  const MINI_KEY = "ajan-ofisi-v2-mini-collapsed";
  function setMiniCollapsed(collapsed) {
    els.miniWrap.classList.toggle("collapsed", collapsed);
    els.miniToggle.textContent = collapsed ? "+" : "−";
    els.miniToggle.setAttribute("aria-label", collapsed ? "Minimap'i genişlet" : "Minimap'i daralt");
    try { localStorage.setItem(MINI_KEY, collapsed ? "1" : "0"); } catch (_) { }
    setTimeout(() => scene.resize(), 0);
  }
  els.miniToggle.addEventListener("click", () => {
    setMiniCollapsed(!els.miniWrap.classList.contains("collapsed"));
  });
  try {
    if (localStorage.getItem(MINI_KEY) === "1") setMiniCollapsed(true);
  } catch (_) { }

  // ------------------------------------------------------------- selection
  function selectAgent(id, opts) {
    if (!id) return;
    state.selected = id;
    if (scene) scene.setSelected(id);
    if (els.target && !els.allAgents.checked) els.target.value = id;
    renderPanel();
    if (opts && opts.openSheet) openSheet();
    if (opts && opts.focus && scene) scene.focusAgent(id);
  }

  function openSheet() {
    if (!isMobile()) return;
    els.panel.classList.add("open");
    els.backdrop.hidden = false;
    document.body.classList.add("sheet-open");
  }

  function closeSheet() {
    els.panel.classList.remove("open");
    els.panel.style.transform = "";
    els.backdrop.hidden = true;
    document.body.classList.remove("sheet-open");
  }

  els.panelClose.addEventListener("click", closeSheet);
  els.composeBtn.addEventListener("click", () => {
    closeSheet();
    setTimeout(() => els.prompt.focus(), 280);
  });
  els.backdrop.addEventListener("click", closeSheet);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeSheet();
  });
  mobileQuery.addEventListener("change", () => {
    if (!isMobile()) closeSheet();
  });

  // sheet aşağı sürükleme
  let grip = null;
  els.panelGrip.addEventListener("pointerdown", (e) => {
    grip = { y: e.clientY };
    els.panelGrip.setPointerCapture(e.pointerId);
  });
  els.panelGrip.addEventListener("pointermove", (e) => {
    if (!grip) return;
    const dy = Math.max(0, e.clientY - grip.y);
    if (dy > 4) els.panel.style.transform = `translateY(${dy}px)`;
  });
  function gripEnd(e) {
    if (!grip) return;
    const dy = Math.max(0, e.clientY - grip.y);
    grip = null;
    els.panel.style.transform = "";
    if (dy > 90) closeSheet();
  }
  els.panelGrip.addEventListener("pointerup", gripEnd);
  els.panelGrip.addEventListener("pointercancel", gripEnd);

  // ---------------------------------------------------------------- state
  async function fetchState() {
    if (state.loading || document.hidden) return;
    state.loading = true;
    try {
      const res = await api("/api/state");
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      state.mode = data.mode || "demo";
      state.agents = Array.isArray(data.agents) ? data.agents : [];
      setConn(true);
      hideGate();
      render();
      document.body.dataset.ready = "1";
      document.body.dataset.agents = String(state.agents.length);
    } catch (err) {
      if (err.auth) {
        showGate("Erişim anahtarı gerekli.");
      } else {
        setConn(false);
      }
    } finally {
      state.loading = false;
    }
  }

  function render() {
    const agents = state.agents;
    if (!agents.length) return;
    if (!state.selected || !agents.some((a) => a.id === state.selected)) {
      state.selected = agents[0].id;
    }

    els.modeBadge.textContent = state.mode === "live" ? "CANLI" : "DEMO";
    els.modeBadge.className = "badge " + (state.mode === "live" ? "live" : "demo");

    const busy = agents.filter((a) => a.busy || a.queue > 0).length;
    const idle = agents.filter((a) => !a.busy && a.queue === 0).length;
    els.summary.textContent = `${agents.length} ajan • ${busy} çalışıyor • ${idle} müsait`;
    if (els.miniCount) els.miniCount.textContent = busy ? busy + " çalışıyor" : "";

    scene.setAgents(agents);
    scene.setSelected(state.selected);

    renderTargets(agents);
    renderPanel();
  }

  function renderTargets(agents) {
    const ids = agents.map((a) => a.id).join("|");
    if (els.target.dataset.ids !== ids) {
      els.target.innerHTML = "";
      for (const a of agents) {
        const opt = document.createElement("option");
        opt.value = a.id;
        opt.textContent = a.name;
        els.target.appendChild(opt);
      }
      els.target.dataset.ids = ids;
    }
    if (!els.allAgents.checked && state.selected) els.target.value = state.selected;
    els.target.disabled = els.allAgents.checked;
  }

  // ---------------------------------------------------------------- panel
  function selectedAgent() {
    return state.agents.find((a) => a.id === state.selected) || null;
  }

  function setSig(key, value) {
    if (panelSigs[key] === value) return false;
    panelSigs[key] = value;
    return true;
  }

  function renderPanel() {
    const a = selectedAgent();
    if (!a) return;

    els.panel.style.setProperty("--c", a.color);
    els.pAvatar.textContent = a.avatar || "🤖";
    els.pAvatar.style.borderColor = a.color;
    els.pName.textContent = a.name;
    els.pRole.textContent = a.role;

    const status = els.pStatus;
    status.textContent = a.status_label + (a.queue > 0 ? ` • sırada ${a.queue}` : "");
    status.style.color = a.status_color;

    const chipSig = [a.id, a.status, a.queue, a.tool_calls.length, a.cost, a.allowed_tools.length].join("|");
    if (setSig("chips", chipSig)) {
      const chips = [];
      chips.push(["Durum", a.status_label, a.status_color]);
      if (a.queue > 0) chips.push(["Sıra", "+" + a.queue, "#fbbf24"]);
      chips.push(["Araç", String(a.tool_calls.length)]);
      if (a.allowed_tools.length) chips.push(["İzinli araç", String(a.allowed_tools.length)]);
      if (a.cost != null) chips.push(["Maliyet", "$" + Number(a.cost).toFixed(4)]);
      els.pChips.replaceChildren();
      for (const [cap, val, color] of chips) {
        const chip = document.createElement("span");
        chip.className = "chip";
        chip.innerHTML = `${escapeHtml(cap)} <b${color ? ` style="color:${escapeHtml(color)}"` : ""}>${escapeHtml(val)}</b>`;
        els.pChips.appendChild(chip);
      }
    }

    if (setSig("prompt", a.id + "|" + (a.last_prompt || ""))) {
      els.pPrompt.textContent = a.last_prompt || "—";
    }

    if (setSig("tools", a.id + "|" + a.tool_calls.length + "|" + ((a.tool_calls[a.tool_calls.length - 1] || {}).ts || ""))) {
      const box = els.pTools;
      const frag = document.createDocumentFragment();
      if (!a.tool_calls.length) {
        const empty = document.createElement("div");
        empty.className = "muted";
        empty.textContent = "Henüz araç çağrısı yok.";
        frag.appendChild(empty);
      } else {
        for (const call of a.tool_calls) {
          const row = document.createElement("div");
          row.className = "tool-item";
          row.innerHTML = `<span class="muted">${escapeHtml(call.ts)}</span> <b>${escapeHtml(call.name)}</b> — ${escapeHtml(call.detail || "")}`;
          frag.appendChild(row);
        }
      }
      box.replaceChildren(frag);
      els.pToolsCount.textContent = a.tool_calls.length ? `(${a.tool_calls.length})` : "";
    }

    if (setSig("logs", a.id + "|" + a.logs.length + "|" + ((a.logs[a.logs.length - 1] || {}).ts || ""))) {
      const box = els.pLogs;
      const pinned = box.scrollTop + box.clientHeight >= box.scrollHeight - 32;
      const frag = document.createDocumentFragment();
      for (const line of a.logs) {
        const row = document.createElement("div");
        row.className = "log-line lv-" + (line.level || "info");
        row.textContent = `${line.ts}  ${line.text}`;
        frag.appendChild(row);
      }
      box.replaceChildren(frag);
      if (pinned) box.scrollTop = box.scrollHeight;
    }

    if (setSig("output", a.id + "|" + (a.output || ""))) {
      els.pOutput.textContent = a.output || "Henüz çıktı yok.";
    }

    const meta = [];
    if (a.session_id) meta.push("oturum: " + String(a.session_id).slice(0, 10) + "…");
    if (a.cost != null) meta.push("$" + Number(a.cost).toFixed(4));
    els.pSession.textContent = meta.join(" • ");
  }

  // ---------------------------------------------------------------- compose
  function autoGrow() {
    els.prompt.style.height = "auto";
    const max = isMobile() ? 132 : 132;
    els.prompt.style.height = Math.min(els.prompt.scrollHeight, max) + "px";
  }
  els.prompt.addEventListener("input", autoGrow);

  async function sendPrompt() {
    if (state.sending) return;
    const prompt = els.prompt.value.trim();
    if (!prompt) {
      toast("Önce bir görev yaz.", true);
      els.prompt.focus();
      return;
    }
    const all = els.allAgents.checked;
    const agentId = all ? "all" : (els.target.value || state.selected);
    state.sending = true;
    els.send.disabled = true;
    try {
      const res = await api("/api/prompt", {
        method: "POST",
        body: JSON.stringify({ agent_id: agentId, prompt })
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.error || ("HTTP " + res.status));
      els.prompt.value = "";
      autoGrow();
      toast(all ? "Görev tüm ajanlara gönderildi." : "Görev gönderildi.");
      setTimeout(fetchState, 120);
    } catch (err) {
      if (err.auth) showGate("Erişim anahtarı gerekli.");
      else toast("Gönderilemedi: " + err.message, true);
    } finally {
      state.sending = false;
      els.send.disabled = false;
    }
  }

  async function clearPanel() {
    if (!state.selected) return;
    try {
      const res = await api("/api/clear", {
        method: "POST",
        body: JSON.stringify({ agent_id: state.selected })
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.error || ("HTTP " + res.status));
      }
      panelSigs.prompt = panelSigs.tools = panelSigs.logs = panelSigs.output = panelSigs.chips = "";
      toast("Panel temizlendi.");
      fetchState();
    } catch (err) {
      if (err.auth) showGate("Erişim anahtarı gerekli.");
      else toast("Temizlenemedi: " + err.message, true);
    }
  }

  // ---------------------------------------------------------------- wiring
  els.send.addEventListener("click", sendPrompt);
  els.clearBtn.addEventListener("click", clearPanel);
  els.target.addEventListener("change", (e) => selectAgent(e.target.value));
  els.allAgents.addEventListener("change", (e) => {
    els.target.disabled = e.target.checked;
    toast(e.target.checked ? "Görev tüm ajanlara gidecek." : "Tek ajana gönderim.");
  });
  els.prompt.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      sendPrompt();
    }
  });

  function tickClock() {
    els.clock.textContent = new Date().toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
  }

  // ---------------------------------------------------------------- PWA
  function setupInstall() {
    const standalone = window.matchMedia("(display-mode: standalone)").matches ||
      window.navigator.standalone === true;
    if (standalone) {
      els.installBtn.classList.add("hidden");
      return;
    }
    const isIos = /iphone|ipad|ipod/i.test(navigator.userAgent);
    window.addEventListener("beforeinstallprompt", (e) => {
      e.preventDefault();
      deferredInstall = e;
      els.installBtn.classList.remove("hidden");
    });
    if (isIos) {
      els.installBtn.classList.remove("hidden");
      els.installBtn.textContent = "Kurulum";
    }
    els.installBtn.addEventListener("click", async () => {
      if (deferredInstall) {
        deferredInstall.prompt();
        try {
          const choice = await deferredInstall.userChoice;
          if (choice && choice.outcome === "accepted") toast("Uygulama kuruluyor…");
        } catch (_) { }
        deferredInstall = null;
        els.installBtn.classList.add("hidden");
        return;
      }
      if (isIos) {
        toast("Safari: Paylaş → Ana Ekrana Ekle ile kurabilirsin.");
      } else {
        toast("Kurulum için tarayıcı menüsünden 'Uygulamayı yükle' seç.");
      }
    });
    window.addEventListener("appinstalled", () => {
      els.installBtn.classList.add("hidden");
      toast("Ajan Ofisi kuruldu.");
    });
  }

  function setupServiceWorker() {
    if (!("serviceWorker" in navigator) || !window.isSecureContext) return;
    navigator.serviceWorker.register("/sw.js").catch(() => { });
  }

  // ---------------------------------------------------------------- lifecycle
  function startPolling() {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(() => {
      if (!document.hidden) fetchState();
    }, 700);
  }

  document.addEventListener("visibilitychange", () => {
    if (scene) scene.setPaused(document.hidden);
    if (!document.hidden) {
      fetchState();
      startPolling();
    }
  });

  state.token = readToken();
  setupInstall();
  setupServiceWorker();
  tickClock();
  clockTimer = setInterval(tickClock, 15000);
  autoGrow();
  fetchState();
  startPolling();
  setTimeout(fadeHint, 9000);

  // test/debug için
  window.__ajanOfisi = { state, scene };
})();
