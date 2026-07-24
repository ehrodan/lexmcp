"""Escrita jurídica estruturada, auditoria de fontes e documentos Visual Law."""

from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

from mcp_juridico_brasil._core import JuridicoValidationError

from .store import CorpusStore, ResultadoBusca

CADEIA_ARGUMENTATIVA = (
    "FATO",
    "PROVA",
    "NORMA",
    "SUBSUNÇÃO",
    "CONSEQUÊNCIA",
    "PEDIDO",
)

_SLUG_RE = re.compile(r"[^a-z0-9-]+")
_HOSTS_LEGISLACAO = frozenset(
    {
        "planalto.gov.br",
        "www.planalto.gov.br",
        "in.gov.br",
        "www.in.gov.br",
        "gov.br",
        "www.gov.br",
        "atos.cnj.jus.br",
    }
)
_HOSTS_DESCOBERTA = frozenset({"lexml.gov.br", "www.lexml.gov.br"})


def _texto(value: object, limite: int, campo: str, minimo: int = 1) -> str:
    clean = str(value or "").strip()
    if not minimo <= len(clean) <= limite:
        raise JuridicoValidationError(
            campo,
            clean[:100],
            f"Use entre {minimo} e {limite} caracteres.",
        )
    return clean


def _host_oficial_judiciario(host: str) -> bool:
    return host == "jus.br" or host.endswith(".jus.br")


def classificar_fonte(url: str) -> dict[str, object]:
    """Classifica URL sem fazer rede; a evidência de conteúdo vem do corpus/hash."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        parsed = urlparse("")
    host = (parsed.hostname or "").casefold().rstrip(".")
    https = parsed.scheme.casefold() == "https"
    if https and host in _HOSTS_LEGISLACAO:
        return {
            "host": host,
            "https": True,
            "categoria": "fonte_primaria_oficial",
            "fonte_original": True,
            "aceita_como_autoridade": True,
        }
    if https and _host_oficial_judiciario(host):
        return {
            "host": host,
            "https": True,
            "categoria": "fonte_judiciaria_oficial",
            "fonte_original": True,
            "aceita_como_autoridade": True,
        }
    if https and host in _HOSTS_DESCOBERTA:
        return {
            "host": host,
            "https": True,
            "categoria": "indice_oficial_de_descoberta",
            "fonte_original": False,
            "aceita_como_autoridade": False,
        }
    return {
        "host": host,
        "https": https,
        "categoria": "fonte_nao_validada",
        "fonte_original": False,
        "aceita_como_autoridade": False,
    }


def _citacao_de_resultado(item: ResultadoBusca) -> dict[str, object]:
    return {
        "tipo": "legislacao",
        "artigo_id": item.artigo_id,
        "lei_codigo": item.lei_codigo,
        "lei": item.lei_titulo,
        "identificador": item.identificador,
        "artigo": item.rotulo,
        "trecho": item.texto[:1200],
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
        "score_recuperacao": item.score_hibrido,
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
        "status_fonte": classificar_fonte(item.fonte_url)["categoria"],
    }


def auditar_citacoes(
    store: CorpusStore,
    citacoes: list[dict[str, Any]],
) -> dict[str, object]:
    """Audita requisitos mínimos e vínculo com o corpus local, sem fingir vigência."""
    if len(citacoes) > 50:
        raise JuridicoValidationError("citacoes", "payload", "Limite de 50 citações.")
    resultados: list[dict[str, object]] = []
    bloqueios_gerais: list[str] = []
    for index, citacao in enumerate(citacoes, start=1):
        tipo = str(citacao.get("tipo", "legislacao")).strip().casefold()
        fonte_url = str(
            citacao.get("fonte_url") or citacao.get("inteiro_teor_url") or ""
        ).strip()
        fonte = classificar_fonte(fonte_url)
        bloqueios: list[str] = []
        alertas: list[str] = []
        if not fonte_url:
            bloqueios.append("URL da fonte original ausente.")
        elif not fonte["aceita_como_autoridade"]:
            if fonte["categoria"] == "indice_oficial_de_descoberta":
                bloqueios.append(
                    "LexML é índice de descoberta; informe a publicação ou inteiro teor oficial."
                )
            else:
                bloqueios.append("Fonte não pertence a domínio oficial aceito ou não usa HTTPS.")

        if tipo == "jurisprudencia":
            if not str(citacao.get("tribunal", "")).strip():
                bloqueios.append("Tribunal ausente na citação jurisprudencial.")
            if not str(citacao.get("identificador", "")).strip():
                bloqueios.append("Identificador do julgado ausente.")
            if not str(citacao.get("data_julgamento", "")).strip():
                alertas.append("Data de julgamento não informada.")
            if fonte["categoria"] != "fonte_judiciaria_oficial":
                bloqueios.append("Jurisprudência exige inteiro teor em domínio oficial do Judiciário.")
        elif tipo == "legislacao":
            if not str(citacao.get("identificador", "")).strip():
                bloqueios.append("Diploma/identificador legal ausente.")
            if not str(citacao.get("artigo", "")).strip():
                bloqueios.append("Dispositivo legal ausente.")
            artigo_id = str(citacao.get("artigo_id", "")).strip()
            if artigo_id:
                local = store.obter_artigo(artigo_id)
                if local is None:
                    bloqueios.append("Artigo não encontrado no corpus local auditável.")
                elif str(local["fonte_url"]) != fonte_url:
                    bloqueios.append("URL informada diverge da fonte registrada no corpus.")
            else:
                alertas.append("Sem artigo_id: não foi possível conferir o vínculo com o corpus local.")
        else:
            bloqueios.append("Tipo de citação não suportado; use legislacao ou jurisprudencia.")

        if not str(citacao.get("consultado_em", "")).strip():
            alertas.append("Data da última consulta não informada.")
        if tipo == "legislacao" and not str(citacao.get("conteudo_sha256", "")).strip():
            alertas.append("Hash do conteúdo local não informado.")

        aprovado = not bloqueios
        if bloqueios:
            bloqueios_gerais.extend(f"Citação {index}: {item}" for item in bloqueios)
        resultados.append(
            {
                "indice": index,
                "tipo": tipo,
                "fonte_url": fonte_url,
                "classificacao_fonte": fonte,
                "aprovada": aprovado,
                "bloqueios": bloqueios,
                "alertas": alertas,
            }
        )

    total = len(resultados)
    aprovadas = sum(1 for item in resultados if item["aprovada"])
    score = round((aprovadas / total) * 100) if total else 0
    if not total:
        bloqueios_gerais.append("Nenhuma citação foi apresentada.")
    return {
        "aprovada": not bloqueios_gerais,
        "score": score,
        "total": total,
        "aprovadas": aprovadas,
        "resultados": resultados,
        "bloqueios": bloqueios_gerais,
        "politica": (
            "Citação jurídica utilizável exige fonte primária oficial. LexML serve para descoberta; "
            "agregadores e links sem inteiro teor oficial não satisfazem esta auditoria."
        ),
        "limite": (
            "A auditoria confirma origem, completude mínima e vínculo local; não substitui análise "
            "de vigência, aplicabilidade, distinção jurisprudencial ou controle de constitucionalidade."
        ),
    }


def _normalizar_fatos(
    store: CorpusStore, fatos: list[dict[str, Any]]
) -> list[dict[str, str]]:
    if not 1 <= len(fatos) <= 20:
        raise JuridicoValidationError("fatos", str(len(fatos)), "Informe de 1 a 20 fatos.")
    normalized: list[dict[str, str]] = []
    for index, item in enumerate(fatos, start=1):
        description = _texto(item.get("descricao"), 4000, f"fatos[{index}].descricao", 3)
        proof = str(item.get("prova") or "").strip()[:4000]
        reference = str(item.get("referencia_prova") or "").strip()[:1000]
        law = str(item.get("lei") or "").strip().casefold()
        if law and not store.tem_lei(law):
            raise JuridicoValidationError(
                f"fatos[{index}].lei",
                law,
                "Use um código já sincronizado no corpus local.",
            )
        normalized.append(
            {
                "descricao": description,
                "prova": proof,
                "referencia_prova": reference,
                "lei": law,
            }
        )
    return normalized


def construir_argumento(
    store: CorpusStore,
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Monta matriz argumentativa rastreável; não inventa conclusão nem precedente."""
    clean_thesis = _texto(tese, 4000, "tese", 10)
    clean_request = _texto(pedido, 4000, "pedido", 3)
    normalized_facts = _normalizar_fatos(store, fatos)
    chains: list[dict[str, object]] = []
    citations_by_id: dict[str, dict[str, object]] = {}
    blockers: list[str] = []
    for index, fact in enumerate(normalized_facts, start=1):
        # O fato recebe peso lexical maior para evitar que uma tese ampla faça todos os
        # blocos convergirem para o mesmo diploma.
        query = " ".join((fact["descricao"], fact["descricao"], fact["prova"], clean_thesis))
        fact_law = fact["lei"] or lei
        candidates = store.buscar(
            query,
            limite=2,
            lei=fact_law,
            data_referencia=data_referencia,
            jurisdicao=jurisdicao,
        )
        citations = [_citacao_de_resultado(item) for item in candidates]
        for citation in citations:
            citations_by_id[str(citation["artigo_id"])] = citation
        if not fact["prova"]:
            blockers.append(f"Fato {index}: prova não informada.")
        if not citations:
            blockers.append(f"Fato {index}: nenhum fundamento foi recuperado do corpus.")
        chains.append(
            {
                "fato": fact["descricao"],
                "prova": fact["prova"] or "[PENDENTE: identificar e validar a prova]",
                "referencia_prova": fact["referencia_prova"] or "[PENDENTE]",
                "filtro_lei": fact_law,
                "normas_candidatas": citations,
                "subsuncao": (
                    "Demonstrar, sem ampliar os fatos, como os elementos da norma se conectam "
                    "à prova indicada; explicitar premissas e eventuais exceções."
                ),
                "consequencia": (
                    "Definir a consequência jurídica somente após validar vigência, incidência, "
                    "competência e eventual jurisprudência aplicável."
                ),
                "pedido": clean_request,
                "status": "bloqueado" if not fact["prova"] or not citations else "pronto_para_revisao",
            }
        )

    all_citations = list(citations_by_id.values())
    citation_audit = auditar_citacoes(store, all_citations)
    audit_blockers = citation_audit.get("bloqueios", [])
    if isinstance(audit_blockers, list):
        blockers.extend(str(item) for item in audit_blockers)
    ready = not blockers
    return {
        "tese": clean_thesis,
        "pedido": clean_request,
        "recorte_juridico": {
            "data_referencia": data_referencia,
            "jurisdicao": jurisdicao or "todas_as_indexadas",
            "regra": (
                "Aplicabilidade temporal e territorial deve ser confirmada contra a versão "
                "oficial e os fatos do caso. Ausência de datas históricas no corpus gera cautela."
            ),
        },
        "cadeia": list(CADEIA_ARGUMENTATIVA),
        "blocos_argumentativos": chains,
        "citacoes": all_citations,
        "auditoria_citacoes": citation_audit,
        "bloqueios": list(dict.fromkeys(blockers)),
        "status": "pronto_para_revisao_humana" if ready else "bloqueado_por_evidencia",
        "pronto_para_protocolo": False,
        "red_team": {
            "questoes_obrigatorias": [
                "Qual é a melhor tese contrária e qual prova a sustenta?",
                "Há fato essencial ainda sem documento, data, autoria ou cadeia de custódia?",
                "Há prescrição, decadência, ilegitimidade, incompetência ou falta de interesse?",
                "A norma recuperada está vigente e incide exatamente sobre o caso?",
                "Os pedidos principal, subsidiário e probatório são compatíveis entre si?",
                "Existe jurisprudência oficial atual e há distinção relevante?",
            ],
            "jurisprudencia": (
                "Não gerada automaticamente. Só incorporar julgado com identificador, tribunal, "
                "data e link oficial para o inteiro teor aprovado pela auditoria."
            ),
        },
        "politica_de_escrita": (
            "Incisiva na tese, conservadora na prova. Cada afirmação material deve permanecer "
            "ligada a fato, prova e autoridade oficial; citações ornamentais são recusadas."
        ),
    }


def _slug(value: str) -> str:
    normalized = (
        value.casefold()
        .replace("á", "a")
        .replace("à", "a")
        .replace("ã", "a")
        .replace("â", "a")
        .replace("é", "e")
        .replace("ê", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("õ", "o")
        .replace("ô", "o")
        .replace("ú", "u")
        .replace("ç", "c")
    )
    return _SLUG_RE.sub("-", normalized).strip("-")[:80] or "documento-visual-law"


def _write_atomic(path: Path, content: str) -> None:
    temporary = path.parent / f".{path.name}.{uuid4().hex}.tmp"
    temporary.write_text(content, encoding="utf-8", newline="\n")
    temporary.replace(path)


def _render_source(citation: dict[str, object], index: int) -> str:
    law = html.escape(str(citation.get("lei", "Fonte")))
    identifier = html.escape(str(citation.get("identificador", "")))
    article = html.escape(str(citation.get("artigo", "")))
    url = html.escape(str(citation.get("fonte_url", "")), quote=True)
    consulted = html.escape(str(citation.get("consultado_em", "não informada")))
    digest = html.escape(str(citation.get("conteudo_sha256", ""))[:16])
    return (
        f'<li id="fonte-{index}"><a href="{url}" target="_blank" rel="noopener noreferrer">'
        f"{law} — {article}</a><span>{identifier}</span>"
        f"<small>Consulta: {consulted} · SHA-256: {digest}…</small></li>"
    )


def _render_chain_block(block: dict[str, object], index: int, source_map: dict[str, int]) -> str:
    citations = block.get("normas_candidatas", [])
    refs: list[str] = []
    if isinstance(citations, list):
        for citation in citations:
            if isinstance(citation, dict):
                article_id = str(citation.get("artigo_id", ""))
                source_number = source_map.get(article_id)
                if source_number is not None:
                    refs.append(
                        f'<a class="source-ref" href="#fonte-{source_number}" '
                        f'aria-label="Ir para a fonte {source_number}">[{source_number}]</a>'
                    )
    status = html.escape(str(block.get("status", "")))
    fact = html.escape(str(block.get("fato", "")))
    proof = html.escape(str(block.get("prova", "")))
    proof_ref = html.escape(str(block.get("referencia_prova", "")))
    subsumption = html.escape(str(block.get("subsuncao", "")))
    consequence = html.escape(str(block.get("consequencia", "")))
    request = html.escape(str(block.get("pedido", "")))
    return f"""
    <article class="argument" aria-labelledby="argumento-{index}">
      <div class="argument-head">
        <p class="eyebrow">Bloco argumentativo</p>
        <h3 id="argumento-{index}">Fato {index}</h3>
        <span class="status {status}">{status.replace('_', ' ')}</span>
      </div>
      <dl class="reasoning-grid">
        <div><dt>Fato</dt><dd>{fact}</dd></div>
        <div><dt>Prova</dt><dd>{proof}<small>{proof_ref}</small></dd></div>
        <div><dt>Norma</dt><dd>{' '.join(refs) or '[PENDENTE]'}</dd></div>
        <div><dt>Subsunção</dt><dd>{subsumption}</dd></div>
        <div><dt>Consequência</dt><dd>{consequence}</dd></div>
        <div><dt>Pedido</dt><dd>{request}</dd></div>
      </dl>
    </article>"""


def renderizar_visual_law(titulo: str, argumento: dict[str, object]) -> str:
    """Renderiza HTML autocontido, acessível, responsivo e pronto para impressão."""
    safe_title = html.escape(titulo)
    thesis = html.escape(str(argumento["tese"]))
    request = html.escape(str(argumento["pedido"]))
    status = html.escape(str(argumento["status"]))
    recorte = argumento.get("recorte_juridico", {})
    typed_recorte = recorte if isinstance(recorte, dict) else {}
    temporal = html.escape(str(typed_recorte.get("data_referencia") or "snapshot atual"))
    territorial = html.escape(str(typed_recorte.get("jurisdicao") or "todas_as_indexadas"))
    created = datetime.now(tz=timezone.utc).isoformat()
    citations = argumento.get("citacoes", [])
    typed_citations = [item for item in citations if isinstance(item, dict)] if isinstance(citations, list) else []
    source_map = {
        str(item.get("artigo_id", "")): index
        for index, item in enumerate(typed_citations, start=1)
    }
    sources_html = "".join(
        _render_source(item, index) for index, item in enumerate(typed_citations, start=1)
    )
    blocks = argumento.get("blocos_argumentativos", [])
    typed_blocks = [item for item in blocks if isinstance(item, dict)] if isinstance(blocks, list) else []
    blocks_html = "".join(
        _render_chain_block(item, index, source_map)
        for index, item in enumerate(typed_blocks, start=1)
    )
    blockers = argumento.get("bloqueios", [])
    blocker_items = blockers if isinstance(blockers, list) else []
    blockers_html = "".join(f"<li>{html.escape(str(item))}</li>" for item in blocker_items)
    audit = argumento.get("auditoria_citacoes", {})
    score = html.escape(str(audit.get("score", 0))) if isinstance(audit, dict) else "0"
    return f"""<!doctype html>
<html lang="pt-BR" data-theme="light" data-reading="standard">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>{safe_title} · Visual Law</title>
  <style>
    :root {{
      --navy: #001f5b; --blue: #003087; --cyan: #087aa5; --green: #1a7a4a;
      --ink: #172033; --muted: #566074; --paper: #ffffff; --canvas: #f4f6fa;
      --line: #d7ddea; --soft-blue: #e8f0ff; --soft-green: #e8f5ed; --soft-red: #fff0ef;
      --danger: #a12a24; --focus: #006fc9; --radius: 12px;
    }}
    [data-theme="dark"] {{
      --ink: #edf2ff; --muted: #b8c0d4; --paper: #101727; --canvas: #0a1020;
      --line: #34415c; --soft-blue: #132951; --soft-green: #123b2b; --soft-red: #401c20;
      --navy: #dce8ff; --blue: #7fa8ff; --cyan: #67cef2; --green: #6bd39d;
      --danger: #ffaaa5; --focus: #8dd7ff;
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{ margin: 0; background: var(--canvas); color: var(--ink); font-family: Inter, Aptos, Arial, sans-serif; line-height: 1.6; }}
    a {{ color: var(--blue); text-underline-offset: 3px; }}
    a:focus-visible, button:focus-visible {{ outline: 3px solid var(--focus); outline-offset: 4px; }}
    .skip {{ position: absolute; left: -9999px; top: 8px; }}
    .skip:focus {{ left: 8px; background: var(--paper); padding: 8px 12px; }}
    .toolbar {{ display: flex; justify-content: flex-end; gap: 8px; max-width: 1120px; margin: 0 auto; padding: 16px 24px 0; }}
    button {{ border: 1px solid var(--line); background: var(--paper); color: var(--ink); border-radius: 8px; padding: 8px 12px; font: inherit; font-weight: 700; cursor: pointer; }}
    main {{ max-width: 1120px; margin: 0 auto; padding: 24px 24px 64px; }}
    .masthead {{ border-top: 8px solid var(--blue); background: var(--paper); padding: 48px; border-radius: var(--radius); }}
    .brand {{ color: var(--blue); font-size: .875rem; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; }}
    h1 {{ max-width: 18ch; color: var(--navy); font-size: clamp(2rem, 5vw, 4rem); line-height: 1.05; letter-spacing: -.035em; margin: 16px 0 24px; }}
    h2 {{ color: var(--navy); font-size: clamp(1.5rem, 3vw, 2.25rem); line-height: 1.15; margin: 0 0 24px; }}
    h3 {{ color: var(--navy); font-size: 1.25rem; margin: 0; }}
    .thesis {{ max-width: 72ch; font-size: 1.125rem; margin: 0; }}
    .meta {{ display: flex; flex-wrap: wrap; gap: 12px 24px; margin-top: 32px; color: var(--muted); font-size: .875rem; }}
    .status {{ display: inline-flex; align-items: center; width: fit-content; border-radius: 999px; padding: 4px 12px; background: var(--soft-green); color: var(--green); font-size: .75rem; font-weight: 800; text-transform: uppercase; letter-spacing: .04em; }}
    .status.bloqueado, .status.bloqueado_por_evidencia {{ color: var(--danger); background: var(--soft-red); }}
    .chain-nav {{ display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; padding: 24px 0; margin: 32px 0 48px; border-bottom: 1px solid var(--line); }}
    .chain-nav span {{ display: grid; place-items: center; min-height: 48px; border: 1px solid var(--line); border-radius: 8px; color: var(--blue); background: var(--paper); font-size: .75rem; font-weight: 800; letter-spacing: .04em; }}
    section {{ margin-top: 64px; }}
    .summary {{ display: grid; grid-template-columns: 2fr 1fr; gap: 48px; border-top: 1px solid var(--line); padding-top: 32px; }}
    .summary p {{ max-width: 72ch; margin: 0; }}
    .score {{ display: flex; align-items: baseline; gap: 8px; color: var(--blue); font-weight: 800; }}
    .score strong {{ font-size: 3rem; line-height: 1; }}
    .arguments {{ display: grid; gap: 48px; }}
    .argument {{ border-top: 4px solid var(--blue); padding-top: 24px; }}
    .argument-head {{ display: grid; grid-template-columns: 1fr auto; gap: 8px 24px; align-items: center; margin-bottom: 24px; }}
    .eyebrow {{ grid-column: 1 / -1; color: var(--muted); font-size: .75rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; margin: 0; }}
    .reasoning-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 0; margin: 0; border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; }}
    .reasoning-grid > div {{ min-width: 0; padding: 24px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line); background: var(--paper); }}
    .reasoning-grid > div:nth-child(3n) {{ border-right: 0; }}
    .reasoning-grid > div:nth-last-child(-n+3) {{ border-bottom: 0; }}
    dt {{ color: var(--green); font-size: .75rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; }}
    dd {{ margin: 8px 0 0; overflow-wrap: anywhere; }}
    dd small {{ display: block; color: var(--muted); margin-top: 8px; }}
    .source-ref {{ display: inline-flex; margin-right: 8px; font-weight: 800; }}
    .risk {{ border: 1px solid var(--danger); background: var(--soft-red); border-radius: var(--radius); padding: 24px; }}
    .risk ul {{ margin: 12px 0 0; padding-left: 24px; }}
    .sources {{ padding: 0; list-style: none; border-top: 1px solid var(--line); }}
    .sources li {{ display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 4px 24px; padding: 16px 0; border-bottom: 1px solid var(--line); }}
    .sources a {{ overflow-wrap: anywhere; font-weight: 800; }}
    .sources span {{ color: var(--muted); }}
    .sources small {{ grid-column: 1 / -1; color: var(--muted); overflow-wrap: anywhere; }}
    footer {{ max-width: 1120px; margin: 0 auto; padding: 0 24px 48px; color: var(--muted); font-size: .875rem; }}
    [data-reading="focus"] body {{ line-height: 1.8; }}
    [data-reading="focus"] main, [data-reading="focus"] footer, [data-reading="focus"] .toolbar {{ max-width: 900px; }}
    [data-reading="focus"] .masthead h1 {{ max-width: 22ch; }}
    [data-reading="focus"] .chain-nav {{ grid-template-columns: repeat(3, 1fr); }}
    [data-reading="focus"] .reasoning-grid {{ grid-template-columns: 1fr; }}
    [data-reading="focus"] .reasoning-grid > div, [data-reading="focus"] .reasoning-grid > div:nth-child(3n) {{ border-right: 0; border-bottom: 1px solid var(--line); }}
    [data-reading="focus"] .reasoning-grid > div:last-child {{ border-bottom: 0; }}
    [data-reading="focus"] .meta {{ color: var(--ink); }}
    @media (max-width: 760px) {{
      .toolbar {{ padding-inline: 16px; flex-wrap: wrap; }} .toolbar button {{ flex: 1 1 150px; }}
      main {{ padding: 16px 16px 48px; }} .masthead {{ padding: 32px 24px; }}
      .chain-nav {{ grid-template-columns: repeat(2, 1fr); }} .summary {{ grid-template-columns: 1fr; gap: 24px; }}
      .argument-head {{ grid-template-columns: 1fr; }} .argument-head .status {{ grid-column: 1; }}
      .reasoning-grid {{ grid-template-columns: 1fr; }} .reasoning-grid > div, .reasoning-grid > div:nth-child(3n) {{ border-right: 0; border-bottom: 1px solid var(--line); }}
      .reasoning-grid > div:last-child {{ border-bottom: 0; }} .sources li {{ grid-template-columns: 1fr; }} .sources small {{ grid-column: auto; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ html {{ scroll-behavior: auto; }} }}
    @media (prefers-contrast: more) {{ :root {{ --line: #667085; }} a {{ text-decoration-thickness: 2px; }} }}
    @media print {{
      :root {{ --paper: #fff; --canvas: #fff; --ink: #111827; --navy: #001f5b; --line: #cbd2df; }}
      @page {{ size: A4; margin: 1.5cm; }} body {{ background: #fff; }} .toolbar, .skip {{ display: none; }}
      main, footer {{ max-width: none; padding: 0; }} .masthead {{ padding: 24px 0; border-radius: 0; }}
      section {{ break-inside: avoid; }} .argument {{ break-inside: avoid; }} a {{ color: #001f5b; }}
    }}
  </style>
</head>
<body>
  <a class="skip" href="#conteudo">Pular para o conteúdo</a>
  <div class="toolbar" role="toolbar" aria-label="Ações do documento">
    <button type="button" id="tema">Alternar tema</button>
    <button type="button" id="foco" aria-pressed="false">Modo foco</button>
    <button type="button" onclick="window.print()">Imprimir / PDF</button>
  </div>
  <main id="conteudo">
    <header class="masthead">
      <p class="brand">MCP Jurídico Brasil · Visual Law</p>
      <h1>{safe_title}</h1>
      <p class="thesis">{thesis}</p>
      <div class="meta"><span class="status {status}">{status.replace('_', ' ')}</span><span>Tempo: {temporal}</span><span>Espaço: {territorial}</span><span>Gerado em {html.escape(created)}</span><span>Revisão humana obrigatória</span></div>
    </header>
    <nav class="chain-nav" aria-label="Cadeia argumentativa">
      <span>Fato</span><span>Prova</span><span>Norma</span><span>Subsunção</span><span>Consequência</span><span>Pedido</span>
    </nav>
    <section aria-labelledby="visao-geral">
      <h2 id="visao-geral">Leitura executiva</h2>
      <div class="summary"><div><p><strong>Pedido:</strong> {request}</p><p>O documento organiza evidências e fontes oficiais; não declara procedência nem substitui estratégia jurídica individualizada.</p></div><div><p class="score"><strong>{score}</strong><span>/ 100<br>fontes aprovadas</span></p></div></div>
    </section>
    <section aria-labelledby="argumentos"><h2 id="argumentos">Matriz de argumentação</h2><div class="arguments">{blocks_html}</div></section>
    <section aria-labelledby="pendencias"><h2 id="pendencias">Riscos e pendências</h2><div class="risk"><strong>Não protocolar sem resolver estes pontos.</strong><ul>{blockers_html or '<li>Sem bloqueio automático; ainda exige revisão humana integral.</li>'}</ul></div></section>
    <section aria-labelledby="fontes"><h2 id="fontes">Livro de fontes originais</h2><ol class="sources">{sources_html or '<li>Nenhuma fonte aprovada.</li>'}</ol></section>
  </main>
  <footer>Documento de apoio. Confirmar fatos, provas, vigência, precedentes e adequação processual com profissional habilitado.</footer>
  <script>
    const root = document.documentElement;
    const button = document.getElementById('tema');
    const focusButton = document.getElementById('foco');
    button.addEventListener('click', () => {{ root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark'; }});
    focusButton.addEventListener('click', () => {{
      const active = root.dataset.reading !== 'focus';
      root.dataset.reading = active ? 'focus' : 'standard';
      focusButton.setAttribute('aria-pressed', String(active));
    }});
  </script>
</body>
</html>"""


def gerar_visual_law(
    store: CorpusStore,
    output_dir: str | Path,
    titulo: str,
    tese: str,
    fatos: list[dict[str, Any]],
    pedido: str,
    nome_arquivo: str | None = None,
    lei: str | None = None,
    data_referencia: str | None = None,
    jurisdicao: str | None = None,
) -> dict[str, object]:
    """Gera HTML e sidecar JSON com escrita segura e confinamento de caminho."""
    clean_title = _texto(titulo, 240, "titulo", 3)
    argument = construir_argumento(
        store,
        tese,
        fatos,
        pedido,
        lei,
        data_referencia,
        jurisdicao,
    )
    base = Path(output_dir).expanduser().resolve()
    base.mkdir(parents=True, exist_ok=True)
    slug = _slug(nome_arquivo or clean_title)
    html_path = (base / f"{slug}.html").resolve()
    json_path = (base / f"{slug}.auditoria.json").resolve()
    if html_path.parent != base or json_path.parent != base:
        raise JuridicoValidationError("nome_arquivo", slug, "Caminho de saída inválido.")
    markup = renderizar_visual_law(clean_title, argument)
    _write_atomic(html_path, markup)
    sidecar = {
        "schema": "mcp-juridico-visual-law-v1",
        "gerado_em": datetime.now(tz=timezone.utc).isoformat(),
        "arquivo_html": str(html_path),
        "argumento": argument,
    }
    _write_atomic(json_path, json.dumps(sidecar, ensure_ascii=False, indent=2, default=str))
    return {
        "arquivo_html": str(html_path),
        "arquivo_auditoria": str(json_path),
        "status": argument["status"],
        "auditoria_citacoes": argument["auditoria_citacoes"],
        "bloqueios": argument["bloqueios"],
        "pronto_para_protocolo": False,
        "aviso": "Saída Visual Law de apoio; revisão humana jurídica e probatória obrigatória.",
    }


__all__ = [
    "CADEIA_ARGUMENTATIVA",
    "auditar_citacoes",
    "classificar_fonte",
    "construir_argumento",
    "gerar_visual_law",
    "renderizar_visual_law",
]
