from __future__ import annotations

from typing import Any

from src.profiles import load_profile

TROUBLESHOOT_PATTERNS: dict[str, dict[str, Any]] = {
    "usart": {
        "triggers": ["usart", "uart", "serial", "lpuart"],
        "steps": [
            {
                "check": "Peripheral clock enabled",
                "detail": "Verify RCC->APBxENR has the USART bit set. Without the clock, the peripheral registers won't respond.",
                "register": "RCC->APB1ENR or RCC->APB2ENR",
                "test": "Read back the enable bit — it should read 1.",
            },
            {
                "check": "GPIO configured as Alternate Function",
                "detail": "TX pin must be AF mode (MODER = 10), RX pin must be AF mode. Check AFR register for the correct AF number.",
                "register": "GPIOx->MODER and GPIOx->AFR[]",
                "test": "MODER bits for TX/RX pins should be 10 (AF mode). AFR should match the USART AF mapping.",
            },
            {
                "check": "Baud rate register (BRR) correct",
                "detail": "BRR = APB_CLOCK / BAUD_RATE. Mismatched baud is the #1 cause of garbage data.",
                "register": "USARTx->BRR",
                "test": "Calculate expected BRR and compare. Error should be < 2%.",
            },
            {
                "check": "USART enabled (UE bit)",
                "detail": "The USART peripheral must be enabled after configuration. UE bit in CR1.",
                "register": "USARTx->CR1 bit 13 (UE)",
                "test": "Read CR1, bit 13 should be 1.",
            },
            {
                "check": "TE/RE bits set for transmit/receive",
                "detail": "TE (transmitter enable) and RE (receiver enable) must be set in CR1.",
                "register": "USARTx->CR1 bits 3 (TE) and 2 (RE)",
                "test": "Read CR1, TE and RE should be set.",
            },
            {
                "check": "No overrun errors (ORE flag)",
                "detail": "If ORE is set in SR, data was lost. Clear it by reading SR then DR.",
                "register": "USARTx->SR bit 3 (ORE)",
                "test": "Read SR, check ORE. If set, read DR to clear.",
            },
            {
                "check": "NVIC interrupt enabled (if using interrupts)",
                "detail": "If using interrupts, the NVIC channel must be enabled and priority set.",
                "register": "NVIC->ISER[] and NVIC->IP[]",
                "test": "Check ISER has the USART IRQ bit set.",
            },
            {
                "check": "Correct APB bus clock",
                "detail": "USART baud is derived from APB clock. If the system clock is misconfigured, baud will be wrong.",
                "register": "RCC->CFGR (SWS bits) and RCC->CFGR (PPRE1/PPRE2)",
                "test": "Verify SYSCLK source and APB prescalers match your design.",
            },
        ],
    },
    "i2c": {
        "triggers": ["i2c", "twi", "smbus"],
        "steps": [
            {
                "check": "Peripheral clock enabled",
                "detail": "RCC->APB1ENR must have the I2C bit set.",
                "register": "RCC->APB1ENR",
                "test": "Read back the enable bit.",
            },
            {
                "check": "GPIO configured as Alternate Function Open-Drain",
                "detail": "I2C SCL and SDA pins must be AF mode + open-drain. This is required for I2C bus signaling.",
                "register": "GPIOx->MODER (AF mode), GPIOx->OTYPER (open-drain), GPIOx->AFR[]",
                "test": "MODER = 10, OTYPER = 1, AFR = correct I2C AF number.",
            },
            {
                "check": "Pull-up resistors present",
                "detail": "I2C bus requires external pull-up resistors on SDA and SCL (typically 4.7kΩ to 10kΩ). Internal pull-ups are usually too weak.",
                "register": "External hardware",
                "test": "Measure SDA/SCL with oscilloscope — should idle high.",
            },
            {
                "check": "Timing register (CCR/TIMINGR) correct",
                "detail": "I2C timing must match the target speed. Wrong CCR causes SCL frequency errors.",
                "register": "I2Cx->CCR (v1) or I2Cx->TIMINGR (v2)",
                "test": "Calculate expected CCR and compare.",
            },
            {
                "check": "I2C enabled (PE bit)",
                "detail": "Peripheral enable bit must be set after configuration.",
                "register": "I2Cx->CR1 bit 0 (PE)",
                "test": "Read CR1, PE should be 1.",
            },
            {
                "check": "7-bit address format correct",
                "detail": "STM32 I2C uses 7-bit addresses, but many sensors document 8-bit addresses (7-bit << 1). Verify the address format.",
                "register": "I2Cx->CR2 or OAR1",
                "test": "Check if your sensor datasheet uses 7-bit or 8-bit addressing.",
            },
            {
                "check": "No BUSY flag stuck",
                "detail": "If BUSY flag never clears, the bus may be stuck. Try toggling SCL manually to release it.",
                "register": "I2Cx->SR2 bit 1 (BUSY) or I2Cx->ISR bit 15 (BUSY)",
                "test": "Read status, BUSY should clear when bus is idle.",
            },
            {
                "check": "NACK handled correctly",
                "detail": "If the slave NACKs, the master must generate a STOP condition. Check AF (acknowledge failure) flag.",
                "register": "I2Cx->SR1 bit 10 (AF) or I2Cx->ISR bit 12 (NACKF)",
                "test": "Check AF flag after each transaction.",
            },
        ],
    },
    "spi": {
        "triggers": ["spi", "miso", "mosi", "sck"],
        "steps": [
            {
                "check": "Peripheral clock enabled",
                "detail": "RCC->APBxENR must have the SPI bit set.",
                "register": "RCC->APB1ENR or RCC->APB2ENR",
                "test": "Read back the enable bit.",
            },
            {
                "check": "GPIO pins configured as AF",
                "detail": "SCK, MISO, MOSI must be AF mode. NSS depends on master/slave mode.",
                "register": "GPIOx->MODER and GPIOx->AFR[]",
                "test": "MODER = 10 for SCK/MISO/MOSI. AFR = correct SPI AF number.",
            },
            {
                "check": "SPI enabled (SPE bit)",
                "detail": "SPI peripheral enable must be set after all configuration is done.",
                "register": "SPIx->CR1 bit 6 (SPE)",
                "test": "Read CR1, SPE should be 1.",
            },
            {
                "check": "Clock polarity and phase (CPOL/CPHA) match slave",
                "detail": "CPOL and CPHA must match the slave device's requirements. Mode 0 (CPOL=0, CPHA=0) is most common.",
                "register": "SPIx->CR1 bits 1 (CPOL) and 0 (CPHA)",
                "test": "Check slave datasheet for SPI mode.",
            },
            {
                "check": "Baud rate prescaler correct",
                "detail": "SPI clock = APB_CLOCK / prescaler. Must not exceed slave's max SCK frequency.",
                "register": "SPIx->CR1 bits 5-3 (BR)",
                "test": "Calculate expected SCK and verify against slave specs.",
            },
            {
                "check": "Data frame size matches",
                "detail": "8-bit or 16-bit mode must match the slave's expectations.",
                "register": "SPIx->CR1 bit 11 (DFF)",
                "test": "DFF=0 for 8-bit, DFF=1 for 16-bit.",
            },
            {
                "check": "RXNE flag checked before reading DR",
                "detail": "Reading DR before RXNE is set returns stale data. Always poll RXNE first.",
                "register": "SPIx->SR bit 0 (RXNE)",
                "test": "Poll SR until RXNE=1, then read DR.",
            },
            {
                "check": "NSS management correct",
                "detail": "In software NSS mode (SSM=1, SSI=1), the master drives NSS. In hardware mode, NSS pin must be managed.",
                "register": "SPIx->CR1 bit 9 (SSM) and bit 8 (SSI)",
                "test": "For master mode: SSM=1, SSI=1 is safest.",
            },
        ],
    },
    "gpio": {
        "triggers": ["gpio", "pin", "led", "button", "toggle"],
        "steps": [
            {
                "check": "GPIO port clock enabled",
                "detail": "Each GPIO port (A, B, C, etc.) has its own clock enable bit in RCC->AHB1ENR.",
                "register": "RCC->AHB1ENR (GPIOxEN bit)",
                "test": "Read back the enable bit for the port you're using.",
            },
            {
                "check": "Pin mode correct (MODER)",
                "detail": "00=Input, 01=Output, 10=Alternate Function, 11=Analog. Most LED/button issues are wrong MODER.",
                "register": "GPIOx->MODER (2 bits per pin)",
                "test": "For an LED: MODER should be 01. For a button: 00 (input).",
            },
            {
                "check": "Output type correct (OTYPER)",
                "detail": "0=Push-Pull, 1=Open-Drain. LEDs need Push-Pull.",
                "register": "GPIOx->OTYPER (1 bit per pin)",
                "test": "For LED: OTYPER should be 0 (push-pull).",
            },
            {
                "check": "Pull-up/Pull-down configured (PUPDR)",
                "detail": "Buttons typically need a pull-up or pull-down. 01=Pull-Up, 10=Pull-Down, 00=No Pull.",
                "register": "GPIOx->PUPDR (2 bits per pin)",
                "test": "For a button to GND: PUPDR=01 (pull-up).",
            },
            {
                "check": "Correct pin number in calculations",
                "detail": "Pin 5 uses MODER bits 10-11, ODR bit 5, BSRR bit 5. Verify the bit position math.",
                "register": "GPIOx->MODER, ODR, BSRR",
                "test": "For pin N: MODER bits = 2*N and 2*N+1, ODR bit = N.",
            },
            {
                "check": "Using ODR vs BSRR correctly",
                "detail": "ODR reads/writes the full register. BSRR is atomic — write 1 to set (bits 0-15) or reset (bits 16-31). Use BSRR for atomic toggles.",
                "register": "GPIOx->ODR vs GPIOx->BSRR",
                "test": "To set pin 5: BSRR = (1<<5). To reset: BSRR = (1<<21).",
            },
        ],
    },
    "clock": {
        "triggers": ["clock", "sysclk", "hse", "hsi", "pll", "frequency", "mhz"],
        "steps": [
            {
                "check": "HSE oscillator started (HSERDY)",
                "detail": "After enabling HSE, wait for HSERDY flag before proceeding. The crystal needs time to stabilize.",
                "register": "RCC->CR bit 17 (HSERDY)",
                "test": "Poll RCC->CR until HSERDY=1. Timeout after ~100ms.",
            },
            {
                "check": "PLL input divider (PLLM) correct",
                "detail": "VCO input = HSE / PLLM. ST recommends 2MHz for optimal jitter. For 8MHz HSE: PLLM=4.",
                "register": "RCC->PLLCFGR bits 5-0 (PLLM)",
                "test": "Verify VCO input = HSE / PLLM is in the recommended range (1-2 MHz for F4).",
            },
            {
                "check": "VCO frequency in valid range",
                "detail": "VCO = VCO_input × PLLN. Must be within the chip's VCO range (100-432 MHz for F446).",
                "register": "RCC->PLLCFGR bits 14-6 (PLLN)",
                "test": "Calculate VCO and check against datasheet limits.",
            },
            {
                "check": "PLL output divider (PLLP) gives target SYSCLK",
                "detail": "SYSCLK = VCO / PLLP. P can be 2, 4, 6, or 8. Verify the result doesn't exceed max SysClk.",
                "register": "RCC->PLLCFGR bits 17-16 (PLLP)",
                "test": "SYSCLK = VCO / PLLP. Must be ≤ max_sysclk_mhz.",
            },
            {
                "check": "Flash latency set BEFORE switching clock",
                "detail": "Flash wait states must be configured before switching to the higher clock. Otherwise the CPU will crash fetching instructions.",
                "register": "FLASH->ACR bits 2-0 (LATENCY)",
                "test": "Set latency BEFORE switching SYSCLK source. For 180MHz: latency=5.",
            },
            {
                "check": "PLL locked (PLLRDY) before switching",
                "detail": "After enabling PLL, wait for PLLRDY before selecting PLL as SYSCLK source.",
                "register": "RCC->CR bit 25 (PLLRDY)",
                "test": "Poll RCC->CR until PLLRDY=1.",
            },
            {
                "check": "APB prescalers correct for peripheral clocks",
                "detail": "APB1 max is typically 45MHz, APB2 max is 90MHz (F446). HCLK max = SYSCLK. Set prescalers BEFORE switching clock.",
                "register": "RCC->CFGR bits 10-7 (PPRE1) and 13-11 (PPRE2)",
                "test": "Verify APB1 ≤ 45MHz, APB2 ≤ 90MHz, AHB ≤ 180MHz.",
            },
            {
                "check": "Voltage scale set for high frequencies",
                "detail": "For F446 at 180MHz, VOS (voltage scale) must be set to Scale 1. Lower scales limit max frequency.",
                "register": "PWR->CR bits 15-14 (VOS)",
                "test": "For >168MHz: VOS = 11 (Scale 1).",
            },
        ],
    },
    "timer": {
        "triggers": ["timer", "pwm", "tim1", "tim2", "tim3", "tim4", "tim8", "counter"],
        "steps": [
            {
                "check": "Timer clock enabled",
                "detail": "Each timer has a clock enable bit in RCC->APBxENR.",
                "register": "RCC->APB1ENR or RCC->APB2ENR",
                "test": "Read back the enable bit for your timer.",
            },
            {
                "check": "Prescaler (PSC) and auto-reload (ARR) correct",
                "detail": "PWM frequency = TIMER_CLOCK / ((PSC+1) × (ARR+1)). Verify against your target.",
                "register": "TIMx->PSC and TIMx->ARR",
                "test": "Calculate expected frequency and compare.",
            },
            {
                "check": "Capture/Compare mode set to PWM (CCMR)",
                "detail": "For PWM output, CCMR must be configured for PWM mode 1 (OCxM=110) or PWM mode 2 (OCxM=111).",
                "register": "TIMx->CCMR1/CCMR2 bits OCxM",
                "test": "OCxM should be 110 (PWM mode 1) for standard PWM.",
            },
            {
                "check": "Capture/Compare enable (CCER)",
                "detail": "The output channel must be enabled in CCER (CCxE bit).",
                "register": "TIMx->CCER bits CCxE",
                "test": "CCxE should be 1 for the active channel.",
            },
            {
                "check": "Main output enabled (MOE) for advanced timers",
                "detail": "TIM1 and TIM8 require the main output enable (MOE) bit in BDTR. Without it, PWM outputs stay inactive.",
                "register": "TIMx->BDTR bit 15 (MOE)",
                "test": "For TIM1/TIM8: BDTR MOE must be 1.",
            },
            {
                "check": "Timer started (CEN bit)",
                "detail": "The counter enable bit must be set to start the timer.",
                "register": "TIMx->CR1 bit 0 (CEN)",
                "test": "Read CR1, CEN should be 1.",
            },
            {
                "check": "GPIO configured as AF for PWM pin",
                "detail": "The PWM output pin must be in AF mode with the correct timer AF mapping.",
                "register": "GPIOx->MODER and GPIOx->AFR[]",
                "test": "MODER=10, AFR = timer AF number for the pin.",
            },
            {
                "check": "CCR value gives correct duty cycle",
                "detail": "Duty cycle = CCR / (ARR + 1) × 100%. Verify the ratio matches your target.",
                "register": "TIMx->CCR1/CCR2/CCR3/CCR4",
                "test": "Duty = CCR / (ARR+1). Should match target duty cycle.",
            },
        ],
    },
    "adc": {
        "triggers": ["adc", "analog", "conversion", "sample"],
        "steps": [
            {
                "check": "ADC clock enabled",
                "detail": "ADC clock must be enabled in RCC->APB2ENR.",
                "register": "RCC->APB2ENR (ADCEN bit)",
                "test": "Read back the enable bit.",
            },
            {
                "check": "ADC enabled (ADON bit)",
                "detail": "The ADC must be powered on by setting ADON in CR2. First set enables the ADC, second set starts conversion.",
                "register": "ADCx->CR2 bit 0 (ADON)",
                "test": "Read CR2, ADON should be 1.",
            },
            {
                "check": "GPIO configured as Analog mode",
                "detail": "The ADC input pin must be in Analog mode (MODER=11) to connect it to the ADC.",
                "register": "GPIOx->MODER (11 = analog)",
                "test": "MODER bits for the pin should be 11.",
            },
            {
                "check": "Channel sequence correct",
                "detail": "The channel must be configured in the sequence registers (SQR3 for first channel). Verify the channel number matches the pin.",
                "register": "ADCx->SQR3 (first 5 bits = channel number)",
                "test": "SQR3 should contain the correct ADC channel number.",
            },
            {
                "check": "Sample time configured",
                "detail": "Each channel has a programmable sample time in SMPR registers. Too short = inaccurate readings.",
                "register": "ADCx->SMPR1/SMPR2",
                "test": "Verify sample time ≥ the source impedance requirement.",
            },
            {
                "check": "EOC flag polled before reading DR",
                "detail": "After starting conversion, poll the End of Conversion (EOC) flag before reading the data register.",
                "register": "ADCx->SR bit 1 (EOC)",
                "test": "Poll SR until EOC=1, then read DR.",
            },
            {
                "check": "ADC calibration done",
                "detail": "Some STM32 ADCs require calibration before first use. Check the CR2 ADCAL bit.",
                "register": "ADCx->CR2 bit 2 (ADCAL) or ADCx->CR bit 31 (ADCAL) for newer chips",
                "test": "Run calibration, wait for ADCAL to clear.",
            },
            {
                "check": "Reference voltage correct",
                "detail": "ADC uses VREF (typically 3.3V). Verify the VREF pin is connected and stable.",
                "register": "External hardware",
                "test": "Measure VREF with a multimeter — should be 3.3V ± tolerance.",
            },
        ],
    },
}


class Troubleshooter:
    def __init__(self) -> None:
        self._patterns = TROUBLESHOOT_PATTERNS

    def detect_peripheral(self, query: str) -> str | None:
        q_lower = query.lower()
        for peripheral, config in self._patterns.items():
            for trigger in config["triggers"]:
                if trigger in q_lower:
                    return peripheral
        return None

    def diagnose(self, chip: str, query: str) -> dict[str, Any] | None:
        peripheral = self.detect_peripheral(query)
        if not peripheral:
            return None

        pattern = self._patterns[peripheral]
        steps = pattern["steps"]

        chip_context = self._get_chip_context(chip, peripheral)
        if chip_context:
            for step in steps:
                for key, value in chip_context.items():
                    if key in step.get("register", "").lower():
                        step["chip_specific"] = value

        return {
            "peripheral": peripheral,
            "chip": chip,
            "step_count": len(steps),
            "steps": steps,
        }

    def _get_chip_context(self, chip: str, peripheral: str) -> dict[str, str] | None:
        try:
            profile = load_profile(chip)
            peripherals = profile.get("peripherals", {})
            if peripheral in peripherals:
                entries = peripherals[peripheral]
                context: dict[str, str] = {}
                for entry in entries:
                    name = entry.get("name", "").lower()
                    apb = entry.get("apb", "").lower()
                    context[name] = f"Clock: {apb}, Max: {entry.get('max_clock_mhz', 'N/A')} MHz"
                return context
        except FileNotFoundError:
            pass
        return None
