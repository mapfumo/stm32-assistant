from __future__ import annotations

import re
from typing import Any

from src.calculators.base import Calculator


class I2cTimingCalculator(Calculator):
    name = "i2c_timing"
    keywords = ["i2c", "twi"]

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        try:
            profile = self._profile(chip)
        except FileNotFoundError:
            return None

        target_khz = kwargs.get("speed_khz")
        if target_khz is None:
            m = re.search(r"(\d+)\s*k?hz", query, re.IGNORECASE)
            if m:
                target_khz = int(m.group(1)) if int(m.group(1)) < 1000 else int(m.group(1)) // 1000
        if target_khz is None:
            for common, label in [(100, "standard"), (400, "fast"), (1000, "fast+")]:
                if label in query.lower():
                    target_khz = common
                    break
        if target_khz is None:
            target_khz = 100

        i2c_family = "v1"
        i2c_cfg = profile["peripherals"]["i2c"][0]
        for p in profile["peripherals"]["i2c"]:
            if p["name"].lower() in query.lower():
                i2c_cfg = p
                break
        i2c_family = i2c_cfg.get("family", "v1")

        apb_clock_mhz = i2c_cfg.get("max_clock_mhz", profile["max_sysclk_mhz"])
        apb_clock_hz = int(apb_clock_mhz * 1_000_000)

        if i2c_family == "v2":
            return self._calc_v2(i2c_cfg["name"], apb_clock_hz, target_khz)
        return self._calc_v1(i2c_cfg["name"], apb_clock_hz, target_khz)

    def _calc_v1(self, name: str, apb_clock_hz: int, target_khz: int) -> dict[str, Any]:
        target_hz = target_khz * 1000
        if target_khz <= 100:
            duty = 0
            ccr = max(1, apb_clock_hz // (2 * target_hz))
        else:
            duty = 1
            ccr = max(1, apb_clock_hz // (3 * target_hz))

        actual_hz = apb_clock_hz / (2 * ccr) if duty == 0 else apb_clock_hz / (3 * ccr)
        trise = apb_clock_hz // 1_000_000 + 1

        return {
            "peripheral": name,
            "family": "v1",
            "apb_clock_hz": apb_clock_hz,
            "target_khz": target_khz,
            "ccr": ccr,
            "duty": "fast" if duty else "standard",
            "trise": trise,
            "actual_hz": round(actual_hz),
            "error_pct": round(((actual_hz - target_hz) / target_hz) * 100, 3),
        }

    def _calc_v2(self, name: str, apb_clock_hz: int, target_khz: int) -> dict[str, Any] | None:
        target_hz = target_khz * 1000
        t_i2c_ns = 1_000_000_000 / target_hz
        t_sync_ns = 250
        presc_max = 15

        best: dict[str, Any] | None = None
        for presc in range(presc_max + 1):
            t_presc_ns = (presc + 1) * 250
            if t_presc_ns > t_i2c_ns:
                continue
            scldel = max(0, int((t_sync_ns / t_presc_ns) - 1))
            sdadel = max(0, int((t_sync_ns / t_presc_ns) - 1))
            scl_low = max(1, int((t_i2c_ns * 0.5 / t_presc_ns) - 1))
            scl_high = max(1, int((t_i2c_ns * 0.5 / t_presc_ns) - 1))
            actual_period = (scl_low + scl_high + 2) * t_presc_ns
            actual_hz = 1_000_000_000 / actual_period
            error = abs((actual_hz - target_hz) / target_hz * 100)
            if best is None or error < best["error_pct"]:
                best = {
                    "peripheral": name,
                    "family": "v2",
                    "apb_clock_hz": apb_clock_hz,
                    "target_khz": target_khz,
                    "presc": presc,
                    "scldel": scldel,
                    "sdadel": sdadel,
                    "scl_low": scl_low,
                    "scl_high": scl_high,
                    "timingr": (presc << 28)
                    | (scldel << 20)
                    | (sdadel << 16)
                    | (scl_low << 8)
                    | scl_high,
                    "actual_hz": round(actual_hz),
                    "error_pct": float(round(error, 3)),
                }
        return best
