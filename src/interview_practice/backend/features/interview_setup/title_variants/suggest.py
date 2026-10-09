"""Suggest Job Title Variants: common market names that extend the Candidate's own words."""

import re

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

PURPOSE = "title_variants"
MAX_VARIANTS = 5
PROMPTS = PromptFolder.beside(__file__)


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#.]+", text.lower())


def keep_extensions(job_title: str, candidates: list[str]) -> list[str]:
    """Keep only names that contain every word the Candidate typed ("iOS" -> "iOS Engineer").

    This is the `ios*` rule: a variant may add words, never replace the Candidate's.
    """
    required = _words(job_title)
    kept: list[str] = []
    for candidate in candidates:
        name = " ".join(candidate.split())
        words = _words(name)
        if (name and all(w in words for w in required)
                and name.lower() != job_title.strip().lower()
                and name.lower() not in (k.lower() for k in kept)):
            kept.append(name)
    return kept[:MAX_VARIANTS]


def suggest_title_variants(job_title: str, llm: LLMClient, settings: LLMSettings,
                           technique: PromptTechnique = PromptTechnique.ZERO_SHOT
                           ) -> tuple[list[str], LLMResponse | None]:
    if not job_title.strip():
        return [], None
    response = llm.complete(
        [ChatMessage("system", build_system_prompt(PROMPTS, technique)),
         ChatMessage("user", PROMPTS.render("user", job_title=job_title))],
        settings, PURPOSE,
    )
    try:
        raw = parse_json_object(response.text).get("variants", [])
    except JSONOutputError:
        return [], response
    names = [str(v) for v in raw if isinstance(v, str)]
    return keep_extensions(job_title, names), response
