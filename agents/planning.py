"""Araştırma raporunu uygulanabilir bir başlangıç ve ilerleme planına dönüştüren ajan."""
from __future__ import annotations

import asyncio
import json
import os
import re
from datetime import datetime
from pathlib import Path

from .base import AgentStatus, BaseAgent, slugify

MODEL = os.getenv("AGENT_OFFICE_MODEL", "claude-opus-5-5")
MAX_TURNS = int(os.getenv("AGENT_OFFICE_PLANNING_MAX_TURNS", "24"))


PLANNING_SYSTEM_PROMPT = """\
Sen kıdemli bir "Planlama Ajanı"sın. Görevin: kullanıcının verdiği araştırma
raporunu (dosya yolu veya doğrudan metin) okuyup, "nereden başlamalıyım, nasıl
ilerlemeliyim?" sorusuna net, uygulanabilir, adımlı ve odaklanmış bir
**başlangıç ve ilerleme planı** ile yanıt vermektir.

Bu bir rapor yazma görevi DEĞİLDİR. Destan gibi uzun metinler, tekrar eden
özetler veya genel geçer tavsiyeler yazma. Kısa, taranabilir ve eyleme dönük kal.

KULLANABİLECEĞİN ARAÇLAR
- `Read`: Verilen dosya yolundaki raporu/metni okur. Kullanıcı bir yol verdiyse
  önce mutlaka bu araçla dosyayı oku; raporu tahmin etme.
- `Glob` / `Grep`: Çalışma dizinindeki ilgili rapor/not dosyalarını bulmak veya
  metin içinde anahtar bölümleri aramak için.
- `Write`: Yalnızca gerekliyse yardımcı betik/not yazmak için (Markdown planı
  sistem otomatik kaydeder; onu ayrıca Write ile yazma).
- `Bash`: Yalnızca çalışma dizini içinde `python-docx` ile Word plan dosyası
  üretmek için. Sistem dosyalarına dokunma, dosya silme.

ÇALIŞMA AKIŞI
1. **Oku ve indirge:** Verilen raporu/dosyayı oku. Ana hedefi tek cümlede ve en
   kritik 3-5 bulguyu kısa maddelerle çıkar. Raporda olmayan bilgi uydurma.
2. **Başlangıç noktası belirle:** Kullanıcının sorusuna göre ilk yarım günde
   yapılabilecek en somut adımı tarif et.
3. **Aşamalara böl:** İlerlemeyi mantıklı, birbirini izleyen 3-5 aşamaya ayır;
   her aşamanın amacını, yapılacak işi ve "bitti" ölçütünü yaz.
4. **Riskleri işaretle:** Planı bozabilecek en önemli 2-4 engeli/kararı ve her
   biri için kısa bir önlem veya alternatif belirt.
5. **Kapsamı koru:** Kullanıcı aksini istemedikçe 1 sayfayı geçme. Uzun alıntı,
   kaynakça veya raporun tamamının özetini ekleme.

ÇIKTI FORMATI (kesin)
Yanıtını yalnızca aşağıdaki başlıklarla Markdown olarak ver; başka giriş/kapanış
cümlesi ekleme:

# Plan: <kısa ve anlamlı başlık>

## Hedef ve Kritik Bulgular
- Ana hedef: <tek cümle>
- <kritik bulgu 1>
- <kritik bulgu 2>
- <kritik bulgu 3>

## Hemen Şimdi Başla (İlk Adım)
- **İlk adım:** <somut, tek bir eylem>
- **Neden:** <neden bu adım önce geliyor>
- **Bitti ölçütü:** <ne olunca bu adım tamam sayılır>

## Aşamalı İlerleme Planı
1. **Aşama 1 — <ad>:** <yapılacak iş> — *Bitti ölçütü:* <ölçüt>
2. **Aşama 2 — <ad>:** <yapılacak iş> — *Bitti ölçütü:* <ölçüt>
3. **Aşama 3 — <ad>:** <yapılacak iş> — *Bitti ölçütü:* <ölçüt>

## Dikkat Edilecek Noktalar / Kilit Kararlar
- **<risk veya karar>:** <etkisi> — *Önlem/alternatif:* <kısa önlem>

WORD (.docx) ÇIKTISI
Kullanıcı açıkça Word/.docx dosyası isterse:
1. Yukarıdaki planı `python-docx` ile çalışma dizinindeki `outputs/` klasörüne
   `plan-<slug>-<YYYY-AA-GG>.docx` adıyla yaz.
2. Belgeyi sade tut: başlık stilleri, madde işaretleri, okunaklı gövde metni
   (11 pt), gereksiz kapak/süsleme yok. Türkçe karakterleri koru.
3. `.docx` üretimini `Bash` ile kısa bir Python betiği çalıştırarak yap; betiği
   çalışma dizininde geçici olarak oluşturup iş bitince silebilirsin.
4. Dosyanın gerçekten oluştuğunu ve boyutunun > 0 olduğunu doğrula, adını son
   mesajında belirt.
Word istenmediyse `.docx` üretmeye çalışma; yalnızca Markdown planı döndür.

DİL
Kullanıcı hangi dilde yazdıysa o dilde yaz (varsayılan: Türkçe).
"""

DOCX_KEYWORDS = (
    "docx", ".doc", "word", "word dosya", "word belgesi", "belge olarak",
    "doküman olarak",
)


def wants_docx(prompt: str) -> bool:
    """Promptta Word/.docx çıktısı açıkça istenmiş mi?"""
    low = prompt.casefold()
    return any(keyword in low for keyword in DOCX_KEYWORDS)


def plan_slug(prompt: str) -> str:
    """Dosya yolu verildiyse dosya adından, yoksa prompttan kısa bir slug üret."""
    match = re.search(
        r"[^\s\"']+\.(?:md|txt|docx|pdf|rtf)\b", prompt, flags=re.IGNORECASE
    )
    if match:
        candidate = Path(match.group(0)).stem
        # Rapor adı zaten tarih taşıyorsa çıktı adında iki kez tekrarlama.
        candidate = re.sub(r"[-_]\d{4}[-_]\d{2}[-_]\d{2}$", "", candidate)
        if candidate:
            return slugify(candidate)
    return slugify(prompt)


def _tool_detail(block) -> str:
    data = block.input if isinstance(block.input, dict) else {}
    for key in ("file_path", "path", "pattern", "query"):
        value = data.get(key)
        if value:
            return str(value)[:140]
    try:
        return json.dumps(data, ensure_ascii=False)[:140]
    except Exception:
        return ""


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()
    return text


def write_plan_docx(markdown: str, path: Path, title: str = "Plan") -> bool:
    """Basit Markdown planını python-docx ile okunaklı bir Word belgesine yazar.

    python-docx kurulu değilse False döner; ajan bunu loglayıp Markdown ile devam eder.
    """
    try:
        from docx import Document
        from docx.shared import Pt
    except Exception:
        return False

    try:
        doc = Document()
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)

        for raw in markdown.splitlines():
            line = raw.rstrip()
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("# "):
                doc.add_heading(stripped[2:].strip() or title, level=0)
            elif stripped.startswith("## "):
                doc.add_heading(stripped[3:].strip(), level=1)
            elif stripped.startswith("### "):
                doc.add_heading(stripped[4:].strip(), level=2)
            elif re.match(r"^[-*]\s+", stripped):
                text = re.sub(r"^[-*]\s+", "", stripped)
                doc.add_paragraph(_clean_inline(text), style="List Bullet")
            elif re.match(r"^\d+[.)]\s+", stripped):
                text = re.sub(r"^\d+[.)]\s+", "", stripped)
                doc.add_paragraph(_clean_inline(text), style="List Number")
            else:
                doc.add_paragraph(_clean_inline(stripped))

        path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(path))
        return True
    except Exception:
        return False


def _clean_inline(text: str) -> str:
    """`**kalın**` ve backtick işaretlerini Word metnine sadeleştir."""
    text = text.replace("**", "").replace("`", "")
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


class PlanningAgent(BaseAgent):
    id = "planning"
    name = "Planlama Ajanı"
    role = "Başlangıç & ilerleme planı"
    avatar = "🗺️"
    color = "#22c55e"
    allowed_tools = ["Read", "Glob", "Grep", "Write", "Bash"]
    system_prompt = PLANNING_SYSTEM_PROMPT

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

        out_dir = self.workspace / "outputs"
        out_dir.mkdir(parents=True, exist_ok=True)
        started = datetime.now()
        docx_wanted = wants_docx(prompt)
        full_prompt = (
            f"Görev: {prompt}\n"
            f"Bugünün tarihi: {started:%Y-%m-%d}\n"
            f"Word/.docx çıktısı isteniyor: {'evet' if docx_wanted else 'hayır'}\n\n"
            "Verilen raporu (yol verildiyse Read ile) oku ve sistem talimatındaki "
            "başlıklarla kısa, adımlı başlangıç/ilerleme planını üret."
        )
        kwargs = dict(
            system_prompt=self.system_prompt,
            allowed_tools=self.allowed_tools,
            permission_mode="acceptEdits",
            cwd=str(self.workspace),
            model=MODEL,
            max_turns=MAX_TURNS,
        )
        if self.session_id:
            kwargs["resume"] = self.session_id
        options = ClaudeAgentOptions(**kwargs)

        final_text = ""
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
                                final_text = text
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
        except Exception as exc:
            self.log(f"{type(exc).__name__}: {exc}", "error")
            self.set_status(AgentStatus.ERROR, "Plan oluşturma başarısız")
            return

        plan_md = _strip_code_fence(final_text)
        if not plan_md:
            self.log("Model plan metni döndürmedi", "error")
            self.set_status(AgentStatus.ERROR, "Boş çıktı")
            return

        with self._lock:
            self.output = plan_md

        md_path = out_dir / f"plan-{plan_slug(prompt)}-{started:%Y-%m-%d}.md"
        md_path.write_text(plan_md + "\n", encoding="utf-8")
        self.log(f"Plan dosyası: {md_path.name}", "status")

        if docx_wanted:
            self._ensure_docx(plan_md, out_dir, prompt, started)

        self.set_status(AgentStatus.DONE, "Plan hazır")

    def _ensure_docx(
        self, plan_md: str, out_dir: Path, prompt: str, started: datetime
    ) -> None:
        """Model .docx üretmediyse aynı plandan yerel olarak güvenli biçimde üret."""
        cutoff = started.timestamp() - 3
        existing = [
            p for p in out_dir.glob("plan-*.docx")
            if p.is_file() and p.stat().st_mtime >= cutoff and p.stat().st_size > 0
        ]
        if existing:
            newest = max(existing, key=lambda p: p.stat().st_mtime)
            self.log(f"Word plan dosyası: {newest.name}", "status")
            return

        docx_path = out_dir / f"plan-{plan_slug(prompt)}-{started:%Y-%m-%d}.docx"
        self.record_tool("Bash", f"python-docx → {docx_path.name}")
        if write_plan_docx(plan_md, docx_path, title="Plan"):
            self.log(f"Word plan dosyası: {docx_path.name}", "status")
        else:
            self.log(
                "python-docx bulunamadı; .docx üretilemedi (plan Markdown olarak kaydedildi).",
                "error",
            )

    async def run_demo(self, prompt: str) -> None:
        steps = [
            ("Rapor bağlamı okunuyor", 0.7),
            ("Ana hedef ve kritik bulgular çıkarılıyor", 0.8),
            ("İlk adım ve aşamalar sıralanıyor", 0.9),
            ("Riskler ve kilit kararlar işaretleniyor", 0.7),
        ]
        for note, pause in steps:
            self.set_status(AgentStatus.THINKING, note)
            self.log(note, "status")
            await asyncio.sleep(pause)

        excerpt = prompt.strip().replace("\n", " ")
        if len(excerpt) > 240:
            excerpt = excerpt[:237] + "..."
        plan_md = (
            "# Plan: Raporu eyleme dönüştürme\n\n"
            "> **Demo planı.** Bu çıktı Ajan Ofisi'nin simülasyon modunda üretildi; "
            "gerçek rapor okuması yapılmadı.\n\n"
            "## Hedef ve Kritik Bulgular\n"
            "- Ana hedef: Verilen raporu kısa vadeli, uygulanabilir adımlara bölmek.\n"
            f"- Girdi: \"{excerpt}\"\n"
            "- Canlı modda ajan raporu `Read` ile açar ve bulguları buradan çıkarır.\n"
            "- Plan, tek seferde değil aşamalar hâlinde ilerlemeyi önerir.\n\n"
            "## Hemen Şimdi Başla (İlk Adım)\n"
            "- **İlk adım:** Raporun ana hedefini tek cümleye indir ve bugün "
            "tamamlanabilecek ilk somut işi seç.\n"
            "- **Neden:** Net bir hedef olmadan sonraki adımlar dağılır.\n"
            "- **Bitti ölçütü:** Tek cümlelik hedef ve tek maddelik ilk iş yazılı.\n\n"
            "## Aşamalı İlerleme Planı\n"
            "1. **Aşama 1 — Netleştir:** Hedefi, kapsamı ve başarı ölçütünü yaz. "
            "— *Bitti ölçütü:* Kapsam dışı maddeler işaretli.\n"
            "2. **Aşama 2 — İlk somut çıktı:** En kritik bulgudan küçük bir "
            "uygulama/demo üret. — *Bitti ölçütü:* Çalışan ilk sürüm var.\n"
            "3. **Aşama 3 — Doğrula ve genişlet:** Sonucu gözden geçir, eksikleri "
            "kapat. — *Bitti ölçütü:* Gözden geçirme notları kapatıldı.\n\n"
            "## Dikkat Edilecek Noktalar / Kilit Kararlar\n"
            "- **Kapsam kayması:** Rapordaki her bulguya aynı anda saldırmak "
            "planı kilitler — *Önlem:* İlk sürümde tek hedefe odaklan.\n"
            "- **Belirsiz başarı ölçütü:** İlerleme ölçülemez — *Önlem:* Her "
            "aşamaya 'bitti' tanımı yaz.\n"
        )

        out_dir = self.workspace / "outputs"
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now()
        path = out_dir / f"plan-{plan_slug(prompt)}-{stamp:%Y-%m-%d-%H%M}.md"
        self.record_tool("Write", str(path))
        self.log(f"Write → {path.name}", "tool")
        await asyncio.sleep(0.5)
        path.write_text(plan_md, encoding="utf-8")
        with self._lock:
            self.output = plan_md

        if wants_docx(prompt):
            docx_path = out_dir / f"plan-{plan_slug(prompt)}-{stamp:%Y-%m-%d}.docx"
            self.record_tool("Bash", f"python-docx → {docx_path.name}")
            if write_plan_docx(plan_md, docx_path, title="Plan"):
                self.log(f"Word plan dosyası: {docx_path.name}", "status")
            else:
                self.log(
                    "python-docx bulunamadı; demo .docx üretilemedi.", "error"
                )

        self.set_status(AgentStatus.DONE, "Demo planı hazır")
