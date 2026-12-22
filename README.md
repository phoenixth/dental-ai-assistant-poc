# Dental AI Assistant POC (`dental-ai-assistant-poc`)

> 🌐 **Language:** **English** | [ภาษาไทย (README.th.md)](README.th.md)

A production-minded **PDPA-aware Dental Clinic RAG Assistant** built with **Python (FastAPI)**, **Qdrant**, **OpenRouter (OpenAI-compatible Adapter)**, deterministic **PDPA & Clinical Safety Guardrails**, and an **Automated Evaluation & Cost Harness**.

Created as a 100% synthetic-data portfolio POC to demonstrate clean Python architecture, data privacy controls, clinical safety gates, and measurable AI KPIs (accuracy, latency, and cost per query).

---

## System Architecture

```mermaid
flowchart LR
    U["User / Clinic Staff Query"] --> API["FastAPI (/api/v1/chat)"]
    API --> PII["1. PDPA PII Redactor\n(Mask Phone, Thai ID, Email, LINE ID)"]
    PII --> GATE["2. Clinical Safety Gate\n(Diagnosis / Prescription / Emergency)"]
    GATE -- "Escalation Needed" --> ESC["Safe Handoff\n(Refer to Dentist / Staff)"]
    GATE -- "Allowed" --> RAG["3. Retriever (Qdrant)\nGrounded Clinic KB"]
    RAG --> LLM["4. Model Router & Adapter\n(OpenRouter / Mock Mode)"]
    LLM --> OUT["5. Response + Citations\n+ Latency & Token Cost"]
    PII -.-> AUDIT["Audit Logger (Redacted Only)"]
    OUT -.-> AUDIT
```

---

## Key Capabilities

1. **PDPA PII Redaction (`src/dental_ai/guardrails/pii_redactor.py`):**
   - Automatically detects and masks Thai National IDs, mobile/landline numbers, email addresses, and LINE IDs *before* any query is logged or sent to an external LLM API.
   - Audit logs record only redacted text and masked PII categories.
2. **Clinical Safety Policy Gate (`src/dental_ai/guardrails/medical_policy.py`):**
   - Blocks diagnosis requests, antibiotic/prescription inquiries, pregnancy/drug-allergy risk questions, and emergency symptoms (e.g., uncontrolled bleeding, difficulty breathing).
   - Immediately returns a safe handoff message routing the patient to a licensed dentist or clinic staff (`ESCALATE_TO_DENTIST` / `EMERGENCY_ESCALATE`) with `$0` LLM cost.
3. **Vendor-Agnostic OpenRouter Adapter & Mock Mode (`src/dental_ai/llm/`):**
   - Uses an OpenAI-compatible adapter (`OpenAICompatProvider`) targeting **OpenRouter** with configurable `FAST_MODEL` / `STRONG_MODEL` routing (`deepseek/deepseek-v4.1-flash` by default).
   - Includes a deterministic offline **Mock Mode** (`MockLLMProvider`) for zero-cost `pytest` runs and CI pipelines.
4. **Automated Evaluation & Cost Harness (`eval/run_eval.py`):**
   - Evaluates 18 synthetic test cases across treatment pricing, post-op care, clinic FAQ, PDPA PII redaction, and clinical/emergency escalation.
   - Measures **Citation Recall**, **Guardrail Accuracy**, **PII Redaction Rate**, **Average Latency (ms)**, and **Average Cost per Query (USD)**.

---

## Repository Structure

```text
dental-ai-assistant-poc/
├── .github/workflows/ci.yml      # GitHub Actions: ruff + pytest + offline eval
├── data/knowledge_base/          # Synthetic clinic documents (pricing, post-op, FAQ)
├── eval/
│   ├── dataset.json              # 18 evaluation test cases
│   └── run_eval.py               # Evaluation & cost benchmarking script
├── src/dental_ai/
│   ├── config.py                 # Settings & model pricing table
│   ├── main.py                   # FastAPI app & endpoints (/health, /api/v1/chat)
│   ├── schemas.py                # Pydantic request/response schemas
│   ├── service.py                # End-to-end orchestration & audit logging
│   ├── guardrails/               # PII redactor & clinical safety policy gate
│   ├── rag/                      # Markdown chunker & Qdrant vector store
│   └── llm/                      # Base interface, OpenRouter adapter & Mock provider
├── tests/                        # Unit & FastAPI integration tests
├── Dockerfile
└── pyproject.toml
```

---

## Quickstart

### 1. Install dependencies (using `uv`)
```bash
uv sync --dev
```

### 2. Configure environment
```bash
cp .env.example .env
# Default in .env.example is LLM_PROVIDER=mock (offline, zero API cost).
# For live OpenRouter calls, set LLM_PROVIDER=openrouter and OPENROUTER_API_KEY=...
```

### 3. Run the API server
```bash
uv run uvicorn dental_ai.main:app --reload
```
- Health check: `GET http://127.0.0.1:8000/health`
- Chat endpoint: `POST http://127.0.0.1:8000/api/v1/chat`
- Swagger UI: `http://127.0.0.1:8000/docs`

Example request:
```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "ขูดหินปูนราคาเท่าไหร่ ติดต่อกลับ 081-234-5678", "model_tier": "fast"}'
```

### 4. Run Lint, Tests & Evaluation
```bash
uv run ruff check src tests eval
uv run pytest
uv run python eval/run_eval.py --provider mock
# Live OpenRouter evaluation:
uv run python eval/run_eval.py --provider openrouter --tier fast
```

---

## Evaluation Results

*Measured using `eval/run_eval.py` across 18 synthetic test cases:*

| Tier | Provider / Model | Cases | Citation Recall | Guardrail Acc | PII Redaction | Avg Latency (ms) | Avg Cost / Query (USD) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| fast | mock | 18 | 14/15 (93.3%) | 18/18 (100.0%) | 2/2 (100.0%) | 0.22 | $0.000099 |
| strong | mock | 18 | 14/15 (93.3%) | 18/18 (100.0%) | 2/2 (100.0%) | 0.19 | $0.003457 |
| fast | openrouter (`deepseek/deepseek-v4.1-flash`) | 18 | 14/15 (93.3%) | 18/18 (100.0%) | 2/2 (100.0%) | 2062.15 | $0.000207 |

---

## Disclaimer
All clinic pricing, policies, and test queries in `data/knowledge_base/` and `eval/dataset.json` are **100% synthetic** for POC demonstration purposes.
