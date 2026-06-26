# Changelog

## v0.1.0-alpha.1 - 2026-06-26

First alpha technical preview.

### Included

- Local OpenAI-compatible LLM backend support for Ollama and LM Studio.
- Hybrid retrieval over indexed ST reference manuals with keyword search and optional embedding rerank.
- Deterministic STM32 calculators for clock PLL, USART baud, I2C timing, ADC sample time, timer PWM, and bit masks.
- FastAPI API with query, streaming query, health, manuals, registers, and chips endpoints.
- PySide6 desktop GUI with side-by-side code panels, query history, lessons, troubleshooting, register visualization, clock tree visualization, and alternate-function lookup.
- C, C++, Rust HAL, Rust Embassy, PAC, and raw-register generation paths.
- Bundled chip profiles for STM32F446RE and STM32WL5x.

### Verified

- Default mocked suite: `125 passed, 6 deselected`.
- Live API suite against a local LLM backend: `6 passed, 125 deselected`.
- Static checks: `ruff check .`, `ruff format --check .`, and `mypy src`.

### Alpha Limitations

- Generated code must still be reviewed against the target board, clock tree, pins, and project HAL/PAC versions.
- Live tests verify end-to-end backend behavior, but they do not prove semantic correctness for every generated code path.
- Wheel installations do not bundle ST reference-manual PDFs; users must provide manuals in the user data PDF directory before bootstrapping.
- Supported chip coverage is intentionally narrow: STM32F446RE and STM32WL5x profiles are included.
