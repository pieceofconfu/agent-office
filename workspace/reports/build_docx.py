# -*- coding: utf-8 -*-
"""
Dijital fiyatlandırma etiketleri raporunu Word (.docx) dosyasına dönüştürür.
Girdi : rapor-dijital-fiyat-etiketi-2026-12-14.md
Çıktı : rapor-dijital-fiyat-etiketi-2026-12-14.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

BASE = Path(__file__).resolve().parent
MD_PATH = BASE / "rapor-dijital-fiyat-etiketi-2026-12-14.md"
DOCX_PATH = BASE / "rapor-dijital-fiyat-etiketi-2026-12-14.docx"
ASSETS = BASE / "assets"

NAVY = RGBColor(0x0F, 0x2A, 0x44)
TEAL = RGBColor(0x1F, 0x7A, 0x8C)
GREY = RGBColor(0x5B, 0x67, 0x70)
LIGHT = "F2F4F7"
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


# --------------------------------------------------------------------------
# Grafikler
# --------------------------------------------------------------------------
def make_charts() -> bool:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib.patches import Rectangle
        from matplotlib.ticker import FuncFormatter
    except Exception as exc:  # pragma: no cover
        print("Grafik motoru bulunamadı:", exc)
        return False

    ASSETS.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.edgecolor": "#C9D1D8",
        "axes.labelcolor": "#5B6770",
        "xtick.color": "#5B6770",
        "ytick.color": "#0F2A44",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
    })

    # Şekil 1 - fiyatlar
    sizes = ["2,9 inç", "3,5 inç", "4,2 inç", "5,8 inç", "7,5 inç"]
    prices = [675.89, 909.57, 1517.99, 2930.48, 3457.95]
    fig, ax = plt.subplots(figsize=(8.2, 4.4), dpi=300)
    colors = ["#1F7A8C"] * 3 + ["#0F2A44"] * 2
    bars = ax.barh(sizes, prices, color=colors, height=0.58)
    ax.invert_yaxis()
    ax.set_xlim(0, 4000)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", ".")))
    ax.grid(axis="x", color="#E3E8EC", linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.set_xlabel("Liste fiyatı (TL, KDV dahil)")
    ax.set_title("Türkiye'de elektronik raf etiketi liste fiyatları",
                 loc="left", fontsize=14, fontweight="bold", color="#0F2A44", pad=14)
    ax.text(0, 1.02, "Aralık 2026 · tek adet", transform=ax.transAxes,
            fontsize=9, color="#5B6770")
    for bar, value in zip(bars, prices):
        ax.text(value + 45, bar.get_y() + bar.get_height() / 2,
                f"{value:,.0f} TL".replace(",", "."), va="center",
                fontsize=9.5, color="#0F2A44", fontweight="bold")
    fig.tight_layout()
    fig.savefig(ASSETS / "fig1_fiyatlar.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # Şekil 2 - 5 yıllık pilot bütçesi
    labels = ["Etiket donanımı", "Gateway", "Montaj", "Kurulum / ERP", "Yazılım (5 yıl)", "Pil / yedek"]
    values = [1206726, 51000, 60000, 150000, 60000, 40000]
    total = sum(values)
    shares = [v / total * 100 for v in values]
    palette = ["#0F2A44", "#1F7A8C", "#4E9CA8", "#E07A5F", "#F2B880", "#9DB4C0"]
    fig, ax = plt.subplots(figsize=(8.2, 3.3), dpi=300)
    left = 0
    for share, color, label in zip(shares, palette, labels):
        ax.barh([0], [share], left=left, color=color, height=0.5, edgecolor="white", linewidth=1.5)
        if share >= 8:
            ax.text(left + share / 2, 0, f"{share:.0f}%", ha="center", va="center",
                    color="white", fontsize=11, fontweight="bold")
        left += share
    ax.set_xlim(0, 100)
    ax.set_yticks([])
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0", "25", "50", "75", "100%"])
    for spine in ["top", "right", "left"]:
        ax.spines[spine].set_visible(False)
    ax.set_title("1.000 etiketlik pilot yatırım bütçesi",
                 loc="left", fontsize=14, fontweight="bold", color="#0F2A44", pad=14)
    ax.text(0, 1.06, f"Toplam ≈ {total/1_000_000:.2f} milyon TL", transform=ax.transAxes,
            fontsize=9, color="#5B6770")
    handles = [Rectangle((0, 0), 1, 1, color=c) for c in palette]
    ax.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, -0.18),
              ncol=3, frameon=False, fontsize=8.5, handlelength=1.0, columnspacing=1.4)
    fig.tight_layout()
    fig.savefig(ASSETS / "fig3_butce.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # Şekil 3 - küresel pazar
    years = ["2025", "2030"]
    vals = [1.97, 3.78]
    fig, ax = plt.subplots(figsize=(7.6, 4.2), dpi=300)
    bars = ax.bar(years, vals, color=["#1F7A8C", "#0F2A44"], width=0.45)
    ax.set_ylim(0, 4.5)
    ax.set_ylabel("Milyar ABD doları")
    ax.grid(axis="y", color="#E3E8EC", linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ["top", "right"]:
        ax.spines[spine].set_visible(False)
    for bar, value in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.12,
                f"{value:.2f}".replace(".", ","), ha="center",
                fontsize=13, fontweight="bold", color="#0F2A44")
    ax.annotate("CAGR %13,9", xy=(1, 3.78), xytext=(0.45, 3.35),
                fontsize=10, color="#B4532A", fontweight="bold",
                arrowprops=dict(arrowstyle="->", color="#E07A5F", lw=1.8,
                                connectionstyle="arc3,rad=-0.2"))
    ax.set_title("Küresel elektronik raf etiketi pazarı",
                 loc="left", fontsize=14, fontweight="bold", color="#0F2A44", pad=14)
    ax.text(0, 1.02, "Pazar büyüklüğü, milyar ABD doları", transform=ax.transAxes,
            fontsize=9, color="#5B6770")
    fig.tight_layout()
    fig.savefig(ASSETS / "fig2_pazar.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)

    return True


# --------------------------------------------------------------------------
# Yardımcılar
# --------------------------------------------------------------------------
def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tc_pr.insert_element_before(
        shd, "w:noWrap", "w:tcMar", "w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark"
    )


def set_cell_margins(table, top=60, bottom=60, left=90, right=90) -> None:
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tbl_pr.insert_element_before(mar, "w:tblLook", "w:tblCaption", "w:tblDescription")


def set_repeat_header(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def add_bottom_border(paragraph, color="C9D1D8", size=6) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def add_page_field(paragraph, field: str) -> None:
    r1 = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r1._r.append(fld_begin)

    r2 = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = field
    r2._r.append(instr)

    r3 = paragraph.add_run()
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r3._r.append(fld_sep)

    r4 = paragraph.add_run("1")

    r5 = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r5._r.append(fld_end)

    for run in (r1, r2, r3, r4, r5):
        run.font.size = Pt(8.5)
        run.font.color.rgb = GREY


def add_inline(paragraph, text: str, size: float | None = None,
               color: RGBColor | None = None, bold_all: bool = False) -> None:
    pattern = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*)")
    for part in pattern.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            run = paragraph.add_run(part[1:-1])
            run.italic = True
        else:
            run = paragraph.add_run(part)
        if size:
            run.font.size = Pt(size)
        if color:
            run.font.color.rgb = color
        if bold_all:
            run.bold = True


def style_document(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
    normal.paragraph_format.line_spacing = 1.15
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for style_name, size, color, before, after in (
        ("Heading 1", 16, NAVY, 18, 8),
        ("Heading 2", 13, TEAL, 14, 6),
        ("Heading 3", 11.5, NAVY, 10, 4),
    ):
        st = doc.styles[style_name]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.line_spacing = 1.05

    for section in doc.sections:
        section.page_height = Cm(29.7)
        section.page_width = Cm(21.0)
        section.top_margin = Cm(2.4)
        section.bottom_margin = Cm(2.3)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        section.header_distance = Cm(1.1)
        section.footer_distance = Cm(1.0)


def add_header_footer(section) -> None:
    header = section.header
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = hp.add_run("Dijital Fiyatlandırma Etiketleri  |  Kısa Ar-Ge Raporu")
    run.font.size = Pt(8)
    run.font.color.rgb = GREY
    add_bottom_border(hp, "DCE2E7", 4)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("Sayfa ")
    r.font.size = Pt(8.5)
    r.font.color.rgb = GREY
    add_page_field(fp, "PAGE")
    r2 = fp.add_run(" / ")
    r2.font.size = Pt(8.5)
    r2.font.color.rgb = GREY
    add_page_field(fp, "NUMPAGES")


def build_cover(doc: Document, title: str, date_text: str) -> None:
    for _ in range(4):
        doc.add_paragraph("")

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run("KISA AR-GE RAPORU")
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = TEAL
    run.font.name = "Calibri"

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(12)
    p.paragraph_format.line_spacing = 1.0
    run = p.add_run(title)
    run.font.size = Pt(27)
    run.font.bold = True
    run.font.color.rgb = NAVY

    line = doc.add_paragraph()
    add_bottom_border(line, "1F7A8C", 18)
    line.paragraph_format.space_after = Pt(18)

    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("Türkiye'de kullanan firmalar, sistemin çalışma biçimi, maliyet yapısı ve üretim süreci")
    run.font.size = Pt(12)
    run.font.color.rgb = GREY

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(60)
    run = p.add_run(date_text)
    run.font.size = Pt(11)
    run.font.bold = True
    run.font.color.rgb = NAVY

    p = doc.add_paragraph()
    run = p.add_run("Hazırlayan: Araştırma ve Raporlama Birimi")
    run.font.size = Pt(10)
    run.font.color.rgb = GREY

    p = doc.add_paragraph()
    run = p.add_run("Kapsam: Türkiye perakendesi · Yöntem: masaüstü araştırma · Veri kesimi: Aralık 2026")
    run.font.size = Pt(9)
    run.font.color.rgb = GREY

    doc.add_page_break()


def build_toc(doc: Document, headings: list[str]) -> None:
    h = doc.add_paragraph()
    h.paragraph_format.space_after = Pt(14)
    run = h.add_run("İçindekiler")
    run.font.size = Pt(18)
    run.font.bold = True
    run.font.color.rgb = NAVY

    for heading in headings:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.4)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.05
        run = p.add_run(heading)
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)

    doc.add_page_break()


def add_table_caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    m = re.match(r"\*\*(Tablo\s+\d+\.)\*\*\s*(.*)", text)
    if m:
        r = p.add_run(m.group(1))
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = NAVY
        r2 = p.add_run(" " + m.group(2))
        r2.italic = True
        r2.font.size = Pt(9.5)
        r2.font.color.rgb = NAVY
    else:
        add_inline(p, text, size=9.5, color=NAVY)


def add_figure_caption(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    m = re.match(r"\*(Şekil\s+\d+\.)\*\s*(.*)", text)
    if m:
        r = p.add_run(m.group(1))
        r.bold = True
        r.italic = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = GREY
        r2 = p.add_run(" " + m.group(2))
        r2.italic = True
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = GREY
    else:
        add_inline(p, text, size=8.5, color=GREY)


def add_note(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.0
    clean = text.replace("*Not.*", "Not.").replace("*", "")
    add_inline(p, clean, size=8.5, color=GREY)


def add_table(doc: Document, rows: list[list[str]], caption: str | None) -> None:
    if not rows:
        return
    if caption:
        add_table_caption(doc, caption)

    n_cols = max(len(r) for r in rows)
    rows = [r + [""] * (n_cols - len(r)) for r in rows]
    table = doc.add_table(rows=len(rows), cols=n_cols)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_cell_margins(table)

    avail = 15.8
    base = avail / n_cols
    widths = [base * 1.22] + [base * 0.95] * (n_cols - 1)
    scale = avail / sum(widths)
    widths = [w * scale for w in widths]

    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx]
        if r_idx == 0:
            set_repeat_header(row)
        for c_idx, value in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.width = Cm(widths[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            clean = value.replace("**", "").strip()
            run = p.add_run(clean)
            run.font.name = "Calibri"
            run.font.size = Pt(9 if n_cols >= 5 else 9.5)
            if r_idx == 0:
                run.bold = True
                run.font.color.rgb = WHITE
                set_cell_shading(cell, "0F2A44")
            else:
                run.font.color.rgb = RGBColor(0x1A, 0x1A, 0x1A)
                if r_idx % 2 == 0:
                    set_cell_shading(cell, LIGHT)

    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def add_image(doc: Document, rel_path: str) -> None:
    png = ASSETS / (Path(rel_path).stem + ".png")
    if png.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(png), width=Cm(15.6))
    else:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("[Grafik: " + Path(rel_path).name + "]")
        run.italic = True
        run.font.size = Pt(9)
        run.font.color.rgb = GREY


# --------------------------------------------------------------------------
# Ana üretim
# --------------------------------------------------------------------------
def main() -> None:
    if not MD_PATH.exists():
        raise FileNotFoundError(MD_PATH)

    charts_ok = make_charts()
    print("Grafikler:", "üretildi" if charts_ok else "atlandı")

    lines = MD_PATH.read_text(encoding="utf-8").splitlines()
    headings = [l[3:].strip() for l in lines if l.startswith("## ")]

    doc = Document()
    style_document(doc)
    add_header_footer(doc.sections[0])
    doc.core_properties.title = "Türkiye'de Dijital Fiyatlandırma Etiketleri: Kullanım, Maliyet ve Üretim"
    doc.core_properties.subject = "Kısa Ar-Ge Raporu"
    doc.core_properties.author = "Araştırma ve Raporlama Birimi"
    doc.core_properties.keywords = "ESL, elektronik raf etiketi, dijital fiyat etiketi, Türkiye, perakende"

    build_cover(doc, "Türkiye'de Dijital Fiyatlandırma Etiketleri", "14 Aralık 2026")
    build_toc(doc, [h for h in headings if h != "Kaynakça"] + ["Kaynakça"])

    start = next(i for i, l in enumerate(lines) if l.startswith("## "))
    i = start
    pending_table_caption: str | None = None
    in_references = False
    page_break_before = {
        "1. Giriş ve Yöntem",
        "3. Türkiye Pazarı: Kullanan Firmalar ve Geçiş Eğilimi",
        "4. Maliyet Analizi",
        "5. Dijital Fiyat Etiketi Nasıl Üretilir?",
        "7. Mevzuat ve Uyum",
        "Kaynakça",
    }

    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            if heading in page_break_before:
                doc.add_page_break()
            h = doc.add_heading(level=1)
            h.text = ""
            run = h.add_run(heading)
            run.font.name = "Calibri"
            run.font.size = Pt(16)
            run.bold = True
            run.font.color.rgb = NAVY
            in_references = heading == "Kaynakça"
            pending_table_caption = None
            i += 1
            continue

        if stripped.startswith("### "):
            heading = stripped[4:].strip()
            h = doc.add_heading(level=2)
            h.text = ""
            run = h.add_run(heading)
            run.font.name = "Calibri"
            run.font.size = Pt(13)
            run.bold = True
            run.font.color.rgb = TEAL
            i += 1
            continue

        if stripped.startswith("!["):
            m = re.search(r"\]\((.+?)\)", stripped)
            if m:
                add_image(doc, m.group(1))
            i += 1
            continue

        if stripped.startswith("*Şekil"):
            add_figure_caption(doc, stripped)
            i += 1
            continue

        if stripped.startswith("*Not."):
            add_note(doc, stripped)
            i += 1
            continue

        if stripped.startswith("**Tablo"):
            pending_table_caption = stripped
            i += 1
            continue

        if stripped.startswith("|"):
            table_rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in row):
                    if not (len(row) > 0 and row[0] == "" and len(row) == 1):
                        table_rows.append(row)
                i += 1
            # ayırıcı satırı at
            table_rows = [r for r in table_rows if not all(re.fullmatch(r":?-{2,}:?", c or "-") for c in r)]
            add_table(doc, table_rows, pending_table_caption)
            pending_table_caption = None
            continue

        if in_references:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.27)
            p.paragraph_format.first_line_indent = Cm(-1.27)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.line_spacing = 1.05
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_inline(p, stripped, size=10)
            i += 1
            continue

        if stripped.startswith("- "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.1
            add_inline(p, stripped[2:].strip())
            i += 1
            continue

        m_num = re.match(r"^(\d+)\.\s+(.*)$", stripped)
        if m_num:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.75)
            p.paragraph_format.first_line_indent = Cm(-0.75)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.line_spacing = 1.1
            num_run = p.add_run(f"{m_num.group(1)}. ")
            num_run.bold = True
            add_inline(p, m_num.group(2))
            i += 1
            continue

        p = doc.add_paragraph()
        add_inline(p, stripped)
        i += 1

    doc.save(DOCX_PATH)
    print("Kaydedildi:", DOCX_PATH)
    print("Boyut:", DOCX_PATH.stat().st_size, "bayt")


if __name__ == "__main__":
    main()
