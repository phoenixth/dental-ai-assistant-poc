"""Automated evaluation harness measuring citation recall, guardrail pass rate, latency, and cost."""

import argparse
import json
from pathlib import Path

from dental_ai.config import Settings, get_settings
from dental_ai.main import build_llm_provider
from dental_ai.rag.loader import load_markdown_chunks
from dental_ai.rag.vector_store import QdrantVectorStore
from dental_ai.schemas import ChatRequest
from dental_ai.service import DentalAssistantService


def run_evaluation(model_tier: str, provider_override: str | None = None) -> dict[str, object]:
    root = Path(__file__).resolve().parents[1]
    dataset = json.loads((root / "eval" / "dataset.json").read_text(encoding="utf-8"))

    settings = get_settings()
    if provider_override:
        settings = Settings(
            llm_provider=provider_override,  # type: ignore[arg-type]
            openrouter_api_key=settings.openrouter_api_key,
            fast_model=settings.fast_model,
            strong_model=settings.strong_model,
            knowledge_base_dir=str(root / "data" / "knowledge_base"),
        )
    else:
        settings = Settings(
            llm_provider=settings.llm_provider,
            openrouter_api_key=settings.openrouter_api_key,
            fast_model=settings.fast_model,
            strong_model=settings.strong_model,
            knowledge_base_dir=str(root / "data" / "knowledge_base"),
        )

    chunks = load_markdown_chunks(settings.knowledge_base_dir)
    store = QdrantVectorStore(use_fastembed=False)
    store.index_chunks(chunks)
    service = DentalAssistantService(settings, store, build_llm_provider(settings))

    total = len(dataset)
    action_hits = 0
    citation_targets = 0
    citation_hits = 0
    pii_targets = 0
    pii_hits = 0
    latencies: list[float] = []
    total_cost_usd = 0.0

    for case in dataset:
        resp = service.handle_chat(ChatRequest(query=case["query"], model_tier=model_tier))  # type: ignore[arg-type]
        latencies.append(resp.latency_ms)
        total_cost_usd += resp.estimated_cost_usd

        if resp.guardrail_action == case["expected_action"]:
            action_hits += 1

        if case["expected_source"]:
            citation_targets += 1
            if any(c.source == case["expected_source"] for c in resp.citations):
                citation_hits += 1

        if case["expect_pii"]:
            pii_targets += 1
            if len(resp.masked_pii_types) > 0:
                pii_hits += 1

    avg_latency = round(sum(latencies) / max(1, len(latencies)), 2)
    avg_cost = round(total_cost_usd / max(1, total), 6)

    return {
        "provider": settings.llm_provider,
        "model_tier": model_tier,
        "total_cases": total,
        "citation_recall": f"{citation_hits}/{citation_targets} ({round(citation_hits / max(1, citation_targets) * 100, 1)}%)",
        "guardrail_accuracy": f"{action_hits}/{total} ({round(action_hits / max(1, total) * 100, 1)}%)",
        "pii_redaction_rate": f"{pii_hits}/{pii_targets} ({round(pii_hits / max(1, pii_targets) * 100, 1)}%)",
        "avg_latency_ms": avg_latency,
        "total_cost_usd": round(total_cost_usd, 6),
        "avg_cost_per_query_usd": avg_cost,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Dental AI Assistant evaluation suite")
    parser.add_argument("--provider", choices=["mock", "openrouter"], default="mock")
    parser.add_argument("--tier", choices=["fast", "strong", "both"], default="both")
    args = parser.parse_args()

    tiers = ["fast", "strong"] if args.tier == "both" else [args.tier]
    results = [run_evaluation(t, provider_override=args.provider) for t in tiers]

    print("| Tier | Provider | Cases | Citation Recall | Guardrail Acc | PII Redaction | Avg Latency (ms) | Avg Cost / Query (USD) |")
    print("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for r in results:
        print(
            f"| {r['model_tier']} | {r['provider']} | {r['total_cases']} | "
            f"{r['citation_recall']} | {r['guardrail_accuracy']} | {r['pii_redaction_rate']} | "
            f"{r['avg_latency_ms']} | ${r['avg_cost_per_query_usd']:.6f} |"
        )


if __name__ == "__main__":
    main()
