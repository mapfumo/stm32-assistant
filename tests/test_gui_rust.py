from __future__ import annotations

import json

from pygments.lexers import RustLexer

from src.gui.history_sidebar import QueryHistory
from src.gui.main_window import code_panel_mode
from src.gui.syntax import CodeSyntaxHighlighter
from src.gui.workers import StreamingQueryWorker


def test_history_persists_rust_framework(tmp_path):
    path = tmp_path / "history.json"
    history = QueryHistory(path)
    history.add("configure USART2", "F446RE", "Rust", "embassy")

    entries = json.loads(path.read_text())
    assert entries[0]["language"] == "Rust"
    assert entries[0]["rust_framework"] == "embassy"


def test_streaming_worker_prefixes_rust_setup():
    worker = StreamingQueryWorker(
        "http://test",
        "F446RE",
        "configure USART2",
        language="Rust",
        rust_framework="hal",
    )
    result = worker._validate(
        {
            "hal": "hal",
            "ll": "pac",
            "register": "raw",
            "pedagogy": "Explanation",
        }
    )
    assert result["pedagogy"].startswith("Rust setup:\n")
    assert "stm32f4xx-hal" in result["pedagogy"]


def test_code_panel_mode_relabels_rust_outputs():
    assert code_panel_mode("C", None) == ("HAL", "LL", "Register")
    assert code_panel_mode("Rust", "hal") == ("Rust HAL", "PAC", "Raw Register")
    assert code_panel_mode("Rust", "embassy") == ("Embassy", "PAC", "Raw Register")


def test_syntax_highlighter_switches_to_rust():
    highlighter = CodeSyntaxHighlighter()
    highlighter.set_language("Rust")
    assert isinstance(highlighter.lexer, RustLexer)
