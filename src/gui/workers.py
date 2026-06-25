from __future__ import annotations

import json
import re
import time

import httpx
from PySide6.QtCore import QThread, Signal

from src.profiles import rust_setup_for


class QueryWorker(QThread):
    response_ready = Signal(dict)
    error_occurred = Signal(str)
    status_update = Signal(str)

    def __init__(
        self,
        api_url: str,
        chip_part: str,
        query: str,
        language: str = "C",
        rust_framework: str | None = None,
        backend: str | None = None,
        model: str | None = None,
        conversation: list[dict] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.api_url = api_url.rstrip("/")
        self.chip_part = chip_part
        self.query = query
        self.language = language
        self.rust_framework = rust_framework
        self.backend = backend
        self.model = model
        self.conversation = conversation or []

    def run(self) -> None:
        try:
            self.status_update.emit("Sending query to API...")
            with httpx.Client(timeout=120.0) as client:
                resp = client.post(
                    f"{self.api_url}/api/query",
                    json={
                        "chip_part": self.chip_part,
                        "query": self.query,
                        "language": self.language,
                        "rust_framework": self.rust_framework,
                        "backend": self.backend,
                        "model": self.model,
                        "conversation": self.conversation,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                self.status_update.emit("Response received.")
                self.response_ready.emit(data)
        except httpx.HTTPStatusError as e:
            self.error_occurred.emit(f"HTTP {e.response.status_code}: {e.response.text}")
        except httpx.ConnectError:
            self.error_occurred.emit(
                f"Cannot connect to API at {self.api_url}. Is the server running?"
            )
        except Exception as e:
            self.error_occurred.emit(f"Error: {e}")


class StreamingQueryWorker(QThread):
    chunk_ready = Signal(str)
    calculator_ready = Signal(dict)
    response_ready = Signal(dict)
    error_occurred = Signal(str)
    status_update = Signal(str)
    stats_ready = Signal(dict)

    def __init__(
        self,
        api_url: str,
        chip_part: str,
        query: str,
        language: str = "C",
        rust_framework: str | None = None,
        backend: str | None = None,
        model: str | None = None,
        conversation: list[dict] | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.api_url = api_url.rstrip("/")
        self.chip_part = chip_part
        self.query = query
        self.language = language
        self.rust_framework = rust_framework
        self.backend = backend
        self.model = model
        self.conversation = conversation or []

    def run(self) -> None:
        accumulated = ""
        chunk_count = 0
        start_time = time.perf_counter()

        try:
            self.status_update.emit("Connecting to API...")
            with (
                httpx.Client(timeout=180.0) as client,
                client.stream(
                    "POST",
                    f"{self.api_url}/api/query/stream",
                    json={
                        "chip_part": self.chip_part,
                        "query": self.query,
                        "language": self.language,
                        "rust_framework": self.rust_framework,
                        "backend": self.backend,
                        "model": self.model,
                        "conversation": self.conversation,
                    },
                ) as resp,
            ):
                resp.raise_for_status()
                self.status_update.emit("Generating response...")

                for line in resp.iter_lines():
                    if not line or not line.startswith("data: "):
                        continue
                    try:
                        data = json.loads(line[6:])
                    except json.JSONDecodeError:
                        continue

                    if "calculator" in data:
                        self.calculator_ready.emit(data["calculator"])
                    elif "chunk" in data:
                        accumulated += data["chunk"]
                        chunk_count += 1
                        self.chunk_ready.emit(data["chunk"])
                    elif data.get("done"):
                        break
                    elif "error" in data:
                        self.error_occurred.emit(data["error"])
                        return

            end_time = time.perf_counter()
            total_time = end_time - start_time

            tok_per_sec = chunk_count / total_time if total_time > 0 else 0

            result = self._parse_accumulated(accumulated)
            self.status_update.emit("Response received.")
            self.response_ready.emit(result)

            self.stats_ready.emit(
                {
                    "total_time_s": round(total_time, 2),
                    "tokens": chunk_count,
                    "tok_per_sec": round(tok_per_sec, 1),
                }
            )

        except httpx.ConnectError:
            self.error_occurred.emit(
                f"Cannot connect to API at {self.api_url}. Is the server running?"
            )
        except Exception as e:
            self.error_occurred.emit(f"Error: {e}")

    def _parse_accumulated(self, raw: str) -> dict:
        raw = raw.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return self._validate(data)
        except json.JSONDecodeError:
            pass

        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                data = json.loads(raw[start : end + 1])
                if isinstance(data, dict):
                    return self._validate(data)
            except json.JSONDecodeError:
                pass

        return {
            "hal": "",
            "ll": "",
            "register": raw[:2000],
            "expert_pillars": {
                "side_effect": "N/A",
                "resource_cost": "N/A",
                "verification": "N/A",
            },
            "pedagogy": "The AI failed to return a valid JSON object.",
            "calculator_output": None,
        }

    def _validate(self, data: dict) -> dict:
        pillars = data.get("expert_pillars", {})
        if not isinstance(pillars, dict):
            pillars = {}
        pedagogy = data.get("pedagogy", "")
        if self.language == "Rust":
            setup = rust_setup_for(self.chip_part, self.rust_framework or "hal")
            if setup and not pedagogy.startswith("Rust setup:\n"):
                pedagogy = f"Rust setup:\n{setup}\n\n{pedagogy}"
        return {
            "hal": data.get("hal", ""),
            "ll": data.get("ll", ""),
            "register": data.get("register", ""),
            "expert_pillars": {
                "side_effect": pillars.get("side_effect", "N/A"),
                "resource_cost": pillars.get("resource_cost", "N/A"),
                "verification": pillars.get("verification", "N/A"),
            },
            "pedagogy": pedagogy,
            "calculator_output": None,
        }
