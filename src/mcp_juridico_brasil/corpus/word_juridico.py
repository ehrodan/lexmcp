"""Gera documentos Word formais a partir do harness jurídico auditável."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from mcp_juridico_brasil._core import JuridicoValidationError

_SLUG_RE = re.compile(r"[^a-z0-9-]+")
_BLUE = "2E74B5"
_DARK_BLUE = "1F4D78"
_INK = "172033"
_MUTED = "566074"
_LIGHT = "F2F4F7"
_RISK = "FFF0EF"


def _slug(value: str) -> str:
    clean = value.casefold().replace(" ", "-")
    return _SLUG_RE.sub("-", clean).strip("-")[:80] or "argumento-juridico"


def _set_font(run: Any, size: float, color: str = _INK, *, bold: bool = False) -> None:
    run.font.name = "Calibri"
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Calibri")
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Calibri")
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    run.bold = bold


def _shade(element: Any, fill: str) -> None:
    props = element.get_or_add_pPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    props.append(shading)


def _set_cell_margins(cell: Any) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    margins = tc_pr.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        tc_pr.append(margins)
    for side, value in (("top", 80), ("bottom", 80), ("start", 120), ("end", 120)):
        node = margins.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            margins.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def _set_table_geometry(table: Any, widths: tuple[int, ...]) -> None:
    if sum(widths) != 9360:
        raise ValueError("larguras da tabela devem somar 9360 DXA")
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    width = tbl_pr.first_child_found_in("w:tblW")
    if width is None:
        width = OxmlElement("w:tblW")
        tbl_pr.append(width)
    width.set(qn("w:w"), "9360")
    width.set(qn("w:type"), "dxa")
    indent = tbl_pr.first_child_found_in("w:tblInd")
    if indent is None:
        indent = OxmlElement("w:tblInd")
        tbl_pr.append(indent)
    indent.set(qn("w:w"), "120")
    indent.set(qn("w:type"), "dxa")
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for value in widths:
        column = OxmlElement("w:gridCol")
        column.set(qn("w:w"), str(value))
        grid.append(column)
    for row in table.rows:
        for cell, value in zip(row.cells, widths, strict=True):
            cell.width = Inches(value / 1440)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            _set_cell_margins(cell)
            tc_width = cell._tc.get_or_add_tcPr().first_child_found_in("w:tcW")
            if tc_width is None:
                tc_width = OxmlElement("w:tcW")
                cell._tc.get_or_add_tcPr().append(tc_width)
            tc_width.set(qn("w:w"), str(value))
            tc_width.set(qn("w:type"), "dxa")


def _add_hyperlink(paragraph: Any, text: str, url: str) -> None:
    relationship = paragraph.part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship)
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), _BLUE)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.extend((color, underline))
    run.append(properties)
    text_node = OxmlElement("w:t")
    text_node.text = text
    run.append(text_node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def _configure_document(document: Any) -> None:
    section = document.sections[0]
    section.start_type = WD_SECTION.NEW_PAGE
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.right_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(_INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10
    for style_name, size, color, before, after in (
        ("Heading 1", 16, _BLUE, 16, 8),
        ("Heading 2", 13, _BLUE, 12, 6),
        ("Heading 3", 12, _DARK_BLUE, 8, 4),
    ):
        style = document.styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
    if "Legal Callout" not in document.styles:
        callout = document.styles.add_style("Legal Callout", WD_STYLE_TYPE.PARAGRAPH)
        callout.font.name = "Calibri"
        callout.font.size = Pt(11)
        callout.paragraph_format.left_indent = Inches(0.18)
        callout.paragraph_format.right_indent = Inches(0.18)
        callout.paragraph_format.space_before = Pt(8)
        callout.paragraph_format.space_after = Pt(10)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _set_font(header.add_run("MCP JURÍDICO BRASIL  |  ARGUMENTO AUDITÁVEL"), 8.5, _MUTED, bold=True)
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    _set_font(footer.add_run("Revisão humana obrigatória  |  "), 8.5, _MUTED)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)


def _add_source(document: Any, source: dict[str, object], index: int) -> None:
    title = document.add_paragraph(style="Heading 3")
    title.add_run(
        f"Fonte {index} - {source.get('identificador', '')}, {source.get('artigo', '')}"
    )
    description = document.add_paragraph()
    description.add_run(str(source.get("lei", ""))).bold = True
    description.add_run(f" | jurisdição {source.get('jurisdicao', 'não declarada')}")
    excerpt = document.add_paragraph(str(source.get("trecho", ""))[:1000])
    excerpt.paragraph_format.left_indent = Inches(0.18)
    excerpt.paragraph_format.space_after = Pt(4)
    link = document.add_paragraph()
    _add_hyperlink(link, str(source.get("fonte_url", "")), str(source.get("fonte_url", "")))
    evidence = document.add_paragraph()
    _set_font(
        evidence.add_run(
            f"Consultado em {source.get('consultado_em', '')} | SHA-256 da fonte: "
            f"{source.get('fonte_sha256', '')}"
        ),
        8.5,
        _MUTED,
    )


def gerar_word_do_harness(
    output_dir: str | Path,
    titulo: str,
    harness: dict[str, object],
    nome_arquivo: str | None = None,
) -> dict[str, object]:
    """Cria DOCX formal com fontes clicáveis, metadados e gates visíveis."""
    clean_title = " ".join(titulo.split())
    if not 3 <= len(clean_title) <= 240:
        raise JuridicoValidationError("titulo", clean_title[:100], "Use entre 3 e 240 caracteres.")
    base = Path(output_dir).expanduser().resolve()
    base.mkdir(parents=True, exist_ok=True)
    path = (base / f"{_slug(nome_arquivo or clean_title)}.docx").resolve()
    if path.parent != base:
        raise JuridicoValidationError("nome_arquivo", str(path), "Caminho de saída inválido.")

    document = Document()
    _configure_document(document)
    properties = document.core_properties
    properties.title = clean_title
    properties.subject = "Rascunho jurídico auditável"
    properties.author = "MCP Jurídico Brasil"
    properties.comments = "Documento de apoio; revisão humana obrigatória."

    kicker = document.add_paragraph()
    kicker.paragraph_format.space_after = Pt(3)
    _set_font(kicker.add_run("MEMORANDO JURÍDICO | RASCUNHO CONTROLADO"), 9, _BLUE, bold=True)
    title = document.add_paragraph()
    title.paragraph_format.space_after = Pt(5)
    _set_font(title.add_run(clean_title), 23, _INK, bold=True)
    subtitle = document.add_paragraph(
        "Estrutura de raciocínio, prova, autoridade e contraditório"
    )
    subtitle.paragraph_format.space_after = Pt(14)
    _set_font(subtitle.runs[0], 13, _MUTED)
    for label, value in (
        ("Gerado", datetime.now(tz=timezone.utc).isoformat()),
        ("Harness", str(harness.get("harness_version", ""))),
        ("Status", str(harness.get("status", ""))),
    ):
        line = document.add_paragraph()
        line.paragraph_format.space_after = Pt(2)
        _set_font(line.add_run(f"{label}: "), 10, _INK, bold=True)
        _set_font(line.add_run(value), 10, _INK)

    response = document.add_paragraph(style="Legal Callout")
    _shade(response._element, _RISK if "bloqueado" in str(harness.get("status")) else _LIGHT)
    _set_font(response.add_run("RESPOSTA CURTA. "), 11, _DARK_BLUE, bold=True)
    _set_font(response.add_run(str(harness.get("resposta_curta", ""))), 11, _INK)

    document.add_heading("1. Questão e pedido", level=1)
    document.add_paragraph(str(harness.get("questao_juridica", "")))
    request = document.add_paragraph()
    _set_font(request.add_run("Pedido. "), 11, _INK, bold=True)
    _set_font(request.add_run(str(harness.get("pedido", ""))), 11, _INK)

    document.add_heading("2. Análise estruturada", level=1)
    sections_raw = harness.get("rascunho_argumentativo", [])
    sections = [item for item in sections_raw if isinstance(item, dict)] if isinstance(sections_raw, list) else []
    for item in sections:
        document.add_heading(str(item.get("titulo", "Bloco argumentativo")), level=2)
        paragraphs = item.get("paragrafos", [])
        if isinstance(paragraphs, list):
            for value in paragraphs:
                document.add_paragraph(str(value))

    document.add_heading("3. Controle de qualidade", level=1)
    quality_raw = harness.get("qualidade", {})
    quality = quality_raw if isinstance(quality_raw, dict) else {}
    score = document.add_paragraph()
    _set_font(
        score.add_run(f"Completude do harness: {quality.get('score', 0)} / 100. "),
        12,
        _DARK_BLUE,
        bold=True,
    )
    _set_font(score.add_run(str(quality.get("interpretacao", ""))), 10.5, _MUTED)
    components_raw = quality.get("componentes", {})
    components = components_raw if isinstance(components_raw, dict) else {}
    table = document.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    headers = ("Controle", "Resultado", "Máximo")
    for cell, value in zip(table.rows[0].cells, headers, strict=True):
        cell.text = value
        _shade(cell.paragraphs[0]._element, _LIGHT)
        for run in cell.paragraphs[0].runs:
            _set_font(run, 9.5, _INK, bold=True)
    for label, value in components.items():
        item = value if isinstance(value, dict) else {}
        cells = table.add_row().cells
        cells[0].text = str(label).replace("_", " ").title()
        cells[1].text = str(item.get("score", 0))
        cells[2].text = str(item.get("maximo", 0))
        for cell in cells:
            for run in cell.paragraphs[0].runs:
                _set_font(run, 9.5)
    _set_table_geometry(table, (5040, 2160, 2160))

    document.add_heading("4. Contraditório e bloqueios", level=1)
    counter_raw = harness.get("contraditorio", {})
    counter = counter_raw if isinstance(counter_raw, dict) else {}
    document.add_paragraph(str(counter.get("regra", "")))
    blockers = harness.get("bloqueios", [])
    if isinstance(blockers, list) and blockers:
        for index, blocker in enumerate(blockers, start=1):
            paragraph = document.add_paragraph()
            _set_font(paragraph.add_run(f"Bloqueio {index}. "), 11, "9B1C1C", bold=True)
            _set_font(paragraph.add_run(str(blocker)), 11, _INK)
    else:
        document.add_paragraph(
            "Sem bloqueio automático; ainda é obrigatória revisão jurídica integral."
        )

    document.add_heading("5. Livro de fontes originais", level=1)
    sources_raw = harness.get("fontes", [])
    sources = [item for item in sources_raw if isinstance(item, dict)] if isinstance(sources_raw, list) else []
    for index, source in enumerate(sources, start=1):
        _add_source(document, source, index)
    if not sources:
        document.add_paragraph("Nenhuma fonte original aprovada foi vinculada ao documento.")

    document.add_heading("6. Limites de uso", level=1)
    document.add_paragraph(str(harness.get("limite", "")))
    document.add_paragraph(
        "Este arquivo não está pronto para protocolo ou assinatura. Confirmar fatos, provas, "
        "vigência, competência, jurisprudência e estratégia com advogado habilitado."
    )

    temporary = path.with_name(f".{path.stem}.{uuid4().hex}.tmp.docx")
    document.save(str(temporary))
    temporary.replace(path)
    return {
        "arquivo_docx": str(path),
        "preset": "standard_business_brief",
        "header_template": "memo_masthead",
        "status": harness.get("status"),
        "pronto_para_protocolo": False,
    }


__all__ = ["gerar_word_do_harness"]
