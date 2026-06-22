from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from src.gui.theme import DARK_THEME_QSS

HELP_HTML = """
<h2 style="color:#89b4fa;">STM32 Assistant — Quick Guide</h2>

<h3 style="color:#a6e3a1;">How to Ask Questions</h3>
<p>Type your question in the query box and press <b>Enter</b> (or click <b>Ask</b>).
Use <b>Shift+Enter</b> for a new line. The LLM generates code while you watch —
text streams in live.</p>

<h3 style="color:#fab387;">Deterministic Math Bar</h3>
<p>When you ask about clocks, baud rates, I2C, ADC, PWM, or bitwise operations,
an orange bar appears showing the <b>exact computed values</b> that were injected
into the LLM prompt. This prevents the LLM from hallucinating arithmetic.</p>
<p>Example: <code>configure clock for 180 MHz</code> →<br>
<b>DETERMINISTIC MATH → clock_pll: m=4 | n=180 | p=2 | latency_ws=5</b></p>

<h3 style="color:#89b4fa;">Three Code Tabs</h3>
<p>Every response includes three abstraction levels:</p>
<ul>
<li><b style="color:#89b4fa;">HAL</b> — High-level abstraction (HAL_RCC_OscConfig, HAL_UART_Init)</li>
<li><b style="color:#a6e3a1;">LL</b> — Low-level library (LL_RCC_PLL_ConfigDomain_SYS, LL_USART_Enable)</li>
<li><b style="color:#fab387;">Register</b> — Direct register writes (RCC->PLLCFGR = 0x24003010)</li>
</ul>

<h3 style="color:#cba6f7;">Expert Pillars & Pedagogy</h3>
<p><b>Expert Pillars</b> — side effects, resource cost, and verification steps.<br>
<b>Pedagogy</b> — a short technical explanation of how the configuration works.</p>

<h3 style="color:#a6e3a1;">Register Lookup</h3>
<p>Click the green <b>Register Lookup</b> button to open a visual 32-bit grid
of any register in the database. Shows bit-field names, offsets, reset values,
and descriptions — pulled from the official reference manual, no LLM involved.</p>
<p>Try: <code>RCC_PLLCFGR</code>, <code>RCC_CR</code>, <code>GPIOA_MODER</code></p>

<h3 style="color:#cba6f7;">Clock Tree Visualizer</h3>
<p>Click the purple <b>Clock Tree</b> button to see a visual diagram of the
clock tree with computed frequencies on each node. Shows the full path:
HSE → PLLM → VCO Input → PLLN → VCO → PLLP → SYSCLK → AHB → APB1/APB2.</p>
<p>Ask a clock query first (e.g. <code>configure clock for 180 MHz</code>),
then click Clock Tree to see the visual flow.</p>

<h3 style="color:#f38ba8;">Peripheral Troubleshooter</h3>
<p>Click the red <b>Troubleshoot</b> button and select a peripheral to get
a step-by-step diagnostic checklist. Each step shows:</p>
<ul>
<li>What to check (e.g. "Peripheral clock enabled")</li>
<li>Why it matters (detailed explanation)</li>
<li>Which register to read (e.g. RCC->APB1ENR)</li>
<li>How to test it (expected values)</li>
</ul>
<p>Covers: USART, I2C, SPI, GPIO, Clock/PLL, Timer/PWM, ADC.</p>
<p>This teaches <b>debugging methodology</b> — the most valuable skill for
embedded engineers. Follow the steps in order to isolate the problem.</p>

<h3 style="color:#94e2d5;">Query History Sidebar</h3>
<p>The left sidebar shows your last 50 queries. Double-click any entry to
re-run it. Click the <b>★</b> button to star important queries — starred
queries appear at the top. Click <b>Clear</b> to wipe history.</p>
<p>History is saved to <code>data/query_history.json</code> and persists
between sessions.</p>

<h3 style="color:#89b4fa;">Example Queries</h3>
<table style="color:#cdd6f4;">
<tr><td style="color:#fab387;">Clock PLL</td><td><code>configure system clock for 180 MHz using HSE 8 MHz</code></td></tr>
<tr><td style="color:#fab387;">USART Baud</td><td><code>configure USART2 for 115200 baud</code></td></tr>
<tr><td style="color:#fab387;">I2C Timing</td><td><code>configure I2C1 for 400 kHz fast mode</code></td></tr>
<tr><td style="color:#fab387;">Timer PWM</td><td><code>configure TIM1 for 1 kHz PWM at 50% duty cycle</code></td></tr>
<tr><td style="color:#fab387;">ADC Sample</td><td><code>configure ADC1 for 12-bit with 15 cycle sample time</code></td></tr>
<tr><td style="color:#fab387;">Bit Mask</td><td><code>set bits 10-11 of GPIOA_MODER to 01</code></td></tr>
<tr><td style="color:#fab387;">Bit Mask</td><td><code>clear bit 23 of RCC->CR</code></td></tr>
<tr><td style="color:#fab387;">Bit Mask</td><td><code>toggle bit 5 of GPIOA->ODR</code></td></tr>
<tr><td style="color:#fab387;">Conceptual</td><td><code>explain how the PLL works</code></td></tr>
</table>

<h3 style="color:#f9e2af;">Supported Calculators</h3>
<ul>
<li><b>clock_pll</b> — PLL M/N/P divisors, VCO frequency, Flash latency</li>
<li><b>usart_baud</b> — BRR divisor, actual baud rate, error %</li>
<li><b>i2c_timing</b> — CCR + TRISE (v1) or TIMINGR (v2)</li>
<li><b>adc_sample</b> — Conversion cycles, total time, sample rate</li>
<li><b>timer_pwm</b> — PSC, ARR, CCR for target frequency and duty</li>
<li><b>bit_mask</b> — Set/clear/toggle bits with mask generation</li>
</ul>

<h3 style="color:#94e2d5;">Status Indicators</h3>
<p><b>● Green</b> — API healthy, LLM model loaded<br>
<b>● Yellow</b> — API running but LLM backend down<br>
<b>● Red</b> — API server offline (start it with <code>stm32-assistant-api</code>)</p>

<hr style="border-color:#313244;">
<p style="color:#6c7086;font-size:11px;">All math is computed deterministically from chip profiles in data/profiles/.
Adding a new chip = drop a JSON file. See docs/adding_a_chip.md</p>
"""


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("STM32 Assistant — Help")
        self.setMinimumWidth(600)
        self.setMinimumHeight(500)
        self.setStyleSheet(DARK_THEME_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: #1e1e2e; }")

        content = QWidget()
        content.setStyleSheet("background: #1e1e2e; padding: 24px;")
        content_layout = QVBoxLayout(content)

        label = QLabel(HELP_HTML)
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setStyleSheet(
            "QLabel { color: #cdd6f4; font-size: 13px; background: #1e1e2e; }"
            " QLabel h2 { color: #89b4fa; }"
            " QLabel h3 { color: #a6e3a1; }"
            " QLabel code { color: #fab387; font-family: monospace; }"
            " QLabel b { color: #cdd6f4; }"
        )
        content_layout.addWidget(label)

        scroll.setWidget(content)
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
