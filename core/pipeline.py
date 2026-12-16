"""Planning-led multi-agent pipeline orchestrator with deviation/revision loop."""
from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from agents.planlama_agent import PlanlamaAgent
from agents.test_agent import TestAgent

from .models import utc_now_iso
from .pipeline_models import (
    PIPELINE_STAGE_ORDER,
    HandoffRecord,
    PipelinePlan,
    PipelineRunSnapshot,
    TestVerdict,
)
from .registry import AgentRegistry

DEFAULT_OUTPUTS_ROOT = Path(__file__).resolve().parent.parent / "outputs"


def _slugify(text: str) -> str:
    trans = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower().translate(trans)).strip("-")
    return cleaned[:42] or "gorev"


class PipelineOrchestrator:
    """Executes Prompt -> Planlama -> Selected Agents -> Test -> (Revision if needed)."""

    def __init__(
        self,
        registry: AgentRegistry,
        outputs_root: Path = DEFAULT_OUTPUTS_ROOT,
        max_revisions: int = 2,
    ) -> None:
        self.registry = registry
        self.outputs_root = outputs_root
        self.max_revisions = max(0, max_revisions)
        self._lock = asyncio.Lock()
        self._current_task: asyncio.Task[PipelineRunSnapshot] | None = None
        self._last_run: PipelineRunSnapshot | None = None

    @property
    def is_running(self) -> bool:
        return self._lock.locked()

    def state_dict(self) -> dict[str, Any] | None:
        return self._last_run.to_dict() if self._last_run else None

    def start(self, prompt: str) -> asyncio.Task[PipelineRunSnapshot]:
        """Start a pipeline run in the background (rejects empty prompts or concurrent runs)."""
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Pipeline başlatmak için boş olmayan bir prompt gerekli.")
        if self.is_running:
            raise RuntimeError("Zaten aktif bir pipeline çalışıyor; bitmesini bekle.")

        task = asyncio.create_task(self.run(clean_prompt))
        self._current_task = task
        return task

    async def wait_current(self) -> PipelineRunSnapshot | None:
        if self._current_task is None:
            return self._last_run
        return await self._current_task

    async def run(self, prompt: str) -> PipelineRunSnapshot:
        """Execute full governed pipeline asynchronously and return final snapshot."""
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Pipeline başlatmak için boş olmayan bir prompt gerekli.")

        async with self._lock:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            run_id = f"pipeline-{_slugify(clean_prompt)}-{stamp}"
            run_dir = self.outputs_root / run_id
            run_dir.mkdir(parents=True, exist_ok=True)

            run_state = PipelineRunSnapshot(
                run_id=run_id,
                prompt=clean_prompt,
                status="running",
                current_stage="planlama",
                max_revisions=self.max_revisions,
                stage_statuses={"planlama": "running", **{s: "pending" for s in PIPELINE_STAGE_ORDER}},
                output_dir=str(run_dir),
            )
            self._last_run = run_state
            await self._broadcast_pipeline(run_state)

            planlama = self._get_planlama()
            await self._emit_handoff(run_state, "hub", "planlama", "Kullanıcı isteği Planlama Ajanı'na iletildi")

            try:
                plan = await planlama.plan_pipeline(clean_prompt)
            except Exception as exc:
                return await self._fail_run(run_state, run_dir, f"Planlama aşaması başarısız: {exc}")

            run_state.plan = plan
            run_state.stage_statuses["planlama"] = "done"
            run_state.outputs["planlama"] = plan.requirement_doc
            self._write_artifact(run_dir, "00-baslangic-dokumantasyonu.md", plan.requirement_doc)

            for stage in PIPELINE_STAGE_ORDER:
                if stage not in plan.selected_stages:
                    run_state.stage_statuses[stage] = "skipped"
            await self._broadcast_pipeline(run_state)

            active_stages = list(plan.selected_stages)
            active_instructions = dict(plan.stage_instructions)
            last_sender = "planlama"

            while True:
                last_sender = await self._execute_non_test_stages(
                    run_state,
                    run_dir,
                    plan,
                    active_stages,
                    active_instructions,
                    last_sender,
                )

                if "test" not in active_stages:
                    await self._run_explanation_if_selected(run_state, run_dir, plan, last_sender)
                    run_state.status = "completed"
                    run_state.current_stage = ""
                    run_state.final_summary = "Planlama Ajanı'nın seçtiği tüm aşamalar tamamlandı."
                    break

                verdict = await self._run_test_stage(run_state, run_dir, plan, last_sender)
                if verdict.passed:
                    await self._run_explanation_if_selected(run_state, run_dir, plan, "test")
                    run_state.status = "completed"
                    run_state.current_stage = ""
                    run_state.final_summary = verdict.summary
                    break

                if run_state.revision_count >= self.max_revisions:
                    if run_state.stage_statuses.get("aciklama") == "pending":
                        run_state.stage_statuses["aciklama"] = "skipped"
                    run_state.status = "failed"
                    run_state.current_stage = ""
                    run_state.final_summary = (
                        f"Maksimum revizyon sınırına ({self.max_revisions}) ulaşıldı. "
                        f"Kalan bulgular: {'; '.join(verdict.issues) or verdict.summary}"
                    )
                    break

                run_state.revision_count += 1
                run_state.current_stage = "planlama"
                run_state.stage_statuses["planlama"] = "running"
                await self._emit_handoff(
                    run_state,
                    "test",
                    "planlama",
                    f"Sapma raporu Planlama Ajanı'na iletildi (Revizyon #{run_state.revision_count})",
                )
                await self._broadcast_pipeline(run_state)

                decision = await planlama.review_deviation(
                    plan.requirement_doc,
                    verdict,
                    run_state.revision_count,
                )
                run_state.stage_statuses["planlama"] = "done"
                run_state.revision_history.append(
                    {
                        "revision": run_state.revision_count,
                        "verdict": verdict.to_dict(),
                        "decision": decision.to_dict(),
                    }
                )
                self._write_artifact(
                    run_dir,
                    f"revizyon-{run_state.revision_count}-planlama.md",
                    planlama.snapshot().output,
                )

                active_stages = list(decision.rerun_stages)
                active_instructions = dict(decision.stage_instructions)
                for stage in active_stages:
                    run_state.stage_statuses[stage] = "pending"
                last_sender = "planlama"
                await self._broadcast_pipeline(run_state)

            run_state.updated_at = utc_now_iso()
            self._write_summary_json(run_dir, run_state)
            await self._broadcast_pipeline(run_state)
            return run_state

    async def _run_explanation_if_selected(
        self,
        run_state: PipelineRunSnapshot,
        run_dir: Path,
        plan: PipelinePlan,
        sender: str,
    ) -> None:
        if "aciklama" not in plan.selected_stages:
            return
        await self._run_single_stage(
            run_state,
            run_dir,
            plan,
            "aciklama",
            plan.stage_instructions,
            sender,
        )

    async def _execute_non_test_stages(
        self,
        run_state: PipelineRunSnapshot,
        run_dir: Path,
        plan: PipelinePlan,
        stages: list[str],
        instructions: dict[str, str],
        sender: str,
    ) -> str:
        last_sender = sender
        non_test = [s for s in stages if s not in ("test", "aciklama")]
        coding_group = [s for s in ("kodlama_backend", "kodlama_frontend") if s in non_test]
        coding_done = False

        for stage in non_test:
            if stage in coding_group:
                if coding_done:
                    continue
                last_sender = await self._run_parallel_coding(
                    run_state, run_dir, plan, coding_group, instructions, last_sender
                )
                coding_done = True
                continue

            await self._run_single_stage(run_state, run_dir, plan, stage, instructions, last_sender)
            last_sender = stage

        return last_sender

    async def _run_parallel_coding(
        self,
        run_state: PipelineRunSnapshot,
        run_dir: Path,
        plan: PipelinePlan,
        coding_stages: list[str],
        instructions: dict[str, str],
        sender: str,
    ) -> str:
        run_state.current_stage = "+".join(coding_stages)
        for stage in coding_stages:
            run_state.stage_statuses[stage] = "running"
            await self._emit_handoff(run_state, sender, stage, f"Sözleşmeye uygun {stage} görevi")
        await self._broadcast_pipeline(run_state)

        async def _exec(stage_id: str) -> tuple[str, str]:
            agent = self.registry.get(stage_id)
            stage_prompt = self._build_stage_prompt(run_state, plan, stage_id, instructions.get(stage_id, ""))
            output = await agent.execute(stage_prompt)
            return stage_id, output

        results = await asyncio.gather(*(_exec(s) for s in coding_stages))
        for stage_id, output in results:
            run_state.outputs[stage_id] = output
            run_state.stage_statuses[stage_id] = "done"
            self._write_artifact(run_dir, self._artifact_filename(stage_id, run_state.revision_count), output)

        await self._broadcast_pipeline(run_state)
        return coding_stages[-1]

    async def _run_single_stage(
        self,
        run_state: PipelineRunSnapshot,
        run_dir: Path,
        plan: PipelinePlan,
        stage_id: str,
        instructions: dict[str, str],
        sender: str,
    ) -> None:
        run_state.current_stage = stage_id
        run_state.stage_statuses[stage_id] = "running"
        await self._emit_handoff(run_state, sender, stage_id, f"{stage_id} aşamasına aktarıldı")
        await self._broadcast_pipeline(run_state)

        agent = self.registry.get(stage_id)
        stage_prompt = self._build_stage_prompt(run_state, plan, stage_id, instructions.get(stage_id, ""))
        output = await agent.execute(stage_prompt)

        run_state.outputs[stage_id] = output
        run_state.stage_statuses[stage_id] = "done"
        self._write_artifact(run_dir, self._artifact_filename(stage_id, run_state.revision_count), output)
        await self._broadcast_pipeline(run_state)

    async def _run_test_stage(
        self,
        run_state: PipelineRunSnapshot,
        run_dir: Path,
        plan: PipelinePlan,
        sender: str,
    ) -> TestVerdict:
        run_state.current_stage = "test"
        run_state.stage_statuses["test"] = "running"
        await self._emit_handoff(run_state, sender, "test", "İlk dokümantasyona uyum ve hata doğrulaması")
        await self._broadcast_pipeline(run_state)

        test_agent = self._get_test_agent()
        verdict = await test_agent.verify_pipeline(
            original_prompt=run_state.prompt,
            requirement_doc=plan.requirement_doc,
            stage_outputs=run_state.outputs,
            revision_number=run_state.revision_count,
        )
        run_state.outputs["test"] = verdict.raw_report
        run_state.stage_statuses["test"] = "done" if verdict.passed else "failed"
        self._write_artifact(
            run_dir,
            self._artifact_filename("test", run_state.revision_count),
            verdict.raw_report,
        )
        await self._broadcast_pipeline(run_state)
        return verdict

    def _build_stage_prompt(
        self,
        run_state: PipelineRunSnapshot,
        plan: PipelinePlan,
        stage_id: str,
        instruction: str,
    ) -> str:
        parts = [
            f"Orijinal Kullanıcı İsteği:\n{run_state.prompt}",
            f"\nPlanlama Ajanı Başlangıç Dokümantasyonu (TEK OTORİTE):\n{plan.requirement_doc}",
            f"\nBu Aşama İçin Kesin Talimat (`{stage_id}`):\n{instruction or 'Plan kapsamını uygula.'}",
        ]
        if run_state.revision_count > 0:
            parts.append(f"\nRevizyon Turu: #{run_state.revision_count}")

        relevant_upstream = {
            "arastirma": (),
            "cozumleme": ("arastirma",),
            "kodlama_backend": ("arastirma", "cozumleme"),
            "kodlama_frontend": ("arastirma", "cozumleme"),
            "sadelestirme": ("cozumleme", "kodlama_backend", "kodlama_frontend"),
            "aciklama": (
                "arastirma",
                "cozumleme",
                "kodlama_backend",
                "kodlama_frontend",
                "sadelestirme",
                "test",
            ),
        }.get(stage_id, ())

        if stage_id == "aciklama" and run_state.revision_history:
            rev_lines = [
                f"- Revizyon #{r['revision']}: {r['decision']['root_cause']} → {r['decision']['action_summary']}"
                for r in run_state.revision_history
            ]
            parts.append("\nUygulanan Revizyon Kararları:\n" + "\n".join(rev_lines))

        for dep in relevant_upstream:
            content = run_state.outputs.get(dep)
            if content:
                parts.append(f"\nÖnceki Aşama Çıktısı (`{dep}`):\n{content[:3000]}")
        return "\n".join(parts)

    def _get_planlama(self) -> PlanlamaAgent:
        agent = self.registry.get("planlama")
        if not isinstance(agent, PlanlamaAgent):
            raise RuntimeError("Kayıtlı 'planlama' ajanı PlanlamaAgent türünde olmalı.")
        return agent

    def _get_test_agent(self) -> TestAgent:
        agent = self.registry.get("test")
        if not isinstance(agent, TestAgent):
            raise RuntimeError("Kayıtlı 'test' ajanı TestAgent türünde olmalı.")
        return agent

    async def _emit_handoff(
        self,
        run_state: PipelineRunSnapshot,
        from_agent: str,
        to_agent: str,
        reason: str,
    ) -> None:
        record = HandoffRecord(
            timestamp=utc_now_iso(),
            from_agent=from_agent,
            to_agent=to_agent,
            reason=reason,
        )
        run_state.handoffs.append(record)
        await self.registry.broadcast(
            {
                "type": "handoff_pulse",
                "from_agent": from_agent,
                "to_agent": to_agent,
                "reason": reason,
                "timestamp": record.timestamp,
            }
        )

    async def _broadcast_pipeline(self, run_state: PipelineRunSnapshot) -> None:
        run_state.updated_at = utc_now_iso()
        await self.registry.broadcast(
            {
                "type": "pipeline_updated",
                "pipeline": run_state.to_dict(),
            }
        )

    async def _fail_run(
        self,
        run_state: PipelineRunSnapshot,
        run_dir: Path,
        message: str,
    ) -> PipelineRunSnapshot:
        run_state.status = "failed"
        run_state.current_stage = ""
        run_state.final_summary = message
        run_state.updated_at = utc_now_iso()
        self._write_summary_json(run_dir, run_state)
        await self._broadcast_pipeline(run_state)
        return run_state

    def _artifact_filename(self, stage_id: str, revision: int) -> str:
        order_prefix = {
            "arastirma": "01-arastirma",
            "cozumleme": "02-cozumleme",
            "kodlama_backend": "03-kodlama-backend",
            "kodlama_frontend": "03-kodlama-frontend",
            "sadelestirme": "04-sadelestirme",
            "test": "05-test-raporu",
            "aciklama": "06-aciklama",
        }.get(stage_id, stage_id)
        suffix = f"-rev{revision}" if (revision > 0 and stage_id != "aciklama") else ""
        return f"{order_prefix}{suffix}.md"

    def _write_artifact(self, run_dir: Path, filename: str, content: str) -> None:
        (run_dir / filename).write_text(content.strip() + "\n", encoding="utf-8")

    def _write_summary_json(self, run_dir: Path, run_state: PipelineRunSnapshot) -> None:
        (run_dir / "pipeline-ozeti.json").write_text(
            json.dumps(run_state.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
