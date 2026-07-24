"""RPA finito para sincronizar textos legais em fontes oficiais permitidas."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timezone
from http.client import RemoteDisconnected
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

import httpx

from mcp_juridico_brasil._core import JuridicoAPIError, JuridicoValidationError, settings

from .catalogo import FONTES_POR_CODIGO, FONTES_PRINCIPAIS, HOSTS_OFICIAIS, FonteLei
from .parser import (
    INDEXADOR_PDF_VERSION,
    INDEXADOR_VERSION,
    decodificar_html,
    extrair_artigos,
    extrair_itens_pdf,
)
from .store import CorpusStore

_MAX_CONCORRENCIA = 3
_MAX_RESPOSTA = 40 * 1024 * 1024
_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "Chrome/132 Safari/537.36 MCP-Juridico-Brasil/0.3"
)
_CHALLENGE_MARKERS = (
    "verificação de segurança",
    "verificacao de seguranca",
    "security check",
    "captcha",
    "cf-chl-",
)


def validar_fonte_oficial(url: str) -> None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS_OFICIAIS:
        raise JuridicoValidationError(
            "fonte_url",
            url,
            "O RPA aceita apenas HTTPS nos hosts oficiais allowlisted do Planalto.",
        )
    if parsed.username or parsed.password or parsed.port not in (None, 443):
        raise JuridicoValidationError(
            "fonte_url",
            url,
            "Credenciais e portas alternativas não são permitidas.",
        )


def _baixar_urllib(fonte: FonteLei) -> tuple[bytes, str]:
    """Fallback síncrono isolado em thread para servidores incompatíveis com httpx."""
    request = Request(
        fonte.url,
        headers={
            "Accept": "text/html,application/xhtml+xml,application/pdf",
            "User-Agent": _USER_AGENT,
        },
    )
    try:
        with urlopen(request, timeout=settings.juridico_http_timeout) as response:
            final_url = str(response.geturl())
            validar_fonte_oficial(final_url)
            status = int(response.status)
            content_type = str(response.headers.get("content-type", "")).casefold()
            payload = bytes(response.read(_MAX_RESPOSTA + 1))
    except HTTPError as exc:
        raise JuridicoAPIError("Planalto", exc.code) from exc
    except (URLError, TimeoutError, RemoteDisconnected) as exc:
        raise JuridicoAPIError("Planalto", reason=type(exc).__name__) from exc
    if not any(kind in content_type for kind in ("html", "xhtml", "pdf")):
        raise JuridicoAPIError(
            "Planalto",
            status,
            f"Tipo de conteúdo inesperado: {content_type or 'ausente'}",
        )
    if len(payload) > _MAX_RESPOSTA:
        raise JuridicoAPIError(
            "Planalto",
            status,
            f"Documento excede {_MAX_RESPOSTA} bytes",
        )
    preview = decodificar_html(payload[:20000]).casefold() if "pdf" not in content_type else ""
    if preview and any(marker in preview for marker in _CHALLENGE_MARKERS):
        raise JuridicoAPIError(
            "Planalto",
            status,
            "A fonte devolveu desafio de segurança em HTML; sincronização recusada.",
        )
    return payload, content_type


async def _baixar(
    client: httpx.AsyncClient,
    fonte: FonteLei,
    *,
    fallback_urllib: bool = False,
) -> tuple[bytes, str]:
    validar_fonte_oficial(fonte.url)
    last_error = "falha desconhecida"
    for attempt in range(3):
        try:
            response = await client.get(
                fonte.url,
                headers={
                    "Accept": "text/html,application/xhtml+xml,application/pdf",
                    "User-Agent": _USER_AGENT,
                },
            )
        except (httpx.TimeoutException, httpx.NetworkError) as exc:
            last_error = type(exc).__name__
            if attempt < 2:
                await asyncio.sleep(0.2 * (2**attempt))
                continue
            if fallback_urllib:
                return await asyncio.to_thread(_baixar_urllib, fonte)
            raise JuridicoAPIError("Planalto", reason=last_error) from exc

        validar_fonte_oficial(str(response.url))
        if response.status_code == 429 or response.status_code >= 500:
            last_error = f"HTTP {response.status_code}"
            if attempt < 2:
                await asyncio.sleep(0.2 * (2**attempt))
                continue
        if response.status_code >= 400:
            raise JuridicoAPIError("Planalto", response.status_code)
        content_type = response.headers.get("content-type", "").casefold()
        if not any(kind in content_type for kind in ("html", "xhtml", "pdf")):
            raise JuridicoAPIError(
                "Planalto",
                response.status_code,
                f"Tipo de conteúdo inesperado: {content_type or 'ausente'}",
            )
        payload = response.content
        if len(payload) > _MAX_RESPOSTA:
            raise JuridicoAPIError(
                "Planalto",
                response.status_code,
                f"Documento excede {_MAX_RESPOSTA} bytes",
            )
        preview = decodificar_html(payload[:20000]).casefold() if "pdf" not in content_type else ""
        if preview and any(marker in preview for marker in _CHALLENGE_MARKERS):
            raise JuridicoAPIError(
                "Planalto",
                response.status_code,
                "A fonte devolveu desafio de segurança em HTML; sincronização recusada.",
            )
        return payload, content_type
    raise JuridicoAPIError("Planalto", reason=last_error)


async def sincronizar_fontes(
    store: CorpusStore,
    codigos: list[str] | None = None,
    concorrencia: int = 2,
    client: httpx.AsyncClient | None = None,
    fontes_customizadas: list[FonteLei] | None = None,
) -> dict[str, object]:
    """Sincroniza um conjunto finito, idempotente e isolado por fonte."""
    if not 1 <= concorrencia <= _MAX_CONCORRENCIA:
        raise JuridicoValidationError(
            "concorrencia",
            str(concorrencia),
            f"Use valor entre 1 e {_MAX_CONCORRENCIA} para proteger a fonte oficial.",
        )
    if fontes_customizadas is not None:
        if codigos is not None:
            raise JuridicoValidationError(
                "fontes", "conflito", "Não combine códigos com fontes customizadas."
            )
        selected = list({fonte.codigo: fonte for fonte in fontes_customizadas}.values())
    else:
        requested = codigos or [fonte.codigo for fonte in FONTES_PRINCIPAIS]
        if not requested:
            raise JuridicoValidationError("fontes", "[]", "Informe ao menos uma fonte.")
        unknown = sorted(set(requested) - set(FONTES_POR_CODIGO))
        if unknown:
            raise JuridicoValidationError(
                "fontes",
                ", ".join(unknown),
                "Use apenas códigos retornados pelo catálogo oficial configurado.",
            )
        selected = [FONTES_POR_CODIGO[codigo] for codigo in dict.fromkeys(requested)]
    if not selected:
        raise JuridicoValidationError("fontes", "[]", "Informe ao menos uma fonte.")
    semaphore = asyncio.Semaphore(concorrencia)
    owns_client = client is None
    http_client = client or httpx.AsyncClient(
        timeout=settings.juridico_http_timeout,
        follow_redirects=True,
    )

    async def sincronizar_uma(fonte: FonteLei) -> dict[str, object]:
        async with semaphore:
            started = perf_counter()
            checked_at = datetime.now(tz=timezone.utc).isoformat()
            try:
                payload, content_type = await _baixar(
                    http_client, fonte, fallback_urllib=owns_client
                )
                source_digest = hashlib.sha256(payload).hexdigest()
                is_pdf = "pdf" in content_type or payload.startswith(b"%PDF")
                artigos = (
                    extrair_itens_pdf(payload, fonte.identificador)
                    if is_pdf
                    else extrair_artigos(decodificar_html(payload))
                )
                indexer_version = INDEXADOR_PDF_VERSION if is_pdf else INDEXADOR_VERSION
                if len(artigos) < 3:
                    raise JuridicoAPIError(
                        "Planalto",
                        reason=(
                            "A página não contém artigos suficientes para substituir a versão local."
                        ),
                    )
                content_digest = store.hash_artigos(artigos)
                if (
                    store.conteudo_hash_atual(fonte.codigo) == content_digest
                    and store.indexador_atual(fonte.codigo) == indexer_version
                ):
                    store.marcar_consulta(fonte.codigo, checked_at, source_digest)
                    return {
                        "codigo": fonte.codigo,
                        "titulo": fonte.titulo,
                        "status": "sem_alteracao",
                        "artigos": len(artigos),
                        "fonte_sha256": source_digest,
                        "conteudo_sha256": content_digest,
                        "fonte_url": fonte.url,
                        "duracao_ms": round((perf_counter() - started) * 1000, 2),
                    }
                total = store.substituir_lei(
                    fonte,
                    artigos,
                    source_digest,
                    checked_at,
                    indexer_version,
                )
                return {
                    "codigo": fonte.codigo,
                    "titulo": fonte.titulo,
                    "status": "atualizado",
                    "artigos": total,
                    "fonte_sha256": source_digest,
                    "conteudo_sha256": content_digest,
                    "fonte_url": fonte.url,
                    "duracao_ms": round((perf_counter() - started) * 1000, 2),
                }
            except (JuridicoAPIError, JuridicoValidationError) as exc:
                return {
                    "codigo": fonte.codigo,
                    "titulo": fonte.titulo,
                    "status": "falha_segura",
                    "erro": exc.message,
                    "detalhe": exc.detail,
                    "fonte_url": fonte.url,
                    "duracao_ms": round((perf_counter() - started) * 1000, 2),
                }
            except Exception as exc:  # isolamento de falha por fonte
                return {
                    "codigo": fonte.codigo,
                    "titulo": fonte.titulo,
                    "status": "erro_interno",
                    "erro": type(exc).__name__,
                    "fonte_url": fonte.url,
                    "duracao_ms": round((perf_counter() - started) * 1000, 2),
                }

    start = perf_counter()
    try:
        results = await asyncio.gather(*(sincronizar_uma(fonte) for fonte in selected))
    finally:
        if owns_client:
            await http_client.aclose()
    successes = sum(item["status"] in {"atualizado", "sem_alteracao"} for item in results)
    return {
        "execucao_id": str(uuid4()),
        "modo": "leitura_oficial_e_persistencia_local",
        "total_fontes": len(selected),
        "sucessos": successes,
        "falhas": len(results) - successes,
        "duracao_ms": round((perf_counter() - start) * 1000, 2),
        "resultados": results,
        "garantia": (
            "RPA finito, allowlist HTTPS, limite de tamanho e substituição transacional. "
            "Uma falha nunca apaga a última versão local válida."
        ),
    }


__all__ = ["sincronizar_fontes", "validar_fonte_oficial"]
