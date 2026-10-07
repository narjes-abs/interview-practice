"""The LLM seam: one small interface, so any step can be given any model or the demo."""

from dataclasses import dataclass, field, replace
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class LLMSettings:
    model: str
    temperature: float = 0.7
    max_tokens: int = 1200
    reasoning_effort: str | None = None  # "low" | "medium" | "high" for reasoning models


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    provider: str = ""  # who served the call (e.g. "Together"), when the API says


class LLMClient(Protocol):
    def complete(self, messages: list[ChatMessage], settings: LLMSettings,
                 purpose: str) -> LLMResponse:
        """Run one chat completion. `purpose` names the step (e.g. "safe_guard"); real
        clients may ignore it, the demo client uses it to pick a scripted reply."""
        ...


@dataclass
class UsageLedger:
    """Running total of what the LLM calls in one Interview cost."""

    calls: list[tuple[str, LLMResponse]] = field(default_factory=list)

    def record(self, step: str, response: LLMResponse) -> None:
        """Keep the call's model, tokens and cost, but not its reply: a reply can quote the
        Candidate's CV, which must never be stored (the history saves this ledger)."""
        self.calls.append((step, replace(response, text="")))

    def models_by_step(self) -> dict[str, list[str]]:
        """The models that actually answered each step, with the provider when known; a
        router (like Jev Router) shows the model it picked."""
        result: dict[str, list[str]] = {}
        for step, response in self.calls:
            label = response.model + (f" via {response.provider}" if response.provider else "")
            if label not in result.setdefault(step, []):
                result[step].append(label)
        return result

    @property
    def total_cost_usd(self) -> float:
        return sum(r.cost_usd for _, r in self.calls)

    @property
    def total_tokens(self) -> int:
        return sum(r.prompt_tokens + r.completion_tokens for _, r in self.calls)
