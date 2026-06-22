from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPen
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.gui.theme import DARK_THEME_QSS


class ClockTreeCanvas(QWidget):
    def __init__(self, calc_output: dict, parent=None):
        super().__init__(parent)
        self.calc = calc_output
        self.setMinimumSize(900, 420)
        self.setStyleSheet("background: #181825;")

    def paintEvent(self, event):
        from PySide6.QtGui import QPainter

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        bg = QColor("#181825")
        painter.fillRect(self.rect(), bg)

        if not self.calc:
            painter.setPen(QColor("#6c7086"))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, "No clock calculation available"
            )
            return

        hse = self.calc.get("hse_mhz", 8)
        m = self.calc.get("m", 4)
        n = self.calc.get("n", 180)
        p = self.calc.get("p", 2)
        vco = self.calc.get("vco_mhz", 360)
        sysclk = self.calc.get("target_mhz", 180)
        latency = self.calc.get("latency_ws", 5)

        vco_input = hse / m
        ahb = sysclk
        apb1 = sysclk / 4
        apb2 = sysclk / 2

        self._draw_node(painter, 50, 180, 120, 60, "HSE", f"{hse:.0f} MHz", "#f9e2af")
        self._draw_divider(painter, 170, 210, f"/M={m}", "#fab387")
        self._draw_node(painter, 230, 180, 120, 60, "VCO Input", f"{vco_input:.1f} MHz", "#cba6f7")
        self._draw_divider(painter, 350, 210, f"xN={n}", "#fab387")
        self._draw_node(painter, 410, 180, 120, 60, "VCO", f"{vco:.0f} MHz", "#f38ba8")
        self._draw_divider(painter, 530, 210, f"/P={p}", "#fab387")
        self._draw_node(painter, 590, 180, 140, 60, "SYSCLK", f"{sysclk:.0f} MHz", "#a6e3a1")

        self._draw_node(painter, 590, 280, 140, 50, "Flash Latency", f"{latency} WS", "#89b4fa")
        painter.setPen(QPen(QColor("#45475a"), 1))
        painter.drawLine(QPointF(660, 240), QPointF(660, 280))

        self._draw_divider(painter, 730, 210, "/1", "#6c7086")
        self._draw_node(painter, 780, 160, 100, 50, "AHB", f"{ahb:.0f} MHz", "#89b4fa")

        self._draw_divider(painter, 880, 180, "/4", "#6c7086")
        self._draw_node(painter, 780, 240, 100, 50, "APB1", f"{apb1:.0f} MHz", "#74c7ec")

        self._draw_divider(painter, 880, 260, "/2", "#6c7086")
        self._draw_node(painter, 780, 320, 100, 50, "APB2", f"{apb2:.0f} MHz", "#94e2d5")

        painter.setPen(QPen(QColor("#45475a"), 2))
        painter.drawLine(QPointF(880, 185), QPointF(880, 255))
        painter.drawLine(QPointF(880, 265), QPointF(880, 335))

        painter.setPen(QPen(QColor("#89b4fa"), 2))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(QRectF(10, 10, 400, 30), Qt.AlignmentFlag.AlignLeft, "Clock Tree")
        painter.setPen(QColor("#6c7086"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(
            QRectF(10, 400, 880, 20),
            Qt.AlignmentFlag.AlignLeft,
            f"HSE {hse:.0f}MHz / M={m} = {vco_input:.1f}MHz x N={n} = VCO {vco:.0f}MHz / P={p} = SYSCLK {sysclk:.0f}MHz",
        )

    def _draw_node(self, painter, x, y, w, h, title, value, color):
        rect = QRectF(x, y, w, h)
        painter.setBrush(QBrush(QColor("#313244")))
        painter.setPen(QPen(QColor(color), 2))
        painter.drawRoundedRect(rect, 8, 8)

        painter.setPen(QColor(color))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(QRectF(x, y + 4, w, 18), Qt.AlignmentFlag.AlignCenter, title)

        painter.setPen(QColor("#cdd6f4"))
        painter.setFont(QFont("Monospace", 11, QFont.Weight.Bold))
        painter.drawText(QRectF(x, y + 22, w, 28), Qt.AlignmentFlag.AlignCenter, value)

    def _draw_divider(self, painter, x, y, label, color):
        painter.setPen(QPen(QColor(color), 2))
        painter.drawLine(QPointF(x - 10, y), QPointF(x + 10, y))

        painter.setPen(QColor(color))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.drawText(QRectF(x - 25, y - 18, 50, 14), Qt.AlignmentFlag.AlignCenter, label)

        painter.setPen(QPen(QColor("#45475a"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(x - 10, y - 5), QPointF(x - 10, y + 5))
        painter.drawLine(QPointF(x + 10, y - 5), QPointF(x + 10, y + 5))


class ClockTreeDialog(QDialog):
    def __init__(self, calc_output: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Clock Tree Visualizer")
        self.setMinimumWidth(950)
        self.setMinimumHeight(500)
        self.setStyleSheet(DARK_THEME_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("  Clock Tree Diagram")
        header.setStyleSheet(
            "background: #181825; color: #89b4fa; font-size: 16px;"
            " font-weight: bold; padding: 12px 16px; border-bottom: 1px solid #313244;"
        )
        layout.addWidget(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #181825; }")
        canvas = ClockTreeCanvas(calc_output)
        scroll.setWidget(canvas)
        layout.addWidget(scroll)

        btn_layout = __import__("PySide6.QtWidgets", fromlist=["QHBoxLayout"]).QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("Close")
        close_btn.setObjectName("quit_button")
        close_btn.setFixedWidth(100)
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        btn_layout.setContentsMargins(16, 12, 16, 16)
        layout.addLayout(btn_layout)
