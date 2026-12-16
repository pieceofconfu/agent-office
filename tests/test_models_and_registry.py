"""Unit tests for BaseAgent lifecycle, AgentRegistry, and edge/error cases."""
from __future__ import annotations

import asyncio
import unittest

from core.base_agent import BaseAgent
from core.llm_client import AsyncLLMClient, LLMConfig
from core.models import AgentStatus
from core.registry import AgentRegistry


class StubFastAgent(BaseAgent):
    agent_id = "stub-fast"
    name = "Hızlı Ajan"
    role = "Test"
    specialty = "Hızlı yanıt"

    async def run_live(self, prompt: str) -> str:
        return f"live:{prompt}"

    async def run_demo(self, prompt: str) -> str:
        await self.record_tool_call("stub_tool", prompt)
        await asyncio.sleep(0.02)
        return f"demo:{prompt}"


class StubFailingAgent(BaseAgent):
    agent_id = "stub-fail"
    name = "Hatalı Ajan"
    role = "Hata testi"
    specialty = "Hata fırlatır"

    async def run_live(self, prompt: str) -> str:
        raise RuntimeError("canlı hata")

    async def run_demo(self, prompt: str) -> str:
        await asyncio.sleep(0.01)
        raise RuntimeError("beklenen hata")


class MissingIdAgent(BaseAgent):
    async def run_live(self, prompt: str) -> str:
        return prompt

    async def run_demo(self, prompt: str) -> str:
        return prompt


class TestModelsAndRegistry(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.llm = AsyncLLMClient(LLMConfig(provider="demo"))
        self.registry = AgentRegistry(self.llm)
        self.fast = StubFastAgent(self.llm)
        self.failing = StubFailingAgent(self.llm)
        self.registry.register(self.fast)
        self.registry.register(self.failing)

    def test_missing_agent_id_rejected(self) -> None:
        with self.assertRaises(ValueError):
            MissingIdAgent(self.llm)

    def test_duplicate_registration_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.registry.register(StubFastAgent(self.llm))

    def test_unknown_agent_lookup_raises(self) -> None:
        with self.assertRaises(KeyError):
            self.registry.get("nonexistent")

    async def test_empty_prompt_rejected(self) -> None:
        with self.assertRaises(ValueError):
            await self.fast.execute("   ")
        with self.assertRaises(ValueError):
            self.registry.dispatch_one("stub-fast", "")
        with self.assertRaises(ValueError):
            self.registry.dispatch_all("   ")

    async def test_single_dispatch_lifecycle_and_events(self) -> None:
        events: list[dict] = []

        async def collect(evt: dict) -> None:
            events.append(evt)

        self.registry.subscribe(collect)
        task = self.registry.dispatch_one("stub-fast", "Merhaba ofis")
        result = await task

        self.assertEqual(result, "demo:Merhaba ofis")
        snap = self.fast.snapshot()
        self.assertEqual(snap.status, AgentStatus.DONE.value)
        self.assertEqual(snap.run_count, 1)
        self.assertEqual(snap.last_prompt, "Merhaba ofis")
        self.assertEqual(len(snap.tool_calls), 1)
        self.assertTrue(any(e["type"] == "dispatch_pulse" for e in events))
        self.assertTrue(any(e["type"] == "agent_updated" for e in events))

    async def test_error_state_recorded_cleanly(self) -> None:
        task = self.registry.dispatch_one("stub-fail", "patla")
        output = await task

        self.assertIn("beklenen hata", output)
        snap = self.failing.snapshot()
        self.assertEqual(snap.status, AgentStatus.ERROR.value)
        self.assertIn("beklenen hata", snap.status_detail)

        await self.failing.reset()
        self.assertEqual(self.failing.snapshot().status, AgentStatus.IDLE.value)

    async def test_broadcast_dispatch_all_agents(self) -> None:
        started = self.registry.dispatch_all("Herkese görev")
        self.assertEqual(set(started), {"stub-fast", "stub-fail"})
        await self.registry.wait_all()

        self.assertEqual(self.fast.snapshot().status, AgentStatus.DONE.value)
        self.assertEqual(self.failing.snapshot().status, AgentStatus.ERROR.value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
