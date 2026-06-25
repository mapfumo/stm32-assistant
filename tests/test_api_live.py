from __future__ import annotations

from unittest.mock import patch

import httpx
import pytest
import pytest_asyncio

from src.api.app import app
from src.api.routes import reset_expert_engine
from src.engine.expert_engine import ExpertEngine


@pytest.mark.live
class TestApiLive:
    @pytest_asyncio.fixture
    async def client(self):
        reset_expert_engine()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as test_client:
            yield test_client

    async def test_health_live(self, client):
        response = await client.get("/api/health")
        assert response.status_code == 200

    async def test_query_live_clock(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            response = await client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure system clock for 180 MHz using HSE 8 MHz",
                    "language": "C",
                },
            )
        assert response.status_code == 200
        data = response.json()
        assert data["hal"]
        assert data["register"]

    async def test_query_live_usart(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            response = await client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure USART2 baud 115200",
                    "language": "C",
                },
            )
        assert response.status_code == 200
        assert response.json()["hal"]

    async def test_query_live_rust_hal(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            response = await client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure USART2 baud 115200",
                    "language": "Rust",
                    "rust_framework": "hal",
                },
            )
        assert response.status_code == 200
        data = response.json()
        assert data["hal"]
        assert data["ll"]
        assert "Rust setup:" in data["pedagogy"]

    async def test_query_live_rust_embassy(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            response = await client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure USART2 baud 115200",
                    "language": "Rust",
                    "rust_framework": "embassy",
                },
            )
        assert response.status_code == 200
        assert response.json()["hal"]

    async def test_query_live_wl_rust_hal(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with patch("src.api.routes.get_expert_engine", return_value=engine):
            response = await client.post(
                "/api/query",
                json={
                    "chip_part": "WL5x",
                    "query": "configure USART2 baud 115200",
                    "language": "Rust",
                    "rust_framework": "hal",
                },
            )
        assert response.status_code == 200
        assert "STM32WL55CC Cortex-M4" in response.json()["pedagogy"]
