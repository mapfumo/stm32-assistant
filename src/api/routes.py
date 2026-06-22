from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from src.api.schemas import (
    HealthResponse,
    ManualInfo,
    QueryRequest,
    QueryResponse,
    RegisterResponse,
)
from src.config import settings
from src.engine.expert_engine import ExpertEngine
from src.engine.llm_client import LLMClient
from src.parser.db import get_connection
from src.parser.indexer import ManualIndexer
from src.profiles import list_profiles

router = APIRouter()

_expert_engine: ExpertEngine | None = None


def get_expert_engine() -> ExpertEngine:
    global _expert_engine
    if _expert_engine is None:
        _expert_engine = ExpertEngine(use_embeddings=False)
    return _expert_engine


def reset_expert_engine() -> None:
    global _expert_engine
    _expert_engine = None


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    client = LLMClient()
    if client.health():
        return HealthResponse(status="healthy", model=settings.llm_model)
    return HealthResponse(
        status="unhealthy", model=settings.llm_model, message="LLM backend not reachable"
    )


@router.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest) -> QueryResponse:
    if req.chip_part not in list_profiles():
        raise HTTPException(status_code=400, detail=f"Unknown chip: {req.chip_part}")
    engine = get_expert_engine()
    if req.model and engine.llm.model != req.model:
        engine.llm.model = req.model
    try:
        result = engine.query(req.chip_part, req.query, req.language)
        return QueryResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/query/stream")
async def query_stream(req: QueryRequest) -> StreamingResponse:
    if req.chip_part not in list_profiles():
        raise HTTPException(status_code=400, detail=f"Unknown chip: {req.chip_part}")

    engine = get_expert_engine()
    if req.model and engine.llm.model != req.model:
        engine.llm.model = req.model

    async def generate() -> AsyncIterator[bytes]:
        try:
            calc_output = engine.calculators.calculate(req.chip_part, req.query)
            if calc_output:
                yield f"data: {json.dumps({'calculator': calc_output})}\n\n".encode()

            for chunk in engine.query_stream(
                req.chip_part, req.query, req.language, calc_output=calc_output
            ):
                yield f"data: {json.dumps({'chunk': chunk})}\n\n".encode()
            yield b'data: {"done": true}\n\n'
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n".encode()

    return StreamingResponse(generate(), media_type="application/x-ndjson")


@router.get("/manuals", response_model=list[ManualInfo])
async def list_manuals() -> list[ManualInfo]:
    indexer = ManualIndexer()
    manuals = indexer.list_indexed()
    return [ManualInfo(**m) for m in manuals]


@router.get("/registers/{name}", response_model=list[RegisterResponse])
async def get_register(name: str) -> list[RegisterResponse]:
    conn = get_connection(settings.db_path)
    try:
        rows = conn.execute(
            "SELECT name, pdf, page, offset, reset_value, description, bits_json FROM registers WHERE name LIKE ?",
            (f"%{name}%",),
        ).fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail=f"Register not found: {name}")
        results = []
        for row in rows:
            bits = json.loads(row["bits_json"]) if row["bits_json"] else []
            results.append(
                RegisterResponse(
                    name=row["name"],
                    pdf=row["pdf"],
                    page=row["page"],
                    offset=row["offset"],
                    reset_value=row["reset_value"],
                    description=row["description"],
                    bits=bits,
                )
            )
        return results
    finally:
        conn.close()


@router.get("/chips", response_model=list[str])
async def list_chips() -> list[str]:
    return list_profiles()
