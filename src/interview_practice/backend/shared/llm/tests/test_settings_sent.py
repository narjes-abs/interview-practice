"""What the app sends to OpenRouter and records for evaluation runs."""

from dataclasses import asdict
from types import SimpleNamespace

from interview_practice.backend.shared.llm.client import ChatMessage, LLMSettings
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
