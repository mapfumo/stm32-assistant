# Adding a New STM32 Chip

Adding C and C++ support for a new STM32 chip requires a JSON profile and the
reference manual PDF. Embedded Rust support additionally requires verified
crate, target, feature, and device metadata in the profile.

## Steps

### 1. Add the reference manual PDF

Copy the ST reference manual PDF into `data/pdfs/`:

```bash
cp ~/Downloads/rm0436-stm32g4xx-*.pdf data/pdfs/
```

### 2. Create the chip profile

Create a JSON file in `data/profiles/` named after the part number
(e.g. `G474RE.json` for STM32G474RE):

```json
{
  "part": "G474RE",
  "family": "G4",
  "core": "Cortex-M4F",
  "manual_pdf": "rm0436-stm32g4xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf",
  "max_sysclk_mhz": 170,
  "vco": { "min_mhz": 96, "max_mhz": 344 },
  "vco_input": { "min_mhz": 4, "max_mhz": 16, "recommended_mhz": 8 },
  "pll": {
    "m_range": [1, 8],
    "n_range": [8, 127],
    "p_values": [2, 3, 5, 7],
    "q_range": [2, 15],
    "r_range": [2, 8]
  },
  "hse_default_mhz": 24,
  "rust": {
    "device": "STM32G474RE",
    "target": "thumbv7em-none-eabihf",
    "hal": {
      "crate": "stm32g4xx-hal",
      "version": "<verified version>",
      "features": ["stm32g474"]
    },
    "pac": {
      "crate": "stm32g4",
      "version": "<verified version>",
      "module": "stm32g474",
      "features": ["stm32g474", "rt"]
    },
    "embassy": {
      "crate": "embassy-stm32",
      "version": "<verified version>",
      "features": ["stm32g474re", "exti", "time", "time-driver-any", "unstable-pac"]
    }
  },
  "flash_latency_table": [
    { "max_sysclk_mhz": 34, "latency_ws": 0 },
    { "max_sysclk_mhz": 68, "latency_ws": 1 },
    { "max_sysclk_mhz": 102, "latency_ws": 2 },
    { "max_sysclk_mhz": 136, "latency_ws": 3 },
    { "max_sysclk_mhz": 170, "latency_ws": 4 }
  ],
  "peripherals": {
    "usart": [
      { "name": "USART1", "apb": "APB2", "max_clock_mhz": 170 },
      { "name": "USART2", "apb": "APB1", "max_clock_mhz": 170 },
      { "name": "USART3", "apb": "APB1", "max_clock_mhz": 170 }
    ],
    "i2c": [
      { "name": "I2C1", "apb": "APB1", "family": "v2", "max_clock_mhz": 170 },
      { "name": "I2C2", "apb": "APB1", "family": "v2", "max_clock_mhz": 170 },
      { "name": "I2C3", "apb": "APB1", "family": "v2", "max_clock_mhz": 170 },
      { "name": "I2C4", "apb": "APB1", "family": "v2", "max_clock_mhz": 170 }
    ],
    "adc": [
      { "name": "ADC1", "bits": 12, "max_ksps": 4000, "apb": "APB2" },
      { "name": "ADC2", "bits": 12, "max_ksps": 4000, "apb": "APB2" }
    ],
    "timer": [
      { "name": "TIM1",  "type": "advanced", "apb": "APB2", "max_clock_mhz": 170 },
      { "name": "TIM2",  "type": "general",  "apb": "APB1", "max_clock_mhz": 170 },
      { "name": "TIM3",  "type": "general",  "apb": "APB1", "max_clock_mhz": 170 },
      { "name": "TIM4",  "type": "general",  "apb": "APB1", "max_clock_mhz": 170 }
    ]
  }
}
```

### 3. Reindex

Rebuild the page and register indexes:

```bash
stm32-assistant-bootstrap
```

The bootstrap command detects the new PDF by SHA256, indexes it, and extracts
structured registers. Existing PDF page data that has not changed is skipped.

### 4. Verify

```bash
# Check the chip appears in the API
curl http://localhost:8000/api/chips
# Should include "G474RE"

# Query the new chip
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"chip_part": "G474RE", "query": "configure clock for 170 MHz"}'
```

## Profile fields reference

| Field | Description |
|---|---|
| `part` | Part number (must match the JSON filename without `.json`) |
| `family` | STM32 family (F4, G4, WL, L0, etc.) |
| `core` | ARM Cortex core |
| `manual_pdf` | Filename of the reference manual in `data/pdfs/` |
| `max_sysclk_mhz` | Maximum system clock frequency |
| `vco.min_mhz` / `vco.max_mhz` | VCO operating range |
| `vco_input.recommended_mhz` | Target VCO input frequency (usually 2 or 8 MHz) |
| `pll.m_range` | PLL M divider range `[min, max]` |
| `pll.n_range` | PLL N multiplier range `[min, max]` |
| `pll.p_values` | Allowed P divider values (e.g. `[2, 4, 6, 8]`) |
| `hse_default_mhz` | Default HSE frequency (Nucleo board typical) |
| `rust` | Verified device, target, HAL/PAC/Embassy crates, versions, and features |
| `flash_latency_table` | Flash wait states by max SysClk |
| `peripherals.usart` | List of USART/UART peripherals with max APB clock |
| `peripherals.i2c` | List of I2C peripherals with family (v1 or v2) |
| `peripherals.adc` | List of ADCs with resolution and max sample rate |
| `peripherals.timer` | List of timers with type and max clock |

## Which calculators use which fields

- **clock_pll**: `max_sysclk_mhz`, `vco`, `vco_input`, `pll`, `hse_default_mhz`, `flash_latency_table`
- **usart_baud**: `peripherals.usart[].max_clock_mhz`
- **i2c_timing**: `peripherals.i2c[].max_clock_mhz`, `peripherals.i2c[].family`
- **adc_sample**: `peripherals.adc[].bits`, `peripherals.adc[].max_ksps`
- **timer_pwm**: `peripherals.timer[].max_clock_mhz`
