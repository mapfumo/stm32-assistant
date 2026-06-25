from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from src.config import BUNDLED_DATA_DIR, settings


@lru_cache(maxsize=16)
def load_profile(part: str) -> dict[str, Any]:
    path = settings.profiles_dir / f"{part}.json"
    if not path.exists():
        path = BUNDLED_DATA_DIR / "profiles" / f"{part}.json"
    if not path.exists():
        raise FileNotFoundError(f"No profile found for chip: {part}")
    return json.loads(path.read_text())


def list_profiles() -> list[str]:
    paths = [settings.profiles_dir, BUNDLED_DATA_DIR / "profiles"]
    return sorted(
        {profile.stem for path in paths if path.exists() for profile in path.glob("*.json")}
    )


def manual_pdf_for(part: str) -> str | None:
    try:
        profile = load_profile(part)
        return profile.get("manual_pdf")
    except FileNotFoundError:
        return None


def rust_config_for(part: str) -> dict[str, Any] | None:
    try:
        profile = load_profile(part)
    except FileNotFoundError:
        return None
    rust = profile.get("rust")
    return rust if isinstance(rust, dict) else None


def rust_setup_for(part: str, framework_name: str) -> str:
    config = rust_config_for(part)
    if config is None:
        return ""
    framework = config[framework_name]
    features = ", ".join(f'"{feature}"' for feature in framework["features"])
    dependency = (
        f'{framework["crate"]} = {{ version = "{framework["version"]}", features = [{features}] }}'
    )
    lines = [
        f"Target device: {config['device']}",
        f"Rust target: {config['target']}",
        f"Cargo.toml: {dependency}",
    ]
    assumption = config.get("assumption")
    if assumption:
        lines.append(f"Assumption: {assumption}")
    return "\n".join(lines)
