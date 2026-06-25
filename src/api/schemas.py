from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ConversationTurn(BaseModel):
    model_config = {"populate_by_name": True}

    role: Literal["user", "assistant"]
    query: str | None = None
    hal: str | None = None
    ll: str | None = None
    register_code: str | None = Field(default=None, alias="register")
    pedagogy: str | None = None
    language: Literal["C", "C++", "Rust"] | None = None
    rust_framework: Literal["hal", "embassy"] | None = None


class QueryRequest(BaseModel):
    chip_part: str = Field(..., examples=["F446RE", "WL5x"])
    query: str = Field(..., examples=["configure clock for 180 MHz"])
    language: Literal["C", "C++", "Rust"] = Field(default="C", examples=["C", "C++", "Rust"])
    rust_framework: Literal["hal", "embassy"] | None = Field(
        default=None,
        examples=["hal", "embassy"],
    )
    backend: Literal["ollama", "lmstudio"] | None = None
    model: str | None = Field(
        default=None,
        examples=["qwen2.5-coder:14b-instruct", "qwen2.5-coder:7b"],
    )
    conversation: list[ConversationTurn] = Field(default_factory=list)


class ExpertPillars(BaseModel):
    side_effect: str = "N/A"
    resource_cost: str = "N/A"
    verification: str = "N/A"


class QueryResponse(BaseModel):
    model_config = {"populate_by_name": True}

    hal: str = ""
    ll: str = ""
    register_code: str = Field(default="", alias="register")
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
    bits: list[RegisterBitField] = Field(default_factory=list)
