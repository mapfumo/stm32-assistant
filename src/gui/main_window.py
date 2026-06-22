from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.gui.syntax import CSyntaxHighlighter
from src.gui.workers import QueryWorker
from src.profiles import list_profiles


class CodePanel(QPlainTextEdit):
    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        font = QFont("Monospace", 10)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(font)
        self.highlighter = CSyntaxHighlighter(self.document())


class PillarsPanel(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumHeight(180)
        self.setPlaceholderText("Expert pillars will appear here...")


class PedagogyPanel(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumHeight(120)
        self.setPlaceholderText("Technical explanation will appear here...")


class MainWindow(QMainWindow):
    def __init__(self, api_url: str = "http://localhost:8000"):
        super().__init__()
        self.api_url = api_url
        self.worker: QueryWorker | None = None
        self._init_ui()

    def _init_ui(self) -> None:
        self.setWindowTitle("STM32 Assistant")
        self.resize(1200, 800)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        top = self._build_top_bar()
        layout.addLayout(top)

        query_layout = self._build_query_bar()
        layout.addLayout(query_layout)

        splitter = QSplitter(Qt.Orientation.Vertical)

        tab_widget = QTabWidget()
        self.hal_panel = CodePanel("HAL")
        self.ll_panel = CodePanel("LL")
        self.register_panel = CodePanel("Register")
        tab_widget.addTab(self.hal_panel, "HAL")
        tab_widget.addTab(self.ll_panel, "LL")
        tab_widget.addTab(self.register_panel, "Register")
        splitter.addWidget(tab_widget)

        bottom_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.pillars_panel = PillarsPanel()
        self.pedagogy_panel = PedagogyPanel()

        pillars_container = QWidget()
        pillars_layout = QVBoxLayout(pillars_container)
        pillars_layout.setContentsMargins(0, 0, 0, 0)
        pillars_layout.addWidget(QLabel("<b>Expert Pillars</b>"))
        pillars_layout.addWidget(self.pillars_panel)
        bottom_splitter.addWidget(pillars_container)

        pedagogy_container = QWidget()
        pedagogy_layout = QVBoxLayout(pedagogy_container)
        pedagogy_layout.setContentsMargins(0, 0, 0, 0)
        pedagogy_layout.addWidget(QLabel("<b>Pedagogy</b>"))
        pedagogy_layout.addWidget(self.pedagogy_panel)
        bottom_splitter.addWidget(pedagogy_container)

        splitter.addWidget(bottom_splitter)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter)

        self.statusBar().showMessage("Ready")

    def _build_top_bar(self) -> QHBoxLayout:
        layout = QHBoxLayout()

        layout.addWidget(QLabel("Chip:"))
        self.chip_combo = QComboBox()
        for chip in list_profiles():
            self.chip_combo.addItem(chip)
        layout.addWidget(self.chip_combo)

        layout.addWidget(QLabel("Language:"))
        self.lang_c_radio = QRadioButton("C")
        self.lang_cpp_radio = QRadioButton("C++")
        self.lang_c_radio.setChecked(True)
        lang_group = QHBoxLayout()
        lang_group.addWidget(self.lang_c_radio)
        lang_group.addWidget(self.lang_cpp_radio)
        lang_container = QWidget()
        lang_container.setLayout(lang_group)
        layout.addWidget(lang_container)

        layout.addWidget(QLabel("LLM:"))
        self.llm_combo = QComboBox()
        self.llm_combo.addItem("Ollama")
        self.llm_combo.addItem("LM Studio")
        layout.addWidget(self.llm_combo)

        layout.addStretch()
        return layout

    def _build_query_bar(self) -> QHBoxLayout:
        layout = QHBoxLayout()

        self.query_input = QPlainTextEdit()
        self.query_input.setPlaceholderText(
            "Ask about STM32 peripherals... (e.g. 'configure clock for 180 MHz')"
        )
        self.query_input.setMaximumHeight(60)
        layout.addWidget(self.query_input)

        self.ask_button = QPushButton("Ask")
        self.ask_button.setFixedWidth(80)
        self.ask_button.clicked.connect(self._on_ask)
        layout.addWidget(self.ask_button)

        return layout

    def _on_ask(self) -> None:
        query = self.query_input.toPlainText().strip()
        if not query:
            return

        chip = self.chip_combo.currentText()
        language = "C" if self.lang_c_radio.isChecked() else "C++"

        self.ask_button.setEnabled(False)
        self.statusBar().showMessage("Querying...")

        self.worker = QueryWorker(
            api_url=self.api_url,
            chip_part=chip,
            query=query,
            language=language,
        )
        self.worker.response_ready.connect(self._on_response)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.status_update.connect(self._on_status)
        self.worker.start()

    def _on_response(self, data: dict) -> None:
        self.hal_panel.setPlainText(data.get("hal", ""))
        self.ll_panel.setPlainText(data.get("ll", ""))
        self.register_panel.setPlainText(data.get("register", ""))

        pillars = data.get("expert_pillars", {})
        pillars_html = self._format_pillars(pillars)
        self.pillars_panel.setHtml(pillars_html)

        self.pedagogy_panel.setPlainText(data.get("pedagogy", ""))

        self.ask_button.setEnabled(True)
        self.statusBar().showMessage("Done")

    def _on_error(self, msg: str) -> None:
        self.ask_button.setEnabled(True)
        self.statusBar().showMessage("Error")
        QMessageBox.critical(self, "Error", msg)

    def _on_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg)

    def _format_pillars(self, pillars: dict) -> str:
        html = "<table style='width:100%;'>"
        for key, label in [
            ("side_effect", "Side Effects"),
            ("resource_cost", "Resource Cost"),
            ("verification", "Verification"),
        ]:
            value = pillars.get(key, "N/A")
            html += (
                f"<tr><td style='color:#569cd6;vertical-align:top;width:120px;'><b>{label}</b></td>"
            )
            html += f"<td>{value}</td></tr>"
        html += "</table>"
        return html
