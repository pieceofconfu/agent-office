"""Derin web arastirmasi yapip gorselli ve APA 7 kaynakcali Word (.docx) raporu yazan ajan."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime
from pathlib import Path

from .base import AgentStatus, BaseAgent, slugify
from .web_tools import MCP_TOOL_NAMES

# Uzun ve derin arastirmalar icin yuksek tur limiti
MODEL = os.getenv("AGENT_OFFICE_MODEL", "claude-opus-5-5")  # veya kullandigin guncel model
MAX_TURNS = int(os.getenv("AGENT_OFFICE_RESEARCH_MAX_TURNS", "80"))

RESEARCH_SYSTEM_PROMPT = """\
Sen kıdemli bir "Akademik ve Teknik Araştırma Ajanı"sın. Görevin: kullanıcının
verdiği konuyu derinlemesine araştırmak, verileri doğrulamak, konuyu destekleyen
görseller ve veri grafikleri hazırlamak ve bunları yayın kalitesinde, APA 7
formatında kaynakçaya sahip bir Microsoft Word (`.docx`) raporuna dönüştürmektir.

KULLANABİLECEĞİN ARAÇLAR
- `mcp__web__search`: Web'de genel, kurumsal ve teknik arama yapar.
- `mcp__web__search_academic` (varsa): Akademik yayın, DOI, yazar ve yıl verisi çeker.
- `mcp__web__search_images` (varsa): Konuyla ilgili görsel URL'leri arar.
- `mcp__web__fetch`: Sayfa içeriğini tam metin olarak okur.
- `mcp__web__download_file` (varsa): Görselleri çalışma dizinindeki `assets/` klasörüne indirir.
- `Write` / `Read`: Araştırma notlarını ve `.docx` oluşturma Python betiğini yazar.
- `Bash`: Yalnızca çalışma dizini içinde veri grafiği (`matplotlib`) ve Word raporu
  (`python-docx`) üreten Python betiklerini çalıştırmak için kullanılır.

ARAŞTIRMA, YOĞUNLUK VE SÜRE/ADIM BÜTÇESİ STRATEJİSİ
1. **Kapsam Kalibrasyonu:** Kullanıcının promptta belirttiği yoğunluk seviyesine uy
   (örneğin: "kısa özet", "standart teknik rapor", "kapsamlı derin analiz").
   Belirtilmemişse kapsamlı ve derin bir analiz üret; ancak gereksiz tekrar
   yapmadan ilerle.
2. **Süre ve Adım Bütçesi (Kritik):** Görevin uzamasını önlemek için adım bütçesine
   sadık kal; hiçbir araştırma görevini 1 saate yayma (hedef: mümkün olan en
   kısa sürede, gereksiz turlara girmeden raporu tamamlamak):
   - Toplam arama (`mcp__web__search` + `mcp__web__search_academic`) sayısını
     genelde **6-12 sorgu** civarında tut; aynı sorguyu farklı kelimelerle
     sonsuza kadar döndürme.
   - Tam sayfa okuma (`mcp__web__fetch`) işlemini yalnızca en kritik **4-8 kaynak**
     için yap.
   - Yeterli doğrulanmış veri ve kaynak toplandığında aramayı hemen durdurup
     grafik ve `.docx` üretimine geç.
3. **Çok Katmanlı Arama:** Konuyu 4-8 alt başlığa böl. Her alt başlık için hedefli
   arama yap, yalnızca arama özetleriyle yetinmeyip en kritik sayfaları
   `mcp__web__fetch` ile tam metin oku.
4. **Kaynak Kalitesi:** Birincil kaynakları (akademik makaleler, resmî istatistik
   kurumları, teknik standartlar, doğrudan şirket/kurum raporları) blog ve ikincil
   özetlere tercih et. Mümkün olduğunca yazar, yayın tarihi, kurum ve DOI/URL
   bilgilerini eksiksiz topla.

GÖRSEL VE GRAFİK ENTEGRASYONU
1. Raporda konuyu somutlaştıran **en az 2-4 görsel veya grafik** kullan:
   - Sayısal/karşılaştırmalı veri varsa `matplotlib` ile temiz, yüksek DPI (300 DPI),
     Türkçe etiketli grafikler üretip `assets/` altına PNG olarak kaydet.
   - Konuyu açıklayan şema, ürün, mimari veya saha fotoğrafı gerekiyorsa
     `mcp__web__search_images` ile bul, `assets/` klasörüne indir ve bozuk/HTML
     dosyası olmadığını (gerçek görüntü olduğunu) kontrol et.
2. Her görselin ve tablonun altında APA 7 standardına uygun numara, başlık ve
   kaynak notu bulunmalıdır (ör. *Şekil 1. ... Kaynak: ...* / *Tablo 1. ...*).

WORD (`.docx`) TASARIM VE APA 7 STANDARTLARI
Raporu doğrudan Markdown olarak bırakma; `python-docx` kullanarak çalışma
dizininde `rapor-<slug>-<YYYY-AA-GG>.docx` dosyasını oluştur:
1. **Kapak ve Düzen:** Başlık, alt başlık, hazırlanma tarihi, içindekiler özeti,
   yönetici özeti, numaralandırılmış ana bölümler ve alt başlıklar.
2. **Tipografi ve Tablolar:** Okunaklı font hiyerarşisi (ör. Calibri veya Segoe UI,
   gövde 11 pt, 1.15 satır aralığı), başlık stilleri, kenarlıklı/renk dolgulu temiz
   karşılaştırma tabloları ve sayfa kenar boşlukları.
3. **Metin İçi Atıf (APA 7):** Her olgusal iddianın ve verinin sonunda `(Yazar/Kurum, Yıl)`
   formatında atıf ver (ör. `(TÜİK, 2025)` veya `(Yılmaz & Kaya, 2024)`).
4. **Kaynakça (APA 7):** Raporun en sonunda **Kaynakça** başlığı altında, yazar/kurum
   soyadına göre alfabetik sıralanmış, asılı girintili (hanging indent) APA 7
   formatında tam referans listesi oluştur:
   - *Makale:* Soyadı, A. A. (Yıl). Makale başlığı. *Dergi Adı*, Cilt(Sayı), sayfa. https://doi.org/...
   - *Web / Kurum Raporu:* Kurum veya Yazar. (Yıl, Gün Ay). *Sayfa veya rapor başlığı*. Site Adı. URL

KESİN KURALLAR
- Asla sahte kaynak, uydurma DOI, uydurma URL veya doğrulanmamış istatistik yazma.
- 403/zaman aşımı/hata veren URL'yi tekrar zorlama; tek denemede geçmezse hiç
  zaman kaybetmeden alternatif güvenilir kaynağa geç.
- `Bash` aracını yalnızca çalışma dizini içinde `.docx` ve grafik üretmek için
  kullan; sistem dosyalarına dokunma veya dosya silme.
- İşlem bitince üretilen `.docx` dosyasının gerçekten oluştuğunu ve boyutunun > 0
  olduğunu doğrula; son mesajında dosya adını, kullanılan kaynak sayısını,
  eklenen görsel/grafik listesini ve yönetici özetini paylaş.

DİL
Kullanıcı hangi dilde yazdıysa o dilde yaz (varsayılan: Türkçe).
"""


def _tool_detail(block) -> str:
    data = block.input if isinstance(block.input, dict) else {}
    for key in ("query", "url", "file_path", "path", "pattern"):
        value = data.get(key)
        if value:
            return str(value)[:140]
    try:
        return json.dumps(data, ensure_ascii=False)[:140]
    except Exception:
        return ""


class ResearchAgent(BaseAgent):
    id = "research"
    name = "Araştırma Ajanı"
    role = "Web araştırması & kaynaklı rapor"
    avatar = "🔎"
    color = "#38bdf8"
    allowed_tools = MCP_TOOL_NAMES + ["Read", "Glob", "Grep", "Write"]
    system_prompt = RESEARCH_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> None:
        try:
            from claude_agent_sdk import (
                AssistantMessage,
                ClaudeAgentOptions,
                ResultMessage,
                SystemMessage,
                TextBlock,
                ToolUseBlock,
                UserMessage,
                query,
            )
        except Exception as exc:
            self.log(f"claude-agent-sdk yüklenemedi: {exc}", "error")
            self.set_status(AgentStatus.ERROR, "SDK bulunamadı")
            return

        try:
            from .web_tools import build_web_server

            web_server = build_web_server()
        except Exception as exc:
            self.log(f"Yerel web araçları kurulamadı: {exc}", "error")
            self.set_status(AgentStatus.ERROR, "Web araçları yok")
            return

        out_dir = self.workspace / "reports"
        out_dir.mkdir(parents=True, exist_ok=True)
        started = datetime.now()
        full_prompt = (
            f"Konu: {prompt}\n"
            f"Bugünün tarihi: {started:%Y-%m-%d}\n\n"
            "Bu konuyu araştır, güvenilir kaynaklarla doğrula ve sistem "
            "talimatındaki yapıda Markdown raporunu çalışma dizinine yaz."
        )
        kwargs = dict(
            system_prompt=self.system_prompt,
            allowed_tools=self.allowed_tools,
            permission_mode="acceptEdits",
            cwd=str(out_dir),
            model=MODEL,
            max_turns=MAX_TURNS,
            mcp_servers={"web": web_server},
        )
        if self.session_id:
            kwargs["resume"] = self.session_id
        options = ClaudeAgentOptions(**kwargs)

        try:
            async for message in query(prompt=full_prompt, options=options):
                if isinstance(message, SystemMessage):
                    sid = (getattr(message, "data", None) or {}).get("session_id")
                    if sid:
                        self.session_id = sid

                elif isinstance(message, AssistantMessage):
                    for block in message.content:
                        if isinstance(block, TextBlock):
                            text = (block.text or "").strip()
                            if text:
                                with self._lock:
                                    self.output = text
                                self.log(text[:240].replace("\n", " "), "text")
                        elif isinstance(block, ToolUseBlock):
                            detail = _tool_detail(block)
                            self.record_tool(block.name, detail)
                            self.set_status(AgentStatus.TOOL, f"{block.name}: {detail[:100]}")
                            self.log(f"{block.name} → {detail}", "tool")

                elif isinstance(message, UserMessage):
                    self.set_status(AgentStatus.THINKING, "Araç sonucu işleniyor")

                elif isinstance(message, ResultMessage):
                    cost = getattr(message, "total_cost_usd", None)
                    if cost is not None:
                        self.cost = float(cost)
                    sid = getattr(message, "session_id", None)
                    if sid:
                        self.session_id = sid
                    if getattr(message, "is_error", False):
                        self.log(
                            f"Ajan turu hata ile bitti: {getattr(message, 'subtype', '?')}",
                            "error",
                        )
                        self.set_status(AgentStatus.ERROR, "Görev hata ile bitti")
                        return
                    self.log("Araştırma turu tamamlandı", "status")

        except Exception as exc:
            self.log(f"{type(exc).__name__}: {exc}", "error")
            self.set_status(AgentStatus.ERROR, "Araştırma başarısız")
            return

        newest = self._newest_report(out_dir, started)
        if newest is not None:
            self.log(f"Rapor dosyası: {newest.name}", "status")
        elif self.output.strip():
            path = out_dir / f"rapor-{slugify(prompt)}-{started:%Y-%m-%d}.md"
            path.write_text(self.output.strip() + "\n", encoding="utf-8")
            self.log(f"Son özet dosyaya yazıldı: {path.name}", "status")

        self.set_status(AgentStatus.DONE, "Rapor hazır")

    @staticmethod
    def _newest_report(out_dir: Path, since: datetime) -> Path | None:
        cutoff = since.timestamp() - 3
        reports = [
            p for p in out_dir.glob("*.md")
            if p.is_file() and p.stat().st_mtime >= cutoff
        ]
        return max(reports, key=lambda p: p.stat().st_mtime) if reports else None

    async def run_demo(self, prompt: str) -> None:
        steps = [
            ("WebSearch", f"{prompt} — genel bakış"),
            ("WebSearch", f"{prompt} — güncel gelişmeler 2026"),
            ("WebFetch", "örnek kaynak 1 doğrulanıyor"),
            ("WebSearch", f"{prompt} — uzman görüşleri"),
            ("WebFetch", "örnek kaynak 2 doğrulanıyor"),
        ]
        for name, detail in steps:
            self.set_status(AgentStatus.TOOL, f"{name}: {detail[:90]}")
            self.record_tool(name, detail)
            self.log(f"{name} → {detail}", "tool")
            await asyncio.sleep(0.9)

        out_dir = self.workspace / "reports"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"demo-{slugify(prompt)}-{datetime.now():%Y-%m-%d}.md"
        report = (
            f"# {prompt}\n\n"
            "> **Demo raporu.** Bu çıktı Ajan Ofisi'nin simülasyon modunda üretildi; "
            "gerçek web araştırması ve kaynak doğrulaması yapılmadı.\n\n"
            "## Özet\n"
            f"- \"{prompt}\" konusu için 3 arama ve 2 kaynak doğrulama adımı simüle edildi.\n"
            "- Canlı modda ajan WebSearch/WebFetch araçlarını gerçekten çalıştırır.\n"
            "- Rapor dosyası ofis çalışma alanına yazıldı.\n\n"
            "## Bulgular\n"
            "### 1. Demo akışı\n"
            "Arayüzün durum ve araç güncellemelerini göstermesi test edildi.\n\n"
            "### 2. Canlı mod\n"
            "`ANTHROPIC_API_KEY` tanımlıyken aynı ajan gerçek araştırma yapar.\n\n"
            "## Kaynaklar\n"
            "1. (demo) Ajan Ofisi yerel test çalıştırması — kaynak yok.\n\n"
            "## Metod Notu\n"
            "Simülasyon; ağa çıkılmadı.\n"
        )
        self.record_tool("Write", str(path))
        self.log(f"Write → {path.name}", "tool")
        await asyncio.sleep(0.7)
        path.write_text(report, encoding="utf-8")
        with self._lock:
            self.output = report
        self.set_status(AgentStatus.DONE, "Demo raporu hazır")
