"""Deterministic mock LLM provider for offline testing, CI, and zero-cost demos."""

from dental_ai.llm.base import BaseLLMProvider, LLMResult, estimate_cost_usd
from dental_ai.schemas import Citation


class MockLLMProvider(BaseLLMProvider):
    """Generates grounded responses directly from RAG citations without network calls."""

    def generate(
        self,
        query: str,
        citations: list[Citation],
        model: str,
    ) -> LLMResult:
        if not citations:
            answer = (
                "ขออภัยครับ ยังไม่พบข้อมูลที่ตรงกับคำถามในฐานความรู้ของคลินิก "
                "แนะนำให้สอบถามเจ้าหน้าที่คลินิกโดยตรงครับ"
            )
        else:
            top = citations[0]
            answer = (
                f"ข้อมูลจากเอกสารคลินิก ({top.source} - {top.section}):\n"
                f"{top.excerpt}\n\n"
                "หมายเหตุ: ข้อมูลเบื้องต้นนี้ใช้อ้างอิงเท่านั้น แนะนำให้ปรึกษาทันตแพทย์เพื่อประเมินเพิ่มเติมครับ"
            )

        prompt_tokens = max(80, len(query) + sum(len(c.excerpt) for c in citations) // 2)
        completion_tokens = max(40, len(answer) // 2)

        return LLMResult(
            content=answer,
            model=f"mock:{model}",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=estimate_cost_usd(model, prompt_tokens, completion_tokens),
        )
