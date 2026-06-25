from __future__ import annotations

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router
from src.config import settings
from src.parser.db import get_connection, init_schema


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_dirs()
    conn = get_connection(settings.db_path)
    init_schema(conn)
    conn.close()
    yield


app = FastAPI(
    title="STM32 Assistant API",
    description="Local AI-powered STM32 microcontroller assistant",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


def main() -> None:
    uvicorn.run(
        "src.api.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
    )


if __name__ == "__main__":
    main()
