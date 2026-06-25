from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.config import BUNDLED_DATA_DIR, settings
from src.gui.theme import DARK_THEME_QSS

AF_MAP_PATH = settings.data_dir / "af_maps" / "af_mappings.json"
if not AF_MAP_PATH.exists():
    AF_MAP_PATH = BUNDLED_DATA_DIR / "af_maps" / "af_mappings.json"


def load_af_maps() -> dict:
    if AF_MAP_PATH.exists():
        return json.loads(AF_MAP_PATH.read_text())
    return {}


class AFMapDialog(QDialog):
    def __init__(self, chip: str, peripheral: str | None = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"GPIO Alternate Function Map — {chip}")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)
        self.setStyleSheet(DARK_THEME_QSS)
        self._chip = chip
        self._all_maps = load_af_maps()
        self._init_ui(peripheral)

    def _init_ui(self, initial_peripheral: str | None) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel(f"  GPIO Alternate Function Map — {self._chip}")
        header.setStyleSheet(
            "background: #181825; color: #a6e3a1; font-size: 16px;"
            " font-weight: bold; padding: 12px 16px; border-bottom: 1px solid #313244;"
        )
        layout.addWidget(header)

        chip_maps = self._all_maps.get(self._chip, {})
        if not chip_maps:
            msg = QLabel(f"No AF mapping data for {self._chip}")
            msg.setStyleSheet("color: #f38ba8; font-size: 14px; padding: 24px;")
            layout.addWidget(msg)
            layout.addWidget(self._build_close_btn())
            return

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #1e1e2e; }")

        content = QWidget()
        content.setStyleSheet("background: #1e1e2e; padding: 16px;")
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(16)

        peripherals = sorted(chip_maps.keys())

        for peripheral in peripherals:
            periph_data = chip_maps[peripheral]
            periph_label = QLabel(f"<b style='color:#89b4fa;font-size:14px;'>{peripheral}</b>")
            periph_label.setStyleSheet(
                "background: #181825; border-radius: 6px; padding: 6px 12px; border-left: 3px solid #89b4fa;"
            )
            content_layout.addWidget(periph_label)

            signals = sorted(periph_data.keys())
            pin_rows: list[list[str]] = []
            for signal in signals:
                pins = periph_data[signal]
                pin_strs = [f"{p['pin']} (AF{p['af']})" for p in pins]
                pin_rows.append([signal, "  |  ".join(pin_strs)])

            table = QTableWidget(len(pin_rows), 2)
            table.setStyleSheet(self._table_style())
            table.setHorizontalHeaderLabels(["Signal", "Pin Options"])
            table.horizontalHeader().setStretchLastSection(True)
            table.verticalHeader().setVisible(False)
            table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
            table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            table.setFixedHeight(len(pin_rows) * 32 + 36)

            for row_idx, (signal, pins_str) in enumerate(pin_rows):
                sig_item = QTableWidgetItem(signal)
                sig_item.setForeground(Qt.GlobalColor.yellow)
                table.setItem(row_idx, 0, sig_item)

                pin_item = QTableWidgetItem(pins_str)
                pin_item.setForeground(Qt.GlobalColor.white)
                table.setItem(row_idx, 1, pin_item)

            content_layout.addWidget(table)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        layout.addWidget(self._build_close_btn())

    def _table_style(self) -> str:
        return """
        QTableWidget {
            background: #181825;
            border: 1px solid #313244;
            border-radius: 6px;
            gridline-color: #313244;
            color: #cdd6f4;
            font-size: 12px;
        }
        QTableWidget::item {
            padding: 4px 8px;
            border-bottom: 1px solid #313244;
        }
        QHeaderView::section {
            background: #313244;
            color: #89b4fa;
            border: none;
            padding: 6px 8px;
            font-weight: bold;
        }
        """

    def _build_close_btn(self) -> QWidget:
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("quit_button")
        close_btn.setFixedWidth(100)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        btn_layout.setContentsMargins(16, 12, 16, 16)
        container = QWidget()
        container.setLayout(btn_layout)
        container.setStyleSheet("background: #1e1e2e;")
        return container
