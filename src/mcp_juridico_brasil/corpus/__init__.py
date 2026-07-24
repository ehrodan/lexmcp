"""Corpus jurídico local com sincronização oficial e recuperação híbrida."""

from .catalogo import FONTES_PRINCIPAIS, FonteLei
from .embedding import LocalHashEmbedding
from .store import CorpusStore

__all__ = ["FONTES_PRINCIPAIS", "CorpusStore", "FonteLei", "LocalHashEmbedding"]
