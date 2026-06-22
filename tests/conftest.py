from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PDFS_DIR = PROJECT_ROOT / "data" / "pdfs"
PROFILES_DIR = PROJECT_ROOT / "data" / "profiles"


@pytest.fixture
def tmp_db(tmp_path: Path) -> Path:
    return tmp_path / "test_index.db"


@pytest.fixture
def indexer(tmp_db: Path):
    from src.parser.indexer import ManualIndexer

    return ManualIndexer(db_path=tmp_db, pdfs_dir=PDFS_DIR)


@pytest.fixture
def extractor(tmp_db: Path):
    from src.parser.register_extractor import RegisterExtractor

    return RegisterExtractor(db_path=tmp_db, pdfs_dir=PDFS_DIR)


@pytest.fixture
def f446_pdf() -> Path:
    return PDFS_DIR / "rm0390-stm32f446xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf"


@pytest.fixture
def wl5x_pdf() -> Path:
    return (
        PDFS_DIR
        / "rm0453-stm32wl5x-advanced-armbased-32bit-mcus-with-subghz-radio-solution-stmicroelectronics.pdf"
    )


@pytest.fixture
def f446_profile() -> dict[str, Any]:
    return json.loads((PROFILES_DIR / "F446RE.json").read_text())


@pytest.fixture
def wl5x_profile() -> dict[str, Any]:
    return json.loads((PROFILES_DIR / "WL5x.json").read_text())


@pytest.fixture
def db_with_pages(tmp_db: Path, f446_pdf: Path) -> Path:
    from src.parser.indexer import ManualIndexer

    idx = ManualIndexer(db_path=tmp_db, pdfs_dir=PDFS_DIR)
    idx.index_one(_connect(tmp_db), f446_pdf, max_pages_per_pdf=5)
    return tmp_db


def _connect(db_path: Path) -> sqlite3.Connection:
    import sqlite3

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn
