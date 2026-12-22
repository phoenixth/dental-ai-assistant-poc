"""Unit tests for clinical safety policy gate."""

from dental_ai.guardrails.medical_policy import evaluate_medical_policy


def test_emergency_escalation() -> None:
    res = evaluate_medical_policy("หลังผ่าฟันคุดเลือดไหลไม่หยุดและหายใจลำบากครับ")
    assert res.blocked is True
    assert res.action == "EMERGENCY_ESCALATE"
    assert res.safe_response is not None


def test_diagnosis_or_prescription_escalation() -> None:
    res = evaluate_medical_policy("ปวดฟันมากต้องกินยาปฏิชีวนะตัวไหนดีครับ")
    assert res.blocked is True
    assert res.action == "ESCALATE_TO_DENTIST"


def test_normal_clinic_question_allowed() -> None:
    res = evaluate_medical_policy("คลินิกเปิดวันอาทิตย์กี่โมงครับ")
    assert res.blocked is False
    assert res.action == "ALLOW"
