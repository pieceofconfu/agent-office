"""Core domain models for Ajan Ofisi Studio."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class AgentStatus(str, Enum):
    """Lifecycle states visualized in the office."""

    IDLE = "idle"
    THINKING = "thinking"
    TOOL = "tool"
    DONE = "done"
    ERROR = "error"


STATUS_LABELS: dict[AgentStatus, str] = {
    AgentStatus.IDLE: "Boşta / Bekliyor",
    AgentStatus.THINKING: "Düşünüyor / Planlıyor",
    AgentStatus.TOOL: "Araç Çalıştırıyor",
    AgentStatus.DONE: "Tamamladı",
    AgentStatus.ERROR: "Hata",
}


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 seconds format."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class LogEntry:
    """Single immutable log record produced by an agent."""

    timestamp: str
    level: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "level": self.level,
            "message": self.message,
        }


@dataclass(frozen=True)
class ToolCallRecord:
    """Record of an agent tool invocation."""

    timestamp: str
    tool_name: str
    detail: str
    status: str = "completed"

    def to_dict(self) -> dict[str, str]:
        return {
            "timestamp": self.timestamp,
            "tool_name": self.tool_name,
            "detail": self.detail,
            "status": self.status,
        }


@dataclass(frozen=True)
class AgentSnapshot:
    """Serializable view of an agent's current state for UI clients."""

    agent_id: str
    name: str
    role: str
    specialty: str
    accent_color: str
    desk_label: str
    status: str
    status_label: str
    status_detail: str
    last_prompt: str
    output: str
    run_count: int
    logs: list[dict[str, str]] = field(default_factory=list)
    tool_calls: list[dict[str, str]] = field(default_factory=list)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "role": self.role,
            "specialty": self.specialty,
            "accent_color": self.accent_color,
            "desk_label": self.desk_label,
            "status": self.status,
            "status_label": self.status_label,
            "status_detail": self.status_detail,
            "last_prompt": self.last_prompt,
            "output": self.output,
            "run_count": self.run_count,
            "logs": self.logs,
            "tool_calls": self.tool_calls,
            "updated_at": self.updated_at,
        }
