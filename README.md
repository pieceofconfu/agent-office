# Agent Office

A local Python multi-agent control dashboard that visualizes and manages autonomous AI agents inside a **virtual office scene**. Submit prompts directly from the web UI and monitor each agent's live state (Idle / Queued / Thinking / Tool Call / Done / Error), tool invocations, logs, and generated outputs in real time.

<img width="1914" height="902" alt="Agent Office dashboard screenshot" src="https://github.com/user-attachments/assets/8c32712c-9562-42c4-adbe-ba8de5abbb74" />

---

## Architecture

```text
Browser (ui/index.html)
   │  GET /api/state  (600 ms polling)
   │  POST /api/prompt, /api/clear
   ▼
agent_office.py  — stdlib ThreadingHTTPServer + JSON API
   │  run_coroutine_threadsafe
   ▼
office.py        — agent registry, task routing, state snapshots
   │
   ▼
agents/base.py   — BaseAgent (status, queue, worker, thread-safe snapshot)
agents/*.py      — ResearchAgent (Claude Agent SDK), PlanningAgent, EditorAgent
```

- **Decoupled UI & Agent Layer:** Agents run purely in Python while the browser consumes JSON snapshots.
- **Asynchronous Execution:** Each agent owns an `asyncio.Queue` and persistent worker task. The HTTP thread dispatches work via `run_coroutine_threadsafe` so the interface never freezes.
- **Thread Safety:** Agent state is guarded by an `RLock`; HTTP endpoints read consistent `snapshot()` copies.
- **Per-Agent Queuing:** Prompts submitted to a busy agent enter the `Queued` state and execute sequentially.

### Why a Local Web Interface?

Stdlib `ThreadingHTTPServer` paired with a single self-contained HTML/CSS/JS view delivers an animated office layout, live status cards, and scrolling logs with zero heavyweight desktop GUI dependencies (such as PySide6 wheel issues or manual widget rendering in Pygame). All agent orchestration remains 100% Python.

---

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## Running

```powershell
python agent_office.py --open
# or
python agent_office.py --port 8765
```

Then open `http://127.0.0.1:8765/`.

| Flag | Description |
| :--- | :--- |
| `--port` | Local server port (default `8765`) |
| `--mode auto` | Live mode when `ANTHROPIC_API_KEY` is set; otherwise demo mode |
| `--mode demo` | Offline simulated run without network calls |
| `--mode live` | Real execution via the Claude Agent SDK |
| `--open` | Automatically opens the browser |

### Live Mode

Using the included launcher (handles venv + credential verification):

```powershell
.\run_live.ps1 --open
```

Or directly:

```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
python agent_office.py --mode live --open
```

In live mode:
- **`ResearchAgent`** uses local MCP web tools (`mcp__web__search`, `mcp__web__fetch`) and `Write` to generate sourced Markdown reports under `workspace/reports/`.
- **`PlanningAgent`** reads a report via `Read` and generates a step-by-step action plan under `workspace/outputs/plan-*.md` (optionally `.docx` via `python-docx`).
- **`EditorAgent`** edits and polishes text without external tool calls under `workspace/outputs/`.

If the SDK is missing or credentials are invalid, the agent card transitions to **Error** and displays the diagnostic cause in its log panel.

#### Demo-to-Live Checklist

1. **API Key:** Create an `sk-ant-...` key from the Anthropic Console → API Keys.
2. **Export in the same PowerShell session** (never hardcode keys):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   $env:ANTHROPIC_API_KEY = "sk-ant-..."
   python agent_office.py --mode live --open
   ```
   `--mode auto` detects `ANTHROPIC_API_KEY` automatically; `--mode demo` forces simulation even when a key is present.
3. Verify the top-bar badge reads **LIVE** (`CANLI`).
4. Smoke-test with a small prompt and verify outputs in `workspace/reports/` and `workspace/outputs/`.
5. If `CLINotFoundError` appears, verify `claude --version` or install via `irm https://claude.ai/install.ps1 | iex`.
6. **Turn & Model Controls:** Default turn limits are 40 (Research), 24 (Planning), and 6 (Editor). Override the model with `$env:AGENT_OFFICE_MODEL = "<model-id>"`.

#### Custom Anthropic-Compatible Gateways

If `ANTHROPIC_AUTH_TOKEN` and `ANTHROPIC_BASE_URL` are set, force live mode explicitly (since `--mode auto` checks only `ANTHROPIC_API_KEY`):

```powershell
python agent_office.py --mode live --open
```

Because `ResearchAgent` uses **local MCP web tools** (`agents/web_tools.py`) rather than server-side web tools, real web research works even through custom gateways. Set `$env:AGENT_OFFICE_MODEL` if the gateway exposes a custom model ID.

#### Local Web MCP Tools

- `mcp__web__search`: DuckDuckGo HTML search (with lite fallback) returning titles, URLs, and snippets.
- `mcp__web__fetch`: Downloads pages and extracts clean text (1.5 MB / 15 s limits).
- 25-URL in-memory fetch cache with HTTP/HTTPS-only validation and private IP blocking.
- Sites returning 403, JS-only SPAs, or PDFs are reported transparently as inaccessible in the agent's report.

#### Tuning Turn Limits

```powershell
$env:AGENT_OFFICE_MODEL = "deepseek-v4.1-flash"
$env:AGENT_OFFICE_RESEARCH_MAX_TURNS = "8"
$env:AGENT_OFFICE_PLANNING_MAX_TURNS = "8"
$env:AGENT_OFFICE_EDITOR_MAX_TURNS = "6"
```

---

## Interface

- **Office Floor:** Each agent is rendered as a desk card with avatar, name, role, live status badge, queue count, and activity bubble. Active agents glow and the selected desk is highlighted.
- **Inspector Side Panel:** Displays the selected agent's latest prompt, tool calls, color-coded logs, output preview, and a **Clear panel** button.
- **Prompt Bar:** Write a task, target one agent or **Send to all**, and submit via the button or `Ctrl+Enter`.

---

## Adding a Custom Agent

1. Create a module under `agents/`, e.g., `agents/reminder_agent.py`:

   ```python
   import asyncio
   from .base import AgentStatus, BaseAgent

   class ReminderAgent(BaseAgent):
       id = "reminder"
       name = "Reminder Agent"
       role = "Task and deadline reminders"
       avatar = "⏰"
       color = "#22c55e"
       allowed_tools: list[str] = []

       async def run_live(self, prompt: str) -> None:
           self.output = f"Live reminder: {prompt}"
           self.set_status(AgentStatus.DONE, "Reminder ready")

       async def run_demo(self, prompt: str) -> None:
           self.set_status(AgentStatus.THINKING, "Planning")
           self.log("Extracting date expression", "status")
           await asyncio.sleep(0.8)
           self.output = f"Demo reminder: {prompt}"
           self.set_status(AgentStatus.DONE, "Ready")
   ```

2. Register it in `agents/__init__.py` inside `build_agents()`.
3. Restart the app — its desk card, routing option, and inspector panel appear automatically.

---

## Local HTTP API

| Endpoint | Request Body | Response |
| :--- | :--- | :--- |
| `GET /api/state` | — | `{mode, agents:[...]}` |
| `POST /api/prompt` | `{"agent_id":"research","prompt":"..."}` (or `"all"`) | `{"ok":true,"queued":[...]}` |
| `POST /api/clear` | `{"agent_id":"research"}` | `{"ok":true,"cleared":[...]}` |

---

## Project Layout

```text
agent-office/
├── agent_office.py       # Entry point: asyncio loop + HTTP server
├── office.py             # Agent registry, routing, snapshots
├── run_live.ps1          # Live mode launcher (venv + credential check)
├── agents/
│   ├── __init__.py       # Agent registration list
│   ├── base.py           # BaseAgent, AgentStatus, worker/queue
│   ├── web_tools.py      # Local search + fetch MCP server
│   ├── research_agent.py # Web research + sourced reports (Agent SDK)
│   ├── planning.py       # Step-by-step action plans (+ optional .docx)
│   └── editor_agent.py   # Text editing & summarization agent
├── ui/index.html         # Office scene & inspector panels
├── requirements.txt
└── workspace/            # reports/ and outputs/ (created at runtime)
```

---

## Troubleshooting

| Symptom | Cause / Fix |
| :--- | :--- |
| `No module named 'claude_agent_sdk'` | Started with system Python instead of the project venv. Run `.\.venv\Scripts\python.exe agent_office.py --mode live --open`. |
| Badge shows `DEMO` | Not launched with `--mode live` (auto mode checks only `ANTHROPIC_API_KEY`). |
| `CLINotFoundError` | Claude Code CLI is missing from PATH; check `claude --version`. |
| `Not logged in · Please run /login` | Credentials not passed to CLI; export `ANTHROPIC_API_KEY` or `ANTHROPIC_AUTH_TOKEN` + `ANTHROPIC_BASE_URL`. |
| `401` / Auth error | Invalid API key or gateway token. |
| Research loops on `403` | Lower `AGENT_OFFICE_RESEARCH_MAX_TURNS` so the agent moves on to alternate sources quickly. |

---

## Notes & Limits (MVP)

- Binds strictly to `127.0.0.1` with no authentication; do not expose directly to the public internet.
- Logs are kept in memory (last 250 lines) and reset on restart; generated files persist under `workspace/`.
- Live agent sessions persist via `session_id` (`resume`) across follow-up prompts; session cost is displayed when reported by the Agent SDK.
