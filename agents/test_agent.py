"""Verification & Spec Alignment Test Agent (escalates deviations to Planlama)."""
from __future__ import annotations

import asyncio

from core.base_agent import BaseAgent
from core.models import AgentStatus
from core.pipeline_models import TestVerdict, parse_test_verdict

TEST_SYSTEM_PROMPT = """\
Sen "Test Ajanı"sın. Sadeleştirme sonrası ürünü, Planlama Ajanı'nın ilk baştaki
başlangıç dokümantasyonuna ve kabul ölçütlerine göre doğrularsın.

KURALLAR
1. Hata veya sapma bulursan ASLA kendin kod yazıp yamalamaya çalışma; durumu
   Planlama Ajanı'na raporlamak üzere açıkça işaretle.
2. Yanıtının en başına şu JSON bloğunu koy, ardından kısa Markdown doğrulama özetini yaz:
```json
{
  "passed": true,
  "summary": "Kısa doğrulama özeti",
  "issues": []
}
```
Eksik, hata veya ilk dokümantasyondan sapma varsa `"passed": false` yap ve her sorunu
`"issues"` listesinde somut madde olarak yaz.
"""


class TestAgent(BaseAgent):
    agent_id = "test"
    name = "Test Ajanı"
    role = "Doğrulama & Uyum"
    specialty = "İlk dokümantasyona uyumu doğrular; sapma varsa Planlama Ajanı'na raporlar"
    accent_color = "#A63D40"
    desk_label = "Test Masası"
    system_prompt = TEST_SYSTEM_PROMPT

    async def verify_pipeline(
        self,
        original_prompt: str,
        requirement_doc: str,
        stage_outputs: dict[str, str],
        revision_number: int,
    ) -> TestVerdict:
        """Verify pipeline deliverables against the authoritative requirement doc."""
        self._last_prompt = f"Uyum doğrulaması (Tur #{revision_number + 1})"
        self._run_count += 1
        await self.set_status(AgentStatus.THINKING, "İlk dokümantasyonla uyum kontrol ediliyor")
        await self.log(f"Doğrulama turu #{revision_number + 1} başladı.", level="prompt")

        if self.llm_client.config.is_live:
            await self.record_tool_call("spec_audit", "Kabul ölçütleri ve çıktılar karşılaştırılıyor")
            bundle = (
                f"### Başlangıç Dokümantasyonu\n{requirement_doc}\n\n"
                "### Aşama Çıktıları\n"
                + "\n\n".join(f"#### {k}\n{v[:2200]}" for k, v in stage_outputs.items())
            )
            raw = await self.llm_client.complete(self.system_prompt, bundle)
            verdict = parse_test_verdict(raw)
        else:
            await self.record_tool_call("spec_audit", "Kabul ölçütleri ve sınır durumları test ediliyor")
            await asyncio.sleep(0.6)
            verdict = self._demo_verify(original_prompt, revision_number)

        self._output = verdict.raw_report
        if verdict.passed:
            await self.log(f"Doğrulama GEÇTİ: {verdict.summary}", level="success")
            await self.set_status(AgentStatus.DONE, "Tüm kontroller geçti (PASS)")
        else:
            await self.log(
                f"Sapma tespit edildi ({len(verdict.issues)} bulgu) → Planlama Ajanı'na bildiriliyor.",
                level="error",
            )
            await self.set_status(AgentStatus.ERROR, "Sapma bulundu → Planlama'ya iletildi")
        return verdict

    def _demo_verify(self, original_prompt: str, revision_number: int) -> TestVerdict:
        low = original_prompt.casefold()
        trigger_deviation = any(k in low for k in ("hata senaryosu", "revizyon testi", "sapma testi"))
        if trigger_deviation and revision_number == 0:
            issues = [
                "Geçersiz boyut / boş girdi durumunda kullanıcıya dönen hata mesajı başlangıç dokümantasyonundaki kabul ölçütüne uymuyor.",
                "Yazıcı/çıktı hatası yakalama senaryosu eksik.",
            ]
            report = (
                "```json\n"
                '{"passed": false, "summary": "2 kabul ölçütünde sapma bulundu; Planlama Ajanı onayı gerekli.", '
                f'"issues": ["{issues[0]}", "{issues[1]}"]}}\n'
                "```\n\n"
                "# Test ve Uyum Raporu (Tur 1 — FAIL)\n\n"
                "- **Sonuç:** FAIL — Planlama Ajanı'na raporlandı (doğrudan yama yapılmadı).\n"
                + "\n".join(f"- {item}" for item in issues)
            )
            return TestVerdict(
                passed=False,
                summary="2 kabul ölçütünde sapma bulundu; Planlama Ajanı onayı gerekli.",
                issues=issues,
                raw_report=report,
            )

        summary = (
            f"Revizyon #{revision_number} sonrası tüm kabul ölçütleri doğrulandı."
            if revision_number > 0
            else "Başlangıç dokümantasyonundaki tüm kabul ölçütleri ve temel akışlar doğrulandı."
        )
        report = (
            "```json\n"
            f'{{"passed": true, "summary": "{summary}", "issues": []}}\n'
            "```\n\n"
            f"# Test ve Uyum Raporu (Tur {revision_number + 1} — PASS)\n\n"
            f"- **Sonuç:** PASS\n"
            f"- **Özet:** {summary}\n"
            "- **Kapsam Uyumu:** İlk dokümantasyon dışına sapma tespit edilmedi.\n"
        )
        return TestVerdict(passed=True, summary=summary, issues=[], raw_report=report)

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("spec_audit", "Bağımsız doğrulama çalıştırılıyor")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.record_tool_call("spec_audit", "Temel kontroller çalıştırılıyor")
        await asyncio.sleep(0.5)
        return self._demo_verify(prompt, revision_number=0).raw_report
