"""Ajan ofisi: kayıt defteri, görev yönlendirme ve durum anlık görüntüsü."""
from __future__ import annotations

import asyncio
from pathlib import Path

from agents import BaseAgent, build_agents


class Office:
    def __init__(self, workspace: Path, live: bool):
        self.workspace = Path(workspace)
        self.live = live
        self.agents: dict[str, BaseAgent] = {
            agent.id: agent for agent in build_agents(self.workspace, live)
        }
        self.loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop

    async def start(self) -> None:
        for agent in self.agents.values():
            agent._worker_task = asyncio.create_task(
                agent.worker(), name=f"agent-{agent.id}"
            )
        await asyncio.sleep(0)

    async def shutdown(self) -> None:
        tasks = [
            agent._worker_task for agent in self.agents.values()
            if agent._worker_task is not None
        ]
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    def submit(self, agent_id: str, prompt: str) -> list[str]:
        """HTTP thread'inden cagrilir; isleri asyncio dongusune birakir."""
        if self.loop is None:
            raise RuntimeError("Asyncio dongusu baglanmamis")
        if agent_id == "all":
            targets = list(self.agents.values())
        elif agent_id in self.agents:
            targets = [self.agents[agent_id]]
        else:
            raise KeyError(agent_id)
        for agent in targets:
            asyncio.run_coroutine_threadsafe(agent.enqueue(prompt), self.loop)
        return [agent.id for agent in targets]

    def clear(self, agent_id: str) -> list[str]:
        if agent_id == "all":
            targets = list(self.agents.values())
        elif agent_id in self.agents:
            targets = [self.agents[agent_id]]
        else:
            raise KeyError(agent_id)
        for agent in targets:
            agent.clear()
        return [agent.id for agent in targets]

    def snapshot(self) -> dict:
        return {
            "mode": "live" if self.live else "demo",
            "agents": [agent.snapshot() for agent in self.agents.values()],
        }
