"""Markdown knowledge base loader and section-based chunker."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DocumentChunk:
    """A single section chunk from a knowledge base markdown file."""

    chunk_id: int
    source: str
    section: str
    text: str


def load_markdown_chunks(kb_dir: str | Path) -> list[DocumentChunk]:
    """Load markdown files from kb_dir and split by level-2 headings (##)."""
    root = Path(kb_dir)
    if not root.exists():
        raise FileNotFoundError(f"Knowledge base directory not found: {root}")

    chunks: list[DocumentChunk] = []
    chunk_id = 1

    for path in sorted(root.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        current_section = path.stem
        buffer: list[str] = []

        for line in content.splitlines():
            if line.startswith("## "):
                body = "\n".join(buffer).strip()
                if body:
                    chunks.append(
                        DocumentChunk(
                            chunk_id=chunk_id,
                            source=path.name,
                            section=current_section,
                            text=body,
                        )
                    )
                    chunk_id += 1
                current_section = line[3:].strip()
                buffer = [line]
            else:
                buffer.append(line)

        body = "\n".join(buffer).strip()
        if body:
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    source=path.name,
                    section=current_section,
                    text=body,
                )
            )
            chunk_id += 1

    return chunks
