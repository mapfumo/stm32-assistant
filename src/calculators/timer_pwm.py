from __future__ import annotations

import re
from typing import Any

from src.calculators.base import Calculator


class TimerPwmCalculator(Calculator):
    name = "timer_pwm"
    keywords = [
        "pwm",
        "timer",
        "tim1",
        "tim2",
        "tim3",
        "tim4",
        "tim5",
        "tim8",
        "duty cycle",
        "pwm frequency",
    ]

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        try:
            profile = self._profile(chip)
        except FileNotFoundError:
            return None

        timer_cfg = profile["peripherals"]["timer"][0]
        for p in profile["peripherals"]["timer"]:
            if p["name"].lower() in query.lower():
                timer_cfg = p
                break

        target_hz = kwargs.get("frequency_hz")
        if target_hz is None:
            m = re.search(r"(\d+(?:\.\d+)?)\s*(hz|khz|mhz)", query, re.IGNORECASE)
            if m:
                val = float(m.group(1))
                unit = m.group(2).lower()
                target_hz = val * (1 if unit == "hz" else 1000 if unit == "khz" else 1_000_000)
        if target_hz is None:
            return None

        duty_pct = kwargs.get("duty_pct")
        if duty_pct is None:
            m = re.search(r"(\d+(?:\.\d+)?)\s*%\s*duty", query, re.IGNORECASE)
            if m:
                duty_pct = float(m.group(1))
            else:
                m = re.search(r"duty\s*(\d+(?:\.\d+)?)\s*%", query, re.IGNORECASE)
                if m:
                    duty_pct = float(m.group(1))
        if duty_pct is None:
            duty_pct = 50.0

        timer_clock_hz = int(timer_cfg["max_clock_mhz"] * 1_000_000)

        best = None
        for presc in range(0, 65536):
            timer_clk_after_presc = timer_clock_hz / (presc + 1)
            arr = int(timer_clk_after_presc / target_hz) - 1
            if 0 <= arr <= 65535:
                actual_freq = timer_clk_after_presc / (arr + 1)
                error = abs((actual_freq - target_hz) / target_hz * 100)
                if best is None or error < best["error_pct"]:
                    ccr = max(0, int((arr + 1) * duty_pct / 100))
                    best = {
                        "peripheral": timer_cfg["name"],
                        "timer_clock_hz": timer_clock_hz,
                        "target_hz": int(target_hz),
                        "duty_pct": duty_pct,
                        "psc": presc,
                        "arr": arr,
                        "ccr": ccr,
                        "actual_freq_hz": round(actual_freq, 2),
                        "error_pct": round(error, 4),
                    }
                if error < 0.01:
                    break
            if timer_clock_hz / (presc + 1) < target_hz:
                break
        return best
