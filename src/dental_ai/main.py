"""FastAPI application entrypoint."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from dental_ai.config import Settings, get_settings
from dental_ai.llm.base import BaseLLMProvider
from dental_ai.llm.mock_provider import MockLLMProvider
from dental_ai.llm.openai_compat import OpenAICompatProvider
from dental_ai.rag.loader import load_markdown_chunks
from dental_ai.rag.vector_store import QdrantVectorStore
from dental_ai.schemas import ChatRequest, ChatResponse
from dental_ai.service import DentalAssistantService


def build_llm_provider(settings: Settings) -> BaseLLMProvider:
    """Instantiate configured LLM provider (mock by default)."""
    if settings.llm_provider == "openrouter":
        return OpenAICompatProvider(settings)
    return MockLLMProvider()


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure FastAPI app with indexed knowledge base."""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        chunks = load_markdown_chunks(cfg.knowledge_base_dir)
        store = QdrantVectorStore(
            embedding_model=cfg.embedding_model,
            use_fastembed=False,
        )
        store.index_chunks(chunks)
        provider = build_llm_provider(cfg)
        app.state.service = DentalAssistantService(cfg, store, provider)
        app.state.chunk_count = len(chunks)
        yield

    app = FastAPI(
        title="Dental AI Assistant POC",
        version="0.1.0",
        description="PDPA-aware Dental Clinic RAG Assistant with Guardrails & Cost Telemetry",
        lifespan=lifespan,
    )

    @app.get("/health")
    def health() -> dict[str, object]:
        return {
            "status": "ok",
            "llm_provider": cfg.llm_provider,
            "indexed_chunks": getattr(app.state, "chunk_count", 0),
        }

    @app.post("/api/v1/chat", response_model=ChatResponse)
    def chat(request: ChatRequest) -> ChatResponse:
        service: DentalAssistantService | None = getattr(app.state, "service", None)
        if service is None:
            raise HTTPException(status_code=503, detail="Service not initialized")
        return service.handle_chat(request)

    return app


app = create_app()
