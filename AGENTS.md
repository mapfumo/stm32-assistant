# AGENTS.md

Notes for opencode agents working on this repository.

## Project

STM32 Assistant — local AI assistant for STM32 microcontrollers. RAG over official
ST reference-manual PDFs, deterministic calculators for clock/baud/timing math,
LLM-generated HAL/LL/register-level code via Ollama or LM Studio.

## Environment

- Python 3.12 (do not use 3.10/3.11-only syntax)
- Linux primary; PySide6 GUI is cross-platform
- LLM backend: Ollama (`http://localhost:11434/v1`) or LM Studio (`http://localhost:1234/v1`)
- Default model: `qwen2.5-coder:14b-instruct`
- Embeddings model: `nomic-embed-text` (via Ollama)

## Commands

```bash
# Install (editable)
pip install -e '.[dev]'

# Run tests (mocked LLM, default)
pytest

# Run live tests (requires Ollama running)
pytest -m live

# Lint
ruff check .
ruff format --check .

# Type check
mypy src

# Run API server
stm32-assistant-api
# or
uvicorn src.api.app:app --reload --port 8000

# Run GUI
stm32-assistant-gui

# (Re)index PDFs into data/index.db
stm32-assistant-index
```

## Architecture overview

Three-layer design:

1. **Parser** (`src/parser/`) — pypdf + pdfplumber → sqlite (`data/index.db`).
   Pages table for full-text, registers table for structured bit-fields.
   Incremental by SHA256 of the source PDF.
2. **Retrieval** (`src/retrieval/`) — hybrid: FTS5 keyword filter + sqlite-vec
   embedding rerank via `nomic-embed-text`.
3. **Calculators** (`src/calculators/`) — deterministic math for clock PLL,
   USART baud, I2C timing, ADC sample time, timer PWM. Output is injected
   into the LLM prompt to prevent arithmetic hallucinations.
4. **Engine** (`src/engine/`) — OpenAI-compatible LLM client (works with both
   Ollama and LM Studio), jinja2 prompt templates, expert orchestration.
5. **API** (`src/api/`) — FastAPI: `/query`, `/query/stream`, `/health`,
   `/manuals`, `/registers/{name}`.
6. **GUI** (`src/gui/`) — PySide6 desktop with three code tabs (HAL/LL/Register),
   expert pillars, and pedagogy panel.

## Chip profiles

Chip-specific parameters live in `data/profiles/<PART>.json` (e.g. `F446RE.json`).
Adding a new STM32 chip = drop a new JSON file + reindex its reference manual PDF.
No code changes required for calculators to pick up a new chip.

## Conventions

- No comments in code unless explicitly requested.
- Use pydantic for all data schemas (API + config).
- Path resolution via `src.config.settings`, never hardcoded absolute paths.
- Tests: mocked LLM by default; `@pytest.mark.live` for real Ollama integration.
- Phases were committed in order; preserve that logical structure.
