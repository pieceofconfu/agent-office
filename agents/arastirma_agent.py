"""Research agent with real live web search and verified source synthesis."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime
from pathlib import Path

from core.base_agent import BaseAgent
from core.models import AgentStatus
from core.pipeline_models import extract_json_block
from core.web_research import FetchedSource, fetch_source_excerpt, search_web

OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"

ARASTIRMA_SYSTEM_PROMPT = """\
Sen "Araştırma Ajanı"sın. Planlama Ajanı'nın belirlediği kapsam içinde
benzer çözümleri, kütüphaneleri, donanım/format standartlarını ve teknik yaklaşımları
doğrulanabilir kaynaklarla raporlarsın.

KURALLAR
1. Yalnızca sana verilen gerçek web arama ve sayfa özetlerine dayanarak kaynak/URL yaz.
2. Asla uydurma URL, sayı veya kütüphane özelliği üretme; erişilemeyen kaynakları açıkça belirt.
3. Rapor yapısı:
   # Araştırma Raporu: <Başlık>
   ## Özet (4-5 madde)
   ## Benzer Çözümler ve Teknik Yaklaşımlar
   ## Önerilen Kütüphane / Standartlar
   ## Riskler ve Belirsizlikler
   ## Kaynaklar (numaralı başlık + URL listesi)
4. Türkçe yaz; teknik terimleri gerektiğinde özgün hâliyle koru.
"""

QUERY_GEN_PROMPT = """\
Aşağıdaki araştırma konusu için internette aranacak en verimli 3 kısa arama sorgusunu
SADECE JSON olarak döndür:
{"queries": ["sorgu 1", "sorgu 2", "sorgu 3"]}
"""


def _slugify(text: str) -> str:
    clean = re.sub(r"^orijinal kullanıcı isteği:\s*", "", text.strip(), flags=re.I)
    first_line = next((line.strip() for line in clean.splitlines() if line.strip()), clean)
    trans = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    cleaned = re.sub(r"[^a-z0-9]+", "-", first_line.lower().translate(trans)).strip("-")
    return cleaned[:48] or "rapor"


def _fallback_queries(prompt: str) -> list[str]:
    clean = " ".join(prompt.strip().split())[:80]
    return [
        clean,
        f"{clean} python library open source",
        f"{clean} architecture best practices",
    ]


class ArastirmaAgent(BaseAgent):
    agent_id = "arastirma"
    name = "Araştırma Ajanı"
    role = "Canlı Web Araştırması"
    specialty = "İnternetten benzer çözümleri, kütüphaneleri ve standartları kaynaklı raporlar"
    accent_color = "#2B5F56"
    desk_label = "Araştırma Masası"
    system_prompt = ARASTIRMA_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> str:
        queries = await self._generate_queries(prompt)
        sources = await self._collect_web_sources(queries)

        await self.set_status(AgentStatus.THINKING, "Web kaynakları sentezleniyor")
        synthesis_prompt = self._build_synthesis_prompt(prompt, queries, sources)
        report = await self.llm_client.complete(self.system_prompt, synthesis_prompt)

        saved_path = self._save_report(prompt, report)
        await self.record_tool_call("write_file", saved_path.name, status="completed")
        return f"{report}\n\n---\n*Kaydedilen dosya: `outputs/{saved_path.name}` ({len(sources)} kaynak tarandı)*"

    async def run_demo(self, prompt: str) -> str:
        await self.log("Demo modu: örnek araştırma akışı çalıştırılıyor.")
        await asyncio.sleep(0.45)

        await self.record_tool_call("search_web", f"Benzer çözümler ve standartlar: {prompt[:48]}")
        await asyncio.sleep(0.55)

        await self.record_tool_call("fetch_page", "Kütüphane ve donanım/format karşılaştırması")
        await asyncio.sleep(0.5)

        await self.set_status(AgentStatus.THINKING, "Kaynaklı araştırma raporu derleniyor")
        await asyncio.sleep(0.45)

        today = datetime.now().strftime("%Y-%m-%d")
        is_label_app = "etiket" in prompt.casefold()
        findings = (
            "### Donanım ve Yazıcı Standartları\n"
            "- Termal barkod yazıcılar (Zebra, TSC, Brother) yaygın olarak **ZPL / TSPL** veya PDF tabanlı sürücü yazdırması kullanır.\n"
            "- Python tarafında PDF/PNG etiket üretimi için `reportlab` + `python-barcode` / `qrcode` / `Pillow` kararlı ve taşınabilirdir.\n\n"
            "### Arayüz ve Önizleme Yaklaşımları\n"
            "- Gerçek milimetre ölçüsüne bağlı canlı etiket önizleme + şablon kaydetme (JSON) kullanıcı hatasını belirgin azaltır.\n"
            if is_label_app
            else "### Benzer Çözümler ve Yaklaşımlar\n"
            "- Modüler çekirdek + açık veri sözleşmesi kurmak test ve genişletilebilirliği hızlandırır.\n"
            "- Harici servis/donanım erişimleri adaptör katmanı arkasında izole edilmelidir.\n"
        )

        report = (
            f"# Araştırma Raporu: {prompt[:68]}\n\n"
            "> **Demo Çıktısı:** Canlı API anahtarıyla gerçek DuckDuckGo araması + sayfa okuması yapılır.\n\n"
            "## Özet\n"
            f"- Planlama kapsamı incelendi (`{today}`).\n"
            "- Benzer açık kaynak yaklaşımlar ve Python ekosistem seçenekleri karşılaştırıldı.\n"
            "- Çözümleme Ajanı için uygulanabilir mimari girdiler özetlendi.\n\n"
            f"{findings}\n"
            "## Riskler ve Belirsizlikler\n"
            "- Hedef yazıcı/ortam kısıtları Çözümleme Ajanı tarafından netleştirilmelidir.\n"
        )
        saved_path = self._save_report(prompt, report)
        await self.record_tool_call("write_file", saved_path.name, status="completed")
        return f"{report}\n---\n*Kaydedilen dosya: `outputs/{saved_path.name}`*"

    async def _generate_queries(self, prompt: str) -> list[str]:
        await self.set_status(AgentStatus.THINKING, "Arama sorguları hazırlanıyor")
        try:
            raw = await self.llm_client.complete(
                "Kısa ve odaklı web arama sorguları üreten yardımcısın.",
                f"{QUERY_GEN_PROMPT}\n\nKonu:\n{prompt}",
            )
            parsed = extract_json_block(raw)
            if parsed and isinstance(parsed.get("queries"), list):
                cleaned = [str(q).strip() for q in parsed["queries"] if str(q).strip()]
                if cleaned:
                    return cleaned[:3]
        except Exception as exc:
            await self.log(f"Sorgu üretiminde yedek sorgulara geçildi: {exc}", level="info")
        return _fallback_queries(prompt)

    async def _collect_web_sources(self, queries: list[str]) -> list[FetchedSource]:
        hits = []
        seen_urls: set[str] = set()
        for q in queries:
            await self.record_tool_call("search_web", q)
            results = await search_web(q, max_results=3)
            for item in results:
                if item.url in seen_urls:
                    continue
                seen_urls.add(item.url)
                hits.append(item)
                if len(hits) >= 6:
                    break
            if len(hits) >= 6:
                break

        if not hits:
            await self.log("Canlı web araması sonuç döndürmedi; rapor belirsizlik notuyla üretilecek.", level="info")
            return []

        await self.record_tool_call("fetch_page", f"{len(hits)} kaynak sayfa okunuyor")
        fetched = await asyncio.gather(*(fetch_source_excerpt(hit) for hit in hits))
        return list(fetched)

    def _build_synthesis_prompt(
        self,
        prompt: str,
        queries: list[str],
        sources: list[FetchedSource],
    ) -> str:
        today = datetime.now().strftime("%Y-%m-%d")
        lines = [
            f"Araştırma konusu ve Planlama talimatı:\n{prompt}",
            f"\nBugünün tarihi: {today}",
            f"Yapılan web aramaları: {', '.join(queries)}",
        ]
        if not sources:
            lines.append(
                "\nNOT: Canlı web araması erişim/ağ nedeniyle kaynak döndüremedi. "
                "Uydurma URL yazma; mevcut genel teknik bilgiyi ver ve 'Canlı web erişimi yapılamadı' diye Metod Notu ekle."
            )
            return "\n".join(lines)

        lines.append("\nDOĞRULANMIŞ WEB KAYNAKLARI:")
        for idx, src in enumerate(sources, start=1):
            status = "erişildi" if src.accessible else "erişilemedi"
            lines.append(
                f"[{idx}] {src.title}\nURL: {src.url} ({status})\nÖzet: {src.excerpt or src.snippet}\n"
            )
        return "\n".join(lines)

    def _save_report(self, prompt: str, content: str) -> Path:
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d")
        path = OUTPUTS_DIR / f"rapor-{_slugify(prompt)}-{stamp}.md"
        path.write_text(content.strip() + "\n", encoding="utf-8")
        return path
