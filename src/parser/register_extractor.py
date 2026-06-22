from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import pdfplumber

from src.config import settings
from src.parser.db import get_connection, init_schema

REGISTER_NAME_RE = re.compile(r"\(([A-Z][A-Z0-9]+_[A-Z0-9_]+)\)")
REGISTER_TITLE_RE = re.compile(r"^\d+\.\d+\.\d+\s+.*\(([A-Z][A-Z0-9]+_[A-Z0-9_]+)\)", re.MULTILINE)
BIT_FIELD_RE = re.compile(r"^Bits?\s+(\d{1,2}(?::\d{1,2})?)\s+(\S+?):\s*(.+)$")
RESET_VALUE_RE = re.compile(r"reset\s*value[:\s]+(0x[0-9A-Fa-f]+|\d+)", re.IGNORECASE)
OFFSET_RE = re.compile(r"address\s*offset[:\s]+(0x[0-9A-Fa-f]+|\d+)", re.IGNORECASE)


@dataclass
class BitField:
    bits: str
    name: str
    description: str


@dataclass
class RegisterRecord:
    name: str
    pdf: str
    page: int
    offset: str | None = None
    reset_value: str | None = None
    description: str | None = None
    bits: list[BitField] = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(
            [{"bits": b.bits, "name": b.name, "description": b.description} for b in self.bits],
            ensure_ascii=False,
        )


class RegisterExtractor:
    def __init__(self, db_path: Path | None = None, pdfs_dir: Path | None = None) -> None:
        self.db_path = db_path or settings.db_path
        self.pdfs_dir = pdfs_dir or settings.pdfs_dir

    def extract_all(self, pdf_filename: str | None = None) -> list[RegisterRecord]:
        conn = get_connection(self.db_path)
        init_schema(conn)
        if pdf_filename:
            targets: list[Path] = [self.pdfs_dir / pdf_filename]
        else:
            targets = sorted(self.pdfs_dir.glob("*.pdf"))

        records: list[RegisterRecord] = []
        for pdf_path in targets:
            if not pdf_path.exists():
                continue
            recs = self.extract_from_pdf(pdf_path)
            self._persist(conn, recs)
            records.extend(recs)
        conn.commit()
        conn.close()
        return records

    def extract_from_pdf(
        self, pdf_path: Path, max_pages: int | None = None
    ) -> list[RegisterRecord]:
        records: list[RegisterRecord] = []
        with pdfplumber.open(str(pdf_path)) as pdf:
            limit = len(pdf.pages) if max_pages is None else min(max_pages, len(pdf.pages))
            page_texts: list[str] = []
            for i in range(limit):
                page = pdf.pages[i]
                text = page.extract_text() or ""
                page_texts.append(text)

            for i in range(limit):
                text = page_texts[i]
                if not text:
                    continue

                register_name = self._find_register_name(text)
                if not register_name:
                    continue

                offset = self._find_first(text, OFFSET_RE)
                reset_value = self._find_first(text, RESET_VALUE_RE)
                bits = self._extract_bit_fields(text)

                for j in range(i + 1, min(i + 4, limit)):
                    next_text = page_texts[j]
                    if not next_text:
                        continue

                    title_m = REGISTER_TITLE_RE.search(next_text)
                    if title_m:
                        before_title = next_text[: title_m.start()]
                        if before_title.strip():
                            extra_bits = self._extract_bit_fields(before_title)
                            if extra_bits:
                                bits.extend(extra_bits)
                        break

                    extra_bits = self._extract_bit_fields(next_text)
                    if extra_bits:
                        bits.extend(extra_bits)
                    if not offset:
                        offset = self._find_first(next_text, OFFSET_RE)
                    if not reset_value:
                        reset_value = self._find_first(next_text, RESET_VALUE_RE)

                bits = self._dedupe_bits(bits)

                if not bits and not reset_value and not offset:
                    continue

                rec = RegisterRecord(
                    name=register_name,
                    pdf=pdf_path.name,
                    page=i + 1,
                    offset=offset,
                    reset_value=reset_value,
                    description=self._extract_short_description(text, register_name),
                    bits=bits,
                )
                records.append(rec)
        return records

    def _dedupe_bits(self, bits: list[BitField]) -> list[BitField]:
        seen: set[str] = set()
        out: list[BitField] = []
        for b in bits:
            key = f"{b.bits}_{b.name}"
            if key not in seen:
                seen.add(key)
                out.append(b)
        return out

    def _find_register_name(self, text: str) -> str | None:
        m = REGISTER_TITLE_RE.search(text)
        if m:
            return m.group(1)
        for line in text.split("\n")[:10]:
            m = REGISTER_NAME_RE.search(line)
            if m:
                return m.group(1)
        return None

    def _find_first(self, text: str, pattern: re.Pattern) -> str | None:
        m = pattern.search(text)
        return m.group(1) if m else None

    def _extract_bit_fields(self, text: str) -> list[BitField]:
        out: list[BitField] = []
        for line in text.split("\n"):
            line = line.strip()
            m = BIT_FIELD_RE.match(line)
            if m:
                out.append(BitField(bits=m.group(1), name=m.group(2), description=m.group(3)))
        return out

    def _extract_short_description(self, text: str, register_name: str) -> str | None:
        for line in text.split("\n"):
            line = line.strip()
            if register_name in line and "register" in line.lower():
                return line
        return None

    def _persist(self, conn, records: list[RegisterRecord]) -> None:
        now = datetime.now(UTC).isoformat()
        for r in records:
            conn.execute(
                """
                INSERT INTO registers (pdf, page, name, offset, reset_value, description, bits_json, extracted_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (pdf, name) DO UPDATE SET
                    page=excluded.page,
                    offset=excluded.offset,
                    reset_value=excluded.reset_value,
                    description=excluded.description,
                    bits_json=excluded.bits_json,
                    extracted_at=excluded.extracted_at
                """,
                (r.pdf, r.page, r.name, r.offset, r.reset_value, r.description, r.to_json(), now),
            )

    def list_registers(self, name: str | None = None) -> list[dict]:
        conn = get_connection(self.db_path)
        if name:
            rows = conn.execute(
                "SELECT * FROM registers WHERE name = ? ORDER BY pdf, page", (name,)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM registers ORDER BY name").fetchall()
        conn.close()
        return [dict(r) for r in rows]


def main() -> None:
    extractor = RegisterExtractor()
    records = extractor.extract_all()
    print(f"\nExtracted {len(records)} register records")
    for r in records[:20]:
        print(f"  {r.name} ({r.pdf} p.{r.page}): {len(r.bits)} bit-fields")
    if len(records) > 20:
        print(f"  ... and {len(records) - 20} more")


if __name__ == "__main__":
    main()
