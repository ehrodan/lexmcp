"""Testes da camada cognitiva explicável do RAG jurídico."""

from __future__ import annotations

import pytest

from mcp_juridico_brasil.corpus.neurodiversidade import (
    CandidatoDiverso,
    NeuronioArtificial,
    SinaisCognitivos,
    avaliar_perspectivas,
    explicar_modelo,
    qualidade_autoridade,
    selecionar_neurodiverso,
)


def test_neuronio_linear_e_deterministico() -> None:
    sinais = SinaisCognitivos(0.8, 0.4, 0.3, 1.0)
    neuronio = NeuronioArtificial("teste", "teste unitário", (0.5, 0.2, 0.2, 0.1))

    assert neuronio.ativar(sinais) == neuronio.ativar(sinais)
    assert neuronio.ativar(sinais) == pytest.approx(0.64)


def test_perspectivas_divergem_e_modelo_nao_finge_treinamento() -> None:
    painel = avaliar_perspectivas(SinaisCognitivos(0.95, 0.05, 0.1, 1.0))
    modelo = explicar_modelo()

    assert len(set(painel["perspectivas"].values())) > 1
    assert 0 <= painel["consenso"] <= 1
    assert 0 <= painel["confianca_calibrada"] <= painel["consenso"]
    assert modelo["e_modelo_neural_treinado"] is False


def test_autoridade_reconhece_planalto_e_mte_oficiais() -> None:
    planalto = qualidade_autoridade(
        "https://www.planalto.gov.br/lei", "a" * 64, "b" * 64, "2026-07-20"
    )
    mte = qualidade_autoridade(
        "https://www.gov.br/trabalho-e-emprego/nr.pdf",
        "a" * 64,
        "b" * 64,
        "2026-07-20",
    )
    agregado = qualidade_autoridade(
        "https://example.com/lei", "a" * 64, "b" * 64, "2026-07-20"
    )

    assert planalto == 1.0
    assert mte == 1.0
    assert agregado < mte


def test_selecao_expoe_penalidade_e_promove_diversidade() -> None:
    candidatos = [
        CandidatoDiverso("a1", "lei_a", frozenset({"dados", "pessoais"}), 0.90),
        CandidatoDiverso("a2", "lei_a", frozenset({"dados", "pessoais"}), 0.89),
        CandidatoDiverso("b1", "lei_b", frozenset({"trabalho", "seguranca"}), 0.86),
    ]

    escolhas = selecionar_neurodiverso(candidatos, 3, fator_diversidade=0.20)

    assert [item.chave for item in escolhas[:2]] == ["a1", "b1"]
    assert escolhas[2].penalidade_redundancia > 0
    assert escolhas[2].score_final < candidatos[1].score_consenso
