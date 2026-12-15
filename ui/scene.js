/* Ajan Ofisi v2 — canvas ofis sahnesi.
   Dünya koordinatları + kamera (pan/zoom) + ajan yürüme simülasyonu + minimap.
   Backend durumu değişmez; dolaşma tamamen istemci tarafında simüle edilir. */
(function () {
  "use strict";

  const WORLD_W = 1440;
  const COLS = 3;
  const DESK_W = 224;
  const DESK_GAP = 166;
  const DESK_Y0 = 286;
  const ROW_GAP = 258;
  const DESK_FRONT = 112;
  const WALK_SPEED = 92;

  const STATUS = {
    idle: { color: "#64748b", label: "Boşta" },
    queued: { color: "#f59e0b", label: "Bekliyor" },
    thinking: { color: "#38bdf8", label: "Düşünüyor" },
    tool: { color: "#a78bfa", label: "Araç çalıştırıyor" },
    done: { color: "#22c55e", label: "Tamamladı" },
    error: { color: "#ef4444", label: "Hata" }
  };

  const LOOKS = {
    research: { skin: "#e8b189", hair: "#241a14", hairStyle: "short", shirt: "#1d3f8f", tie: "#dc2626", glasses: true, headphones: false },
    planning: { skin: "#d69a6a", hair: "#3b2a1e", hairStyle: "side", shirt: "#0f766e", tie: "#f59e0b", glasses: false, headphones: true },
    editor: { skin: "#f0c3a0", hair: "#171b25", hairStyle: "bun", shirt: "#7f1d1d", tie: "#cbd5e1", glasses: true, headphones: false }
  };

  const DEST_DEFS = [
    { key: "koltuk", x: 250, label: "dinlenme" },
    { key: "kahve", x: 1320, label: "kahve" },
    { key: "kitaplik", x: 710, label: "kitaplık" },
    { key: "su", x: 885, label: "su" },
    { key: "pano", x: 1080, label: "fikir panosu" },
    { key: "pencere", x: 470, label: "pencere" }
  ];

  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const rand = (a, b) => a + Math.random() * (b - a);
  const pick = (arr) => arr[(Math.random() * arr.length) | 0];

  function rr(ctx, x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function hashStr(s) {
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return Math.abs(h);
  }

  function statusMeta(agent) {
    return STATUS[agent.data.status] || { color: agent.data.status_color || "#64748b", label: agent.data.status_label || "—" };
  }

  function lookFor(data) {
    if (LOOKS[data.id]) return LOOKS[data.id];
    const h = hashStr(data.id || "ajan");
    const skins = ["#e8b189", "#d69a6a", "#f0c3a0", "#b97c50", "#8d5a3b"];
    const hairs = ["#241a14", "#3b2a1e", "#171b25", "#5a3a22", "#2d2a38"];
    const shirts = ["#1d3f8f", "#0f766e", "#7f1d1d", "#4c1d95", "#155e75", "#365314"];
    return {
      skin: skins[h % skins.length],
      hair: hairs[(h >> 3) % hairs.length],
      hairStyle: ["short", "side", "bun", "curly"][(h >> 6) % 4],
      shirt: shirts[(h >> 9) % shirts.length],
      tie: data.color || "#38bdf8",
      glasses: (h >> 12) % 3 === 0,
      headphones: (h >> 15) % 4 === 0
    };
  }

  function busyNow(data) {
    return !!(data.busy || data.queue > 0 || ["queued", "thinking", "tool"].includes(data.status));
  }

  function buildLayout(count) {
    const cols = Math.max(1, Math.min(COLS, count));
    const rows = Math.max(1, Math.ceil(count / COLS));
    const xs = [];
    if (cols === 1) xs.push(WORLD_W / 2);
    else {
      const stride = DESK_W + DESK_GAP;
      const span = (cols - 1) * stride;
      const start = (WORLD_W - span) / 2;
      for (let i = 0; i < cols; i++) xs.push(start + i * stride);
    }
    const lastDeskY = DESK_Y0 + (rows - 1) * ROW_GAP;
    const lastStand = lastDeskY + 175;
    const corridorY = lastStand + 80;
    const worldH = Math.max(940, corridorY + 300);
    const destY = worldH - 96;
    return { cols, rows, xs, worldH, corridorY, destY, lastDeskY, lastStand };
  }

  function deskFor(index, layout) {
    const col = index % COLS;
    const row = Math.floor(index / COLS);
    const cx = layout.xs[Math.min(col, layout.xs.length - 1)];
    const y = DESK_Y0 + row * ROW_GAP;
    const edgeX = col < layout.xs.length - 1 ? (cx + layout.xs[Math.min(col + 1, layout.xs.length - 1)]) / 2
      : cx - (DESK_W / 2 + DESK_GAP / 2);
    return {
      cx, y,
      bottomY: y + DESK_FRONT,
      seat: { x: cx, y: y + 18 },
      stand: { x: cx, y: y + 175 },
      edgeX,
      row, col
    };
  }

  function createScene(opts) {
    const canvas = opts.canvas;
    const mini = opts.minimap;
    const stage = opts.stage;
    const onSelect = opts.onSelect || function () {};

    const ctx = canvas.getContext("2d");
    const mctx = mini.getContext("2d");
    let dpr = 1, vw = 800, vh = 600;
    let miniW = 230, miniH = 140;

    let layout = buildLayout(3);
    let staticCanvas = null;
    let staticScale = 2;

    const cam = { cx: WORLD_W / 2, cy: layout.worldH / 2, zoom: 0.7, init: false };
    let camTarget = null;

    const agents = new Map();
    const order = [];
    let selectedId = null;
    let hoverId = null;
    let paused = false;
    let lastTs = 0;
    let elapsed = 0;

    const pointers = new Map();
    let drag = null;
    let pinch = null;

    // ---------------------------------------------------------------- layout
    function rebuildStatic() {
      const h = layout.worldH;
      staticScale = 2;
      staticCanvas = document.createElement("canvas");
      staticCanvas.width = Math.round(WORLD_W * staticScale);
      staticCanvas.height = Math.round(h * staticScale);
      const s = staticCanvas.getContext("2d");
      s.scale(staticScale, staticScale);
      drawStatic(s, h);
    }

    function applyLayout(agentList) {
      layout = buildLayout(Math.max(1, agentList.length));
      rebuildStatic();
      agentList.forEach((data, i) => {
        const a = agents.get(data.id);
        if (a) {
          a.desk = deskFor(i, layout);
          if (a.state === "seated") {
            a.x = a.desk.seat.x;
            a.y = a.desk.seat.y;
          }
        }
      });
      clampCam();
      minimapResize();
    }

    // ---------------------------------------------------------------- agents
    function makeAgent(data) {
      const index = order.length;
      const desk = deskFor(index, layout);
      const look = lookFor(data);
      const a = {
        id: data.id,
        data,
        look,
        desk,
        x: desk.seat.x,
        y: desk.seat.y,
        state: "seated",
        mode: "idle",
        path: [],
        pathIndex: 0,
        pauseTimer: 0,
        wanderDelay: rand(3.5, 8.5),
        lastDest: null,
        stops: 0,
        phase: Math.random() * 6,
        speed: WALK_SPEED * (0.9 + (hashStr(data.id) % 20) / 100),
        dir: 1,
        statusPrev: data.status,
        eligibleAt: 0,
        pose: "sit"
      };
      return a;
    }

    function setAgents(list) {
      const incoming = Array.isArray(list) ? list : [];
      let structureChanged = incoming.length !== order.length;
      if (!structureChanged) {
        for (let i = 0; i < incoming.length; i++) {
          if (incoming[i].id !== order[i]) { structureChanged = true; break; }
        }
      }
      for (const data of incoming) {
        let a = agents.get(data.id);
        if (!a) {
          a = makeAgent(data);
          agents.set(data.id, a);
          order.push(data.id);
        } else {
          const prev = a.data.status;
          a.data = data;
          a.look = lookFor(data);
          if (prev !== data.status) {
            a.statusPrev = prev;
            if (busyNow(data)) {
              returnToDesk(a, true);
            } else if (data.status === "done" || data.status === "error") {
              a.eligibleAt = elapsed + 6.5;
              a.wanderDelay = rand(4, 8);
            } else {
              a.eligibleAt = elapsed + 1.5;
              a.wanderDelay = rand(3, 8);
            }
          }
        }
      }
      // listelenmeyenleri temizle
      if (agents.size !== incoming.length) {
        const keep = new Set(incoming.map((d) => d.id));
        for (const id of [...agents.keys()]) {
          if (!keep.has(id)) {
            agents.delete(id);
            const idx = order.indexOf(id);
            if (idx >= 0) order.splice(idx, 1);
          }
        }
        structureChanged = true;
      }
      if (structureChanged) applyLayout(incoming);
      // sırayı koru
      order.sort((a, b) => incoming.findIndex((d) => d.id === a) - incoming.findIndex((d) => d.id === b));
      incoming.forEach((data, i) => {
        const a = agents.get(data.id);
        if (a) a.desk = deskFor(i, layout);
      });
    }

    function setSelected(id) { selectedId = id; }

    function returnToDesk(a, immediate) {
      if (a.state === "seated") { a.mode = "idle"; return; }
      if (a.state === "walking" && a.mode === "return") return;
      const d = a.desk;
      const pts = [];
      if (a.y > layout.corridorY + 12) pts.push({ x: a.x, y: layout.corridorY });
      pts.push({ x: d.edgeX, y: layout.corridorY });
      pts.push({ x: d.edgeX, y: d.stand.y });
      pts.push({ x: d.stand.x, y: d.stand.y });
      pts.push({ x: d.seat.x, y: d.seat.y });
      a.path = pts;
      a.pathIndex = 0;
      a.state = "walking";
      a.mode = "return";
      a.pauseTimer = 0;
      if (immediate) a.speed = WALK_SPEED * 1.35;
    }

    function chooseDest(a) {
      const used = new Set();
      for (const other of agents.values()) {
        if (other !== a && other.state === "pausing" && other.currentDest) used.add(other.currentDest);
      }
      let options = DEST_DEFS.filter((d) => d.key !== a.lastDest && !used.has(d.key));
      if (!options.length) options = DEST_DEFS.filter((d) => d.key !== a.lastDest);
      if (!options.length) options = DEST_DEFS.slice();
      return pick(options);
    }

    function startWander(a) {
      const dest = chooseDest(a);
      const d = a.desk;
      const dy = layout.destY;
      a.currentDest = dest.key;
      a.lastDest = dest.key;
      a.stops = 0;
      a.path = [
        { x: d.stand.x, y: d.stand.y },
        { x: d.edgeX, y: d.stand.y },
        { x: d.edgeX, y: layout.corridorY },
        { x: dest.x, y: layout.corridorY },
        { x: dest.x, y: dy }
      ];
      a.pathIndex = 0;
      a.state = "walking";
      a.mode = "wander";
      a.pauseTimer = 0;
    }

    function startReturn(a) {
      returnToDesk(a, false);
    }

    // ---------------------------------------------------------------- update
    function updateAgent(a, dt) {
      const data = a.data;
      const busy = busyNow(data);

      if (busy) {
        if (a.state !== "seated") returnToDesk(a, true);
        a.wanderDelay = Math.max(a.wanderDelay, 2.5);
      } else {
        if (a.state === "seated") {
          if (elapsed < a.eligibleAt) {
            // tamamlanma kutlaması
          } else {
            a.wanderDelay -= dt;
            if (a.wanderDelay <= 0) {
              if (Math.random() < 0.72) startWander(a);
              else a.wanderDelay = rand(4, 9);
            }
          }
        }
      }

      a.phase += dt * (a.state === "walking" ? 8.5 : 2.1);

      if (a.state === "walking") {
        let move = a.speed * dt;
        while (move > 0 && a.pathIndex < a.path.length) {
          const p = a.path[a.pathIndex];
          const dx = p.x - a.x;
          const dy = p.y - a.y;
          const dist = Math.hypot(dx, dy);
          if (Math.abs(dx) > 1) a.dir = dx > 0 ? 1 : -1;
          if (dist <= move) {
            a.x = p.x;
            a.y = p.y;
            move -= dist;
            a.pathIndex++;
          } else {
            a.x += (dx / dist) * move;
            a.y += (dy / dist) * move;
            move = 0;
          }
        }
        if (a.pathIndex >= a.path.length) {
          if (a.mode === "return") {
            a.state = "seated";
            a.mode = "idle";
            a.x = a.desk.seat.x;
            a.y = a.desk.seat.y;
            a.pauseTimer = 0;
            a.wanderDelay = rand(3.5, 8.5);
            a.speed = WALK_SPEED * (0.9 + (hashStr(a.id) % 20) / 100);
            a.eligibleAt = Math.max(a.eligibleAt, elapsed + 1);
          } else {
            a.state = "pausing";
            a.pauseTimer = rand(2.6, 6.2);
            a.dir = Math.random() < 0.5 ? 1 : -1;
          }
        }
      } else if (a.state === "pausing") {
        a.pauseTimer -= dt;
        if (a.pauseTimer <= 0) {
          a.stops++;
          if (a.stops >= 2 || Math.random() < 0.42) {
            startReturn(a);
          } else {
            startWander(a);
          }
        }
      }
    }

    function update(dt) {
      elapsed += dt;
      for (const a of agents.values()) updateAgent(a, dt);
      if (camTarget) {
        const k = 1 - Math.exp(-dt * 7);
        cam.cx = lerp(cam.cx, camTarget.cx, k);
        cam.cy = lerp(cam.cy, camTarget.cy, k);
        cam.zoom = lerp(cam.zoom, camTarget.zoom, k);
        clampCam();
        if (Math.abs(cam.cx - camTarget.cx) < 0.6 && Math.abs(cam.cy - camTarget.cy) < 0.6 &&
            Math.abs(cam.zoom - camTarget.zoom) < 0.002) {
          cam.cx = camTarget.cx; cam.cy = camTarget.cy; cam.zoom = camTarget.zoom;
          camTarget = null;
        }
      }
    }

    // ---------------------------------------------------------------- camera
    function fitZoom() {
      return Math.min(vw / (WORLD_W + 70), vh / (layout.worldH + 70));
    }

    function clampCam() {
      const halfW = vw / (2 * cam.zoom);
      const halfH = vh / (2 * cam.zoom);
      const minX = Math.min(halfW - 70, WORLD_W / 2);
      const maxX = Math.max(WORLD_W - halfW + 70, WORLD_W / 2);
      const minY = Math.min(halfH - 70, layout.worldH / 2);
      const maxY = Math.max(layout.worldH - halfH + 70, layout.worldH / 2);
      cam.cx = clamp(cam.cx, minX, maxX);
      cam.cy = clamp(cam.cy, minY, maxY);
    }

    function fit(animate) {
      const z = clamp(fitZoom(), 0.24, 1.35);
      const target = { cx: WORLD_W / 2, cy: layout.worldH / 2, zoom: z };
      if (animate) camTarget = target;
      else { cam.cx = target.cx; cam.cy = target.cy; cam.zoom = target.zoom; camTarget = null; }
      clampCam();
    }

    function initialCamera() {
      if (vw < 900) {
        // Telefon/tablet: hem genişliği hem yüksekliği olabildiğince doldur.
        const fillH = vh / (layout.worldH + 40);
        const fitW = vw / WORLD_W;
        cam.zoom = clamp(Math.max(fillH, fitW), 0.3, 0.95);
        cam.cx = vw < 640 ? deskFor(0, layout).cx : WORLD_W / 2;
        cam.cy = DESK_Y0 + (vw < 640 ? 110 : 120);
      } else {
        // Masaüstü: dikeyde boşluk bırakmadan sığdır; minimap sağ üstte
        // durduğu için sahneyi hafifçe sola kaydır.
        const fillH = vh / (layout.worldH + 40);
        cam.zoom = clamp(Math.max(fitZoom(), fillH), 0.24, 1.2);
        cam.cx = WORLD_W / 2 + 160;
        cam.cy = layout.worldH / 2;
      }
      cam.init = true;
      clampCam();
    }

    function zoomAt(sx, sy, newZoom) {
      const z = clamp(newZoom, 0.24, 2.3);
      const wx = (sx - vw / 2) / cam.zoom + cam.cx;
      const wy = (sy - vh / 2) / cam.zoom + cam.cy;
      cam.zoom = z;
      cam.cx = wx - (sx - vw / 2) / z;
      cam.cy = wy - (sy - vh / 2) / z;
      camTarget = null;
      clampCam();
    }

    function zoomBy(f) { zoomAt(vw / 2, vh / 2, cam.zoom * f); }

    function focusAgent(id, animate) {
      const a = agents.get(id);
      if (!a) return;
      const z = clamp(Math.max(cam.zoom, vw < 640 ? 0.8 : 1.0), 0.24, 1.6);
      camTarget = { cx: a.x, cy: a.y - 30, zoom: z };
      if (animate === false) { cam.cx = camTarget.cx; cam.cy = camTarget.cy; cam.zoom = camTarget.zoom; camTarget = null; clampCam(); }
    }

    function focusWorld(wx, wy, minZoom) {
      const z = clamp(Math.max(cam.zoom, minZoom || 0.85), 0.24, 1.8);
      camTarget = { cx: wx, cy: wy, zoom: z };
    }

    function worldToScreen(wx, wy) {
      return { x: (wx - cam.cx) * cam.zoom + vw / 2, y: (wy - cam.cy) * cam.zoom + vh / 2 };
    }

    function screenToWorld(sx, sy) {
      return { x: (sx - vw / 2) / cam.zoom + cam.cx, y: (sy - vh / 2) / cam.zoom + cam.cy };
    }

    // ---------------------------------------------------------------- static
    function drawStatic(s, H) {
      // zemin
      const floorTop = 148;
      const g = s.createLinearGradient(0, floorTop, 0, H);
      g.addColorStop(0, "#0c1728");
      g.addColorStop(0.62, "#0a1423");
      g.addColorStop(1, "#080f1b");
      s.fillStyle = g;
      s.fillRect(0, 0, WORLD_W, H);

      // parke çizgileri
      s.strokeStyle = "rgba(56,189,248,.035)";
      s.lineWidth = 1;
      for (let y = floorTop + 26; y < H; y += 46) {
        s.beginPath(); s.moveTo(0, y); s.lineTo(WORLD_W, y); s.stroke();
      }
      for (let i = 0; i < 34; i++) {
        const x = (i * 173 + 41) % WORLD_W;
        s.beginPath(); s.moveTo(x, floorTop); s.lineTo(x - 30, H); s.stroke();
      }

      // ışık havuzları
      const pools = [[WORLD_W / 2, 330, 520, "rgba(56,189,248,.06)"], [300, H - 240, 380, "rgba(167,139,250,.05)"]];
      for (const [x, y, r, color] of pools) {
        const rg = s.createRadialGradient(x, y, 0, x, y, r);
        rg.addColorStop(0, color); rg.addColorStop(1, "rgba(0,0,0,0)");
        s.fillStyle = rg; s.fillRect(0, floorTop, WORLD_W, H - floorTop);
      }

      // çalışma halısı
      rr(s, 170, 236, 1100, 320, 26);
      s.fillStyle = "rgba(20,35,60,.35)";
      s.fill();
      s.strokeStyle = "rgba(56,189,248,.09)";
      s.lineWidth = 2; s.stroke();

      // dinlenme halısı
      rr(s, 96, H - 372, 470, 260, 30);
      s.fillStyle = "rgba(30,41,59,.42)"; s.fill();
      s.strokeStyle = "rgba(167,139,250,.12)"; s.lineWidth = 2; s.stroke();

      // arka duvar
      const wall = s.createLinearGradient(0, 0, 0, floorTop);
      wall.addColorStop(0, "#0d1a2e");
      wall.addColorStop(1, "#0a1526");
      s.fillStyle = wall;
      s.fillRect(0, 0, WORLD_W, floorTop);
      s.strokeStyle = "#1c2c47"; s.lineWidth = 3;
      s.beginPath(); s.moveTo(0, floorTop + 1); s.lineTo(WORLD_W, floorTop + 1); s.stroke();
      s.strokeStyle = "rgba(148,163,184,.08)"; s.lineWidth = 1;
      for (let x = 36; x < WORLD_W; x += 72) {
        s.beginPath(); s.moveTo(x, 0); s.lineTo(x, floorTop); s.stroke();
      }

      // pencereler
      drawWindow(s, 150, 30, 330, 96, H);
      drawWindow(s, 540, 30, 330, 96, H);

      // duvar panosu
      drawWallBoard(s, 950, 24, 240, 104);
      // saat
      drawClock(s, 1270, 74, 30);
      // duvar rafı
      drawShelf(s, 1330, 34, 78, 96);

      // yan ve alt duvarlar
      s.fillStyle = "#0a1424";
      s.fillRect(0, 0, 14, H);
      s.fillRect(WORLD_W - 14, 0, 14, H);
      s.fillStyle = "#0b1526";
      s.fillRect(0, H - 24, WORLD_W, 24);
      s.strokeStyle = "#1a2a45"; s.lineWidth = 2;
      s.beginPath(); s.moveTo(0, H - 24); s.lineTo(WORLD_W, H - 24); s.stroke();

      // bölge yazıları
      s.save();
      s.fillStyle = "rgba(148,163,184,.20)";
      s.font = "700 15px 'Segoe UI', sans-serif";
      s.textAlign = "center";
      s.fillText("ÇALIŞMA ALANI", WORLD_W / 2, 214);
      s.fillText("DİNLENME", 330, H - 244);
      s.fillText("MUTFAK", 1290, H - 244);
      s.restore();

      // mobilyalar
      drawSofa(s, 140, H - 150);
      drawCoffeeTable(s, 400, H - 118);
      drawBookshelf(s, 630, H - 168);
      drawCooler(s, 862, H - 132);
      drawIdeaBoard(s, 1000, H - 162);
      drawCoffeeMachine(s, 1272, H - 132);
      drawPlant(s, 62, H - 120, 1.15);
      drawPlant(s, 1382, H - 160, 1.35);
      drawLamp(s, 548, H - 140);
      drawPlant(s, 118, 214, 0.85);
    }

    function drawWindow(s, x, y, w, h, H) {
      rr(s, x - 8, y - 8, w + 16, h + 16, 10);
      s.fillStyle = "#16263f"; s.fill();
      const sky = s.createLinearGradient(0, y, 0, y + h);
      sky.addColorStop(0, "#0b2038");
      sky.addColorStop(1, "#123a54");
      rr(s, x, y, w, h, 6);
      s.fillStyle = sky; s.fill();
      s.save();
      rr(s, x, y, w, h, 6); s.clip();
      // ay
      s.fillStyle = "rgba(226,232,240,.85)";
      s.beginPath(); s.arc(x + w - 62, y + 30, 13, 0, Math.PI * 2); s.fill();
      s.fillStyle = "rgba(7,13,24,.75)";
      s.beginPath(); s.arc(x + w - 55, y + 26, 12, 0, Math.PI * 2); s.fill();
      // şehir
      let bx = x + 6;
      let i = 0;
      while (bx < x + w - 10) {
        const bw = 14 + ((i * 13) % 22);
        const bh = 16 + ((i * 29) % 38);
        s.fillStyle = i % 3 === 0 ? "#0d2438" : "#0f2b42";
        s.fillRect(bx, y + h - bh - 14, bw, bh);
        s.fillStyle = "rgba(250,204,21,.5)";
        for (let wy = y + h - bh - 10; wy < y + h - 18; wy += 10) {
          for (let wx = bx + 3; wx < bx + bw - 3; wx += 7) {
            if ((wx + wy + i) % 3 === 0) s.fillRect(wx, wy, 2, 2);
          }
        }
        bx += bw + 5; i++;
      }
      s.fillStyle = "rgba(56,189,248,.06)";
      s.fillRect(x, y, w, h);
      s.restore();
      s.strokeStyle = "#22334f"; s.lineWidth = 2;
      s.fillStyle = "#16263f";
      s.fillRect(x + w / 2 - 3, y, 6, h);
      rr(s, x, y, w, h, 6); s.stroke();
      // pencere pervazı
      s.fillStyle = "#1d2f4a";
      s.fillRect(x - 12, y + h + 6, w + 24, 7);
    }

    function drawWallBoard(s, x, y, w, h) {
      rr(s, x, y, w, h, 8);
      s.fillStyle = "#1a2942"; s.fill();
      rr(s, x + 6, y + 6, w - 12, h - 12, 5);
      s.fillStyle = "#dbe7f3"; s.fill();
      s.strokeStyle = "#38bdf8"; s.lineWidth = 2;
      s.beginPath(); s.moveTo(x + 26, y + 44); s.lineTo(x + 84, y + 44);
      s.moveTo(x + 26, y + 62); s.lineTo(x + 130, y + 62);
      s.moveTo(x + 26, y + 80); s.lineTo(x + 104, y + 80); s.stroke();
      s.fillStyle = "#22c55e";
      s.fillRect(x + 150, y + 30, 60, 30);
      s.fillStyle = "#0b1322";
      s.font = "700 13px 'Segoe UI', sans-serif";
      s.fillText("PLAN", x + 164, y + 50);
      s.strokeStyle = "#f59e0b"; s.lineWidth = 3;
      s.beginPath(); s.moveTo(x + 148, y + 78); s.lineTo(x + 214, y + 70); s.stroke();
    }

    function drawClock(s, x, y, r) {
      s.fillStyle = "#16263f";
      s.beginPath(); s.arc(x, y, r, 0, Math.PI * 2); s.fill();
      s.strokeStyle = "#2b4063"; s.lineWidth = 3; s.stroke();
      s.fillStyle = "#cbd5e1";
      s.beginPath(); s.arc(x, y, r - 7, 0, Math.PI * 2); s.fill();
      s.strokeStyle = "#0f172a"; s.lineWidth = 3;
      s.beginPath(); s.moveTo(x, y); s.lineTo(x + 9, y - 6); s.stroke();
      s.lineWidth = 2;
      s.beginPath(); s.moveTo(x, y); s.lineTo(x - 3, y - 13); s.stroke();
      s.fillStyle = "#0f172a";
      s.beginPath(); s.arc(x, y, 2.5, 0, Math.PI * 2); s.fill();
    }

    function drawShelf(s, x, y, w, h) {
      s.fillStyle = "#1a2a44";
      rr(s, x, y, w, h, 6); s.fill();
      const colors = ["#38bdf8", "#f59e0b", "#22c55e", "#a78bfa", "#ef4444", "#e2e8f0"];
      for (let row = 0; row < 3; row++) {
        s.fillStyle = "#0c1728";
        s.fillRect(x + 7, y + 12 + row * 28, w - 14, 4);
        let bx = x + 10;
        while (bx < x + w - 14) {
          const bw = 5 + ((bx * 7 + row) % 8);
          s.fillStyle = colors[(bx + row) % colors.length];
          s.globalAlpha = 0.8;
          s.fillRect(bx, y + 16 + row * 28 - 18, bw, 18);
          s.globalAlpha = 1;
          bx += bw + 3;
        }
      }
    }

    function drawSofa(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.28)";
      s.beginPath(); s.ellipse(x + 130, y + 78, 150, 26, 0, 0, Math.PI * 2); s.fill();
      // arkalık
      rr(s, x, y, 270, 46, 16);
      s.fillStyle = "#1c3a55"; s.fill();
      // oturak
      rr(s, x + 10, y + 26, 250, 50, 14);
      s.fillStyle = "#24496b"; s.fill();
      // yastıklar
      for (let i = 0; i < 3; i++) {
        rr(s, x + 20 + i * 80, y + 30, 68, 38, 10);
        s.fillStyle = i % 2 ? "#2b5577" : "#265071"; s.fill();
        s.strokeStyle = "rgba(148,163,184,.15)"; s.stroke();
      }
      // kollar
      rr(s, x - 6, y + 18, 26, 54, 12); s.fillStyle = "#1a3550"; s.fill();
      rr(s, x + 250, y + 18, 26, 54, 12); s.fill();
      // ayaklar
      s.fillStyle = "#0c1728";
      s.fillRect(x + 22, y + 74, 10, 12); s.fillRect(x + 238, y + 74, 10, 12);
    }

    function drawCoffeeTable(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.25)";
      s.beginPath(); s.ellipse(x + 90, y + 58, 100, 18, 0, 0, Math.PI * 2); s.fill();
      rr(s, x, y, 180, 44, 12);
      s.fillStyle = "#2a3d5c"; s.fill();
      rr(s, x + 8, y + 6, 164, 26, 8);
      s.fillStyle = "#34496b"; s.fill();
      // dergi ve kupa
      rr(s, x + 50, y + 10, 38, 26, 3);
      s.fillStyle = "#dbe7f3"; s.fill();
      s.fillStyle = "#38bdf8"; s.fillRect(x + 54, y + 13, 30, 4);
      s.fillStyle = "#0f172a"; s.fillRect(x + 54, y + 20, 22, 3);
      s.fillStyle = "#e2e8f0";
      s.beginPath(); s.arc(x + 128, y + 20, 8, 0, Math.PI * 2); s.fill();
      s.fillStyle = "#6b4a32";
      s.beginPath(); s.arc(x + 128, y + 20, 5, 0, Math.PI * 2); s.fill();
    }

    function drawBookshelf(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.3)";
      s.beginPath(); s.ellipse(x + 80, y + 168, 90, 16, 0, 0, Math.PI * 2); s.fill();
      rr(s, x, y, 160, 164, 8);
      s.fillStyle = "#172941"; s.fill();
      s.strokeStyle = "#263c5c"; s.lineWidth = 2; s.stroke();
      const colors = ["#38bdf8", "#f59e0b", "#22c55e", "#a78bfa", "#ef4444", "#e2e8f0", "#14b8a6"];
      for (let row = 0; row < 4; row++) {
        s.fillStyle = "#0b1728";
        s.fillRect(x + 8, y + 40 + row * 34, 144, 3);
        let bx = x + 13;
        while (bx < x + 140) {
          const bw = 6 + ((bx * 5 + row * 11) % 9);
          const bh = 20 + ((bx + row * 7) % 12);
          s.fillStyle = colors[(bx + row) % colors.length];
          s.globalAlpha = 0.78;
          s.fillRect(bx, y + 40 + row * 34 - bh, bw, bh);
          s.globalAlpha = 1;
          bx += bw + 4;
        }
      }
    }

    function drawCooler(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.25)";
      s.beginPath(); s.ellipse(x + 30, y + 132, 34, 10, 0, 0, Math.PI * 2); s.fill();
      rr(s, x + 4, y + 44, 54, 86, 8);
      s.fillStyle = "#22344f"; s.fill();
      s.fillStyle = "#2d4a6b";
      s.fillRect(x + 12, y + 88, 38, 30);
      // damacana
      rr(s, x + 14, y + 2, 34, 46, 12);
      s.fillStyle = "rgba(56,189,248,.35)"; s.fill();
      s.strokeStyle = "rgba(125,211,252,.55)"; s.lineWidth = 2; s.stroke();
      s.fillStyle = "rgba(224,242,254,.35)";
      s.fillRect(x + 18, y + 12, 6, 26);
      // musluk
      s.fillStyle = "#94a3b8";
      s.fillRect(x + 24, y + 94, 14, 4);
      s.fillStyle = "#38bdf8";
      s.beginPath(); s.arc(x + 31, y + 100, 3, 0, Math.PI); s.fill();
    }

    function drawIdeaBoard(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.28)";
      s.beginPath(); s.ellipse(x + 100, y + 156, 110, 14, 0, 0, Math.PI * 2); s.fill();
      s.fillStyle = "#1b2b45";
      s.fillRect(x + 10, y + 128, 8, 32);
      s.fillRect(x + 182, y + 128, 8, 32);
      rr(s, x, y, 200, 132, 8);
      s.fillStyle = "#1c2c47"; s.fill();
      rr(s, x + 7, y + 7, 186, 118, 5);
      s.fillStyle = "#cfe0ee"; s.fill();
      // yapışkan notlar
      const notes = [["#fde68a", 30, 24], ["#fca5a5", 96, 30], ["#86efac", 62, 72], ["#93c5fd", 132, 78]];
      for (const [color, nx, ny] of notes) {
        s.fillStyle = color; s.globalAlpha = 0.9;
        s.fillRect(x + nx, y + ny, 46, 34);
        s.globalAlpha = 1;
        s.strokeStyle = "rgba(15,23,42,.15)"; s.strokeRect(x + nx, y + ny, 46, 34);
      }
      s.strokeStyle = "#ef4444"; s.lineWidth = 2;
      s.beginPath(); s.moveTo(x + 78, y + 96); s.lineTo(x + 96, y + 82); s.lineTo(x + 114, y + 98); s.stroke();
      s.fillStyle = "#0f172a";
      s.font = "700 11px 'Segoe UI', sans-serif";
      s.fillText("FİKİRLER", x + 24, y + 114);
    }

    function drawCoffeeMachine(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.28)";
      s.beginPath(); s.ellipse(x + 38, y + 132, 42, 10, 0, 0, Math.PI * 2); s.fill();
      rr(s, x, y, 76, 130, 9);
      s.fillStyle = "#24364f"; s.fill();
      rr(s, x + 8, y + 12, 60, 34, 5);
      s.fillStyle = "#0b1728"; s.fill();
      s.fillStyle = "#f87171";
      s.beginPath(); s.arc(x + 20, y + 28, 3, 0, Math.PI * 2); s.fill();
      s.fillStyle = "#4ade80";
      s.beginPath(); s.arc(x + 30, y + 28, 3, 0, Math.PI * 2); s.fill();
      s.fillStyle = "#94a3b8";
      s.fillRect(x + 22, y + 54, 32, 8);
      // kupa
      s.fillStyle = "#e2e8f0";
      rr(s, x + 24, y + 86, 28, 22, 5); s.fill();
      s.fillStyle = "#7c4a2d";
      s.fillRect(x + 27, y + 88, 22, 6);
      s.fillStyle = "#e2e8f0";
      s.strokeStyle = "#e2e8f0"; s.lineWidth = 3;
      s.beginPath(); s.arc(x + 54, y + 96, 7, -Math.PI / 2, Math.PI / 2); s.stroke();
      // tabla
      rr(s, x - 4, y + 124, 84, 9, 3);
      s.fillStyle = "#1a2a44"; s.fill();
    }

    function drawPlant(s, x, y, scale) {
      s.save();
      s.translate(x, y); s.scale(scale, scale);
      s.fillStyle = "rgba(0,0,0,.25)";
      s.beginPath(); s.ellipse(0, 42, 34, 9, 0, 0, Math.PI * 2); s.fill();
      // saksı
      s.beginPath();
      s.moveTo(-20, 8); s.lineTo(20, 8); s.lineTo(15, 42); s.lineTo(-15, 42); s.closePath();
      s.fillStyle = "#5b3a26"; s.fill();
      s.fillStyle = "#6f4a31";
      s.fillRect(-23, 2, 46, 10);
      // yapraklar
      const leaves = [[-16, -26, -8, 16], [14, -30, 10, 18], [-4, -40, -2, 20], [22, -12, 14, 12], [-24, -8, -14, 12], [4, -20, 2, 16]];
      for (const [lx, ly, dx, dy] of leaves) {
        s.save();
        s.translate(lx, ly);
        s.rotate(Math.atan2(dx, -dy));
        s.beginPath();
        s.ellipse(0, -dy / 2, 8, dy / 2 + 5, 0, 0, Math.PI * 2);
        s.fillStyle = "#2f7a4f"; s.fill();
        s.strokeStyle = "#1d5b39"; s.lineWidth = 1.5; s.stroke();
        s.restore();
      }
      s.restore();
    }

    function drawLamp(s, x, y) {
      s.fillStyle = "rgba(0,0,0,.2)";
      s.beginPath(); s.ellipse(x, y + 118, 24, 7, 0, 0, Math.PI * 2); s.fill();
      s.strokeStyle = "#334155"; s.lineWidth = 4;
      s.beginPath(); s.moveTo(x, y + 112); s.lineTo(x, y + 22); s.stroke();
      s.fillStyle = "#3b4d6b";
      s.beginPath();
      s.moveTo(x - 20, y + 22); s.lineTo(x + 20, y + 22); s.lineTo(x + 12, y - 2); s.lineTo(x - 12, y - 2); s.closePath();
      s.fill();
      const lg = s.createRadialGradient(x, y + 12, 2, x, y + 12, 60);
      lg.addColorStop(0, "rgba(250,204,21,.18)");
      lg.addColorStop(1, "rgba(250,204,21,0)");
      s.fillStyle = lg;
      s.beginPath(); s.arc(x, y + 12, 60, 0, Math.PI * 2); s.fill();
      s.fillStyle = "#fde68a";
      s.beginPath(); s.ellipse(x, y + 24, 10, 4, 0, 0, Math.PI * 2); s.fill();
    }

    // ---------------------------------------------------------------- desks
    function drawChair(a) {
      const d = a.desk;
      const x = d.seat.x, y = d.y;
      // sandalye arkalığı karakterin arkasında
      rr(ctx, x - 44, y - 86, 88, 96, 16);
      ctx.fillStyle = "#0e1b2e"; ctx.fill();
      ctx.strokeStyle = "#1f3049"; ctx.lineWidth = 2; ctx.stroke();
      rr(ctx, x - 36, y - 78, 72, 70, 12);
      ctx.fillStyle = "#15253c"; ctx.fill();
      // kolçaklar
      ctx.fillStyle = "#16273f";
      rr(ctx, x - 56, y - 18, 14, 40, 6); ctx.fill();
      rr(ctx, x + 42, y - 18, 14, 40, 6); ctx.fill();
      // ayak
      ctx.fillStyle = "#0c1728";
      ctx.fillRect(x - 3, y + 6, 6, 18);
      ctx.beginPath();
      ctx.moveTo(x - 22, y + 26); ctx.lineTo(x + 22, y + 26);
      ctx.lineTo(x + 30, y + 30); ctx.lineTo(x - 30, y + 30); ctx.closePath();
      ctx.fill();
    }

    function drawDesk(a) {
      const d = a.desk;
      const x = d.cx, y = d.y;
      const status = statusMeta(a);
      const busy = busyNow(a.data);
      ctx.save();

      // masa gölgesi
      ctx.fillStyle = "rgba(0,0,0,.32)";
      ctx.beginPath(); ctx.ellipse(x, d.bottomY + 10, 132, 22, 0, 0, Math.PI * 2); ctx.fill();

      // seçili vurgu
      if (a.id === selectedId) {
        ctx.strokeStyle = "rgba(56,189,248,.55)";
        ctx.lineWidth = 3;
        rr(ctx, x - DESK_W / 2 - 8, y - 10, DESK_W + 16, DESK_FRONT + 22, 18);
        ctx.stroke();
        ctx.fillStyle = "rgba(56,189,248,.06)"; ctx.fill();
      }

      // masa ayakları
      ctx.fillStyle = "#0a1424";
      ctx.fillRect(x - DESK_W / 2 + 14, d.bottomY - 6, 10, 18);
      ctx.fillRect(x + DESK_W / 2 - 24, d.bottomY - 6, 10, 18);

      // ön panel
      rr(ctx, x - DESK_W / 2, y + 44, DESK_W, DESK_FRONT - 44, 10);
      const fg = ctx.createLinearGradient(0, y + 44, 0, d.bottomY);
      fg.addColorStop(0, "#152640");
      fg.addColorStop(1, "#0e1c31");
      ctx.fillStyle = fg; ctx.fill();
      ctx.strokeStyle = "#24395a"; ctx.lineWidth = 1.5; ctx.stroke();

      // masa üstü
      rr(ctx, x - DESK_W / 2, y, DESK_W, 56, 12);
      const tg = ctx.createLinearGradient(0, y, 0, y + 56);
      tg.addColorStop(0, "#25405f");
      tg.addColorStop(0.45, "#1d3452");
      tg.addColorStop(1, "#162944");
      ctx.fillStyle = tg; ctx.fill();
      ctx.strokeStyle = "#3a5679"; ctx.lineWidth = 2; ctx.stroke();
      ctx.strokeStyle = "rgba(148,163,184,.16)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x - DESK_W / 2 + 12, y + 6); ctx.lineTo(x + DESK_W / 2 - 12, y + 6); ctx.stroke();

      // monitör (sağ taraf)
      const mx = x + 56, my = y + 2;
      ctx.fillStyle = "#0b1424";
      ctx.fillRect(mx - 4, my + 4, 8, 10);
      ctx.fillRect(mx - 18, my + 14, 36, 4);
      rr(ctx, mx - 34, my - 38, 68, 44, 5);
      ctx.fillStyle = "#0a1220"; ctx.fill();
      ctx.strokeStyle = "#2a3f61"; ctx.lineWidth = 2; ctx.stroke();
      // ekran
      rr(ctx, mx - 29, my - 34, 58, 36, 3);
      const screenBase = busy ? status.color : "#0f2236";
      const sg = ctx.createLinearGradient(0, my - 34, 0, my + 2);
      sg.addColorStop(0, screenBase);
      sg.addColorStop(1, "#0a1526");
      ctx.fillStyle = sg;
      ctx.globalAlpha = busy ? 0.82 : 0.4;
      ctx.fill();
      ctx.globalAlpha = 1;
      // ekran içeriği
      ctx.save();
      rr(ctx, mx - 29, my - 34, 58, 36, 3); ctx.clip();
      ctx.fillStyle = "rgba(8,16,30,.55)";
      ctx.fillRect(mx - 29, my - 34, 58, 36);
      ctx.fillStyle = busy ? "rgba(226,240,255,.65)" : "rgba(148,163,184,.25)";
      for (let i = 0; i < 5; i++) {
        const lineW = 18 + ((i * 17 + Math.floor(elapsed * 3)) % 32);
        ctx.fillRect(mx - 24, my - 29 + i * 6, lineW, 2);
      }
      ctx.fillStyle = screenBase;
      ctx.globalAlpha = 0.35 + 0.2 * Math.sin(elapsed * 4);
      ctx.fillRect(mx - 29, my - 34, 58, 36);
      ctx.globalAlpha = 1;
      ctx.restore();

      // klavye
      rr(ctx, x - 74, y + 30, 68, 22, 5);
      ctx.fillStyle = "#0d1a2d"; ctx.fill();
      ctx.strokeStyle = "#253a59"; ctx.lineWidth = 1; ctx.stroke();
      const typing = busy && (a.data.status === "thinking" || a.data.status === "tool");
      for (let row = 0; row < 2; row++) {
        for (let col = 0; col < 8; col++) {
          const on = typing && ((Math.floor(elapsed * 14) + row * 3 + col) % 11 === 0);
          ctx.fillStyle = on ? status.color : "#1c2c45";
          ctx.fillRect(x - 70 + col * 8, y + 34 + row * 8, 6, 6);
        }
      }
      // fare
      ctx.fillStyle = "#14243a";
      ctx.beginPath(); ctx.ellipse(x - 4, y + 42, 7, 10, 0, 0, Math.PI * 2); ctx.fill();

      // kupa + buhar
      const cupX = x - 108, cupY = y + 24;
      ctx.fillStyle = "#e2e8f0";
      rr(ctx, cupX - 9, cupY - 10, 18, 15, 4); ctx.fill();
      ctx.fillStyle = "#6b4a32";
      ctx.fillRect(cupX - 9, cupY - 10, 18, 4);
      ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(cupX + 11, cupY - 3, 4, -Math.PI / 2, Math.PI / 2); ctx.stroke();
      if (busy) {
        ctx.strokeStyle = "rgba(203,213,225,.35)"; ctx.lineWidth = 1.5;
        for (let i = 0; i < 2; i++) {
          const off = (elapsed * 0.7 + i * 0.5) % 1;
          ctx.beginPath();
          ctx.moveTo(cupX - 3 + i * 5, cupY - 14 - off * 10);
          ctx.quadraticCurveTo(cupX + 2 + i * 5, cupY - 20 - off * 10, cupX - 3 + i * 5, cupY - 26 - off * 10);
          ctx.globalAlpha = 0.5 * (1 - off);
          ctx.stroke();
        }
        ctx.globalAlpha = 1;
      }

      // evrak
      ctx.save();
      ctx.translate(x + 35, y + 38); ctx.rotate(-0.12);
      ctx.fillStyle = "#dbe7f3"; ctx.fillRect(-16, -11, 32, 22);
      ctx.fillStyle = "#94a3b8";
      ctx.fillRect(-11, -6, 20, 2); ctx.fillRect(-11, -1, 14, 2);
      ctx.restore();

      // isim plakası
      rr(ctx, x - DESK_W / 2 + 14, y + 18, 62, 15, 4);
      ctx.fillStyle = "rgba(9,18,32,.85)"; ctx.fill();
      ctx.strokeStyle = "rgba(56,189,248,.25)"; ctx.lineWidth = 1; ctx.stroke();
      ctx.fillStyle = "#bfd8f5";
      ctx.font = "600 8.5px 'Segoe UI', sans-serif";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText((a.data.name || "Ajan").slice(0, 16), x - DESK_W / 2 + 20, y + 26);

      // durum ışığı
      ctx.fillStyle = status.color;
      ctx.globalAlpha = busy ? 0.95 : 0.6;
      ctx.beginPath(); ctx.arc(x + DESK_W / 2 - 16, y + 25, 4, 0, Math.PI * 2); ctx.fill();
      ctx.globalAlpha = 1;
      if (busy) {
        const glow = ctx.createRadialGradient(x + DESK_W / 2 - 16, y + 25, 0, x + DESK_W / 2 - 16, y + 25, 26);
        glow.addColorStop(0, status.color + "66");
        glow.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = glow;
        ctx.beginPath(); ctx.arc(x + DESK_W / 2 - 16, y + 25, 26, 0, Math.PI * 2); ctx.fill();
      }

      ctx.restore();
    }

    // ---------------------------------------------------------------- person
    function drawPerson(a) {
      const seated = a.state === "seated";
      const data = a.data;
      const look = a.look;
      const status = statusMeta(a);
      const busy = busyNow(data);
      const working = busy && (data.status === "thinking" || data.status === "tool" || data.status === "queued");
      const t = a.phase;
      const x = a.x;
      const shake = data.status === "error" ? Math.sin(elapsed * 22) * 1.4 : 0;

      let hipY, shoulderY, headY, headR, legSwing = 0, armSwing = 0, bob = 0;
      if (seated) {
        hipY = a.y + 14;
        shoulderY = a.y - 46 + Math.sin(t * 0.9) * 0.7;
        headY = a.y - 72 + Math.sin(t * 0.9) * 0.7;
        headR = 15.5;
      } else {
        bob = Math.abs(Math.sin(t)) * 1.8;
        hipY = a.y - 52 - bob;
        shoulderY = a.y - 92 - bob;
        headY = a.y - 112 - bob;
        headR = 16;
        legSwing = Math.sin(t) * 9;
        armSwing = Math.sin(t + Math.PI) * 7;
      }

      ctx.save();
      ctx.translate(x + shake, 0);

      // gölge
      ctx.fillStyle = "rgba(0,0,0,.3)";
      ctx.beginPath();
      ctx.ellipse(0, seated ? a.y + 34 : a.y + 2, seated ? 34 : 26, 8, 0, 0, Math.PI * 2);
      ctx.fill();

      // seçili halka
      if (a.id === selectedId) {
        ctx.strokeStyle = "rgba(56,189,248,.75)";
        ctx.lineWidth = 2.5;
        ctx.setLineDash([6, 5]);
        ctx.beginPath(); ctx.ellipse(0, seated ? a.y + 34 : a.y + 2, 38, 11, 0, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
      }

      if (!seated) {
        // bacaklar
        ctx.strokeStyle = "#16243a"; ctx.lineWidth = 9; ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(-1, hipY + 2); ctx.lineTo(-6 + legSwing, a.y - 4);
        ctx.moveTo(1, hipY + 2); ctx.lineTo(6 - legSwing, a.y - 4);
        ctx.stroke();
        // ayakkabı
        ctx.fillStyle = "#0b1424";
        ctx.beginPath(); ctx.ellipse(-6 + legSwing, a.y - 2, 7, 4, 0, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.ellipse(6 - legSwing, a.y - 2, 7, 4, 0, 0, Math.PI * 2); ctx.fill();
      }

      // gövde / gömlek
      const torsoH = shoulderY - (seated ? a.y - 18 : hipY);
      const torsoTop = seated ? a.y - 18 - torsoH : hipY;
      const bodyTop = seated ? shoulderY : hipY - 40;
      const bodyBottom = seated ? a.y + 18 : hipY + 4;
      const bodyW = seated ? 40 : 38;
      rr(ctx, -bodyW / 2, bodyTop, bodyW, bodyBottom - bodyTop, 12);
      const shirtG = ctx.createLinearGradient(0, bodyTop, 0, bodyBottom);
      shirtG.addColorStop(0, look.shirt);
      shirtG.addColorStop(1, shade(look.shirt, -18));
      ctx.fillStyle = shirtG; ctx.fill();
      ctx.strokeStyle = "rgba(0,0,0,.25)"; ctx.lineWidth = 1; ctx.stroke();

      // yaka
      ctx.fillStyle = "#eef4fb";
      ctx.beginPath();
      ctx.moveTo(-11, bodyTop + 2); ctx.lineTo(0, bodyTop + 13); ctx.lineTo(11, bodyTop + 2);
      ctx.lineTo(7, bodyTop - 2); ctx.lineTo(-7, bodyTop - 2); ctx.closePath();
      ctx.fill();

      // kravat
      ctx.fillStyle = look.tie;
      ctx.beginPath();
      ctx.moveTo(-3.4, bodyTop + 11); ctx.lineTo(3.4, bodyTop + 11);
      ctx.lineTo(5.6, bodyTop + 16); ctx.lineTo(0, bodyTop + 30);
      ctx.lineTo(-5.6, bodyTop + 16); ctx.closePath();
      ctx.fill();
      ctx.fillStyle = "rgba(0,0,0,.18)";
      ctx.beginPath();
      ctx.moveTo(-1.6, bodyTop + 14); ctx.lineTo(1.6, bodyTop + 14);
      ctx.lineTo(0, bodyTop + 28); ctx.closePath(); ctx.fill();

      // kollar
      ctx.strokeStyle = shade(look.shirt, 6);
      ctx.lineWidth = 8.5; ctx.lineCap = "round";
      const armY = bodyTop + 14;
      if (seated) {
        const typing = working ? Math.sin(t * 7) * 2.2 : 0;
        const ly = -bodyW / 2 - 2, ry = bodyW / 2 + 2;
        ctx.beginPath();
        ctx.moveTo(ly, armY); ctx.quadraticCurveTo(-27, a.y - 26, -19, a.y - 20 + typing);
        ctx.moveTo(ry, armY); ctx.quadraticCurveTo(27, a.y - 26, 19, a.y - 20 - typing);
        ctx.stroke();
        // eller
        ctx.fillStyle = look.skin;
        ctx.beginPath(); ctx.arc(-19, a.y - 20 + typing, 4.2, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(19, a.y - 20 - typing, 4.2, 0, Math.PI * 2); ctx.fill();
      } else {
        ctx.beginPath();
        ctx.moveTo(-bodyW / 2 + 1, armY);
        ctx.lineTo(-bodyW / 2 - 3 + armSwing, hipY + 6);
        ctx.moveTo(bodyW / 2 - 1, armY);
        ctx.lineTo(bodyW / 2 + 3 - armSwing, hipY + 6);
        ctx.stroke();
        ctx.fillStyle = look.skin;
        ctx.beginPath(); ctx.arc(-bodyW / 2 - 3 + armSwing, hipY + 8, 4.2, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(bodyW / 2 + 3 - armSwing, hipY + 8, 4.2, 0, Math.PI * 2); ctx.fill();
      }

      // boyun
      ctx.fillStyle = shade(look.skin, -8);
      ctx.fillRect(-5, bodyTop - 12, 10, 14);

      // kafa
      ctx.fillStyle = look.skin;
      ctx.beginPath(); ctx.arc(0, headY, headR, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "rgba(0,0,0,.16)"; ctx.lineWidth = 1; ctx.stroke();
      // kulaklar
      ctx.beginPath();
      ctx.arc(-headR + 1, headY + 2, 3.4, 0, Math.PI * 2);
      ctx.arc(headR - 1, headY + 2, 3.4, 0, Math.PI * 2);
      ctx.fillStyle = shade(look.skin, -6); ctx.fill();

      // saç
      drawHair(ctx, look, headY, headR, a.dir);

      // gözler
      const eyeY = headY + 1;
      const blink = (Math.floor(elapsed * 0.9 + hashStr(a.id) % 5) % 7 === 0) && Math.floor(elapsed * 4) % 2 === 0;
      ctx.fillStyle = "#1b2436";
      if (blink && !seated) {
        ctx.fillRect(-7, eyeY, 5, 1.4);
        ctx.fillRect(3, eyeY, 5, 1.4);
      } else {
        ctx.beginPath();
        ctx.arc(-4.5, eyeY, 1.8, 0, Math.PI * 2);
        ctx.arc(4.5, eyeY, 1.8, 0, Math.PI * 2);
        ctx.fill();
      }
      // gözlük
      if (look.glasses) {
        ctx.strokeStyle = "rgba(15,23,42,.75)"; ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.arc(-4.8, eyeY, 4.6, 0, Math.PI * 2);
        ctx.moveTo(9.2, eyeY); ctx.arc(4.8, eyeY, 4.6, 0, Math.PI * 2);
        ctx.moveTo(-0.2, eyeY); ctx.lineTo(0.2, eyeY);
        ctx.stroke();
      }
      // ağız
      ctx.strokeStyle = "rgba(80,30,25,.6)"; ctx.lineWidth = 1.4;
      ctx.beginPath();
      if (data.status === "done") ctx.arc(0, headY + 7, 3.4, 0.15, Math.PI - 0.15);
      else if (data.status === "error") ctx.arc(0, headY + 10, 3.2, Math.PI + 0.3, Math.PI * 2 - 0.3, true);
      else { ctx.moveTo(-2.5, headY + 8); ctx.lineTo(2.5, headY + 8); }
      ctx.stroke();

      // kulaklık
      if (look.headphones) {
        ctx.strokeStyle = "#1f2937"; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.arc(0, headY, headR + 3, Math.PI * 1.05, Math.PI * 1.95); ctx.stroke();
        ctx.fillStyle = "#111827";
        ctx.beginPath(); ctx.arc(-headR - 1, headY + 1, 4, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(headR + 1, headY + 1, 4, 0, Math.PI * 2); ctx.fill();
      }

      // çalışma efektleri
      if (busy) drawWorkFx(a, headY, headR, status);

      ctx.restore();
    }

    function drawHair(ctx, look, headY, headR, dir) {
      ctx.fillStyle = look.hair;
      if (look.hairStyle === "bun") {
        ctx.beginPath();
        ctx.arc(0, headY - 4, headR + 0.5, Math.PI * 1.08, Math.PI * 1.92);
        ctx.fill();
        ctx.beginPath(); ctx.arc(0, headY - headR - 7, 7, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-headR + 1, headY - 5);
        ctx.quadraticCurveTo(-headR - 3, headY + 6, -headR + 3, headY + 9);
        ctx.lineTo(-headR + 5, headY - 6); ctx.closePath(); ctx.fill();
      } else if (look.hairStyle === "side") {
        ctx.beginPath();
        ctx.arc(0, headY - 2, headR + 1, Math.PI * 0.98, Math.PI * 2.02);
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-headR, headY - 6);
        ctx.quadraticCurveTo(-headR + 12, headY - 16, 4, headY - 13);
        ctx.quadraticCurveTo(-2, headY - 8, -headR + 2, headY + 2);
        ctx.closePath(); ctx.fill();
      } else if (look.hairStyle === "curly") {
        for (let i = 0; i < 7; i++) {
          const ang = Math.PI * (1.02 + i * 0.14);
          ctx.beginPath();
          ctx.arc(Math.cos(ang) * (headR - 2), headY + Math.sin(ang) * (headR - 2), 5.4, 0, Math.PI * 2);
          ctx.fill();
        }
      } else {
        ctx.beginPath();
        ctx.arc(0, headY - 2.5, headR + 0.8, Math.PI * 1.02, Math.PI * 1.98);
        ctx.fill();
        ctx.beginPath();
        ctx.moveTo(-headR - 1, headY - 2);
        ctx.quadraticCurveTo(-headR + 4, headY - 11, 2, headY - 12);
        ctx.quadraticCurveTo(8, headY - 10, headR, headY - 3);
        ctx.lineTo(headR - 2, headY - 1);
        ctx.quadraticCurveTo(0, headY - 8, -headR + 3, headY + 1);
        ctx.closePath(); ctx.fill();
      }
    }

    function drawWorkFx(a, headY, headR, status) {
      const st = a.data.status;
      if (st === "thinking") {
        for (let i = 0; i < 3; i++) {
          const p = (Math.sin(elapsed * 3 - i * 0.8) + 1) / 2;
          ctx.fillStyle = `rgba(125,211,252,${0.35 + p * 0.6})`;
          ctx.beginPath();
          ctx.arc(headR + 8 + i * 7, headY - 12 - i * 5, 2.4 + p * 1.4, 0, Math.PI * 2);
          ctx.fill();
        }
      } else if (st === "tool") {
        ctx.save();
        ctx.translate(headR + 10, headY - 8);
        ctx.rotate(elapsed * 2.4);
        ctx.strokeStyle = "rgba(196,181,253,.9)"; ctx.lineWidth = 2;
        for (let i = 0; i < 4; i++) {
          ctx.rotate(Math.PI / 2);
          ctx.beginPath(); ctx.moveTo(4, 0); ctx.lineTo(8, 0); ctx.stroke();
        }
        ctx.beginPath(); ctx.arc(0, 0, 2.6, 0, Math.PI * 2); ctx.fillStyle = "#c4b5fd"; ctx.fill();
        ctx.restore();
      } else if (st === "done") {
        const pulse = 0.6 + 0.4 * Math.sin(elapsed * 3);
        ctx.strokeStyle = `rgba(34,197,94,${pulse})`; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.arc(headR + 9, headY - 10, 6.5, 0, Math.PI * 2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(headR + 6, headY - 10); ctx.lineTo(headR + 8.5, headY - 7.5); ctx.lineTo(headR + 12, headY - 13); ctx.stroke();
      } else if (st === "error") {
        ctx.fillStyle = `rgba(239,68,68,${0.55 + 0.45 * Math.sin(elapsed * 8)})`;
        ctx.font = "700 15px 'Segoe UI', sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("!", headR + 10, headY - 8);
      } else if (st === "queued") {
        ctx.fillStyle = "rgba(245,158,11,.9)";
        ctx.beginPath(); ctx.arc(headR + 9, headY - 10, 3, 0, Math.PI * 2); ctx.fill();
      }
    }

    function shade(hex, amt) {
      const c = hex.replace("#", "");
      const full = c.length === 3 ? c.split("").map((ch) => ch + ch).join("") : c;
      const n = parseInt(full, 16);
      const r = clamp((n >> 16) + amt, 0, 255);
      const g = clamp(((n >> 8) & 255) + amt, 0, 255);
      const b = clamp((n & 255) + amt, 0, 255);
      return `rgb(${r},${g},${b})`;
    }

    // ---------------------------------------------------------------- render
    function draw() {
      if (!staticCanvas) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, vw, vh);

      // sahne
      ctx.save();
      ctx.translate(vw / 2, vh / 2);
      ctx.scale(cam.zoom, cam.zoom);
      ctx.translate(-cam.cx, -cam.cy);
      ctx.drawImage(staticCanvas, 0, 0, WORLD_W, layout.worldH);

      const items = [];
      for (const a of agents.values()) {
        items.push({ y: a.desk.y + 20, draw: () => drawChair(a) });
        items.push({ y: a.desk.bottomY + 1, draw: () => drawDesk(a) });
      }
      for (const a of agents.values()) {
        items.push({ y: a.state === "seated" ? a.y + 36 : a.y, draw: () => drawPerson(a) });
      }
      items.sort((p, q) => p.y - q.y);
      for (const item of items) item.draw();

      ctx.restore();

      drawBubbles();
      drawMinimap();
    }

    function truncate(text, max) {
      const s = String(text || "");
      return s.length > max ? s.slice(0, max - 1) + "…" : s;
    }

    function drawBubbles() {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const compact = vw < 640;
      const fsName = compact ? 10.5 : 12;
      const fsSub = compact ? 9.5 : 11;
      const maxW = compact ? 150 : 210;

      for (const a of agents.values()) {
        const status = statusMeta(a);
        const headWorldY = a.y - (a.state === "seated" ? 88 : 132);
        const p = worldToScreen(a.x, headWorldY);
        if (p.x < -60 || p.x > vw + 60 || p.y < -40 || p.y > vh + 20) continue;

        let sub;
        if (busyNow(a.data)) sub = truncate(a.data.activity || status.label, compact ? 24 : 34);
        else if (a.state === "walking" || a.state === "pausing") sub = "ofiste dolaşıyor";
        else sub = status.label;

        const name = truncate(a.data.name || a.id, compact ? 18 : 26);
        ctx.font = `700 ${fsName}px "Segoe UI", system-ui, sans-serif`;
        const wName = ctx.measureText(name).width;
        ctx.font = `600 ${fsSub}px "Segoe UI", system-ui, sans-serif`;
        const wSub = ctx.measureText(sub).width;
        const queue = a.data.queue > 0 ? ` +${a.data.queue}` : "";
        const wQueue = queue ? ctx.measureText(queue).width : 0;
        const w = Math.min(maxW, Math.max(wName, wSub) + 22 + wQueue);
        const h = compact ? 33 : 39;
        let bx = clamp(p.x - w / 2, 6, vw - w - 6);
        let by = Math.max(6, p.y - h - 8);
        const sel = a.id === selectedId;

        ctx.save();
        ctx.shadowColor = "rgba(0,0,0,.45)";
        ctx.shadowBlur = 10;
        ctx.shadowOffsetY = 3;
        rr(ctx, bx, by, w, h, 9);
        ctx.fillStyle = "rgba(8,15,28,.93)";
        ctx.fill();
        ctx.restore();

        ctx.strokeStyle = sel ? "#38bdf8" : status.color;
        ctx.globalAlpha = sel ? 0.95 : 0.55;
        ctx.lineWidth = sel ? 2 : 1.3;
        rr(ctx, bx, by, w, h, 9);
        ctx.stroke();
        ctx.globalAlpha = 1;

        // durum noktası
        ctx.fillStyle = status.color;
        ctx.beginPath(); ctx.arc(bx + 9, by + h / 2, 3.2, 0, Math.PI * 2); ctx.fill();
        if (busyNow(a.data)) {
          ctx.globalAlpha = 0.3 + 0.3 * Math.sin(elapsed * 4);
          ctx.beginPath(); ctx.arc(bx + 9, by + h / 2, 6.5, 0, Math.PI * 2); ctx.fill();
          ctx.globalAlpha = 1;
        }

        ctx.font = `700 ${fsName}px "Segoe UI", system-ui, sans-serif`;
        ctx.fillStyle = "#e2e8f0";
        ctx.textAlign = "left"; ctx.textBaseline = "middle";
        ctx.fillText(name, bx + 17, by + (compact ? 10 : 12));
        ctx.font = `600 ${fsSub}px "Segoe UI", system-ui, sans-serif`;
        ctx.fillStyle = status.color;
        ctx.fillText(sub, bx + 17, by + (compact ? 24 : 28));

        if (queue) {
          ctx.font = `800 ${fsSub}px "Segoe UI", system-ui, sans-serif`;
          ctx.fillStyle = "#fbbf24";
          ctx.textAlign = "right";
          ctx.fillText(queue, bx + w - 8, by + h / 2);
        }

      }
    }

    // ---------------------------------------------------------------- minimap
    function minimapResize() {
      const rect = mini.getBoundingClientRect();
      if (!rect.width) return;
      miniW = rect.width;
      miniH = Math.round(miniW * layout.worldH / WORLD_W);
      mini.width = Math.round(miniW * dpr);
      mini.height = Math.round(miniH * dpr);
      mini.style.height = miniH + "px";
    }

    function drawMinimap() {
      const w = mini.width, h = mini.height;
      if (!w) return;
      const sx = w / WORLD_W, sy = h / layout.worldH;
      const scale = Math.min(sx, sy);
      mctx.setTransform(1, 0, 0, 1, 0, 0);
      mctx.clearRect(0, 0, w, h);
      mctx.fillStyle = "#060d19";
      mctx.fillRect(0, 0, w, h);

      // duvarlar
      mctx.fillStyle = "#0c1728";
      mctx.fillRect(0, 0, w, 148 * scale);
      mctx.fillStyle = "#0a1424";
      mctx.fillRect(0, h - 24 * scale, w, 24 * scale);
      // zemin ızgarası
      mctx.strokeStyle = "rgba(56,189,248,.05)";
      mctx.lineWidth = 1;
      for (let i = 1; i < 8; i++) {
        mctx.beginPath(); mctx.moveTo((WORLD_W / 8) * i * sx, 0); mctx.lineTo((WORLD_W / 8) * i * sx, h); mctx.stroke();
      }

      // masalar
      for (const a of agents.values()) {
        const d = a.desk;
        mctx.fillStyle = a.id === selectedId ? "rgba(56,189,248,.35)" : "rgba(71,96,133,.45)";
        mctx.fillRect((d.cx - DESK_W / 2) * sx, d.y * sy, DESK_W * sx, DESK_FRONT * sy);
        mctx.strokeStyle = "rgba(56,189,248,.25)";
        mctx.strokeRect((d.cx - DESK_W / 2) * sx, d.y * sy, DESK_W * sx, DESK_FRONT * sy);
      }

      // dinlenme bölgesi
      mctx.fillStyle = "rgba(167,139,250,.08)";
      mctx.fillRect(96 * sx, (layout.worldH - 372) * sy, 470 * sx, 260 * sy);

      // görüş alanı
      const halfW = vw / (2 * cam.zoom);
      const halfH = vh / (2 * cam.zoom);
      const vx = (cam.cx - halfW) * sx;
      const vy = (cam.cy - halfH) * sy;
      mctx.strokeStyle = "rgba(226,232,240,.55)";
      mctx.lineWidth = 1.5;
      mctx.strokeRect(vx, vy, halfW * 2 * sx, halfH * 2 * sy);
      mctx.fillStyle = "rgba(226,232,240,.04)";
      mctx.fillRect(vx, vy, halfW * 2 * sx, halfH * 2 * sy);

      // ajan işaretleri
      for (const a of agents.values()) {
        const status = statusMeta(a);
        const px = a.x * sx, py = a.y * sy;
        const busy = busyNow(a.data);
        if (busy) {
          mctx.globalAlpha = 0.22 + 0.18 * Math.sin(elapsed * 4);
          mctx.fillStyle = status.color;
          mctx.beginPath(); mctx.arc(px, py, 8, 0, Math.PI * 2); mctx.fill();
          mctx.globalAlpha = 1;
        }
        mctx.fillStyle = status.color;
        mctx.strokeStyle = a.id === selectedId ? "#ffffff" : "rgba(226,232,240,.65)";
        mctx.lineWidth = a.id === selectedId ? 2 : 1.2;
        mctx.beginPath(); mctx.arc(px, py, a.id === selectedId ? 4.2 : 3.2, 0, Math.PI * 2);
        mctx.fill(); mctx.stroke();
      }

      mctx.strokeStyle = "rgba(56,189,248,.22)";
      mctx.lineWidth = 1;
      mctx.strokeRect(0.5, 0.5, w - 1, h - 1);
    }

    // ---------------------------------------------------------------- interaction
    function hitTest(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      const wp = screenToWorld(clientX - rect.left, clientY - rect.top);
      let best = null;
      for (const a of agents.values()) {
        const top = a.state === "seated" ? a.y - 90 : a.y - 132;
        const bottom = a.state === "seated" ? a.y + 20 : a.y + 4;
        if (wp.x > a.x - 42 && wp.x < a.x + 42 && wp.y > top && wp.y < bottom) {
          best = a; // son gelen önde kabul edilir
        }
      }
      if (best) return best;
      for (const a of agents.values()) {
        const d = a.desk;
        if (Math.abs(wp.x - d.cx) < DESK_W / 2 && wp.y > d.y && wp.y < d.bottomY + 16) return a;
      }
      return null;
    }

    function updateCursor(clientX, clientY) {
      if (drag && drag.moved) { canvas.classList.add("dragging"); return; }
      const hit = hitTest(clientX, clientY);
      hoverId = hit ? hit.id : null;
      canvas.style.cursor = hit ? "pointer" : "grab";
    }

    canvas.addEventListener("pointerdown", (e) => {
      if (e.button !== undefined && e.button !== 0 && e.pointerType === "mouse") return;
      canvas.setPointerCapture(e.pointerId);
      const p = { x: e.clientX, y: e.clientY, startX: e.clientX, startY: e.clientY };
      pointers.set(e.pointerId, p);
      if (pointers.size === 1) {
        drag = { x: e.clientX, y: e.clientY, moved: false };
        camTarget = null;
      } else if (pointers.size === 2) {
        drag = null;
        const [p1, p2] = [...pointers.values()];
        const mid = { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 };
        pinch = { dist: Math.hypot(p1.x - p2.x, p1.y - p2.y), mid, zoom: cam.zoom };
      }
    });

    canvas.addEventListener("pointermove", (e) => {
      const p = pointers.get(e.pointerId);
      if (p) { p.x = e.clientX; p.y = e.clientY; }

      if (pointers.size === 2 && pinch) {
        const [p1, p2] = [...pointers.values()];
        const dist = Math.hypot(p1.x - p2.x, p1.y - p2.y);
        const mid = { x: (p1.x + p2.x) / 2, y: (p1.y + p2.y) / 2 };
        const rect = canvas.getBoundingClientRect();
        const zoom = clamp(pinch.zoom * (dist / Math.max(1, pinch.dist)), 0.24, 2.3);
        const before = screenToWorld(mid.x - rect.left, mid.y - rect.top);
        cam.zoom = zoom;
        const after = screenToWorld(mid.x - rect.left, mid.y - rect.top);
        cam.cx += before.x - after.x;
        cam.cy += before.y - after.y;
        clampCam();
        camTarget = null;
        return;
      }

      if (drag && pointers.size === 1) {
        const dx = e.clientX - drag.x;
        const dy = e.clientY - drag.y;
        if (Math.abs(e.clientX - p.startX) + Math.abs(e.clientY - p.startY) > 5) drag.moved = true;
        if (drag.moved) {
          cam.cx -= dx / cam.zoom;
          cam.cy -= dy / cam.zoom;
          clampCam();
          camTarget = null;
          canvas.classList.add("dragging");
        }
        drag.x = e.clientX; drag.y = e.clientY;
      } else if (!pointers.size) {
        updateCursor(e.clientX, e.clientY);
      }
    });

    function endPointer(e) {
      const p = pointers.get(e.pointerId);
      pointers.delete(e.pointerId);
      try { canvas.releasePointerCapture(e.pointerId); } catch (_) { }
      if (pinch && pointers.size < 2) pinch = null;
      if (drag && !drag.moved && pointers.size === 0 && p) {
        const hit = hitTest(e.clientX, e.clientY);
        if (hit) {
          selectedId = hit.id;
          onSelect(hit.id);
        }
      }
      if (pointers.size === 0) {
        drag = null;
        canvas.classList.remove("dragging");
        updateCursor(e.clientX, e.clientY);
      }
    }
    canvas.addEventListener("pointerup", endPointer);
    canvas.addEventListener("pointercancel", endPointer);

    canvas.addEventListener("dblclick", (e) => {
      const hit = hitTest(e.clientX, e.clientY);
      if (hit) { selectedId = hit.id; onSelect(hit.id); focusAgent(hit.id); }
    });

    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      const rect = canvas.getBoundingClientRect();
      zoomAt(e.clientX - rect.left, e.clientY - rect.top, cam.zoom * Math.exp(-e.deltaY * 0.0014));
    }, { passive: false });

    // minimap tıklaması
    mini.addEventListener("pointerup", (e) => {
      const rect = mini.getBoundingClientRect();
      const mx = (e.clientX - rect.left) / rect.width * WORLD_W;
      const my = (e.clientY - rect.top) / rect.height * layout.worldH;
      // önce yakın ajan işaretçisi mi?
      let near = null, nd = Infinity;
      for (const a of agents.values()) {
        const d = Math.hypot((a.x - mx) * 0.7, a.y - my);
        if (d < nd) { nd = d; near = a; }
      }
      if (near && nd < 34) {
        selectedId = near.id;
        onSelect(near.id);
        focusAgent(near.id);
      } else {
        focusWorld(mx, my, 0.9);
      }
      clampCam();
    });

    // sahne araçları
    const tools = stage.querySelectorAll("[data-cam]");
    tools.forEach((btn) => {
      btn.addEventListener("click", () => {
        const act = btn.getAttribute("data-cam");
        if (act === "in") zoomBy(1.28);
        else if (act === "out") zoomBy(1 / 1.28);
        else fit(true);
      });
    });

    // ---------------------------------------------------------------- resize
    function resize() {
      const rect = stage.getBoundingClientRect();
      const nw = Math.max(1, Math.round(rect.width));
      const nh = Math.max(1, Math.round(rect.height));
      if (nw === vw && nh === vh && cam.init) { minimapResize(); return; }
      vw = nw; vh = nh;
      dpr = Math.min(window.devicePixelRatio || 1, 2.5);
      canvas.width = Math.round(vw * dpr);
      canvas.height = Math.round(vh * dpr);
      canvas.style.width = vw + "px";
      canvas.style.height = vh + "px";
      if (!cam.init) initialCamera();
      else clampCam();
      minimapResize();
    }

    const ro = new ResizeObserver(() => resize());
    ro.observe(stage);
    window.addEventListener("resize", resize);

    // ---------------------------------------------------------------- loop
    function frame(ts) {
      const dt = lastTs ? Math.min(0.05, Math.max(0, (ts - lastTs) / 1000)) : 0.016;
      lastTs = ts;
      if (!paused) update(dt);
      draw();
      requestAnimationFrame(frame);
    }

    resize();
    requestAnimationFrame(frame);

    return {
      setAgents,
      setSelected,
      focusAgent,
      fit,
      zoomBy,
      resize,
      setPaused(v) { paused = !!v; if (!v) lastTs = 0; },
      getSelected() { return selectedId; },
      getAgentCount() { return agents.size; }
    };
  }

  window.AjanScene = { create: createScene };
})();
