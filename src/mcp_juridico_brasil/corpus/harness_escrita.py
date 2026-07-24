"""Harness determinístico de raciocínio e redação jurídica auditável."""

from __future__ import annotations

from typing import Any

from .escrita_juridica import construir_argumento
from .store import CorpusStore

HARNESS_ESCRITA_VERSION = "legal-writing-harness-v1"

FONTES_METODOLOGICAS = (
    {
        "titulo": "Legal Reasoning and Legal Writing: Structure, Strategy, and Style",
        "edicao": "7th edition",
        "autores": "Richard K. Neumann, Jr.; Kristen Konrad Tiscione",
        "uso": (
            "raciocínio por regras, seleção de autoridade, prova da regra, aplicação, "
            "teoria persuasiva, contraditório, organização e revisão"
        ),
    },
    {
        "titulo": "Sentence and Paragraph Writing: Basic Skills to Improve Writing",
        "edicao": "texto didático",
        "autores": "não identificados no arquivo fornecido",
        "uso": (
            "frase completa, ordem sintática, concordância, orações, frase-tópico, "
            "frases de suporte e fechamento"
        ),
    },
)

ETAPAS_HARNESS = (
    "delimitar_questao",
    "separar_fato_de_inferencia",
    "selecionar_autoridade",
    "formular_e_provar_regra",
    "aplicar_regra_a_prova",
    "enfrentar_contrario",
    "formular_conclusao_condicionada",
    "editar_clareza_e_citacoes",
)


def _compactar(value: object, limite: int = 700) -> str:
    return " ".join(str(value or "").split())[:limite]


def _fonte_numero(
    citation: dict[str, object], source_numbers: dict[str, int]
) -> int | None:
    article_id = str(citation.get("artigo_id", ""))
    return source_numbers.get(article_id)


def _redigir_bloco(
    bloco: dict[str, object],
    indice: int,
    source_numbers: dict[str, int],
) -> dict[str, object]:
    normas_raw = bloco.get("normas_candidatas", [])
    normas = [item for item in normas_raw if isinstance(item, dict)] if isinstance(normas_raw, list) else []
    refs = [
        number
        for citation in normas
        if (number := _fonte_numero(citation, source_numbers)) is not None
    ]
    norma_principal = normas[0] if normas else None
    referencia = f"[{refs[0]}]" if refs else "[FONTE PENDENTE]"
    if norma_principal:
        regra = _compactar(norma_principal.get("trecho"), 620)
        autoridade = (
            f"{norma_principal.get('identificador', '')}, "
            f"{norma_principal.get('artigo', '')} {referencia}"
        )
    else:
        regra = "Nenhuma regra foi recuperada do corpus para este fato."
        autoridade = "Autoridade pendente"
    fato = _compactar(bloco.get("fato"), 1200)
    prova = _compactar(bloco.get("prova"), 1000)
    prova_ref = _compactar(bloco.get("referencia_prova"), 300)
    has_proof = bool(prova and "PENDENTE" not in prova.upper())
    has_norm = norma_principal is not None
    if has_proof and has_norm:
        application = (
            f"O fato delimitado é: {fato} A evidência indicada é {prova} "
            f"(referência {prova_ref}). A aderência entre essa evidência e cada elemento "
            "da regra deve ser demonstrada sem acrescentar circunstâncias que não estejam "
            "documentadas. A incidência é preliminar enquanto vigência, competência, "
            "exceções e fatos contrários não forem conferidos."
        )
        conclusion = (
            "Este bloco oferece suporte preliminar à tese, condicionado à validação "
            "integral da prova, do recorte temporal e da aplicabilidade da norma."
        )
    else:
        application = (
            "A subsunção não pode ser concluída: falta prova identificada ou autoridade "
            "normativa materializada no corpus."
        )
        conclusion = "Bloco bloqueado; não usar como conclusão jurídica."
    return {
        "numero": indice,
        "fato": fato,
        "prova": prova,
        "referencia_prova": prova_ref,
        "regra": regra,
        "autoridade": autoridade,
        "aplicacao": application,
        "contra_argumento_obrigatorio": (
            "Identificar a leitura adversa mais forte da regra, a exceção aplicável e a "
            "prova capaz de enfraquecer a inferência."
        ),
        "conclusao_condicionada": conclusion,
        "fontes": refs,
        "status": "estruturado_para_revisao" if has_proof and has_norm else "bloqueado",
    }


def _pontuar_qualidade(
    blocos: list[dict[str, object]],
    citacoes: list[dict[str, object]],
    auditoria: dict[str, object],
) -> dict[str, object]:
    total_blocks = len(blocos)
    ready_blocks = sum(item["status"] == "estruturado_para_revisao" for item in blocos)
    evidence = round((ready_blocks / total_blocks) * 25) if total_blocks else 0
    source_audit = round(float(str(auditoria.get("score", 0))) * 0.25)
    rule_application = round((ready_blocks / total_blocks) * 20) if total_blocks else 0
    temporal_declared = sum(
        item.get("confianca_temporal") == "validade_declarada_para_data" for item in citacoes
    )
    temporal = round((temporal_declared / len(citacoes)) * 15) if citacoes else 0
    # O harness formula o contraditório, mas não inventa autoridade adversa.
    adversarial = 5 if ready_blocks else 0
    score = evidence + source_audit + rule_application + temporal + adversarial
    return {
        "score": score,
        "maximo": 100,
        "componentes": {
            "fato_e_prova": {"score": evidence, "maximo": 25},
            "fonte_original": {"score": source_audit, "maximo": 25},
            "regra_e_aplicacao": {"score": rule_application, "maximo": 20},
            "tempo_e_espaco": {"score": temporal, "maximo": 15},
            "contraditorio": {"score": adversarial, "maximo": 15},
        },
        "interpretacao": (
            "O score mede completude do harness, não probabilidade de êxito nem correção jurídica."
        ),
    }


def redigir_argumento_com_harness(
    store: CorpusStore,
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Produz rascunho argumentativo rastreável e submetido a gates jurídicos."""
    base = construir_argumento(
        store,
        tese,
        fatos,
        pedido,
        lei,
        data_referencia,
        jurisdicao,
    )
    raw_citations = base.get("citacoes", [])
    citations = (
        [item for item in raw_citations if isinstance(item, dict)]
        if isinstance(raw_citations, list)
        else []
    )
    source_numbers = {
        str(item.get("artigo_id", "")): index
        for index, item in enumerate(citations, start=1)
    }
    raw_blocks = base.get("blocos_argumentativos", [])
    source_blocks = (
        [item for item in raw_blocks if isinstance(item, dict)]
        if isinstance(raw_blocks, list)
        else []
    )
    blocks = [
        _redigir_bloco(item, index, source_numbers)
        for index, item in enumerate(source_blocks, start=1)
    ]
    audit = base.get("auditoria_citacoes", {})
    typed_audit = audit if isinstance(audit, dict) else {}
    quality = _pontuar_qualidade(blocks, citations, typed_audit)
    blocked = any(item["status"] == "bloqueado" for item in blocks)
    response = (
        "A tese possui suporte normativo preliminar no corpus e pode ser desenvolvida, "
        "desde que os condicionantes e o contraditório abaixo sejam enfrentados."
        if blocks and not blocked
        else "A tese ainda não pode receber conclusão: há lacuna de prova ou de autoridade."
    )
    draft_sections = [
        {
            "titulo": f"{item['numero']}. Regra, prova e aplicação",
            "paragrafos": [
                f"Regra. {item['regra']} ({item['autoridade']}).",
                f"Aplicação. {item['aplicacao']}",
                f"Contraditório. {item['contra_argumento_obrigatorio']}",
                f"Conclusão do bloco. {item['conclusao_condicionada']}",
            ],
        }
        for item in blocks
    ]
    return {
        "schema": "mcp-juridico-harness-escrita-v1",
        "harness_version": HARNESS_ESCRITA_VERSION,
        "questao_juridica": _compactar(tese, 4000),
        "resposta_curta": response,
        "pedido": _compactar(pedido, 4000),
        "recorte_juridico": base["recorte_juridico"],
        "etapas": [
            {
                "ordem": index,
                "etapa": name,
                "status": "executada_com_gate",
            }
            for index, name in enumerate(ETAPAS_HARNESS, start=1)
        ],
        "blocos": blocks,
        "rascunho_argumentativo": draft_sections,
        "fontes": citations,
        "auditoria_citacoes": typed_audit,
        "qualidade": quality,
        "contraditorio": {
            "autoridade_adversa_encontrada": False,
            "regra": (
                "O corpus atual não pesquisa automaticamente jurisprudência adversa. "
                "Localizar e validar precedente contrário antes do uso profissional."
            ),
            "perguntas": base["red_team"],
        },
        "bloqueios": base["bloqueios"],
        "status": "bloqueado_por_evidencia" if blocked else "rascunho_para_revisao_humana",
        "pronto_para_protocolo": False,
        "fontes_metodologicas": list(FONTES_METODOLOGICAS),
        "limite": (
            "O harness executa uma disciplina de análise e redação; não simula consciência, "
            "não substitui advogado e não transforma material estrangeiro em direito brasileiro."
        ),
    }


__all__ = [
    "ETAPAS_HARNESS",
    "FONTES_METODOLOGICAS",
    "HARNESS_ESCRITA_VERSION",
    "redigir_argumento_com_harness",
]
