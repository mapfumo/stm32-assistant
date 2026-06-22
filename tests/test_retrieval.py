from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.parser.db import get_connection, init_schema
from src.parser.indexer import ManualIndexer

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PDFS_DIR = PROJECT_ROOT / "data" / "pdfs"


@pytest.fixture
def populated_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "test.db"
    indexer = ManualIndexer(db_path=db_path, pdfs_dir=PDFS_DIR)
    conn = get_connection(db_path)
    init_schema(conn)
    f446 = PDFS_DIR / "rm0390-stm32f446xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf"
    indexer.index_one(conn, f446, max_pages_per_pdf=10)
    conn.commit()
    conn.close()
    return db_path


@pytest.fixture
def f446_pdf_name() -> str:
    return "rm0390-stm32f446xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf"


class TestKeywordSearch:
    def test_search_returns_results(self, populated_db, f446_pdf_name):
        from src.retrieval.keyword import KeywordSearch

        ks = KeywordSearch(db_path=populated_db)
        results = ks.search("clock RCC", pdf_filter=f446_pdf_name, top_k=5)
        assert len(results) > 0
        for r in results:
            assert "page" in r
            assert "content" in r
            assert "pdf" in r

    def test_search_pdf_filter(self, populated_db, f446_pdf_name):
        from src.retrieval.keyword import KeywordSearch

        ks = KeywordSearch(db_path=populated_db)
        results = ks.search("register", pdf_filter=f446_pdf_name, top_k=5)
        for r in results:
            assert r["pdf"] == f446_pdf_name

    def test_empty_query_returns_empty(self, populated_db):
        from src.retrieval.keyword import KeywordSearch

        ks = KeywordSearch(db_path=populated_db)
        results = ks.search("", top_k=5)
        assert results == []

    def test_register_name_boost(self, populated_db, f446_pdf_name):
        from src.retrieval.keyword import KeywordSearch

        ks = KeywordSearch(db_path=populated_db)
        results = ks.search("RCC_PLLCFGR", pdf_filter=f446_pdf_name, top_k=10)
        assert len(results) > 0
        boosted = [r for r in results if r.get("register_boost") == "RCC_PLLCFGR"]
        if boosted:
            assert boosted[0]["score"] == -100.0

    def test_build_fts_query(self, populated_db):
        from src.retrieval.keyword import KeywordSearch

        ks = KeywordSearch(db_path=populated_db)
        q = ks._build_fts_query("RCC clock configuration")
        assert "RCC" in q
        assert "OR" in q

    def test_extract_register_names(self, populated_db):
        from src.retrieval.keyword import KeywordSearch

        ks = KeywordSearch(db_path=populated_db)
        names = ks._extract_register_names("configure RCC_PLLCFGR and GPIOA_MODER")
        assert "RCC_PLLCFGR" in names
        assert "GPIOA_MODER" in names


class TestEmbeddingSearch:
    def test_embed_one_returns_vector(self, populated_db):
        from src.retrieval.embeddings import EmbeddingIndex

        idx = EmbeddingIndex(db_path=populated_db)
        with patch("httpx.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {"embedding": [0.1] * 768}
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp

            emb = idx._embed_one("test text")
            assert len(emb) == 768
            mock_post.assert_called_once()

    def test_embed_empty_text_returns_zeros(self, populated_db):
        from src.retrieval.embeddings import EmbeddingIndex

        idx = EmbeddingIndex(db_path=populated_db)
        emb = idx._embed_one("   ")
        assert emb == [0.0] * 768

    def test_init_schema_creates_vec_table(self, populated_db):
        from src.retrieval.embeddings import EmbeddingIndex

        idx = EmbeddingIndex(db_path=populated_db)
        conn = get_connection(populated_db)
        idx.init_schema(conn)
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "vec_pages" in tables
        conn.close()

    def test_index_pending_pages_with_mock(self, populated_db):
        from src.retrieval.embeddings import EmbeddingIndex

        idx = EmbeddingIndex(db_path=populated_db)
        with patch.object(idx, "_embed_one", return_value=[0.5] * 768):
            n = idx.index_pending_pages(batch_size=5)
            assert n == 5

            conn = get_connection(populated_db)
            import sqlite_vec

            conn.enable_load_extension(True)
            sqlite_vec.load(conn)
            conn.enable_load_extension(False)
            count = conn.execute("SELECT COUNT(*) FROM vec_pages").fetchone()[0]
            assert count == 5
            conn.close()

    def test_search_with_mock_embedding(self, populated_db):
        from src.retrieval.embeddings import EmbeddingIndex

        idx = EmbeddingIndex(db_path=populated_db)
        with patch.object(idx, "_embed_one", return_value=[0.5] * 768):
            idx.index_pending_pages(batch_size=10)

        conn = get_connection(populated_db)
        import sqlite_vec

        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.execute("SELECT page_id FROM vec_pages LIMIT 5").fetchall()
        conn.close()

        results = idx.search([0.5] * 768, top_k=3)
        assert len(results) <= 3
        for r in results:
            assert "page_id" in r
            assert "distance" in r


class TestHybridRetriever:
    def test_retrieve_keyword_only(self, populated_db, f446_pdf_name):
        from src.retrieval.hybrid import HybridRetriever

        hr = HybridRetriever(db_path=populated_db)
        results = hr.retrieve(
            "clock RCC",
            pdf_filter=f446_pdf_name,
            top_k=3,
            use_embeddings=False,
        )
        assert len(results) > 0
        assert len(results) <= 3

    def test_retrieve_dedupes(self, populated_db, f446_pdf_name):
        from src.retrieval.hybrid import HybridRetriever

        hr = HybridRetriever(db_path=populated_db)
        results = hr.retrieve(
            "register",
            pdf_filter=f446_pdf_name,
            top_k=5,
            use_embeddings=False,
        )
        ids = [r["id"] for r in results]
        assert len(ids) == len(set(ids))

    def test_retrieve_falls_back_on_embedding_error(self, populated_db, f446_pdf_name):
        from src.retrieval.hybrid import HybridRetriever

        hr = HybridRetriever(db_path=populated_db)
        with patch.object(hr.embedding.index, "embed_query", side_effect=Exception("conn refused")):
            results = hr.retrieve(
                "clock",
                pdf_filter=f446_pdf_name,
                top_k=3,
                use_embeddings=True,
            )
            assert len(results) > 0
