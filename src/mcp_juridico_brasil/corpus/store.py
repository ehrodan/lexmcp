"""Persistência SQLite e busca híbrida no corpus jurídico."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from .catalogo import FonteLei
from .embedding import LocalHashEmbedding, sobreposicao_lexica, tokenizar
from .neurodiversidade import (
    CandidatoDiverso,
    SinaisCognitivos,
    avaliar_perspectivas,
    qualidade_autoridade,
    selecionar_neurodiverso,
)
from .parser import INDEXADOR_VERSION, ArtigoExtraido

_ID_RE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True, slots=True)
class ResultadoBusca:
    artigo_id: str
    lei_codigo: str
    lei_titulo: str
    identificador: str
    rotulo: str
    texto: str
    fonte_url: str
    fonte_sha256: str
    conteudo_sha256: str
    consultado_em: str
    tipo_fonte: str
    jurisdicao: str
    vigencia_inicio: str | None
    vigencia_fim: str | None
    status_vigencia: str
    confianca_temporal: str
    score_hibrido: float
    score_vetorial: float
    score_lexical: float
    score_especificidade: float
    score_autoridade: float
    score_contextual: float
    score_literal: float
    score_probatorio: float
    score_sistemico: float
    score_consenso: float
    divergencia_cognitiva: float
    confianca_calibrada: float
    penalidade_redundancia: float


class CorpusStore:
    """Banco local auditável de leis e embeddings por artigo."""

    def __init__(self, path: str | Path, embedding: LocalHashEmbedding | None = None) -> None:
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.embedding = embedding or LocalHashEmbedding()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=30.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def _init_schema(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS leis (
                    codigo TEXT PRIMARY KEY,
                    titulo TEXT NOT NULL,
                    identificador TEXT NOT NULL,
                    fonte_url TEXT NOT NULL,
                    fonte_sha256 TEXT NOT NULL,
                    conteudo_sha256 TEXT NOT NULL DEFAULT '',
                    consultado_em TEXT NOT NULL,
                    total_artigos INTEGER NOT NULL,
                    embedding_model TEXT NOT NULL,
                    indexador_version TEXT NOT NULL DEFAULT '',
                    tipo_fonte TEXT NOT NULL DEFAULT 'legislacao',
                    jurisdicao TEXT NOT NULL DEFAULT 'BR',
                    vigencia_inicio TEXT,
                    vigencia_fim TEXT,
                    status_vigencia TEXT NOT NULL DEFAULT 'vigente',
                    pagina_catalogo_url TEXT
                );

                CREATE TABLE IF NOT EXISTS artigos (
                    artigo_id TEXT PRIMARY KEY,
                    lei_codigo TEXT NOT NULL REFERENCES leis(codigo) ON DELETE CASCADE,
                    rotulo TEXT NOT NULL,
                    ordem INTEGER NOT NULL,
                    texto TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    atualizado_em TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_artigos_lei_ordem
                ON artigos(lei_codigo, ordem);
                """
            )
            columns = {
                str(row[1]) for row in connection.execute("PRAGMA table_info(leis)").fetchall()
            }
            if "indexador_version" not in columns:
                connection.execute(
                    "ALTER TABLE leis ADD COLUMN indexador_version TEXT NOT NULL DEFAULT ''"
                )
            if "conteudo_sha256" not in columns:
                connection.execute(
                    "ALTER TABLE leis ADD COLUMN conteudo_sha256 TEXT NOT NULL DEFAULT ''"
                )
            migrations = {
                "tipo_fonte": "TEXT NOT NULL DEFAULT 'legislacao'",
                "jurisdicao": "TEXT NOT NULL DEFAULT 'BR'",
                "vigencia_inicio": "TEXT",
                "vigencia_fim": "TEXT",
                "status_vigencia": "TEXT NOT NULL DEFAULT 'vigente'",
                "pagina_catalogo_url": "TEXT",
            }
            for name, definition in migrations.items():
                if name not in columns:
                    connection.execute(f"ALTER TABLE leis ADD COLUMN {name} {definition}")

    @staticmethod
    def _slug(rotulo: str) -> str:
        from .embedding import normalizar_texto

        slug = _ID_RE.sub("-", normalizar_texto(rotulo)).strip("-")
        return slug or "artigo"

    def hash_atual(self, codigo: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT fonte_sha256 FROM leis WHERE codigo = ?",
                (codigo,),
            ).fetchone()
        return str(row["fonte_sha256"]) if row else None

    def indexador_atual(self, codigo: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT indexador_version FROM leis WHERE codigo = ?",
                (codigo,),
            ).fetchone()
        return str(row["indexador_version"]) if row else None

    def conteudo_hash_atual(self, codigo: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT conteudo_sha256 FROM leis WHERE codigo = ?",
                (codigo,),
            ).fetchone()
        return str(row["conteudo_sha256"]) if row else None

    def tem_lei(self, codigo: str) -> bool:
        """Confirma se um diploma está materializado no corpus local."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT 1 FROM leis WHERE codigo = ? LIMIT 1",
                (codigo,),
            ).fetchone()
        return row is not None

    def marcar_consulta(self, codigo: str, consultado_em: str, fonte_sha256: str) -> None:
        """Atualiza somente a evidência de verificação quando o conteúdo não mudou."""
        with self._connect() as connection:
            connection.execute(
                "UPDATE leis SET consultado_em = ?, fonte_sha256 = ? WHERE codigo = ?",
                (consultado_em, fonte_sha256, codigo),
            )

    @staticmethod
    def hash_artigos(artigos: Sequence[ArtigoExtraido]) -> str:
        normalized = "\n\n".join(artigo.texto for artigo in artigos).encode("utf-8")
        return hashlib.sha256(normalized).hexdigest()

    def substituir_lei(
        self,
        fonte: FonteLei,
        artigos: Sequence[ArtigoExtraido],
        fonte_sha256: str,
        consultado_em: str | None = None,
        indexador_version: str = INDEXADOR_VERSION,
    ) -> int:
        """Troca uma lei inteira em transação; falhas preservam a versão anterior."""
        timestamp = consultado_em or datetime.now(tz=timezone.utc).isoformat()
        conteudo_sha256 = self.hash_artigos(artigos)
        occurrences: Counter[str] = Counter()
        prepared: list[tuple[str, str, int, str, bytes, str]] = []
        for artigo in artigos:
            base = self._slug(artigo.rotulo)
            occurrences[base] += 1
            # "~" nunca é emitido por _slug. Isso evita a colisão sutil entre um
            # rótulo natural terminado em "-2" e a segunda ocorrência de outro rótulo.
            suffix = f"~{occurrences[base]}" if occurrences[base] > 1 else ""
            artigo_id = f"{fonte.codigo}:{base}{suffix}"
            vector = self.embedding.embed(artigo.texto)
            prepared.append(
                (
                    artigo_id,
                    artigo.rotulo,
                    artigo.ordem,
                    artigo.texto,
                    self.embedding.serialize(vector),
                    timestamp,
                )
            )

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                INSERT INTO leis (
                    codigo, titulo, identificador, fonte_url, fonte_sha256, conteudo_sha256,
                    consultado_em, total_artigos, embedding_model, indexador_version,
                    tipo_fonte, jurisdicao, vigencia_inicio, vigencia_fim, status_vigencia,
                    pagina_catalogo_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(codigo) DO UPDATE SET
                    titulo = excluded.titulo,
                    identificador = excluded.identificador,
                    fonte_url = excluded.fonte_url,
                    fonte_sha256 = excluded.fonte_sha256,
                    conteudo_sha256 = excluded.conteudo_sha256,
                    consultado_em = excluded.consultado_em,
                    total_artigos = excluded.total_artigos,
                    embedding_model = excluded.embedding_model,
                    indexador_version = excluded.indexador_version,
                    tipo_fonte = excluded.tipo_fonte,
                    jurisdicao = excluded.jurisdicao,
                    vigencia_inicio = excluded.vigencia_inicio,
                    vigencia_fim = excluded.vigencia_fim,
                    status_vigencia = excluded.status_vigencia,
                    pagina_catalogo_url = excluded.pagina_catalogo_url
                """,
                (
                    fonte.codigo,
                    fonte.titulo,
                    fonte.identificador,
                    fonte.url,
                    fonte_sha256,
                    conteudo_sha256,
                    timestamp,
                    len(prepared),
                    self.embedding.model_name,
                    indexador_version,
                    fonte.tipo_fonte,
                    fonte.jurisdicao,
                    fonte.vigencia_inicio,
                    fonte.vigencia_fim,
                    fonte.status_vigencia,
                    fonte.pagina_catalogo_url,
                ),
            )
            connection.execute("DELETE FROM artigos WHERE lei_codigo = ?", (fonte.codigo,))
            connection.executemany(
                """
                INSERT INTO artigos (
                    artigo_id, lei_codigo, rotulo, ordem, texto, embedding, atualizado_em
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (artigo_id, fonte.codigo, rotulo, ordem, texto, vector, atualizado)
                    for artigo_id, rotulo, ordem, texto, vector, atualizado in prepared
                ],
            )
        return len(prepared)

    def buscar(
        self,
        consulta: str,
        limite: int = 5,
        lei: str | None = None,
        diversidade: float = 0.12,
        data_referencia: str | None = None,
        jurisdicao: str | None = None,
        tipo_fonte: str | None = None,
    ) -> list[ResultadoBusca]:
        """Combina quatro perspectivas explicáveis e reduz redundância no ranking."""
        query_vector = self.embedding.embed(consulta, consulta=True)
        query_tokens = tokenizar(consulta, expandir=True)
        sql = """
            SELECT
                a.artigo_id, a.lei_codigo, a.rotulo, a.texto, a.embedding,
                l.titulo, l.identificador, l.fonte_url, l.fonte_sha256,
                l.conteudo_sha256, l.consultado_em, l.tipo_fonte, l.jurisdicao,
                l.vigencia_inicio, l.vigencia_fim, l.status_vigencia
            FROM artigos AS a
            JOIN leis AS l ON l.codigo = a.lei_codigo
        """
        conditions: list[str] = []
        params_list: list[object] = []
        if lei:
            conditions.append("a.lei_codigo = ?")
            params_list.append(lei)
        if data_referencia:
            conditions.append("(l.vigencia_inicio IS NULL OR l.vigencia_inicio <= ?)")
            conditions.append("(l.vigencia_fim IS NULL OR l.vigencia_fim >= ?)")
            params_list.extend((data_referencia, data_referencia))
        if jurisdicao:
            if jurisdicao == "BR":
                conditions.append("l.jurisdicao = 'BR'")
            else:
                # Uma norma federal também integra o recorte de uma UF; fontes
                # estaduais futuras usam a jurisdição BR-UF exata.
                conditions.append("l.jurisdicao IN ('BR', ?)")
                params_list.append(jurisdicao)
        if tipo_fonte:
            conditions.append("l.tipo_fonte = ?")
            params_list.append(tipo_fonte)
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        with self._connect() as connection:
            rows = connection.execute(sql, tuple(params_list)).fetchall()

        scored: list[ResultadoBusca] = []
        tokens_por_artigo: dict[str, frozenset[str]] = {}
        for row in rows:
            document_vector = self.embedding.deserialize(bytes(row["embedding"]))
            vector_score = max(0.0, self.embedding.cosine(query_vector, document_vector))
            document_tokens = tokenizar(str(row["texto"]))
            lexical_score = sobreposicao_lexica(query_tokens, document_tokens)
            reference_tokens = tokenizar(
                " ".join(
                    (
                        str(row["lei_codigo"]),
                        str(row["titulo"]),
                        str(row["identificador"]),
                        str(row["rotulo"]),
                    )
                )
            )
            specificity_score = sobreposicao_lexica(query_tokens, reference_tokens)
            authority_score = qualidade_autoridade(
                str(row["fonte_url"]),
                str(row["fonte_sha256"]),
                str(row["conteudo_sha256"]),
                str(row["consultado_em"]),
            )
            if vector_score <= 0 and lexical_score <= 0 and specificity_score <= 0:
                continue
            panel = avaliar_perspectivas(
                SinaisCognitivos(
                    semantico=min(1.0, vector_score),
                    lexical=min(1.0, lexical_score),
                    especificidade=min(1.0, specificity_score),
                    autoridade=authority_score,
                )
            )
            perspectives = panel["perspectivas"]
            article_id = str(row["artigo_id"])
            tokens_por_artigo[article_id] = frozenset(document_tokens)
            scored.append(
                ResultadoBusca(
                    artigo_id=article_id,
                    lei_codigo=str(row["lei_codigo"]),
                    lei_titulo=str(row["titulo"]),
                    identificador=str(row["identificador"]),
                    rotulo=str(row["rotulo"]),
                    texto=str(row["texto"]),
                    fonte_url=str(row["fonte_url"]),
                    fonte_sha256=str(row["fonte_sha256"]),
                    conteudo_sha256=str(row["conteudo_sha256"]),
                    consultado_em=str(row["consultado_em"]),
                    tipo_fonte=str(row["tipo_fonte"]),
                    jurisdicao=str(row["jurisdicao"]),
                    vigencia_inicio=(
                        str(row["vigencia_inicio"]) if row["vigencia_inicio"] else None
                    ),
                    vigencia_fim=str(row["vigencia_fim"]) if row["vigencia_fim"] else None,
                    status_vigencia=str(row["status_vigencia"]),
                    confianca_temporal=(
                        "validade_declarada_para_data"
                        if data_referencia
                        and row["vigencia_inicio"]
                        and row["vigencia_fim"]
                        else (
                            "metadata_temporal_incompleta"
                            if data_referencia
                            else "snapshot_vigente_sem_historico_completo"
                        )
                    ),
                    score_hibrido=float(panel["consenso"]),
                    score_vetorial=round(vector_score, 6),
                    score_lexical=round(lexical_score, 6),
                    score_especificidade=round(specificity_score, 6),
                    score_autoridade=authority_score,
                    score_contextual=float(perspectives["contextual"]),
                    score_literal=float(perspectives["literal"]),
                    score_probatorio=float(perspectives["probatorio"]),
                    score_sistemico=float(perspectives["sistemico"]),
                    score_consenso=float(panel["consenso"]),
                    divergencia_cognitiva=float(panel["divergencia"]),
                    confianca_calibrada=float(panel["confianca_calibrada"]),
                    penalidade_redundancia=0.0,
                )
            )
        candidates = [
            CandidatoDiverso(
                chave=item.artigo_id,
                lei_codigo=item.lei_codigo,
                tokens=tokens_por_artigo[item.artigo_id],
                score_consenso=item.score_consenso,
            )
            for item in scored
        ]
        choices = selecionar_neurodiverso(
            candidates,
            limite,
            diversidade,
            lei_filtrada=lei is not None,
        )
        by_id = {item.artigo_id: item for item in scored}
        return [
            replace(
                by_id[choice.chave],
                score_hibrido=choice.score_final,
                penalidade_redundancia=choice.penalidade_redundancia,
            )
            for choice in choices
        ]

    def obter_artigo(self, artigo_id: str) -> dict[str, object] | None:
        """Obtém artigo e cadeia de evidência pelo identificador estável local."""
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT a.artigo_id, a.lei_codigo, a.rotulo, a.texto,
                       l.titulo, l.identificador, l.fonte_url, l.fonte_sha256,
                       l.conteudo_sha256, l.consultado_em, l.tipo_fonte, l.jurisdicao,
                       l.vigencia_inicio, l.vigencia_fim, l.status_vigencia,
                       l.pagina_catalogo_url
                FROM artigos AS a
                JOIN leis AS l ON l.codigo = a.lei_codigo
                WHERE a.artigo_id = ?
                """,
                (artigo_id,),
            ).fetchone()
        return dict(row) if row else None

    def estatisticas(self) -> dict[str, object]:
        with self._connect() as connection:
            totals = connection.execute(
                "SELECT COUNT(*) AS leis, COALESCE(SUM(total_artigos), 0) AS artigos FROM leis"
            ).fetchone()
            rows = connection.execute(
                """
                SELECT codigo, titulo, identificador, total_artigos, consultado_em,
                       fonte_url, fonte_sha256, conteudo_sha256, indexador_version,
                       tipo_fonte, jurisdicao, vigencia_inicio, vigencia_fim,
                       status_vigencia, pagina_catalogo_url
                FROM leis ORDER BY titulo
                """
            ).fetchall()
        return {
            "banco": str(self.path),
            "embedding_model": self.embedding.model_name,
            "dimensoes": self.embedding.dimensions,
            "total_leis": int(totals["leis"]),
            "total_artigos": int(totals["artigos"]),
            "leis": [dict(row) for row in rows],
        }


__all__ = ["CorpusStore", "ResultadoBusca"]
