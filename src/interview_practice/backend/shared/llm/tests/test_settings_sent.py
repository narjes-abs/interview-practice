"""What the app sends to OpenRouter and records for evaluation runs."""

from dataclasses import asdict
from types import SimpleNamespace

from interview_practice.backend.shared.llm.client import (
    ChatMessage,
    LLMResponse,
    LLMSettings,
    UsageLedger,
)
from interview_practice.backend.shared.llm.openrouter import OpenRouterClient


def test_settings_have_no_top_p():
    assert "top_p" not in asdict(LLMSettings("openai/gpt-5-nano"))


def test_requests_send_no_top_p():
    sent: dict = {}

    def create(**kwargs):
        sent.update(kwargs)
        message = SimpleNamespace(content="ok")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=None,
                               model="openai/gpt-5-nano")

    client = OpenRouterClient("test-key")
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    client.complete([ChatMessage("user", "hi")], LLMSettings("openai/gpt-5-nano"), "test")
    assert "top_p" not in sent and sent["temperature"] == 0.7


def _client_replying(model: str, provider: str | None = "Together") -> OpenRouterClient:
    """An OpenRouter client whose API answers with `model` (and optionally a provider)."""
    usage = SimpleNamespace(prompt_tokens=1200, completion_tokens=210, cost=0.0004,
                            model_extra={})

    def create(**kwargs):
        message = SimpleNamespace(content="ok")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage,
                               model=model, model_extra={"provider": provider} if provider else {})

    client = OpenRouterClient("test-key")
    client._client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return client


def test_the_log_shows_which_model_a_router_picked(caplog):
    client = _client_replying("deepseek/deepseek-v4.1-flash")
    with caplog.at_level("INFO", logger="interview_practice"):
        response = client.complete([ChatMessage("user", "hi")], LLMSettings("typesafe/jev-router"),
                                   "interviewer")
    assert response.model == "deepseek/deepseek-v4.1-flash" and response.provider == "Together"
    [line] = [r.getMessage() for r in caplog.records]
    assert "[interviewer]" in line
    assert "typesafe/jev-router → deepseek/deepseek-v4.1-flash via Together" in line
    assert "1,200 in / 210 out" in line and "$0.0004" in line


def test_the_log_names_just_the_model_when_nothing_was_routed(caplog):
    client = _client_replying("openai/gpt-5-nano", provider=None)
    with caplog.at_level("INFO", logger="interview_practice"):
        response = client.complete([ChatMessage("user", "hi")], LLMSettings("openai/gpt-5-nano"),
                                   "safe_guard")
    assert response.provider == ""
    [line] = [r.getMessage() for r in caplog.records]
    assert "[safe_guard] openai/gpt-5-nano ·" in line and "→" not in line


def test_the_usage_ledger_lists_the_models_that_answered_each_step():
    ledger = UsageLedger()
    ledger.record("interviewer", LLMResponse("a", "deepseek/x", provider="Together"))
    ledger.record("interviewer", LLMResponse("b", "deepseek/x", provider="Together"))
    ledger.record("interviewer", LLMResponse("c", "qwen/y"))
    ledger.record("report", LLMResponse("d", "anthropic/claude-sonnet-5.5"))
    assert ledger.models_by_step() == {
        "interviewer": ["deepseek/x via Together", "qwen/y"],
        "report": ["anthropic/claude-sonnet-5.5"]}
