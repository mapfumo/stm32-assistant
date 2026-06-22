from __future__ import annotations

import argparse
import hashlib
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pypdf

from src.config import settings
from src.parser.db import get_connection, init_schema


@dataclass
class IndexResult:
    filename: str
    sha256: str
    page_count: int
    skipped: bool


class ManualIndexer:
    def __init__(self, db_path: Path | None = None, pdfs_dir: Path | None = None) -> None:
        self.db_path = db_path or settings.db_path
        self.pdfs_dir = pdfs_dir or settings.pdfs_dir

    def _sha256(self, path: Path) -> str:
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 16), b""):
                h.update(chunk)
        return h.hexdigest()

    def index_all(self, max_pages_per_pdf: int | None = None) -> list[IndexResult]:
        if not self.pdfs_dir.exists():
            raise FileNotFoundError(f"PDFs directory not found: {self.pdfs_dir}")

        conn = get_connection(self.db_path)
        init_schema(conn)
        results: list[IndexResult] = []
        for pdf_path in sorted(self.pdfs_dir.glob("*.pdf")):
            res = self.index_one(conn, pdf_path, max_pages_per_pdf=max_pages_per_pdf)
            results.append(res)
        conn.commit()
        conn.close()
        return results

    def index_one(
        self,
        conn,
        pdf_path: Path,
        max_pages_per_pdf: int | None = None,
    ) -> IndexResult:
        init_schema(conn)
        filename = pdf_path.name
        sha = self._sha256(pdf_path)
        existing = conn.execute(
            "SELECT sha256 FROM pdfs WHERE filename = ?", (filename,)
        ).fetchone()
        if existing and existing["sha256"] == sha:
            print(f"[skip] {filename} (unchanged)")
            return IndexResult(filename, sha, 0, skipped=True)

        conn.execute("DELETE FROM pages WHERE pdf = ?", (filename,))
        conn.execute("DELETE FROM pdfs WHERE filename = ?", (filename,))

        reader = pypdf.PdfReader(str(pdf_path))
        total = len(reader.pages)
        limit = total if max_pages_per_pdf is None else min(total, max_pages_per_pdf)

        for i in range(limit):
            page = reader.pages[i]
            text = page.extract_text() or ""
            lines = text.split("\n")
            header = lines[0].strip() if lines else ""
            conn.execute(
                "INSERT INTO pages (pdf, page, header, content) VALUES (?, ?, ?, ?)",
                (filename, i + 1, header, text),
            )

        conn.execute(
            "INSERT INTO pdfs (filename, sha256, page_count, indexed_at) VALUES (?, ?, ?, ?)",
            (filename, sha, limit, datetime.now(UTC).isoformat()),
        )
        print(f"[ok]   {filename}: {limit} pages indexed")
        return IndexResult(filename, sha, limit, skipped=False)

    def list_indexed(self) -> list[dict]:
        conn = get_connection(self.db_path)
        rows = conn.execute(
            "SELECT filename, sha256, page_count, indexed_at FROM pdfs ORDER BY filename"
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="Index STM32 reference manual PDFs into sqlite")
    parser.add_argument(
        "--pdfs-dir",
        type=Path,
        default=None,
        help="Directory containing PDFs (defaults to data/pdfs)",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Limit pages per PDF (useful for testing)",
    )
    args = parser.parse_args()

    indexer = ManualIndexer(pdfs_dir=args.pdfs_dir)
    t0 = time.perf_counter()
    results = indexer.index_all(max_pages_per_pdf=args.max_pages)
    elapsed = time.perf_counter() - t0

    print(f"\nIndexed {len(results)} PDF(s) in {elapsed:.1f}s")
    for r in results:
        status = "skipped" if r.skipped else f"{r.page_count} pages"
        print(f"  {r.filename}: {status}")


if __name__ == "__main__":
    sys.exit(main())
