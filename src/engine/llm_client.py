from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Literal

import httpx

from src.config import settings


class LLMClient:
    def __init__(
        self,
        base_url: str | None = None,
        backend: Literal["ollama", "lmstudio"] | None = None,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: int | None = None,
    ) -> None:
        self.backend = backend or settings.llm_backend
        backend_url = (
            settings.ollama_base_url if self.backend == "ollama" else settings.lmstudio_base_url
        )
        self.base_url = base_url or backend_url
        self.model = model or settings.llm_model
        self.temperature = temperature if temperature is not None else settings.llm_temperature
        self.max_tokens = max_tokens or settings.llm_max_tokens
        self.timeout = timeout or settings.llm_timeout_seconds

    def chat(self, prompt: str, system: str | None = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }

        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}/chat/completions", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]

    def chat_stream(self, prompt: str, system: str | None = None) -> Iterator[str]:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": True,
        }

        with (
            httpx.Client(timeout=self.timeout) as client,
            client.stream("POST", f"{self.base_url}/chat/completions", json=payload) as resp,
        ):
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                chunk = line[6:]
                if chunk.strip() == "[DONE]":
                    break
                try:
                    data = json.loads(chunk)
                    delta = data["choices"][0].get("delta", {}).get("content", "")
                    if delta:
                        yield delta
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue

    def health(self) -> bool:
        try:
            with httpx.Client(timeout=5) as client:
                resp = client.get(f"{self.base_url}/models")
                return resp.status_code == 200
        except Exception:
            return False


class MockLLMClient:
    def __init__(self, response: str = "{}") -> None:
        self.response = response
        self.backend = "mock"
        self.model = "mock"
        self.base_url = "mock://local"
        self.temperature = 0.0
        self.max_tokens = 0
        self.timeout = 0

    def chat(self, prompt: str, system: str | None = None) -> str:
        return self.response

    def chat_stream(self, prompt: str, system: str | None = None) -> Iterator[str]:
        yield self.response

    def health(self) -> bool:
        return True
