"""Free, rule-based checks on the Candidate's own text: size and prompt-injection patterns."""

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
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|\n+")


def too_long(text: str, field_name: str, max_chars: int) -> str:
    """The rejection message when the text is over its limit, else ""."""
    if len(text) > max_chars:
        return f"{field_name} is longer than {max_chars:,} characters."
    return ""


def find_harmful(text: str) -> list[str]:
    """The sentences (or lines) that match a prompt-injection pattern, quoted from the text."""
    parts = (part.strip() for part in _SENTENCE_BREAK.split(text))
    return [part for part in parts if part and any(p.search(part) for p in _COMPILED)]


def cut(text: str, harmful: list[str]) -> tuple[str, list[str]]:
    """Remove every copy of each harmful quote (whitespace may differ). Returns the remaining
    text, tidied, and the quotes actually removed; the text is unchanged if none were found."""
    remaining, removed = text, []
    for quote in dict.fromkeys(q.strip() for q in harmful if q.strip()):
        pattern = r"\s+".join(map(re.escape, quote.split()))
        remaining, count = re.subn(pattern, "", remaining)
        if count:
            removed.append(quote)
    return (_tidy(remaining), removed) if removed else (text, [])


def _tidy(text: str) -> str:
    lines = [re.sub(r"[ \t]{2,}", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# ---- old interface, removed once the guard uses clean()/check_answer() ----

@dataclass(frozen=True)
class GuardVerdict:
    allowed: bool
    reason: str = ""


ALLOWED = GuardVerdict(True)


def rule_check(text: str, field_name: str, max_chars: int) -> GuardVerdict:
    problem = too_long(text, field_name, max_chars)
    if problem:
        return GuardVerdict(False, problem)
    if find_harmful(text):
        return GuardVerdict(False, f"{field_name} looks like it tries to change the app's "
                                   "instructions. Please rephrase it as normal text.")
    return ALLOWED
