"""Tools MCP do corpus jurídico local e da preparação de minutas."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from mcp_juridico_brasil._core import JuridicoValidationError, settings

from .catalogo import FONTES_PRINCIPAIS
from .embedding import LocalHashEmbedding
from .escrita_juridica import auditar_citacoes, construir_argumento, gerar_visual_law
from .harness_escrita import redigir_argumento_com_harness
from .minutas import preparar_minuta, tipos_minuta
from .neurodiversidade import MODELO_NEURODIVERSO, explicar_modelo
from .nr import NR_INDEX_URL, listar_catalogo_nrs, sincronizar_nrs
from .rpa import sincronizar_fontes
from .store import CorpusStore
from .word_juridico import gerar_word_do_harness

_store_cache: tuple[str, int, CorpusStore] | None = None

_AVISO_CORPUS = (
    "O corpus é uma cópia local para pesquisa e redação assistida. Confirme vigência, alterações, "
    "controle de constitucionalidade e texto oficial antes de fundamentar qualquer ato jurídico."
)


def _get_store() -> CorpusStore:
    global _store_cache
    key = (settings.juridico_corpus_db, settings.juridico_embedding_dimensions)
    if _store_cache is None or _store_cache[:2] != key:
        _store_cache = (
            *key,
            CorpusStore(
                settings.juridico_corpus_db,
                LocalHashEmbedding(settings.juridico_embedding_dimensions),
            ),
        )
    return _store_cache[2]


def _validar_lei_materializada(store: CorpusStore, lei: str | None) -> None:
    if lei is not None and not store.tem_lei(lei):
        raise JuridicoValidationError(
            "lei",
            lei,
            "Use um código já sincronizado no corpus; para NRs, execute "
            "sincronizar_normas_regulamentadoras primeiro.",
        )


def _validar_recorte(data_referencia: str | None, jurisdicao: str | None) -> None:
    if data_referencia is not None:
        try:
            date.fromisoformat(data_referencia)
        except ValueError as exc:
            raise JuridicoValidationError(
                "data_referencia", data_referencia, "Use data ISO no formato AAAA-MM-DD."
            ) from exc
    if jurisdicao is not None and not re.fullmatch(r"BR(?:-[A-Z]{2})?", jurisdicao):
        raise JuridicoValidationError(
            "jurisdicao", jurisdicao, "Use BR ou BR-UF, por exemplo BR-SP."
        )


async def listar_fontes_corpus_juridico() -> dict[str, object]:
    """Lista as leis principais e URLs oficiais aceitas pelo RPA local."""
    return {
        "total": len(FONTES_PRINCIPAIS),
        "fontes": [
            {
                "codigo": fonte.codigo,
                "titulo": fonte.titulo,
                "identificador": fonte.identificador,
                "url": fonte.url,
            }
            for fonte in FONTES_PRINCIPAIS
        ],
        "politica": "Somente HTTPS e hosts oficiais allowlisted do Planalto e MTE/gov.br.",
        "catalogos_dinamicos": {
            "normas_regulamentadoras_mte": NR_INDEX_URL,
        },
        "aviso": _AVISO_CORPUS,
    }


async def sincronizar_corpus_juridico(
    fontes: list[str] | None = None,
    concorrencia: int = 2,
) -> dict[str, object]:
    """RPA finito que baixa, separa, embeda e salva artigos de fontes oficiais.

    Sem `fontes`, sincroniza todo o catálogo principal. Use códigos retornados por
    `listar_fontes_corpus_juridico`. Execuções repetidas usam SHA-256 e não
    reindexam documentos sem alteração.
    """
    result = await sincronizar_fontes(_get_store(), fontes, concorrencia)
    return {**result, "aviso": _AVISO_CORPUS}


async def consultar_corpus_juridico(
    pergunta: str,
    limite: int = 5,
    lei: str | None = None,
    diversidade: float = 0.12,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
    tipo_fonte: str | None = None,
) -> dict[str, object]:
    """Busca por quatro perspectivas explicáveis, com fonte e redução de redundância."""
    clean_question = pergunta.strip()
    if not 3 <= len(clean_question) <= 2000:
        raise JuridicoValidationError(
            "pergunta",
            pergunta[:100],
            "Use entre 3 e 2.000 caracteres.",
        )
    if not 1 <= limite <= 15:
        raise JuridicoValidationError("limite", str(limite), "Use valor entre 1 e 15.")
    store = _get_store()
    _validar_lei_materializada(store, lei)
    if not 0.0 <= diversidade <= 0.40:
        raise JuridicoValidationError(
            "diversidade",
            str(diversidade),
            "Use valor entre 0 e 0.40.",
        )
    _validar_recorte(data_referencia, jurisdicao)
    accepted_types = {"legislacao", "norma_regulamentadora"}
    if tipo_fonte is not None and tipo_fonte not in accepted_types:
        raise JuridicoValidationError(
            "tipo_fonte",
            tipo_fonte,
            f"Use um destes valores: {', '.join(sorted(accepted_types))}.",
        )
    results = store.buscar(
        clean_question,
        limite,
        lei,
        diversidade,
        data_referencia,
        jurisdicao,
        tipo_fonte,
    )
    return {
        "pergunta": clean_question,
        "filtro_lei": lei,
        "total": len(results),
        "resultados": [
            {
                "artigo_id": item.artigo_id,
                "lei_codigo": item.lei_codigo,
                "lei": item.lei_titulo,
                "identificador": item.identificador,
                "artigo": item.rotulo,
                "texto": item.texto[:1800],
                "score_hibrido": item.score_hibrido,
                "score_vetorial": item.score_vetorial,
                "score_lexical": item.score_lexical,
                "score_especificidade": item.score_especificidade,
                "score_autoridade": item.score_autoridade,
                "painel_neurodiverso": {
                    "contextual": item.score_contextual,
                    "literal": item.score_literal,
                    "probatorio": item.score_probatorio,
                    "sistemico": item.score_sistemico,
                    "consenso": item.score_consenso,
                    "divergencia": item.divergencia_cognitiva,
                    "confianca_calibrada": item.confianca_calibrada,
                    "penalidade_redundancia": item.penalidade_redundancia,
                },
                "fonte_url": item.fonte_url,
                "fonte_sha256": item.fonte_sha256,
                "conteudo_sha256": item.conteudo_sha256,
                "consultado_em": item.consultado_em,
                "tipo_fonte": item.tipo_fonte,
                "jurisdicao": item.jurisdicao,
                "vigencia_inicio": item.vigencia_inicio,
                "vigencia_fim": item.vigencia_fim,
                "status_vigencia": item.status_vigencia,
                "confianca_temporal": item.confianca_temporal,
            }
            for item in results
        ],
        "metodo": (
            f"Embedding local juridico-hash-embedding-v1 + {MODELO_NEURODIVERSO}: "
            "perspectivas contextual, literal, probatória e sistêmica com pesos fixos, "
            "consenso explícito e seleção antirredundância. Nenhum texto é enviado a serviço "
            "de IA externo; não é uma rede neural treinada."
        ),
        "fator_diversidade": diversidade,
        "recorte_temporal": data_referencia or "versão local vigente/sem data histórica declarada",
        "recorte_territorial": jurisdicao or "todas as jurisdições indexadas",
        "cobertura_temporal": {
            "validade_declarada": sum(
                item.confianca_temporal == "validade_declarada_para_data" for item in results
            ),
            "metadata_incompleta": sum(
                item.confianca_temporal == "metadata_temporal_incompleta" for item in results
            ),
            "regra": (
                "Resultado sem datas completas é candidato de pesquisa, não prova de "
                "vigência na data consultada. Confirme no histórico oficial."
            ),
        },
        "tipo_fonte": tipo_fonte,
        "aviso": _AVISO_CORPUS,
        "proximo_passo": (
            "Execute sincronizar_corpus_juridico se o total for zero ou a data local estiver antiga."
        ),
    }


async def estatisticas_corpus_juridico() -> dict[str, object]:
    """Mostra cobertura, datas, hashes e localização do banco jurídico local."""
    return {**_get_store().estatisticas(), "aviso": _AVISO_CORPUS}


async def diagnosticar_neurodiversidade_juridica(
    pergunta: str,
    limite: int = 8,
    lei: str | None = None,
    diversidade: float = 0.12,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
    tipo_fonte: str | None = None,
) -> dict[str, object]:
    """Explica como as perspectivas votaram e onde houve discordância ou repetição."""
    response = await consultar_corpus_juridico(
        pergunta,
        limite,
        lei,
        diversidade,
        data_referencia,
        jurisdicao,
        tipo_fonte,
    )
    results = response["resultados"]
    if not isinstance(results, list):
        raise RuntimeError("resultado interno de busca inválido")
    law_counts: dict[str, int] = {}
    divergences: list[float] = []
    disagreements: list[dict[str, object]] = []
    for item in results:
        if not isinstance(item, dict):
            continue
        law_code = str(item.get("lei_codigo", ""))
        law_counts[law_code] = law_counts.get(law_code, 0) + 1
        panel = item.get("painel_neurodiverso")
        if not isinstance(panel, dict):
            continue
        divergence = float(str(panel.get("divergencia", 0.0)))
        divergences.append(divergence)
        if divergence >= 0.25:
            disagreements.append(
                {
                    "artigo_id": item.get("artigo_id"),
                    "lei": item.get("lei"),
                    "artigo": item.get("artigo"),
                    "divergencia": divergence,
                    "motivo": (
                        "As perspectivas atribuíram relevâncias diferentes; conferir termos "
                        "literais, contexto e força da evidência antes de usar."
                    ),
                }
            )
    return {
        "pergunta": response["pergunta"],
        "modelo": explicar_modelo(),
        "total_resultados": len(results),
        "cobertura_diplomas": law_counts,
        "divergencia_media": (
            round(sum(divergences) / len(divergences), 6) if divergences else 0.0
        ),
        "resultados_com_alta_divergencia": disagreements,
        "resultados": results,
        "leitura": (
            "Consenso alto não prova correção jurídica; divergência alta é sinal para revisão, "
            "não motivo automático para descartar o artigo."
        ),
        "aviso": _AVISO_CORPUS,
    }


async def listar_normas_regulamentadoras() -> dict[str, object]:
    """Vasculha o catálogo oficial do MTE e lista NRs vigentes e revogadas."""
    records = await listar_catalogo_nrs()
    return {
        "catalogo_url": NR_INDEX_URL,
        "total": len(records),
        "vigentes": sum(item.status == "vigente" for item in records),
        "revogadas": sum(item.status == "revogada" for item in records),
        "normas": [
            {
                "numero": item.numero,
                "codigo_corpus": f"nr_{item.numero:02d}",
                "titulo": item.titulo,
                "status": item.status,
                "pagina_oficial": item.pagina_url,
                "jurisdicao": "BR",
            }
            for item in records
        ],
        "regra": (
            "A listagem vem do catálogo oficial atual. NRs revogadas são exibidas, mas não são "
            "sincronizadas no corpus vigente por padrão."
        ),
    }


async def sincronizar_normas_regulamentadoras(
    nrs: list[int] | None = None,
    concorrencia: int = 2,
) -> dict[str, object]:
    """Descobre PDFs vigentes no MTE, extrai itens e persiste embeddings com SHA-256."""
    if nrs is not None and (not nrs or len(nrs) > 38):
        raise JuridicoValidationError("nrs", str(nrs), "Informe de 1 a 38 números de NR.")
    return await sincronizar_nrs(_get_store(), nrs, concorrencia)


async def preparar_minuta_juridica(
    tipo_documento: str,
    objetivo: str,
    dados: dict[str, Any],
    tom: str = "técnico, claro e persuasivo",
) -> dict[str, object]:
    """Prepara minuta e prompt profissional ancorados nos artigos locais.

    Aceita contrato, contrato_trabalho (ou ct), termo, peticao_inicial,
    contestacao, notificacao_extrajudicial, parecer, requerimento e
    politica_privacidade. O resultado sempre exige revisão humana.
    """
    return preparar_minuta(_get_store(), tipo_documento, objetivo, dados, tom)


async def listar_tipos_minuta_juridica() -> dict[str, object]:
    """Lista minutas suportadas e os campos recomendados para cada uma."""
    return tipos_minuta()


async def construir_argumento_juridico(
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Estrutura Fato→Prova→Norma→Subsunção→Consequência→Pedido com fontes locais."""
    store = _get_store()
    _validar_lei_materializada(store, lei)
    _validar_recorte(data_referencia, jurisdicao)
    return construir_argumento(
        store,
        tese,
        fatos,
        pedido,
        lei,
        data_referencia,
        jurisdicao,
    )


async def redigir_argumento_juridico(
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Executa o harness de regra, prova, aplicação, contraditório e revisão."""
    store = _get_store()
    _validar_lei_materializada(store, lei)
    _validar_recorte(data_referencia, jurisdicao)
    return redigir_argumento_com_harness(
        store,
        tese,
        fatos,
        pedido,
        lei,
        data_referencia,
        jurisdicao,
    )


async def auditar_citacoes_juridicas(
    citacoes: list[dict[str, Any]],
) -> dict[str, object]:
    """Recusa agregador, LexML isolado e jurisprudência sem inteiro teor oficial."""
    return auditar_citacoes(_get_store(), citacoes)


async def gerar_documento_visual_law(
    titulo: str,
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    nome_arquivo: str | None = None,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Gera HTML Visual Law autocontido e auditoria JSON, sempre sujeito a revisão humana."""
    store = _get_store()
    _validar_lei_materializada(store, lei)
    _validar_recorte(data_referencia, jurisdicao)
    return gerar_visual_law(
        store,
        settings.juridico_visual_law_dir,
        titulo,
        tese,
        fatos,
        pedido,
        nome_arquivo,
        lei,
        data_referencia,
        jurisdicao,
    )


async def gerar_documento_word_juridico(
    titulo: str,
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    nome_arquivo: str | None = None,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Gera DOCX formal a partir do harness, com fontes clicáveis e gates visíveis."""
    store = _get_store()
    _validar_lei_materializada(store, lei)
    _validar_recorte(data_referencia, jurisdicao)
    harness = redigir_argumento_com_harness(
        store,
        tese,
        fatos,
        pedido,
        lei,
        data_referencia,
        jurisdicao,
    )
    return gerar_word_do_harness(
        settings.juridico_documentos_dir,
        titulo,
        harness,
        nome_arquivo,
    )


__all__ = [
    "auditar_citacoes_juridicas",
    "construir_argumento_juridico",
    "consultar_corpus_juridico",
    "diagnosticar_neurodiversidade_juridica",
    "estatisticas_corpus_juridico",
    "gerar_documento_visual_law",
    "gerar_documento_word_juridico",
    "listar_fontes_corpus_juridico",
    "listar_normas_regulamentadoras",
    "listar_tipos_minuta_juridica",
    "preparar_minuta_juridica",
    "redigir_argumento_juridico",
    "sincronizar_corpus_juridico",
    "sincronizar_normas_regulamentadoras",
]
