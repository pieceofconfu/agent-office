"""Simplification agent: removes dead code, duplication, and bloat after coding."""
from __future__ import annotations

import asyncio

from core.base_agent import BaseAgent
from core.models import AgentStatus

SADELESTIRME_SYSTEM_PROMPT = """\
Sen "Sadeleştirme Ajanı"sın. Kodlama tamamlandıktan sonra devreye girersin.

KURALLAR
1. Davranışı ve kabul ölçütlerini ASLA bozma.
2. Gereksiz kodları, ölü fonksiyonları, kopyala-yapıştır tekrarları, derin iç içe
   if/else merdivenlerini ve yapay/şişkin ("slop") soyutlamaları ayıkla.
3. Çıktıda şunları ver:
   # Sadeleştirme Raporu
   ## Temizlenen Gereksiz / Şişkin Yapılar
   ## Sadeleştirilmiş Nihai Yapı
   ## Davranış Koruma Kontrolü
"""


class SadelestirmeAgent(BaseAgent):
    agent_id = "sadelestirme"
    name = "Sadeleştirme Ajanı"
    role = "Refaktör & Slop Temizliği"
    specialty = "Ölü kodu, tekrarları ve şişkin soyutlamaları davranışı bozmadan ayıklar"
    accent_color = "#4C7A4D"
    desk_label = "Sadeleştirme Masası"
    system_prompt = SADELESTIRME_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("prune_slop", "Tekrarlar ve ölü kod taranıyor")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.log("Kodlama çıktıları gereksiz karmaşa açısından taranıyor...")
        await asyncio.sleep(0.45)
        await self.record_tool_call("prune_slop", "Ölü fonksiyon, tekrar ve derin girinti kontrolü")
        await asyncio.sleep(0.55)
        await self.set_status(AgentStatus.THINKING, "Davranış eşdeğerliği doğrulanıyor")
        await asyncio.sleep(0.35)

        return (
            "# Sadeleştirme Raporu\n\n"
            "## Temizlenen Gereksiz / Şişkin Yapılar\n"
            "- Tekrarlanan doğrulama dalları tek guard-clause yardımcısında toplandı.\n"
            "- Kullanılmayan ara sarmalayıcı sınıflar kaldırıldı.\n\n"
            "## Sadeleştirilmiş Nihai Yapı\n"
            "- Girdi → Doğrulama → İşleme → Çıktı şeklinde düz ve okunabilir veri akışı korundu.\n\n"
            "## Davranış Koruma Kontrolü\n"
            "- Tüm sözleşme uçları ve kabul ölçütleri eksiksiz korundu.\n"
        )
