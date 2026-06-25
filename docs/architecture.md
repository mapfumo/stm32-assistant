# Architecture

## Overview

STM32 Assistant is a local AI-powered assistant for STM32 microcontrollers.
It combines RAG (Retrieval-Augmented Generation) over official ST reference
manual PDFs with deterministic calculators for clock/baud/timing math, then
generates HAL/LL/register-level C code via a local LLM (Ollama or LM Studio).

## Three-layer design

```
User Query
    |
    v
[API/GUI] --> [ExpertEngine]
                   |
                   +--> [Retrieval] (keyword FTS5 + embedding rerank)
                   |        |
                   |        +--> sqlite pages table (FTS5)
                   |        +--> sqlite-vec vec_pages (nomic-embed-text)
                   |
                   +--> [Calculators] (deterministic math)
                   |        |
                   |        +--> clock_pll, usart_baud, i2c_timing,
                   |             adc_sample, timer_pwm
                   |        +--> chip profiles (data/profiles/*.json)
                   |
                   +--> [LLM Client] (OpenAI-compatible)
                            |
                            +--> Ollama (:11434/v1)
                            +--> LM Studio (:1234/v1)
```

## Components

### Parser (`src/parser/`)

- **`bootstrap.py`** — Reproducible local setup for page indexing, register
  extraction, and optional embedding generation.
- **`indexer.py`** — pypdf-based PDF ingestion. SHA256-keyed incremental
  indexing: if a PDF hasn't changed, it's skipped. Pages stored in sqlite
  `pages` table with FTS5 virtual table for full-text search.
- **`register_extractor.py`** — pdfplumber-based structured register
  extraction. Detects register names via regex (`RCC_PLLCFGR` pattern),
  extracts offset, reset value, and bit-field descriptions from prose.
  Stores in `registers` table.
- **`db.py`** — Shared sqlite connection, schema initialization, and
  sqlite-vec extension loading.

### Retrieval (`src/retrieval/`)

- **`keyword.py`** — FTS5 full-text search with BM25 scoring. Extracts
  register names from the query (e.g. `RCC_PLLCFGR`) and boosts pages
  containing exact matches.
- **`embeddings.py`** — `nomic-embed-text` via Ollama API. Stores 768-dim
  vectors in `sqlite-vec` virtual table. Supports incremental indexing.
- **`hybrid.py`** — Orchestrates both: keyword search produces candidates,
  embedding cosine distance reranks them. Falls back to keyword-only if
  embeddings are unavailable.

### Calculators (`src/calculators/`)

Deterministic math that injects exact register values into the LLM prompt,
preventing arithmetic hallucinations.

- **`base.py`** — `Calculator` ABC with `handles(query)` and `calculate()`.
  `CalculatorRegistry` finds matching calculators by keyword.
- **`clock_pll.py`** — PLL M/N/P/VCO calculation + Flash latency.
- **`usart_baud.py`** — BRR divisor, actual baud, error %.
- **`i2c_timing.py`** — v1 (CCR/TRISE) and v2 (TIMINGR) I2C timing.
- **`adc_sample.py`** — Sample time, conversion cycles, sample rate.
- **`timer_pwm.py`** — PSC/ARR/CCR for target frequency and duty cycle.

All calculators read chip parameters from `data/profiles/<PART>.json`.

### Engine (`src/engine/`)

- **`llm_client.py`** — `LLMClient` uses OpenAI-compatible `/v1/chat/completions`
  endpoint. Works with both Ollama and LM Studio. Supports streaming.
  `MockLLMClient` for testing.
- **`prompts.py`** — Jinja2 templates that enforce the JSON response schema:
  `{hal, ll, register, expert_pillars, pedagogy}` for C, C++, Rust HAL, and
  Rust Embassy generation.
- **`expert_engine.py`** — Orchestrates retrieval + calculator + LLM call.
  Parses and validates the JSON response with fallback on malformed output.
- **`lesson_engine.py`** — Curated structured lessons for core STM32 topics.

### API (`src/api/`)

FastAPI application with routes:
- `POST /api/query` — synchronous query
- `POST /api/query/stream` — streaming (SSE)
- `GET /api/health` — LLM backend health check
- `GET /api/manuals` — list indexed PDFs
- `GET /api/registers/{name}` — structured register lookup
- `GET /api/chips` — list supported chip profiles

Blocking LLM and SQLite operations run outside the event loop. Streaming uses
SSE with a queue-backed producer thread.

### GUI (`src/gui/`)

PySide6 desktop application with dark theme (Catppuccin Mocha):
- **History sidebar** — last 50 queries with star/favorite support, persisted to JSON
- Chip selector, language radio (C/C++/Rust), conditional Rust framework
  dropdown, and LLM backend dropdown
- Query input with Ask button (Enter to submit, Shift+Enter for newline)
- **Deterministic math bar** — shows computed calculator values before LLM responds
- **Streaming display** — tokens appear live as the LLM generates
- Three code panels that relabel to Rust HAL or Embassy/PAC/Raw Register and
  switch between C, C++, and Rust syntax highlighting
- Expert pillars and pedagogy panels below
- **Clock Tree Visualizer** — visual diagram of HSE → PLL → SYSCLK → AHB/APB
- **Register Visualizer** — 32-bit grid showing bit fields with descriptions
- **Peripheral Troubleshooter** — step-by-step diagnostic checklists for
  USART, I2C, SPI, GPIO, Clock, Timer, ADC
- **Lessons dialog** — structured peripheral learning hub
- **Conversation context** — recent turns are included in follow-up prompts
- **Help dialog** — built-in quick guide for all features
- Background QThread HTTP worker for non-blocking queries

### Troubleshooter (`src/engine/troubleshooter.py`)

Deterministic peripheral diagnostic engine. Not LLM-based — uses a curated
knowledge base of common issues for each peripheral type. Returns numbered
steps with: what to check, why it matters, which register to read, and how
to test it. Covers 7 peripheral categories with 6-8 steps each.

## Data flow

1. User submits query (e.g. "configure clock for 180 MHz on F446RE")
2. `ExpertEngine` retrieves relevant manual pages via `HybridRetriever`,
   filtered to the chip's reference manual PDF
3. `CalculatorRegistry` runs matching calculators (e.g. `ClockPllCalculator`)
   to produce exact PLL values (M=4, N=180, P=2, latency=5)
4. Jinja2 template renders the prompt with context + calculator output
5. `LLMClient` sends the prompt to Ollama/LM Studio
6. Response JSON is parsed, validated, and returned to the user

## Storage

- `data/index.db` — sqlite database with:
  - `pdfs` table (filename, SHA256, page count, indexed timestamp)
  - `pages` table (pdf, page, header, content) + FTS5 virtual table
  - `registers` table (name, pdf, page, offset, reset_value, bits_json)
  - `vec_pages` virtual table (sqlite-vec, 768-dim embeddings)
- `data/profiles/<PART>.json` — chip-specific parameters
- `data/pdfs/` — source reference manual PDFs
- `data/query_history.json` — persisted query history with starred favorites
