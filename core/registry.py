"""Agent registry and async task dispatcher for the virtual office."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

from .base_agent import BaseAgent
from .llm_client import AsyncLLMClient
from .models import utc_now_iso

BroadcastCallback = Callable[[dict[str, Any]], Awaitable[None]]


class AgentRegistry:
    """Owns registered agents, schedules background tasks, and broadcasts office events."""

    def __init__(self, llm_client: AsyncLLMClient) -> None:
        self.llm_client = llm_client
        self._agents: dict[str, BaseAgent] = {}
        self._subscribers: set[BroadcastCallback] = set()
        self._tasks: set[asyncio.Task[Any]] = set()

    def register(self, agent: BaseAgent) -> None:
        if agent.agent_id in self._agents:
            raise ValueError(f"Ajan zaten kayıtlı: {agent.agent_id}")
        agent.subscribe(self.broadcast)
        self._agents[agent.agent_id] = agent

    def get(self, agent_id: str) -> BaseAgent:
        if agent_id not in self._agents:
            raise KeyError(f"Bilinmeyen ajan: {agent_id}")
        return self._agents[agent_id]

    def list_snapshots(self) -> list[dict[str, Any]]:
        return [agent.snapshot().to_dict() for agent in self._agents.values()]

    def subscribe(self, callback: BroadcastCallback) -> None:
        self._subscribers.add(callback)

    def unsubscribe(self, callback: BroadcastCallback) -> None:
        self._subscribers.discard(callback)

    async def broadcast(self, event: dict[str, Any]) -> None:
        for subscriber in list(self._subscribers):
            try:
                await subscriber(event)
            except Exception:
                self._subscribers.discard(subscriber)

    def office_state(self) -> dict[str, Any]:
        return {
            "type": "office_state",
            "agents": self.list_snapshots(),
            "llm": self.llm_client.config.public_summary(),
            "timestamp": utc_now_iso(),
        }

    def dispatch_one(self, agent_id: str, prompt: str) -> asyncio.Task[str]:
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Boş prompt gönderilemez.")

        agent = self.get(agent_id)
        if agent.is_busy:
            raise RuntimeError(f"{agent.name} şu an başka bir görev üzerinde çalışıyor.")

        task = asyncio.create_task(self._run_with_dispatch_event(agent, clean_prompt))
        self._track_task(task)
        return task

    def dispatch_all(self, prompt: str) -> list[str]:
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Boş prompt gönderilemez.")

        started_ids: list[str] = []
        for agent in self._agents.values():
            if agent.is_busy:
                continue
            task = asyncio.create_task(self._run_with_dispatch_event(agent, clean_prompt))
            self._track_task(task)
            started_ids.append(agent.agent_id)

        if not started_ids:
            raise RuntimeError("Tüm ajanlar şu an meşgul; lütfen birinin bitmesini bekle.")
        return started_ids

    async def _run_with_dispatch_event(self, agent: BaseAgent, prompt: str) -> str:
        await self.broadcast(
            {
                "type": "dispatch_pulse",
                "agent_id": agent.agent_id,
                "prompt_preview": prompt[:90],
                "timestamp": utc_now_iso(),
            }
        )
        return await agent.execute(prompt)

    def _track_task(self, task: asyncio.Task[Any]) -> None:
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def wait_all(self) -> None:
        if not self._tasks:
            return
        await asyncio.gather(*list(self._tasks), return_exceptions=True)
