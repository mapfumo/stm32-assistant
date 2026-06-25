from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

from src.config import settings
from src.parser.indexer import IndexResult, ManualIndexer
from src.parser.register_extractor import RegisterExtractor
from src.retrieval.embeddings import EmbeddingIndex


def database_ready(db_path: Path | None = None) -> bool:
    path = db_path or settings.db_path
    if not path.exists():
        return False
    conn: sqlite3.Connection | None = None
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        pages = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
        registers = conn.execute("SELECT COUNT(*) FROM registers").fetchone()[0]
        return pages > 0 and registers > 0
    except sqlite3.Error:
        return False
    finally:
        if conn is not None:
            conn.close()


def bootstrap(
    db_path: Path | None = None,
    pdfs_dir: Path | None = None,
    max_pages: int | None = None,
    include_registers: bool = True,
    include_embeddings: bool = False,
) -> tuple[list[IndexResult], int, int]:
    settings.ensure_dirs()
    indexer = ManualIndexer(db_path=db_path, pdfs_dir=pdfs_dir)
    page_results = indexer.index_all(max_pages_per_pdf=max_pages)

    register_count = 0
    if include_registers:
        extractor = RegisterExtractor(db_path=db_path, pdfs_dir=pdfs_dir)
        register_count = len(extractor.extract_all())

    embedding_count = 0
    if include_embeddings:
        embedding_count = EmbeddingIndex(db_path=db_path).index_all_pages(progress=True)

    return page_results, register_count, embedding_count


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the STM32 Assistant local database")
    parser.add_argument("--db-path", type=Path, default=None)
    parser.add_argument("--pdfs-dir", type=Path, default=None)
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--skip-registers", action="store_true")
    parser.add_argument("--embeddings", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    if args.check:
        sys.exit(0 if database_ready(args.db_path) else 1)

    pages, registers, embeddings = bootstrap(
        db_path=args.db_path,
        pdfs_dir=args.pdfs_dir,
        max_pages=args.max_pages,
        include_registers=not args.skip_registers,
        include_embeddings=args.embeddings,
    )
    indexed_pages = sum(result.page_count for result in pages if not result.skipped)
    skipped_pdfs = sum(1 for result in pages if result.skipped)
    print(
        f"\nBootstrap complete: {indexed_pages} pages, {registers} registers, "
        f"{embeddings} embeddings, {skipped_pdfs} unchanged PDFs"
    )


if __name__ == "__main__":
    main()
