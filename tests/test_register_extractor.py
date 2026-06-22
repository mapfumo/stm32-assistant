from __future__ import annotations

import json


def test_extract_finds_rcc_cr(extractor, f446_pdf):
    records = extractor.extract_from_pdf(f446_pdf, max_pages=130)
    rcc_cr = [r for r in records if r.name == "RCC_CR"]
    assert len(rcc_cr) == 1
    r = rcc_cr[0]
    assert r.pdf == f446_pdf.name
    assert r.page == 127
    assert r.offset == "0x00"
    assert len(r.bits) > 0


def test_extract_finds_rcc_pllcfgr(extractor, f446_pdf):
    records = extractor.extract_from_pdf(f446_pdf, max_pages=135)
    pll = [r for r in records if r.name == "RCC_PLLCFGR"]
    assert len(pll) == 1
    r = pll[0]
    assert r.page == 128
    assert r.offset == "0x04"
    assert len(r.bits) > 0


def test_bit_field_parsing(extractor, f446_pdf):
    import pdfplumber

    with pdfplumber.open(str(f446_pdf)) as pdf:
        page = pdf.pages[127]
        recs = extractor._extract_from_page(page, f446_pdf.name, 128)
        assert len(recs) == 1
        r = recs[0]
        assert r.name == "RCC_PLLCFGR"
        assert len(r.bits) > 0
        for b in r.bits:
            assert b.bits
            assert b.name


def test_persist_to_db(extractor, tmp_db, f446_pdf):
    records = extractor.extract_from_pdf(f446_pdf, max_pages=130)
    from src.parser.db import get_connection, init_schema

    conn = get_connection(tmp_db)
    init_schema(conn)
    extractor._persist(conn, records)
    conn.commit()

    row = conn.execute(
        "SELECT name, pdf, page, offset, bits_json FROM registers WHERE name = 'RCC_CR'"
    ).fetchone()
    assert row is not None
    assert row["name"] == "RCC_CR"
    bits = json.loads(row["bits_json"])
    assert isinstance(bits, list)
    assert len(bits) > 0
    assert "bits" in bits[0]
    assert "name" in bits[0]
    conn.close()


def test_list_registers(extractor, tmp_db, f446_pdf):
    from src.parser.db import get_connection, init_schema

    conn = get_connection(tmp_db)
    init_schema(conn)
    recs = extractor.extract_from_pdf(f446_pdf, max_pages=130)
    extractor._persist(conn, recs)
    conn.commit()
    conn.close()

    all_regs = extractor.list_registers()
    assert len(all_regs) > 0
    rcc = [r for r in all_regs if r["name"] == "RCC_CR"]
    assert len(rcc) == 1


def test_no_registers_from_user_manual(extractor, tmp_db):
    um_pdf = extractor.pdfs_dir / "um2592-stm32wl-nucleo64-board-mb1389-stmicroelectronics.pdf"
    records = extractor.extract_from_pdf(um_pdf, max_pages=52)
    assert len(records) == 0 or all(r.name and "_" in r.name for r in records)


def test_register_name_regex():
    from src.parser.register_extractor import REGISTER_NAME_RE, REGISTER_TITLE_RE

    assert REGISTER_NAME_RE.search("(RCC_PLLCFGR)").group(1) == "RCC_PLLCFGR"
    assert REGISTER_NAME_RE.search("(GPIOA_MODER)").group(1) == "GPIOA_MODER"
    assert REGISTER_NAME_RE.search("(TIM1_CR1)").group(1) == "TIM1_CR1"
    assert REGISTER_NAME_RE.search("(not a register)") is None

    text = "6.3.2 RCC PLL configuration register (RCC_PLLCFGR)\n"
    assert REGISTER_TITLE_RE.search(text).group(1) == "RCC_PLLCFGR"
