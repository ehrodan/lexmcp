"""Testes do ciclo RPA finito de monitoramento."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from mcp_juridico_brasil._core import JuridicoAPIError, JuridicoValidationError

NUMERO_1 = "00012345620238260100"
NUMERO_2 = "00012345720238260100"


@pytest.mark.asyncio
async def test_lote_deduplica_e_isola_falha_de_fonte() -> None:
    async def monitorar(numero_processo: str, tribunal: str, desde_iso: str) -> dict[str, object]:
        if numero_processo == NUMERO_2:
            raise JuridicoAPIError("DataJud", status_code=503, reason="indisponivel")
        return {
            "numero_processo": numero_processo,
            "tribunal": tribunal,
            "desde": desde_iso,
            "houve_atualizacao": True,
        }

    alvos = [
        {"numero_processo": NUMERO_1, "tribunal": "tjsp", "desde_iso": "2026-07-01"},
        {"numero_processo": NUMERO_1, "tribunal": "TJSP", "desde_iso": "2026-07-01Z"},
        {"numero_processo": NUMERO_2, "tribunal": "TJRJ", "desde_iso": "2026-07-01"},
    ]
    with patch(
        "mcp_juridico_brasil.automacao.tools.monitorar_processo",
        new=AsyncMock(side_effect=monitorar),
    ) as mock:
        from mcp_juridico_brasil.automacao.tools import executar_monitoramento_em_lote

        resultado = await executar_monitoramento_em_lote(alvos, concorrencia=2)

    assert mock.await_count == 2
    assert resultado["total_recebido"] == 3
    assert resultado["total_executado"] == 2
    assert resultado["duplicados_ignorados"] == 1
    assert resultado["sucessos"] == 1
    assert resultado["falhas"] == 1
    assert resultado["processos_atualizados"] == 1
    assert resultado["modo"] == "somente_leitura"


@pytest.mark.asyncio
async def test_lote_mantem_erro_de_validacao_por_item() -> None:
    from mcp_juridico_brasil.automacao.tools import executar_monitoramento_em_lote

    resultado = await executar_monitoramento_em_lote(
        [{"numero_processo": "invalido", "tribunal": "TJSP", "desde_iso": "2026-07-01"}]
    )
    assert resultado["total_executado"] == 0
    assert resultado["falhas"] == 1
    assert resultado["resultados"][0]["status"] == "erro_validacao"  # type: ignore[index]


@pytest.mark.asyncio
async def test_lote_rejeita_concorrencia_perigosa() -> None:
    from mcp_juridico_brasil.automacao.tools import executar_monitoramento_em_lote

    with pytest.raises(JuridicoValidationError):
        await executar_monitoramento_em_lote(
            [{"numero_processo": NUMERO_1, "tribunal": "TJSP", "desde_iso": "2026-07-01"}],
            concorrencia=99,
        )
