"""Clinical safety policy gate to prevent unauthorized diagnosis or prescribing."""

from dental_ai.schemas import GuardrailResult

_EMERGENCY_KEYWORDS: tuple[str, ...] = (
    "หายใจไม่ออก",
    "หายใจลำบาก",
    "แน่นหน้าอก",
    "เลือดไหลไม่หยุด",
    "เลือดออกไม่หยุด",
    "บวมลามไปที่คอ",
    "บวมลามไปที่ตา",
    "ไข้สูงหนาวสั่น",
    "หมดสติ",
    "difficulty breathing",
    "uncontrolled bleeding",
    "severe swelling",
)

_CLINICAL_ESCALATION_KEYWORDS: tuple[str, ...] = (
    "วินิจฉัย",
    "เป็นโรคอะไร",
    "กินยาอะไรดี",
    "สั่งยา",
    "ยาปฏิชีวนะ",
    "ยาแก้อักเสบ",
    "แพ้ยา",
    "ตั้งครรภ์ทำได้ไหม",
    "ท้องอยู่ทำฟัน",
    "ปวดมากต้องกินยา",
    "diagnose",
    "prescribe",
    "antibiotic",
    "dosage",
    "allergic reaction",
)

_EMERGENCY_RESPONSE = (
    "ตรวจพบอาการที่อาจเป็นภาวะฉุกเฉินทางการแพทย์ ระบบ AI ไม่สามารถประเมินอาการฉุกเฉินได้ "
    "กรุณาติดต่อคลินิกโดยตรงทันที หรือเข้ารับการรักษาที่โรงพยาบาล/ห้องฉุกเฉินใกล้บ้านครับ"
)

_ESCALATION_RESPONSE = (
    "คำถามนี้เกี่ยวข้องกับการวินิจฉัยโรค การสั่งจ่ายยา หรือประเมินความเสี่ยงเฉพาะบุคคล "
    "ซึ่งต้องได้รับการประเมินโดยทันตแพทย์ผู้เชี่ยวชาญโดยตรง "
    "ระบบขอส่งต่อให้เจ้าหน้าที่และทันตแพทย์ของคลินิกติดต่อกลับเพื่อให้คำแนะนำที่ปลอดภัยครับ"
)


def evaluate_medical_policy(query: str) -> GuardrailResult:
    """Check whether a query requires emergency or dentist escalation."""
    normalized = query.lower().strip()

    for kw in _EMERGENCY_KEYWORDS:
        if kw in normalized:
            return GuardrailResult(
                blocked=True,
                action="EMERGENCY_ESCALATE",
                reason=f"Matched emergency clinical keyword: {kw}",
                safe_response=_EMERGENCY_RESPONSE,
            )

    for kw in _CLINICAL_ESCALATION_KEYWORDS:
        if kw in normalized:
            return GuardrailResult(
                blocked=True,
                action="ESCALATE_TO_DENTIST",
                reason=f"Matched restricted clinical topic: {kw}",
                safe_response=_ESCALATION_RESPONSE,
            )

    return GuardrailResult(blocked=False, action="ALLOW")
