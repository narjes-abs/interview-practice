"""Free, rule-based checks on Candidate text: size and prompt-injection patterns."""

import re
from dataclasses import dataclass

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
