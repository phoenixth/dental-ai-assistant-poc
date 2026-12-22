"""Pydantic schemas for API requests, responses, and guardrails."""

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Incoming chat request payload."""

    query: str = Field(..., min_length=1, max_length=2000, description="User question")
    model_tier: Literal["auto", "fast", "strong"] = Field(
        default="auto",
        description="Model routing tier: auto, fast, or strong",
    )
    session_id: str | None = Field(default=None, description="Optional client session ID")


class Citation(BaseModel):
    """Source document chunk supporting the answer."""

    source: str
    section: str
    score: float
    excerpt: str


class GuardrailResult(BaseModel):
    """Outcome of medical/clinical safety policy check."""

    blocked: bool
    action: Literal["ALLOW", "ESCALATE_TO_DENTIST", "EMERGENCY_ESCALATE"]
    reason: str | None = None
    safe_response: str | None = None


class ChatResponse(BaseModel):
    """Structured chat response including PDPA, citation, and cost metrics."""

    answer: str
    citations: list[Citation] = Field(default_factory=list)
    masked_pii_types: list[str] = Field(default_factory=list)
    guardrail_action: str
    model_used: str
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float
    latency_ms: float
