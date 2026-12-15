"""Metin düzenleme ve özetleme uzmanı ajan."""
from __future__ import annotations

import asyncio
import os
from datetime import datetime

from .base import AgentStatus, BaseAgent, slugify

MODEL = os.getenv("AGENT_OFFICE_MODEL", "claude-opus-5-5")
MAX_TURNS = int(os.getenv("AGENT_OFFICE_EDITOR_MAX_TURNS", "6"))

EDITOR_SYSTEM_PROMPT = """\
Sen deneyimli bir Türkçe editörsün. Kullanıcının verdiği metni veya isteği
profesyonel bir Markdown çıktısına dönüştürürsün.

KURALLAR
1. Anlamı değiştirme; gereksiz tekrarları temizle, akışı düzelt, başlıklar ekle.
2. Yazım ve noktalama hatalarını düzelt; terimleri tutarlı kullan.
3. Çıktı: `# <Başlık>`, `## Özet` (en fazla 5 madde), `## Düzenlenmiş Metin`,
   `## Değişiklik Notları` (3-6 madde).
4. Araç kullanma, dosya yazma, kod çalıştırma. Yalnızca Markdown metnini döndür.
5. Metin çok kısaysa bile yapıyı koru; uydurma bilgi ekleme.
"""


class EditorAgent(BaseAgent):
    id = "editor"
    name = "Editör Ajanı"
    role = "Metin düzenleme & özetleme"
    avatar = "✍️"
    color = "#f59e0b"
    allowed_tools: list[str] = []
    system_prompt = EDITOR_SYSTEM_PROMPT

    async def run_live(self, prompt: str) -> None:
        try:
            from claude_agent_sdk import (
                AssistantMessage,
                ClaudeAgentOptions,
                ResultMessage,
                SystemMessage,
                TextBlock,
                query,
            )
        except Exception as exc:
            self.log(f"claude-agent-sdk yüklenemedi: {exc}", "error")
            self.set_status(AgentStatus.ERROR, "SDK bulunamadı")
            return

        out_dir = self.workspace / "outputs"
        out_dir.mkdir(parents=True, exist_ok=True)
        kwargs = dict(
            system_prompt=self.system_prompt,
            allowed_tools=[],
            permission_mode="acceptEdits",
            cwd=str(out_dir),
            model=MODEL,
            max_turns=MAX_TURNS,
        )
        if self.session_id:
            kwargs["resume"] = self.session_id
        options = ClaudeAgentOptions(**kwargs)

        final_text = ""
        try:
            async for message in query(prompt=prompt, options=options):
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
                                self.log("Düzenleme metni üretildi", "text")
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
            self.set_status(AgentStatus.ERROR, "Düzenleme başarısız")
            return

        if final_text:
            path = out_dir / f"duzenleme-{slugify(prompt)}-{datetime.now():%Y-%m-%d-%H%M}.md"
            path.write_text(final_text.strip() + "\n", encoding="utf-8")
            self.log(f"Çıktı dosyası: {path.name}", "status")
        else:
            self.log("Model metin döndürmedi", "error")
            self.set_status(AgentStatus.ERROR, "Boş çıktı")
            return

        self.set_status(AgentStatus.DONE, "Düzenleme hazır")

    async def run_demo(self, prompt: str) -> None:
        steps = [
            ("Metin okunuyor", 0.6),
            ("Yapı ve başlıklar çıkarılıyor", 0.8),
            ("Yazım ve akış düzeltiliyor", 1.0),
            ("Özet ve değişiklik notları yazılıyor", 0.7),
        ]
        for note, pause in steps:
            self.set_status(AgentStatus.THINKING, note)
            self.log(note, "status")
            await asyncio.sleep(pause)

        excerpt = prompt.strip().replace("\n", " ")
        if len(excerpt) > 280:
            excerpt = excerpt[:277] + "..."
        output = (
            "# Düzenlenmiş Metin\n\n"
            "> **Demo çıktısı.** Bu, Editör Ajanı'nın simülasyon modundaki örneğidir; "
            "canlı modda model gerçek düzenleme yapar.\n\n"
            "## Özet\n"
            f"- Girdi: \"{excerpt}\"\n"
            "- Yapı başlıklara ayrıldı ve akış sadeleştirildi.\n"
            "- Değişiklik notları çıkarıldı.\n\n"
            "## Düzenlenmiş Metin\n"
            f"{prompt.strip()}\n\n"
            "## Değişiklik Notları\n"
            "- Giriş cümlesi netleştirildi.\n"
            "- Başlık hiyerarşisi eklendi.\n"
            "- Tekrarlar temizlendi.\n"
        )

        out_dir = self.workspace / "outputs"
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"demo-duzenleme-{slugify(prompt)}-{datetime.now():%Y-%m-%d-%H%M}.md"
        self.record_tool("Write", str(path))
        self.log(f"Write → {path.name}", "tool")
        await asyncio.sleep(0.5)
        path.write_text(output, encoding="utf-8")
        with self._lock:
            self.output = output
        self.set_status(AgentStatus.DONE, "Demo düzenlemesi hazır")
