"""Qdrant vector store with FastEmbed or lightweight n-gram fallback."""

import hashlib
import math
import re

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from dental_ai.rag.loader import DocumentChunk
from dental_ai.schemas import Citation

_FALLBACK_DIM = 256


def _char_ngram_vector(text: str, dim: int = _FALLBACK_DIM) -> list[float]:
    """Deterministic character 2-3 gram hashing vector for fast offline/CI search."""
    vec = [0.0] * dim
    cleaned = re.sub(r"\s+", " ", text.lower().strip())
    if not cleaned:
        return vec

    for n in (2, 3):
        for i in range(max(1, len(cleaned) - n + 1)):
            gram = cleaned[i : i + n]
            idx = int(hashlib.md5(gram.encode("utf-8")).hexdigest(), 16) % dim
            vec[idx] += 1.0

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


class QdrantVectorStore:
    """In-memory Qdrant vector store with optional FastEmbed dense embeddings."""

    def __init__(
        self,
        collection_name: str = "dental_kb",
        embedding_model: str = "BAAI/bge-small-en-v1.5",
        use_fastembed: bool = False,
    ) -> None:
        self.collection_name = collection_name
        self.client = QdrantClient(":memory:")
        self._embedder = None
        self._dim = _FALLBACK_DIM

        if use_fastembed:
            from fastembed import TextEmbedding

            self._embedder = TextEmbedding(model_name=embedding_model)
            probe = list(self._embedder.embed(["probe"]))[0]
            self._dim = len(probe)

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(size=self._dim, distance=Distance.COSINE),
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if self._embedder is not None:
            return [vec.tolist() for vec in self._embedder.embed(texts)]
        return [_char_ngram_vector(t, self._dim) for t in texts]

    def index_chunks(self, chunks: list[DocumentChunk]) -> int:
        """Embed and upsert document chunks into Qdrant."""
        if not chunks:
            return 0

        vectors = self._embed([f"{c.section}\n{c.text}" for c in chunks])
        points = [
            PointStruct(
                id=chunk.chunk_id,
                vector=vec,
                payload={
                    "source": chunk.source,
                    "section": chunk.section,
                    "text": chunk.text,
                },
            )
            for chunk, vec in zip(chunks, vectors, strict=True)
        ]
        self.client.upsert(collection_name=self.collection_name, points=points)
        return len(points)

    def search(self, query: str, top_k: int = 3, min_score: float = 0.05) -> list[Citation]:
        """Search relevant chunks and return Citation objects."""
        query_vec = self._embed([query])[0]
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vec,
            limit=top_k,
        )

        citations: list[Citation] = []
        for hit in response.points:
            if hit.score < min_score:
                continue
            payload = hit.payload or {}
            text = str(payload.get("text", ""))
            citations.append(
                Citation(
                    source=str(payload.get("source", "unknown")),
                    section=str(payload.get("section", "unknown")),
                    score=round(float(hit.score), 4),
                    excerpt=text[:240].strip(),
                )
            )
        return citations
