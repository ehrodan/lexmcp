"""Neurônios lineares explicáveis e seleção cognitivamente diversa.

Esta camada não é uma rede neural treinada. Cada neurônio é uma unidade linear
com pesos fixos e versionados, seguida de ativação limitada em [0, 1]. A
diversidade vem de perspectivas diferentes sobre os mesmos sinais e de uma
seleção que reduz redundância sem esconder a pontuação original.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict
from urllib.parse import urlparse

MODELO_NEURODIVERSO = "juridico-neurodiversidade-v1"


class PainelNeurodiverso(TypedDict):
    modelo: str
    sinais: dict[str, float]
    perspectivas: dict[str, float]
    consenso: float
    divergencia: float
    confianca_calibrada: float
    alerta: str


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass(frozen=True, slots=True)
class SinaisCognitivos:
    """Sinais normalizados usados por todos os neurônios."""

    semantico: float
    lexical: float
    especificidade: float
    autoridade: float

    def __post_init__(self) -> None:
        for name, value in (
            ("semantico", self.semantico),
            ("lexical", self.lexical),
            ("especificidade", self.especificidade),
            ("autoridade", self.autoridade),
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{name} deve estar entre 0 e 1")

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (self.semantico, self.lexical, self.especificidade, self.autoridade)

    def as_dict(self) -> dict[str, float]:
        return {
            "semantico": round(self.semantico, 6),
            "lexical": round(self.lexical, 6),
            "especificidade": round(self.especificidade, 6),
            "autoridade": round(self.autoridade, 6),
        }


@dataclass(frozen=True, slots=True)
class NeuronioArtificial:
    """Unidade linear explicável com ativação limitada, sem treinamento oculto."""

    nome: str
    objetivo: str
    pesos: tuple[float, float, float, float]
    vies: float = 0.0

    def __post_init__(self) -> None:
        if len(self.pesos) != 4:
            raise ValueError("o neurônio exige quatro pesos")
        if any(weight < 0.0 for weight in self.pesos):
            raise ValueError("pesos negativos não são permitidos nesta versão")
        if sum(self.pesos) <= 0.0:
            raise ValueError("ao menos um peso deve ser positivo")

    def ativar(self, sinais: SinaisCognitivos) -> float:
        value = self.vies + sum(
            weight * signal
            for weight, signal in zip(self.pesos, sinais.as_tuple(), strict=True)
        )
        return round(_clamp(value), 6)

    def explicar(self) -> dict[str, object]:
        return {
            "nome": self.nome,
            "objetivo": self.objetivo,
            "pesos": {
                "semantico": self.pesos[0],
                "lexical": self.pesos[1],
                "especificidade": self.pesos[2],
                "autoridade": self.pesos[3],
            },
            "vies": self.vies,
            "ativacao": "linear limitada em [0, 1]",
        }


NEURONIOS: tuple[NeuronioArtificial, ...] = (
    NeuronioArtificial(
        "contextual",
        "Prioriza proximidade semântica sem abandonar termos e fonte.",
        (0.58, 0.22, 0.12, 0.08),
    ),
    NeuronioArtificial(
        "literal",
        "Prioriza correspondência textual e referência jurídica explícita.",
        (0.18, 0.60, 0.17, 0.05),
    ),
    NeuronioArtificial(
        "probatorio",
        "Prioriza rastreabilidade e qualidade da autoridade oficial.",
        (0.24, 0.18, 0.10, 0.48),
    ),
    NeuronioArtificial(
        "sistemico",
        "Equilibra contexto, vocabulário, diploma e cadeia de evidência.",
        (0.38, 0.22, 0.25, 0.15),
    ),
)

_PESOS_CONSENSO = {
    "contextual": 0.36,
    "literal": 0.26,
    "probatorio": 0.22,
    "sistemico": 0.16,
}


def avaliar_perspectivas(sinais: SinaisCognitivos) -> PainelNeurodiverso:
    """Executa todas as perspectivas e expõe consenso e discordância."""
    activations = {neuron.nome: neuron.ativar(sinais) for neuron in NEURONIOS}
    consensus = sum(
        activations[name] * weight for name, weight in _PESOS_CONSENSO.items()
    )
    disagreement = max(activations.values()) - min(activations.values())
    confidence = consensus * (1.0 - (0.35 * disagreement))
    return {
        "modelo": MODELO_NEURODIVERSO,
        "sinais": sinais.as_dict(),
        "perspectivas": activations,
        "consenso": round(_clamp(consensus), 6),
        "divergencia": round(disagreement, 6),
        "confianca_calibrada": round(_clamp(confidence), 6),
        "alerta": (
            "perspectivas_divergentes" if disagreement >= 0.25 else "consenso_estavel"
        ),
    }


def qualidade_autoridade(
    fonte_url: str,
    fonte_sha256: str,
    conteudo_sha256: str,
    consultado_em: str,
) -> float:
    """Pontua cadeia de evidência, sem concluir vigência ou aplicabilidade."""
    parsed = urlparse(fonte_url)
    host = (parsed.hostname or "").casefold().rstrip(".")
    https = parsed.scheme.casefold() == "https"
    official = (
        host in {"planalto.gov.br", "www.planalto.gov.br", "gov.br", "www.gov.br"}
        or host.endswith(".gov.br")
        or host.endswith(".jus.br")
    )
    score = 0.0
    score += 0.20 if https else 0.0
    score += 0.35 if official else 0.0
    score += 0.15 if len(fonte_sha256) == 64 else 0.0
    score += 0.15 if len(conteudo_sha256) == 64 else 0.0
    score += 0.15 if consultado_em.strip() else 0.0
    return round(_clamp(score), 6)


@dataclass(frozen=True, slots=True)
class CandidatoDiverso:
    chave: str
    lei_codigo: str
    tokens: frozenset[str]
    score_consenso: float


@dataclass(frozen=True, slots=True)
class EscolhaDiversa:
    chave: str
    score_final: float
    penalidade_redundancia: float


def _jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def selecionar_neurodiverso(
    candidatos: list[CandidatoDiverso],
    limite: int,
    fator_diversidade: float = 0.12,
    *,
    lei_filtrada: bool = False,
) -> list[EscolhaDiversa]:
    """Seleciona por relevância e novidade, expondo toda penalidade aplicada."""
    if not 0.0 <= fator_diversidade <= 0.40:
        raise ValueError("fator_diversidade deve estar entre 0 e 0.40")
    remaining = list(candidatos)
    selected: list[CandidatoDiverso] = []
    choices: list[EscolhaDiversa] = []
    while remaining and len(choices) < limite:
        ranked: list[tuple[float, float, str, CandidatoDiverso]] = []
        for candidate in remaining:
            redundancy = 0.0
            for previous in selected:
                same_law = 0.0
                if not lei_filtrada and candidate.lei_codigo == previous.lei_codigo:
                    same_law = 0.65
                content_overlap = 0.35 * _jaccard(candidate.tokens, previous.tokens)
                redundancy = max(redundancy, min(1.0, same_law + content_overlap))
            penalty = fator_diversidade * redundancy
            adjusted = max(0.0, candidate.score_consenso - penalty)
            ranked.append((adjusted, penalty, candidate.chave, candidate))
        ranked.sort(key=lambda item: (-item[0], item[2]))
        adjusted, penalty, _, winner = ranked[0]
        selected.append(winner)
        remaining.remove(winner)
        choices.append(
            EscolhaDiversa(
                chave=winner.chave,
                score_final=round(adjusted, 6),
                penalidade_redundancia=round(penalty, 6),
            )
        )
    return choices


def explicar_modelo() -> dict[str, object]:
    return {
        "modelo": MODELO_NEURODIVERSO,
        "tipo": "ensemble determinístico de neurônios lineares explicáveis",
        "e_modelo_neural_treinado": False,
        "neuronios": [neuron.explicar() for neuron in NEURONIOS],
        "pesos_consenso": dict(_PESOS_CONSENSO),
        "diversidade": (
            "A seleção reduz repetição de diploma e sobreposição textual; toda penalidade é exibida."
        ),
        "limite": (
            "A camada melhora recuperação e contraste de perspectivas; não raciocina como pessoa, "
            "não diagnostica neurodivergência e não substitui revisão jurídica."
        ),
    }


__all__ = [
    "MODELO_NEURODIVERSO",
    "NEURONIOS",
    "CandidatoDiverso",
    "EscolhaDiversa",
    "NeuronioArtificial",
    "PainelNeurodiverso",
    "SinaisCognitivos",
    "avaliar_perspectivas",
    "explicar_modelo",
    "qualidade_autoridade",
    "selecionar_neurodiverso",
]
