from __future__ import annotations

import asyncio
import json
import queue
import threading
from collections.abc import AsyncIterator, Callable
from typing import Any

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
from src.profiles import list_profiles, rust_config_for

router = APIRouter()

_expert_engine: ExpertEngine | None = None


def get_expert_engine() -> ExpertEngine:
    global _expert_engine
    if _expert_engine is None:
        _expert_engine = ExpertEngine(use_embeddings=settings.use_embeddings)
    return _expert_engine


def reset_expert_engine() -> None:
    global _expert_engine
    _expert_engine = None


def _request_llm(req: QueryRequest) -> LLMClient | None:
    if req.backend is None and req.model is None:
        return None
    return LLMClient(backend=req.backend, model=req.model)


def _validate_rust_request(req: QueryRequest) -> str | None:
    if req.language != "Rust":
        return None
    framework = req.rust_framework or "hal"
    rust = rust_config_for(req.chip_part)
    if rust is None:
        raise HTTPException(status_code=400, detail=f"Rust is not configured for {req.chip_part}")
    if framework not in rust:
        raise HTTPException(
            status_code=400,
            detail=f"Rust framework '{framework}' is not configured for {req.chip_part}",
        )
    return framework


async def _run_blocking(func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    result_queue: queue.Queue[tuple[bool, Any]] = queue.Queue(maxsize=1)

    def invoke() -> None:
        try:
            result = func(*args, **kwargs)
        except Exception as error:
            result_queue.put((False, error))
        else:
            result_queue.put((True, result))

    worker = threading.Thread(target=invoke, daemon=True)
    worker.start()
    while worker.is_alive() and result_queue.empty():
        await asyncio.sleep(0.005)
    succeeded, result = result_queue.get()
    if not succeeded:
        raise result
    return result


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    client = LLMClient()
    if await _run_blocking(client.health):
        return HealthResponse(status="healthy", model=settings.llm_model)
    return HealthResponse(
        status="unhealthy", model=settings.llm_model, message="LLM backend not reachable"
    )


@router.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest) -> QueryResponse:
    if req.chip_part not in list_profiles():
        raise HTTPException(status_code=400, detail=f"Unknown chip: {req.chip_part}")
    engine = get_expert_engine()
    rust_framework = _validate_rust_request(req)
    conv = [t.model_dump(by_alias=True) for t in req.conversation] if req.conversation else None
    try:
        result = await _run_blocking(
            engine.query,
            req.chip_part,
            req.query,
            req.language,
            rust_framework=rust_framework,
            conversation=conv,
            llm_client=_request_llm(req),
        )
        return QueryResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.post("/query/stream")
async def query_stream(req: QueryRequest) -> StreamingResponse:
    if req.chip_part not in list_profiles():
        raise HTTPException(status_code=400, detail=f"Unknown chip: {req.chip_part}")

    engine = get_expert_engine()
    rust_framework = _validate_rust_request(req)
    conv = [t.model_dump(by_alias=True) for t in req.conversation] if req.conversation else None
    llm_client = _request_llm(req)

    async def generate() -> AsyncIterator[bytes]:
        event_queue: queue.Queue[bytes | None] = queue.Queue()

        def emit(payload: bytes | None) -> None:
            event_queue.put(payload)

        def produce() -> None:
            try:
                calc_output = engine.calculators.calculate(req.chip_part, req.query)
                if calc_output:
                    emit(f"data: {json.dumps({'calculator': calc_output})}\n\n".encode())

                for chunk in engine.query_stream(
                    req.chip_part,
                    req.query,
                    req.language,
                    rust_framework=rust_framework,
                    calc_output=calc_output,
                    conversation=conv,
                    llm_client=llm_client,
                ):
                    emit(f"data: {json.dumps({'chunk': chunk})}\n\n".encode())
                emit(b'data: {"done": true}\n\n')
            except Exception as e:
                emit(f"data: {json.dumps({'error': str(e)})}\n\n".encode())
            finally:
                emit(None)

        producer = threading.Thread(target=produce, daemon=True)
        producer.start()
        while True:
            try:
                payload = event_queue.get_nowait()
            except queue.Empty:
                await asyncio.sleep(0.005)
                continue
            if payload is None:
                break
            yield payload

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.get("/manuals", response_model=list[ManualInfo])
async def list_manuals() -> list[ManualInfo]:
    manuals = await _run_blocking(ManualIndexer().list_indexed)
    return [ManualInfo(**m) for m in manuals]


@router.get("/registers/{name}", response_model=list[RegisterResponse])
async def get_register(name: str) -> list[RegisterResponse]:
    return await _run_blocking(_get_register, name)


def _get_register(name: str) -> list[RegisterResponse]:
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
    return await _run_blocking(list_profiles)
