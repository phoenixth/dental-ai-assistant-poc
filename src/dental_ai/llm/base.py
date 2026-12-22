"""Base LLM provider interface, model router, and cost calculator."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from dental_ai.config import MODEL_PRICING_USD_PER_1M, Settings
from dental_ai.schemas import Citation


@dataclass(frozen=True)
class LLMResult:
    """Standardized LLM generation output with token & cost telemetry."""

    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    estimated_cost_usd: float


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Calculate estimated API cost in USD based on model pricing table."""
    in_price, out_price = MODEL_PRICING_USD_PER_1M.get(model, (0.50, 1.50))
    cost = (prompt_tokens * in_price + completion_tokens * out_price) / 1_000_000
    return round(cost, 6)


def select_model(query: str, model_tier: str, settings: Settings) -> str:
    """Route simple queries to fast_model and complex queries to strong_model."""
    if model_tier == "fast":
        return settings.fast_model
    if model_tier == "strong":
        return settings.strong_model

    # Auto routing: longer or multi-question queries use strong_model
    is_complex = len(query) > 90 or query.count("?") > 1 or "และ" in query
    return settings.strong_model if is_complex else settings.fast_model


class BaseLLMProvider(ABC):
    """Abstract interface implemented by OpenRouter and Mock providers."""

    @abstractmethod
    def generate(
        self,
        query: str,
        citations: list[Citation],
        model: str,
    ) -> LLMResult:
        """Generate a grounded answer from retrieved citations."""
