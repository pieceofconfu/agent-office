# Agent Office Studio — 2.5D Isometric Multi-Agent Pipeline

A modular Python multi-agent office and software engineering pipeline featuring a **2.5D isometric live office visualization** governed by a **Single-Authority Planning Agent**.

<img width="1431" height="840" alt="Agent Office Studio 2.5D isometric visualization" src="https://github.com/user-attachments/assets/edebe9af-f134-4ceb-a25c-f90cd3256e02" />

---

## Pipeline Architecture & Governance Principles

Execution flow: **`Prompt → Planning Agent (Single Authority) → Selected Specialist Agents → Testing & Compliance → (Planning Revision if Deviations Found) → Explanation (When Needed) → Output`**

1. **Single-Authority Planning Agent:** No specialist agent expands scope or self-dispatches work; every stage selection and task brief originates from the Planning Agent.
2. **On-Demand Stage Selection:** The Planning Agent drafts the initial specification and activates only the agents strictly needed for the task, logging explicit rationale for any skipped stages.
3. **Structured Revision Loop on Failures:** When the Test Agent detects a bug or specification deviation, it never patches silently; it reports findings back to the Planning Agent (`test → planlama`), which approves targeted re-runs only for the affected stages (bounded by `max_revisions` to prevent infinite loops).

### Specialist Agent Roles
- **Planning Agent (`planlama`):** Initial specification, stage routing, root-cause triage, and revision approvals.
- **Research Agent (`arastirma`):** Provider-independent live web search and page fetching (`core/web_research.py`) producing sourced reports.
- **Analysis Agent (`cozumleme`):** Architectural decisions and explicit Backend/Frontend interface contracts.
- **Backend Coding (`kodlama_backend`) & Frontend Coding (`kodlama_frontend`):** Contract-bound coding specialists capable of running in parallel.
- **Simplification Agent (`sadelestirme`):** Removes dead code, duplication, and bloat without changing behavior.
- **Test Agent (`test`):** Verifies acceptance criteria and compliance against the initial specification (`PASS` / `FAIL`).
- **Explanation Agent (`aciklama`):** After tests pass (when requested by Planning), summarizes changes, modified files, and key code flow under four concise headings without modifying code or scope.
- **Editor Agent (`editor`):** Standalone text editing and summarization specialist.

---

## Example Workflows

### 1. Full Application: Thermal Label Authoring & Printing App
- **Planning Agent:** Defines thermal printer protocol requirements (ZPL/TSPL/PDF), preview UI, and validation criteria, activating the full chain:
  `arastirma → cozumleme → (kodlama_backend || kodlama_frontend) → sadelestirme → test → aciklama`.
- **Failure & Revision Loop:** If the Test Agent catches an invalid label dimension or printer error-handling gap, it returns a `FAIL` report to Planning; Planning re-runs only `kodlama_backend → sadelestirme → test` instead of repeating research and architecture.
- To watch this revision cycle in demo mode, include `"hata senaryosu"` in your prompt.

### 2. Small UI Fix: Button Color / Copy Update
- **Planning Agent:** Explicitly skips `arastirma`, `cozumleme`, `kodlama_backend`, and `aciklama` with logged rationale, running only `kodlama_frontend → sadelestirme → test`.

---

## Running & Testing

```powershell
python app.py
```

- Opens in the browser at `http://127.0.0.1:8765`.
- With **Chain (Planning Authority)** selected in the bottom bar, submitting a prompt streams animated 3D task cubes from desk to desk across the 2.5D office as each specialist runs.
- For live LLM execution, click **Demo mode (Add API)** in the top bar and provide an **Evren API (`evren_...`)**, Gemini, Anthropic, or OpenAI key.
- Every pipeline run archives all stage outputs alongside `pipeline-ozeti.json` inside `outputs/pipeline-<slug>-<date>/`.

Run the automated test suite:

```powershell
python -m unittest discover -s tests -v
```
