"""Cliente LexML Brasil via SRU 1.1 e CQL.

O endpoint retorna XML Dublin Core. Em alguns periodos, a infraestrutura do
Senado pode responder com uma pagina HTML de verificacao de seguranca. Essa
situacao e detectada explicitamente: HTML nunca e tratado como resultado vazio.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import quote

import httpx
from aiolimiter import AsyncLimiter
from cachetools import TTLCache
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_exponential

from mcp_juridico_brasil._core import (
    JuridicoAPIError,
    JuridicoValidationError,
    get_logger,
    settings,
)

from .schemas import DocumentoLexML, ResultadoPesquisaLexML

logger = get_logger(__name__)

_CAMPOS = {
    "todos": "cql.serverChoice",
    "titulo": "title",
    "ementa": "description",
    "assunto": "subject",
    "urn": "urn",
}
_URN_RE = re.compile(r"^urn:lex:br(?=[:;])[a-z0-9:;._~%+-]+$", re.IGNORECASE)
_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_MAX_RESPONSE_BYTES = 5 * 1024 * 1024


def _escape_cql(value: str, *, field: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise JuridicoValidationError(field, value, "Informe um valor nao vazio.")
    if len(value) > 500:
        raise JuridicoValidationError(field, value[:80], "Limite de 500 caracteres excedido.")
    if any(ord(char) < 32 for char in value):
        raise JuridicoValidationError(field, value[:80], "Caracter de controle nao permitido.")
    return value.replace("\\", "\\\\").replace('"', '\\"')


def validar_urn_lexml(urn: str) -> str:
    """Valida e normaliza uma URN LEX brasileira sem tentar resolve-la."""
    normalizada = urn.strip().lower()
    if len(normalizada) > 500 or not _URN_RE.fullmatch(normalizada):
        raise JuridicoValidationError(
            "urn",
            urn[:120],
            "URN LexML brasileira invalida. Formato esperado: urn:lex:br:...",
        )
    return normalizada


def construir_consulta_cql(
    termos: str,
    *,
    campo: str = "todos",
    tipo_documento: str | None = None,
    localidade: str | None = None,
    autoridade: str | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
) -> str:
    """Constroi CQL apenas com indices conhecidos e valores escapados."""
    if campo not in _CAMPOS:
        raise JuridicoValidationError(
            "campo",
            campo,
            f"Use um destes campos: {', '.join(sorted(_CAMPOS))}.",
        )
    if ano_inicio is not None and not 1500 <= ano_inicio <= 2200:
        raise JuridicoValidationError("ano_inicio", str(ano_inicio), "Use ano entre 1500 e 2200.")
    if ano_fim is not None and not 1500 <= ano_fim <= 2200:
        raise JuridicoValidationError("ano_fim", str(ano_fim), "Use ano entre 1500 e 2200.")
    if ano_inicio is not None and ano_fim is not None and ano_inicio > ano_fim:
        raise JuridicoValidationError(
            "ano_inicio",
            str(ano_inicio),
            "ano_inicio nao pode ser posterior a ano_fim.",
        )

    clauses = [f'{_CAMPOS[campo]} any "{_escape_cql(termos, field="termos")}"']
    for index, value, field in (
        ("tipoDocumento", tipo_documento, "tipo_documento"),
        ("localidade", localidade, "localidade"),
        ("autoridade", autoridade, "autoridade"),
    ):
        if value:
            clauses.append(f'{index} any "{_escape_cql(value, field=field)}"')
    if ano_inicio is not None:
        clauses.append(f'date >= "{ano_inicio:04d}-01-01"')
    if ano_fim is not None:
        clauses.append(f'date <= "{ano_fim:04d}-12-31"')
    return " and ".join(clauses)


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_STATUS
    return isinstance(exc, (httpx.ConnectError, httpx.TimeoutException))


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":", 1)[-1]


def _texts(element: ET.Element, name: str) -> list[str]:
    values: list[str] = []
    for child in element.iter():
        if _local_name(child.tag) == name and child.text and child.text.strip():
            values.append(child.text.strip())
    return values


def _first_text(element: ET.Element, name: str) -> str | None:
    values = _texts(element, name)
    return values[0] if values else None


def _parse_response(
    content: bytes,
    *,
    consulta_cql: str,
    pagina: int,
    limite: int,
    resolver_base_url: str,
) -> ResultadoPesquisaLexML:
    if len(content) > _MAX_RESPONSE_BYTES:
        raise JuridicoAPIError("LexML", reason="Resposta XML excedeu o limite seguro de 5 MiB.")
    prefix = content.lstrip()[:500].lower()
    if b"<html" in prefix or b"verifica" in prefix or b"security" in prefix:
        raise JuridicoAPIError(
            "LexML",
            reason=(
                "O portal devolveu uma verificacao de seguranca em HTML, nao XML SRU. "
                "Tente novamente mais tarde ou abra a fonte oficial no navegador."
            ),
        )
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise JuridicoAPIError("LexML", reason="Resposta SRU nao contem XML valido.") from exc

    diagnostics = [element for element in root.iter() if _local_name(element.tag) == "diagnostic"]
    if diagnostics:
        message = _first_text(diagnostics[0], "message") or "Consulta CQL rejeitada pelo servidor."
        details = _first_text(diagnostics[0], "details")
        reason = f"{message}: {details}" if details else message
        raise JuridicoAPIError("LexML", reason=reason)

    total_text = _first_text(root, "numberOfRecords") or "0"
    try:
        total = max(0, int(total_text))
    except ValueError as exc:
        raise JuridicoAPIError("LexML", reason="numberOfRecords invalido no XML SRU.") from exc

    documentos: list[DocumentoLexML] = []
    for record_data in (e for e in root.iter() if _local_name(e.tag) == "recordData"):
        urn = _first_text(record_data, "urn")
        if not urn:
            continue
        assuntos = list(dict.fromkeys(_texts(record_data, "subject")))
        documentos.append(
            DocumentoLexML(
                urn=urn,
                titulo=_first_text(record_data, "title"),
                ementa=_first_text(record_data, "description"),
                data=_first_text(record_data, "date"),
                tipo_documento=_first_text(record_data, "tipoDocumento"),
                categoria_documento=_first_text(record_data, "facet-tipoDocumento"),
                localidade=_first_text(record_data, "localidade"),
                autoridade=_first_text(record_data, "autoridade"),
                assuntos=assuntos,
                identificador=_first_text(record_data, "identifier"),
                formato=_first_text(record_data, "type"),
                url_resolvedor=resolver_base_url.rstrip("/")
                + "/"
                + quote(urn, safe=":;._~-%"),
            )
        )

    start_record = (pagina - 1) * limite + 1
    proxima = pagina + 1 if start_record + len(documentos) <= total and documentos else None
    return ResultadoPesquisaLexML(
        consulta_cql=consulta_cql,
        total_resultados=total,
        pagina=pagina,
        limite=limite,
        proxima_pagina=proxima,
        documentos=documentos,
    )


class LexMLClient:
    """Cliente async resiliente do endpoint SRU oficial do LexML."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        resolver_base_url: str | None = None,
        timeout: float | None = None,
        max_retries: int | None = None,
        cache_ttl: int | None = None,
        rate_limit_per_second: int | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = base_url or settings.lexml_base_url
        self._resolver_base_url = resolver_base_url or settings.lexml_resolver_base_url
        self._timeout = timeout or settings.juridico_http_timeout
        self._max_retries = max_retries or settings.juridico_max_retries
        self._cache: TTLCache[str, ResultadoPesquisaLexML] = TTLCache(
            maxsize=256,
            ttl=cache_ttl or settings.lexml_cache_ttl,
        )
        self._limiter = AsyncLimiter(rate_limit_per_second or settings.lexml_rate_limit, 1.0)
        self._transport = transport

    async def pesquisar(
        self,
        termos: str,
        *,
        campo: str = "todos",
        tipo_documento: str | None = None,
        localidade: str | None = None,
        autoridade: str | None = None,
        ano_inicio: int | None = None,
        ano_fim: int | None = None,
        pagina: int = 1,
        limite: int = 10,
    ) -> ResultadoPesquisaLexML:
        if not 1 <= pagina <= 10000:
            raise JuridicoValidationError("pagina", str(pagina), "Use pagina entre 1 e 10000.")
        if not 1 <= limite <= 50:
            raise JuridicoValidationError("limite", str(limite), "Use limite entre 1 e 50.")

        consulta = construir_consulta_cql(
            termos,
            campo=campo,
            tipo_documento=tipo_documento,
            localidade=localidade,
            autoridade=autoridade,
            ano_inicio=ano_inicio,
            ano_fim=ano_fim,
        )
        cache_key = f"{consulta}|{pagina}|{limite}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached.model_copy(deep=True)

        params: dict[str, Any] = {
            "operation": "searchRetrieve",
            "version": "1.1",
            "recordSchema": "dc",
            "query": consulta,
            "startRecord": (pagina - 1) * limite + 1,
            "maximumRecords": limite,
        }
        headers = {
            "Accept": "application/xml, text/xml;q=0.9",
            "User-Agent": "mcp-juridico-brasil/0.2 (+https://github.com/DeHor-Labs/mcp-juridico-brasil)",
        }
        try:
            async with self._limiter:
                async for attempt in AsyncRetrying(
                    stop=stop_after_attempt(self._max_retries),
                    wait=wait_exponential(multiplier=0.5, min=0.5, max=8),
                    retry=retry_if_exception(_is_retryable),
                    reraise=True,
                ):
                    with attempt:
                        async with httpx.AsyncClient(
                            timeout=self._timeout,
                            follow_redirects=True,
                            headers=headers,
                            transport=self._transport,
                        ) as client:
                            response = await client.get(self._base_url, params=params)
                        response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise JuridicoAPIError(
                "LexML",
                status_code=exc.response.status_code,
                reason="Falha HTTP no endpoint SRU.",
            ) from exc
        except (httpx.RequestError, httpx.TimeoutException) as exc:
            raise JuridicoAPIError("LexML", reason=f"Falha de rede: {type(exc).__name__}.") from exc

        result = _parse_response(
            response.content,
            consulta_cql=consulta,
            pagina=pagina,
            limite=limite,
            resolver_base_url=self._resolver_base_url,
        )
        self._cache[cache_key] = result.model_copy(deep=True)
        logger.info(
            "lexml_pesquisa_ok",
            total=result.total_resultados,
            retornados=len(result.documentos),
            pagina=pagina,
        )
        return result


__all__ = ["LexMLClient", "construir_consulta_cql", "validar_urn_lexml"]
