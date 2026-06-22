from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from src.config import settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pdfs (
    filename    TEXT PRIMARY KEY,
    sha256      TEXT NOT NULL,
    page_count  INTEGER NOT NULL,
    indexed_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pages (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf      TEXT NOT NULL,
    page     INTEGER NOT NULL,
    header   TEXT,
    content  TEXT NOT NULL,
    UNIQUE (pdf, page)
);

CREATE INDEX IF NOT EXISTS idx_pages_pdf_page ON pages (pdf, page);

CREATE VIRTUAL TABLE IF NOT EXISTS pages_fts USING fts5(
    content,
    content='pages',
    content_rowid='id',
    tokenize='porter unicode61'
);

CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
    INSERT INTO pages_fts (rowid, content) VALUES (new.id, new.content);
END;

CREATE TRIGGER IF NOT EXISTS pages_ad AFTER DELETE ON pages BEGIN
    INSERT INTO pages_fts (pages_fts, rowid, content) VALUES ('delete', old.id, old.content);
END;

CREATE TRIGGER IF NOT EXISTS pages_au AFTER UPDATE ON pages BEGIN
    INSERT INTO pages_fts (pages_fts, rowid, content) VALUES ('delete', old.id, old.content);
    INSERT INTO pages_fts (rowid, content) VALUES (new.id, new.content);
END;

CREATE TABLE IF NOT EXISTS registers (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    pdf           TEXT NOT NULL,
    page          INTEGER NOT NULL,
    name          TEXT NOT NULL,
    offset        TEXT,
    reset_value   TEXT,
    description   TEXT,
    bits_json     TEXT NOT NULL,
    extracted_at  TEXT NOT NULL,
    UNIQUE (pdf, name)
);

CREATE INDEX IF NOT EXISTS idx_registers_name ON registers (name);
CREATE INDEX IF NOT EXISTS idx_registers_pdf ON registers (pdf);
"""


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = str(db_path or settings.db_path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    _load_extensions(conn)
    return conn


def _load_extensions(conn: sqlite3.Connection) -> None:
    try:
        import sqlite_vec

        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
    except Exception:
        pass


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA_SQL)
    conn.commit()


def execute(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> sqlite3.Cursor:
    return conn.execute(sql, params)
