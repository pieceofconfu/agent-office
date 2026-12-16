"""Tests for the Planning-led PipelineOrchestrator, stage selection, and revision loop."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from agents import register_default_agents
from core.llm_client import AsyncLLMClient, LLMConfig
from core.pipeline import PipelineOrchestrator
from core.pipeline_models import extract_json_block, parse_test_verdict
from core.registry import AgentRegistry


class TestPipelineOrchestrator(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.llm = AsyncLLMClient(LLMConfig(provider="demo"))
        self.registry = AgentRegistry(self.llm)
        register_default_agents(self.registry, self.llm)
        self.orchestrator = PipelineOrchestrator(
            self.registry,
            outputs_root=Path(self._tmp.name),
            max_revisions=2,
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_json_and_verdict_parsers(self) -> None:
        parsed = extract_json_block('```json\n{"passed": false, "issues": ["Eksik"]}\n```')
        self.assertIsNotNone(parsed)
        self.assertFalse(parsed["passed"])

        verdict = parse_test_verdict(
            '```json\n{"passed": false, "summary": "Sapma var", "issues": ["Boyut kontrolü yok"]}\n```'
        )
        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.issues, ["Boyut kontrolü yok"])

    async def test_empty_prompt_rejected(self) -> None:
        with self.assertRaises(ValueError):
            await self.orchestrator.run("   ")

    async def test_full_app_selects_all_stages_and_writes_artifacts(self) -> None:
        state = await self.orchestrator.run(
            "Termal yazıcı destekli etiket yazma ve basma uygulaması tasarla."
        )
        self.assertEqual(state.status, "completed")
        self.assertEqual(state.revision_count, 0)
        self.assertIsNotNone(state.plan)
        self.assertEqual(
            state.plan.selected_stages,
            [
                "arastirma",
                "cozumleme",
                "kodlama_backend",
                "kodlama_frontend",
                "sadelestirme",
                "test",
                "aciklama",
            ],
        )
        run_dir = Path(state.output_dir)
        self.assertTrue((run_dir / "00-baslangic-dokumantasyonu.md").is_file())
        self.assertTrue((run_dir / "01-arastirma.md").is_file())
        self.assertTrue((run_dir / "05-test-raporu.md").is_file())
        self.assertTrue((run_dir / "06-aciklama.md").is_file())
        self.assertTrue((run_dir / "pipeline-ozeti.json").is_file())

        walkthrough = (run_dir / "06-aciklama.md").read_text(encoding="utf-8")
        for heading in (
            "## Ne Yapıldı?",
            "## Hangi Dosyalar Değişti/Eklendi?",
            "## Kod Nasıl Çalışıyor?",
            "## Dikkat Edilecek Noktalar / Nasıl Çalıştırılır?",
        ):
            self.assertIn(heading, walkthrough)
        self.assertTrue(
            any(h.from_agent == "test" and h.to_agent == "aciklama" for h in state.handoffs)
        )

    async def test_small_ui_fix_skips_unnecessary_stages(self) -> None:
        state = await self.orchestrator.run("Gönder buton rengini koyu yeşil olarak düzelt.")
        self.assertEqual(state.status, "completed")
        self.assertEqual(state.stage_statuses["arastirma"], "skipped")
        self.assertEqual(state.stage_statuses["cozumleme"], "skipped")
        self.assertEqual(state.stage_statuses["kodlama_backend"], "skipped")
        self.assertEqual(state.stage_statuses["kodlama_frontend"], "done")
        self.assertEqual(state.stage_statuses["sadelestirme"], "done")
        self.assertEqual(state.stage_statuses["test"], "done")
        self.assertEqual(state.stage_statuses["aciklama"], "skipped")
        self.assertIn("arastirma", state.plan.skipped_stages)
        self.assertIn("aciklama", state.plan.skipped_stages)
        self.assertFalse((Path(state.output_dir) / "06-aciklama.md").exists())

    async def test_deviation_escalates_to_planlama_and_revises(self) -> None:
        state = await self.orchestrator.run(
            "Etiket yazma ve basma uygulaması (hata senaryosu ile revizyon doğrulaması)."
        )
        self.assertEqual(state.status, "completed")
        self.assertEqual(state.revision_count, 1)
        self.assertEqual(len(state.revision_history), 1)
        self.assertTrue(
            any(h.from_agent == "test" and h.to_agent == "planlama" for h in state.handoffs)
        )
        rerun_stages = state.revision_history[0]["decision"]["rerun_stages"]
        self.assertNotIn("arastirma", rerun_stages)
        self.assertIn("test", rerun_stages)
        self.assertTrue((Path(state.output_dir) / "revizyon-1-planlama.md").is_file())
        self.assertTrue((Path(state.output_dir) / "06-aciklama.md").is_file())
        self.assertEqual(state.stage_statuses["aciklama"], "done")
        aciklama_handoffs = [h for h in state.handoffs if h.to_agent == "aciklama"]
        self.assertEqual(len(aciklama_handoffs), 1)
        self.assertEqual(aciklama_handoffs[0].from_agent, "test")

    async def test_max_revisions_guard_stops_cleanly(self) -> None:
        strict_orchestrator = PipelineOrchestrator(
            self.registry,
            outputs_root=Path(self._tmp.name),
            max_revisions=0,
        )
        state = await strict_orchestrator.run("Etiket yazma uygulaması hata senaryosu")
        self.assertEqual(state.status, "failed")
        self.assertIn("Maksimum revizyon sınırına", state.final_summary)
        self.assertEqual(state.stage_statuses["aciklama"], "skipped")
        self.assertFalse((Path(state.output_dir) / "06-aciklama.md").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
