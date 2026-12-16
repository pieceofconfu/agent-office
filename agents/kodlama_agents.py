"""Specialized Backend and Frontend coding agents operating strictly under contract."""
from __future__ import annotations

import asyncio

from core.base_agent import BaseAgent
from core.models import AgentStatus

BACKEND_SYSTEM_PROMPT = """\
Sen "Backend Kodlama Ajanı"sın. Yalnızca Planlama Ajanı'nın kapsamına ve
Çözümleme Ajanı'nın verdiği Backend görev sözleşmesine göre temiz, sade ve
erken dönüşlü (guard clause) arka uç kodu/tasarımı üretirsin.

KURALLAR
1. Kapsam genişletme; yalnızca atanan Backend modüllerini ve sözleşmeleri uygula.
2. Gereksiz soyutlama ve şişkin katman kurma ("Slope Yok" prensibi).
3. Boş/geçersiz girdi ve hata durumlarını açıkça ele al.
"""

FRONTEND_SYSTEM_PROMPT = """\
Sen "Frontend Kodlama Ajanı"sın. Yalnızca Planlama Ajanı'nın kapsamına ve
Çözümleme Ajanı'nın verdiği Frontend görev sözleşmesine göre sade, erişilebilir
ve net arayüz kodu/bileşenleri üretirsin.

KURALLAR
1. Kapsam genişletme; yalnızca atanan arayüz akışlarını ve veri sözleşmelerini uygula.
2. Gereksiz süsleme ve ağır bağımlılık ekleme; okunabilir ve doğrudan kod yaz.
"""


class BackendKodlamaAgent(BaseAgent):
    agent_id = "kodlama_backend"
    name = "Backend Kodlama"
    role = "Sunucu & İş Mantığı"
    specialty = "Sözleşmeye uygun arka uç modülleri, doğrulama ve veri akışı yazar"
    accent_color = "#C06C2B"
    desk_label = "Backend Masası"
    system_prompt = BACKEND_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("code_backend", "Backend modülleri kodlanıyor")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.log("Çözümleme sözleşmesindeki Backend görevleri alındı.")
        await asyncio.sleep(0.45)
        await self.record_tool_call("write_module", "Çekirdek servis ve doğrulama kuralları yazılıyor")
        await asyncio.sleep(0.6)
        await self.set_status(AgentStatus.THINKING, "Sınır ve hata durumları kontrol ediliyor")
        await asyncio.sleep(0.35)

        is_revision = "revizyon" in prompt.casefold()
        extra = (
            "- **Revizyon düzeltmesi uygulandı:** Eksik doğrulama ve hata yakalama akışı kapatıldı.\n"
            if is_revision
            else ""
        )
        return (
            "# Backend Kodlama Çıktısı\n\n"
            "## Uygulanan Modüller\n"
            "- `service/validator.py`: Erken dönüşlü (guard clause) girdi ve boyut doğrulaması.\n"
            "- `service/processor.py`: Çekirdek çıktı üretici ve hata sarmalama.\n"
            "- `api/routes.py`: Sözleşmede tanımlı uç noktalar ve net HTTP hata kodları.\n"
            f"{extra}"
        )


class FrontendKodlamaAgent(BaseAgent):
    agent_id = "kodlama_frontend"
    name = "Frontend Kodlama"
    role = "Arayüz & Etkileşim"
    specialty = "Sözleşmeye uygun temiz arayüz bileşenleri ve kullanıcı akışları yazar"
    accent_color = "#2E7D8A"
    desk_label = "Frontend Masası"
    system_prompt = FRONTEND_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("code_frontend", "Arayüz bileşenleri kodlanıyor")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.log("Çözümleme sözleşmesindeki Frontend görevleri alındı.")
        await asyncio.sleep(0.45)
        await self.record_tool_call("write_ui", "Form, önizleme ve durum bileşenleri yazılıyor")
        await asyncio.sleep(0.6)
        await self.set_status(AgentStatus.THINKING, "Arayüz akışı doğrulanıyor")
        await asyncio.sleep(0.35)

        is_revision = "revizyon" in prompt.casefold()
        extra = (
            "- **Revizyon düzeltmesi uygulandı:** Eksik önizleme/uyarı geri bildirimi eklendi.\n"
            if is_revision
            else ""
        )
        return (
            "# Frontend Kodlama Çıktısı\n\n"
            "## Uygulanan Bileşenler\n"
            "- `ui/form_panel`: Kullanıcı girişi ve anlık alan doğrulaması.\n"
            "- `ui/preview_canvas`: Canlı önizleme görünümü.\n"
            "- `ui/status_banner`: İşlem durumu ve açık hata mesajları.\n"
            f"{extra}"
        )
