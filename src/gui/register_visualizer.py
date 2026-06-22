from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.parser.db import get_connection

FIELD_COLORS = [
    "#89b4fa",
    "#a6e3a1",
    "#fab387",
    "#f9e2af",
    "#cba6f7",
    "#f38ba8",
    "#94e2d5",
    "#74c7ec",
    "#eba0ac",
    "#f5c2e7",
]


class BitFieldCell(QWidget):
    def __init__(self, bit_num: int, field_name: str, color: str, width: int = 28, parent=None):
        super().__init__(parent)
        self.setFixedSize(width, 50)
        self.color = color
        self.bit_num = bit_num
        self.field_name = field_name

        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)

        bit_label = QLabel(str(bit_num))
        bit_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bit_label.setStyleSheet(
            f"background: {color}; color: #1e1e2e;"
            f"font-size: 9px; font-weight: bold; border-radius: 2px;"
        )
        bit_label.setFixedHeight(16)
        layout.addWidget(bit_label)

        name_label = QLabel(field_name[:4] if field_name else "")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_label.setStyleSheet(
            f"background: {color}; color: #1e1e2e;font-size: 7px; border-radius: 2px;"
        )
        name_label.setWordWrap(True)
        layout.addWidget(name_label)

        self.setStyleSheet(f"background: {color}; border-radius: 2px; margin: 1px;")


class RegisterVisualizer(QDialog):
    def __init__(self, register_name: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Register: {register_name}")
        self.setMinimumWidth(1000)
        self.setMinimumHeight(400)
        self._register_name = register_name
        self._register_data = None
        self._load_register()
        self._init_ui()

    _register_data: dict | None = None

    def _load_register(self) -> None:
        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT name, pdf, page, offset, reset_value, description, bits_json FROM registers WHERE name LIKE ?",
                (f"%{self._register_name}%",),
            ).fetchall()
            if rows:
                row = rows[0]
                bits = json.loads(row["bits_json"]) if row["bits_json"] else []
                self._register_data = {
                    "name": row["name"],
                    "pdf": row["pdf"],
                    "page": row["page"],
                    "offset": row["offset"],
                    "reset_value": row["reset_value"],
                    "description": row["description"],
                    "bits": bits,
                }
        finally:
            conn.close()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        if not self._register_data:
            label = QLabel(f"Register '{self._register_name}' not found in database.")
            label.setStyleSheet("color: #f38ba8; font-size: 14px;")
            layout.addWidget(label)
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(self.accept)
            layout.addWidget(close_btn)
            return

        rd = self._register_data
        header = QLabel(f"<b style='font-size:18px;color:#89b4fa;'>{rd['name']}</b>")
        layout.addWidget(header)

        info_parts = []
        if rd.get("offset"):
            info_parts.append(f"Offset: <span style='color:#fab387;'>{rd['offset']}</span>")
        if rd.get("reset_value"):
            info_parts.append(f"Reset: <span style='color:#fab387;'>{rd['reset_value']}</span>")
        info_parts.append(f"Page: <span style='color:#a6adc8;'>{rd['page']}</span>")
        info_parts.append(f"Source: <span style='color:#a6adc8;'>{rd['pdf'][:40]}</span>")
        info_label = QLabel("  |  ".join(info_parts))
        info_label.setStyleSheet("color: #cdd6f4; font-size: 12px; padding: 4px 0px;")
        layout.addWidget(info_label)

        if rd.get("description"):
            desc_label = QLabel(rd["description"])
            desc_label.setStyleSheet("color: #6c7086; font-size: 11px; font-style: italic;")
            desc_label.setWordWrap(True)
            layout.addWidget(desc_label)

        layout.addWidget(self._build_bit_grid(rd["bits"]))

        layout.addWidget(self._build_field_legend(rd["bits"]))

        close_btn = QPushButton("Close")
        close_btn.setObjectName("quit_button")
        close_btn.setFixedWidth(100)
        close_btn.clicked.connect(self.accept)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _build_bit_grid(self, bits: list[dict]) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(120)
        scroll.setMaximumHeight(140)

        container = QWidget()
        container.setStyleSheet("background: #181825;")
        grid_layout = QHBoxLayout(container)
        grid_layout.setContentsMargins(4, 4, 4, 4)
        grid_layout.setSpacing(0)
        grid_layout.addStretch()

        field_map = self._build_field_map(bits)

        for bit_num in range(31, -1, -1):
            field = field_map.get(bit_num)
            if field:
                color_idx = field.get("_color_idx", 0)
                color = FIELD_COLORS[color_idx % len(FIELD_COLORS)]
            else:
                color = "#313244"

            name = field.get("name", "Res.") if field else ""
            cell = BitFieldCell(bit_num, name, color)
            grid_layout.addWidget(cell)

        grid_layout.addStretch()
        scroll.setWidget(container)
        return scroll

    def _build_field_map(self, bits: list[dict]) -> dict[int, dict]:
        field_map: dict[int, dict] = {}
        color_idx = 0
        for bit_field in bits:
            bit_str = bit_field.get("bits", "")
            start, end = self._parse_bit_range(bit_str)
            if start is None or end is None:
                continue
            for b in range(start, end + 1):
                field_map[b] = {
                    "name": bit_field.get("name", ""),
                    "description": bit_field.get("description", ""),
                    "bits": bit_str,
                    "_color_idx": color_idx,
                }
            color_idx += 1
        return field_map

    def _parse_bit_range(self, bit_str: str) -> tuple[int | None, int | None]:
        import re

        m = re.match(r"(\d{1,2})(?:\s*:\s*(\d{1,2}))?", bit_str)
        if not m:
            return (None, None)
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else start
        if start > end:
            start, end = end, start
        return (start, end)

    def _build_field_legend(self, bits: list[dict]) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(150)
        scroll.setMaximumHeight(250)

        container = QWidget()
        container.setStyleSheet("background: #181825; border-radius: 8px;")
        legend_layout = QVBoxLayout(container)
        legend_layout.setContentsMargins(12, 8, 12, 12)
        legend_layout.setSpacing(6)

        title = QLabel("Bit Field Descriptions")
        title.setStyleSheet("color: #89b4fa; font-size: 13px; font-weight: bold;")
        legend_layout.addWidget(title)

        for idx, bit_field in enumerate(bits):
            color = FIELD_COLORS[idx % len(FIELD_COLORS)]
            row = QHBoxLayout()
            row.setSpacing(8)

            swatch = QLabel("  ")
            swatch.setFixedSize(12, 12)
            swatch.setStyleSheet(f"background: {color}; border-radius: 2px;")
            row.addWidget(swatch)

            bits_label = QLabel(bit_field.get("bits", ""))
            bits_label.setStyleSheet(f"color: {color}; font-family: monospace; font-weight: bold;")
            bits_label.setFixedWidth(60)
            row.addWidget(bits_label)

            name_label = QLabel(bit_field.get("name", ""))
            name_label.setStyleSheet("color: #cdd6f4; font-weight: bold;")
            name_label.setFixedWidth(120)
            row.addWidget(name_label)

            desc_label = QLabel(bit_field.get("description", "")[:120])
            desc_label.setStyleSheet("color: #a6adc8; font-size: 11px;")
            desc_label.setWordWrap(True)
            row.addWidget(desc_label, 1)

            legend_layout.addLayout(row)

        scroll.setWidget(container)
        return scroll
