from __future__ import annotations

DARK_THEME_QSS = """
QMainWindow, QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: 'Segoe UI', 'Ubuntu', sans-serif;
    font-size: 13px;
}

QLabel {
    color: #a6adc8;
    background: transparent;
}

QLabel#header_title {
    color: #89b4fa;
    font-size: 18px;
    font-weight: bold;
    padding: 4px 0px;
}

QLabel#section_label {
    color: #89b4fa;
    font-size: 12px;
    font-weight: bold;
    padding: 2px 4px;
    background: #181825;
    border-radius: 4px;
}

QLabel#pillars_label {
    color: #fab387;
    border-left: 3px solid #fab387;
    padding-left: 8px;
}

QLabel#pedagogy_label {
    color: #a6e3a1;
    border-left: 3px solid #a6e3a1;
    padding-left: 8px;
}

QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #45475a;
    border-color: #585b70;
}

QPushButton:pressed {
    background-color: #181825;
}

QPushButton#ask_button {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    border-radius: 6px;
    padding: 10px 24px;
    font-size: 14px;
    font-weight: bold;
}

QPushButton#ask_button:hover {
    background-color: #b4befe;
}

QPushButton#ask_button:pressed {
    background-color: #74c7ec;
}

QPushButton#ask_button:disabled {
    background-color: #45475a;
    color: #6c7086;
}

QPushButton#quit_button {
    background-color: transparent;
    color: #f38ba8;
    border: 1px solid #f38ba8;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#quit_button:hover {
    background-color: #f38ba8;
    color: #1e1e2e;
}

QPushButton#quit_button:pressed {
    background-color: #eba0ac;
    color: #1e1e2e;
}

QPushButton#reg_button {
    background-color: transparent;
    color: #a6e3a1;
    border: 1px solid #a6e3a1;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#reg_button:hover {
    background-color: #a6e3a1;
    color: #1e1e2e;
}

QPushButton#reg_button:pressed {
    background-color: #94e2d5;
    color: #1e1e2e;
}

QPushButton#help_button {
    background-color: transparent;
    color: #89b4fa;
    border: 1px solid #89b4fa;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#help_button:hover {
    background-color: #89b4fa;
    color: #1e1e2e;
}

QPushButton#help_button:pressed {
    background-color: #74c7ec;
    color: #1e1e2e;
}

QPushButton#clock_button {
    background-color: transparent;
    color: #cba6f7;
    border: 1px solid #cba6f7;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#clock_button:hover {
    background-color: #cba6f7;
    color: #1e1e2e;
}

QPushButton#clock_button:pressed {
    background-color: #b4befe;
    color: #1e1e2e;
}

QPushButton#troubleshoot_button {
    background-color: transparent;
    color: #f38ba8;
    border: 1px solid #f38ba8;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#troubleshoot_button:hover {
    background-color: #f38ba8;
    color: #1e1e2e;
}

QPushButton#troubleshoot_button:pressed {
    background-color: #eba0ac;
    color: #1e1e2e;
}

QComboBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 12px;
    min-width: 120px;
}

QComboBox:hover {
    border-color: #89b4fa;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
    outline: none;
}

QRadioButton {
    color: #cdd6f4;
    background: transparent;
    padding: 4px 8px;
    spacing: 6px;
}

QRadioButton::indicator {
    width: 14px;
    height: 14px;
    border-radius: 7px;
    border: 2px solid #45475a;
    background: #181825;
}

QRadioButton::indicator:checked {
    border-color: #89b4fa;
    background: #89b4fa;
}

QPlainTextEdit, QTextEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    padding: 8px;
    selection-background-color: #313244;
}

QPlainTextEdit:focus, QTextEdit:focus {
    border-color: #89b4fa;
}

QPlainTextEdit#query_input {
    background-color: #313244;
    border: 2px solid #45475a;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 14px;
    color: #cdd6f4;
}

QPlainTextEdit#query_input:focus {
    border-color: #89b4fa;
}

QTabWidget::pane {
    border: 1px solid #313244;
    border-radius: 8px;
    background: #181825;
    top: -1px;
}

QTabBar::tab {
    background: #1e1e2e;
    color: #6c7086;
    border: 1px solid #313244;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 28px;
    font-weight: bold;
    font-size: 13px;
    margin-right: 2px;
}

QTabBar::tab:selected {
    background: #181825;
    color: #cdd6f4;
    border-color: #89b4fa;
    border-bottom: 2px solid #89b4fa;
}

QTabBar::tab:hover:!selected {
    background: #313244;
    color: #a6adc8;
}

QTabBar::tab#hal_tab:selected { border-bottom-color: #89b4fa; color: #89b4fa; }
QTabBar::tab#ll_tab:selected { border-bottom-color: #a6e3a1; color: #a6e3a1; }
QTabBar::tab#reg_tab:selected { border-bottom-color: #fab387; color: #fab387; }

QSplitter::handle {
    background: #313244;
    height: 2px;
}

QSplitter::handle:horizontal {
    background: #313244;
    width: 2px;
}

QStatusBar {
    background: #181825;
    color: #6c7086;
    border-top: 1px solid #313244;
    font-size: 12px;
}

QStatusBar QLabel {
    color: #6c7086;
    padding: 2px 8px;
}

QMessageBox {
    background-color: #1e1e2e;
}

QMessageBox QLabel {
    color: #cdd6f4;
    font-size: 14px;
}

QMessageBox QPushButton {
    min-width: 80px;
}

QFrame#header_frame {
    background: #181825;
    border-radius: 8px;
    border: 1px solid #313244;
}

QFrame#card_frame {
    background: #181825;
    border-radius: 8px;
    border: 1px solid #313244;
}

QLabel#status_dot {
    font-size: 16px;
    padding: 0px 4px;
}

QLabel#loading_label {
    color: #fab387;
    font-size: 13px;
    font-weight: bold;
}

QFrame#calc_bar {
    background: #181825;
    border: 1px solid #fab387;
    border-radius: 6px;
}

QLabel#calc_icon {
    color: #1e1e2e;
    background: #fab387;
    border-radius: 4px;
    padding: 2px 10px;
    font-size: 10px;
    font-weight: bold;
}

QLabel#calc_label {
    color: #fab387;
    font-size: 12px;
    font-family: 'Monospace', monospace;
}

QLabel#stats_label {
    color: #94e2d5;
    font-size: 11px;
    font-family: 'Monospace', monospace;
    padding: 2px 8px;
    background: #181825;
    border-radius: 4px;
    border: 1px solid #313244;
}

QFrame#code_panel {
    background: #181825;
    border: 1px solid #313244;
    border-radius: 8px;
}

QFrame#code_panel_header {
    background: #1e1e2e;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}

QPushButton#copy_button {
    background-color: transparent;
    color: #6c7086;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 10px;
    font-weight: bold;
}

QPushButton#copy_button:hover {
    background-color: #45475a;
    color: #cdd6f4;
}

QPushButton#copy_button:pressed {
    background-color: #89b4fa;
    color: #1e1e2e;
}

QPushButton#af_button {
    background-color: transparent;
    color: #f9e2af;
    border: 1px solid #f9e2af;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#af_button:hover {
    background-color: #f9e2af;
    color: #1e1e2e;
}

QPushButton#af_button:pressed {
    background-color: #fab387;
    color: #1e1e2e;
}

QPushButton#lesson_button {
    background-color: transparent;
    color: #cba6f7;
    border: 1px solid #cba6f7;
    border-radius: 6px;
    padding: 6px 16px;
    font-weight: bold;
}

QPushButton#lesson_button:hover {
    background-color: #cba6f7;
    color: #1e1e2e;
}

QPushButton#lesson_button:pressed {
    background-color: #b4befe;
    color: #1e1e2e;
}
"""
