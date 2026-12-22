"""OpenAI-compatible adapter for OpenRouter (and OpenAI/Gemini endpoints)."""

from openai import OpenAI

from dental_ai.config import Settings
from dental_ai.llm.base import BaseLLMProvider, LLMResult, estimate_cost_usd
from dental_ai.schemas import Citation

_SYSTEM_PROMPT = (
    "คุณคือผู้ช่วยอัตโนมัติของคลินิกทันตกรรม (Dental Clinic Assistant)\n"
    "กฎสำคัญ:\n"
    "1. ตอบคำถามโดยอ้างอิงจาก Context ที่ให้เท่านั้น หากไม่มีข้อมูลให้แจ้งว่าไม่พบข้อมูลและแนะนำให้ติดต่อเจ้าหน้าที่\n"
    "2. ห้ามวินิจฉัยโรคหรือสั่งจ่ายยาโดยเด็ดขาด\n"
    "3. ตอบอย่างสุภาพ กระชับ และระบุแหล่งอ้างอิง [source - section] ท้ายคำตอบ"
)


class OpenAICompatProvider(BaseLLMProvider):
    """Calls OpenRouter (or any OpenAI-compatible /v1/chat/completions API)."""

    def __init__(self, settings: Settings) -> None:
        if not settings.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY is required when LLM_PROVIDER=openrouter")

        self.client = OpenAI(
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
            default_headers={
                "HTTP-Referer": settings.openrouter_site_url,
                "X-Title": settings.openrouter_app_name,
            },
        )

    def generate(
        self,
        query: str,
        citations: list[Citation],
        model: str,
    ) -> LLMResult:
        context_block = "\n\n".join(
            f"[{c.source} | {c.section}]\n{c.excerpt}" for c in citations
        )
        user_content = (
            f"Context:\n{context_block or 'ไม่มีข้อมูลในฐานความรู้'}\n\n"
            f"คำถาม: {query}"
        )

        resp = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.2,
            max_tokens=512,
        )

        usage = resp.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        content = resp.choices[0].message.content or ""

        return LLMResult(
            content=content.strip(),
            model=model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            estimated_cost_usd=estimate_cost_usd(model, prompt_tokens, completion_tokens),
        )
