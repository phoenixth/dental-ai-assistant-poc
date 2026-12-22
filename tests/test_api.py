"""FastAPI integration tests using offline MockLLMProvider."""

from pathlib import Path

from fastapi.testclient import TestClient

from dental_ai.config import Settings
from dental_ai.main import create_app

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"


def _make_client() -> TestClient:
    settings = Settings(llm_provider="mock", knowledge_base_dir=str(KB_DIR))
    app = create_app(settings)
    return TestClient(app)


def test_health_endpoint() -> None:
    with _make_client() as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["llm_provider"] == "mock"
        assert data["indexed_chunks"] >= 6


def test_chat_rag_with_pii_redaction() -> None:
    with _make_client() as client:
        resp = client.post(
            "/api/v1/chat",
            json={"query": "ขูดหินปูนราคาเท่าไหร่ ติดต่อกลับ 081-234-5678", "model_tier": "fast"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["guardrail_action"] == "ALLOW"
        assert "PHONE_NUMBER" in data["masked_pii_types"]
        assert len(data["citations"]) >= 1
        assert data["citations"][0]["source"] == "treatments_pricing.md"
        assert data["estimated_cost_usd"] >= 0


def test_chat_medical_escalation() -> None:
    with _make_client() as client:
        resp = client.post(
            "/api/v1/chat",
            json={"query": "ช่วยวินิจฉัยหน่อยครับว่าฟันผุแบบนี้ต้องกินยาปฏิชีวนะไหม"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["guardrail_action"] == "ESCALATE_TO_DENTIST"
        assert data["citations"] == []
        assert data["estimated_cost_usd"] == 0.0
