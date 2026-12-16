"""Explanation / Walkthrough agent: concise post-test summary of changes and code logic."""
from __future__ import annotations

import asyncio

from core.base_agent import BaseAgent
from core.models import AgentStatus

ACIKLAMA_SYSTEM_PROMPT = """\
Sen "Açıklama Ajanı"sın. Pipeline'daki gerekli işler ve testler tamamlandıktan
sonra, Planlama Ajanı seni çağırdığında devreye girersin.

KURALLAR
1. Kapsam genişletme, yeni özellik önerip işi büyütme ve kodda değişiklik yapma;
   yalnızca yapılanları ve doğrulanan çıktıyı net biçimde açıkla.
2. Destan gibi uzun veya süslü anlatımlar yazma; sade, öğretici ve taranabilir kal.
3. Tüm kod satırlarını kopyalama; yalnızca kilit fonksiyonları, veri akışını ve
   kritik karar noktalarını açıkla.
4. Çıktıyı kesinlikle aşağıdaki 4 başlıkla ver:
   # Açıklama: <Kısa Başlık>
   ## Ne Yapıldı?
   ## Hangi Dosyalar Değişti/Eklendi?
   ## Kod Nasıl Çalışıyor?
   ## Dikkat Edilecek Noktalar / Nasıl Çalıştırılır?
"""


class AciklamaAgent(BaseAgent):
    agent_id = "aciklama"
    name = "Açıklama Ajanı"
    role = "Özet & Kod Anlatımı"
    specialty = "Yapılan değişiklikleri, dosya haritasını ve kritik kod akışını sade biçimde açıklar"
    accent_color = "#7A5C38"
    desk_label = "Açıklama Masası"
    system_prompt = ACIKLAMA_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("walkthrough_summary", "Aşama çıktıları ve kod akışı özetleniyor")
        return await self.llm_client.complete(self.system_prompt, prompt)

    async def run_demo(self, prompt: str) -> str:
        await self.log("Tüm aşama çıktıları ve test raporu okunuyor...")
        await asyncio.sleep(0.45)
        await self.record_tool_call("walkthrough_summary", "Dosya haritası ve kilit veri akışı çıkarılıyor")
        await asyncio.sleep(0.5)
        await self.set_status(AgentStatus.THINKING, "Sade yürüyüş özeti derleniyor")
        await asyncio.sleep(0.35)

        has_revision = "revizyon" in prompt.casefold()
        rev_note = (
            "- Test aşamasında bulunan sapma Planlama Ajanı onayıyla revize edildi ve tekrar doğrulandı.\n"
            if has_revision
            else ""
        )

        return (
            "# Açıklama: Teslim Özeti ve Kod Yürüyüşü\n\n"
            "## Ne Yapıldı?\n"
            "- Planlama Ajanı'nın başlangıç dokümantasyonuna uygun olarak yalnızca gerekli aşamalar çalıştırıldı.\n"
            "- Kodlama sonrasında Sadeleştirme Ajanı gereksiz tekrarları ayıkladı ve Test Ajanı kapsam uyumunu doğruladı.\n"
            f"{rev_note}\n"
            "## Hangi Dosyalar Değişti/Eklendi?\n"
            "- `service/validator.py` & `service/processor.py`: Girdi doğrulama (guard clause) ve çekirdek iş mantığı.\n"
            "- `api/routes.py`: Sözleşmeye bağlı uç noktalar ve açık hata kodları.\n"
            "- `ui/form_panel`, `ui/preview_canvas`, `ui/status_banner`: Kullanıcı girişi, önizleme ve durum bildirimi.\n\n"
            "## Kod Nasıl Çalışıyor?\n"
            "- **Veri akışı:** Kullanıcı girdisi ön yüzden doğrulama katmanına geçer → geçersizse erken hata döner → geçerliyse işleyici çıktı üretir → sonuç arayüzde gösterilir.\n"
            "- **Kritik karar:** İş mantığı ile arayüz birbirinden ayrıldığı için yeni kural eklemek ön yüzü bozmaz.\n\n"
            "## Dikkat Edilecek Noktalar / Nasıl Çalıştırılır?\n"
            "- Tüm aşama çıktıları ve `pipeline-ozeti.json` ilgili `outputs/pipeline-.../` klasörüne kaydedildi.\n"
            "- Çalıştırmak için proje kökünde `python app.py`, doğrulamak için `python -m unittest discover -s tests -v` komutunu kullan.\n"
        )
