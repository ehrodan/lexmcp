"""Extração conservadora de artigos em páginas HTML oficiais."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html.parser import HTMLParser
from io import BytesIO

from pypdf import PdfReader

_CHARSET_RE = re.compile(br"charset\s*=\s*[\"']?([a-zA-Z0-9._-]+)", re.IGNORECASE)
_ARTIGO_RE = re.compile(
    r"^\s*(Art(?:igo)?\.?\s+(?:\d{1,3}(?:\.\d{3})+|\d+)[A-Z]?"
    r"(?:-[A-Z0-9]+)?(?:[º°o])?\.?)(?:\s+|$)",
)
_SPACES_RE = re.compile(r"[ \t\f\v]+")
INDEXADOR_VERSION = "html-artigos-v4"
INDEXADOR_PDF_VERSION = "pdf-itens-numerados-v1"
_ITEM_NR_RE = re.compile(r"^\s*((?:\d{1,2})(?:\.\d+){1,6}[a-z]?)\s+(.+)$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ArtigoExtraido:
    rotulo: str
    texto: str
    ordem: int


def decodificar_html(payload: bytes) -> str:
    """Decodifica páginas antigas do Planalto sem mascarar texto corrompido."""
    declared = _CHARSET_RE.search(payload[:4096])
    candidates = [declared.group(1).decode("ascii", "ignore")] if declared else []
    candidates.extend(["utf-8", "windows-1252", "iso-8859-1"])
    for encoding in dict.fromkeys(candidates):
        try:
            return payload.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            continue
    return payload.decode("utf-8", errors="replace")


class _TextExtractor(HTMLParser):
    _BLOCKS = frozenset(
        {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "section", "article"}
    )
    _SKIP = frozenset({"script", "style", "noscript", "s", "strike"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        lowered = tag.casefold()
        style = dict(attrs).get("style", "") or ""
        if lowered in self._SKIP or "line-through" in style.casefold():
            self.skip_tags.append(lowered)
        if lowered in self._BLOCKS and not self.skip_tags:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        lowered = tag.casefold()
        if self.skip_tags and lowered == self.skip_tags[-1]:
            self.skip_tags.pop()
        if lowered in self._BLOCKS and not self.skip_tags:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skip_tags:
            normalized = " ".join(data.split())
            if normalized:
                self.parts.append(normalized + " ")


def html_para_texto(html: str) -> str:
    extractor = _TextExtractor()
    extractor.feed(html)
    lines = []
    for raw_line in "".join(extractor.parts).splitlines():
        line = _SPACES_RE.sub(" ", raw_line).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def extrair_artigos(html: str) -> list[ArtigoExtraido]:
    """Separa artigos e respectivos parágrafos/incisos preservando a ordem."""
    texto = html_para_texto(html)
    artigos: list[ArtigoExtraido] = []
    rotulo: str | None = None
    buffer: list[str] = []

    def finalizar() -> None:
        if rotulo is None or not buffer:
            return
        conteudo = "\n".join(buffer).strip()
        if len(conteudo) >= len(rotulo) + 5:
            artigos.append(ArtigoExtraido(rotulo=rotulo, texto=conteudo, ordem=len(artigos) + 1))

    for line in texto.splitlines():
        match = _ARTIGO_RE.match(line)
        if match:
            finalizar()
            rotulo = match.group(1).strip()
            buffer = [line]
        elif rotulo is not None:
            buffer.append(line)
    finalizar()
    return artigos


def extrair_itens_pdf(payload: bytes, prefixo: str) -> list[ArtigoExtraido]:
    """Extrai itens numerados de NRs; se necessário, preserva páginas pesquisáveis."""
    reader = PdfReader(BytesIO(payload), strict=False)
    page_texts: list[str] = []
    for page in reader.pages[:300]:
        page_texts.append((page.extract_text() or "").replace("\x00", "").strip())
    full_text = "\n".join(page_texts)
    items: list[ArtigoExtraido] = []
    label: str | None = None
    buffer: list[str] = []

    def finish() -> None:
        if label is None or not buffer:
            return
        content = "\n".join(buffer).strip()
        if len(content) >= 12:
            items.append(
                ArtigoExtraido(
                    rotulo=f"{prefixo} item {label}",
                    texto=content,
                    ordem=len(items) + 1,
                )
            )

    for raw_line in full_text.splitlines():
        line = _SPACES_RE.sub(" ", raw_line).strip()
        if not line:
            continue
        match = _ITEM_NR_RE.match(line)
        if match:
            finish()
            label = match.group(1)
            buffer = [line]
        elif label is not None:
            buffer.append(line)
    finish()
    if len(items) >= 3:
        return items
    return [
        ArtigoExtraido(
            rotulo=f"{prefixo} página {index}",
            texto=text,
            ordem=index,
        )
        for index, text in enumerate(page_texts, start=1)
        if len(text) >= 40
    ]


__all__ = [
    "INDEXADOR_PDF_VERSION",
    "INDEXADOR_VERSION",
    "ArtigoExtraido",
    "decodificar_html",
    "extrair_artigos",
    "extrair_itens_pdf",
    "html_para_texto",
]
