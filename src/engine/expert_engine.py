from __future__ import annotations

import json
import re
from typing import Any

from jinja2 import Template

from src.calculators import default_registry
from src.config import settings
from src.engine.llm_client import LLMClient, MockLLMClient
from src.engine.prompts import SYSTEM_PROMPT, USER_PROMPT
from src.profiles import manual_pdf_for, rust_config_for, rust_setup_for
from src.retrieval.hybrid import HybridRetriever


class ExpertEngine:
    def __init__(
        self,
        llm_client: LLMClient | MockLLMClient | None = None,
        retriever: HybridRetriever | None = None,
        use_embeddings: bool = True,
    ) -> None:
        self.llm = llm_client or LLMClient()
        self.retriever = retriever or HybridRetriever()
        self.calculators = default_registry()
        self.use_embeddings = use_embeddings
        self._system_template = Template(SYSTEM_PROMPT)
        self._user_template = Template(USER_PROMPT)

    def query(
        self,
        chip_part: str,
        query: str,
        language: str = "C",
        conversation: list[dict[str, Any]] | None = None,
        llm_client: LLMClient | MockLLMClient | None = None,
        rust_framework: str | None = None,
    ) -> dict[str, Any]:
        context = self._retrieve_context(chip_part, query)
        calc_output = self.calculators.calculate(chip_part, query)

        prompt = self._render_prompt(
            chip_part,
            query,
            language,
            context,
            calc_output,
            conversation,
            rust_framework,
        )
        raw = (llm_client or self.llm).chat(prompt, system=SYSTEM_PROMPT)
        result = self._parse_response(raw)
        if language == "Rust":
            result["pedagogy"] = self._with_rust_setup(
                result["pedagogy"],
                chip_part,
                rust_framework or "hal",
            )
        result["calculator_output"] = calc_output
        return result

    def query_stream(
        self,
        chip_part: str,
        query: str,
        language: str = "C",
        calc_output: dict[str, Any] | None = None,
        conversation: list[dict[str, Any]] | None = None,
        llm_client: LLMClient | MockLLMClient | None = None,
        rust_framework: str | None = None,
    ) -> Any:
        if calc_output is None:
            calc_output = self.calculators.calculate(chip_part, query)
        context = self._retrieve_context(chip_part, query)
        prompt = self._render_prompt(
            chip_part,
            query,
            language,
            context,
            calc_output,
            conversation,
            rust_framework,
        )
        yield from (llm_client or self.llm).chat_stream(prompt, system=SYSTEM_PROMPT)

    def _retrieve_context(self, chip_part: str, query: str) -> list[dict]:
        pdf_filter = manual_pdf_for(chip_part)
        try:
            return self.retriever.retrieve(
                query,
                pdf_filter=pdf_filter,
                top_k=settings.retrieval_top_k,
                use_embeddings=self.use_embeddings,
            )
        except Exception as e:
            print(f"[warn] retrieval failed: {e}")
            return []

    def _render_prompt(
        self,
        chip_part: str,
        query: str,
        language: str,
        context: list[dict],
        calc_output: dict | None,
        conversation: list[dict[str, Any]] | None = None,
        rust_framework: str | None = None,
    ) -> str:
        conv_text = ""
        if conversation:
            conv_lines: list[str] = []
            for turn in conversation[-4:]:
                role = turn.get("role", "user")
                if role == "user":
                    turn_language = turn.get("language")
                    turn_framework = turn.get("rust_framework")
                    mode = ""
                    if turn_language:
                        mode = f" [{turn_language}"
                        if turn_language == "Rust" and turn_framework:
                            mode += f"/{turn_framework}"
                        mode += "]"
                    conv_lines.append(f"User{mode}: {str(turn.get('query', ''))[:500]}")
                elif role == "assistant":
                    conv_lines.append(
                        f"Assistant (previous response):\n"
                        f"  HAL: {str(turn.get('hal', ''))[:200]}\n"
                        f"  LL: {str(turn.get('ll', ''))[:200]}\n"
                        f"  Register: {str(turn.get('register', ''))[:200]}\n"
                        f"  Pedagogy: {str(turn.get('pedagogy', ''))[:200]}"
                    )
            if conv_lines:
                conv_text = "Previous conversation context:\n" + "\n\n".join(conv_lines) + "\n\n"

        base = self._user_template.render(
            chip_part=chip_part,
            query=query,
            language=language,
            rust_framework=rust_framework or "hal",
            rust_config=rust_config_for(chip_part) if language == "Rust" else None,
            rust_setup=rust_setup_for(chip_part, rust_framework or "hal")
            if language == "Rust"
            else "",
            context=context,
            calculator_output=calc_output,
        )
        if conv_text:
            return conv_text + base
        return base

    def _with_rust_setup(self, pedagogy: str, chip_part: str, rust_framework: str) -> str:
        setup = rust_setup_for(chip_part, rust_framework)
        if not setup or pedagogy.startswith("Rust setup:\n"):
            return pedagogy
        return f"Rust setup:\n{setup}\n\n{pedagogy}"

    def _parse_response(self, raw: str) -> dict[str, Any]:
        raw = raw.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("Response is not a JSON object")
            return self._validate_schema(data)
        except (json.JSONDecodeError, ValueError) as e:
            start = raw.find("{")
            end = raw.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    data = json.loads(raw[start : end + 1])
                    if isinstance(data, dict):
                        return self._validate_schema(data)
                except json.JSONDecodeError:
                    pass
            return self._fallback_response(raw, str(e))

    def _validate_schema(self, data: dict) -> dict[str, Any]:
        pillars = data.get("expert_pillars", {})
        if not isinstance(pillars, dict):
            pillars = {}
        return {
            "hal": data.get("hal", ""),
            "ll": data.get("ll", ""),
            "register": data.get("register", ""),
            "expert_pillars": {
                "side_effect": pillars.get("side_effect", "N/A"),
                "resource_cost": pillars.get("resource_cost", "N/A"),
                "verification": pillars.get("verification", "N/A"),
            },
            "pedagogy": data.get("pedagogy", ""),
        }

    def _fallback_response(self, raw: str, error: str) -> dict[str, Any]:
        return {
            "hal": "",
            "ll": "",
            "register": raw[:2000],
            "expert_pillars": {
                "side_effect": "N/A",
                "resource_cost": "N/A",
                "verification": "N/A",
            },
            "pedagogy": f"The AI failed to return a valid JSON object: {error}",
        }
