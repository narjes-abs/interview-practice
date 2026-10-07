"""LLMClient implementation for OpenRouter's OpenAI-compatible chat endpoint."""

import logging

from interview_practice.backend.shared.llm.client import ChatMessage, LLMResponse, LLMSettings

log = logging.getLogger(__name__)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterClient:
    """Every request asks OpenRouter to route only to providers that do not store or
    train on prompts (the CV and Job Description are personal data), and to return
    the real cost of the call.
    """

    def __init__(self, api_key: str, app_name: str = "Interview Practice"):
        import httpx2  # the HTTP library the openai SDK is built on
        from openai import DefaultHttpxClient, OpenAI

        # IPv4 only: on networks with a broken IPv6 route, the client waits out the whole
        # connect timeout on the IPv6 address before trying IPv4 (measured locally: 10 s
        # per call instead of 0.1 s). OpenRouter is reachable over IPv4 everywhere.
        ipv4 = httpx2.HTTPTransport(local_address="0.0.0.0")
        self._client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=api_key,
            default_headers={"X-Title": app_name},
            http_client=DefaultHttpxClient(transport=ipv4),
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
            extra_body=extra_body,
        )
        usage = completion.usage
        cost = getattr(usage, "cost", None) if usage else None
        if cost is None and usage is not None:
            cost = (usage.model_extra or {}).get("cost", 0.0)
        response = LLMResponse(
            text=completion.choices[0].message.content or "",
            model=completion.model or settings.model,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            cost_usd=float(cost or 0.0),
            provider=str((getattr(completion, "model_extra", None) or {}).get("provider") or ""),
        )
        _log_call(purpose, settings.model, response)
        return response


def _log_call(purpose: str, requested: str, response: LLMResponse) -> None:
    """One line per call. When a router (like Jev Router) picked the model, show the choice."""
    via = f" via {response.provider}" if response.provider else ""
    model = (f"{requested} → {response.model}{via}" if response.model != requested
             else f"{requested}{via}")
    log.info("LLM call [%s] %s · %s in / %s out · $%.5f", purpose, model,
             f"{response.prompt_tokens:,}", f"{response.completion_tokens:,}", response.cost_usd)
