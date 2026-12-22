"""Tests for markdown knowledge base loader and Qdrant vector store."""

from pathlib import Path

from dental_ai.rag.loader import load_markdown_chunks
from dental_ai.rag.vector_store import QdrantVectorStore

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"


def test_load_and_search_dental_kb() -> None:
    chunks = load_markdown_chunks(KB_DIR)
    assert len(chunks) >= 6

    store = QdrantVectorStore(use_fastembed=False)
    indexed = store.index_chunks(chunks)
    assert indexed == len(chunks)

    hits = store.search("ผ่าฟันคุดราคาเท่าไหร่", top_k=2)
    assert len(hits) >= 1
    assert hits[0].source == "treatments_pricing.md"
