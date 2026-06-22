from __future__ import annotations

from typing import Any

from src.calculators.base import Calculator, extract_number


class ClockPllCalculator(Calculator):
    name = "clock_pll"
    keywords = ["clock", "pll", "mhz", "hse", "hsi", "frequency", "sysclk"]

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        try:
            profile = self._profile(chip)
        except FileNotFoundError:
            return None

        target_mhz = kwargs.get("target_mhz") or extract_number(query, r"(\d+(?:\.\d+)?)\s*mhz")
        hse_mhz = kwargs.get("hse_mhz") or extract_number(query, r"hse\s+(\d+(?:\.\d+)?)\s*mhz")
        if hse_mhz is None:
            hse_mhz = profile.get("hse_default_mhz", 8.0)
        if target_mhz is None:
            return None

        max_sysclk = profile["max_sysclk_mhz"]
        if target_mhz > max_sysclk:
            target_mhz = float(max_sysclk)

        pll_cfg = profile["pll"]
        m_range = pll_cfg["m_range"]
        n_range = pll_cfg["n_range"]
        p_values = pll_cfg["p_values"]
        vco_min = profile["vco"]["min_mhz"]
        vco_max = profile["vco"]["max_mhz"]
        vco_input_rec = profile["vco_input"].get("recommended_mhz", 2)

        m = max(m_range[0], round(hse_mhz / vco_input_rec))
        if m > m_range[1]:
            m = m_range[1]

        for p in p_values:
            vco = target_mhz * p
            if not (vco_min <= vco <= vco_max):
                continue
            n = vco / (hse_mhz / m)
            if not n.is_integer():
                continue
            n_int = int(n)
            if not (n_range[0] <= n_int <= n_range[1]):
                continue

            latency = self._flash_latency(profile, target_mhz)
            return {
                "target_mhz": target_mhz,
                "hse_mhz": hse_mhz,
                "m": m,
                "n": n_int,
                "p": p,
                "vco_mhz": vco,
                "latency_ws": latency,
            }
        return None

    def _flash_latency(self, profile: dict, target_mhz: float) -> int:
        for entry in profile["flash_latency_table"]:
            if target_mhz <= entry["max_sysclk_mhz"]:
                return entry["latency_ws"]
        return profile["flash_latency_table"][-1]["latency_ws"]
