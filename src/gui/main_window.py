from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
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

from src.gui.help_dialog import HelpDialog
from src.gui.register_visualizer import RegisterVisualizer
from src.gui.syntax import CSyntaxHighlighter
from src.gui.theme import DARK_THEME_QSS
from src.gui.workers import StreamingQueryWorker
from src.profiles import list_profiles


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
        self.setPlaceholderText("Expert pillars will appear here...")


class PedagogyPanel(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText("Technical explanation will appear here...")


class MainWindow(QMainWindow):
    def __init__(self, api_url: str = "http://localhost:8000"):
        super().__init__()
        self.api_url = api_url
        self.worker: StreamingQueryWorker | None = None
        self._loading_dots = 0
        self._loading_timer = QTimer(self)
        self._loading_timer.timeout.connect(self._update_loading)
        self._streaming = False
        self._init_ui()
        self._check_api_health()

    def _init_ui(self) -> None:
        self.setWindowTitle("STM32 Assistant")
        self.resize(1200, 850)
        self.setStyleSheet(DARK_THEME_QSS)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)

        layout.addWidget(self._build_header())

        top = self._build_top_bar()
        layout.addLayout(top)

        query_layout = self._build_query_bar()
        layout.addLayout(query_layout)

        self.calc_bar = self._build_calc_bar()
        self.calc_bar.setVisible(False)
        layout.addWidget(self.calc_bar)

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.setStyleSheet(DARK_THEME_QSS)

        tab_widget = QTabWidget()
        tab_widget.setObjectName("code_tabs")
        self.hal_panel = CodePanel("HAL")
        self.ll_panel = CodePanel("LL")
        self.register_panel = CodePanel("Register")
        tab_widget.addTab(self.hal_panel, "")
        tab_widget.addTab(self.ll_panel, "")
        tab_widget.addTab(self.register_panel, "")

        tab_widget.tabBar().setTabText(0, "  HAL  ")
        tab_widget.tabBar().setTabText(1, "  LL  ")
        tab_widget.tabBar().setTabText(2, "  Register  ")
        tab_widget.tabBar().setTabData(0, "hal")
        tab_widget.tabBar().setTabData(1, "ll")
        tab_widget.tabBar().setTabData(2, "reg")

        splitter.addWidget(tab_widget)
        self.tab_widget = tab_widget

        bottom_splitter = QSplitter(Qt.Orientation.Horizontal)
        bottom_splitter.setStyleSheet(DARK_THEME_QSS)
        self.pillars_panel = PillarsPanel()
        self.pedagogy_panel = PedagogyPanel()

        pillars_card = self._build_card("Expert Pillars", self.pillars_panel, "pillars")
        bottom_splitter.addWidget(pillars_card)

        pedagogy_card = self._build_card("Pedagogy", self.pedagogy_panel, "pedagogy")
        bottom_splitter.addWidget(pedagogy_card)

        splitter.addWidget(bottom_splitter)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([550, 250])
        layout.addWidget(splitter)

        self.statusBar().showMessage("Ready")

    def _build_header(self) -> QWidget:
        frame = QFrame()
        frame.setObjectName("header_frame")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(16, 10, 16, 10)

        title = QLabel("STM32 Assistant")
        title.setObjectName("header_title")
        layout.addWidget(title)

        subtitle = QLabel("Local AI-powered embedded systems expert")
        subtitle.setStyleSheet("color: #6c7086; font-size: 12px; padding-left: 8px;")
        layout.addWidget(subtitle)

        layout.addStretch()

        self.status_dot = QLabel("●")
        self.status_dot.setObjectName("status_dot")
        self.status_dot.setStyleSheet("color: #f38ba8; font-size: 16px; padding: 0px 4px;")
        layout.addWidget(self.status_dot)

        self.status_text = QLabel("API: checking...")
        self.status_text.setStyleSheet("color: #6c7086; font-size: 12px; padding-right: 8px;")
        layout.addWidget(self.status_text)

        layout.addSpacing(12)

        quit_button = QPushButton("Quit")
        quit_button.setObjectName("quit_button")
        quit_button.setFixedWidth(80)
        quit_button.clicked.connect(self.close)
        layout.addWidget(quit_button)

        return frame

    def _build_calc_bar(self) -> QWidget:
        frame = QFrame()
        frame.setObjectName("calc_bar")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(8)

        icon = QLabel("DETERMINISTIC MATH")
        icon.setObjectName("calc_icon")
        layout.addWidget(icon)

        layout.addWidget(QLabel("→"))
        layout.setSpacing(4)

        self.calc_label = QLabel("")
        self.calc_label.setObjectName("calc_label")
        layout.addWidget(self.calc_label)

        layout.addStretch()
        return frame

    def _build_card(self, title: str, widget: QWidget, kind: str) -> QWidget:
        card = QFrame()
        card.setObjectName("card_frame")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(6)

        label = QLabel(title)
        label.setObjectName("section_label")
        if kind == "pillars":
            label.setObjectName("pillars_label")
        elif kind == "pedagogy":
            label.setObjectName("pedagogy_label")
        layout.addWidget(label)
        layout.addWidget(widget)
        return card

    def _build_top_bar(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(12)

        layout.addWidget(QLabel("Chip"))
        self.chip_combo = QComboBox()
        for chip in list_profiles():
            self.chip_combo.addItem(chip)
        layout.addWidget(self.chip_combo)

        layout.addSpacing(8)
        layout.addWidget(QLabel("Language"))
        self.lang_c_radio = QRadioButton("C")
        self.lang_cpp_radio = QRadioButton("C++")
        self.lang_c_radio.setChecked(True)
        lang_group = QHBoxLayout()
        lang_group.setSpacing(4)
        lang_group.addWidget(self.lang_c_radio)
        lang_group.addWidget(self.lang_cpp_radio)
        lang_container = QWidget()
        lang_container.setLayout(lang_group)
        layout.addWidget(lang_container)

        layout.addSpacing(8)
        layout.addWidget(QLabel("LLM"))
        self.llm_combo = QComboBox()
        self.llm_combo.addItem("Ollama")
        self.llm_combo.addItem("LM Studio")
        layout.addWidget(self.llm_combo)

        layout.addStretch()

        help_button = QPushButton("Help")
        help_button.setObjectName("help_button")
        help_button.clicked.connect(self._on_help)
        layout.addWidget(help_button)

        reg_button = QPushButton("Register Lookup")
        reg_button.setObjectName("reg_button")
        reg_button.clicked.connect(self._on_register_lookup)
        layout.addWidget(reg_button)

        return layout

    def _build_query_bar(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(10)

        self.query_input = QueryInput()
        self.query_input.setObjectName("query_input")
        self.query_input.setPlaceholderText(
            "Ask about STM32 peripherals...  (e.g. 'configure clock for 180 MHz')"
            "  [Enter = Ask, Shift+Enter = newline]"
        )
        self.query_input.setMaximumHeight(64)
        self.query_input.submitted.connect(self._on_ask)
        layout.addWidget(self.query_input)

        self.loading_label = QLabel("")
        self.loading_label.setObjectName("loading_label")
        self.loading_label.setFixedWidth(80)
        self.loading_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.loading_label)

        self.ask_button = QPushButton("Ask")
        self.ask_button.setObjectName("ask_button")
        self.ask_button.setFixedWidth(100)
        self.ask_button.clicked.connect(self._on_ask)
        layout.addWidget(self.ask_button)

        return layout

    def _check_api_health(self) -> None:
        import httpx

        def check():
            try:
                resp = httpx.get(f"{self.api_url}/api/health", timeout=3.0)
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("status") == "healthy":
                        self.status_dot.setStyleSheet(
                            "color: #a6e3a1; font-size: 16px; padding: 0px 4px;"
                        )
                        self.status_text.setText(f"API: {data.get('model', 'ok')}")
                        self.status_text.setStyleSheet(
                            "color: #a6e3a1; font-size: 12px; padding-right: 8px;"
                        )
                    else:
                        self.status_dot.setStyleSheet(
                            "color: #f9e2af; font-size: 16px; padding: 0px 4px;"
                        )
                        self.status_text.setText("API: LLM down")
                        self.status_text.setStyleSheet(
                            "color: #f9e2af; font-size: 12px; padding-right: 8px;"
                        )
                else:
                    self._api_offline()
            except Exception:
                self._api_offline()

        QTimer.singleShot(0, check)

    def _api_offline(self) -> None:
        self.status_dot.setStyleSheet("color: #f38ba8; font-size: 16px; padding: 0px 4px;")
        self.status_text.setText("API: offline")
        self.status_text.setStyleSheet("color: #f38ba8; font-size: 12px; padding-right: 8px;")

    def _on_ask(self) -> None:
        query = self.query_input.toPlainText().strip()
        if not query:
            return

        chip = self.chip_combo.currentText()
        language = "C" if self.lang_c_radio.isChecked() else "C++"

        self.ask_button.setEnabled(False)
        self.query_input.setEnabled(False)
        self._start_loading()
        self.statusBar().showMessage("Querying...")

        self.hal_panel.setPlainText("")
        self.ll_panel.setPlainText("")
        self.register_panel.setPlainText("")
        self.pillars_panel.setPlainText("")
        self.pedagogy_panel.setPlainText("")
        self.calc_bar.setVisible(False)

        self._streaming = True
        self.tab_widget.setCurrentIndex(0)

        self.worker = StreamingQueryWorker(
            api_url=self.api_url,
            chip_part=chip,
            query=query,
            language=language,
        )
        self.worker.calculator_ready.connect(self._on_calculator)
        self.worker.chunk_ready.connect(self._on_chunk)
        self.worker.response_ready.connect(self._on_response)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.status_update.connect(self._on_status)
        self.worker.start()

    def _start_loading(self) -> None:
        self._loading_dots = 0
        self._loading_timer.start(400)

    def _update_loading(self) -> None:
        self._loading_dots = (self._loading_dots + 1) % 4
        self.loading_label.setText("●" + " ●" * self._loading_dots + "  ")

    def _stop_loading(self) -> None:
        self._loading_timer.stop()
        self.loading_label.setText("")

    def _on_calculator(self, calc: dict) -> None:
        calc_name = calc.get("calculator", "unknown")
        parts = []
        for key, value in calc.items():
            if key == "calculator":
                continue
            parts.append(f"{key}={value}")
        values_str = " | ".join(parts)
        self.calc_label.setText(f"{calc_name}:  {values_str}")
        self.calc_bar.setVisible(True)
        self.statusBar().showMessage(f"Calculator: {calc_name}")

    def _on_chunk(self, chunk: str) -> None:
        if self._streaming:
            cursor = self.hal_panel.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            cursor.insertText(chunk)
            self.hal_panel.setTextCursor(cursor)
            self.hal_panel.ensureCursorVisible()

    def _on_response(self, data: dict) -> None:
        self._streaming = False

        self.hal_panel.setPlainText(data.get("hal", ""))
        self.ll_panel.setPlainText(data.get("ll", ""))
        self.register_panel.setPlainText(data.get("register", ""))

        pillars = data.get("expert_pillars", {})
        pillars_text = self._format_pillars(pillars)
        self.pillars_panel.setPlainText(pillars_text)

        self.pedagogy_panel.setPlainText(data.get("pedagogy", ""))

        calc_output = data.get("calculator_output")
        if calc_output and not self.calc_bar.isVisible():
            self._on_calculator(calc_output)

        self._stop_loading()
        self.ask_button.setEnabled(True)
        self.query_input.setEnabled(True)
        self.statusBar().showMessage("Done")

    def _on_error(self, msg: str) -> None:
        self._streaming = False
        self._stop_loading()
        self.ask_button.setEnabled(True)
        self.query_input.setEnabled(True)
        self.statusBar().showMessage("Error")
        QMessageBox.critical(self, "Error", msg)

    def _on_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg)

    def _on_register_lookup(self) -> None:
        from PySide6.QtWidgets import QInputDialog

        text, ok = QInputDialog.getText(
            self,
            "Register Lookup",
            "Register name (e.g. RCC_PLLCFGR, GPIOA_MODER):",
        )
        if ok and text.strip():
            dialog = RegisterVisualizer(text.strip(), self)
            dialog.exec()

    def _on_help(self) -> None:
        dialog = HelpDialog(self)
        dialog.exec()

    def _format_pillars(self, pillars: dict) -> str:
        lines = []
        for key, label in [
            ("side_effect", "Side Effects"),
            ("resource_cost", "Resource Cost"),
            ("verification", "Verification"),
        ]:
            value = pillars.get(key, "N/A")
            lines.append(f"{label}:")
            lines.append(f"  {value}")
            lines.append("")
        return "\n".join(lines)
