from __future__ import annotations

import httpx
from PySide6.QtCore import QThread, Signal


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
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.api_url = api_url.rstrip("/")
        self.chip_part = chip_part
        self.query = query
        self.language = language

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
