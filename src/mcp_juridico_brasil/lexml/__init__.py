"""Integracao oficial LexML Brasil via protocolo SRU/CQL."""

from .client import LexMLClient, construir_consulta_cql, validar_urn_lexml
from .schemas import DocumentoLexML, ResultadoPesquisaLexML

__all__ = [
    "DocumentoLexML",
    "LexMLClient",
    "ResultadoPesquisaLexML",
    "construir_consulta_cql",
    "validar_urn_lexml",
]
