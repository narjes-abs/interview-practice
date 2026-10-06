"""InputGuard: the free rule checks first, then an optional LLM check."""

from interview_practice.backend.features.security_guard.rules import (
    ALLOWED,
    GuardVerdict,
    rule_check,
)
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

PURPOSE = "guard"
PROMPTS = PromptFolder.beside(__file__)


class InputGuard:
    def __init__(self, llm: LLMClient, settings: LLMSettings, use_llm: bool = True,
                 technique: PromptTechnique = PromptTechnique.ZERO_SHOT):
        self._llm, self._settings, self._use_llm = llm, settings, use_llm
        self._technique = technique

    def check(self, text: str, field_name: str, max_chars: int
              ) -> tuple[GuardVerdict, LLMResponse | None]:
        verdict = rule_check(text, field_name, max_chars)
        if not verdict.allowed or not self._use_llm or not text.strip():
            return verdict, None
        response = self._llm.complete(
            [ChatMessage("system", build_system_prompt(PROMPTS, self._technique)),
             ChatMessage("user", PROMPTS.render("user", field_name=field_name, text=text))],
            self._settings, PURPOSE,
        )
        try:
            data = parse_json_object(response.text)
        except JSONOutputError:
            return ALLOWED, response  # fail open: the rule check already passed
        if data.get("allowed", True) is False:
            reason = str(data.get("reason") or "it does not look like interview content")
            return GuardVerdict(False, f"{field_name} was blocked: {reason}"), response
        return ALLOWED, response
