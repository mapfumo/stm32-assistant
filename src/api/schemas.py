from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    chip_part: str = Field(..., examples=["F446RE", "WL5x"])
    query: str = Field(..., examples=["configure clock for 180 MHz"])
    language: str = Field(default="C", examples=["C", "C++"])
    model: str | None = Field(default=None, examples=["qwen2.5-coder:14b", "qwen2.5-coder:7b"])


class ExpertPillars(BaseModel):
    side_effect: str = "N/A"
    resource_cost: str = "N/A"
    verification: str = "N/A"


class QueryResponse(BaseModel):
    model_config = {"populate_by_name": True}

    hal: str = ""
    ll: str = ""
    register: str = ""
    expert_pillars: ExpertPillars = Field(default_factory=ExpertPillars)
    pedagogy: str = ""
    calculator_output: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    status: str
    model: str = ""
    message: str = ""


class ManualInfo(BaseModel):
    filename: str
    sha256: str
    page_count: int
    indexed_at: str


class RegisterBitField(BaseModel):
    bits: str
    name: str
    description: str


class RegisterResponse(BaseModel):
    name: str
    pdf: str
    page: int
    offset: str | None = None
    reset_value: str | None = None
    description: str | None = None
    bits: list[RegisterBitField] = []
