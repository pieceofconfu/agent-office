# Agent Office v2 — Canvas Scene + PWA

<img width="1904" height="909" alt="Agent Office v2 canvas scene screenshot" src="https://github.com/user-attachments/assets/712ff380-0789-47d5-823b-78c9599af5ce" />

The second generation of **Agent Office**, replacing the card grid with a live **interactive canvas office scene**. Agents sit at role-colored desks with typing and screen animations while active, wander around the office lounge and coffee station when idle, and rush back to their desks when new tasks arrive. A live **Office Overview minimap** in the top-right corner tracks the entire floor in real time.

---

## Key Features

- **Animated Desk Scene:** Each agent has a dedicated desk, monitor, keyboard, chair, and nameplate with role-coded attire (Research: navy/red, Planning: green/amber, Editor: burgundy/silver).
- **Live Status Animations:** Distinct visual cues for `thinking` (thought dots, scrolling screen lines), `tool` (sparks, rotating gear), `done` (green check), `error` (red alert + shake), and `queued` (amber wait), plus live typing hands and monitor glow.
- **Client-Side Idle Wandering:** Agents in `idle`, `done`, or `error` state stand up after 3–9 s, walk down the corridor to the lounge, coffee machine, bookshelf, water cooler, idea board, or window, pause for 2–6 s, and return to their desks — immediately snapping back when a new prompt arrives. Runs purely on the client without mutating backend state.
- **Interactive Minimap:** Displays desk positions, status-colored agent markers, selection state, and the camera viewport rectangle. Clicking pans the camera or selects nearby agents; a collapsible `− / +` toggle remembers user preference.
- **Smooth Camera Controls:** Drag to pan, scroll/pinch to zoom, double-click to focus an agent, plus `+ / − / ⤢` toolbar buttons.
- **Inspector Panel & Prompt Bar:** View the selected agent's latest prompt, tool calls, color-coded logs, outputs, and session/cost metadata; submit to a single agent or all agents via `Ctrl+Enter` using `POST /api/prompt` and `POST /api/clear`.
- **Mobile-Ready Layout:** Full-screen canvas at `≤ 900px` with a touch-friendly bottom sheet on agent tap and safe-area-aware bottom prompt bar.
- **Installable PWA:** Ships with `manifest.webmanifest`, service worker (`sw.js`), 192/512/maskable icons, and an Install button. Caches the app shell while keeping `/api/*` network-only.

---

## Setup

Python dependencies match Agent Office v1. `run.ps1` automatically checks for a local `.venv` first and falls back to the base project's `.venv`.

```powershell
.\run.cmd          # Use if PowerShell script execution policy is restricted
.\run.ps1          # Use if PowerShell scripts are enabled
```

To create a standalone virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
.\run.ps1
```

---

## Running on Desktop

```powershell
.\run.cmd
.\run.cmd --mode demo --open
.\run.cmd --mode live --open
```

Default URL: `http://127.0.0.1:8765/` (pass `--port 8766` if running alongside v1).

Live mode accepts `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` + `ANTHROPIC_BASE_URL`, along with `AGENT_OFFICE_MODEL` and per-agent turn limits (`AGENT_OFFICE_RESEARCH_MAX_TURNS`, etc.).

### Desktop Launcher & Shortcuts

- Run `.\create_shortcut.cmd` to generate desktop and mobile shortcuts targeting port `8766`.
- Manual live/demo launch:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File .\launch_live.ps1 -Mode live
  # Demo: -Mode demo | Headless: -NoBrowser | Custom port: -Port 8767
  ```
- Install as a desktop PWA via the browser address bar icon or top-right **Install** button (`localhost` / `127.0.0.1` / HTTPS).

---

## Mobile Access

### 1. Same Wi-Fi (LAN Quick Access)

```powershell
.\run_mobile.cmd
```

- Binds to `0.0.0.0:8766` and prints the LAN URL with an embedded access token (`http://<LAN-IP>:8766/?t=...`).
- Persists the token in `.mobile_token` (delete and restart to rotate).
- If Windows Firewall blocks LAN traffic on port 8766, run `allow_mobile_firewall.cmd` once (scopes TCP 8766 strictly to the local subnet). Remove later with:
  ```powershell
  netsh advfirewall firewall delete rule name="Ajan Ofisi v2 8766"
  ```

### 2. HTTPS + Installable Mobile PWA via Tailscale Serve (Recommended)

1. Install Tailscale on both desktop and phone under the same account.
2. Start the local server:
   ```powershell
   .\run.cmd --port 8766
   ```
3. Expose over private HTTPS:
   ```powershell
   tailscale serve --bg 8766
   ```
4. Open the printed `https://<machine>.<tailnet>.ts.net/` URL on your phone to install the full PWA with service worker support.

### Security & Access Token

- Binding outside `127.0.0.1` (e.g., `--host 0.0.0.0`) automatically enforces `Authorization: Bearer <token>` on `/api/*` endpoints (auto-generated unless `--token` or `AGENT_OFFICE_TOKEN` is supplied).
- Static shell assets (`GET /`) serve without exposing agent data; the UI prompts for the token once and caches it in `localStorage`.
- Never forward the port directly to the public internet; use LAN or Tailscale.

---

## Automated Tests

```powershell
# 1) Stdlib API & token gate tests
python tests\api_check.py

# 2) Playwright visual & interaction check (desktop 1440x900 + mobile 390x844)
python agent_office.py --mode demo --port 8768
python tests\visual_check.py

# 3) PWA service worker & auth gate check
python agent_office.py --mode demo --port 8770 --token test123
python tests\pwa_check.py
```

---

## File Structure

```text
agent-office-v2/
├── agent_office.py           # HTTP server, static/PWA serving, --host/--token
├── office.py                 # Agent registry & task routing
├── agents/                   # Agent implementations
├── ui/
│   ├── index.html            # Application shell
│   ├── styles.css            # Desktop & mobile bottom-sheet styles
│   ├── scene.js              # Canvas world, characters, wandering, camera, minimap
│   ├── app.js                # API client, panels, token gate, PWA registration
│   ├── manifest.webmanifest
│   ├── sw.js                 # App-shell service worker (excludes /api/*)
│   └── icons/                # 192/512/maskable/Apple icons
├── tests/
│   ├── api_check.py          # Stdlib API & token tests
│   ├── visual_check.py       # Playwright rendering, layout, wandering tests
│   └── pwa_check.py          # Service worker & auth gate tests
├── run.cmd / run.ps1
├── launch_desktop.cmd / launch_live.ps1
├── run_mobile.cmd / allow_mobile_firewall.cmd / create_shortcut.cmd
├── requirements.txt
└── README.md
```

---

## Limitations

- Single-user local design (no multi-tenant accounts).
- Client-side wandering positions reset on page reload.
- Full PWA install requires a secure context (`localhost` or HTTPS).
