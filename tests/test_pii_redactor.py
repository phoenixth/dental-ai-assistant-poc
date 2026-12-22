"""Unit tests for PDPA PII redaction."""

from dental_ai.guardrails.pii_redactor import redact_pii


def test_redact_thai_phone_and_id() -> None:
    text = "ติดต่อกลับเบอร์ 083-292-4664 เลขบัตร 1-1004-00123-45-6 ครับ"
    res = redact_pii(text)
    assert "083-292-4664" not in res.redacted_text
    assert "1-1004-00123-45-6" not in res.redacted_text
    assert "[REDACTED_PHONE]" in res.redacted_text
    assert "[REDACTED_THAI_ID]" in res.redacted_text
    assert set(res.masked_types) == {"THAI_NATIONAL_ID", "PHONE_NUMBER"}


def test_redact_email_and_line_id() -> None:
    text = "ส่งใบเสร็จมาที่ somchai@example.com หรือ LINE ID: somchai_99"
    res = redact_pii(text)
    assert "somchai@example.com" not in res.redacted_text
    assert "somchai_99" not in res.redacted_text
    assert "[REDACTED_EMAIL]" in res.redacted_text
    assert "[REDACTED_LINE_ID]" in res.redacted_text


def test_clean_text_has_no_redactions() -> None:
    text = "ขูดหินปูนราคาเท่าไหร่ครับ ใช้สิทธิ์ประกันสังคมได้ไหม"
    res = redact_pii(text)
    assert res.redacted_text == text
    assert res.masked_types == []
    assert res.redaction_count == 0
