from __future__ import annotations

import re
from typing import Any

from src.calculators.base import Calculator

REGISTER_ACCESS_RE = re.compile(r"([A-Za-z]+\d*)->([A-Za-z_]+)", re.IGNORECASE)
BIT_RANGE_RE = re.compile(r"bits?\s+(\d{1,2})(?:\s*[-:to]+\s*(\d{1,2}))?", re.IGNORECASE)
SET_VALUE_RE = re.compile(r"to\s+(0b[01]+|0x[0-9a-fA-F]+|\d+)", re.IGNORECASE)
REGISTER_NAME_RE = re.compile(r"\b([A-Z][A-Z0-9]+_[A-Z0-9_]+)\b")


class BitMaskCalculator(Calculator):
    name = "bit_mask"
    keywords = [
        "set bit",
        "clear bit",
        "toggle bit",
        "bit mask",
        "bitwise",
        "bit field",
        "set bits",
        "clear bits",
        "toggle bits",
        "shift",
        "mask",
    ]

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        q_lower = query.lower()

        operation = self._detect_operation(q_lower)
        if operation is None:
            return None

        bit_range = self._extract_bit_range(query)
        if bit_range is None:
            return None

        bit_start, bit_end = bit_range
        num_bits = bit_end - bit_start + 1

        reg_access = self._extract_register_access(query)
        reg_name = self._extract_register_name(query)

        mask = ((1 << num_bits) - 1) << bit_start
        mask_hex = f"0x{mask:X}"

        value = self._extract_set_value(query)
        value_shifted = None
        value_expr = None

        if value is not None and operation == "set":
            value_shifted = value << bit_start
            value_expr = f"0x{value_shifted:X}"

        code = self._generate_code(
            operation, reg_access, reg_name, bit_start, bit_end, num_bits, value
        )

        fields = {
            "operation": operation,
            "bit_start": bit_start,
            "bit_end": bit_end,
            "num_bits": num_bits,
            "mask": mask_hex,
            "mask_binary": format(mask, f"0{bit_end + 1}b"),
        }

        if value is not None:
            fields["value"] = f"0b{value:0{num_bits}b}"
            fields["value_shifted"] = value_expr

        fields["c_expression"] = code["expression"]
        fields["c_statement"] = code["statement"]

        return fields

    def _detect_operation(self, q_lower: str) -> str | None:
        if "clear" in q_lower:
            return "clear"
        if "toggle" in q_lower:
            return "toggle"
        if "set" in q_lower:
            return "set"
        return None

    def _extract_bit_range(self, query: str) -> tuple[int, int] | None:
        m = BIT_RANGE_RE.search(query)
        if not m:
            return None
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else start
        if start > end:
            start, end = end, start
        if end > 31:
            return None
        return (start, end)

    def _extract_register_access(self, query: str) -> str | None:
        m = REGISTER_ACCESS_RE.search(query)
        if m:
            return f"{m.group(1)}->{m.group(2)}"
        return None

    def _extract_register_name(self, query: str) -> str | None:
        m = REGISTER_NAME_RE.search(query)
        return m.group(1) if m else None

    def _extract_set_value(self, query: str) -> int | None:
        m = SET_VALUE_RE.search(query)
        if not m:
            return None
        val_str = m.group(1)
        if val_str.startswith("0b"):
            return int(val_str, 2)
        elif val_str.startswith("0x"):
            return int(val_str, 16)
        return int(val_str)

    def _generate_code(
        self,
        operation: str,
        reg_access: str | None,
        reg_name: str | None,
        bit_start: int,
        bit_end: int,
        num_bits: int,
        value: int | None,
    ) -> dict[str, str]:
        target = reg_access or (reg_name if reg_name else "REG->FIELD")
        mask_expr = (
            f"(0x{(1 << num_bits) - 1:X}U << {bit_start})"
            if num_bits > 1
            else f"(1U << {bit_start})"
        )

        if operation == "set":
            if value is not None:
                val_expr = f"0x{value:X}U" if value > 0xF else f"{value}U"
                expr = f"({target} & ~{mask_expr}) | ({val_expr} << {bit_start})"
                stmt = f"{target} = ({target} & ~{mask_expr}) | ({val_expr} << {bit_start});"
            else:
                expr = f"{target} | {mask_expr}"
                stmt = f"{target} |= {mask_expr};"
        elif operation == "clear":
            expr = f"{target} & ~{mask_expr}"
            stmt = f"{target} &= ~{mask_expr};"
        elif operation == "toggle":
            expr = f"{target} ^ {mask_expr}"
            stmt = f"{target} ^= {mask_expr};"
        else:
            expr = mask_expr
            stmt = f"{target} |= {mask_expr};"

        return {"expression": expr, "statement": stmt}
