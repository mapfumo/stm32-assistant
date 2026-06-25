from __future__ import annotations

import json
from datetime import UTC, datetime
from unittest.mock import patch

import httpx
import pytest
import pytest_asyncio

from src.api.app import app
from src.api.routes import reset_expert_engine
from src.config import settings
from src.engine.llm_client import MockLLMClient
from src.parser.db import get_connection, init_schema

VALID_LLM_RESPONSE = json.dumps(
    {
        "hal": "HAL_RCC_OscConfig(&init);",
        "ll": "LL_RCC_PLL_ConfigDomain_SYS(...);",
        "register": "RCC->PLLCFGR = 0x24003010;",
        "expert_pillars": {
            "side_effect": "Flash latency must be set",
            "resource_cost": "~2KB Flash",
            "verification": "Check RCC->CR & RCC_CR_PLLRDY",
        },
        "pedagogy": "The PLL multiplies HSE by N/M and divides by P.",
    }
)


@pytest.fixture
def api_db(tmp_db, monkeypatch):
    monkeypatch.setattr(settings, "db_path", tmp_db)
    conn = get_connection(tmp_db)
    init_schema(conn)
    now = datetime.now(UTC).isoformat()
    manuals = [
        ("rm0390-test.pdf", "1" * 64, 1000, now),
        ("rm0453-test.pdf", "2" * 64, 1200, now),
        ("um2592-test.pdf", "3" * 64, 50, now),
    ]
    conn.executemany(
        "INSERT INTO pdfs (filename, sha256, page_count, indexed_at) VALUES (?, ?, ?, ?)",
        manuals,
    )
    bits = json.dumps([{"bits": "0", "name": "PLLM", "description": "PLL input divider"}])
    conn.executemany(
        """
        INSERT INTO registers
            (pdf, page, name, offset, reset_value, description, bits_json, extracted_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                "rm0390-test.pdf",
                120,
                "RCC_PLLCFGR",
                "0x04",
                "0x24003010",
                "PLL configuration register",
                bits,
                now,
            ),
            (
                "rm0390-test.pdf",
                118,
                "RCC_CR",
                "0x00",
                "0x00000083",
                "Clock control register",
                bits,
                now,
            ),
        ],
    )
    conn.commit()
    conn.close()
    reset_expert_engine()
    return tmp_db


@pytest_asyncio.fixture
async def client(api_db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest.fixture
def mock_engine(api_db):
    from src.engine.expert_engine import ExpertEngine

    mock_llm = MockLLMClient(response=VALID_LLM_RESPONSE)
    with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
        instance = mock_ret.return_value
        instance.retrieve.return_value = [
            {
                "id": 1,
                "pdf": "test.pdf",
                "page": 128,
                "header": "RCC",
                "content": "PLL config",
            }
        ]
        engine = ExpertEngine(
            llm_client=mock_llm,
            retriever=instance,
            use_embeddings=False,
        )
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            yield engine


class TestHealth:
    async def test_health_returns_status(self, client):
        with patch("src.api.routes.LLMClient") as mock_llm_cls:
            mock_instance = mock_llm_cls.return_value
            mock_instance.health.return_value = True
            response = await client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"

    async def test_health_unhealthy_on_failure(self, client):
        with patch("src.api.routes.LLMClient") as mock_llm_cls:
            mock_instance = mock_llm_cls.return_value
            mock_instance.health.return_value = False
            response = await client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "unhealthy"


class TestQuery:
    async def test_query_success(self, client, mock_engine):
        response = await client.post(
            "/api/query",
            json={
                "chip_part": "F446RE",
                "query": "configure clock 180 MHz",
                "language": "C",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["hal"] == "HAL_RCC_OscConfig(&init);"
        assert data["ll"] == "LL_RCC_PLL_ConfigDomain_SYS(...);"
        assert data["register"] == "RCC->PLLCFGR = 0x24003010;"
        assert data["expert_pillars"]["side_effect"] == "Flash latency must be set"
        assert data["pedagogy"]

    async def test_query_unknown_chip(self, client):
        response = await client.post(
            "/api/query",
            json={"chip_part": "UNKNOWN", "query": "test", "language": "C"},
        )
        assert response.status_code == 400

    async def test_query_default_language(self, client, mock_engine):
        response = await client.post(
            "/api/query",
            json={"chip_part": "F446RE", "query": "configure clock"},
        )
        assert response.status_code == 200

    async def test_query_rust_defaults_to_hal(self, client, mock_engine):
        captured_prompts: list[str] = []
        original_chat = mock_engine.llm.chat

        def capture_chat(prompt, system=None):
            captured_prompts.append(prompt)
            return original_chat(prompt, system)

        mock_engine.llm.chat = capture_chat
        response = await client.post(
            "/api/query",
            json={
                "chip_part": "F446RE",
                "query": "configure USART2",
                "language": "Rust",
            },
        )
        assert response.status_code == 200
        assert "Rust framework: hal" in captured_prompts[0]
        assert response.json()["pedagogy"].startswith("Rust setup:\n")

    async def test_query_rust_embassy_uses_existing_response_fields(self, client, mock_engine):
        captured_prompts: list[str] = []
        original_chat = mock_engine.llm.chat

        def capture_chat(prompt, system=None):
            captured_prompts.append(prompt)
            return original_chat(prompt, system)

        mock_engine.llm.chat = capture_chat
        response = await client.post(
            "/api/query",
            json={
                "chip_part": "WL5x",
                "query": "configure USART2",
                "language": "Rust",
                "rust_framework": "embassy",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert {"hal", "ll", "register"} <= data.keys()
        assert "stm32wl55cc-cm4" in captured_prompts[0]
        assert "STM32WL55CC Cortex-M4" in data["pedagogy"]

    async def test_query_rejects_unknown_language(self, client):
        response = await client.post(
            "/api/query",
            json={
                "chip_part": "F446RE",
                "query": "configure clock",
                "language": "Ada",
            },
        )
        assert response.status_code == 422

    async def test_query_includes_conversation_context(self, client, mock_engine):
        captured_prompts: list[str] = []
        original_chat = mock_engine.llm.chat

        def capture_chat(prompt, system=None):
            captured_prompts.append(prompt)
            return original_chat(prompt, system)

        mock_engine.llm.chat = capture_chat
        response = await client.post(
            "/api/query",
            json={
                "chip_part": "F446RE",
                "query": "now use USART3",
                "conversation": [
                    {"role": "user", "query": "configure USART2"},
                    {
                        "role": "assistant",
                        "hal": "HAL_UART_Init(&huart2);",
                        "ll": "LL_USART_Enable(USART2);",
                        "register": "USART2->CR1 |= USART_CR1_UE;",
                        "pedagogy": "USART2 was configured.",
                    },
                ],
            },
        )
        assert response.status_code == 200
        assert "configure USART2" in captured_prompts[0]
        assert "LL_USART_Enable(USART2)" in captured_prompts[0]

    async def test_query_uses_request_backend_without_mutating_engine(self, client, mock_engine):
        override = MockLLMClient(response=VALID_LLM_RESPONSE)
        with patch("src.api.routes.LLMClient", return_value=override) as llm_cls:
            response = await client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure clock",
                    "backend": "lmstudio",
                    "model": "local-model",
                },
            )
        assert response.status_code == 200
        llm_cls.assert_called_once_with(backend="lmstudio", model="local-model")
        assert mock_engine.llm.model == "mock"

    async def test_stream_uses_event_stream(self, client, mock_engine):
        response = await client.post(
            "/api/query/stream",
            json={"chip_part": "F446RE", "query": "configure clock"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert 'data: {"done": true}' in response.text


class TestManuals:
    async def test_list_manuals(self, client):
        response = await client.get("/api/manuals")
        assert response.status_code == 200
        manuals = response.json()
        assert len(manuals) == 3
        assert all("filename" in manual for manual in manuals)

    async def test_manuals_have_correct_pdfs(self, client):
        response = await client.get("/api/manuals")
        filenames = [manual["filename"] for manual in response.json()]
        assert any("rm0390" in filename for filename in filenames)
        assert any("rm0453" in filename for filename in filenames)


class TestRegisters:
    async def test_get_register_exact(self, client):
        response = await client.get("/api/registers/RCC_PLLCFGR")
        assert response.status_code == 200
        registers = response.json()
        assert registers[0]["name"] == "RCC_PLLCFGR"
        assert registers[0]["offset"] == "0x04"
        assert registers[0]["bits"]

    async def test_get_register_partial_match(self, client):
        response = await client.get("/api/registers/RCC_CR")
        assert response.status_code == 200
        names = [register["name"] for register in response.json()]
        assert "RCC_CR" in names

    async def test_get_register_not_found(self, client):
        response = await client.get("/api/registers/NONEXISTENT_REGISTER_12345")
        assert response.status_code == 404


class TestChips:
    async def test_list_chips(self, client):
        response = await client.get("/api/chips")
        assert response.status_code == 200
        chips = response.json()
        assert "F446RE" in chips
        assert "WL5x" in chips
