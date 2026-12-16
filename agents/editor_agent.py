"""Editor agent: Turkish copy editing, structure improvement, and changelog."""
from __future__ import annotations

import asyncio

from core.base_agent import BaseAgent
from core.models import AgentStatus

EDITOR_SYSTEM_PROMPT = """\
Sen deneyimli bir Türkçe editörsün. Kullanıcının verdiği metni veya isteği
profesyonel bir Markdown çıktısına dönüştürürsün.

KURALLAR
1. Anlamı değiştirme; gereksiz tekrarları temizle, akışı düzelt, başlıklar ekle.
2. Yazım ve noktalama hatalarını düzelt; terimleri tutarlı kullan.
3. Çıktı: `# <Başlık>`, `## Özet` (en fazla 5 madde), `## Düzenlenmiş Metin`,
   `## Değişiklik Notları` (3-6 madde).
4. Uydurma bilgi ekleme; metin kısa olsa bile yapıyı koru.
"""


class EditorAgent(BaseAgent):
    agent_id = "editor"
    name = "Editör Ajanı"
    role = "Metin Düzenleme & Özet"
    specialty = "Türkçe akış, imla düzeltme, başlıklandırma ve değişiklik notları"
    accent_color = "#B87333"
    desk_label = "Editör Masası"
    system_prompt = EDITOR_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        await self.set_status(AgentStatus.THINKING, "Metin yapısı ve imla inceleniyor")
        await self.log("Düzenleme için canlı LLM çağrısı yapılıyor...")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.log("Metin okunuyor ve cümle akışı taranıyor...")
        await asyncio.sleep(0.5)

        await self.record_tool_call("style_check", "İmla, tekrar ve başlık analizi")
        await asyncio.sleep(0.7)

        await self.set_status(AgentStatus.THINKING, "Özet ve değişiklik notları yazılıyor")
        await asyncio.sleep(0.5)

        cleaned = " ".join(prompt.split())
        return (
            "# Düzenlenmiş Metin\n\n"
            "> **Demo Çıktısı:** Canlı modda model metninizi anlamını koruyarak yeniden kurgular.\n\n"
            "## Özet\n"
            "- Metin net bir başlık hiyerarşisine ayrıldı.\n"
            "- Tekrarlayan ifadeler sadeleştirilerek akış güçlendirildi.\n"
            "- Yapılan tüm müdahaleler değişiklik notlarına eklendi.\n\n"
            "## Düzenlenmiş Metin\n"
            f"{cleaned}\n\n"
            "## Değişiklik Notları\n"
            "- Fazla boşluklar ve kırık satır akışı temizlendi.\n"
            "- Okuyucunun hızlı tarayabileceği özet bölümü eklendi.\n"
            "- Terim ve üslup tutarlılığı kontrol edildi.\n"
        )
