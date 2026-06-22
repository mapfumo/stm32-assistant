from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="STM32_ASSISTANT_",
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_backend: Literal["ollama", "lmstudio"] = "ollama"
    ollama_base_url: str = "http://localhost:11434/v1"
    lmstudio_base_url: str = "http://localhost:1234/v1"
    llm_model: str = "qwen2.5-coder:14b-instruct"
    embed_model: str = "nomic-embed-text"
    embed_base_url: str = "http://localhost:11434"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 4096
    llm_timeout_seconds: int = 120

    data_dir: Path = Field(default=PROJECT_ROOT / "data")
    pdfs_dir: Path = Field(default=PROJECT_ROOT / "data" / "pdfs")
    profiles_dir: Path = Field(default=PROJECT_ROOT / "data" / "profiles")
    db_path: Path = Field(default=PROJECT_ROOT / "data" / "index.db")

    chunk_size: int = 512
    chunk_overlap: int = 64
    retrieval_top_k: int = 5

    @property
    def base_url(self) -> str:
        return self.ollama_base_url if self.llm_backend == "ollama" else self.lmstudio_base_url

    def ensure_dirs(self) -> None:
        for p in (self.data_dir, self.pdfs_dir, self.profiles_dir):
            p.mkdir(parents=True, exist_ok=True)


settings = Settings()
