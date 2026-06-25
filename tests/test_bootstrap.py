from src.parser.bootstrap import bootstrap, database_ready
from src.parser.db import get_connection


def test_bootstrap_indexes_pages_without_optional_stages(tmp_db, tmp_path, f446_pdf):
    pdfs_dir = tmp_path / "pdfs"
    pdfs_dir.mkdir()
    target = pdfs_dir / f446_pdf.name
    target.symlink_to(f446_pdf)

    results, registers, embeddings = bootstrap(
        db_path=tmp_db,
        pdfs_dir=pdfs_dir,
        max_pages=2,
        include_registers=False,
        include_embeddings=False,
    )

    assert len(results) == 1
    assert results[0].page_count == 2
    assert registers == 0
    assert embeddings == 0

    conn = get_connection(tmp_db)
    assert conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0] == 2
    conn.close()
    assert database_ready(tmp_db) is False
