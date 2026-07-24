"""Sincroniza o corpus jurídico fora do transporte MCP."""

from __future__ import annotations

import argparse
import asyncio
import json

from mcp_juridico_brasil.corpus.tools import (
    estatisticas_corpus_juridico,
    sincronizar_corpus_juridico,
)


async def _run(fontes: list[str] | None, concorrencia: int) -> int:
    result = await sincronizar_corpus_juridico(fontes, concorrencia)
    stats = await estatisticas_corpus_juridico()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(
        f"\nCorpus: {stats['total_leis']} leis · {stats['total_artigos']} artigos · "
        f"{stats['banco']}"
    )
    return 0 if result["falhas"] == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Sincroniza leis oficiais no corpus SQLite local.")
    parser.add_argument("--fontes", nargs="*", help="Códigos das fontes; vazio sincroniza todas.")
    parser.add_argument("--concorrencia", type=int, default=2, choices=(1, 2, 3))
    args = parser.parse_args()
    return asyncio.run(_run(args.fontes or None, args.concorrencia))


if __name__ == "__main__":
    raise SystemExit(main())
