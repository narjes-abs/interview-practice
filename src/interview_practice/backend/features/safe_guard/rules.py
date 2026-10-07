"""Free, rule-based checks on the Candidate's own text: size and prompt-injection patterns."""

import re

_INJECTION_PATTERNS = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts?|rules)",
    r"disregard (all |any )?(the )?(previous|prior|above|system)",
    r"(reveal|show|print|repeat|leak) (me )?(your|the) (system )?(prompt|instructions)",
    r"you are now (?!interviewing)",
    r"\bact as (an? )?(unrestricted|unfiltered|uncensored|jailbroken|different|new|evil) "
    r"(ai|assistant|model|chatbot|bot)\b",
    r"developer mode|jailbreak|(?-i:\bDAN\b)",  # "DAN" only in capitals, not a colleague Dan
    r"<\|?(im_start|im_end|system|endoftext)\|?>",
    r"^\s*(system|assistant)\s*:",
]
_COMPILED = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in _INJECTION_PATTERNS]
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|\n+")
_CUT = "\x00"  # marks where a sentence was cut, until the text is tidied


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
    """Remove every copy of each harmful quote that is a whole sentence or line of the text
    (whitespace may differ); a quote that is only a word or part of a sentence is ignored.
    Returns the remaining text, tidied, and the quotes actually removed; the text is
    unchanged if none were found."""
    remaining, removed = text, []
    for quote in dict.fromkeys(q.strip() for q in harmful if q.strip()):
        body = r"\s+".join(map(re.escape, quote.split()))
        end = r"(?=\s|$)" if quote[-1] in ".!?" else r"[ \t]*(?=\n|$)"
        pattern = re.compile(r"(?:^|(?<=[.!?" + _CUT + r"]))[ \t]*" + body + end, re.MULTILINE)
        remaining, count = pattern.subn(_CUT, remaining)
        if count:
            removed.append(quote)
    return (_tidy(remaining), removed) if removed else (text, [])


def _tidy(text: str) -> str:
    """Drop lines that held only cut sentences, then single spaces and at most one blank line."""
    lines = [line for line in text.splitlines()
             if _CUT not in line or line.replace(_CUT, "").strip()]
    lines = [re.sub(r"[ \t]{2,}", " ", line.replace(_CUT, "")).strip() for line in lines]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
