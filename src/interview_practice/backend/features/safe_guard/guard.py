"""Safe guard: finds harmful sentences in the Candidate's own text (free rule checks, then
an optional LLM check). Documents get those sentences cut; an Answer with any is blocked."""

from dataclasses import dataclass, field

from interview_practice.backend.features.safe_guard.rules import cut, find_harmful, too_long
from interview_practice.backend.shared.llm.client import (
    ChatMessage,
    LLMClient,
    LLMResponse,
    LLMSettings,
)
from interview_practice.backend.shared.prompting.json_output import (
    JSONOutputError,
    parse_json_object,
)
from interview_practice.backend.shared.prompting.library import PromptFolder
from interview_practice.backend.shared.prompting.techniques import (
    PromptTechnique,
    build_system_prompt,
)

PURPOSE = "safe_guard"
PROMPTS = PromptFolder.beside(__file__)
ANSWER = "Your Answer"


class TextTooLong(ValueError):
    """The text is over its limit; the message says which field and limit."""


@dataclass(frozen=True)
class Cleaned:
    text: str
    removed: list[str] = field(default_factory=list)
    response: LLMResponse | None = None


@dataclass(frozen=True)
class AnswerCheck:
    allowed: bool
    reason: str = ""
    response: LLMResponse | None = None


class SafeGuard:
    def __init__(self, llm: LLMClient, settings: LLMSettings,
                 technique: PromptTechnique = PromptTechnique.ZERO_SHOT):
        self._llm, self._settings, self._technique = llm, settings, technique

    def clean(self, text: str, field_name: str, max_chars: int, use_llm: bool) -> Cleaned:
        """The text with its harmful sentences cut. Raises TextTooLong."""
        problem = too_long(text, field_name, max_chars)
        if problem:
            raise TextTooLong(problem)
        harmful, response = self._find(text, field_name, use_llm)
        remaining, removed = cut(text, harmful)
        return Cleaned(remaining, removed, response)

    def check_answer(self, text: str, max_chars: int, use_llm: bool) -> AnswerCheck:
        problem = too_long(text, ANSWER, max_chars)
        if problem:
            return AnswerCheck(False, problem)
        harmful, response = self._find(text, ANSWER, use_llm)
        _, found = cut(text, harmful)  # a quote that is not in the Answer does not count
        if found:
            return AnswerCheck(False, f"{ANSWER} looks like it tries to change the app's "
                                      "instructions. Please rephrase it as normal text.", response)
        return AnswerCheck(True, response=response)

    def _find(self, text: str, field_name: str, use_llm: bool
              ) -> tuple[list[str], LLMResponse | None]:
        harmful = find_harmful(text)
        if not use_llm or not text.strip():
            return harmful, None
        response = self._llm.complete(
            [ChatMessage("system", build_system_prompt(PROMPTS, self._technique)),
             ChatMessage("user", PROMPTS.render("user", field_name=field_name, text=text))],
            self._settings, PURPOSE,
        )
        try:
            quotes = parse_json_object(response.text).get("harmful") or []
        except JSONOutputError:
            return harmful, response  # fail open: the rule check already ran
        if not isinstance(quotes, list):
            quotes = []
        return harmful + [str(quote) for quote in quotes], response
