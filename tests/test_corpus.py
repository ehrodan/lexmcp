"""Testes do corpus jurídico local, RPA oficial e minutas assistidas."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import httpx
import pytest

from mcp_juridico_brasil._core import JuridicoValidationError
from mcp_juridico_brasil.corpus import parser
from mcp_juridico_brasil.corpus.catalogo import FONTES_POR_CODIGO, FonteLei
from mcp_juridico_brasil.corpus.embedding import LocalHashEmbedding
from mcp_juridico_brasil.corpus.minutas import preparar_minuta
from mcp_juridico_brasil.corpus.parser import (
    ArtigoExtraido,
    decodificar_html,
    extrair_artigos,
    extrair_itens_pdf,
)
from mcp_juridico_brasil.corpus.rpa import sincronizar_fontes, validar_fonte_oficial
from mcp_juridico_brasil.corpus.store import CorpusStore


def _artigos_lgpd() -> list[ArtigoExtraido]:
    return [
        ArtigoExtraido(
            "Art. 1º",
            "Art. 1º Esta Lei dispõe sobre o tratamento de dados pessoais e protege privacidade.",
            1,
        ),
        ArtigoExtraido(
            "Art. 6º",
            "Art. 6º O tratamento de dados pessoais observará a boa-fé e a finalidade.",
            2,
        ),
    ]


def _criar_store(path: Path) -> CorpusStore:
    store = CorpusStore(path, LocalHashEmbedding(128))
    store.substituir_lei(
        FONTES_POR_CODIGO["lgpd"],
        _artigos_lgpd(),
        "a" * 64,
        datetime.now(tz=timezone.utc).isoformat(),
    )
    store.substituir_lei(
        FonteLei("transito", "Lei de Trânsito", "Lei teste", "https://www.planalto.gov.br/teste"),
        [
            ArtigoExtraido(
                "Art. 1º",
                "Art. 1º O trânsito de veículos nas vias terrestres rege-se por esta norma.",
                1,
            )
        ],
        "b" * 64,
    )
    return store


def test_embedding_local_deterministico_e_serializavel() -> None:
    engine = LocalHashEmbedding(128)
    first = engine.embed("proteção de dados pessoais")
    second = engine.embed("proteção de dados pessoais")
    unrelated = engine.embed("competência territorial penal")

    assert first == second
    assert engine.deserialize(engine.serialize(first)) == pytest.approx(first, abs=1e-7)
    assert engine.cosine(first, second) > engine.cosine(first, unrelated)


def test_store_busca_hibrida_prioriza_artigo_relevante(tmp_path: Path) -> None:
    store = _criar_store(tmp_path / "corpus.sqlite3")

    results = store.buscar("Como proteger a privacidade e os dados pessoais?", limite=3)

    assert results
    assert results[0].lei_codigo == "lgpd"
    assert results[0].rotulo == "Art. 1º"
    assert results[0].fonte_url.startswith("https://www.planalto.gov.br/")
    assert store.estatisticas()["total_artigos"] == 3


def test_parser_remove_texto_revogado_e_separa_artigos() -> None:
    payload = """
    <html><head><meta charset="utf-8"></head><body>
      <p><strike>Art. 0º Texto revogado.</strike></p>
      <p>Art. 1º Texto vigente.</p><p>§ 1º Complemento.</p>
      <p>Art. 2º Segundo artigo.</p><p>Parágrafo único. Regra.</p>
      <p>Art. 3º Terceiro artigo.</p>
      <p>art. 99 é apenas uma referência interna em minúsculas.</p>
      <p>Art. 1.000. Artigo com milhar.</p>
    </body></html>
    """.encode()

    artigos = extrair_artigos(decodificar_html(payload))

    assert [item.rotulo for item in artigos] == ["Art. 1º", "Art. 2º", "Art. 3º", "Art. 1.000."]
    assert "Complemento" in artigos[0].texto
    assert all("revogado" not in item.texto for item in artigos)


def test_parser_pdf_separa_itens_numerados(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakePage:
        def __init__(self, text: str) -> None:
            self.text = text

        def extract_text(self) -> str:
            return self.text

    class FakeReader:
        def __init__(self) -> None:
            self.pages = [
                FakePage(
                    "1.1 Objetivo e campo de aplicação\n"
                    "Texto normativo suficientemente completo.\n"
                    "1.2 Direitos e deveres\nOutro texto normativo completo.\n"
                    "1.3 Gerenciamento de riscos\nTerceiro texto normativo completo."
                )
            ]

    monkeypatch.setattr(parser, "PdfReader", lambda *_args, **_kwargs: FakeReader())

    itens = extrair_itens_pdf(b"%PDF-falso-controlado", "NR-1")

    assert [item.rotulo for item in itens] == [
        "NR-1 item 1.1",
        "NR-1 item 1.2",
        "NR-1 item 1.3",
    ]


def test_busca_temporal_expoe_incerteza_e_uf_inclui_norma_federal(tmp_path: Path) -> None:
    store = _criar_store(tmp_path / "corpus.sqlite3")

    results = store.buscar(
        "proteção de dados pessoais",
        data_referencia="2020-01-01",
        jurisdicao="BR-SP",
    )

    assert results
    assert results[0].jurisdicao == "BR"
    assert results[0].confianca_temporal == "metadata_temporal_incompleta"


def test_ids_de_itens_nao_colidem_com_sufixo_numerico_natural(tmp_path: Path) -> None:
    store = CorpusStore(tmp_path / "colisao.sqlite3", LocalHashEmbedding(128))
    fonte = FonteLei(
        "nr_teste",
        "NR teste",
        "NR-T",
        "https://www.gov.br/trabalho-e-emprego/nr-teste.pdf",
        tipo_fonte="norma_regulamentadora",
    )
    artigos = [
        ArtigoExtraido("NR-T item 1", "1.0 Primeiro item normativo completo.", 1),
        ArtigoExtraido("NR-T item 1-2", "1.2 Segundo item normativo completo.", 2),
        ArtigoExtraido("NR-T item 1", "1.0 Repetição identificada no documento.", 3),
    ]

    total = store.substituir_lei(fonte, artigos, "c" * 64)

    assert total == 3
    assert store.estatisticas()["total_artigos"] == 3


@pytest.mark.asyncio
async def test_rpa_sincroniza_e_depois_detecta_hash_igual(tmp_path: Path) -> None:
    fonte = FONTES_POR_CODIGO["lgpd"]
    html = b"""
    <html><head><meta charset="utf-8"></head><body>
      <p>Art. 1o Protecao de dados pessoais.</p>
      <p>Art. 2o Fundamentos da disciplina.</p>
      <p>Art. 3o Aplicacao territorial.</p>
    </body></html>
    """

    async def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == fonte.url
        return httpx.Response(200, headers={"content-type": "text/html; charset=utf-8"}, content=html)

    store = CorpusStore(tmp_path / "corpus.sqlite3", LocalHashEmbedding(128))
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        first = await sincronizar_fontes(store, ["lgpd"], client=client)
        second = await sincronizar_fontes(store, ["lgpd"], client=client)

    assert first["sucessos"] == 1
    assert first["resultados"][0]["status"] == "atualizado"  # type: ignore[index]
    assert first["resultados"][0]["artigos"] == 3  # type: ignore[index]
    assert second["resultados"][0]["status"] == "sem_alteracao"  # type: ignore[index]
    assert store.estatisticas()["total_artigos"] == 3


def test_rpa_recusa_host_nao_allowlisted() -> None:
    with pytest.raises(JuridicoValidationError):
        validar_fonte_oficial("https://example.com/lei.html")


def test_minuta_ct_inclui_pendencias_e_fundamentos(tmp_path: Path) -> None:
    store = _criar_store(tmp_path / "corpus.sqlite3")

    result = preparar_minuta(
        store,
        "ct",
        "Preparar contrato de trabalho para função administrativa com proteção de dados.",
        {
            "empregador": "Empresa Exemplo Ltda.",
            "empregado": "Pessoa Exemplo",
            "funcao": "Assistente administrativo",
            "remuneracao": "R$ 3.000,00",
        },
    )

    assert result["tipo_documento"] == "contrato_trabalho"
    assert result["pronta_para_assinar"] is False
    assert "jornada" in result["campos_pendentes"]  # type: ignore[operator]
    assert result["fundamentos_candidatos"]
    assert "não invente" in str(result["prompt_redacao_profissional"])
    assert "FUNÇÃO: Assistente administrativo" in str(result["minuta_base"])
    assert "REMUNERAÇÃO: R$ 3.000,00" in str(result["minuta_base"])
