"""LLMClient implementation for OpenRouter's OpenAI-compatible chat endpoint."""

from interview_practice.backend.shared.llm.client import ChatMessage, LLMResponse, LLMSettings

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterClient:
    """Every request asks OpenRouter to route only to providers that do not store or
    train on prompts (the CV and Job Description are personal data), and to return
    the real cost of the call.
    """

    def __init__(self, api_key: str, app_name: str = "Interview Practice"):
        from openai import OpenAI

        self._client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=api_key,
            default_headers={"X-Title": app_name},
        )

    def complete(self, messages: list[ChatMessage], settings: LLMSettings,
                 purpose: str) -> LLMResponse:
        extra_body: dict = {
            "provider": {"data_collection": "deny"},
            "usage": {"include": True},
        }
        if settings.reasoning_effort:
            extra_body["reasoning"] = {"effort": settings.reasoning_effort}
        completion = self._client.chat.completions.create(
            model=settings.model,
            messages=[{"role": m.role, "content": m.content} for m in messages],
            temperature=settings.temperature,
            max_tokens=settings.max_tokens,
            top_p=settings.top_p,
            extra_body=extra_body,
        )
        usage = completion.usage
        cost = getattr(usage, "cost", None) if usage else None
        if cost is None and usage is not None:
            cost = (usage.model_extra or {}).get("cost", 0.0)
        return LLMResponse(
            text=completion.choices[0].message.content or "",
            model=completion.model or settings.model,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            cost_usd=float(cost or 0.0),
        )
