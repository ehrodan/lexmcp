"""Ciclo RPA de monitoramento em lote.

O MCP executa um ciclo finito para continuar responsivo no transporte stdio.
Agendamento recorrente pertence ao orquestrador externo (Task Scheduler, cron,
Temporal etc.). A rotina nao chama nenhuma operacao DJe de confirmacao/leitura.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from time import perf_counter
from typing import Any
from uuid import uuid4

from mcp_juridico_brasil._core import (
    JuridicoError,
    JuridicoValidationError,
    get_logger,
)
from mcp_juridico_brasil.monitoramento.tools import monitorar_processo
from mcp_juridico_brasil.shared.validators import normalizar_numero_cnj, validar_numero_cnj

logger = get_logger(__name__)

_MAX_ALVOS = 50
_MAX_CONCORRENCIA = 8


def _normalizar_alvo(alvo: dict[str, Any], indice: int) -> dict[str, str]:
    numero = str(alvo.get("numero_processo", "")).strip()
    tribunal = str(alvo.get("tribunal", "")).strip().upper()
    desde_iso = str(alvo.get("desde_iso", "")).strip()
    if not validar_numero_cnj(numero):
        raise JuridicoValidationError(
            f"alvos[{indice}].numero_processo",
            numero,
            "Use numero CNJ formatado ou os 20 digitos.",
        )
    if not tribunal or len(tribunal) > 12 or not tribunal.isalnum():
        raise JuridicoValidationError(
            f"alvos[{indice}].tribunal",
            tribunal,
            "Informe uma sigla de tribunal alfanumerica valida.",
        )
    try:
        data = datetime.fromisoformat(desde_iso.replace("Z", "+00:00"))
    except ValueError as exc:
        raise JuridicoValidationError(
            f"alvos[{indice}].desde_iso",
            desde_iso,
            "Use data/hora ISO 8601.",
        ) from exc
    if data.tzinfo is None:
        data = data.replace(tzinfo=timezone.utc)
    return {
        "numero_processo": normalizar_numero_cnj(numero),
        "tribunal": tribunal,
        "desde_iso": data.astimezone(timezone.utc).isoformat(),
    }


async def executar_monitoramento_em_lote(
    alvos: list[dict[str, Any]],
    concorrencia: int = 4,
) -> dict[str, object]:
    """Executa um ciclo RPA finito e tolerante a falhas para ate 50 processos.

    Cada alvo deve conter numero_processo, tribunal e desde_iso. Alvos duplicados
    sao consultados uma unica vez. Falha em um processo nao cancela os demais.
    A rotina e somente leitura: nunca confirma comunicacao/intimacao no DJe.
    """
    if not alvos:
        raise JuridicoValidationError("alvos", "[]", "Informe ao menos um processo.")
    if len(alvos) > _MAX_ALVOS:
        raise JuridicoValidationError(
            "alvos",
            str(len(alvos)),
            f"Limite de {_MAX_ALVOS} processos por ciclo.",
        )
    if not 1 <= concorrencia <= _MAX_CONCORRENCIA:
        raise JuridicoValidationError(
            "concorrencia",
            str(concorrencia),
            f"Use valor entre 1 e {_MAX_CONCORRENCIA} para proteger as fontes oficiais.",
        )

    normalizados: list[dict[str, str]] = []
    erros_validacao: list[dict[str, object]] = []
    vistos: set[tuple[str, str, str]] = set()
    duplicados = 0
    for indice, alvo in enumerate(alvos):
        try:
            item = _normalizar_alvo(alvo, indice)
        except JuridicoValidationError as exc:
            erros_validacao.append(
                {
                    "indice": indice,
                    "status": "erro_validacao",
                    "erro": exc.message,
                    "detalhe": exc.detail,
                }
            )
            continue
        chave = (item["numero_processo"], item["tribunal"], item["desde_iso"])
        if chave in vistos:
            duplicados += 1
            continue
        vistos.add(chave)
        normalizados.append(item)

    semaforo = asyncio.Semaphore(concorrencia)

    async def executar(item: dict[str, str]) -> dict[str, object]:
        async with semaforo:
            try:
                resultado = await monitorar_processo(**item)
                return {"status": "sucesso", **resultado}
            except JuridicoError as exc:
                logger.warning(
                    "automacao_item_falhou",
                    numero=item["numero_processo"],
                    tribunal=item["tribunal"],
                    tipo=type(exc).__name__,
                )
                return {
                    "status": "erro_fonte",
                    "numero_processo": item["numero_processo"],
                    "tribunal": item["tribunal"],
                    "erro": exc.message,
                    "detalhe": exc.detail,
                }
            except Exception as exc:  # defesa no limite do lote; demais alvos continuam
                logger.exception(
                    "automacao_item_falha_inesperada",
                    numero=item["numero_processo"],
                    tribunal=item["tribunal"],
                )
                return {
                    "status": "erro_interno",
                    "numero_processo": item["numero_processo"],
                    "tribunal": item["tribunal"],
                    "erro": type(exc).__name__,
                }

    iniciado_em = datetime.now(tz=timezone.utc).isoformat()
    inicio = perf_counter()
    resultados = list(erros_validacao)
    if normalizados:
        resultados.extend(await asyncio.gather(*(executar(item) for item in normalizados)))
    duracao_ms = round((perf_counter() - inicio) * 1000, 2)
    sucessos = sum(item.get("status") == "sucesso" for item in resultados)
    atualizados = sum(
        item.get("status") == "sucesso" and item.get("houve_atualizacao") is True
        for item in resultados
    )
    falhas = len(resultados) - sucessos
    execucao_id = str(uuid4())
    logger.info(
        "automacao_ciclo_concluido",
        execucao_id=execucao_id,
        sucessos=sucessos,
        falhas=falhas,
        atualizados=atualizados,
        duracao_ms=duracao_ms,
    )
    return {
        "execucao_id": execucao_id,
        "modo": "somente_leitura",
        "iniciado_em": iniciado_em,
        "duracao_ms": duracao_ms,
        "total_recebido": len(alvos),
        "total_executado": len(normalizados),
        "duplicados_ignorados": duplicados,
        "sucessos": sucessos,
        "falhas": falhas,
        "processos_atualizados": atualizados,
        "resultados": resultados,
        "garantia_seguranca": (
            "Este ciclo nunca chama confirmar_leitura_intimacao nem outra operacao "
            "com efeito juridico. Agende novas execucoes no orquestrador externo."
        ),
    }


__all__ = ["executar_monitoramento_em_lote"]
