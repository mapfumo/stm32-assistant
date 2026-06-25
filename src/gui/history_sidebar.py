from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.config import settings
from src.gui.theme import DARK_THEME_QSS

MAX_HISTORY = 50


class QueryHistory:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (settings.data_dir / "query_history.json")
        self._entries: list[dict] = []
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                self._entries = json.loads(self.path.read_text())
            except (json.JSONDecodeError, ValueError):
                self._entries = []

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._entries, indent=2, ensure_ascii=False))

    def add(
        self,
        query: str,
        chip: str,
        language: str = "C",
        rust_framework: str | None = None,
    ) -> None:
        entry = {
            "query": query,
            "chip": chip,
            "language": language,
            "rust_framework": rust_framework,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "starred": False,
        }
        for existing in self._entries:
            if (
                existing["query"] == query
                and existing["chip"] == chip
                and existing.get("language", "C") == language
                and existing.get("rust_framework") == rust_framework
            ):
                existing["timestamp"] = entry["timestamp"]
                self._save()
                return
        self._entries.insert(0, entry)
        if len(self._entries) > MAX_HISTORY:
            self._entries = self._entries[:MAX_HISTORY]
        self._save()

    def toggle_star(self, index: int) -> None:
        if 0 <= index < len(self._entries):
            self._entries[index]["starred"] = not self._entries[index]["starred"]
            self._save()

    def get_entries(self) -> list[dict]:
        starred = [e for e in self._entries if e.get("starred")]
        normal = [e for e in self._entries if not e.get("starred")]
        return starred + normal

    def clear(self) -> None:
        self._entries = []
        self._save()


class HistorySidebar(QWidget):
    query_selected = Signal(str, str, str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.history = QueryHistory()
        self.setFixedWidth(240)
        self.setStyleSheet(DARK_THEME_QSS)
        self._init_ui()
        self.refresh()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        header = QLabel("History")
        header.setObjectName("section_label")
        layout.addWidget(header)

        self.list_widget = QListWidget()
        self.list_widget.setStyleSheet(
            """
            QListWidget {
                background: #181825;
                border: 1px solid #313244;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                color: #cdd6f4;
                padding: 6px 8px;
                border-bottom: 1px solid #313244;
            }
            QListWidget::item:selected {
                background: #313244;
                color: #89b4fa;
            }
            QListWidget::item:hover {
                background: #313244;
            }
            """
        )
        self.list_widget.itemDoubleClicked.connect(self._on_item_clicked)
        layout.addWidget(self.list_widget)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(4)

        star_btn = QPushButton("★")
        star_btn.setToolTip("Star/Unstar selected")
        star_btn.setFixedWidth(32)
        star_btn.clicked.connect(self._on_star)
        btn_layout.addWidget(star_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("quit_button")
        clear_btn.clicked.connect(self._on_clear)
        btn_layout.addWidget(clear_btn)

        layout.addLayout(btn_layout)

    def add_entry(
        self,
        query: str,
        chip: str,
        language: str = "C",
        rust_framework: str | None = None,
    ) -> None:
        self.history.add(query, chip, language, rust_framework)
        self.refresh()

    def refresh(self) -> None:
        self.list_widget.clear()
        for entry in self.history.get_entries():
            star = "★ " if entry.get("starred") else "  "
            chip = entry.get("chip", "?")
            language = entry.get("language", "C")
            framework = entry.get("rust_framework")
            mode = f"{language}/{framework}" if language == "Rust" and framework else language
            query = entry.get("query", "")[:40]
            ts = entry.get("timestamp", "")[:10]
            text = f"{star}[{chip} · {mode}] {query}\n    {ts}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.list_widget.addItem(item)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        entry = item.data(Qt.ItemDataRole.UserRole)
        if entry:
            self.query_selected.emit(
                entry.get("query", ""),
                entry.get("chip", ""),
                entry.get("language", "C"),
                entry.get("rust_framework"),
            )

    def _on_star(self) -> None:
        row = self.list_widget.currentRow()
        if row >= 0:
            entries = self.history.get_entries()
            if row < len(entries):
                actual_index = self.history._entries.index(entries[row])
                self.history.toggle_star(actual_index)
                self.refresh()

    def _on_clear(self) -> None:
        self.history.clear()
        self.refresh()
