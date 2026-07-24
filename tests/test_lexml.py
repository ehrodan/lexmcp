"""Testes determinísticos da integração LexML SRU/CQL."""

from __future__ import annotations

from urllib.parse import parse_qs

import httpx
import pytest

from mcp_juridico_brasil._core import JuridicoAPIError, JuridicoValidationError
from mcp_juridico_brasil.lexml.client import (
    LexMLClient,
    construir_consulta_cql,
    validar_urn_lexml,
)

_XML = b"""<?xml version="1.0" encoding="UTF-8"?>
<srw:searchRetrieveResponse xmlns:srw="http://www.loc.gov/zing/srw/"
 xmlns:dc="http://purl.org/dc/elements/1.1/"
 xmlns:srw_dc="info:srw/schema/1/dc-schema">
 <srw:version>1.1</srw:version>
 <srw:numberOfRecords>2</srw:numberOfRecords>
 <srw:records>
  <srw:record>
   <srw:recordData>
    <srw_dc:dc>
     <tipoDocumento>Lei</tipoDocumento>
     <facet-tipoDocumento>Legislacao::Lei</facet-tipoDocumento>
     <dc:date>1990-01-11</dc:date>
     <urn>urn:lex:br:federal:lei:1990-01-11;7998</urn>
     <localidade>Brasil</localidade>
     <autoridade>Federal</autoridade>
     <dc:title>Lei n. 7.998, de 11 de janeiro de 1990</dc:title>
     <dc:description>Regula o Programa do Seguro-Desemprego.</dc:description>
     <dc:subject>SEGURO-DESEMPREGO</dc:subject>
     <dc:subject>FUNDO DE AMPARO AO TRABALHADOR</dc:subject>
     <dc:type>html</dc:type>
     <dc:identifier>000000001</dc:identifier>
    </srw_dc:dc>
   </srw:recordData>
  </srw:record>
 </srw:records>
</srw:searchRetrieveResponse>"""


def test_construir_cql_escapa_valor_e_aplica_filtros() -> None:
    cql = construir_consulta_cql(
        'seguro "desemprego"',
        campo="ementa",
        tipo_documento="Lei",
        autoridade="Federal",
        ano_inicio=1990,
        ano_fim=2026,
    )
    assert 'description any "seguro \\"desemprego\\""' in cql
    assert 'tipoDocumento any "Lei"' in cql
    assert 'autoridade any "Federal"' in cql
    assert 'date >= "1990-01-01"' in cql
    assert 'date <= "2026-12-31"' in cql


def test_construir_cql_rejeita_campo_e_intervalo_invalidos() -> None:
    with pytest.raises(JuridicoValidationError):
        construir_consulta_cql("teste", campo="sql")
    with pytest.raises(JuridicoValidationError):
        construir_consulta_cql("teste", ano_inicio=2026, ano_fim=2020)


def test_validar_urn_lexml() -> None:
    urn = "URN:LEX:BR:FEDERAL:LEI:1990-01-11;7998"
    assert validar_urn_lexml(urn) == urn.lower()
    with pytest.raises(JuridicoValidationError):
        validar_urn_lexml("https://example.com/lei")


@pytest.mark.asyncio
async def test_cliente_pesquisa_e_normaliza_xml() -> None:
    requisicoes = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal requisicoes
        requisicoes += 1
        query = parse_qs(request.url.query.decode())["query"][0]
        assert "cql.serverChoice" in query
        assert request.headers["accept"].startswith("application/xml")
        return httpx.Response(200, content=_XML, headers={"Content-Type": "application/xml"})

    client = LexMLClient(
        transport=httpx.MockTransport(handler),
        rate_limit_per_second=100,
        max_retries=1,
    )
    resultado = await client.pesquisar("seguro desemprego", limite=1)
    assert resultado.total_resultados == 2
    assert resultado.proxima_pagina == 2
    assert len(resultado.documentos) == 1
    documento = resultado.documentos[0]
    assert documento.urn == "urn:lex:br:federal:lei:1990-01-11;7998"
    assert documento.tipo_documento == "Lei"
    assert documento.assuntos == ["SEGURO-DESEMPREGO", "FUNDO DE AMPARO AO TRABALHADOR"]
    assert documento.url_resolvedor.endswith(documento.urn)

    # Segunda chamada identica deve vir do cache defensivamente copiado.
    novamente = await client.pesquisar("seguro desemprego", limite=1)
    assert novamente == resultado
    assert requisicoes == 1


@pytest.mark.asyncio
async def test_cliente_nao_trata_challenge_html_como_resultado_vazio() -> None:
    async def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            text="<html><title>Verificacao de seguranca - Senado Federal</title></html>",
            headers={"Content-Type": "text/html"},
        )

    client = LexMLClient(
        transport=httpx.MockTransport(handler),
        rate_limit_per_second=100,
        max_retries=1,
    )
    with pytest.raises(JuridicoAPIError, match="verificacao de seguranca"):
        await client.pesquisar("lei")


@pytest.mark.asyncio
async def test_cliente_converte_diagnostico_sru_em_erro_de_dominio() -> None:
    xml = b"""<diagnostics xmlns="http://www.loc.gov/zing/srw/diagnostic/">
      <diagnostic><message>Unsupported index</message><details>sql</details></diagnostic>
    </diagnostics>"""

    async def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=xml)

    client = LexMLClient(
        transport=httpx.MockTransport(handler),
        rate_limit_per_second=100,
        max_retries=1,
    )
    with pytest.raises(JuridicoAPIError, match="Unsupported index"):
        await client.pesquisar("lei")


@pytest.mark.asyncio
async def test_resolver_tool_e_deterministico() -> None:
    from mcp_juridico_brasil.lexml.tools import resolver_urn_lexml

    resultado = await resolver_urn_lexml("urn:lex:br:federal:lei:1990-01-11;7998")
    assert resultado["valida"] is True
    assert str(resultado["url_resolvedor"]).startswith("https://www.lexml.gov.br/urn/")
    assert "vigencia" in str(resultado["aviso_vigencia"]).lower()

