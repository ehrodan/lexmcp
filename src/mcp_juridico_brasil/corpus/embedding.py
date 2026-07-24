"""Embedding local, determinístico e sem dependência de API externa."""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from array import array
from collections import Counter
from collections.abc import Iterable, Sequence
from itertools import pairwise

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)
_STOPWORDS = frozenset(
    {
        "a",
        "ao",
        "aos",
        "as",
        "com",
        "como",
        "da",
        "das",
        "de",
        "do",
        "dos",
        "e",
        "em",
        "entre",
        "essa",
        "esse",
        "esta",
        "este",
        "na",
        "nas",
        "no",
        "nos",
        "o",
        "os",
        "ou",
        "para",
        "pela",
        "pelo",
        "por",
        "que",
        "se",
        "sem",
        "ser",
        "sob",
        "um",
        "uma",
    }
)
_EXPANSOES = {
    "privacidade": ("dados", "pessoais", "lgpd"),
    "dados": ("privacidade", "tratamento", "titular"),
    "contrato": ("obrigacao", "partes", "negocio", "juridico"),
    "trabalhista": ("trabalho", "empregado", "empregador", "clt"),
    "consumidor": ("fornecedor", "produto", "servico", "cdc"),
    "processo": ("procedimento", "judicial", "cpc"),
    "prazo": ("dias", "uteis", "intimacao", "termo"),
    "tributo": ("tributario", "imposto", "ctn"),
    "crime": ("penal", "pena", "delito"),
    "licitacao": ("contratacao", "administracao", "publica"),
}


def normalizar_texto(texto: str) -> str:
    """Normaliza Unicode e acentos para tokenização estável."""
    decomposed = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def tokenizar(texto: str, *, expandir: bool = False) -> list[str]:
    """Tokeniza texto jurídico e, na consulta, inclui sinônimos controlados."""
    tokens = [
        token
        for token in _TOKEN_RE.findall(normalizar_texto(texto))
        if len(token) > 1 and token not in _STOPWORDS
    ]
    if expandir:
        extras: list[str] = []
        for token in tokens:
            extras.extend(_EXPANSOES.get(token, ()))
        tokens.extend(extras)
    return tokens


class LocalHashEmbedding:
    """Feature hashing local com unigramas e bigramas, normalizado em L2.

    Não é um modelo neural e não deve ser descrito como tal. A vantagem é ser
    auditável, gratuito, reprodutível e não enviar texto jurídico para terceiros.
    """

    model_name = "juridico-hash-embedding-v1"

    def __init__(self, dimensions: int = 384) -> None:
        if dimensions < 64 or dimensions > 4096:
            raise ValueError("dimensions deve estar entre 64 e 4096")
        self.dimensions = dimensions

    def embed(self, texto: str, *, consulta: bool = False) -> list[float]:
        tokens = tokenizar(texto, expandir=consulta)
        features = list(tokens)
        features.extend(f"{left}_{right}" for left, right in pairwise(tokens))
        counts = Counter(features)
        vector = [0.0] * self.dimensions
        for feature, count in counts.items():
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign * (1.0 + math.log(count))
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector

    def serialize(self, vector: Sequence[float]) -> bytes:
        if len(vector) != self.dimensions:
            raise ValueError("dimensão de embedding incompatível")
        return array("f", vector).tobytes()

    def deserialize(self, payload: bytes) -> list[float]:
        values = array("f")
        values.frombytes(payload)
        if len(values) != self.dimensions:
            raise ValueError("embedding persistido possui dimensão incompatível")
        return list(values)

    @staticmethod
    def cosine(left: Sequence[float], right: Sequence[float]) -> float:
        if len(left) != len(right):
            raise ValueError("vetores com dimensões diferentes")
        return sum(a * b for a, b in zip(left, right, strict=True))


def sobreposicao_lexica(consulta: Iterable[str], texto: Iterable[str]) -> float:
    """Pontuação lexical por cobertura dos termos únicos da consulta."""
    query = set(consulta)
    if not query:
        return 0.0
    document = set(texto)
    return len(query & document) / len(query)


__all__ = ["LocalHashEmbedding", "normalizar_texto", "sobreposicao_lexica", "tokenizar"]
