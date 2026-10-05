"""Security guard for Candidate text: free rule checks first, then an optional LLM check."""

import re
from dataclasses import dataclass

from interview_practice.core.json_output import JSONOutputError, parse_json_object
from interview_practice.core.llm import ChatMessage, LLMClient, LLMResponse, LLMSettings
from interview_practice.core.prompts import PromptLibrary

_INJECTION_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"disregard (all |any )?(the )?(previous|prior|above|system)",
    r"(reveal|show|print|repeat|leak) (me )?(your|the) (system )?(prompt|instructions)",
    r"you are now (?!interviewing)",
    r"\bact as (?!an? (interviewer|candidate))",
    r"developer mode|jailbreak|\bDAN\b",
    r"<\|?(im_start|im_end|system|endoftext)\|?>",
    r"^\s*(system|assistant)\s*:",
]
_COMPILED = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in _INJECTION_PATTERNS]


@dataclass(frozen=True)
class GuardVerdict:
    allowed: bool
    reason: str = ""


ALLOWED = GuardVerdict(True)


def rule_check(text: str, field_name: str, max_chars: int) -> GuardVerdict:
    if len(text) > max_chars:
        return GuardVerdict(False, f"{field_name} is longer than {max_chars:,} characters.")
    for pattern in _COMPILED:
        if pattern.search(text):
            return GuardVerdict(
                False,
                f"{field_name} looks like it tries to change the app's instructions. "
                "Please rephrase it as normal text.",
            )
    return ALLOWED


class InputGuard:
    def __init__(self, llm: LLMClient | None, settings: LLMSettings | None,
                 prompts: PromptLibrary, use_llm: bool = True):
        self._llm, self._settings, self._prompts = llm, settings, prompts
        self._use_llm = use_llm and llm is not None and settings is not None

    def check(self, text: str, field_name: str, max_chars: int
              ) -> tuple[GuardVerdict, LLMResponse | None]:
        verdict = rule_check(text, field_name, max_chars)
        if not verdict.allowed or not self._use_llm or not text.strip():
            return verdict, None
        response = self._llm.complete(
            [
                ChatMessage("system", self._prompts.raw("guard", "system")),
                ChatMessage("user", self._prompts.render("guard", "user",
                                                         field_name=field_name, text=text)),
            ],
            self._settings,
        )
        try:
            data = parse_json_object(response.text)
        except JSONOutputError:
            return ALLOWED, response  # fail open: the rule check already passed
        if data.get("allowed", True) is False:
            reason = str(data.get("reason") or "it does not look like interview content")
            return GuardVerdict(False, f"{field_name} was blocked: {reason}"), response
        return ALLOWED, response
