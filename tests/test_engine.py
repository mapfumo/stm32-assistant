from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.engine.expert_engine import ExpertEngine
from src.engine.llm_client import LLMClient, MockLLMClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PDFS_DIR = PROJECT_ROOT / "data" / "pdfs"

VALID_RESPONSE = json.dumps(
    {
        "hal": "HAL_RCC_OscConfig(&init);",
        "ll": "LL_RCC_PLL_ConfigDomain_SYS(LL_RCC_PLLSOURCE_HSE, 4, 180, 2);",
        "register": "RCC->PLLCFGR = 0x24003010;",
        "expert_pillars": {
            "side_effect": "Flash latency must be increased",
            "resource_cost": "~2KB Flash, 0 SRAM",
            "verification": "Check RCC->CR & RCC_CR_PLLRDY",
        },
        "pedagogy": "The PLL multiplies HSE by N/M and divides by P.",
    }
)


@pytest.fixture
def mock_engine():
    mock_llm = MockLLMClient(response=VALID_RESPONSE)
    with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
        instance = mock_ret.return_value
        instance.retrieve.return_value = [
            {"id": 1, "pdf": "test.pdf", "page": 128, "header": "RCC", "content": "PLL config"}
        ]
        engine = ExpertEngine(llm_client=mock_llm, retriever=instance, use_embeddings=False)
        yield engine


class TestExpertEngine:
    def test_query_returns_validated_schema(self, mock_engine):
        result = mock_engine.query("F446RE", "configure clock 180 MHz")
        assert "hal" in result
        assert "ll" in result
        assert "register" in result
        assert "expert_pillars" in result
        assert "pedagogy" in result
        assert result["hal"] == "HAL_RCC_OscConfig(&init);"

    def test_query_includes_calculator_output(self, mock_engine):
        captured_prompt = []

        original_chat = mock_engine.llm.chat

        def capture_chat(prompt, system=None):
            captured_prompt.append(prompt)
            return original_chat(prompt, system)

        mock_engine.llm.chat = capture_chat
        mock_engine.query("F446RE", "configure clock 180 MHz")

        assert len(captured_prompt) > 0
        prompt = captured_prompt[0]
        assert "calculator" in prompt or "m" in prompt

    def test_query_falls_back_on_bad_json(self):
        mock = MockLLMClient(response="Sorry, I can't help.")
        with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
            instance = mock_ret.return_value
            instance.retrieve.return_value = []
            engine = ExpertEngine(llm_client=mock, retriever=instance, use_embeddings=False)
            result = engine.query("F446RE", "test")
            assert result["pedagogy"]
            assert "register" in result

    def test_query_strips_markdown_fences(self):
        wrapped = f"```json\n{VALID_RESPONSE}\n```"
        mock = MockLLMClient(response=wrapped)
        with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
            instance = mock_ret.return_value
            instance.retrieve.return_value = []
            engine = ExpertEngine(llm_client=mock, retriever=instance, use_embeddings=False)
            result = engine.query("F446RE", "test")
            assert result["hal"] == "HAL_RCC_OscConfig(&init);"

    def test_query_handles_missing_pillars(self):
        partial = json.dumps({"hal": "code", "ll": "code", "register": "code"})
        mock = MockLLMClient(response=partial)
        with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
            instance = mock_ret.return_value
            instance.retrieve.return_value = []
            engine = ExpertEngine(llm_client=mock, retriever=instance, use_embeddings=False)
            result = engine.query("F446RE", "test")
            assert result["expert_pillars"]["side_effect"] == "N/A"
            assert result["expert_pillars"]["resource_cost"] == "N/A"
            assert result["expert_pillars"]["verification"] == "N/A"

    def test_retrieval_failure_is_handled(self):
        mock = MockLLMClient(response=VALID_RESPONSE)
        with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
            instance = mock_ret.return_value
            instance.retrieve.side_effect = Exception("DB locked")
            engine = ExpertEngine(llm_client=mock, retriever=instance, use_embeddings=False)
            result = engine.query("F446RE", "test")
            assert result["hal"] == "HAL_RCC_OscConfig(&init);"

    def test_conversation_is_rendered(self, mock_engine):
        prompt = mock_engine._render_prompt(
            "F446RE",
            "now use USART3",
            "C",
            [],
            None,
            [
                {"role": "user", "query": "configure USART2"},
                {
                    "role": "assistant",
                    "hal": "HAL_UART_Init(&huart2);",
                    "ll": "LL_USART_Enable(USART2);",
                    "register": "USART2->CR1 |= USART_CR1_UE;",
                    "pedagogy": "USART2 was configured.",
                },
            ],
        )
        assert "Previous conversation context" in prompt
        assert "configure USART2" in prompt
        assert "LL_USART_Enable(USART2)" in prompt

    def test_query_accepts_request_local_llm(self, mock_engine):
        override = MockLLMClient(response=VALID_RESPONSE)
        result = mock_engine.query(
            "F446RE",
            "configure clock",
            llm_client=override,
        )
        assert result["hal"] == "HAL_RCC_OscConfig(&init);"
        assert mock_engine.llm.model == "mock"

    def test_rust_hal_prompt_uses_profile_metadata(self, mock_engine):
        prompt = mock_engine._render_prompt(
            "F446RE",
            "configure USART2",
            "Rust",
            [],
            None,
            rust_framework="hal",
        )
        assert "stm32f4xx-hal 0.23.0" in prompt
        assert "thumbv7em-none-eabihf" in prompt
        assert "Rust framework: hal" in prompt

    def test_rust_embassy_prompt_uses_exact_device_feature(self, mock_engine):
        prompt = mock_engine._render_prompt(
            "WL5x",
            "configure USART2",
            "Rust",
            [],
            None,
            rust_framework="embassy",
        )
        assert "embassy-stm32 0.6.0" in prompt
        assert "stm32wl55cc-cm4" in prompt
        assert "STM32WL55CC Cortex-M4" in prompt

    def test_rust_query_prefixes_setup(self, mock_engine):
        result = mock_engine.query(
            "F446RE",
            "configure USART2",
            language="Rust",
            rust_framework="hal",
        )
        assert result["pedagogy"].startswith("Rust setup:\n")
        assert 'stm32f4xx-hal = { version = "0.23.0"' in result["pedagogy"]


class TestLLMClient:
    def test_backend_selects_matching_base_url(self):
        client = LLMClient(backend="lmstudio", model="test-model")
        assert client.base_url.endswith(":1234/v1")

    def test_chat_calls_openai_endpoint(self):
        client = LLMClient(base_url="http://localhost:11434/v1", model="test-model")
        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_resp = MagicMock()
            mock_resp.json.return_value = {"choices": [{"message": {"content": "test response"}}]}
            mock_client.post.return_value = mock_resp
            mock_client_cls.return_value.__enter__ = MagicMock(return_value=mock_client)
            mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

            result = client.chat("test prompt", system="you are helpful")
            assert result == "test response"
            mock_client.post.assert_called_once()
            call_args = mock_client.post.call_args
            assert "chat/completions" in call_args[0][0]

    def test_chat_stream_yields_deltas(self):
        client = LLMClient(base_url="http://localhost:11434/v1", model="test-model")
        stream_lines = [
            'data: {"choices": [{"delta": {"content": "hello"}}]}',
            'data: {"choices": [{"delta": {"content": " world"}}]}',
            "data: [DONE]",
        ]
        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_resp = MagicMock()
            mock_resp.iter_lines.return_value = iter(stream_lines)
            mock_resp.raise_for_status = MagicMock()
            mock_client.stream.return_value.__enter__ = MagicMock(return_value=mock_resp)
            mock_client.stream.return_value.__exit__ = MagicMock(return_value=False)
            mock_client_cls.return_value.__enter__ = MagicMock(return_value=mock_client)
            mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

            chunks = list(client.chat_stream("test"))
            assert chunks == ["hello", " world"]

    def test_health_returns_true_on_success(self):
        client = LLMClient(base_url="http://localhost:11434/v1", model="test-model")
        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_client.get.return_value = mock_resp
            mock_client_cls.return_value.__enter__ = MagicMock(return_value=mock_client)
            mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
            assert client.health() is True

    def test_health_returns_false_on_exception(self):
        client = LLMClient(base_url="http://localhost:99999/v1", model="test-model")
        with patch("httpx.Client") as mock_client_cls:
            mock_client = MagicMock()
            mock_client.get.side_effect = Exception("connection refused")
            mock_client_cls.return_value.__enter__ = MagicMock(return_value=mock_client)
            mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
            assert client.health() is False


class TestMockLLMClient:
    def test_chat_returns_canned_response(self):
        mock = MockLLMClient(response="test")
        assert mock.chat("anything") == "test"

    def test_chat_stream_yields_response(self):
        mock = MockLLMClient(response="streamed")
        chunks = list(mock.chat_stream("anything"))
        assert chunks == ["streamed"]

    def test_health_returns_true(self):
        mock = MockLLMClient(response="test")
        assert mock.health() is True
