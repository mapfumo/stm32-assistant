from __future__ import annotations

import json
import time
from pathlib import Path

import httpx
import sqlite_vec

from src.config import settings
from src.parser.db import get_connection

VEC_SCHEMA_SQL = """
CREATE VIRTUAL TABLE IF NOT EXISTS vec_pages USING vec0(
    embedding float[768],
    page_id integer
);
"""

MAX_RETRIES = 3
RETRY_BACKOFF = 1.5


class EmbeddingIndex:
    def __init__(
        self,
        db_path: Path | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.db_path = db_path or settings.db_path
        self.base_url = base_url or settings.embed_base_url
        self.model = model or settings.embed_model
        self._dim: int | None = None

    def _embed_one(self, text: str) -> list[float]:
        text = text[:8000]
        if not text.strip():
            return [0.0] * (self._dim or 768)
        last_err: Exception | None = None
        for attempt in range(MAX_RETRIES):
            try:
                resp = httpx.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text},
                    timeout=60.0,
                )
                resp.raise_for_status()
                data = resp.json()
                emb = data["embedding"]
                self._dim = len(emb)
                return emb
            except Exception as e:
                last_err = e
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_BACKOFF**attempt)
        raise RuntimeError(f"Embedding failed after {MAX_RETRIES} retries: {last_err}")

    def _embed_batch(self, texts: list[str]) -> list[list[float] | None]:
        results: list[list[float] | None] = []
        for t in texts:
            try:
                results.append(self._embed_one(t))
            except Exception as e:
                print(f"[warn] embedding failed: {e}")
                results.append(None)
        return results

    def init_schema(self, conn) -> None:
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.execute(VEC_SCHEMA_SQL)
        conn.commit()

    def index_pending_pages(self, batch_size: int = 50, progress: bool = False) -> int:
        conn = get_connection(self.db_path)
        try:
            self.init_schema(conn)
            rows = conn.execute(
                """
                SELECT p.id, p.content FROM pages p
                LEFT JOIN vec_pages v ON v.page_id = p.id
                WHERE v.page_id IS NULL
                ORDER BY p.id
                LIMIT ?
                """,
                (batch_size,),
            ).fetchall()

            if not rows:
                return 0

            texts = [r["content"][:8000] for r in rows]
            embeddings = self._embed_batch(texts)

            inserted = 0
            for row, emb in zip(rows, embeddings, strict=True):
                if emb is None:
                    continue
                emb_json = json.dumps(emb)
                conn.execute(
                    "INSERT INTO vec_pages (embedding, page_id) VALUES (?, ?)",
                    (emb_json, row["id"]),
                )
                inserted += 1
            conn.commit()
            if progress:
                print(f"  embedded {inserted}/{len(rows)} pages")
            return inserted
        finally:
            conn.close()

    def index_all_pages(self, batch_size: int = 50, progress: bool = False) -> int:
        total = 0
        while True:
            n = self.index_pending_pages(batch_size=batch_size, progress=progress)
            total += n
            if n == 0:
                break
            if progress and total % 500 == 0:
                print(f"  progress: {total} pages embedded")
        return total

    def embed_query(self, query: str) -> list[float]:
        return self._embed_one(query)

    def search(
        self,
        query_embedding: list[float],
        pdf_filter: str | None = None,
        top_k: int = 10,
    ) -> list[dict]:
        conn = get_connection(self.db_path)
        try:
            self.init_schema(conn)
            emb_json = json.dumps(query_embedding)
            sql = """
                SELECT v.page_id, v.distance,
                       p.pdf, p.page, p.header, p.content
                FROM vec_pages v
                JOIN pages p ON p.id = v.page_id
                WHERE v.embedding MATCH ?
                AND k = ?
            """
            params: list = [emb_json, top_k * 3 if pdf_filter else top_k]
            if pdf_filter:
                sql += " AND p.pdf = ?"
                params.append(pdf_filter)
            sql += " ORDER BY v.distance LIMIT ?"
            params.append(top_k)

            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()


class EmbeddingSearch:
    def __init__(
        self,
        db_path: Path | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.index = EmbeddingIndex(db_path=db_path, base_url=base_url, model=model)

    def ensure_indexed(self, progress: bool = False) -> int:
        return self.index.index_all_pages(progress=progress)

    def search(
        self,
        query: str,
        pdf_filter: str | None = None,
        top_k: int = 10,
    ) -> list[dict]:
        query_emb = self.index.embed_query(query)
        return self.index.search(query_emb, pdf_filter=pdf_filter, top_k=top_k)
