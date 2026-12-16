"""Analysis & Architecture agent: translates plan + research into coding contracts."""
from __future__ import annotations

import asyncio

from core.base_agent import BaseAgent
from core.models import AgentStatus

COZUMLEME_SYSTEM_PROMPT = """\
Sen "Çözümleme (Analiz) Ajanı"sın. Planlama Ajanı'nın başlangıç dokümantasyonunu
ve varsa Araştırma Ajanı'nın raporunu okuyarak mimariyi netleştirirsin.

KURALLAR
1. Planlama Ajanı'nın çizdiği kapsamın dışına çıkma, yeni özellik uydurma.
2. Çıktı formatı:
   # Çözümleme ve Mimari Görev Planı
   ## Mimari Kararlar (kısa ve net)
   ## Veri ve Arayüz Sözleşmeleri (API / dosya / veri şeması)
   ## Backend Kodlama Görevleri
   ## Frontend Kodlama Görevleri
   ## Riskler ve Sınır Durumları
3. Her kodlama ajanının tam olarak hangi modülü ve sözleşmeyi yazacağı muğlak kalmamalı.
"""


class CozumlemeAgent(BaseAgent):
    agent_id = "cozumleme"
    name = "Çözümleme Ajanı"
    role = "Mimari & Görev Bölümü"
    specialty = "Araştırma ve planı net modül mimarisine ve kodlama sözleşmelerine dönüştürür"
    accent_color = "#6B4E71"
    desk_label = "Çözümleme Masası"
    system_prompt = COZUMLEME_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("architecture_design", "Modül sınırları ve sözleşmeler hazırlanıyor")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.log("Başlangıç dokümantasyonu ve araştırma girdileri okunuyor...")
        await asyncio.sleep(0.45)
        await self.record_tool_call("contract_split", "Backend ve Frontend görev sözleşmeleri çıkarılıyor")
        await asyncio.sleep(0.55)
        await self.set_status(AgentStatus.THINKING, "Sınır durumları kontrol ediliyor")
        await asyncio.sleep(0.4)

        return (
            "# Çözümleme ve Mimari Görev Planı\n\n"
            "## Mimari Kararlar\n"
            "- İş mantığı ve dış donanım/dosya erişimi Backend katmanında tutulur.\n"
            "- Kullanıcı girişi, canlı önizleme ve durum gösterimi Frontend katmanında izole edilir.\n\n"
            "## Veri ve Arayüz Sözleşmeleri\n"
            "- `POST /api/preview` → Girdi verilerini doğrulayıp önizleme çıktısı döner.\n"
            "- `POST /api/execute` → Doğrulanmış çıktı üretir; eksik/hatalı alanda `400` hata mesajı verir.\n\n"
            "## Backend Kodlama Görevleri\n"
            "1. Girdi doğrulama (guard clause) ve çekirdek üretim servisini yaz.\n"
            "2. Hata yönetimi ve çıktı kaydetme katmanını oluştur.\n\n"
            "## Frontend Kodlama Görevleri\n"
            "1. Form girişi, canlı önizleme alanı ve hata bildirim çubuğunu oluştur.\n"
            "2. Backend sözleşmesine bağlı tetikleme akışını bağla.\n\n"
            "## Riskler ve Sınır Durumları\n"
            "- Boş girdi, aşırı uzun metin ve çıktı hedefi erişim hataları mutlaka yakalanmalı.\n"
        )
