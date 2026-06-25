from __future__ import annotations

import re

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from src.gui.syntax import CodeSyntaxHighlighter

REGISTER_PATTERN = re.compile(r"\b([A-Z][A-Z0-9]+_[A-Z0-9_]+)\b")
REGISTER_ACCESS_PATTERN = re.compile(r"([A-Za-z]+\d*)->([A-Za-z_]+)")


def _load_register_index() -> dict[str, dict]:
    try:
        from src.parser.db import get_connection

        conn = get_connection()
        rows = conn.execute(
            "SELECT name, offset, reset_value, description FROM registers"
        ).fetchall()
        conn.close()
        index: dict[str, dict] = {}
        for row in rows:
            d = dict(row)
            index[d["name"]] = d
        return index
    except Exception:
        return {}


_register_index: dict[str, dict] | None = None


def get_register_index() -> dict[str, dict]:
    global _register_index
    if _register_index is None:
        _register_index = _load_register_index()
    return _register_index


class QueryInput(QPlainTextEdit):
    submitted = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            modifiers = event.modifiers()
            if modifiers & Qt.KeyboardModifier.ShiftModifier:
                super().keyPressEvent(event)
            else:
                self.submitted.emit()
            return
        super().keyPressEvent(event)


class CodePanel(QFrame):
    def __init__(self, title: str = "", color: str = "#89b4fa", parent=None):
        super().__init__(parent)
        self.setObjectName("code_panel")
        self._title = title
        self._color = color
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("code_panel_header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 4, 8, 4)
        header_layout.setSpacing(6)

        self.title_label = QLabel(self._title)
        self.title_label.setStyleSheet(
            f"color: {self._color}; font-weight: bold; font-size: 12px; padding: 2px 8px;"
            f" border-bottom: 2px solid {self._color};"
        )
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()

        copy_btn = QPushButton("Copy")
        copy_btn.setObjectName("copy_button")
        copy_btn.setFixedWidth(50)
        copy_btn.clicked.connect(self._copy_to_clipboard)
        header_layout.addWidget(copy_btn)

        layout.addWidget(header)

        self.text_edit = CodeTextEdit()
        font = QFont("Monospace", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.text_edit.setFont(font)
        self.text_edit.highlighter = CodeSyntaxHighlighter(self.text_edit.document())
        layout.addWidget(self.text_edit)

    def set_title(self, title: str) -> None:
        self._title = title
        self.title_label.setText(title)

    def set_language(self, language: str) -> None:
        if self.text_edit.highlighter is not None:
            self.text_edit.highlighter.set_language(language)

    def setPlainText(self, text: str) -> None:
        self.text_edit.setPlainText(text)

    def toPlainText(self) -> str:
        return self.text_edit.toPlainText()

    def textCursor(self):
        return self.text_edit.textCursor()

    def setTextCursor(self, cursor) -> None:
        self.text_edit.setTextCursor(cursor)

    def ensureCursorVisible(self) -> None:
        self.text_edit.ensureCursorVisible()

    def _copy_to_clipboard(self) -> None:
        text = self.text_edit.toPlainText()
        if text:
            clipboard = QApplication.clipboard()
            clipboard.setText(text)


class CodeTextEdit(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.highlighter: CodeSyntaxHighlighter | None = None
        self.setReadOnly(True)
        self.setMouseTracking(True)
        self._tooltip_timer = QTimer(self)
        self._tooltip_timer.setSingleShot(True)
        self._tooltip_timer.timeout.connect(self._show_tooltip)
        self._last_mouse_pos = None

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        self._last_mouse_pos = event.position().toPoint()
        self._tooltip_timer.start(300)
        super().mouseMoveEvent(event)

    def _show_tooltip(self) -> None:
        if not self._last_mouse_pos:
            return

        cursor = self.cursorForPosition(self._last_mouse_pos)
        cursor.select(cursor.SelectionType.WordUnderCursor)
        word = cursor.selectedText().strip()

        if not word or len(word) < 4:
            super().setToolTip("")
            return

        tooltip = self._build_tooltip(word)
        if tooltip:
            self.setToolTip(tooltip)
        else:
            self.setToolTip("")

    def _build_tooltip(self, word: str) -> str | None:
        full_word = word.upper()

        reg_index = get_register_index()
        if full_word in reg_index:
            reg = reg_index[full_word]
            parts = [f"<b style='color:#89b4fa;'>{full_word}</b>"]
            if reg.get("offset"):
                parts.append(f"Offset: <span style='color:#fab387;'>{reg['offset']}</span>")
            if reg.get("reset_value"):
                parts.append(f"Reset: <span style='color:#fab387;'>{reg['reset_value']}</span>")
            if reg.get("description"):
                parts.append(f"<i style='color:#a6adc8;'>{reg['description'][:100]}</i>")
            return "<br>".join(parts)

        line = self._get_current_line()
        m = REGISTER_ACCESS_PATTERN.search(line)
        if m:
            peripheral = m.group(1).upper()
            reg_name = m.group(2).upper()
            full_name = f"{peripheral}_{reg_name}"
            if full_name in reg_index:
                reg = reg_index[full_name]
                parts = [f"<b style='color:#89b4fa;'>{peripheral}->{reg_name}</b>"]
                if reg.get("offset"):
                    parts.append(f"Offset: <span style='color:#fab387;'>{reg['offset']}</span>")
                if reg.get("reset_value"):
                    parts.append(f"Reset: <span style='color:#fab387;'>{reg['reset_value']}</span>")
                return "<br>".join(parts)

        if (
            full_word.startswith("RCC_")
            or full_word.startswith("GPIO")
            or full_word.startswith("TIM")
        ):
            return f"<b style='color:#6c7086;'>{full_word}</b><br><i>Not in register database</i>"

        return None

    def _get_current_line(self) -> str:
        cursor = self.textCursor()
        cursor.select(cursor.SelectionType.LineUnderCursor)
        return cursor.selectedText()
