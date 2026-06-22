from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from src.config import settings


@lru_cache(maxsize=16)
def load_profile(part: str) -> dict[str, Any]:
    path = settings.profiles_dir / f"{part}.json"
    if not path.exists():
        raise FileNotFoundError(f"No profile found for chip: {part}")
    return json.loads(path.read_text())


def list_profiles() -> list[str]:
    if not settings.profiles_dir.exists():
        return []
    return sorted(p.stem for p in settings.profiles_dir.glob("*.json"))


def manual_pdf_for(part: str) -> str | None:
    try:
        profile = load_profile(part)
        return profile.get("manual_pdf")
    except FileNotFoundError:
        return None
