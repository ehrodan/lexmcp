"""Garantias da escrita estruturada, fontes originais e saída Visual Law."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from mcp_juridico_brasil.corpus.catalogo import FONTES_POR_CODIGO
from mcp_juridico_brasil.corpus.embedding import LocalHashEmbedding
from mcp_juridico_brasil.corpus.escrita_juridica import (
    CADEIA_ARGUMENTATIVA,
    auditar_citacoes,
    classificar_fonte,
    construir_argumento,
    gerar_visual_law,
)
from mcp_juridico_brasil.corpus.harness_escrita import redigir_argumento_com_harness
from mcp_juridico_brasil.corpus.parser import ArtigoExtraido
from mcp_juridico_brasil.corpus.store import CorpusStore
from mcp_juridico_brasil.corpus.word_juridico import gerar_word_do_harness


def _store(path: Path) -> CorpusStore:
    store = CorpusStore(path, LocalHashEmbedding(128))
    store.substituir_lei(
        FONTES_POR_CODIGO["lgpd"],
        [
            ArtigoExtraido(
                "Art. 6º",
                "Art. 6º As atividades de tratamento de dados pessoais deverão observar a boa-fé "
                "e os princípios da finalidade, adequação, necessidade e transparência.",
                1,
            ),
            ArtigoExtraido(
                "Art. 7º",
                "Art. 7º O tratamento de dados pessoais somente poderá ser realizado nas "
                "hipóteses legais previstas neste artigo.",
                2,
            ),
        ],
        "a" * 64,
        datetime.now(tz=timezone.utc).isoformat(),
    )
    return store


def _citation(store: CorpusStore) -> dict[str, object]:
    result = store.buscar("finalidade no tratamento de dados", limite=1)[0]
    return {
        "tipo": "legislacao",
        "artigo_id": result.artigo_id,
        "lei_codigo": result.lei_codigo,
        "lei": result.lei_titulo,
        "identificador": result.identificador,
        "artigo": result.rotulo,
        "fonte_url": result.fonte_url,
        "fonte_sha256": result.fonte_sha256,
        "conteudo_sha256": result.conteudo_sha256,
        "consultado_em": result.consultado_em,
    }


def test_classificacao_distingue_fonte_original_de_indice() -> None:
    planalto = classificar_fonte(
        "https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm"
    )
    lexml = classificar_fonte("https://www.lexml.gov.br/urn/urn:lex:br:federal:lei:2018")
    stj = classificar_fonte("https://processo.stj.jus.br/jurisprudencia/externo/informativo/")

    assert planalto["fonte_original"] is True
    assert stj["fonte_original"] is True
    assert lexml["categoria"] == "indice_oficial_de_descoberta"
    assert lexml["aceita_como_autoridade"] is False


def test_auditoria_aprova_artigo_do_corpus_e_recusa_agregador(tmp_path: Path) -> None:
    store = _store(tmp_path / "corpus.sqlite3")
    approved = auditar_citacoes(store, [_citation(store)])
    rejected = auditar_citacoes(
        store,
        [
            {
                "tipo": "legislacao",
                "identificador": "Lei nº 13.709/2018",
                "artigo": "Art. 6º",
                "fonte_url": "https://example.com/lgpd",
            }
        ],
    )

    assert approved["aprovada"] is True
    assert approved["score"] == 100
    assert rejected["aprovada"] is False
    assert "Fonte não pertence" in str(rejected["bloqueios"])


def test_jurisprudencia_exige_identificador_tribunal_e_inteiro_teor_oficial(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path / "corpus.sqlite3")

    result = auditar_citacoes(
        store,
        [{"tipo": "jurisprudencia", "fonte_url": "https://www.lexml.gov.br/busca/"}],
    )

    assert result["aprovada"] is False
    assert "LexML é índice" in str(result["bloqueios"])
    assert "Tribunal ausente" in str(result["bloqueios"])
    assert "Identificador do julgado ausente" in str(result["bloqueios"])


def test_argumento_amarra_fato_prova_norma_e_pedido(tmp_path: Path) -> None:
    store = _store(tmp_path / "corpus.sqlite3")

    result = construir_argumento(
        store,
        "O tratamento de dados do trabalhador deve respeitar finalidade e necessidade.",
        [
            {
                "descricao": "A empresa coleta documento de identidade na admissão.",
                "prova": "Ficha de admissão assinada em 10/07/2026.",
                "referencia_prova": "DOC-ADM-01",
            }
        ],
        "Adequar a coleta e registrar a finalidade do tratamento.",
        lei="lgpd",
    )

    assert result["cadeia"] == list(CADEIA_ARGUMENTATIVA)
    assert result["status"] == "pronto_para_revisao_humana"
    assert result["citacoes"]
    assert result["pronto_para_protocolo"] is False
    assert "DOC-ADM-01" in str(result["blocos_argumentativos"])


def test_argumento_bloqueia_fato_sem_prova(tmp_path: Path) -> None:
    result = construir_argumento(
        _store(tmp_path / "corpus.sqlite3"),
        "O tratamento de dados deve observar finalidade e necessidade.",
        [{"descricao": "A empresa teria coletado dados excessivos."}],
        "Cessar a coleta desnecessária.",
        lei="lgpd",
    )

    assert result["status"] == "bloqueado_por_evidencia"
    assert "prova não informada" in str(result["bloqueios"])


def test_visual_law_escapa_entrada_salva_html_e_sidecar(tmp_path: Path) -> None:
    result = gerar_visual_law(
        _store(tmp_path / "corpus.sqlite3"),
        tmp_path / "visual-law",
        "Parecer sobre <script>alert(1)</script> dados",
        "O tratamento deve respeitar finalidade, adequação e necessidade.",
        [
            {
                "descricao": "O cadastro registra dados pessoais do empregado.",
                "prova": "Ficha cadastral DOC-01.",
                "referencia_prova": "DOC-01",
            }
        ],
        "Documentar finalidade e restringir campos excessivos.",
        nome_arquivo="../../parecer seguro",
        lei="lgpd",
    )
    html_path = Path(str(result["arquivo_html"]))
    audit_path = Path(str(result["arquivo_auditoria"]))
    markup = html_path.read_text(encoding="utf-8")
    sidecar = json.loads(audit_path.read_text(encoding="utf-8"))

    assert html_path.parent == (tmp_path / "visual-law").resolve()
    assert "<script>alert(1)</script>" not in markup
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in markup
    assert "Fato</span><span>Prova</span><span>Norma" in markup
    assert "https://www.planalto.gov.br/" in markup
    assert "@media print" in markup
    assert "Modo foco" in markup
    assert "prefers-contrast: more" in markup
    assert "Tempo: snapshot atual" in markup
    assert "linear-gradient" not in markup
    assert "backdrop-filter" not in markup
    assert sidecar["schema"] == "mcp-juridico-visual-law-v1"
    assert result["pronto_para_protocolo"] is False


def test_harness_redige_regra_aplicacao_contraditorio_e_gates(tmp_path: Path) -> None:
    harness = redigir_argumento_com_harness(
        _store(tmp_path / "corpus.sqlite3"),
        "O tratamento deve respeitar finalidade e necessidade.",
        [
            {
                "descricao": "A empresa coleta documento de identidade na admissão.",
                "prova": "Ficha cadastral assinada.",
                "referencia_prova": "DOC-01",
            }
        ],
        "Restringir a coleta ao necessário.",
        lei="lgpd",
        data_referencia="2026-07-20",
        jurisdicao="BR-SP",
    )

    assert harness["harness_version"] == "legal-writing-harness-v1"
    assert harness["status"] == "rascunho_para_revisao_humana"
    assert "suporte normativo preliminar" in str(harness["resposta_curta"])
    assert "Regra." in str(harness["rascunho_argumentativo"])
    assert "Contraditório." in str(harness["rascunho_argumentativo"])
    assert harness["pronto_para_protocolo"] is False
    assert harness["qualidade"]["score"] < 100  # type: ignore[index]


def test_word_do_harness_cria_docx_formal_com_fontes(tmp_path: Path) -> None:
    harness = redigir_argumento_com_harness(
        _store(tmp_path / "corpus.sqlite3"),
        "O tratamento deve observar finalidade e necessidade.",
        [
            {
                "descricao": "O cadastro contém dados pessoais.",
                "prova": "Ficha cadastral DOC-01.",
                "referencia_prova": "DOC-01",
            }
        ],
        "Adequar o cadastro.",
        lei="lgpd",
    )

    result = gerar_word_do_harness(
        tmp_path / "documentos",
        "Parecer de adequação cadastral",
        harness,
    )

    from docx import Document

    path = Path(str(result["arquivo_docx"]))
    document = Document(str(path))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert path.exists()
    assert result["preset"] == "standard_business_brief"
    assert "Questão e pedido" in text
    assert "Livro de fontes originais" in text
    assert "www.planalto.gov.br" in text
    assert document.tables
