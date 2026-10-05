"""LLM access behind one small interface, so any step can be given any model or a fake."""

from dataclasses import dataclass, field
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class LLMSettings:
    model: str
    temperature: float = 0.7
    max_tokens: int = 1200
    top_p: float = 1.0
    reasoning_effort: str | None = None  # "low" | "medium" | "high" for reasoning models


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0


class LLMClient(Protocol):
    def complete(self, messages: list[ChatMessage], settings: LLMSettings) -> LLMResponse: ...


@dataclass
class UsageLedger:
    """Running total of what the LLM calls in one Interview cost."""

    calls: list[tuple[str, LLMResponse]] = field(default_factory=list)

    def record(self, step: str, response: LLMResponse) -> None:
        self.calls.append((step, response))

    @property
    def total_cost_usd(self) -> float:
        return sum(r.cost_usd for _, r in self.calls)

    @property
    def total_tokens(self) -> int:
        return sum(r.prompt_tokens + r.completion_tokens for _, r in self.calls)


class OpenRouterClient:
    """Calls OpenRouter's OpenAI-compatible chat endpoint.

    Every request asks OpenRouter to route only to providers that do not store or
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

    def complete(self, messages: list[ChatMessage], settings: LLMSettings) -> LLMResponse:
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
