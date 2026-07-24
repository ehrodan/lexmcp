"""Testes do catálogo e da ingestão segura das NRs oficiais."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from mcp_juridico_brasil.corpus.embedding import LocalHashEmbedding
from mcp_juridico_brasil.corpus.nr import (
    NR_INDEX_URL,
    descobrir_fontes_nr,
    listar_catalogo_nrs,
)
from mcp_juridico_brasil.corpus.parser import ArtigoExtraido
from mcp_juridico_brasil.corpus.rpa import sincronizar_fontes
from mcp_juridico_brasil.corpus.store import CorpusStore


def _catalogo_html() -> bytes:
    links = []
    for numero in range(1, 39):
        revoked = " (REVOGADA)" if numero in {2, 27} else ""
        links.append(
            f'<a href="{NR_INDEX_URL}/nr-{numero}">NR-{numero} - Norma {numero}{revoked}</a>'
        )
    return "".join(links).encode()


@pytest.mark.asyncio
async def test_catalogo_identifica_38_nrs_e_revogacoes() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == NR_INDEX_URL
        return httpx.Response(200, headers={"content-type": "text/html"}, content=_catalogo_html())

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        records = await listar_catalogo_nrs(client)

    assert len(records) == 38
    assert [item.numero for item in records if item.status == "revogada"] == [2, 27]


@pytest.mark.asyncio
async def test_descoberta_aceita_travessao_no_link_do_pdf_vigente() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == NR_INDEX_URL:
            return httpx.Response(
                200, headers={"content-type": "text/html"}, content=_catalogo_html()
            )
        if url.endswith("/nr-1"):
            page = b'<a href="https://www.gov.br/trabalho-e-emprego/nr-01.pdf">NR-1 \xe2\x80\x93 Disposicoes Gerais</a>'
            return httpx.Response(200, headers={"content-type": "text/html"}, content=page)
        raise AssertionError(url)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        fontes, auditoria = await descobrir_fontes_nr([1], client)

    assert [fonte.codigo for fonte in fontes] == ["nr_01"]
    assert fontes[0].tipo_fonte == "norma_regulamentadora"
    assert auditoria[0]["status"] == "descoberta"


@pytest.mark.asyncio
async def test_rpa_indexa_pdf_de_nr_com_metadados(tmp_path: Path) -> None:
    fonte_html = b"%PDF-1.7 teste"
    artigos = [
        ArtigoExtraido(f"NR-1 item 1.{index}", f"1.{index} Conteudo normativo seguro", index)
        for index in range(1, 4)
    ]

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, headers={"content-type": "application/pdf"}, content=fonte_html
        )

    from mcp_juridico_brasil.corpus.catalogo import FonteLei

    fonte = FonteLei(
        "nr_01",
        "NR-1",
        "NR-1",
        "https://www.gov.br/trabalho-e-emprego/nr-01.pdf",
        tipo_fonte="norma_regulamentadora",
    )
    store = CorpusStore(tmp_path / "nr.sqlite3", LocalHashEmbedding(128))
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with patch(
            "mcp_juridico_brasil.corpus.rpa.extrair_itens_pdf", return_value=artigos
        ):
            result = await sincronizar_fontes(
                store, client=client, fontes_customizadas=[fonte]
            )

    assert result["sucessos"] == 1
    assert store.estatisticas()["leis"][0]["tipo_fonte"] == "norma_regulamentadora"  # type: ignore[index]
