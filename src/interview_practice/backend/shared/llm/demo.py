"""LLMClient implementation that needs no API key: each step's scripted reply comes
from that feature's own `demo.py`, registered by purpose in the bootstrap."""

from collections.abc import Callable, Mapping

from interview_practice.backend.shared.llm.client import ChatMessage, LLMResponse, LLMSettings

DEMO_MODEL = "demo/scripted"

DemoReply = Callable[[list[ChatMessage]], str]


class DemoLLMClient:
    def __init__(self, replies: Mapping[str, DemoReply]):
        self._replies = dict(replies)

    def complete(self, messages: list[ChatMessage], settings: LLMSettings,
                 purpose: str) -> LLMResponse:
        try:
            reply = self._replies[purpose]
        except KeyError:
            raise KeyError(f"No demo reply registered for purpose {purpose!r}") from None
        return LLMResponse(text=reply(messages), model=DEMO_MODEL)
