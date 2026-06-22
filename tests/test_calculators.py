from __future__ import annotations

import pytest

from src.calculators import (
    CalculatorRegistry,
    ClockPllCalculator,
    default_registry,
)


@pytest.fixture
def registry() -> CalculatorRegistry:
    return default_registry()


class TestClockPll:
    def test_f446re_180mhz(self, registry):
        r = registry.calculate("F446RE", "clock 180 mhz", target_mhz=180, hse_mhz=8)
        assert r is not None
        assert r["calculator"] == "clock_pll"
        assert r["target_mhz"] == 180
        assert r["m"] == 4
        assert r["n"] == 180
        assert r["p"] == 2
        assert r["latency_ws"] == 5

    def test_f446re_84mhz(self, registry):
        r = registry.calculate("F446RE", "clock 84 mhz", target_mhz=84, hse_mhz=8)
        assert r is not None
        assert r["target_mhz"] == 84
        assert r["latency_ws"] == 2

    def test_f446re_caps_at_max(self, registry):
        r = registry.calculate("F446RE", "clock 250 mhz", target_mhz=250, hse_mhz=8)
        assert r is not None
        assert r["target_mhz"] == 180

    def test_wl5x_48mhz(self, registry):
        r = registry.calculate("WL5x", "clock 48 mhz", target_mhz=48, hse_mhz=32)
        assert r is not None
        assert r["target_mhz"] == 48
        assert r["latency_ws"] == 1

    def test_no_target_returns_none(self, registry):
        r = registry.calculate("F446RE", "configure the clock")
        assert r is None

    def test_unknown_chip_returns_none(self, registry):
        r = registry.calculate("UNKNOWN", "clock 180 mhz", target_mhz=180)
        assert r is None

    def test_vco_in_range(self, registry):
        r = registry.calculate("F446RE", "clock 180 mhz", target_mhz=180, hse_mhz=8)
        assert 100 <= r["vco_mhz"] <= 432


class TestUsartBaud:
    def test_f446re_usart2_115200(self, registry):
        r = registry.calculate("F446RE", "usart2 baud 115200")
        assert r is not None
        assert r["calculator"] == "usart_baud"
        assert r["peripheral"] == "USART2"
        assert r["target_baud"] == 115200
        assert abs(r["error_pct"]) < 1.0

    def test_f446re_usart1_9600(self, registry):
        r = registry.calculate("F446RE", "usart1 baud 9600")
        assert r is not None
        assert r["peripheral"] == "USART1"
        assert r["target_baud"] == 9600
        assert abs(r["error_pct"]) < 1.0

    def test_wl5x_usart1_115200(self, registry):
        r = registry.calculate("WL5x", "usart1 baud 115200")
        assert r is not None
        assert r["peripheral"] == "USART1"
        assert abs(r["error_pct"]) < 1.0

    def test_default_baud(self, registry):
        r = registry.calculate("F446RE", "configure usart")
        assert r is not None
        assert r["target_baud"] == 115200


class TestI2cTiming:
    def test_f446re_i2c1_100khz(self, registry):
        r = registry.calculate("F446RE", "i2c1 100khz standard")
        assert r is not None
        assert r["calculator"] == "i2c_timing"
        assert r["peripheral"] == "I2C1"
        assert r["family"] == "v1"
        assert r["target_khz"] == 100
        assert abs(r["error_pct"]) < 1.0

    def test_f446re_i2c1_400khz(self, registry):
        r = registry.calculate("F446RE", "i2c1 400khz fast")
        assert r is not None
        assert r["target_khz"] == 400
        assert abs(r["error_pct"]) < 5.0

    def test_wl5x_i2c1_100khz_v2(self, registry):
        r = registry.calculate("WL5x", "i2c1 100khz")
        assert r is not None
        assert r["family"] == "v2"
        assert "timingr" in r
        assert abs(r["error_pct"]) < 2.0


class TestAdcSample:
    def test_f446re_adc1_12bit_15cyc(self, registry):
        r = registry.calculate("F446RE", "adc1 sample time 15 cycles 12 bit")
        assert r is not None
        assert r["calculator"] == "adc_sample"
        assert r["peripheral"] == "ADC1"
        assert r["resolution_bits"] == 12
        assert r["sample_cycles"] == 15
        assert r["conversion_cycles"] == 27
        assert r["total_time_us"] > 0

    def test_wl5x_adc(self, registry):
        r = registry.calculate("WL5x", "adc sample time")
        assert r is not None
        assert r["resolution_bits"] == 12


class TestTimerPwm:
    def test_f446re_tim1_1khz_50pct(self, registry):
        r = registry.calculate("F446RE", "tim1 pwm 1khz 50% duty")
        assert r is not None
        assert r["calculator"] == "timer_pwm"
        assert r["peripheral"] == "TIM1"
        assert r["target_hz"] == 1000
        assert r["duty_pct"] == 50.0
        assert abs(r["error_pct"]) < 1.0
        assert r["ccr"] == (r["arr"] + 1) // 2

    def test_f446re_tim2_10khz_25pct(self, registry):
        r = registry.calculate("F446RE", "tim2 pwm 10khz 25% duty")
        assert r is not None
        assert r["peripheral"] == "TIM2"
        assert r["target_hz"] == 10000
        assert r["duty_pct"] == 25.0
        assert abs(r["error_pct"]) < 1.0

    def test_wl5x_tim2_1khz(self, registry):
        r = registry.calculate("WL5x", "tim2 pwm 1khz 50% duty")
        assert r is not None
        assert r["peripheral"] == "TIM2"
        assert abs(r["error_pct"]) < 1.0


class TestRegistry:
    def test_registers_all_calculators(self, registry):
        calcs = registry._calculators
        assert len(calcs) == 6

    def test_find_for_query_clock(self, registry):
        calcs = registry.find_for_query("configure clock 180 mhz")
        names = [c.name for c in calcs]
        assert "clock_pll" in names

    def test_find_for_query_baud(self, registry):
        calcs = registry.find_for_query("usart baud 115200")
        names = [c.name for c in calcs]
        assert "usart_baud" in names

    def test_no_match_returns_empty(self, registry):
        calcs = registry.find_for_query("what is the meaning of life")
        assert calcs == []

    def test_handles_method(self):
        calc = ClockPllCalculator()
        assert calc.handles("configure the PLL for 180 MHz")
        assert not calc.handles("configure GPIO pin")

    def test_find_for_query_bitmask(self, registry):
        calcs = registry.find_for_query("set bit 5 of GPIOA->ODR")
        names = [c.name for c in calcs]
        assert "bit_mask" in names


class TestBitMask:
    def test_set_single_bit(self, registry):
        r = registry.calculate("F446RE", "set bit 23 of RCC->CR")
        assert r is not None
        assert r["calculator"] == "bit_mask"
        assert r["operation"] == "set"
        assert r["bit_start"] == 23
        assert r["bit_end"] == 23
        assert r["mask"] == "0x800000"
        assert "|=" in r["c_statement"]
        assert "1U << 23" in r["c_statement"]

    def test_clear_bit_range(self, registry):
        r = registry.calculate("F446RE", "clear bits 10-11 of GPIOA->MODER")
        assert r is not None
        assert r["operation"] == "clear"
        assert r["bit_start"] == 10
        assert r["bit_end"] == 11
        assert r["mask"] == "0xC00"
        assert "&=" in r["c_statement"]
        assert "~" in r["c_statement"]

    def test_toggle_bit(self, registry):
        r = registry.calculate("F446RE", "toggle bit 5 of GPIOA->ODR")
        assert r is not None
        assert r["operation"] == "toggle"
        assert r["bit_start"] == 5
        assert "^=" in r["c_statement"]

    def test_set_with_value(self, registry):
        r = registry.calculate("F446RE", "set bits 10-11 of GPIOA_MODER to 01")
        assert r is not None
        assert r["operation"] == "set"
        assert r["value"] == "0b01"
        assert "0x400" in r["value_shifted"]
        assert "& ~" in r["c_statement"]
        assert "|" in r["c_statement"]

    def test_set_with_hex_value(self, registry):
        r = registry.calculate("F446RE", "set bits 20-23 of RCC->CFGR to 0x5")
        assert r is not None
        assert "5U" in r["c_statement"]
        assert "<< 20" in r["c_statement"]

    def test_set_with_binary_value(self, registry):
        r = registry.calculate("F446RE", "set bits 0-3 of GPIOB->MODER to 0b0010")
        assert r is not None
        assert r["value"] == "0b0010"
        assert "2U" in r["c_statement"]

    def test_no_match_for_non_bitwise_query(self, registry):
        r = registry.calculate("F446RE", "configure the system clock")
        assert r is None or r["calculator"] != "bit_mask"

    def test_mask_binary_representation(self, registry):
        r = registry.calculate("F446RE", "set bit 31 of RCC->CR")
        assert r is not None
        assert r["mask"] == "0x80000000"
        assert "1" in r["mask_binary"]

    def test_register_name_extraction(self, registry):
        r = registry.calculate("F446RE", "set bit 0 of RCC_CR")
        assert r is not None
        assert "RCC_CR" in r["c_statement"]
