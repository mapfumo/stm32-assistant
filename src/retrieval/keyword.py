from __future__ import annotations

import re
from pathlib import Path

from src.config import settings
from src.parser.db import get_connection

REGISTER_NAME_RE = re.compile(r"[A-Z][A-Z0-9]+_[A-Z0-9_]+")


class KeywordSearch:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or settings.db_path

    def search(
        self,
        query: str,
        pdf_filter: str | None = None,
        top_k: int = 20,
    ) -> list[dict]:
        conn = get_connection(self.db_path)
        try:
            fts_query = self._build_fts_query(query)
            if not fts_query:
                return []

            sql = """
                SELECT p.id, p.pdf, p.page, p.header, p.content,
                       bm25(pages_fts) AS score
                FROM pages_fts
                JOIN pages p ON p.id = pages_fts.rowid
                WHERE pages_fts MATCH ?
            """
            params: list = [fts_query]
            if pdf_filter:
                sql += " AND p.pdf = ?"
                params.append(pdf_filter)
            sql += " ORDER BY score LIMIT ?"
            params.append(top_k)

            rows = conn.execute(sql, params).fetchall()
            results = [dict(r) for r in rows]

            register_names = self._extract_register_names(query)
            if register_names:
                results = self._apply_register_boost(conn, results, register_names, pdf_filter)

            return results
        finally:
            conn.close()

    def _build_fts_query(self, query: str) -> str:
        tokens = query.split()
        cleaned = [t.replace('"', "") for t in tokens if t.replace('"', "")]
        if not cleaned:
            return ""
        return " OR ".join(f'"{t}"' for t in cleaned if len(t) >= 2)

    def _extract_register_names(self, query: str) -> list[str]:
        return [m.group() for m in REGISTER_NAME_RE.finditer(query)]

    def _apply_register_boost(
        self,
        conn,
        results: list[dict],
        register_names: list[str],
        pdf_filter: str | None,
    ) -> list[dict]:
        for name in register_names:
            sql = """
                SELECT p.id, p.pdf, p.page, p.header, p.content
                FROM pages p
                WHERE p.content LIKE ?
            """
            params: list = [f"%{name}%"]
            if pdf_filter:
                sql += " AND p.pdf = ?"
                params.append(pdf_filter)
            sql += " LIMIT 5"
            rows = conn.execute(sql, params).fetchall()
            for row in rows:
                row_dict = dict(row)
                row_dict["score"] = -100.0
                row_dict["register_boost"] = name
                if not any(r["id"] == row_dict["id"] for r in results):
                    results.append(row_dict)

        results.sort(key=lambda r: r.get("score", 0))
        return results
