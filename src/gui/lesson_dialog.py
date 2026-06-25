from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from src.engine.lesson_engine import LessonEngine
from src.gui.theme import DARK_THEME_QSS


class LessonDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("STM32 Lessons — Learning Hub")
        self.setMinimumWidth(900)
        self.setMinimumHeight(600)
        self.setStyleSheet(DARK_THEME_QSS)
        self.engine = LessonEngine()
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("  STM32 Learning Hub — Interactive Lessons")
        header.setStyleSheet(
            "background: #181825; color: #cba6f7; font-size: 16px;"
            " font-weight: bold; padding: 12px 16px; border-bottom: 1px solid #313244;"
        )
        layout.addWidget(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet(DARK_THEME_QSS)

        sidebar = QWidget()
        sidebar.setStyleSheet("background: #181825;")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(8, 8, 8, 8)
        sidebar_title = QLabel("Available Lessons")
        sidebar_title.setStyleSheet(
            "color: #89b4fa; font-weight: bold; font-size: 13px; padding: 4px;"
        )
        sidebar_layout.addWidget(sidebar_title)

        self.lesson_list = QListWidget()
        self.lesson_list.setStyleSheet(
            """
            QListWidget {
                background: #1e1e2e;
                border: 1px solid #313244;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                color: #cdd6f4;
                padding: 10px 12px;
                border-bottom: 1px solid #313244;
            }
            QListWidget::item:selected {
                background: #313244;
                color: #cba6f7;
                border-left: 3px solid #cba6f7;
            }
            QListWidget::item:hover { background: #313244; }
            """
        )

        for lesson in self.engine.list_lessons():
            item = QListWidgetItem(lesson["title"])
            item.setData(Qt.ItemDataRole.UserRole, lesson["key"])
            self.lesson_list.addItem(item)

        self.lesson_list.currentRowChanged.connect(self._on_lesson_selected)
        sidebar_layout.addWidget(self.lesson_list)
        splitter.addWidget(sidebar)
        self.sidebar = sidebar

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #1e1e2e; }")

        self.content = QTextBrowser()
        self.content.setStyleSheet(
            """
            QTextBrowser {
                background: #1e1e2e;
                color: #cdd6f4;
                border: none;
                font-size: 14px;
                padding: 24px;
            }
            """
        )
        self.content.setOpenExternalLinks(False)

        content_wrapper = QWidget()
        content_layout = QVBoxLayout(content_wrapper)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.addWidget(self.content)
        scroll.setWidget(content_wrapper)
        splitter.addWidget(scroll)
        splitter.setSizes([250, 650])

        layout.addWidget(splitter)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("quit_button")
        close_btn.setFixedWidth(100)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        btn_layout.setContentsMargins(16, 12, 16, 16)
        layout.addLayout(btn_layout)

        if self.lesson_list.count() > 0:
            self.lesson_list.setCurrentRow(0)

    def _on_lesson_selected(self, row: int) -> None:
        if row < 0 or row >= self.lesson_list.count():
            return
        item = self.lesson_list.item(row)
        key = item.data(Qt.ItemDataRole.UserRole)
        lesson = self.engine.get_lesson(key)
        if not lesson:
            self.content.setPlainText("Lesson not found.")
            return

        html = self._render_lesson(lesson)
        self.content.setHtml(html)

    def _render_lesson(self, lesson: dict) -> str:
        html_parts = [
            f"<h1 style='color:#cba6f7; font-size:22px; margin-bottom:4px;'>{lesson['title']}</h1>",
            f"<p style='color:#6c7086; font-size:12px; margin-bottom:24px;'>"
            f"{lesson['section_count']} sections</p>",
        ]

        for i, section in enumerate(lesson["sections"], 1):
            color = ["#89b4fa", "#a6e3a1", "#fab387", "#f9e2af", "#f38ba8", "#cba6f7"][i % 6]

            html_parts.append(
                f"<h2 style='color:{color}; font-size:17px; margin-top:28px; "
                f"margin-bottom:8px; border-bottom:1px solid #313244; padding-bottom:4px;'>"
                f"{i}. {section['heading']}</h2>"
            )

            content_html = section["content"].replace("\n", "<br>")
            html_parts.append(
                f"<div style='color:#cdd6f4; font-size:14px; line-height:1.6; "
                f"margin-bottom:8px;'>{content_html}</div>"
            )

        return "\n".join(html_parts)
