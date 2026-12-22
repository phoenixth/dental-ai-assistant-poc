"""Core orchestration service for PDPA redaction, policy gates, RAG, and LLM routing."""

import logging
import time

from dental_ai.config import Settings
from dental_ai.guardrails.medical_policy import evaluate_medical_policy
from dental_ai.guardrails.pii_redactor import redact_pii
from dental_ai.llm.base import BaseLLMProvider, select_model
from dental_ai.rag.vector_store import QdrantVectorStore
from dental_ai.schemas import ChatRequest, ChatResponse

logger = logging.getLogger("dental_ai.audit")


class DentalAssistantService:
    """Orchestrates the end-to-end request lifecycle with PDPA & safety guarantees."""

    def __init__(
        self,
        settings: Settings,
        vector_store: QdrantVectorStore,
        llm_provider: BaseLLMProvider,
    ) -> None:
        self.settings = settings
        self.vector_store = vector_store
        self.llm_provider = llm_provider

    def handle_chat(self, request: ChatRequest) -> ChatResponse:
        start = time.perf_counter()

        # 1. PDPA PII Redaction (must run before logging or external LLM calls)
        redaction = redact_pii(request.query)
        sanitized_query = redaction.redacted_text

        # 2. Clinical Safety / Policy Gate
        policy = evaluate_medical_policy(sanitized_query)
        if policy.blocked:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                "audit action=%s masked_pii=%s latency_ms=%.2f query=%r",
                policy.action,
                redaction.masked_types,
                latency_ms,
                sanitized_query,
            )
            return ChatResponse(
                answer=policy.safe_response or "",
                citations=[],
                masked_pii_types=redaction.masked_types,
                guardrail_action=policy.action,
                model_used="policy-gate",
                prompt_tokens=0,
                completion_tokens=0,
                estimated_cost_usd=0.0,
                latency_ms=latency_ms,
            )

        # 3. Retrieve relevant clinic knowledge chunks
        citations = self.vector_store.search(sanitized_query, top_k=self.settings.top_k)

        # 4. Route to fast or strong model and generate grounded answer
        target_model = select_model(sanitized_query, request.model_tier, self.settings)
        llm_result = self.llm_provider.generate(
            query=sanitized_query,
            citations=citations,
            model=target_model,
        )

        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "audit action=%s model=%s masked_pii=%s citations=%d cost_usd=%.6f latency_ms=%.2f",
            policy.action,
            llm_result.model,
            redaction.masked_types,
            len(citations),
            llm_result.estimated_cost_usd,
            latency_ms,
        )

        return ChatResponse(
            answer=llm_result.content,
            citations=citations,
            masked_pii_types=redaction.masked_types,
            guardrail_action=policy.action,
            model_used=llm_result.model,
            prompt_tokens=llm_result.prompt_tokens,
            completion_tokens=llm_result.completion_tokens,
            estimated_cost_usd=llm_result.estimated_cost_usd,
            latency_ms=latency_ms,
        )
