from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.app import app
from src.api.routes import reset_expert_engine
from src.engine.expert_engine import ExpertEngine

PROJECT_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.live
class TestApiLive:
    @pytest.fixture
    def client(self):
        reset_expert_engine()
        return TestClient(app)

    def test_health_live(self, client):
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        if data["status"] == "healthy":
            print(f"LLM model: {data['model']}")

    def test_query_live_clock(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with __import__("unittest.mock").patch(
            "src.api.routes.get_expert_engine", return_value=engine
        ):
            r = client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure system clock for 180 MHz using HSE 8 MHz",
                    "language": "C",
                },
            )
            assert r.status_code == 200
            data = r.json()
            assert data["hal"]
            assert data["register"]
            print(f"\nHAL: {data['hal'][:200]}")
            print(f"Register: {data['register'][:200]}")
            print(f"Pedagogy: {data['pedagogy'][:200]}")

    def test_query_live_usart(self, client):
        engine = ExpertEngine(use_embeddings=False)
        with __import__("unittest.mock").patch(
            "src.api.routes.get_expert_engine", return_value=engine
        ):
            r = client.post(
                "/api/query",
                json={
                    "chip_part": "F446RE",
                    "query": "configure USART2 baud 115200",
                    "language": "C",
                },
            )
            assert r.status_code == 200
            data = r.json()
            assert data["hal"]
            print(f"\nUSART HAL: {data['hal'][:300]}")
