from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.api.routes import reset_expert_engine
from src.engine.llm_client import MockLLMClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PDFS_DIR = PROJECT_ROOT / "data" / "pdfs"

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
def client():
    reset_expert_engine()
    return TestClient(app)


@pytest.fixture
def mock_engine(client):
    from src.engine.expert_engine import ExpertEngine

    mock_llm = MockLLMClient(response=VALID_LLM_RESPONSE)
    with patch("src.engine.expert_engine.HybridRetriever") as mock_ret:
        instance = mock_ret.return_value
        instance.retrieve.return_value = [
            {"id": 1, "pdf": "test.pdf", "page": 128, "header": "RCC", "content": "PLL config"}
        ]
        engine = ExpertEngine(llm_client=mock_llm, retriever=instance, use_embeddings=False)
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            yield engine


class TestHealth:
    def test_health_returns_status(self, client):
        with patch("src.api.routes.LLMClient") as mock_llm_cls:
            mock_instance = mock_llm_cls.return_value
            mock_instance.health.return_value = True
            r = client.get("/api/health")
            assert r.status_code == 200
            data = r.json()
            assert data["status"] == "healthy"

    def test_health_unhealthy_on_failure(self, client):
        with patch("src.api.routes.LLMClient") as mock_llm_cls:
            mock_instance = mock_llm_cls.return_value
            mock_instance.health.return_value = False
            r = client.get("/api/health")
            assert r.status_code == 200
            assert r.json()["status"] == "unhealthy"


class TestQuery:
    def test_query_success(self, client, mock_engine):
        r = client.post(
            "/api/query",
            json={
                "chip_part": "F446RE",
                "query": "configure clock 180 MHz",
                "language": "C",
            },
        )
        assert r.status_code == 200
        data = r.json()
        assert data["hal"] == "HAL_RCC_OscConfig(&init);"
        assert data["ll"] == "LL_RCC_PLL_ConfigDomain_SYS(...);"
        assert data["register"] == "RCC->PLLCFGR = 0x24003010;"
        assert data["expert_pillars"]["side_effect"] == "Flash latency must be set"
        assert data["pedagogy"]

    def test_query_unknown_chip(self, client):
        r = client.post(
            "/api/query",
            json={
                "chip_part": "UNKNOWN",
                "query": "test",
                "language": "C",
            },
        )
        assert r.status_code == 400

    def test_query_default_language(self, client, mock_engine):
        r = client.post(
            "/api/query",
            json={
                "chip_part": "F446RE",
                "query": "configure clock",
            },
        )
        assert r.status_code == 200


class TestManuals:
    def test_list_manuals(self, client):
        r = client.get("/api/manuals")
        assert r.status_code == 200
        manuals = r.json()
        assert len(manuals) == 3
        for m in manuals:
            assert "filename" in m
            assert "page_count" in m
            assert "sha256" in m

    def test_manuals_have_correct_pdfs(self, client):
        r = client.get("/api/manuals")
        filenames = [m["filename"] for m in r.json()]
        assert any("rm0390" in f for f in filenames)
        assert any("rm0453" in f for f in filenames)


class TestRegisters:
    def test_get_register_exact(self, client):
        r = client.get("/api/registers/RCC_PLLCFGR")
        assert r.status_code == 200
        regs = r.json()
        assert len(regs) > 0
        assert regs[0]["name"] == "RCC_PLLCFGR"
        assert regs[0]["offset"] == "0x04"
        assert len(regs[0]["bits"]) > 0

    def test_get_register_partial_match(self, client):
        r = client.get("/api/registers/RCC_CR")
        assert r.status_code == 200
        regs = r.json()
        names = [r["name"] for r in regs]
        assert "RCC_CR" in names

    def test_get_register_not_found(self, client):
        r = client.get("/api/registers/NONEXISTENT_REGISTER_12345")
        assert r.status_code == 404


class TestChips:
    def test_list_chips(self, client):
        r = client.get("/api/chips")
        assert r.status_code == 200
        chips = r.json()
        assert "F446RE" in chips
        assert "WL5x" in chips
