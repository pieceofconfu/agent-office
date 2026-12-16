"""Base agent abstraction with async execution, logging, and state notifications."""
from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Awaitable, Callable
from typing import Any

from .llm_client import AsyncLLMClient
from .models import (
    STATUS_LABELS,
    AgentSnapshot,
    AgentStatus,
    LogEntry,
    ToolCallRecord,
    utc_now_iso,
)

EventCallback = Callable[[dict[str, Any]], Awaitable[None]]


class BaseAgent(ABC):
    """Common contract for every agent seated in the virtual office."""

    agent_id: str = ""
    name: str = ""
    role: str = ""
    specialty: str = ""
    accent_color: str = "#2B5F56"
    desk_label: str = "Masa"
    system_prompt: str = ""

    def __init__(self, llm_client: AsyncLLMClient, max_logs: int = 80) -> None:
        if not self.agent_id:
            raise ValueError(f"{type(self).__name__} must define a non-empty agent_id.")
        self.llm_client = llm_client
        self._status: AgentStatus = AgentStatus.IDLE
        self._status_detail: str = "Görev bekleniyor"
        self._last_prompt: str = ""
        self._output: str = ""
        self._run_count: int = 0
        self._logs: deque[LogEntry] = deque(maxlen=max_logs)
        self._tool_calls: deque[ToolCallRecord] = deque(maxlen=40)
        self._updated_at: str = utc_now_iso()
        self._lock = asyncio.Lock()
        self._listeners: list[EventCallback] = []

    def subscribe(self, callback: EventCallback) -> None:
        self._listeners.append(callback)

    @property
    def is_busy(self) -> bool:
        return self._status in (AgentStatus.THINKING, AgentStatus.TOOL)

    def snapshot(self) -> AgentSnapshot:
        return AgentSnapshot(
            agent_id=self.agent_id,
            name=self.name,
            role=self.role,
            specialty=self.specialty,
            accent_color=self.accent_color,
            desk_label=self.desk_label,
            status=self._status.value,
            status_label=STATUS_LABELS[self._status],
            status_detail=self._status_detail,
            last_prompt=self._last_prompt,
            output=self._output,
            run_count=self._run_count,
            logs=[entry.to_dict() for entry in self._logs],
            tool_calls=[call.to_dict() for call in self._tool_calls],
            updated_at=self._updated_at,
        )

    async def _emit(self, event_type: str, extra: dict[str, Any] | None = None) -> None:
        payload: dict[str, Any] = {
            "type": event_type,
            "agent": self.snapshot().to_dict(),
        }
        if extra:
            payload.update(extra)
        for listener in list(self._listeners):
            await listener(payload)

    async def set_status(self, status: AgentStatus, detail: str = "") -> None:
        self._status = status
        self._status_detail = detail or STATUS_LABELS[status]
        self._updated_at = utc_now_iso()
        await self._emit("agent_updated")

    async def log(self, message: str, level: str = "info") -> None:
        entry = LogEntry(timestamp=utc_now_iso(), level=level, message=message)
        self._logs.append(entry)
        self._updated_at = entry.timestamp
        await self._emit("agent_updated")

    async def record_tool_call(
        self,
        tool_name: str,
        detail: str,
        status: str = "running",
    ) -> None:
        record = ToolCallRecord(
            timestamp=utc_now_iso(),
            tool_name=tool_name,
            detail=detail,
            status=status,
        )
        self._tool_calls.append(record)
        self._status = AgentStatus.TOOL
        self._status_detail = f"{tool_name}: {detail[:72]}"
        self._updated_at = record.timestamp
        await self.log(f"Araç çağrısı → {tool_name} ({detail})", level="tool")

    async def reset(self) -> None:
        if self.is_busy:
            raise RuntimeError(f"{self.name} şu an çalışıyor; sıfırlanamaz.")
        self._status = AgentStatus.IDLE
        self._status_detail = "Görev bekleniyor"
        self._updated_at = utc_now_iso()
        await self._emit("agent_updated")

    async def execute(self, prompt: str) -> str:
        """Run a prompt asynchronously with guard clauses and guaranteed state updates."""
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Boş prompt gönderilemez.")

        if self._lock.locked():
            raise RuntimeError(f"{self.name} zaten bir görevi işliyor.")

        async with self._lock:
            self._last_prompt = clean_prompt
            self._output = ""
            self._run_count += 1
            await self.set_status(AgentStatus.THINKING, "Görev alındı, planlanıyor")
            await self.log(f"Yeni prompt alındı: {clean_prompt[:140]}", level="prompt")

            try:
                if self.llm_client.config.is_live:
                    result = await self.run_live(clean_prompt)
                else:
                    result = await self.run_demo(clean_prompt)
            except Exception as exc:
                self._output = f"Hata oluştu: {exc}"
                await self.log(f"Görev başarısız: {exc}", level="error")
                await self.set_status(AgentStatus.ERROR, str(exc)[:100])
                return self._output

            self._output = result.strip()
            await self.log("Çıktı üretildi ve kaydedildi.", level="success")
            await self.set_status(AgentStatus.DONE, "Görev tamamlandı")
            return self._output

    @abstractmethod
    async def run_live(self, prompt: str) -> str:
        """Execute task using the configured live LLM provider."""

    @abstractmethod
    async def run_demo(self, prompt: str) -> str:
        """Execute deterministic realistic simulation when no API key is configured."""
