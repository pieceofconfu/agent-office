"""Integration tests for aiohttp REST endpoints and WebSocket live stream."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from aiohttp.test_utils import AioHTTPTestCase

from agents import register_default_agents
from core.llm_client import AsyncLLMClient, LLMConfig
from core.pipeline import PipelineOrchestrator
from core.registry import AgentRegistry
from core.server import create_app


class TestOfficeServer(AioHTTPTestCase):
    async def get_application(self):
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.llm = AsyncLLMClient(LLMConfig(provider="demo"))
        self.registry = AgentRegistry(self.llm)
        register_default_agents(self.registry, self.llm)
        self.orchestrator = PipelineOrchestrator(
            self.registry,
            outputs_root=Path(self._tmp_dir.name) / "outputs",
        )
        return create_app(
            self.registry,
            env_path=Path(self._tmp_dir.name) / ".env",
            orchestrator=self.orchestrator,
        )

    async def tearDownAsync(self) -> None:
        await self.registry.wait_all()
        await self.orchestrator.wait_current()
        await super().tearDownAsync()
        self._tmp_dir.cleanup()

    async def test_index_and_state_endpoints(self) -> None:
        resp = await self.client.get("/")
        self.assertEqual(resp.status, 200)
        html = await resp.text()
        self.assertIn("Ajan Ofisi", html)
        self.assertIn("2.5D İzometrik Atölye", html)

        js_resp = await self.client.get("/static/app.js")
        self.assertEqual(js_resp.status, 200)
        js_text = await js_resp.text()
        self.assertIn("drawIsoBox", js_text)
        self.assertIn("drawIsometricCharacter", js_text)

        css_resp = await self.client.get("/static/styles.css")
        self.assertEqual(css_resp.status, 200)

        state_resp = await self.client.get("/api/state")
        self.assertEqual(state_resp.status, 200)
        data = await state_resp.json()
        ids = {a["agent_id"] for a in data["agents"]}
        self.assertEqual(
            ids,
            {
                "planlama",
                "arastirma",
                "cozumleme",
                "kodlama_backend",
                "kodlama_frontend",
                "sadelestirme",
                "test",
                "aciklama",
                "editor",
            },
        )
        self.assertEqual(data["llm"]["mode"], "demo")

    async def test_dispatch_validation_and_unknown_target(self) -> None:
        bad_empty = await self.client.post("/api/dispatch", json={"target": "editor", "prompt": "  "})
        self.assertEqual(bad_empty.status, 400)

        bad_target = await self.client.post(
            "/api/dispatch", json={"target": "does-not-exist", "prompt": "test"}
        )
        self.assertEqual(bad_target.status, 404)

    async def test_websocket_receives_live_dispatch_updates(self) -> None:
        async with self.client.ws_connect("/ws") as ws:
            initial = await ws.receive_json()
            self.assertEqual(initial["type"], "office_state")
            self.assertEqual(len(initial["agents"]), 9)

            resp = await self.client.post(
                "/api/dispatch",
                json={"target": "editor", "prompt": "Bu kısa metni düzenle."},
            )
            self.assertEqual(resp.status, 202)
            body = await resp.json()
            self.assertEqual(body["dispatched"], ["editor"])

            seen_done = False
            for _ in range(25):
                evt = await ws.receive_json(timeout=5)
                if evt.get("type") == "agent_updated":
                    agent = evt["agent"]
                    if agent["agent_id"] == "editor" and agent["status"] == "done":
                        self.assertIn("Düzenlenmiş Metin", agent["output"])
                        seen_done = True
                        break
            self.assertTrue(seen_done, "Did not receive done state over WebSocket")

    async def test_llm_config_update_never_leaks_key(self) -> None:
        resp = await self.client.post(
            "/api/config/llm",
            json={
                "provider": "gemini",
                "api_key": "super-secret-key",
                "model": "gemini-2.5-flash",
                "save_to_env": True,
            },
        )
        self.assertEqual(resp.status, 200)
        data = await resp.json()
        self.assertEqual(data["llm"]["mode"], "live")
        self.assertNotIn("super-secret-key", str(data))

        env_content = (Path(self._tmp_dir.name) / ".env").read_text(encoding="utf-8")
        self.assertIn("GEMINI_API_KEY=super-secret-key", env_content)

        evren_resp = await self.client.post(
            "/api/config/llm",
            json={
                "provider": "evren",
                "api_key": "evren_test_token_123",
                "model": "deepseek-v4.1-flash",
                "base_url": "https://evren-llmapi.ssyz.org.tr",
                "save_to_env": True,
            },
        )
        self.assertEqual(evren_resp.status, 200)
        evren_data = await evren_resp.json()
        self.assertEqual(evren_data["llm"]["provider"], "evren")
        self.assertEqual(evren_data["llm"]["model"], "deepseek-v4.1-flash")
        self.assertNotIn("evren_test_token_123", str(evren_data))

        env_content = (Path(self._tmp_dir.name) / ".env").read_text(encoding="utf-8")
        self.assertIn("EVREN_API_KEY=evren_test_token_123", env_content)
        self.assertIn("EVREN_BASE_URL=https://evren-llmapi.ssyz.org.tr", env_content)

    async def test_pipeline_endpoint_and_websocket_handoffs(self) -> None:
        bad = await self.client.post("/api/pipeline/run", json={"prompt": "   "})
        self.assertEqual(bad.status, 400)

        async with self.client.ws_connect("/ws") as ws:
            await ws.receive_json()  # initial office_state

            resp = await self.client.post(
                "/api/pipeline/run",
                json={"prompt": "Buton rengini koyu yeşil düzelt."},
            )
            self.assertEqual(resp.status, 202)

            saw_handoff = False
            saw_completed = False
            for _ in range(80):
                evt = await ws.receive_json(timeout=6)
                if evt.get("type") == "handoff_pulse":
                    saw_handoff = True
                if evt.get("type") == "pipeline_updated" and evt["pipeline"]["status"] == "completed":
                    saw_completed = True
                    break

            self.assertTrue(saw_handoff, "Did not receive handoff_pulse over WebSocket")
            self.assertTrue(saw_completed, "Did not receive pipeline completed update")

        pstate = await self.client.get("/api/pipeline/state")
        self.assertEqual(pstate.status, 200)
        pdata = await pstate.json()
        self.assertEqual(pdata["pipeline"]["status"], "completed")
        self.assertEqual(pdata["pipeline"]["stage_statuses"]["arastirma"], "skipped")


if __name__ == "__main__":
    unittest.main(verbosity=2)
