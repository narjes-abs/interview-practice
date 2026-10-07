"""Safe guard: finds harmful sentences in the Candidate's own text (free rule checks, then
an optional LLM check). Documents get those sentences cut; an Answer with any is blocked."""

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from interview_practice.backend.features.interview_setup.setup import (
    Document,
    InputLimits,
    InterviewSetup,
    SetupRejected,
)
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

log = logging.getLogger(__name__)

PURPOSE = "safe_guard"
PROMPTS = PromptFolder.beside(__file__)
ANSWER_LABEL = "Your Answer"  # how a message names the Answer
ANSWERS = "Answers"  # what the Interviewer step reads; the name its LLM switch is kept under


class TextTooLong(ValueError):
    """The text is over its limit; the message says which field and limit."""


@dataclass(frozen=True)
class Cleaned:
    text: str
    removed: list[str] = field(default_factory=list)
    response: LLMResponse | None = None


@dataclass(frozen=True)
class SetupCleaning:
    notes: list[str] = field(default_factory=list)  # one per document that lost sentences
    responses: list[LLMResponse] = field(default_factory=list)  # the LLM checks that ran


@dataclass(frozen=True)
class AnswerCheck:
    allowed: bool
    reason: str = ""
    response: LLMResponse | None = None


class SafeGuard:
    def __init__(self, llm: LLMClient, settings: LLMSettings,
                 technique: PromptTechnique = PromptTechnique.ZERO_SHOT,
                 llm_check: Callable[[str], bool] = lambda name: True):
        """`llm_check(name)` says whether the LLM check runs on the input with that name (a
        Document's name, or ANSWERS); the free rule checks always run."""
        self._llm, self._settings, self._technique = llm, settings, technique
        self._llm_check = llm_check

    def clean_setup(self, setup: InterviewSetup, limits: InputLimits) -> SetupCleaning:
        """Cut the harmful sentences from every document of the Setup, in place, checking the
        documents in parallel. Raises SetupRejected for a document that is too long or that
        has nothing left."""
        documents = list(Document)

        def clean(document: Document) -> Cleaned:
            return self.clean(setup.text(document), document.value, limits.chars(document))

        try:
            with ThreadPoolExecutor(max_workers=len(documents)) as pool:
                results = list(pool.map(clean, documents))
        except TextTooLong as error:
            raise SetupRejected([str(error)]) from error
        cleaning = SetupCleaning(responses=[r.response for r in results if r.response])
        emptied = [document for document, result in zip(documents, results)
                   if result.removed and not result.text.strip()]
        if emptied:
            raise SetupRejected([f"Nothing was left in your {document} after Safe guard removed "
                                 "the harmful parts. Please check it." for document in emptied])
        for document, result in zip(documents, results):
            if not result.removed:
                continue
            setup.set_text(document, result.text)
            count = len(result.removed)
            note = (f"Safe guard removed {count} sentence{'' if count == 1 else 's'} "
                    f"from your {document}.")
            log.info(note)
            cleaning.notes.append(note)
        return cleaning

    def clean(self, text: str, field_name: str, max_chars: int) -> Cleaned:
        """The text with its harmful sentences cut. Raises TextTooLong."""
        problem = too_long(text, field_name, max_chars)
        if problem:
            raise TextTooLong(problem)
        harmful, response = self._find(text, field_name, self._llm_check(field_name))
        remaining, removed = cut(text, harmful)
        return Cleaned(remaining, removed, response)

    def check_answer(self, text: str, max_chars: int) -> AnswerCheck:
        problem = too_long(text, ANSWER_LABEL, max_chars)
        if problem:
            return AnswerCheck(False, problem)
        harmful, response = self._find(text, ANSWER_LABEL, self._llm_check(ANSWERS))
        _, found = cut(text, harmful)  # a quote that is not in the Answer does not count
        if found:
            return AnswerCheck(False, f"{ANSWER_LABEL} looks like it tries to change the app's "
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
