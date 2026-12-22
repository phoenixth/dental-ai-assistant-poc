# Dental AI Assistant POC — Agent & Workflow Rules (`AGENTS.md`)

Portfolio POC: PDPA-aware Dental Clinic RAG Assistant (`FastAPI` + `Qdrant` + `OpenRouter` + `Mock Mode`).
All clinic data, pricing, and test cases in this repo are **100% synthetic**.

---

## Layout

```text
data/knowledge_base/          Synthetic clinic markdown docs (pricing, post-op, FAQ)
src/dental_ai/
  config.py                   Settings & model pricing table
  main.py                     FastAPI app (/health, /api/v1/chat)
  service.py                  End-to-end orchestration & redacted audit logging
  guardrails/                 Code-layer PDPA PII redactor & clinical safety gate
  rag/                        Markdown chunker & Qdrant vector store
  llm/                        Base interface, OpenRouter adapter, Mock provider
eval/                         18-case evaluation dataset & benchmark runner
tests/                        Unit & FastAPI integration tests (mock mode)
.github/workflows/ci.yml      Lint + pytest + offline mock eval
.github/workflows/ai-review.yml  Automated PR diff review via OpenRouter
README.md / README.th.md      Bilingual documentation (keep in sync)
```

---

## AI Automated Delivery Workflow (Pattern-First, GitHub-Native)

Branching model: **`develop`** (integration) and **`main`** (production/release). All `feat/*`, `fix/*`, and `chore/*` branches fork from `develop` and open PRs into `--base develop`.

This repository follows a structured **Agentic AI Harness** separating orchestration, execution, deterministic verification, and human approval:

```text
1. Issue Intake      gh issue view <id> (read requirements & acceptance criteria)
2. Analysis & Plan   Inspect affected files + propose concise plan + branch from `develop`
   ──▶ [HITL Gate 1] Human approves plan before any code edit
3. Implementation    Edit code + add/update tests (preserve existing behavior)
4. Local Verify      Run ruff + pytest + mock eval AFTER the final edit (must pass 100%)
   ──▶ [HITL Gate 2] Show proposed commit messages (logic vs. spec/test separated) & get commit approval
5. Commit            Commit logic/config files and spec/test files separately
   ──▶ [HITL Gate 3] Explicit human approval before every `git push`
6. Push & Branch CI  Push branch and verify GitHub Actions `ci.yml` is GREEN before opening PR
7. Open PR & Review  `gh pr create --base develop` (only after Local Verify + Branch CI pass) → `ai-review.yml` runs
8. Automated Fixes   Agent reads PR review comments, fixes valid issues, re-runs step 4–6
9. Merge & Release   Merge into `develop` (auto-closes Issue via `Closes #<id>`); release `develop` → `main` via PR
10. Failure Audit    If any bug/eval miss occurred, classify failure mode + add regression test
```

### Human-in-the-Loop (HITL) Gates
1. **Gate 1 (Before Coding):** Present files to modify, architectural impact, and verification steps. Do not edit code until approved.
2. **Gate 2 (Before Commit):** Split commits between **logic/implementation/config** and **spec/test** files (`tests/`, `eval/`). Always display the proposed commit message(s) and wait for human approval before running `git commit`.
3. **Gate 3 (Before Push / PR / Live API Spend):** `git push` is a separate guardrail requiring explicit human approval every time. Never open a PR (`gh pr create`) until both local tests and remote branch CI (`ci.yml`) have passed.

---

## Core Engineering & Guardrail Rules

1. **Zero-Cost Default (`mock` first):**
   - `pytest` and CI (`ci.yml`) must always run with `LLM_PROVIDER=mock`.
   - Never call the live OpenRouter API during automated tests or unprompted development.
2. **PDPA & Secret Hygiene:**
   - `redact_pii()` must run *before* any audit log or external LLM call.
   - Never log raw PII, `.env`, or `OPENROUTER_API_KEY`.
3. **Code-Layer Clinical Guardrails:**
   - Never rely on system prompts alone for medical safety. Diagnosis, prescription, and emergency escalation must be enforced deterministically in `src/dental_ai/guardrails/medical_policy.py`.
4. **Failure-Mode Audit & Zero Regressions:**
   - Whenever an agent mistake or eval miss occurs (e.g., retrieval miss, PII leak, guardrail false-negative), record the root cause and add a deterministic test in `tests/` or `eval/dataset.json` so it cannot recur.
5. **Bilingual Documentation Sync:**
   - Keep `README.md` (EN) and `README.th.md` (TH) in sync whenever architecture, config, or verified evaluation results change.
6. **Mandatory Verification Commands (run after every code change):**
   - `uv run ruff check src tests eval`
   - `uv run pytest`
   - `uv run python eval/run_eval.py --provider mock`
