# STM32 Assistant

Local AI-powered assistant for STM32 microcontrollers. Ask questions about
STM32 peripherals and get back three parallel code answers — HAL, LL, and
direct register-level — grounded in official ST reference manuals.

## Features

- **RAG over official PDFs**: ingests ST reference manuals (RM0390, RM0453, etc.)
  into a local sqlite store with hybrid keyword + embedding retrieval.
- **Deterministic calculators**: clock PLL, USART baud, I2C timing, ADC sample
  time, and timer PWM math computed exactly and injected into the LLM prompt
  to eliminate arithmetic hallucinations.
- **Three code abstractions**: every answer comes as HAL, LL, and direct
  register C code, plus expert pillars (side effects, resource cost,
  verification) and a pedagogy explanation.
- **Local-first LLM**: works with Ollama or LM Studio via a single
  OpenAI-compatible client. No cloud calls.
- **Desktop GUI**: PySide6 standalone app with syntax-highlighted code panels.
- **Extensible chip support**: add a new STM32 chip by dropping a JSON profile
  in `data/profiles/` — no code changes needed.

## Quickstart

```bash
pip install -e '.[dev]'
stm32-assistant-index
ollama pull qwen2.5-coder:14b-instruct
ollama pull nomic-embed-text
stm32-assistant-api
# or
stm32-assistant-gui
```

See `docs/architecture.md` for the design and `docs/adding_a_chip.md` for
extending chip coverage.
