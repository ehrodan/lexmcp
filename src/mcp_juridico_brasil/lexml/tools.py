"""Tools MCP para pesquisa e resolucao de identificadores LexML."""

from __future__ import annotations

from urllib.parse import quote

from mcp_juridico_brasil._core import settings

from .client import LexMLClient, validar_urn_lexml

_client = LexMLClient()

_AVISO_VIGENCIA = (
    "LexML e uma fonte de descoberta, identificacao e ligacao. O resultado nao prova, sozinho, "
    "a vigencia atual nem substitui a leitura do texto oficial consolidado. Confirme alteracoes, "
    "revogacoes e data de corte na autoridade publicadora competente antes de fundamentar ato juridico."
)


async def pesquisar_lexml(
    termos: str,
    campo: str = "todos",
    tipo_documento: str | None = None,
    localidade: str | None = None,
    autoridade: str | None = None,
    ano_inicio: int | None = None,
    ano_fim: int | None = None,
    pagina: int = 1,
    limite: int = 10,
) -> dict[str, object]:
    """Pesquisa metadados juridicos no acervo oficial LexML via SRU/CQL.

    Campos aceitos: todos, titulo, ementa, assunto e urn. Filtros opcionais
    restringem tipo de documento, localidade, autoridade e intervalo de anos.
    Retorna URN persistente, ementa, assuntos e link do resolvedor oficial.
    """
    resultado = await _client.pesquisar(
        termos,
        campo=campo,
        tipo_documento=tipo_documento,
        localidade=localidade,
        autoridade=autoridade,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
        pagina=pagina,
        limite=limite,
    )
    return {
        **resultado.model_dump(mode="json"),
        "fonte": "Portal LexML Brasil - SRU 1.1 / Dublin Core",
        "aviso_vigencia": _AVISO_VIGENCIA,
    }


async def resolver_urn_lexml(urn: str) -> dict[str, object]:
    """Valida uma URN LEX brasileira e devolve seu resolvedor oficial.

    Esta operacao e deterministica e nao consulta a rede. Abrir o URL retornado
    continua sujeito a disponibilidade e verificacao de seguranca do portal.
    """
    normalizada = validar_urn_lexml(urn)
    url = settings.lexml_resolver_base_url.rstrip("/") + "/" + quote(
        normalizada,
        safe=":;._~-%",
    )
    return {
        "urn": normalizada,
        "url_resolvedor": url,
        "valida": True,
        "fonte": "Resolvedor oficial LexML Brasil",
        "aviso_vigencia": _AVISO_VIGENCIA,
    }


__all__ = ["pesquisar_lexml", "resolver_urn_lexml"]
