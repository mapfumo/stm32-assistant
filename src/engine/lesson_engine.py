from __future__ import annotations

from typing import Any

LESSONS: dict[str, dict[str, Any]] = {
    "gpio": {
        "title": "GPIO — General Purpose Input/Output",
        "triggers": ["gpio", "pin", "led", "button", "port"],
        "sections": [
            {
                "heading": "What is GPIO?",
                "content": (
                    "GPIO pins are the simplest interface between the MCU and the outside world. "
                    "Each pin can be configured as input, output, alternate function, or analog. "
                    "On STM32, pins are grouped into ports (A, B, C, D, E, F, G, H) with 16 pins each (0-15)."
                ),
            },
            {
                "heading": "The 4 Configuration Registers",
                "content": (
                    "1. MODER (2 bits per pin): 00=Input, 01=Output, 10=Alternate Function, 11=Analog\n"
                    "2. OTYPER (1 bit per pin): 0=Push-Pull, 1=Open-Drain\n"
                    "3. OSPEEDR (2 bits per pin): 00=Low, 01=Medium, 10=High, 11=Very High\n"
                    "4. PUPDR (2 bits per pin): 00=No Pull, 01=Pull-Up, 10=Pull-Down\n\n"
                    "For pin N: MODER bits are at positions 2*N and 2*N+1.\n"
                    "Example: Pin 5 → MODER bits 10-11, OTYPER bit 5, PUPDR bits 10-11."
                ),
            },
            {
                "heading": "Output Control: ODR vs BSRR",
                "content": (
                    "ODR (Output Data Register): 16-bit, read/write. Bit N controls pin N.\n"
                    "BSRR (Bit Set/Reset Register): Write-only, atomic.\n"
                    "  - Bits 0-15: SET (write 1 to set pin high)\n"
                    "  - Bits 16-31: RESET (write 1 to set pin low)\n\n"
                    "Prefer BSRR for atomic operations — it avoids read-modify-write races.\n"
                    "Example: GPIOA->BSRR = (1<<5) to set PA5 high.\n"
                    "         GPIOA->BSRR = (1<<21) to set PA5 low."
                ),
            },
            {
                "heading": "Reading Input: IDR",
                "content": (
                    "IDR (Input Data Register): Read-only, 16-bit.\n"
                    "Bit N reflects the actual logic level on pin N.\n"
                    "Example: if (GPIOA->IDR & (1<<5)) { /* PA5 is high */ }\n\n"
                    "For buttons: configure as Input + Pull-Up (PUPDR=01). Button to GND.\n"
                    "Read IDR — 0 means button pressed (pulled low), 1 means not pressed."
                ),
            },
            {
                "heading": "Clock Enable — The #1 Beginner Mistake",
                "content": (
                    "Each GPIO port has its own clock enable bit in RCC->AHB1ENR.\n"
                    "If you forget to enable the clock, the port registers won't respond.\n"
                    "This is the most common beginner mistake.\n\n"
                    "Example: RCC->AHB1ENR |= RCC_AHB1ENR_GPIOAEN; // Enable GPIOA clock\n\n"
                    "Always enable the clock BEFORE configuring the port."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries to practice:\n"
                    "1. 'configure GPIOA pin 5 as output push-pull' — LED blink setup\n"
                    "2. 'set bit 5 of GPIOA->BSRR' — atomic pin set\n"
                    "3. 'set bits 10-11 of GPIOA_MODER to 01' — config pin 5 as output\n"
                    "4. 'configure GPIOC pin 13 as input with pull-up' — button input\n"
                    "5. Click Troubleshoot → GPIO for a diagnostic checklist"
                ),
            },
        ],
    },
    "clock": {
        "title": "Clock System — The Heart of the MCU",
        "triggers": ["clock", "pll", "hse", "hsi", "sysclk", "frequency", "mhz", "rcc"],
        "sections": [
            {
                "heading": "Why Clocks Matter",
                "content": (
                    "Every peripheral's frequency is derived from the system clock. "
                    "If your clock is wrong, your UART baud is wrong, your I2C timing is wrong, "
                    "and your PWM frequency is wrong. Clock configuration is the FIRST thing "
                    "you do in any STM32 project."
                ),
            },
            {
                "heading": "Clock Sources",
                "content": (
                    "HSI (High-Speed Internal): 16 MHz RC oscillator, always available, ±1% accuracy.\n"
                    "HSE (High-Speed External): Crystal or external clock, 4-26 MHz, very accurate.\n"
                    "LSI (Low-Speed Internal): 32 kHz, for RTC and IWDG.\n"
                    "LSE (Low-Speed External): 32.768 kHz crystal, for RTC.\n\n"
                    "For precise timing (UART, I2C, USB), always use HSE. HSI is for quick startup."
                ),
            },
            {
                "heading": "The PLL (Phase-Locked Loop)",
                "content": (
                    "The PLL multiplies the input clock to generate higher frequencies.\n"
                    "The formula: SYSCLK = (HSE / M) × N / P\n\n"
                    "Step 1: Divide HSE by M → VCO input (recommend 2 MHz for low jitter)\n"
                    "Step 2: Multiply VCO input by N → VCO output (100-432 MHz for F446)\n"
                    "Step 3: Divide VCO by P → SYSCLK (P can be 2, 4, 6, or 8)\n\n"
                    "Example: HSE=8MHz, M=4, N=180, P=2\n"
                    "  VCO input = 8/4 = 2 MHz\n"
                    "  VCO = 2×180 = 360 MHz\n"
                    "  SYSCLK = 360/2 = 180 MHz ✓"
                ),
            },
            {
                "heading": "Flash Latency — The Silent Killer",
                "content": (
                    "Flash memory can't keep up with high CPU frequencies. You MUST add "
                    "wait states (latency) or the CPU will crash fetching instructions.\n\n"
                    "F446 Flash Latency Table:\n"
                    "  0-30 MHz:   0 WS  (zero wait states)\n"
                    "  30-60 MHz:  1 WS\n"
                    "  60-90 MHz:  2 WS\n"
                    "  90-120 MHz: 3 WS\n"
                    "  120-150 MHz: 4 WS\n"
                    "  150-180 MHz: 5 WS\n\n"
                    "CRITICAL: Set Flash latency BEFORE switching to the higher clock.\n"
                    "If you switch first, the CPU crashes immediately."
                ),
            },
            {
                "heading": "Bus Prescalers: AHB, APB1, APB2",
                "content": (
                    "SYSCLK feeds the AHB bus (HCLK). HCLK branches to APB1 and APB2.\n"
                    "Each has a maximum frequency:\n"
                    "  AHB (HCLK): up to 180 MHz (depends on chip)\n"
                    "  APB1 (PCLK1): up to 45 MHz (F446) — USART2/3/4/5, I2C, TIM2-7\n"
                    "  APB2 (PCLK2): up to 90 MHz (F446) — USART1/6, SPI1, TIM1/8/9-11\n\n"
                    "Set prescalers in RCC->CFGR BEFORE switching the clock source.\n"
                    "AHB /1, APB1 /4, APB2 /2 is standard for 180 MHz."
                ),
            },
            {
                "heading": "Configuration Sequence (Critical Order)",
                "content": (
                    "1. Enable HSE, wait for HSERDY\n"
                    "2. Configure voltage scaling (PWR->CR VOS) for high frequencies\n"
                    "3. Configure PLL (PLLCFGR: M, N, P, Q, source)\n"
                    "4. Enable PLL, wait for PLLRDY\n"
                    "5. Set Flash latency (FLASH->ACR) — BEFORE switching!\n"
                    "6. Set bus prescalers (RCC->CFGR: HPRE, PPRE1, PPRE2)\n"
                    "7. Switch SYSCLK source to PLL (RCC->CFGR: SW)\n"
                    "8. Wait for SWS to confirm PLL is active\n\n"
                    "Getting the order wrong = instant crash. Step 5 before 7 is critical."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure system clock for 180 MHz using HSE 8 MHz'\n"
                    "2. Ask again with 84 MHz — compare the Flash latency\n"
                    "3. Click Clock Tree to see the visual diagram\n"
                    "4. Click Troubleshoot → Clock / PLL for debugging steps\n"
                    "5. Switch to WL5x and ask 'configure clock for 48 MHz using HSE 32 MHz'"
                ),
            },
        ],
    },
    "usart": {
        "title": "USART — Universal Synchronous/Asynchronous Receiver Transmitter",
        "triggers": ["usart", "uart", "serial", "baud", "lpuart"],
        "sections": [
            {
                "heading": "What is USART?",
                "content": (
                    "USART is a serial communication interface. It sends data one bit at a time "
                    "over a TX line and receives on an RX line. The baud rate defines how many "
                    "bits per second are transmitted.\n\n"
                    "Common uses: debug output (printf over UART), GPS modules, Bluetooth modules, "
                    "communication between microcontrollers."
                ),
            },
            {
                "heading": "The Baud Rate Formula",
                "content": (
                    "BRR = APB_CLOCK / BAUD_RATE\n\n"
                    "For USART2 on F446RE (APB1 = 45 MHz):\n"
                    "  BRR = 45000000 / 115200 = 390.625 → 390\n"
                    "  Actual baud = 45000000 / 390 = 115236\n"
                    "  Error = (115236 - 115200) / 115200 × 100 = 0.03%\n\n"
                    "If error > 2%, communication will fail. The receiver samples at the "
                    "middle of each bit period — drift causes wrong sampling."
                ),
            },
            {
                "heading": "Key Registers",
                "content": (
                    "CR1: Control Register 1 — UE (enable), TE (transmit), RE (receive), RXNEIE\n"
                    "CR2: Control Register 2 — STOP (stop bits), LINEN, CLKEN\n"
                    "CR3: Control Register 3 — CTSE, RTSE, DMAT, DMAR\n"
                    "SR/ISR: Status Register — TXE (TX empty), TC (TX complete), RXNE (RX not empty)\n"
                    "DR/RDR/TDR: Data Register — write to transmit, read to receive\n"
                    "BRR: Baud Rate Register — the divisor value"
                ),
            },
            {
                "heading": "GPIO Configuration",
                "content": (
                    "TX and RX pins must be Alternate Function mode:\n"
                    "  MODER = 10 (AF mode)\n"
                    "  AFR register = the AF number for the USART (check the datasheet)\n\n"
                    "Common AF7 mappings on F446RE:\n"
                    "  USART1 TX: PA9 (AF7) or PB6 (AF7)\n"
                    "  USART2 TX: PA2 (AF7) or PD5 (AF7)\n"
                    "  USART3 TX: PB10 (AF7) or PD8 (AF7)\n\n"
                    "Click Pin Map to see all available pins for each USART."
                ),
            },
            {
                "heading": "Transmitting: Polling vs Interrupts vs DMA",
                "content": (
                    "Polling (simplest):\n"
                    "  while (!(USART2->SR & USART_SR_TXE)); // Wait for TX buffer empty\n"
                    "  USART2->DR = 'H'; // Write data\n\n"
                    "Interrupts (efficient):\n"
                    "  Enable TXEIE in CR1, handler fires when TX buffer is empty\n\n"
                    "DMA (best for large transfers):\n"
                    "  Configure DMA channel for USART2_TX, it handles the transfer automatically\n\n"
                    "Always poll TXE before writing DR, and TC before sending the next packet."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure USART2 for 115200 baud'\n"
                    "2. 'configure USART1 for 9600 baud'\n"
                    "3. Click Pin Map to see available USART pins\n"
                    "4. Click Troubleshoot → USART for a diagnostic checklist\n"
                    "5. Try 'configure USART2 for 115200 baud' on WL5x — compare BRR values"
                ),
            },
        ],
    },
    "i2c": {
        "title": "I2C — Inter-Integrated Circuit",
        "triggers": ["i2c", "twi", "smbus", "scl", "sda"],
        "sections": [
            {
                "heading": "What is I2C?",
                "content": (
                    "I2C is a 2-wire serial protocol: SCL (clock) and SDA (data).\n"
                    "It's a multi-master, multi-slave bus with 7-bit (or 10-bit) addressing.\n"
                    "Each device has a unique address; the master controls the clock.\n\n"
                    "Speed modes:\n"
                    "  Standard: 100 kHz\n"
                    "  Fast: 400 kHz\n"
                    "  Fast+: 1 MHz\n"
                    "  High Speed: 3.4 MHz"
                ),
            },
            {
                "heading": "Hardware Requirements",
                "content": (
                    "I2C requires EXTERNAL pull-up resistors on SDA and SCL (typically 4.7kΩ).\n"
                    "Both lines are open-drain — the MCU can only pull them low.\n"
                    "The pull-ups bring them high when no device is pulling low.\n\n"
                    "GPIO must be: AF mode + Open-Drain output type (OTYPER = 1).\n"
                    "Internal pull-ups are too weak for I2C — use external resistors."
                ),
            },
            {
                "heading": "Timing Register (CCR vs TIMINGR)",
                "content": (
                    "STM32 I2C v1 (F1, F4): CCR + TRISE registers\n"
                    "  CCR = APB_CLOCK / (2 × target_freq) for standard mode\n"
                    "  TRISE = (APB_CLOCK / 1MHz) + 1\n\n"
                    "STM32 I2C v2 (F7, L4, G0, G4, WL): Single TIMINGR register\n"
                    "  Contains PRESC, SCLDEL, SDADEL, SCLL, SCLH in one 32-bit value\n"
                    "  More complex but more accurate\n\n"
                    "Use the I2C timing calculator — it handles both v1 and v2 automatically."
                ),
            },
            {
                "heading": "Addressing: 7-bit vs 8-bit",
                "content": (
                    "CRITICAL: Many sensor datasheets quote an 8-bit address (7-bit << 1 + R/W bit).\n"
                    "STM32 expects 7-bit addresses.\n"
                    "  If datasheet says 0xD0 (8-bit): use 0x68 (7-bit = 0xD0 >> 1)\n"
                    "  If datasheet says 0x68 (7-bit): use 0x68 directly\n\n"
                    "This is THE most common I2C bug — device never responds because address is shifted."
                ),
            },
            {
                "heading": "Transaction Flow",
                "content": (
                    "Master write to slave:\n"
                    "  1. Send START\n"
                    "  2. Send address + W (write)\n"
                    "  3. Wait for ADDR flag\n"
                    "  4. Send data byte(s)\n"
                    "  5. Send STOP\n\n"
                    "Master read from slave:\n"
                    "  1. Send START\n"
                    "  2. Send address + R (read)\n"
                    "  3. Wait for ADDR flag\n"
                    "  4. Read data byte(s) from DR\n"
                    "  5. Send NACK + STOP for last byte\n\n"
                    "Always check for NACKF (acknowledge failure) — means slave didn't respond."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure I2C1 for 100 kHz standard mode'\n"
                    "2. 'configure I2C1 for 400 kHz fast mode'\n"
                    "3. Click Pin Map to see I2C pin options\n"
                    "4. Click Troubleshoot → I2C for a diagnostic checklist\n"
                    "5. Compare I2C1 timing on F446RE (v1 CCR) vs WL5x (v2 TIMINGR)"
                ),
            },
        ],
    },
    "spi": {
        "title": "SPI — Serial Peripheral Interface",
        "triggers": ["spi", "miso", "mosi", "sck", "nss"],
        "sections": [
            {
                "heading": "What is SPI?",
                "content": (
                    "SPI is a 4-wire serial protocol: SCK (clock), MOSI (master out), "
                    "MISO (master in), NSS (slave select / chip select).\n"
                    "Full-duplex, master-driven clock, faster than I2C.\n\n"
                    "Common uses: SD cards, displays, sensors, flash memory.\n"
                    "Speeds up to 50 MHz (vs I2C's max 3.4 MHz)."
                ),
            },
            {
                "heading": "Clock Polarity and Phase (4 Modes)",
                "content": (
                    "SPI has 4 modes based on CPOL (clock polarity) and CPHA (clock phase):\n"
                    "  Mode 0: CPOL=0, CPHA=0 — idle low, sample on rising edge (MOST COMMON)\n"
                    "  Mode 1: CPOL=0, CPHA=1 — idle low, sample on falling edge\n"
                    "  Mode 2: CPOL=1, CPHA=0 — idle high, sample on falling edge\n"
                    "  Mode 3: CPOL=1, CPHA=1 — idle high, sample on rising edge\n\n"
                    "CRITICAL: Mode must match the slave's datasheet. Wrong mode = garbage data."
                ),
            },
            {
                "heading": "Baud Rate Prescaler",
                "content": (
                    "SPI clock = APB_CLOCK / prescaler\n"
                    "Prescaler values (CR1 BR bits 5:3): 2, 4, 8, 16, 32, 64, 128, 256\n\n"
                    "Example: APB2 = 90 MHz, prescaler = 8\n"
                    "  SCK = 90 MHz / 8 = 11.25 MHz\n\n"
                    "Never exceed the slave's maximum SCK frequency (check the datasheet)."
                ),
            },
            {
                "heading": "NSS Management (Slave Select)",
                "content": (
                    "Software mode (recommended for master):\n"
                    "  CR1: SSM=1, SSI=1 → NSS pin is free for other use\n"
                    "  Use a separate GPIO pin for chip select\n\n"
                    "Hardware mode:\n"
                    "  NSS pin is automatically managed by the SPI peripheral\n"
                    "  Can cause issues in master mode if NSS goes low unexpectedly\n\n"
                    "Best practice for master: SSM=1, SSI=1, use a GPIO for CS."
                ),
            },
            {
                "heading": "Transmitting and Receiving",
                "content": (
                    "Full-duplex flow:\n"
                    "  1. Pull CS low (select slave)\n"
                    "  2. Wait for TXE (TX buffer empty)\n"
                    "  3. Write data to DR\n"
                    "  4. Wait for RXNE (RX buffer not empty)\n"
                    "  5. Read received data from DR\n"
                    "  6. Repeat for each byte\n"
                    "  7. Pull CS high (deselect slave)\n\n"
                    "Each write to DR transmits AND receives simultaneously.\n"
                    "Always read DR after writing — even if you don't need the return data."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure SPI1 as master mode 0 8-bit data'\n"
                    "2. Click Pin Map to see SPI pin options (SCK, MISO, MOSI, NSS)\n"
                    "3. Click Troubleshoot → SPI for a diagnostic checklist\n"
                    "4. Try a query about CPOL/CPHA: 'configure SPI1 CPOL=0 CPHA=0'"
                ),
            },
        ],
    },
    "timer": {
        "title": "Timers and PWM — Pulse Generation",
        "triggers": ["timer", "pwm", "tim1", "tim2", "tim3", "tim4", "tim8", "counter", "duty"],
        "sections": [
            {
                "heading": "What are timers?",
                "content": (
                    "Timers are hardware counters driven by a clock. They can:\n"
                    "  - Generate PWM signals (motor control, LED dimming, servo control)\n"
                    "  - Measure time (delays, timeouts)\n"
                    "  - Count external events\n"
                    "  - Generate periodic interrupts (RTOS tick, debouncing)\n\n"
                    "STM32 timer types:\n"
                    "  Advanced: TIM1, TIM8 (complementary outputs, dead-time, break input)\n"
                    "  General: TIM2-TIM5 (16/32-bit, input capture, output compare)\n"
                    "  Basic: TIM6, TIM7 (only time-base, for DAC triggering)"
                ),
            },
            {
                "heading": "The Time-Base Formula",
                "content": (
                    "PWM frequency = TIMER_CLOCK / ((PSC + 1) × (ARR + 1))\n\n"
                    "PSC (Prescaler): divides the timer clock\n"
                    "ARR (Auto-Reload): the counter counts from 0 to ARR, then resets\n"
                    "CCR (Capture/Compare): duty cycle value\n\n"
                    "Example: Timer clock = 180 MHz, target = 1 kHz\n"
                    "  Try PSC=2, ARR=59999:\n"
                    "  freq = 180000000 / ((2+1) × (59999+1)) = 180000000 / 180000 = 1000 Hz ✓"
                ),
            },
            {
                "heading": "Duty Cycle with CCR",
                "content": (
                    "Duty cycle = CCR / (ARR + 1) × 100%\n\n"
                    "50% duty: CCR = (ARR + 1) / 2\n"
                    "25% duty: CCR = (ARR + 1) / 4\n"
                    "75% duty: CCR = 3 × (ARR + 1) / 4\n\n"
                    "Example: ARR = 59999, 50% duty → CCR = 30000"
                ),
            },
            {
                "heading": "PWM Mode Configuration",
                "content": (
                    "Steps to configure PWM:\n"
                    "1. Enable timer clock (RCC->APBxENR)\n"
                    "2. Set PSC and ARR (CR1: set ARPE for buffered ARR)\n"
                    "3. Configure channel as output (CCMR: OCxM = 110 for PWM Mode 1)\n"
                    "4. Enable the channel output (CCER: CCxE = 1)\n"
                    "5. Set CCR for duty cycle\n"
                    "6. For TIM1/TIM8: enable main output (BDTR: MOE = 1)\n"
                    "7. Start the timer (CR1: CEN = 1)\n"
                    "8. Configure the output pin as AF (check Pin Map)"
                ),
            },
            {
                "heading": "Advanced Timers: MOE and BDTR",
                "content": (
                    "TIM1 and TIM8 are advanced-control timers with complementary outputs.\n"
                    "They have an additional BDTR register with the MOE (Main Output Enable) bit.\n\n"
                    "If MOE = 0, ALL PWM outputs are disabled — even if everything else is correct.\n"
                    "This is a common trap: code looks perfect but no PWM output.\n"
                    "Solution: TIM1->BDTR |= TIM_BDTR_MOE;\n\n"
                    "Advanced timers also support dead-time insertion for half-bridge drives."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure TIM1 for 1 kHz PWM at 50% duty cycle'\n"
                    "2. 'configure TIM2 for 10 kHz PWM at 25% duty cycle'\n"
                    "3. Try on WL5x: 'configure TIM2 for 1 kHz PWM at 50%'\n"
                    "4. Click Troubleshoot → Timer / PWM for a diagnostic checklist\n"
                    "5. Click Pin Map to see timer channel pin options"
                ),
            },
        ],
    },
    "adc": {
        "title": "ADC — Analog-to-Digital Converter",
        "triggers": ["adc", "analog", "conversion", "sample", "sensor"],
        "sections": [
            {
                "heading": "What is an ADC?",
                "content": (
                    "An ADC converts analog voltages to digital numbers.\n"
                    "STM32 ADCs are typically 12-bit (0-4095) or 16-bit (0-65535).\n\n"
                    "Resolution vs time: higher resolution = longer conversion time.\n"
                    "VREF (reference voltage) is typically 3.3V.\n\n"
                    "Digital value = (Analog_Voltage / VREF) × (2^bits - 1)\n"
                    "Example: 1.65V on 12-bit ADC with 3.3V VREF → (1.65/3.3) × 4095 = 2048"
                ),
            },
            {
                "heading": "Sample Time",
                "content": (
                    "The ADC needs time to charge its internal sample capacitor.\n"
                    "The sample time depends on the source impedance (Analog\n"
                    "Output impedance of whatever you're measuring):\n"
                    "  Low impedance (< 1kΩ): 3 cycles is fine\n"
                    "  Medium impedance (1-10kΩ): 15-56 cycles\n"
                    "  High impedance (> 10kΩ): 112-480 cycles needed\n\n"
                    "Too short sample time = inaccurate readings (capacitor not fully charged).\n"
                    "Use the ADC sample time calculator for exact values."
                ),
            },
            {
                "heading": "Conversion Flow",
                "content": (
                    "1. Enable ADC clock (RCC->APB2ENR)\n"
                    "2. Configure GPIO pin as Analog mode (MODER = 11)\n"
                    "3. Set sample time (SMPR1/SMPR2)\n"
                    "4. Set channel in sequence (SQR3 for first)\n"
                    "5. Enable ADC (CR2: ADON = 1)\n"
                    "6. Start conversion (CR2: ADON = 1 again, or SWSTART)\n"
                    "7. Poll EOC (End of Conversion) flag\n"
                    "8. Read data from DR\n\n"
                    "First ADON powers up the ADC. The second starts conversion."
                ),
            },
            {
                "heading": "Multiple Channels: Scan Mode",
                "content": (
                    "In scan mode, the ADC converts multiple channels in sequence.\n"
                    "Configure SQR1 (total channels), SQR2/SQR3 (channel numbers).\n"
                    "The ADC converts them in order and you read each from DR.\n\n"
                    "For continuous monitoring, use DMA with circular mode — the ADC fills "
                    "a buffer automatically, no CPU intervention needed."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure ADC1 for 12-bit with 15 cycle sample time'\n"
                    "2. Click Pin Map → ADC to see which pins are analog inputs\n"
                    "3. Click Troubleshoot → ADC for a diagnostic checklist\n"
                    "4. Try 'configure ADC for 10-bit resolution' — compare sample rate"
                ),
            },
        ],
    },
    "interrupts": {
        "title": "Interrupts and NVIC — Responsive Event Handling",
        "triggers": ["interrupt", "isr", "nvic", "irq", "vector"],
        "sections": [
            {
                "heading": "What are interrupts?",
                "content": (
                    "Interrupts let the CPU respond to events immediately without polling.\n"
                    "When an event occurs (e.g., UART receives data), the CPU:\n"
                    "  1. Finishes the current instruction\n"
                    "  2. Saves registers to the stack\n"
                    "  3. Jumps to the interrupt handler (ISR)\n"
                    "  4. Executes the handler\n"
                    "  5. Returns to where it left off\n\n"
                    "This is fundamental to efficient embedded programming."
                ),
            },
            {
                "heading": "The NVIC (Nested Vectored Interrupt Controller)",
                "content": (
                    "The NVIC manages all interrupts on ARM Cortex-M.\n"
                    "Key features:\n"
                    "  - Priorities: lower number = higher priority\n"
                    "  - Nesting: high-priority ISR can preempt low-priority ISR\n"
                    "  - Tail-chaining: back-to-back ISRs without full context save/restore\n\n"
                    "Key NVIC registers:\n"
                    "  ISER: Interrupt Set Enable (enable specific IRQs)\n"
                    "  ICER: Interrupt Clear Enable (disable)\n"
                    "  IP: Interrupt Priority (set priority 0-255)"
                ),
            },
            {
                "heading": "Enabling an Interrupt (3 Steps)",
                "content": (
                    "1. Enable peripheral interrupt (in the peripheral's register):\n"
                    "   Example: USART2->CR1 |= USART_CR1_RXNEIE; // RX not empty interrupt\n\n"
                    "2. Enable NVIC channel:\n"
                    "   Example: NVIC_EnableIRQ(USART2_IRQn);\n\n"
                    "3. Implement the handler:\n"
                    "   void USART2_IRQHandler(void) {\n"
                    "       if (USART2->SR & USART_SR_RXNE) {\n"
                    "           uint8_t data = USART2->DR;\n"
                    "           // process data\n"
                    "       }\n"
                    "   }\n\n"
                    "All three steps are required. Missing any one = no interrupt fires."
                ),
            },
            {
                "heading": "Common Pitfalls",
                "content": (
                    "1. Forgetting to clear the interrupt flag → infinite re-entry\n"
                    "   Solution: clear the flag in the ISR (e.g., ORE → read SR then DR)\n\n"
                    "2. Too much code in the ISR → blocking the system\n"
                    "   Solution: set a flag, process in the main loop\n\n"
                    "3. No volatile on shared variables → compiler optimizes them away\n"
                    "   Solution: volatile uint8_t data_ready = 0;\n\n"
                    "4. Priority inversion → low-priority task blocks high-priority one\n"
                    "   Solution: keep ISRs short, use proper priorities"
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure USART2 with receive interrupt'\n"
                    "2. 'configure TIM1 for interrupt every 1ms'\n"
                    "3. 'explain how NVIC works'\n"
                    "4. Click Troubleshoot → USART for NVIC-related debugging steps"
                ),
            },
        ],
    },
    "dma": {
        "title": "DMA — Direct Memory Access",
        "triggers": ["dma", "direct memory access"],
        "sections": [
            {
                "heading": "What is DMA?",
                "content": (
                    "DMA moves data between memory and peripherals without CPU intervention.\n"
                    "The CPU sets up the transfer once, and the DMA handles it autonomously.\n\n"
                    "Use cases:\n"
                    "  - ADC → memory buffer (continuous sampling)\n"
                    "  - Memory → UART (send large data blocks)\n"
                    "  - Memory → SPI display (refresh screen)\n"
                    "  - Memory → memory (memcpy)\n\n"
                    "The CPU is free to do other work while DMA runs."
                ),
            },
            {
                "heading": "DMA Streams and Channels",
                "content": (
                    "STM32F4 uses DMA controllers with multiple streams.\n"
                    "Each stream is connected to specific peripherals via fixed channel mappings.\n\n"
                    "Example (F446RE):\n"
                    "  DMA1 Stream 5 Channel 4 → ADC1\n"
                    "  DMA1 Stream 6 Channel 4 → USART2_RX\n"
                    "  DMA2 Stream 7 Channel 4 → USART1_TX\n\n"
                    "The channel mapping is fixed — you must use the correct stream+channel "
                    "for each peripheral. Check the reference manual DMA request mapping table."
                ),
            },
            {
                "heading": "Transfer Modes",
                "content": (
                    "Normal mode: transfer N items, then stop (DMA disabled)\n"
                    "Circular mode: transfer N items, then restart automatically\n"
                    "  Ideal for continuous ADC sampling or circular buffers\n\n"
                    "Peripheral → Memory (P2M): ADC, UART RX, SPI RX\n"
                    "Memory → Peripheral (M2P): UART TX, SPI TX\n"
                    "Memory → Memory (M2M): mempcy operations\n\n"
                    "Direction is set per-stream in DMA_SxCR DIR bits."
                ),
            },
            {
                "heading": "Priority and Bus Matrix",
                "content": (
                    "DMA shares the bus with the CPU via the Bus Matrix.\n"
                    "When both CPU and DMA want the same memory, they arbitrate.\n\n"
                    "DMA priorities: Very High, High, Medium, Low\n"
                    "  Higher priority preempts lower on bus contention\n\n"
                    "For time-critical transfers (ADC), use High or Very High.\n"
                    "For bulk transfers (SPI display), Medium or Low is fine."
                ),
            },
            {
                "heading": "Practice Exercise",
                "content": (
                    "Try these queries:\n"
                    "1. 'configure DMA for ADC1 continuous sampling'\n"
                    "2. 'configure DMA for USART2 transmit'\n"
                    "3. 'explain DMA priority and bus matrix'\n"
                    "4. Combine with interrupt: 'configure ADC1 with DMA and interrupt'"
                ),
            },
        ],
    },
}


class LessonEngine:
    def __init__(self) -> None:
        self._lessons = LESSONS

    def detect_lesson(self, query: str) -> str | None:
        q_lower = query.lower()
        if "teach" not in q_lower and "lesson" not in q_lower and "learn" not in q_lower:
            return None

        for key, lesson in self._lessons.items():
            for trigger in lesson["triggers"]:
                if trigger in q_lower:
                    return key
        return None

    def get_lesson(self, lesson_key: str) -> dict[str, Any] | None:
        lesson = self._lessons.get(lesson_key)
        if not lesson:
            return None
        return {
            "key": lesson_key,
            "title": lesson["title"],
            "sections": lesson["sections"],
            "section_count": len(lesson["sections"]),
        }

    def list_lessons(self) -> list[dict[str, str]]:
        return [{"key": k, "title": v["title"]} for k, v in sorted(self._lessons.items())]
