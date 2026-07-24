"""Schemas normalizados para metadados retornados pelo LexML."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DocumentoLexML(BaseModel):
    """Documento juridico ou legislativo indexado no portal LexML."""

    urn: str
    titulo: str | None = None
    ementa: str | None = None
    data: str | None = None
    tipo_documento: str | None = None
    categoria_documento: str | None = None
    localidade: str | None = None
    autoridade: str | None = None
    assuntos: list[str] = Field(default_factory=list)
    identificador: str | None = None
    formato: str | None = None
    url_resolvedor: str


class ResultadoPesquisaLexML(BaseModel):
    """Pagina de resultados da pesquisa SRU no LexML."""

    consulta_cql: str
    total_resultados: int = 0
    pagina: int
    limite: int
    proxima_pagina: int | None = None
    documentos: list[DocumentoLexML] = Field(default_factory=list)


__all__ = ["DocumentoLexML", "ResultadoPesquisaLexML"]
