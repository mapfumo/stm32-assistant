from __future__ import annotations

import pytest

from src.engine.troubleshooter import Troubleshooter


@pytest.fixture
def troubleshooter() -> Troubleshooter:
    return Troubleshooter()


class TestTroubleshooter:
    def test_detect_usart(self, troubleshooter):
        assert troubleshooter.detect_peripheral("my UART isn't working") == "usart"
        assert troubleshooter.detect_peripheral("USART2 not sending data") == "usart"

    def test_detect_i2c(self, troubleshooter):
        assert troubleshooter.detect_peripheral("I2C slave not responding") == "i2c"
        assert troubleshooter.detect_peripheral("TWI communication issue") == "i2c"

    def test_detect_spi(self, troubleshooter):
        assert troubleshooter.detect_peripheral("SPI MISO always zero") == "spi"

    def test_detect_gpio(self, troubleshooter):
        assert troubleshooter.detect_peripheral("GPIO pin won't toggle") == "gpio"

    def test_detect_clock(self, troubleshooter):
        assert troubleshooter.detect_peripheral("system clock won't start") == "clock"

    def test_detect_timer(self, troubleshooter):
        assert troubleshooter.detect_peripheral("PWM not outputting") == "timer"

    def test_detect_adc(self, troubleshooter):
        assert troubleshooter.detect_peripheral("ADC reading wrong values") == "adc"

    def test_detect_no_match(self, troubleshooter):
        assert troubleshooter.detect_peripheral("what is the meaning of life") is None

    def test_diagnose_usart_returns_steps(self, troubleshooter):
        result = troubleshooter.diagnose("F446RE", "my USART2 isn't working")
        assert result is not None
        assert result["peripheral"] == "usart"
        assert result["chip"] == "F446RE"
        assert result["step_count"] > 0
        assert len(result["steps"]) == result["step_count"]

    def test_diagnose_i2c_has_register_checks(self, troubleshooter):
        result = troubleshooter.diagnose("F446RE", "I2C not detecting slave")
        assert result is not None
        for step in result["steps"]:
            assert "check" in step
            assert "detail" in step
            assert "register" in step
            assert "test" in step

    def test_diagnose_no_match_returns_none(self, troubleshooter):
        result = troubleshooter.diagnose("F446RE", "help me with Python")
        assert result is None

    def test_all_peripherals_have_steps(self, troubleshooter):
        peripherals = ["usart", "i2c", "spi", "gpio", "clock", "timer", "adc"]
        for p in peripherals:
            queries = {
                "usart": "uart broken",
                "i2c": "i2c broken",
                "spi": "spi broken",
                "gpio": "gpio broken",
                "clock": "clock broken",
                "timer": "pwm broken",
                "adc": "adc broken",
            }
            result = troubleshooter.diagnose("F446RE", queries[p])
            assert result is not None
            assert result["peripheral"] == p
            assert result["step_count"] >= 4

    def test_diagnose_wl5x_chip(self, troubleshooter):
        result = troubleshooter.diagnose("WL5x", "usart not working")
        assert result is not None
        assert result["chip"] == "WL5x"
