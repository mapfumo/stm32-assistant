from __future__ import annotations

import abc
import re
from typing import Any

from src.profiles import load_profile


class Calculator(abc.ABC):
    name: str = ""
    keywords: list[str] = []

    @abc.abstractmethod
    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None: ...

    def handles(self, query: str) -> bool:
        q = query.lower()
        return any(kw in q for kw in self.keywords)

    def _profile(self, chip: str) -> dict[str, Any]:
        return load_profile(chip)


class CalculatorRegistry:
    def __init__(self) -> None:
        self._calculators: list[Calculator] = []

    def register(self, calc: Calculator) -> None:
        self._calculators.append(calc)

    def find_for_query(self, query: str) -> list[Calculator]:
        return [c for c in self._calculators if c.handles(query)]

    def calculate(self, chip: str, query: str, **kwargs: Any) -> dict[str, Any] | None:
        for calc in self.find_for_query(query):
            try:
                result = calc.calculate(chip, query, **kwargs)
                if result:
                    return {"calculator": calc.name, **result}
            except FileNotFoundError:
                continue
            except Exception as e:
                print(f"[warn] calculator {calc.name} failed: {e}")
                continue
        return None


def extract_number(query: str, pattern: str = r"(\d+(?:\.\d+)?)\s*mhz") -> float | None:
    m = re.search(pattern, query, re.IGNORECASE)
    return float(m.group(1)) if m else None
