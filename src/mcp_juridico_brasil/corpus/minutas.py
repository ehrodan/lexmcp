"""Preparação de minutas profissionais ancoradas no corpus local."""

from __future__ import annotations

import json
from typing import Any, TypedDict

from mcp_juridico_brasil._core import JuridicoValidationError

from .store import CorpusStore


class _MinutaSpec(TypedDict):
    titulo: str
    campos: tuple[str, ...]
    secoes: tuple[str, ...]


_TIPOS: dict[str, _MinutaSpec] = {
    "contrato": {
        "titulo": "INSTRUMENTO PARTICULAR DE CONTRATO",
        "campos": ("parte_a", "parte_b", "objeto", "valor", "prazo", "foro"),
        "secoes": (
            "QUALIFICAÇÃO DAS PARTES",
            "OBJETO",
            "OBRIGAÇÕES DAS PARTES",
            "PREÇO E CONDIÇÕES DE PAGAMENTO",
            "PRAZO, VIGÊNCIA E RESCISÃO",
            "RESPONSABILIDADE E INADIMPLEMENTO",
            "PROTEÇÃO DE DADOS E CONFIDENCIALIDADE",
            "SOLUÇÃO DE CONTROVÉRSIAS E FORO",
        ),
    },
    "contrato_trabalho": {
        "titulo": "CONTRATO INDIVIDUAL DE TRABALHO",
        "campos": (
            "empregador",
            "empregado",
            "funcao",
            "remuneracao",
            "jornada",
            "inicio",
            "local_trabalho",
        ),
        "secoes": (
            "QUALIFICAÇÃO",
            "FUNÇÃO E ATIVIDADES",
            "LOCAL E MODALIDADE DE TRABALHO",
            "JORNADA E INTERVALOS",
            "REMUNERAÇÃO E BENEFÍCIOS",
            "DEVERES, CONFIDENCIALIDADE E DADOS",
            "SAÚDE E SEGURANÇA",
            "VIGÊNCIA E EXTINÇÃO",
        ),
    },
    "termo": {
        "titulo": "TERMO JURÍDICO",
        "campos": ("partes", "finalidade", "obrigacoes", "vigencia"),
        "secoes": ("PARTES", "FINALIDADE", "DECLARAÇÕES", "OBRIGAÇÕES", "VIGÊNCIA", "ASSINATURAS"),
    },
    "peticao_inicial": {
        "titulo": "PETIÇÃO INICIAL",
        "campos": ("juizo", "autor", "reu", "fatos", "pedidos", "valor_causa"),
        "secoes": (
            "ENDEREÇAMENTO",
            "QUALIFICAÇÃO DAS PARTES",
            "SÍNTESE FÁTICA",
            "FUNDAMENTOS JURÍDICOS",
            "TUTELA PROVISÓRIA, SE CABÍVEL",
            "PEDIDOS",
            "PROVAS",
            "VALOR DA CAUSA",
        ),
    },
    "contestacao": {
        "titulo": "CONTESTAÇÃO",
        "campos": ("juizo", "processo", "reu", "autor", "fatos", "teses", "pedidos"),
        "secoes": (
            "ENDEREÇAMENTO",
            "TEMPESTIVIDADE",
            "SÍNTESE DA DEMANDA",
            "PRELIMINARES",
            "MÉRITO",
            "PROVAS",
            "PEDIDOS",
        ),
    },
    "notificacao_extrajudicial": {
        "titulo": "NOTIFICAÇÃO EXTRAJUDICIAL",
        "campos": ("notificante", "notificado", "fatos", "exigencia", "prazo_resposta"),
        "secoes": ("PARTES", "FATOS", "FUNDAMENTO", "NOTIFICAÇÃO", "PRAZO", "CONSEQUÊNCIAS"),
    },
    "parecer": {
        "titulo": "PARECER JURÍDICO",
        "campos": ("consulente", "quesito", "fatos", "documentos"),
        "secoes": ("EMENTA", "RELATÓRIO", "DELIMITAÇÃO DA CONSULTA", "ANÁLISE", "RISCOS", "CONCLUSÃO"),
    },
    "requerimento": {
        "titulo": "REQUERIMENTO",
        "campos": ("destinatario", "requerente", "fatos", "pedido"),
        "secoes": ("DESTINATÁRIO", "QUALIFICAÇÃO", "FATOS", "FUNDAMENTOS", "REQUERIMENTOS"),
    },
    "politica_privacidade": {
        "titulo": "POLÍTICA DE PRIVACIDADE E PROTEÇÃO DE DADOS",
        "campos": ("controlador", "servico", "dados_tratados", "finalidades", "contato_dpo"),
        "secoes": (
            "CONTROLADOR E ESCOPO",
            "DADOS E FINALIDADES",
            "BASES LEGAIS",
            "COMPARTILHAMENTO",
            "RETENÇÃO E SEGURANÇA",
            "DIREITOS DOS TITULARES",
            "ENCARREGADO E CONTATO",
        ),
    },
}
_ALIASES = {"ct": "contrato_trabalho", "contrato_de_trabalho": "contrato_trabalho"}
_CAMPOS_POR_SECAO: dict[str, tuple[tuple[str, ...], ...]] = {
    "contrato": (
        ("parte_a", "parte_b"),
        ("objeto",),
        ("obrigacoes",),
        ("valor", "condicoes_pagamento"),
        ("prazo", "rescisao"),
        ("responsabilidade", "inadimplemento"),
        ("dados_pessoais", "confidencialidade"),
        ("foro",),
    ),
    "contrato_trabalho": (
        ("empregador", "empregado"),
        ("funcao", "atividades"),
        ("local_trabalho", "modalidade"),
        ("jornada", "intervalos"),
        ("remuneracao", "beneficios"),
        ("confidencialidade", "dados_pessoais"),
        ("saude_seguranca",),
        ("inicio", "vigencia", "extincao"),
    ),
    "termo": (
        ("partes",),
        ("finalidade",),
        ("declaracoes",),
        ("obrigacoes",),
        ("vigencia",),
        ("assinaturas",),
    ),
    "peticao_inicial": (
        ("juizo",),
        ("autor", "reu"),
        ("fatos",),
        ("fundamentos",),
        ("tutela",),
        ("pedidos",),
        ("provas",),
        ("valor_causa",),
    ),
    "contestacao": (
        ("juizo", "processo"),
        ("tempestividade",),
        ("fatos",),
        ("preliminares",),
        ("teses",),
        ("provas",),
        ("pedidos",),
    ),
    "notificacao_extrajudicial": (
        ("notificante", "notificado"),
        ("fatos",),
        ("fundamento",),
        ("exigencia",),
        ("prazo_resposta",),
        ("consequencias",),
    ),
    "parecer": (
        ("quesito",),
        ("fatos", "documentos"),
        ("quesito",),
        ("analise",),
        ("riscos",),
        ("conclusao",),
    ),
    "requerimento": (
        ("destinatario",),
        ("requerente",),
        ("fatos",),
        ("fundamentos",),
        ("pedido",),
    ),
    "politica_privacidade": (
        ("controlador", "servico"),
        ("dados_tratados", "finalidades"),
        ("bases_legais",),
        ("compartilhamento",),
        ("retencao", "seguranca"),
        ("direitos_titulares",),
        ("contato_dpo",),
    ),
}
_ROTULOS_CAMPOS = {
    "funcao": "FUNÇÃO",
    "remuneracao": "REMUNERAÇÃO",
    "condicoes_pagamento": "CONDIÇÕES DE PAGAMENTO",
    "obrigacoes": "OBRIGAÇÕES",
    "responsabilidade": "RESPONSABILIDADE",
    "dados_pessoais": "DADOS PESSOAIS",
    "saude_seguranca": "SAÚDE E SEGURANÇA",
    "vigencia": "VIGÊNCIA",
    "extincao": "EXTINÇÃO",
    "declaracoes": "DECLARAÇÕES",
    "fundamentos": "FUNDAMENTOS",
    "preliminares": "PRELIMINARES",
    "notificacao": "NOTIFICAÇÃO",
    "consequencias": "CONSEQUÊNCIAS",
    "analise": "ANÁLISE",
    "conclusao": "CONCLUSÃO",
    "dados_tratados": "DADOS TRATADOS",
    "finalidades": "FINALIDADES",
    "bases_legais": "BASES LEGAIS",
    "retencao": "RETENÇÃO",
    "seguranca": "SEGURANÇA",
}


def _valor(dados: dict[str, Any], campo: str) -> str:
    value = dados.get(campo)
    if value is None or value == "":
        return "[PREENCHER E VALIDAR]"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value).strip()


def preparar_minuta(
    store: CorpusStore,
    tipo_documento: str,
    objetivo: str,
    dados: dict[str, Any],
    tom: str = "técnico, claro e persuasivo",
) -> dict[str, object]:
    """Monta esqueleto e contexto recuperado; não produz documento pronto para assinatura."""
    normalized_type = _ALIASES.get(tipo_documento.strip().casefold(), tipo_documento.strip().casefold())
    spec = _TIPOS.get(normalized_type)
    if spec is None:
        raise JuridicoValidationError(
            "tipo_documento",
            tipo_documento,
            f"Tipos aceitos: {', '.join(sorted(_TIPOS))}.",
        )
    if not 10 <= len(objetivo.strip()) <= 4000:
        raise JuridicoValidationError(
            "objetivo",
            objetivo[:100],
            "Descreva o objetivo em 10 a 4000 caracteres.",
        )
    serialized = json.dumps(dados, ensure_ascii=False, default=str)
    if len(serialized) > 20000:
        raise JuridicoValidationError("dados", "payload", "Limite de 20.000 caracteres.")

    campos = tuple(str(item) for item in spec["campos"])
    secoes = tuple(str(item) for item in spec["secoes"])
    section_fields = _CAMPOS_POR_SECAO[normalized_type]
    all_fields = tuple(dict.fromkeys(field for group in section_fields for field in group))
    missing = [field for field in all_fields if not dados.get(field)]
    essential_missing = [field for field in campos if not dados.get(field)]
    query = " ".join(
        [normalized_type.replace("_", " "), objetivo, str(dados.get("fatos", "")), serialized[:4000]]
    )
    foundations = store.buscar(query, limite=6)
    citations = [
        {
            "lei": item.lei_titulo,
            "identificador": item.identificador,
            "artigo": item.rotulo,
            "trecho": item.texto[:900],
            "fonte_url": item.fonte_url,
            "fonte_sha256": item.fonte_sha256,
            "conteudo_sha256": item.conteudo_sha256,
            "consultado_em": item.consultado_em,
            "score": item.score_hibrido,
            "painel_neurodiverso": {
                "contextual": item.score_contextual,
                "literal": item.score_literal,
                "probatorio": item.score_probatorio,
                "sistemico": item.score_sistemico,
                "consenso": item.score_consenso,
                "divergencia": item.divergencia_cognitiva,
                "penalidade_redundancia": item.penalidade_redundancia,
            },
            "status_fonte": "fonte_primaria_oficial_indexada_localmente",
        }
        for item in foundations
    ]
    sections_text = []
    if len(section_fields) != len(secoes):
        raise RuntimeError("Configuração interna de seções e campos está inconsistente")
    for index, (section, related_fields) in enumerate(
        zip(secoes, section_fields, strict=True),
        start=1,
    ):
        content = "\n".join(
            f"{_ROTULOS_CAMPOS.get(field, field.replace('_', ' ').upper())}: {_valor(dados, field)}"
            for field in related_fields
        )
        sections_text.append(f"{index}. {section}\n{content}")
    minute = (
        f"{spec['titulo']}\n\n"
        + "\n\n".join(sections_text)
        + "\n\nLOCAL E DATA: [PREENCHER]\nASSINATURAS: [PREENCHER E CONFERIR PODERES]"
    )
    prompt = (
        f"Redija uma versão profissional de {spec['titulo']}, em português brasileiro, com tom {tom}. "
        "Use somente os fatos fornecidos; não invente datas, valores, partes, provas ou precedentes. "
        "Aplique, em cada tese material, a cadeia FATO → PROVA → NORMA → SUBSUNÇÃO → "
        "CONSEQUÊNCIA → PEDIDO. Diferencie lei citada de inferência. Preserve marcadores "
        "[PREENCHER E VALIDAR]. Toda base legal deve informar dispositivo, diploma/ano e hyperlink "
        "direto para a fonte oficial. LexML e agregadores servem apenas para descoberta e não "
        "substituem a publicação ou o inteiro teor oficial. Não use citação ornamental. "
        "Inclua cláusulas equilibradas, coerência entre definições e obrigações, e uma seção final de "
        "riscos/pontos para revisão humana. Faça revisão adversarial: apresente a melhor tese "
        "contrária, lacunas de prova, prescrição/decadência, competência, legitimidade, coerência "
        "dos pedidos e eventual distinção jurisprudencial. Fundamentos recuperados são candidatos: "
        "confira texto oficial, vigência e incidência antes de citar.\n\n"
        f"OBJETIVO:\n{objetivo}\n\nDADOS:\n{serialized}\n\n"
        f"ESTRUTURA BASE:\n{minute}"
    )
    return {
        "tipo_documento": normalized_type,
        "objetivo": objetivo.strip(),
        "minuta_base": minute,
        "prompt_redacao_profissional": prompt,
        "fundamentos_candidatos": citations,
        "campos_pendentes": missing,
        "campos_essenciais_pendentes": essential_missing,
        "pronta_para_assinar": False,
        "cadeia_argumentativa_obrigatoria": [
            "FATO",
            "PROVA",
            "NORMA",
            "SUBSUNÇÃO",
            "CONSEQUÊNCIA",
            "PEDIDO",
        ],
        "controle_de_citacoes": {
            "fonte_original_obrigatoria": True,
            "lexml_isolado_suficiente": False,
            "jurisprudencia_sem_inteiro_teor_oficial": "bloqueada",
            "citacoes_com_hash_local": len(citations),
        },
        "red_team_obrigatorio": [
            "Melhor tese contrária",
            "Fatos sem prova",
            "Prescrição ou decadência",
            "Competência, legitimidade e interesse",
            "Coerência dos pedidos",
            "Vigência e distinção jurisprudencial",
        ],
        "revisao_obrigatoria": (
            "Minuta assistida por software. Advogado habilitado deve confirmar competência, fatos, "
            "provas, vigência, jurisprudência, cláusulas, prazos e adequação ao caso antes do uso."
        ),
        "metodo": {
            "recuperacao": "híbrida local: embedding determinístico + cobertura lexical",
            "fundamentos_recuperados": len(citations),
            "dados_recebidos": list(dados),
        },
    }


def tipos_minuta() -> dict[str, object]:
    return {
        "tipos": [
            {
                "codigo": key,
                "titulo": str(value["titulo"]),
                "campos": list(value["campos"]),
            }
            for key, value in _TIPOS.items()
        ],
        "aliases": dict(_ALIASES),
    }


__all__ = ["preparar_minuta", "tipos_minuta"]
