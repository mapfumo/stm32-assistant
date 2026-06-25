# STM32 Assistant — User Manual

A local AI-powered assistant for STM32 microcontrollers. Ask questions about
peripherals and get back three parallel code answers — HAL, LL, and direct
register-level — grounded in official ST reference manuals, with deterministic
math for clock/baud/timing calculations.

---

## Table of Contents

1. [Installation](#installation)
2. [Quickstart](#quickstart)
3. [Running the API Server](#running-the-api-server)
4. [Running the Desktop GUI](#running-the-desktop-gui)
5. [Indexing PDFs](#indexing-pdfs)
6. [Supported Chips](#supported-chips)
7. [Asking Questions](#asking-questions)
8. [GUI Features](#gui-features)
9. [Clock Tree Visualizer](#clock-tree-visualizer)
10. [Peripheral Troubleshooter](#peripheral-troubleshooter)
11. [Register Visualizer](#register-visualizer)
12. [Query History](#query-history)
13. [Lessons](#lessons)
14. [Conversations](#conversations)
15. [API Reference](#api-reference)
16. [Configuration](#configuration)
17. [Testing](#testing)
18. [Troubleshooting](#troubleshooting)

---

## Installation

### Prerequisites

- Python 3.12+
- [Ollama](https://ollama.com) or [LM Studio](https://lmstudio.ai) running locally
- An NVIDIA GPU with at least 6 GB VRAM (recommended for `qwen2.5-coder:14b-instruct`)

### Install

```bash
git clone <repo-url> stm32-assistant
cd stm32-assistant
pip install -e '.[dev]'
```

### Pull LLM models

If using Ollama:

```bash
ollama pull qwen2.5-coder:14b-instruct
ollama pull nomic-embed-text
```

If using LM Studio, download `qwen2.5-coder-14b-instruct` (Q4_K_M or smaller)
and `nomic-embed-text` through the LM Studio UI, then start the local server.

---

## Quickstart

```bash
# 1. Build page and structured register data
stm32-assistant-bootstrap

# 2. Start the API server
stm32-assistant-api

# 3. In another terminal, test a query
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"chip_part": "F446RE", "query": "configure system clock for 180 MHz"}'
```

Or launch the desktop GUI:

```bash
./run.sh
```

---

## Running the API Server

Start the server with the console script:

```bash
stm32-assistant-api
```

Or with uvicorn directly (useful for development):

```bash
uvicorn src.api.app:app --reload --port 8000
```

The API is available at `http://localhost:8000`. Interactive docs (Swagger UI)
are at `http://localhost:8000/docs`.

---

## Running the Desktop GUI

```bash
stm32-assistant-gui
```

The GUI window has:

- **Chip selector** — dropdown with supported chips (F446RE, WL5x)
- **Language selectors** — C, C++, or Rust radio buttons
- **Rust framework** — HAL or Embassy, shown only when Rust is selected
- **LLM backend** — Ollama or LM Studio dropdown
- **Query box** — type your question
- **Ask button** — sends the query to the API
- **Three code panels** — HAL/LL/Register for C and C++; Rust HAL or
  Embassy/PAC/Raw Register for Rust
- **Expert Pillars panel** — side effects, resource cost, verification
- **Pedagogy panel** — short technical explanation

The GUI requires the API server to be running on `http://127.0.0.1:8000`.
Start the API first, then launch the GUI.

---

## Indexing PDFs

Source checkouts include reference manual PDFs in `data/pdfs/`. Packaged
installations require you to place the manuals in the configured data
directory before indexing. To index them into the sqlite database:

```bash
stm32-assistant-index
```

This will:
- Extract text from each PDF using pypdf
- Store pages in the `pages` table with FTS5 full-text indexing
- Skip PDFs that haven't changed (incremental by SHA256 hash)

To index only a few pages for testing:

```bash
stm32-assistant-index --max-pages 10
```

To index PDFs from a custom directory:

```bash
stm32-assistant-index --pdfs-dir /path/to/pdfs
```

### Extracting structured registers

After indexing pages, extract structured register definitions (bit-fields,
offsets, reset values) using pdfplumber:

```bash
python -m src.parser.register_extractor
```

This populates the `registers` table, queryable via the API at
`/api/registers/{name}`.

### Embedding pages (for semantic search)

Hybrid retrieval uses embeddings to rerank keyword search results. To index
embeddings (requires Ollama running with `nomic-embed-text`):

```bash
stm32-assistant-bootstrap --embeddings
```

This takes ~30-60 minutes for ~2800 pages on a typical GPU. The system works
without embeddings (falls back to keyword-only search), so this step is
optional but recommended for better recall.

## Lessons

Click **Lessons** to open the structured learning hub. It includes conceptual
guides, register details, configuration sequences, and exercises for GPIO,
clocks, USART, I2C, SPI, timers, ADC, interrupts, and DMA.

## Conversations

Follow-up questions in the same GUI session include recent conversation turns.
Click **New Chat** to clear that context. Selecting a saved history item or
changing the LLM backend also starts a new conversation.

---

## Supported Chips

| Chip | Family | Core | Max SysClk | Reference Manual |
|---|---|---|---|---|
| F446RE | F4 | Cortex-M4F | 180 MHz | RM0390 |
| WL5x | WL | Cortex-M4F | 48 MHz | RM0453 |

### Adding a new chip

See [`docs/adding_a_chip.md`](adding_a_chip.md) for instructions. In short:
drop a JSON profile in `data/profiles/`, copy the reference manual PDF to
`data/pdfs/`, and reindex. No code changes required.

---

## Asking Questions

### What kinds of questions work well

The assistant handles queries about STM32 peripheral configuration. It
returns three code variants (HAL, LL, register-level) plus expert pillars
and a pedagogy explanation.

**Clock configuration:**

> Configure the system clock for 180 MHz using HSE 8 MHz on F446RE

The `ClockPllCalculator` computes exact PLL values (M=4, N=180, P=2,
latency=5) and injects them into the prompt so the LLM doesn't hallucinate
arithmetic.

**USART baud:**

> Configure USART2 for 115200 baud on F446RE

The `UsartBaudCalculator` computes BRR=390, actual baud=115236.88,
error=0.032%.

**I2C timing:**

> Configure I2C1 for 100 kHz standard mode on F446RE

The `I2cTimingCalculator` computes CCR=225, TRISE=46 for v1 I2C, or the
TIMINGR register value for v2 I2C (WL5x).

**ADC sample time:**

> Configure ADC1 for 12-bit resolution with 15 cycle sample time on F446RE

The `AdcSampleCalculator` computes total conversion time and sample rate.

**Timer PWM:**

> Configure TIM1 for 1 kHz PWM at 50% duty cycle on F446RE

The `TimerPwmCalculator` computes PSC, ARR, and CCR values.

**Register lookup:**

> What are the bit fields of RCC_PLLCFGR?

Use the API directly:

```bash
curl http://localhost:8000/api/registers/RCC_PLLCFGR
```

### Query tips

- Include the peripheral name (e.g. "USART2", "I2C1", "TIM1") for targeted results
- Include the target frequency/baud/speed for calculator activation
- Mention the chip family if querying about family-specific behavior
- For register-level questions, include the register name (e.g. "RCC_PLLCFGR")
- For bitwise operations: "set bits 10-11 of GPIOA_MODER to 01"

---

## GUI Features

The desktop GUI includes several tools beyond the query box:

| Button | Color | Description |
|---|---|---|
| **Ask** | Blue | Submit query (or press Enter) |
| **Clock Tree** | Purple | Visual clock flow diagram with computed frequencies |
| **Troubleshoot** | Red | Step-by-step peripheral diagnostic checklist |
| **Help** | Blue | In-app quick guide for all features |
| **Register Lookup** | Green | 32-bit register bit-field visualizer |
| **Quit** | Red | Close the application |

### Deterministic Math Bar

When a calculator matches your query, an orange bar appears showing the exact
computed values injected into the LLM prompt. This proves the math is correct
before the LLM even starts generating code.

### Streaming Display

Code appears live in the HAL tab as the LLM generates it. When complete, all
three tabs (HAL/LL/Register), pillars, and pedagogy are populated.

---

## Clock Tree Visualizer

Click the **Clock Tree** button to see a visual diagram of the clock tree
with computed frequencies on each node:

```
HSE 8MHz → /M=4 → 2MHz → ×N=180 → 360MHz VCO → /P=2 → 180MHz SYSCLK
                                                              ↓
                                          AHB /1 → 180MHz HCLK
                                                              ↓
                                              APB1 /4 → 45MHz | APB2 /2 → 90MHz
```

**Usage:**
1. Ask a clock-related query first (e.g. "configure clock for 180 MHz")
2. Click the purple **Clock Tree** button
3. The diagram shows the full clock path with your exact computed values

This visual helps you understand *why* PLLM=4, *where* 45MHz comes from, and
how the clock tree branches to peripherals.

---

## Peripheral Troubleshooter

Click the red **Troubleshoot** button and select a peripheral to get a
step-by-step diagnostic checklist. Each step includes:

- **What to check** (e.g. "Peripheral clock enabled")
- **Why it matters** (detailed explanation)
- **Which register to read** (e.g. `RCC->APB1ENR`)
- **How to test it** (expected values)

**Supported peripherals:**

| Peripheral | Steps | Common Issues Covered |
|---|---|---|
| USART/UART | 8 | Clock enable, GPIO AF, baud, UE/TE/RE, ORE, NVIC |
| I2C | 8 | Clock enable, AF open-drain, pull-ups, timing, PE, address, BUSY, NACK |
| SPI | 8 | Clock enable, AF, SPE, CPOL/CPHA, baud, DFF, RXNE, NSS |
| GPIO | 6 | Clock enable, MODER, OTYPER, PUPDR, bit math, ODR vs BSRR |
| Clock/PLL | 8 | HSERDY, PLLM, VCO range, PLLP, flash latency, PLLRDY, prescalers, VOS |
| Timer/PWM | 8 | Clock enable, PSC/ARR, CCMR PWM mode, CCER, MOE, CEN, AF, CCR |
| ADC | 8 | Clock enable, ADON, analog mode, channel, sample time, EOC, calibration, VREF |

This is a **deterministic knowledge base** — not LLM-generated. The steps are
curated from common STM32 debugging experience and the reference manual.

---

## Register Visualizer

Click the green **Register Lookup** button and type a register name to see
a 32-bit grid visualization with color-coded bit fields and a legend showing
each field's name, bit range, and description.

**Usage:**
```
Type: RCC_PLLCFGR    → shows PLLM, PLLN, PLLP, PLLQ, PLLR, PLLSRC fields
Type: RCC_CR         → shows PLLON, PLLRDY, HSEON, HSERDY, HSEBYP, CSSON, etc.
Type: GPIOA_MODER    → shows port mode bits
```

Works with partial names too — `RCC_PLL` will match `RCC_PLLCFGR`.

Data comes from the 555 registers extracted from the reference manuals.

---

## Query History

The left sidebar shows your last 50 queries with chip and date.

- **Double-click** any entry to reload it into the query box
- Click the **★** button to star important queries (starred items appear at top)
- Click **Clear** to wipe all history
- History persists between sessions in `data/query_history.json`

---

## API Reference

### `POST /api/query`

Submit a query and get a structured response.

**Request:**

```json
{
  "chip_part": "F446RE",
  "query": "configure system clock for 180 MHz",
  "language": "C",
  "rust_framework": null,
  "backend": "ollama",
  "conversation": []
}
```

`language` accepts `C`, `C++`, or `Rust`. Rust requests may set
`rust_framework` to `hal` or `embassy`; omitted Rust frameworks default to
`hal`. `backend` and `model` are request-local overrides. `conversation` accepts
recent `user` turns with `query` and `assistant` turns with `hal`, `ll`,
`register`, and `pedagogy`.

The response schema does not change in Rust mode. `hal` contains Rust HAL or
Embassy code, `ll` contains PAC code, and `register` contains unsafe
raw-register Rust. The pedagogy starts with the pinned Cargo dependency,
target triple, and any device assumption from the chip profile.

**Response:**

```json
{
  "hal": "HAL_RCC_OscConfig(&osc_init); ...",
  "ll": "LL_RCC_PLL_ConfigDomain_SYS(...); ...",
  "register": "RCC->PLLCFGR = 0x24003010; ...",
  "expert_pillars": {
    "side_effect": "Flash latency must be increased to 5 wait states",
    "resource_cost": "~2KB Flash, 0 SRAM",
    "verification": "Check RCC->CR & RCC_CR_PLLRDY"
  },
  "pedagogy": "The PLL multiplies HSE by N/M and divides by P..."
}
```

### `POST /api/query/stream`

Same as `/api/query` but returns a streaming response (SSE format).

### `GET /api/health`

Check if the LLM backend is reachable.

```json
{
  "status": "healthy",
  "model": "qwen2.5-coder:14b-instruct",
  "message": ""
}
```

### `GET /api/manuals`

List indexed reference manual PDFs.

```json
[
  {
    "filename": "rm0390-stm32f446xx-...pdf",
    "sha256": "abc123...",
    "page_count": 1321,
    "indexed_at": "2026-06-22T20:33:00+00:00"
  }
]
```

### `GET /api/registers/{name}`

Look up a register by name (supports partial matching).

```bash
curl http://localhost:8000/api/registers/RCC_PLLCFGR
```

```json
[
  {
    "name": "RCC_PLLCFGR",
    "pdf": "rm0390-stm32f446xx-...pdf",
    "page": 128,
    "offset": "0x04",
    "reset_value": "0x24003010",
    "description": "6.3.2 RCC PLL configuration register (RCC_PLLCFGR)",
    "bits": [
      {"bits": "30:28", "name": "PLLR", "description": "Main PLL division factor for I2Ss..."},
      {"bits": "27:24", "name": "PLLQ", "description": "Main PLL division factor for USB..."}
    ]
  }
]
```

### `GET /api/chips`

List supported chip profiles.

```json
["F446RE", "WL5x"]
```

---

## Configuration

All configuration is via environment variables (prefix `STM32_ASSISTANT_`)
or a `.env` file in the project root.

| Variable | Default | Description |
|---|---|---|
| `STM32_ASSISTANT_LLM_BACKEND` | `ollama` | `ollama` or `lmstudio` |
| `STM32_ASSISTANT_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama OpenAI-compatible endpoint |
| `STM32_ASSISTANT_LMSTUDIO_BASE_URL` | `http://localhost:1234/v1` | LM Studio OpenAI-compatible endpoint |
| `STM32_ASSISTANT_LLM_MODEL` | `qwen2.5-coder:14b-instruct` | LLM model name |
| `STM32_ASSISTANT_EMBED_MODEL` | `nomic-embed-text` | Embedding model (Ollama only) |
| `STM32_ASSISTANT_EMBED_BASE_URL` | `http://localhost:11434` | Ollama native endpoint for embeddings |
| `STM32_ASSISTANT_USE_EMBEDDINGS` | `true` | Enable reranking when vectors are available |
| `STM32_ASSISTANT_API_HOST` | `127.0.0.1` | API bind address |
| `STM32_ASSISTANT_API_PORT` | `8000` | API port |
| `STM32_ASSISTANT_API_URL` | `http://127.0.0.1:8000` | GUI API endpoint |
| `STM32_ASSISTANT_LLM_TEMPERATURE` | `0.2` | LLM temperature (low = more deterministic) |
| `STM32_ASSISTANT_LLM_MAX_TOKENS` | `4096` | Max tokens in LLM response |
| `STM32_ASSISTANT_LLM_TIMEOUT_SECONDS` | `120` | LLM request timeout |
| `STM32_ASSISTANT_DATA_DIR` | `data/` | Data directory path |
| `STM32_ASSISTANT_PDFS_DIR` | `data/pdfs/` | PDF source directory |
| `STM32_ASSISTANT_PROFILES_DIR` | `data/profiles/` | Chip profiles directory |
| `STM32_ASSISTANT_DB_PATH` | `data/index.db` | SQLite database path |
| `STM32_ASSISTANT_RETRIEVAL_TOP_K` | `5` | Number of context chunks to retrieve |

### Example `.env` file

```env
STM32_ASSISTANT_LLM_BACKEND=lmstudio
STM32_ASSISTANT_LLM_MODEL=qwen2.5-coder-14b-instruct
STM32_ASSISTANT_LLM_TEMPERATURE=0.1
```

---

## Testing

### Run the default test suite (mocked LLM)

```bash
pytest
```

The default 114-test suite uses mocked LLM calls — no Ollama required.

### Run live tests (requires Ollama)

```bash
pytest -m live
```

These tests hit the real Ollama instance and verify end-to-end query
processing. They are skipped by default.

### Run specific test modules

```bash
pytest tests/test_calculators.py    # calculator math
pytest tests/test_retrieval.py      # keyword + embedding search
pytest tests/test_api.py            # API routes
pytest tests/test_engine.py         # expert engine orchestration
```

### Lint and type check

```bash
ruff check .
ruff format --check .
mypy src
```

---

## Troubleshooting

### "Cannot connect to API" (GUI)

The GUI requires the API server to be running. Start it first:

```bash
stm32-assistant-api
```

Then launch the GUI in a separate terminal.

### "LLM backend not reachable" (health check)

1. Verify Ollama is running: `ollama serve`
2. Verify the model is pulled: `ollama list` (should show `qwen2.5-coder:14b-instruct`)
3. Test the endpoint: `curl http://localhost:11434/v1/models`
4. If using LM Studio, start its local server and ensure the model is loaded

### "Unknown chip" error

The chip must have a profile in `data/profiles/`. Check available chips:

```bash
curl http://localhost:8000/api/chips
```

To add a new chip, see [`docs/adding_a_chip.md`](adding_a_chip.md).

### Embedding indexing is slow

Embedding ~2800 pages takes 30-60 minutes depending on GPU. You can resume
indexing — it picks up where it left off (skips already-embedded pages). The
system works without embeddings (keyword-only search), so this is not blocking.

### Database locked error

If you see "database is locked", another process may be using the DB. Stop
any running API servers or indexing jobs, then retry. The database uses WAL
mode so concurrent reads are fine, but concurrent writes are not.

### Resetting the database

To rebuild the index from scratch:

```bash
rm data/index.db data/index.db-wal data/index.db-shm
stm32-assistant-bootstrap
```

### Out of VRAM

If Ollama fails to load the model due to VRAM limits:

- Use a smaller quantization (e.g. `qwen2.5-coder:7b` instead of `14b`)
- Close other GPU applications
- Reduce context window: `STM32_ASSISTANT_LLM_MAX_TOKENS=2048`
