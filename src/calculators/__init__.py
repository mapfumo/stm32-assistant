from src.calculators.adc_sample import AdcSampleCalculator
from src.calculators.base import Calculator, CalculatorRegistry
from src.calculators.bit_mask import BitMaskCalculator
from src.calculators.clock_pll import ClockPllCalculator
from src.calculators.i2c_timing import I2cTimingCalculator
from src.calculators.timer_pwm import TimerPwmCalculator
from src.calculators.usart_baud import UsartBaudCalculator


def default_registry() -> CalculatorRegistry:
    reg = CalculatorRegistry()
    reg.register(ClockPllCalculator())
    reg.register(UsartBaudCalculator())
    reg.register(I2cTimingCalculator())
    reg.register(AdcSampleCalculator())
    reg.register(TimerPwmCalculator())
    reg.register(BitMaskCalculator())
    return reg


__all__ = [
    "Calculator",
    "CalculatorRegistry",
    "ClockPllCalculator",
    "UsartBaudCalculator",
    "I2cTimingCalculator",
    "AdcSampleCalculator",
    "TimerPwmCalculator",
    "BitMaskCalculator",
    "default_registry",
]
