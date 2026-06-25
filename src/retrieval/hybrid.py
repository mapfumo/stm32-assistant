from __future__ import annotations

from pathlib import Path

from src.parser.db import get_connection
from src.retrieval.embeddings import EmbeddingSearch
from src.retrieval.keyword import KeywordSearch


class HybridRetriever:
    def __init__(
        self,
        db_path: Path | None = None,
        embed_base_url: str | None = None,
        embed_model: str | None = None,
    ) -> None:
        self.keyword = KeywordSearch(db_path=db_path)
        self.embedding = EmbeddingSearch(
            db_path=db_path,
            base_url=embed_base_url,
            model=embed_model,
        )

    def retrieve(
        self,
        query: str,
        pdf_filter: str | None = None,
        top_k: int = 5,
        keyword_candidates: int = 20,
        use_embeddings: bool = True,
    ) -> list[dict]:
        kw_results = self.keyword.search(query, pdf_filter=pdf_filter, top_k=keyword_candidates)

        if not kw_results or not use_embeddings or not self._has_embeddings():
            return self._dedupe(kw_results[:top_k])

        try:
            query_emb = self.embedding.index.embed_query(query)
            ranked = self._rerank_by_embedding(kw_results, query_emb)
            return self._dedupe(ranked[:top_k])
        except Exception:
            return self._dedupe(kw_results[:top_k])

    def _has_embeddings(self) -> bool:
        conn = get_connection(self.keyword.db_path)
        try:
            row = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'vec_pages'"
            ).fetchone()
            if row is None:
                return False
            return conn.execute("SELECT 1 FROM vec_pages LIMIT 1").fetchone() is not None
        except Exception:
            return False
        finally:
            conn.close()

    def _rerank_by_embedding(self, results: list[dict], query_embedding: list[float]) -> list[dict]:
        import json

        import sqlite_vec

        from src.parser.db import get_connection

        conn = get_connection(self.keyword.db_path)
        try:
            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)

            page_ids = [r["id"] for r in results]
            if not page_ids:
                return results

            placeholders = ",".join("?" * len(page_ids))
            emb_json = json.dumps(query_embedding)
            vec_rows = conn.execute(
                f"""
                SELECT v.page_id, v.distance
                FROM vec_pages v
                WHERE v.embedding MATCH ?
                AND k = ?
                AND v.page_id IN ({placeholders})
                """,
                [emb_json, len(page_ids), *page_ids],
            ).fetchall()

            dist_map = {row["page_id"]: row["distance"] for row in vec_rows}
            for r in results:
                r["embedding_distance"] = dist_map.get(r["id"], 1.0)

            ranked = sorted(results, key=lambda r: r.get("embedding_distance", 1.0))
            return ranked
        finally:
            conn.close()

    def _dedupe(self, results: list[dict]) -> list[dict]:
        seen: set[int] = set()
        out: list[dict] = []
        for r in results:
            pid = r.get("id") or r.get("page_id")
            if pid and pid not in seen:
                seen.add(pid)
                out.append(r)
        return out
