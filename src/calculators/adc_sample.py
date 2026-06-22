from __future__ import annotations

import re
from typing import Any

from src.calculators.base import Calculator


class AdcSampleCalculator(Calculator):
    name = "adc_sample"
    keywords = ["adc", "sample time", "sampling", "conversion time"]

    SAMPLE_TIME_MAP_V1 = {
        3: 0b000,
        15: 0b001,
        28: 0b010,
        56: 0b011,
        84: 0b100,
        112: 0b101,
        144: 0b110,
        480: 0b111,
    }

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        try:
            profile = self._profile(chip)
        except FileNotFoundError:
            return None

        adc_cfg = profile["peripherals"]["adc"][0]
        for p in profile["peripherals"]["adc"]:
            if p["name"].lower() in query.lower():
                adc_cfg = p
                break

        resolution = kwargs.get("resolution")
        if resolution is None:
            m = re.search(r"(\d+)\s*bit", query, re.IGNORECASE)
            if m:
                resolution = int(m.group(1))
        if resolution is None:
            resolution = adc_cfg.get("bits", 12)

        sample_cycles = kwargs.get("sample_cycles")
        if sample_cycles is None:
            m = re.search(r"(\d+)\s*cycles?", query, re.IGNORECASE)
            if m:
                sample_cycles = int(m.group(1))
        if sample_cycles is None:
            sample_cycles = 15

        max_ksps = adc_cfg.get("max_ksps", 2400)
        adc_clock_mhz = max_ksps / 1000 * resolution
        conversion_cycles = sample_cycles + resolution
        total_time_us = conversion_cycles / adc_clock_mhz if adc_clock_mhz > 0 else 0
        sample_rate_ksps = 1000 / total_time_us if total_time_us > 0 else 0

        smpr_bits = self.SAMPLE_TIME_MAP_V1.get(sample_cycles, 0b001)

        return {
            "peripheral": adc_cfg["name"],
            "resolution_bits": resolution,
            "sample_cycles": sample_cycles,
            "conversion_cycles": conversion_cycles,
            "adc_clock_mhz": round(adc_clock_mhz, 2),
            "total_time_us": round(total_time_us, 4),
            "sample_rate_ksps": round(sample_rate_ksps, 1),
            "smpr_bits": smpr_bits,
        }
