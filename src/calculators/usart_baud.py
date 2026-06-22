from __future__ import annotations

import re
from typing import Any

from src.calculators.base import Calculator


class UsartBaudCalculator(Calculator):
    name = "usart_baud"
    keywords = ["baud", "usart", "uart"]

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        try:
            profile = self._profile(chip)
        except FileNotFoundError:
            return None

        target_baud = kwargs.get("baud")
        if target_baud is None:
            m = re.search(r"baud\s*:?\s*(\d+)", query, re.IGNORECASE)
            if m:
                target_baud = int(m.group(1))
        if target_baud is None:
            for common in [115200, 9600, 38400, 57600, 230400, 460800, 921600]:
                if str(common) in query:
                    target_baud = common
                    break
        if target_baud is None:
            target_baud = 115200

        peripheral_name = kwargs.get("peripheral")
        if peripheral_name is None:
            for p in profile["peripherals"]["usart"]:
                if p["name"].lower() in query.lower():
                    peripheral_name = p["name"]
                    break
        if peripheral_name is None:
            peripheral_name = profile["peripherals"]["usart"][0]["name"]

        usart_cfg = next(
            (p for p in profile["peripherals"]["usart"] if p["name"] == peripheral_name), None
        )
        if not usart_cfg:
            return None

        apb_clock_hz = usart_cfg["max_clock_mhz"] * 1_000_000

        brr_16 = round(apb_clock_hz / target_baud)
        actual_16 = apb_clock_hz / brr_16 if brr_16 > 0 else 0
        error_16 = ((actual_16 - target_baud) / target_baud) * 100 if target_baud > 0 else 0

        brr_8 = round(2 * apb_clock_hz / target_baud)
        actual_8 = (2 * apb_clock_hz) / brr_8 if brr_8 > 0 else 0
        error_8 = ((actual_8 - target_baud) / target_baud) * 100 if target_baud > 0 else 0

        use_oversample_16 = abs(error_16) <= abs(error_8)
        brr = brr_16 if use_oversample_16 else brr_8 // 2
        actual = actual_16 if use_oversample_16 else actual_8
        error = error_16 if use_oversample_16 else error_8

        return {
            "peripheral": peripheral_name,
            "apb_clock_hz": int(apb_clock_hz),
            "apb_clock_mhz": usart_cfg["max_clock_mhz"],
            "target_baud": target_baud,
            "oversampling": 16 if use_oversample_16 else 8,
            "brr": brr,
            "actual_baud": round(actual, 2),
            "error_pct": round(error, 3),
        }
