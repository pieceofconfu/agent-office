"""Domain models and parsers for the Planning-led multi-agent pipeline."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .models import utc_now_iso

PIPELINE_STAGE_ORDER: tuple[str, ...] = (
    "arastirma",
    "cozumleme",
    "kodlama_backend",
    "kodlama_frontend",
    "sadelestirme",
    "test",
    "aciklama",
)

STAGE_LABELS: dict[str, str] = {
    "planlama": "Planlama (Tek Otorite)",
    "arastirma": "Araştırma",
    "cozumleme": "Çözümleme",
    "kodlama_backend": "Backend Kodlama",
    "kodlama_frontend": "Frontend Kodlama",
    "sadelestirme": "Sadeleştirme",
    "test": "Test & Uyum",
    "aciklama": "Açıklama",
}


@dataclass(frozen=True)
class PipelinePlan:
    """Initial authoritative plan and stage selection produced by PlanlamaAgent."""

    title: str
    requirement_doc: str
    selected_stages: list[str]
    skipped_stages: dict[str, str] = field(default_factory=dict)
    stage_instructions: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "requirement_doc": self.requirement_doc,
            "selected_stages": list(self.selected_stages),
            "skipped_stages": dict(self.skipped_stages),
            "stage_instructions": dict(self.stage_instructions),
        }


@dataclass(frozen=True)
class TestVerdict:
    """Structured outcome from TestAgent verifying alignment against initial spec."""

    passed: bool
    summary: str
    issues: list[str] = field(default_factory=list)
    raw_report: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "summary": self.summary,
            "issues": list(self.issues),
            "raw_report": self.raw_report,
        }


@dataclass(frozen=True)
class RevisionDecision:
    """Authoritative revision order issued by PlanlamaAgent after a reported deviation."""

    root_cause: str
    action_summary: str
    rerun_stages: list[str]
    stage_instructions: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_cause": self.root_cause,
            "action_summary": self.action_summary,
            "rerun_stages": list(self.rerun_stages),
            "stage_instructions": dict(self.stage_instructions),
        }


@dataclass(frozen=True)
class HandoffRecord:
    """Auditable handoff event between two agents in the pipeline."""

    timestamp: str
    from_agent: str
    to_agent: str
    reason: str
    artifact: str = ""

    def to_dict(self) -> dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "reason": self.reason,
            "artifact": self.artifact,
        }


@dataclass
class PipelineRunSnapshot:
    """Live serializable state of the active or most recent pipeline run."""

    run_id: str
    prompt: str
    status: str = "idle"  # idle | running | completed | failed
    current_stage: str = ""
    revision_count: int = 0
    max_revisions: int = 2
    plan: PipelinePlan | None = None
    stage_statuses: dict[str, str] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)
    handoffs: list[HandoffRecord] = field(default_factory=list)
    revision_history: list[dict[str, Any]] = field(default_factory=list)
    output_dir: str = ""
    final_summary: str = ""
    started_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "prompt": self.prompt,
            "status": self.status,
            "current_stage": self.current_stage,
            "revision_count": self.revision_count,
            "max_revisions": self.max_revisions,
            "plan": self.plan.to_dict() if self.plan else None,
            "stage_statuses": dict(self.stage_statuses),
            "stage_labels": dict(STAGE_LABELS),
            "outputs": dict(self.outputs),
            "handoffs": [h.to_dict() for h in self.handoffs],
            "revision_history": list(self.revision_history),
            "output_dir": self.output_dir,
            "final_summary": self.final_summary,
            "started_at": self.started_at,
            "updated_at": self.updated_at,
        }


def extract_json_block(text: str) -> dict[str, Any] | None:
    """Extract the first valid JSON object from raw or fenced LLM text."""
    if not text or not text.strip():
        return None

    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S | re.I)
    candidates = [fenced.group(1)] if fenced else []

    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        candidates.append(text[first_brace : last_brace + 1])

    for raw in candidates:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    return None


def normalize_stage_list(stages: list[str]) -> list[str]:
    """Keep only valid pipeline stages in canonical execution order."""
    wanted = {str(s).strip().lower() for s in stages}
    return [stage for stage in PIPELINE_STAGE_ORDER if stage in wanted]


def parse_test_verdict(report_text: str) -> TestVerdict:
    """Parse structured JSON or verdict markers from TestAgent output."""
    data = extract_json_block(report_text)
    if data and "passed" in data:
        passed = bool(data.get("passed"))
        summary = str(data.get("summary") or ("Doğrulama başarılı." if passed else "Uyumsuzluk bulundu."))
        raw_issues = data.get("issues") or []
        issues = [str(item).strip() for item in raw_issues if str(item).strip()]
        return TestVerdict(passed=passed, summary=summary, issues=issues, raw_report=report_text)

    upper = report_text.upper()
    failed = "DURUM: FAIL" in upper or "SONUÇ: BAŞARISIZ" in upper or "VERDICT: FAIL" in upper
    issues: list[str] = []
    if failed:
        for line in report_text.splitlines():
            clean = line.strip()
            if clean.startswith(("-", "*")) and len(clean) > 3:
                issues.append(clean.lstrip("-* ").strip())
    return TestVerdict(
        passed=not failed,
        summary="İlk dokümantasyona uyumsuz noktalar tespit edildi." if failed else "Tüm kontroller geçti.",
        issues=issues[:6],
        raw_report=report_text,
    )
