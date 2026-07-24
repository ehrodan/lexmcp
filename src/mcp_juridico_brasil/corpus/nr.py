"""Descoberta e sincronização das Normas Regulamentadoras no portal oficial do MTE."""

from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

import httpx

from mcp_juridico_brasil._core import JuridicoAPIError, JuridicoValidationError, settings

from .catalogo import FonteLei
from .rpa import sincronizar_fontes, validar_fonte_oficial
from .store import CorpusStore

NR_INDEX_URL = (
    "https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/participacao-social/"
    "conselhos-e-orgaos-colegiados/comissao-tripartite-partitaria-permanente/"
    "normas-regulamentadora/normas-regulamentadoras-vigentes"
)
_NR_RE = re.compile(r"^NR\s*-?\s*(\d{1,2})\s*-\s*(.+)$", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class RegistroNR:
    numero: int
    titulo: str
    pagina_url: str
    status: str


class _LinkParser(HTMLParser):
    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.current_href: str | None = None
        self.current_parts: list[str] = []
        self.links: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() == "a":
            self.current_href = dict(attrs).get("href")
            self.current_parts = []

    def handle_data(self, data: str) -> None:
        if self.current_href is not None:
            self.current_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.casefold() == "a" and self.current_href is not None:
            text = " ".join("".join(self.current_parts).split())
            self.links.append((text, urljoin(self.base_url, self.current_href)))
            self.current_href = None
            self.current_parts = []


async def _get_html(client: httpx.AsyncClient, url: str) -> str:
    validar_fonte_oficial(url)
    response = await client.get(url, headers={"Accept": "text/html,application/xhtml+xml"})
    validar_fonte_oficial(str(response.url))
    if response.status_code >= 400:
        raise JuridicoAPIError("MTE Normas Regulamentadoras", response.status_code)
    content_type = response.headers.get("content-type", "").casefold()
    if "html" not in content_type:
        raise JuridicoAPIError(
            "MTE Normas Regulamentadoras",
            response.status_code,
            f"Tipo inesperado: {content_type or 'ausente'}",
        )
    if len(response.content) > 4 * 1024 * 1024:
        raise JuridicoAPIError("MTE Normas Regulamentadoras", reason="Página excede 4 MiB")
    return response.text


async def listar_catalogo_nrs(client: httpx.AsyncClient | None = None) -> list[RegistroNR]:
    owns_client = client is None
    http_client = client or httpx.AsyncClient(
        timeout=settings.juridico_http_timeout,
        follow_redirects=True,
    )
    try:
        page = await _get_html(http_client, NR_INDEX_URL)
    finally:
        if owns_client:
            await http_client.aclose()
    parser = _LinkParser(NR_INDEX_URL)
    parser.feed(page)
    records: dict[int, RegistroNR] = {}
    for label, href in parser.links:
        match = _NR_RE.match(label)
        if not match:
            continue
        number = int(match.group(1))
        revoked = "REVOGADA" in match.group(2).upper()
        records[number] = RegistroNR(
            numero=number,
            titulo=label,
            pagina_url=href,
            status="revogada" if revoked else "vigente",
        )
    if len(records) < 30:
        raise JuridicoAPIError(
            "MTE Normas Regulamentadoras",
            reason=f"Catálogo incompleto: apenas {len(records)} NRs encontradas.",
        )
    return [records[number] for number in sorted(records)]


def _escolher_pdf(registro: RegistroNR, html: str) -> str:
    parser = _LinkParser(registro.pagina_url)
    parser.feed(html)
    exact = re.compile(
        rf"^NR\s*[-\u2013\u2014]?\s*0*{registro.numero}\s*[-\u2013\u2014]",
        re.IGNORECASE,
    )
    candidates: list[str] = []
    for label, href in parser.links:
        path = urlsplit(href).path.casefold().rstrip("/")
        if exact.match(label) and path.endswith(".pdf"):
            validar_fonte_oficial(href)
            candidates.append(href)
    if not candidates:
        raise JuridicoAPIError(
            "MTE Normas Regulamentadoras",
            reason=f"PDF vigente da NR-{registro.numero} não localizado na página oficial.",
        )
    return candidates[-1]


async def descobrir_fontes_nr(
    numeros: list[int] | None = None,
    client: httpx.AsyncClient | None = None,
) -> tuple[list[FonteLei], list[dict[str, object]]]:
    owns_client = client is None
    http_client = client or httpx.AsyncClient(
        timeout=settings.juridico_http_timeout,
        follow_redirects=True,
    )
    try:
        catalog = await listar_catalogo_nrs(http_client)
        valid_numbers = {item.numero for item in catalog}
        if numeros is not None:
            unknown = sorted(set(numeros) - valid_numbers)
            if unknown:
                raise JuridicoValidationError(
                    "nrs", ", ".join(map(str, unknown)), "Use números presentes no catálogo oficial."
                )
        selected = [
            item
            for item in catalog
            if item.status == "vigente" and (numeros is None or item.numero in numeros)
        ]
        semaphore = asyncio.Semaphore(3)

        async def detail(record: RegistroNR) -> tuple[FonteLei | None, dict[str, object]]:
            async with semaphore:
                try:
                    page = await _get_html(http_client, record.pagina_url)
                    pdf_url = _escolher_pdf(record, page)
                    return (
                        FonteLei(
                            codigo=f"nr_{record.numero:02d}",
                            titulo=record.titulo,
                            identificador=f"NR-{record.numero}",
                            url=pdf_url,
                            tipo_fonte="norma_regulamentadora",
                            jurisdicao="BR",
                            status_vigencia="vigente",
                            pagina_catalogo_url=record.pagina_url,
                        ),
                        {
                            "numero": record.numero,
                            "status": "descoberta",
                            "pagina_url": record.pagina_url,
                            "pdf_url": pdf_url,
                        },
                    )
                except (JuridicoAPIError, JuridicoValidationError) as exc:
                    return None, {
                        "numero": record.numero,
                        "status": "falha_segura",
                        "erro": exc.message,
                        "pagina_url": record.pagina_url,
                    }

        detailed = await asyncio.gather(*(detail(item) for item in selected))
    finally:
        if owns_client:
            await http_client.aclose()
    sources = [source for source, _ in detailed if source is not None]
    audit = [item for _, item in detailed]
    return sources, audit


async def sincronizar_nrs(
    store: CorpusStore,
    numeros: list[int] | None = None,
    concorrencia: int = 2,
) -> dict[str, object]:
    async with httpx.AsyncClient(
        timeout=settings.juridico_http_timeout,
        follow_redirects=True,
    ) as client:
        sources, discovery = await descobrir_fontes_nr(numeros, client)
        result = await sincronizar_fontes(
            store,
            concorrencia=concorrencia,
            client=client,
            fontes_customizadas=sources,
        )
    return {
        **result,
        "catalogo_url": NR_INDEX_URL,
        "descoberta": discovery,
        "nrs_vigentes_descobertas": len(sources),
        "escopo_temporal": "textos vigentes apontados pelo catálogo oficial na data da execução",
        "escopo_territorial": "Brasil (BR)",
    }


__all__ = [
    "NR_INDEX_URL",
    "RegistroNR",
    "descobrir_fontes_nr",
    "listar_catalogo_nrs",
    "sincronizar_nrs",
]
