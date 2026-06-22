from __future__ import annotations

import sqlite3
from pathlib import Path


def _connect(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def test_index_one_creates_schema(indexer, tmp_db, f446_pdf):
    from src.parser.db import get_connection, init_schema

    conn = get_connection(tmp_db)
    init_schema(conn)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "pdfs" in tables
    assert "pages" in tables
    assert "registers" in tables
    conn.close()


def test_index_one_inserts_pages(indexer, tmp_db, f446_pdf):
    conn = _connect(tmp_db)
    indexer.index_one(conn, f446_pdf, max_pages_per_pdf=5)
    conn.commit()

    count = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    assert count == 5

    row = conn.execute(
        "SELECT pdf, page, header, content FROM pages ORDER BY page LIMIT 1"
    ).fetchone()
    assert row["pdf"] == f446_pdf.name
    assert row["page"] == 1
    assert len(row["content"]) > 0
    conn.close()


def test_fts_triggers_populate(indexer, tmp_db, f446_pdf):
    conn = _connect(tmp_db)
    indexer.index_one(conn, f446_pdf, max_pages_per_pdf=3)
    conn.commit()

    fts_count = conn.execute("SELECT COUNT(*) FROM pages_fts").fetchone()[0]
    pages_count = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    assert fts_count == pages_count == 3
    conn.close()


def test_incremental_skip(indexer, tmp_db, f446_pdf):
    conn = _connect(tmp_db)
    res1 = indexer.index_one(conn, f446_pdf, max_pages_per_pdf=5)
    conn.commit()
    assert not res1.skipped
    assert res1.page_count == 5

    res2 = indexer.index_one(conn, f446_pdf, max_pages_per_pdf=5)
    conn.commit()
    assert res2.skipped

    count = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    assert count == 5
    conn.close()


def test_reindex_replaces_pages(indexer, tmp_db, f446_pdf):
    conn = _connect(tmp_db)
    indexer.index_one(conn, f446_pdf, max_pages_per_pdf=3)
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0] == 3

    fake_sha = "0" * 64
    conn.execute("UPDATE pdfs SET sha256 = ? WHERE filename = ?", (fake_sha, f446_pdf.name))
    conn.commit()

    indexer.index_one(conn, f446_pdf, max_pages_per_pdf=5)
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0] == 5
    conn.close()


def test_index_all(indexer, tmp_db):
    results = indexer.index_all(max_pages_per_pdf=2)
    assert len(results) == 3
    for r in results:
        assert not r.skipped
        assert r.page_count == 2


def test_sha256_deterministic(indexer, f446_pdf):
    sha1 = indexer._sha256(f446_pdf)
    sha2 = indexer._sha256(f446_pdf)
    assert sha1 == sha2
    assert len(sha1) == 64
