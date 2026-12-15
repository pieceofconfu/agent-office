"""Ajan Ofisi - ortak ajan soyutlamasi."""
from __future__ import annotations

import asyncio
import re
import threading
from abc import ABC, abstractmethod
from collections import deque
from datetime import datetime
from enum import Enum
from pathlib import Path


class AgentStatus(str, Enum):
    IDLE = "idle"
    QUEUED = "queued"
    THINKING = "thinking"
    TOOL = "tool"
    DONE = "done"
    ERROR = "error"


STATUS_META = {
    AgentStatus.IDLE: {"label": "Boşta", "color": "#64748b"},
    AgentStatus.QUEUED: {"label": "Bekliyor", "color": "#f59e0b"},
    AgentStatus.THINKING: {"label": "Düşünüyor", "color": "#38bdf8"},
    AgentStatus.TOOL: {"label": "Araç çalıştırıyor", "color": "#a78bfa"},
    AgentStatus.DONE: {"label": "Tamamladı", "color": "#22c55e"},
    AgentStatus.ERROR: {"label": "Hata", "color": "#ef4444"},
}


def now_str() -> str:
    return datetime.now().strftime("%H:%M:%S")


def slugify(text: str, limit: int = 50) -> str:
    text = text.lower().translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:limit] or "gorev"


class BaseAgent(ABC):
    """Tum ajanlar bu arayuzu uygular.

    Alt sinif en az: id, name, role ve run_live/run_demo tanimlar.
    Ajan kendi durumunu tutar; HTTP thread'i snapshot() ile okur.
    """

    id: str = ""
    name: str = ""
    role: str = ""
    avatar: str = "🤖"
    color: str = "#38bdf8"
    allowed_tools: list[str] = []
    system_prompt: str = ""

    def __init__(self, workspace: Path, live: bool):
        if not self.id:
            raise ValueError("Ajan sinifinda 'id' tanimli olmali")
        self.workspace = Path(workspace)
        self.live = live
        self.queue: asyncio.Queue[str] = asyncio.Queue()
        self.status = AgentStatus.IDLE
        self.last_prompt = ""
        self.output = ""
        self.tool_calls: deque[dict] = deque(maxlen=80)
        self.logs: deque[dict] = deque(maxlen=250)
        self.cost: float | None = None
        self.session_id: str | None = None
        self.busy = False
        self._lock = threading.RLock()
        self._worker_task: asyncio.Task | None = None

    # ---------------------------------------------------------------- state
    def log(self, text: str, level: str = "info") -> None:
        with self._lock:
            self.logs.append({"ts": now_str(), "level": level, "text": text})

    def set_status(self, status: AgentStatus, note: str | None = None) -> None:
        with self._lock:
            self.status = status
            if note:
                self.logs.append({"ts": now_str(), "level": "status", "text": note})

    def record_tool(self, name: str, detail: str) -> None:
        with self._lock:
            self.tool_calls.append({"ts": now_str(), "name": name, "detail": detail})

    def snapshot(self) -> dict:
        with self._lock:
            meta = STATUS_META[self.status]
            activity = self.logs[-1]["text"] if self.logs else meta["label"]
            return {
                "id": self.id,
                "name": self.name,
                "role": self.role,
                "avatar": self.avatar,
                "color": self.color,
                "status": self.status.value,
                "status_label": meta["label"],
                "status_color": meta["color"],
                "busy": self.busy,
                "queue": self.queue.qsize(),
                "activity": activity[:160],
                "last_prompt": self.last_prompt,
                "output": self.output,
                "cost": self.cost,
                "session_id": self.session_id,
                "tool_calls": list(self.tool_calls),
                "logs": list(self.logs),
                "allowed_tools": list(self.allowed_tools),
            }

    def clear(self) -> None:
        with self._lock:
            self.logs.clear()
            self.tool_calls.clear()
            if not self.busy:
                self.status = AgentStatus.IDLE
                self.output = ""
                self.last_prompt = ""

    # --------------------------------------------------------------- async
    async def enqueue(self, prompt: str) -> None:
        with self._lock:
            pending = self.busy or self.queue.qsize() > 0
        if pending:
            self.log("Yeni görev sıraya alındı", "queue")
            self.set_status(AgentStatus.QUEUED, "Sırada bekliyor")
        await self.queue.put(prompt)

    async def worker(self) -> None:
        while True:
            prompt = await self.queue.get()
            try:
                await self.run_prompt(prompt)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # ajan hatasi UI'ya tasinir
                self.log(f"{type(exc).__name__}: {exc}", "error")
                self.set_status(AgentStatus.ERROR, "Görev başarısız")
            finally:
                with self._lock:
                    self.busy = False
                self.queue.task_done()
                if self.queue.qsize() > 0 and self.status is not AgentStatus.ERROR:
                    self.set_status(AgentStatus.QUEUED, "Sıradaki görev hazır")

    async def run_prompt(self, prompt: str) -> None:
        with self._lock:
            self.busy = True
            self.last_prompt = prompt
            self.output = ""
            self.tool_calls.clear()
        self.set_status(AgentStatus.THINKING, "Görev alındı, planlanıyor")
        self.log(f"Prompt: {prompt[:220]}", "prompt")
        if self.live:
            await self.run_live(prompt)
        else:
            await self.run_demo(prompt)
        if self.status not in (AgentStatus.ERROR, AgentStatus.DONE):
            self.set_status(AgentStatus.DONE, "Görev tamamlandı")

    # ----------------------------------------------------- implementation
    @abstractmethod
    async def run_live(self, prompt: str) -> None:
        """Gercek model/SDK calistirmasi."""

    @abstractmethod
    async def run_demo(self, prompt: str) -> None:
        """API anahtari yokken arayuzu test etmek icin simulasyon."""
