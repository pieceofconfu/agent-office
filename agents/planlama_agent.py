"""Authoritative Planning Agent: scope, stage selection, and deviation governance."""
from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path

from core.base_agent import BaseAgent
from core.models import AgentStatus
from core.pipeline_models import (
    PIPELINE_STAGE_ORDER,
    PipelinePlan,
    RevisionDecision,
    TestVerdict,
    extract_json_block,
    normalize_stage_list,
)

OUTPUTS_DIR = Path(__file__).resolve().parent.parent / "outputs"
DOCX_HINTS = ("docx", "word", "belge olarak", "doküman olarak")

PLANLAMA_SYSTEM_PROMPT = """\
Sen "Planlama Ajanı"sın ve çoklu-ajan ofisinin TEK OTORİTESİ konumundasın.
Görevin:
1. Kullanıcının isteğini netleştirip kısa, ölçülebilir bir başlangıç dokümantasyonu çıkarmak.
2. Yalnızca gerçekten gerekli olan aşamaları seçmek (gereksiz aşamaları gerekçesiyle atlamak).
3. Test veya diğer ajanlar hata/sapma bildirdiğinde kök nedeni analiz edip revizyon kararı vermek.
"""

PIPELINE_PLAN_PROMPT = """\
Kullanıcı isteğini analiz et ve SADECE aşağıdaki JSON formatında geçerli bir yanıt ver (kod bloğu içinde olabilir):
{
  "title": "Kısa proje/görev başlığı",
  "requirement_doc": "Markdown formatında kısa başlangıç dokümantasyonu (Amaç, Kapsam, Kabul Ölçütleri, Kapsam Dışı)",
  "selected_stages": ["arastirma", "cozumleme", "kodlama_backend", "kodlama_frontend", "sadelestirme", "test", "aciklama"],
  "skipped_stages": {"asama_adi": "Neden atlandığının tek cümlelik gerekçesi"},
  "stage_instructions": {"asama_adi": "O ajanın kesin kapsam ve teslim talimatı"}
}

Kurallar:
- Kullanılabilir aşama kimlikleri YALNIZCA: arastirma, cozumleme, kodlama_backend, kodlama_frontend, sadelestirme, test, aciklama.
- Küçük bir düzeltme/değişiklikse gereksiz aşamaları (ör. arastirma, cozumleme veya aciklama) mutlaka atla ve skipped_stages içine gerekçesini yaz.
- Yeni bir uygulama, çok dosyalı özellik veya mimari değişiklikte test sonrası kullanıcıya net özet için aciklama aşamasını dahil et.
- Kodlama seçildiyse sadelestirme ve test aşamalarını mutlaka ekle.
"""

REVISION_REVIEW_PROMPT = """\
Sen Tek Otorite Planlama Ajanısın. Test Ajanı ilk dokümantasyondan sapma veya hata bildirdi.
Kök nedeni değerlendir ve SADECE şu JSON formatında revizyon kararı ver:
{
  "root_cause": "Kök nedenin kısa özeti",
  "action_summary": "Alınan revizyon kararı",
  "rerun_stages": ["kodlama_backend", "sadelestirme", "test"],
  "stage_instructions": {"asama_adi": "Revizyon için kesin talimat"}
}
Kurallar:
- Yalnızca gerekli aşamaları yeniden çalıştır (genellikle ilgili kodlama ajanı + sadelestirme + test).
- Tüm pipeline'ı gereksiz yere baştan başlatma.
"""


def _slugify(text: str) -> str:
    trans = str.maketrans("çğıöşüâîû", "cgiosuaiu")
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.lower().translate(trans)).strip("-")
    return cleaned[:48] or "plan"


def _wants_docx(prompt: str) -> bool:
    low = prompt.casefold()
    return any(hint in low for hint in DOCX_HINTS)


def _write_docx(markdown: str, path: Path) -> bool:
    try:
        from docx import Document
        from docx.shared import Pt
    except Exception:
        return False

    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    for raw in markdown.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=0)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=1)
        elif re.match(r"^[-*]\s+", line):
            text = re.sub(r"^[-*]\s+", "", line).replace("**", "").replace("`", "")
            doc.add_paragraph(text, style="List Bullet")
        elif re.match(r"^\d+[.)]\s+", line):
            text = re.sub(r"^\d+[.)]\s+", "", line).replace("**", "").replace("`", "")
            doc.add_paragraph(text, style="List Number")
        else:
            doc.add_paragraph(line.replace("**", "").replace("`", ""))

    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return True


def _heuristic_plan(prompt: str) -> PipelinePlan:
    """Deterministic fallback / demo planner that chooses only needed stages."""
    low = prompt.casefold()
    title = prompt.strip().splitlines()[0][:64]

    small_ui_hints = ("buton", "renk", "yazı", "metin düzelt", "küçük", "stil", "css", "başlık")
    backend_only_hints = ("api", "endpoint", "betik", "script", "veritabanı", "sql", "servis")
    frontend_hints = ("arayüz", "ui", "ekran", "sayfa", "form", "uygulama", "etiket", "panel")

    is_small_ui = any(h in low for h in small_ui_hints) and "uygulama" not in low
    is_backend_only = any(h in low for h in backend_only_hints) and not any(
        h in low for h in frontend_hints
    )

    if is_small_ui:
        selected = ["kodlama_frontend", "sadelestirme", "test"]
        skipped = {
            "arastirma": "Küçük arayüz düzeltmesi için dış araştırma gerekmiyor.",
            "cozumleme": "Mevcut mimari değişmediği için ayrı çözümleme aşaması atlandı.",
            "kodlama_backend": "Değişiklik yalnızca ön yüz katmanını ilgilendiriyor.",
            "aciklama": "Küçük tek nokta değişikliği için ayrı açıklama aşaması gerekmiyor.",
        }
    elif is_backend_only:
        selected = ["cozumleme", "kodlama_backend", "sadelestirme", "test", "aciklama"]
        skipped = {
            "arastirma": "Standart arka uç görevi için dış araştırma gerekli görülmedi.",
            "kodlama_frontend": "Arayüz değişikliği kapsam dışı.",
        }
    else:
        selected = list(PIPELINE_STAGE_ORDER)
        skipped = {}

    instructions = {
        "arastirma": f"'{title}' için güncel kütüphaneler, benzer yaklaşımlar ve donanım/format standartlarını kaynaklı araştır.",
        "cozumleme": "Başlangıç dokümantasyonu ve araştırma bulgularından net modül mimarisi ve Backend/Frontend sözleşmeleri çıkar.",
        "kodlama_backend": "Çözümleme sözleşmesine göre arka uç mantığını, doğrulama kurallarını ve uç noktaları sade biçimde kodla.",
        "kodlama_frontend": "Çözümleme sözleşmesine göre kullanıcı akışını ve arayüz bileşenlerini kapsam dışına çıkmadan uygula.",
        "sadelestirme": "Kodlama çıktılarını incele; ölü kod, tekrar ve gereksiz soyutlamaları davranışı bozmadan temizle.",
        "test": "Sadeleştirilmiş çıktıyı başlangıç dokümantasyonundaki kabul ölçütlerine göre doğrula; sapma varsa Planlama Ajanı'na raporla.",
        "aciklama": "Test sonrası yapılan işleri, değişen dosyaları, kilit kod akışını ve çalıştırma adımlarını 4 başlıkta sade biçimde açıkla.",
    }

    req_doc = (
        f"# Başlangıç Dokümantasyonu: {title}\n\n"
        "## Amaç ve Kapsam\n"
        f"- İstek: {prompt.strip()}\n"
        "- Yönetim kuralı: Tüm aşamalar Planlama Ajanı'nın belirlediği sözleşme ve kabul ölçütlerine bağlı kalır.\n\n"
        "## Kabul Ölçütleri\n"
        "1. Temel kullanıcı akışı uçtan uca ve hatasız tanımlanmış olmalı.\n"
        "2. Geçersiz/boş girdi ve hata durumları açıkça ele alınmalı.\n"
        "3. Kod sadeleştirme aşamasından geçmeli; ölü kod veya şişkin soyutlama bırakılmamalı.\n\n"
        "## Seçilen Aşamalar\n"
        + "\n".join(f"- `{s}`: {instructions[s]}" for s in selected)
        + ("\n\n## Atlanan Aşamalar\n" + "\n".join(f"- `{k}`: {v}" for k, v in skipped.items()) if skipped else "")
    )

    return PipelinePlan(
        title=title,
        requirement_doc=req_doc,
        selected_stages=selected,
        skipped_stages=skipped,
        stage_instructions={s: instructions[s] for s in selected},
    )


class PlanlamaAgent(BaseAgent):
    agent_id = "planlama"
    name = "Planlama Ajanı"
    role = "Tek Otorite & Yöntem"
    specialty = "Başlangıç dokümantasyonu, aşama seçimi ve hata/sapma revizyon kararları"
    accent_color = "#3A5A8C"
    desk_label = "Planlama Masası"
    system_prompt = PLANLAMA_SYSTEM_PROMPT

    async def plan_pipeline(self, prompt: str) -> PipelinePlan:
        """Analyze request as sole authority and produce initial spec + stage plan."""
        clean_prompt = prompt.strip()
        if not clean_prompt:
            raise ValueError("Boş prompt için pipeline planı oluşturulamaz.")

        self._last_prompt = clean_prompt
        self._run_count += 1
        await self.set_status(AgentStatus.THINKING, "Kapsam ve gerekli aşamalar belirleniyor")
        await self.log(f"Pipeline girişi alındı: {clean_prompt[:120]}", level="prompt")

        plan: PipelinePlan
        if self.llm_client.config.is_live:
            await self.record_tool_call("scope_planner", "Canlı LLM ile aşama planı çıkarılıyor")
            raw = await self.llm_client.complete(
                self.system_prompt,
                f"{PIPELINE_PLAN_PROMPT}\n\nKullanıcı isteği:\n{clean_prompt}",
            )
            plan = self._parse_live_plan(clean_prompt, raw)
        else:
            await self.record_tool_call("scope_planner", "Gereksinim özeti ve aşama seçimi hazırlanıyor")
            await asyncio.sleep(0.55)
            plan = _heuristic_plan(clean_prompt)

        self._output = plan.requirement_doc
        await self.log(
            f"Seçilen aşamalar: {', '.join(plan.selected_stages)} "
            f"(Atlanan: {', '.join(plan.skipped_stages.keys()) or 'yok'})",
            level="success",
        )
        await self.set_status(AgentStatus.DONE, "Başlangıç dokümanı ve plan onaylandı")
        return plan

    async def review_deviation(
        self,
        requirement_doc: str,
        verdict: TestVerdict,
        revision_number: int,
    ) -> RevisionDecision:
        """Evaluate reported deviation/error and issue authoritative revision stages."""
        await self.set_status(
            AgentStatus.THINKING,
            f"Revizyon #{revision_number}: Hata raporu inceleniyor",
        )
        await self.log(
            f"Test Ajanı sapma bildirdi ({len(verdict.issues)} bulgu). Kök neden değerlendiriliyor...",
            level="prompt",
        )

        if self.llm_client.config.is_live:
            await self.record_tool_call("deviation_review", f"Revizyon #{revision_number} kararı üretiliyor")
            review_input = (
                f"{REVISION_REVIEW_PROMPT}\n\n"
                f"### Başlangıç Dokümantasyonu\n{requirement_doc}\n\n"
                f"### Test Ajanı Sapma Raporu\nÖzet: {verdict.summary}\n"
                f"Bulgular:\n" + "\n".join(f"- {item}" for item in verdict.issues)
            )
            raw = await self.llm_client.complete(self.system_prompt, review_input)
            decision = self._parse_live_revision(verdict, raw)
        else:
            await self.record_tool_call("deviation_review", f"Revizyon #{revision_number} planlanıyor")
            await asyncio.sleep(0.5)
            decision = self._heuristic_revision(verdict)

        self._output = (
            f"# Revizyon Kararı #{revision_number}\n\n"
            f"- **Kök Neden:** {decision.root_cause}\n"
            f"- **Karar:** {decision.action_summary}\n"
            f"- **Yeniden Çalışacak Aşamalar:** {', '.join(f'`{s}`' for s in decision.rerun_stages)}\n"
        )
        await self.log(
            f"Revizyon #{revision_number} onaylandı → {', '.join(decision.rerun_stages)}",
            level="success",
        )
        await self.set_status(AgentStatus.DONE, f"Revizyon #{revision_number} talimatı verildi")
        return decision

    def _parse_live_plan(self, prompt: str, raw: str) -> PipelinePlan:
        data = extract_json_block(raw)
        if not data:
            return _heuristic_plan(prompt)

        selected = normalize_stage_list(data.get("selected_stages") or [])
        if not selected:
            return _heuristic_plan(prompt)

        fallback = _heuristic_plan(prompt)
        skipped_raw = data.get("skipped_stages") or {}
        skipped = {
            stage: str(skipped_raw.get(stage) or "Bu görev için gerekli görülmedi.")
            for stage in PIPELINE_STAGE_ORDER
            if stage not in selected
        }
        inst_raw = data.get("stage_instructions") or {}
        instructions = {
            stage: str(inst_raw.get(stage) or fallback.stage_instructions.get(stage, "Plan kapsamını uygula."))
            for stage in selected
        }
        req_doc = str(data.get("requirement_doc") or "").strip() or fallback.requirement_doc
        title = str(data.get("title") or fallback.title).strip()
        return PipelinePlan(
            title=title,
            requirement_doc=req_doc,
            selected_stages=selected,
            skipped_stages=skipped,
            stage_instructions=instructions,
        )

    def _parse_live_revision(self, verdict: TestVerdict, raw: str) -> RevisionDecision:
        data = extract_json_block(raw)
        if not data:
            return self._heuristic_revision(verdict)

        rerun = normalize_stage_list(data.get("rerun_stages") or [])
        if not rerun:
            return self._heuristic_revision(verdict)
        if "test" not in rerun:
            rerun.append("test")

        inst_raw = data.get("stage_instructions") or {}
        instructions = {
            stage: str(inst_raw.get(stage) or f"Şu bulguları gider: {'; '.join(verdict.issues)}")
            for stage in rerun
        }
        return RevisionDecision(
            root_cause=str(data.get("root_cause") or verdict.summary),
            action_summary=str(data.get("action_summary") or "Hedefli düzeltme ve yeniden doğrulama."),
            rerun_stages=rerun,
            stage_instructions=instructions,
        )

    def _heuristic_revision(self, verdict: TestVerdict) -> RevisionDecision:
        joined = " ".join(verdict.issues).casefold()
        rerun: list[str] = []
        if any(k in joined for k in ("arayüz", "ui", "önizleme", "ekran", "buton")):
            rerun.append("kodlama_frontend")
        if any(k in joined for k in ("api", "yazıcı", "doğrulama", "backend", "hata", "format")) or not rerun:
            rerun.append("kodlama_backend")
        rerun.extend(["sadelestirme", "test"])
        rerun = normalize_stage_list(rerun)

        issue_text = "; ".join(verdict.issues) or verdict.summary
        return RevisionDecision(
            root_cause=f"İlk dokümantasyondaki kabul ölçütlerinden sapma: {issue_text}",
            action_summary="Yalnızca etkilenen kodlama modülü düzeltilip sadeleştirme ve testten geçirilecek.",
            rerun_stages=rerun,
            stage_instructions={
                stage: f"Revizyon görevi — şu eksik/hataları kapat: {issue_text}"
                for stage in rerun
            },
        )

    async def run_live(self, prompt: str) -> str:
        await self.record_tool_call("plan_synthesis", "Aşamalar ve kabul ölçütleri çıkarılıyor")
        plan_md = await self.llm_client.complete(self.system_prompt, prompt)
        return await self._persist_outputs(prompt, plan_md)

    async def run_demo(self, prompt: str) -> str:
        await self.record_tool_call("scope_planner", "Başlangıç planı hazırlanıyor")
        await asyncio.sleep(0.55)
        plan = _heuristic_plan(prompt)
        return await self._persist_outputs(prompt, plan.requirement_doc)

    async def _persist_outputs(self, prompt: str, plan_md: str) -> str:
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d")
        slug = _slugify(prompt)
        md_path = OUTPUTS_DIR / f"plan-{slug}-{stamp}.md"
        md_path.write_text(plan_md.strip() + "\n", encoding="utf-8")
        await self.record_tool_call("write_file", md_path.name, status="completed")

        notes = [f"Markdown: `outputs/{md_path.name}`"]
        if _wants_docx(prompt):
            docx_path = OUTPUTS_DIR / f"plan-{slug}-{stamp}.docx"
            if _write_docx(plan_md, docx_path):
                await self.record_tool_call("python-docx", docx_path.name, status="completed")
                notes.append(f"Word: `outputs/{docx_path.name}`")
            else:
                await self.log("python-docx bulunamadı; yalnızca Markdown kaydedildi.", level="error")

        return f"{plan_md.strip()}\n\n---\n*Kaydedilen çıktı: {' | '.join(notes)}*"
