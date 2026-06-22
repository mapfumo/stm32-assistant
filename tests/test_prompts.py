from __future__ import annotations

from jinja2 import Template

from src.engine.prompts import SYSTEM_PROMPT, USER_PROMPT


class TestPromptRendering:
    def test_user_prompt_renders_with_all_fields(self):
        tmpl = Template(USER_PROMPT)
        rendered = tmpl.render(
            chip_part="F446RE",
            query="configure clock 180 MHz",
            language="C",
            context=[
                {"pdf": "rm0390.pdf", "page": 128, "content": "RCC PLL configuration register"},
            ],
            calculator_output={
                "calculator": "clock_pll",
                "m": 4,
                "n": 180,
                "p": 2,
                "latency_ws": 5,
            },
        )
        assert "F446RE" in rendered
        assert "configure clock 180 MHz" in rendered
        assert "RCC PLL configuration register" in rendered
        assert "m" in rendered
        assert "4" in rendered
        assert "JSON" in rendered

    def test_user_prompt_renders_without_calculator(self):
        tmpl = Template(USER_PROMPT)
        rendered = tmpl.render(
            chip_part="F446RE",
            query="explain GPIO",
            language="C",
            context=[],
            calculator_output=None,
        )
        assert "F446RE" in rendered
        assert "explain GPIO" in rendered
        assert "DETERMINISTIC" not in rendered

    def test_user_prompt_renders_without_context(self):
        tmpl = Template(USER_PROMPT)
        rendered = tmpl.render(
            chip_part="WL5x",
            query="configure I2C",
            language="C",
            context=[],
            calculator_output={"calculator": "i2c_timing", "ccr": 225},
        )
        assert "WL5x" in rendered
        assert "ccr" in rendered
        assert "225" in rendered

    def test_system_prompt_is_nonempty(self):
        assert len(SYSTEM_PROMPT.strip()) > 50
        assert "STM32" in SYSTEM_PROMPT
        assert "JSON" in SYSTEM_PROMPT

    def test_prompt_enforces_json_schema(self):
        tmpl = Template(USER_PROMPT)
        rendered = tmpl.render(
            chip_part="F446RE",
            query="test",
            language="C",
            context=[],
            calculator_output=None,
        )
        assert "hal" in rendered
        assert "ll" in rendered
        assert "register" in rendered
        assert "expert_pillars" in rendered
        assert "pedagogy" in rendered
        assert "side_effect" in rendered
        assert "resource_cost" in rendered
        assert "verification" in rendered
