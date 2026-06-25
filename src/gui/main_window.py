from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.config import settings
from src.engine.troubleshooter import Troubleshooter
from src.gui.af_map_dialog import AFMapDialog
from src.gui.clock_tree_widget import ClockTreeDialog
from src.gui.code_panel import CodePanel, QueryInput
from src.gui.help_dialog import HelpDialog
from src.gui.history_sidebar import HistorySidebar
from src.gui.lesson_dialog import LessonDialog
from src.gui.register_visualizer import RegisterVisualizer
from src.gui.theme import DARK_THEME_QSS
from src.gui.workers import StreamingQueryWorker
from src.profiles import list_profiles


def code_panel_mode(language: str, rust_framework: str | None) -> tuple[str, str, str]:
    if language != "Rust":
        return "HAL", "LL", "Register"
    if rust_framework == "embassy":
        return "Embassy", "PAC", "Raw Register"
    return "Rust HAL", "PAC", "Raw Register"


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
    def __init__(self, api_url: str | None = None):
        super().__init__()
        self.api_url = api_url or settings.api_url
        self.worker: StreamingQueryWorker | None = None
        self.troubleshooter = Troubleshooter()
        self._loading_dots = 0
        self._loading_timer = QTimer(self)
        self._loading_timer.timeout.connect(self._update_loading)
        self._streaming = False
        self._last_calc_output: dict | None = None
        self._conversation: list[dict] = []
        self._pending_query = ""
        self._pending_language = "C"
        self._pending_rust_framework: str | None = None
        self._init_ui()
        self._check_api_health()

    def _init_ui(self) -> None:
        self.setWindowTitle("STM32 Assistant")
        self.resize(1500, 900)
        self.setStyleSheet(DARK_THEME_QSS)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.history_sidebar = HistorySidebar()
        self.history_sidebar.query_selected.connect(self._on_history_selected)
        main_layout.addWidget(self.history_sidebar)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)
        main_layout.addWidget(content, 1)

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

        code_splitter = QSplitter(Qt.Orientation.Horizontal)
        code_splitter.setStyleSheet(DARK_THEME_QSS)
        self.hal_panel = CodePanel("HAL", "#89b4fa")
        self.ll_panel = CodePanel("LL", "#a6e3a1")
        self.register_panel = CodePanel("Register", "#fab387")
        code_splitter.addWidget(self.hal_panel)
        code_splitter.addWidget(self.ll_panel)
        code_splitter.addWidget(self.register_panel)
        code_splitter.setSizes([500, 500, 500])
        splitter.addWidget(code_splitter)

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

        self._apply_code_mode()
        self.statusBar().showMessage("Ready")
        self._refresh_models()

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
        self.chip_combo.currentTextChanged.connect(self._on_chip_changed)
        layout.addWidget(self.chip_combo)

        layout.addSpacing(8)
        self.lang_c_radio = QRadioButton("C")
        self.lang_cpp_radio = QRadioButton("C++")
        self.lang_rust_radio = QRadioButton("Rust")
        self.lang_c_radio.setChecked(True)
        lang_group = QHBoxLayout()
        lang_group.setSpacing(4)
        lang_group.addWidget(self.lang_c_radio)
        lang_group.addWidget(self.lang_cpp_radio)
        lang_group.addWidget(self.lang_rust_radio)
        lang_container = QWidget()
        lang_container.setLayout(lang_group)
        layout.addWidget(lang_container)

        self.rust_framework_combo = QComboBox()
        self.rust_framework_combo.addItem("HAL", "hal")
        self.rust_framework_combo.addItem("Embassy", "embassy")
        self.rust_framework_combo.setVisible(False)
        layout.addWidget(self.rust_framework_combo)

        self.lang_c_radio.toggled.connect(self._on_language_changed)
        self.lang_cpp_radio.toggled.connect(self._on_language_changed)
        self.lang_rust_radio.toggled.connect(self._on_language_changed)
        self.rust_framework_combo.currentIndexChanged.connect(self._on_rust_framework_changed)

        layout.addSpacing(8)
        layout.addWidget(QLabel("LLM"))
        self.llm_combo = QComboBox()
        self.llm_combo.addItem("Ollama")
        self.llm_combo.addItem("LM Studio")
        self.llm_combo.currentTextChanged.connect(self._on_llm_backend_changed)
        layout.addWidget(self.llm_combo)

        layout.addSpacing(8)
        layout.addWidget(QLabel("Model"))
        self.model_combo = QComboBox()
        self.model_combo.setMinimumWidth(180)
        layout.addWidget(self.model_combo)

        self.stats_label = QLabel("")
        self.stats_label.setObjectName("stats_label")
        self.stats_label.setStyleSheet(
            "color: #6c7086; font-size: 11px; font-family: monospace; padding: 0px 8px;"
        )
        layout.addWidget(self.stats_label)

        layout.addStretch()

        af_btn = QPushButton("Pin Map")
        af_btn.setObjectName("af_button")
        af_btn.clicked.connect(self._on_af_map)
        layout.addWidget(af_btn)

        lesson_btn = QPushButton("Lessons")
        lesson_btn.setObjectName("lesson_button")
        lesson_btn.clicked.connect(self._on_lessons)
        layout.addWidget(lesson_btn)

        clock_btn = QPushButton("Clock Tree")
        clock_btn.setObjectName("clock_button")
        clock_btn.clicked.connect(self._on_clock_tree)
        layout.addWidget(clock_btn)

        troubleshoot_btn = QPushButton("Troubleshoot")
        troubleshoot_btn.setObjectName("troubleshoot_button")
        troubleshoot_btn.clicked.connect(self._on_troubleshoot)
        layout.addWidget(troubleshoot_btn)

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

        new_chat_button = QPushButton("New Chat")
        new_chat_button.setObjectName("quit_button")
        new_chat_button.setFixedWidth(90)
        new_chat_button.clicked.connect(self._on_new_chat)
        layout.addWidget(new_chat_button)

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
        language = self._selected_language()
        rust_framework = self._selected_rust_framework()
        self._pending_query = query
        self._pending_language = language
        self._pending_rust_framework = rust_framework

        self.history_sidebar.add_entry(query, chip, language, rust_framework)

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

        model = self.model_combo.currentText() if self.model_combo.count() > 0 else None
        if model in ("", "— unable to load —"):
            model = None
        backend = "ollama" if self.llm_combo.currentText() == "Ollama" else "lmstudio"

        self.worker = StreamingQueryWorker(
            api_url=self.api_url,
            chip_part=chip,
            query=query,
            language=language,
            rust_framework=rust_framework,
            backend=backend,
            model=model,
            conversation=list(self._conversation),
        )
        self.worker.calculator_ready.connect(self._on_calculator)
        self.worker.chunk_ready.connect(self._on_chunk)
        self.worker.response_ready.connect(self._on_response)
        self.worker.error_occurred.connect(self._on_error)
        self.worker.status_update.connect(self._on_status)
        self.worker.stats_ready.connect(self._on_stats)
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
        self._last_calc_output = calc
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

        if self._pending_query:
            self._conversation.extend(
                [
                    {
                        "role": "user",
                        "query": self._pending_query,
                        "language": self._pending_language,
                        "rust_framework": self._pending_rust_framework,
                    },
                    {
                        "role": "assistant",
                        "hal": data.get("hal", ""),
                        "ll": data.get("ll", ""),
                        "register": data.get("register", ""),
                        "pedagogy": data.get("pedagogy", ""),
                        "language": self._pending_language,
                        "rust_framework": self._pending_rust_framework,
                    },
                ]
            )
            self._conversation = self._conversation[-8:]
            self._pending_query = ""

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
        self._pending_query = ""
        self.statusBar().showMessage("Error")
        QMessageBox.critical(self, "Error", msg)

    def _on_status(self, msg: str) -> None:
        self.statusBar().showMessage(msg)

    def _on_stats(self, stats: dict) -> None:
        tps = stats.get("tok_per_sec", 0)
        total = stats.get("total_time_s", 0)
        chunks = stats.get("tokens", 0)
        self.stats_label.setText(f"{chunks} chunks | {tps:.1f} ch/s | {total:.1f}s")

    def _refresh_models(self) -> None:
        import httpx

        backend = self.llm_combo.currentText()
        base = "http://localhost:11434" if backend == "Ollama" else "http://localhost:1234"

        self.model_combo.clear()
        try:
            if backend == "Ollama":
                resp = httpx.get(f"{base}/api/tags", timeout=5.0)
                if resp.status_code == 200:
                    models = resp.json().get("models", [])
                    for m in models:
                        name = m.get("name", "")
                        if "embed" not in name:
                            self.model_combo.addItem(name)
            else:
                resp = httpx.get(f"{base}/v1/models", timeout=5.0)
                if resp.status_code == 200:
                    models = resp.json().get("data", [])
                    for m in models:
                        name = m.get("id", "")
                        if "embed" not in name.lower():
                            self.model_combo.addItem(name)
        except Exception:
            self.model_combo.addItem("— unable to load —")

        from src.config import settings

        current = settings.llm_model
        for i in range(self.model_combo.count()):
            if self.model_combo.itemText(i) == current:
                self.model_combo.setCurrentIndex(i)
                break

    def _on_llm_backend_changed(self) -> None:
        self._conversation = []
        self._refresh_models()

    def _on_chip_changed(self, _chip: str = "") -> None:
        self._conversation = []

    def _selected_language(self) -> str:
        if self.lang_rust_radio.isChecked():
            return "Rust"
        if self.lang_cpp_radio.isChecked():
            return "C++"
        return "C"

    def _selected_rust_framework(self) -> str | None:
        if self._selected_language() != "Rust":
            return None
        return str(self.rust_framework_combo.currentData())

    def _on_language_changed(self, checked: bool = False) -> None:
        if not checked:
            return
        self._conversation = []
        self._apply_code_mode()

    def _on_rust_framework_changed(self, _index: int = -1) -> None:
        if self._selected_language() != "Rust":
            return
        self._conversation = []
        self._apply_code_mode()

    def _apply_code_mode(self) -> None:
        language = self._selected_language()
        rust = language == "Rust"
        self.rust_framework_combo.setVisible(rust)
        titles = code_panel_mode(language, self._selected_rust_framework())
        self.hal_panel.set_title(titles[0])
        self.ll_panel.set_title(titles[1])
        self.register_panel.set_title(titles[2])
        for panel in (self.hal_panel, self.ll_panel, self.register_panel):
            panel.set_language(language)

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

    def _on_af_map(self) -> None:
        chip = self.chip_combo.currentText()
        dialog = AFMapDialog(chip, parent=self)
        dialog.exec()

    def _on_clock_tree(self) -> None:
        if not self._last_calc_output:
            from src.calculators import default_registry

            reg = default_registry()
            chip = self.chip_combo.currentText()
            query = self.query_input.toPlainText().strip() or "configure clock for 180 MHz"
            result = reg.calculate(chip, query)
            if result:
                self._last_calc_output = result

        if self._last_calc_output and "calculator" in self._last_calc_output:
            if "pll" in self._last_calc_output.get("calculator", "") or "clock" in str(
                self._last_calc_output.get("calculator", "")
            ):
                dialog = ClockTreeDialog(self._last_calc_output, self)
                dialog.exec()
            else:
                QMessageBox.information(
                    self,
                    "Clock Tree",
                    "The last calculation was not a clock/PLL calculation.\n"
                    "Ask a clock-related query first (e.g. 'configure clock for 180 MHz').",
                )
        else:
            QMessageBox.information(
                self,
                "Clock Tree",
                "No clock calculation available.\n"
                "Ask a clock-related query first (e.g. 'configure clock for 180 MHz').",
            )

    def _on_troubleshoot(self) -> None:
        from PySide6.QtWidgets import QInputDialog

        items = ["USART / UART", "I2C", "SPI", "GPIO", "Clock / PLL", "Timer / PWM", "ADC"]
        item, ok = QInputDialog.getItem(
            self,
            "Peripheral Troubleshooter",
            "Select a peripheral to diagnose:",
            items,
            0,
            False,
        )
        if not ok:
            return

        query_map = {
            "USART / UART": "usart not working",
            "I2C": "i2c not working",
            "SPI": "spi not working",
            "GPIO": "gpio not working",
            "Clock / PLL": "clock not working",
            "Timer / PWM": "pwm not working",
            "ADC": "adc not working",
        }
        query = query_map.get(item, item.lower())
        chip = self.chip_combo.currentText()

        result = self.troubleshooter.diagnose(chip, query)
        if not result:
            QMessageBox.information(self, "Troubleshoot", f"No troubleshooting guide for: {item}")
            return

        self._show_troubleshoot_result(result)

    def _show_troubleshoot_result(self, result: dict) -> None:
        from PySide6.QtWidgets import QDialog, QScrollArea

        dialog = QDialog(self)
        dialog.setWindowTitle(f"Troubleshooter: {result['peripheral'].upper()}")
        dialog.setMinimumWidth(700)
        dialog.setMinimumHeight(500)
        dialog.setStyleSheet(DARK_THEME_QSS)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel(
            f"  Troubleshooting Guide: {result['peripheral'].upper()} on {result['chip']}"
        )
        header.setStyleSheet(
            "background: #181825; color: #f38ba8; font-size: 16px;"
            " font-weight: bold; padding: 12px 16px; border-bottom: 1px solid #313244;"
        )
        layout.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #1e1e2e; }")

        content = QWidget()
        content.setStyleSheet("background: #1e1e2e; padding: 16px;")
        content_layout = QVBoxLayout(content)
        content_layout.setSpacing(12)

        intro = QLabel(
            f"<p>Follow these <b>{result['step_count']} steps</b> in order. "
            f"Each step includes the register to check and how to test it.</p>"
        )
        intro.setStyleSheet("color: #a6adc8; font-size: 13px;")
        intro.setWordWrap(True)
        content_layout.addWidget(intro)

        for i, step in enumerate(result["steps"], 1):
            step_widget = QFrame()
            step_widget.setStyleSheet(
                "QFrame { background: #181825; border-radius: 8px; border: 1px solid #313244; padding: 8px; }"
            )
            step_layout = QVBoxLayout(step_widget)
            step_layout.setContentsMargins(12, 10, 12, 12)
            step_layout.setSpacing(4)

            check_label = QLabel(f"<b style='color:#fab387;'>Step {i}: {step['check']}</b>")
            check_label.setStyleSheet("font-size: 14px;")
            check_label.setWordWrap(True)
            step_layout.addWidget(check_label)

            detail_label = QLabel(step["detail"])
            detail_label.setStyleSheet("color: #cdd6f4; font-size: 12px;")
            detail_label.setWordWrap(True)
            step_layout.addWidget(detail_label)

            reg_label = QLabel(f"<code style='color:#89b4fa;'>Register: {step['register']}</code>")
            reg_label.setStyleSheet("font-size: 11px; font-family: monospace;")
            step_layout.addWidget(reg_label)

            test_label = QLabel(f"<i style='color:#a6e3a1;'>Test: {step['test']}</i>")
            test_label.setStyleSheet("font-size: 11px;")
            test_label.setWordWrap(True)
            step_layout.addWidget(test_label)

            content_layout.addWidget(step_widget)

        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("quit_button")
        close_btn.setFixedWidth(100)
        close_btn.clicked.connect(dialog.accept)
        btn_layout.addWidget(close_btn)
        btn_layout.setContentsMargins(16, 12, 16, 16)
        layout.addLayout(btn_layout)

        dialog.exec()

    def _on_history_selected(
        self,
        query: str,
        chip: str,
        language: str,
        rust_framework: str | None,
    ) -> None:
        self._conversation = []
        self.query_input.setPlainText(query)
        for i in range(self.chip_combo.count()):
            if self.chip_combo.itemText(i) == chip:
                self.chip_combo.setCurrentIndex(i)
                break
        if language == "Rust":
            self.lang_rust_radio.setChecked(True)
            index = self.rust_framework_combo.findData(rust_framework or "hal")
            if index >= 0:
                self.rust_framework_combo.setCurrentIndex(index)
        elif language == "C++":
            self.lang_cpp_radio.setChecked(True)
        else:
            self.lang_c_radio.setChecked(True)
        self._apply_code_mode()

    def _on_new_chat(self) -> None:
        self._conversation = []
        self._pending_query = ""
        self._pending_language = self._selected_language()
        self._pending_rust_framework = self._selected_rust_framework()
        self.query_input.clear()
        self.hal_panel.setPlainText("")
        self.ll_panel.setPlainText("")
        self.register_panel.setPlainText("")
        self.pillars_panel.clear()
        self.pedagogy_panel.clear()
        self.calc_bar.setVisible(False)
        self.stats_label.clear()
        self.statusBar().showMessage("New conversation")

    def _on_lessons(self) -> None:
        dialog = LessonDialog(self)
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
