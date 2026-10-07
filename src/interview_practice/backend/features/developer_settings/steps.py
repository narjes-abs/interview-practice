"""The steps that call a model, each defined once.

A step's definition holds everything the rest of the app needs to know about it: the name
the Candidate and the developer see, its prompts, the scripted demo reply, the label its
calls carry in the usage ledger, its default model settings and prompt technique, and which
of the Candidate's own texts it reads first. The Safe guard switches, Developer Settings,
the demo and the ledger all read this table; none keeps a list of steps of its own.
"""

from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

from interview_practice.backend.features.interview.interviewer import demo as interviewer_demo
from interview_practice.backend.features.interview.interviewer import turn as interviewer
from interview_practice.backend.features.interview.question_planning import (
    demo as planning_demo,
)
from interview_practice.backend.features.interview.question_planning import planner
from interview_practice.backend.features.interview_report import demo as report_demo
from interview_practice.backend.features.interview_report import generator as report
from interview_practice.backend.features.interview_setup.setup import Document
from interview_practice.backend.features.interview_setup.title_variants import (
    demo as title_variants_demo,
)
from interview_practice.backend.features.interview_setup.title_variants import (
    suggest as title_variants,
)
from interview_practice.backend.features.safe_guard import demo as safe_guard_demo
from interview_practice.backend.features.safe_guard import guard as safe_guard
from interview_practice.backend.features.safe_guard.guard import ANSWERS
from interview_practice.backend.shared.llm.client import ChatMessage, LLMSettings
from interview_practice.backend.shared.prompting.library import PromptFolder
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

JEV_ROUTER = "typesafe/jev-router"


class Step(StrEnum):
    INTERVIEWER = "Interviewer"
    REPORT = "Report"
    QUESTIONS = "Question planning"
    TITLE_VARIANTS = "Title Variants"
    SAFE_GUARD = "Safe guard"

    @property
    def help(self) -> str:
        return definition(self).help


@dataclass(frozen=True)
class StepDefinition:
    step: Step
    help: str
    purpose: str  # the label of the step's calls: sent to the LLM client, kept in the ledger
    prompts: PromptFolder
    demo_reply: Callable[[list[ChatMessage]], str]
    llm: LLMSettings  # the default model settings
    technique: PromptTechnique = PromptTechnique.ZERO_SHOT  # the default prompt technique
    documents: tuple[Document, ...] = ()  # the Candidate's texts it reads first
    reads_answers: bool = False

    @property
    def guarded_inputs(self) -> tuple[str, ...]:
        """The names of the Candidate's texts this step reads first; its LLM safe guard
        switch decides whether the Safe guard's LLM check runs on them."""
        return (*(document.value for document in self.documents),
                *((ANSWERS,) if self.reads_answers else ()))


_HELPER = LLMSettings(JEV_ROUTER, temperature=0.4, max_tokens=4000, reasoning_effort="low")

_DEFINITIONS = (
    StepDefinition(
        Step.INTERVIEWER, "Plays the Interviewer for every turn (the Interviewer Model).",
        interviewer.PURPOSE, interviewer.PROMPTS, interviewer_demo.reply,
        LLMSettings(JEV_ROUTER, temperature=0.7, max_tokens=1500), reads_answers=True),
    StepDefinition(
        Step.REPORT, "Writes the full Interview Report (the Report Model).",
        report.PURPOSE, report.PROMPTS, report_demo.reply,
        LLMSettings(JEV_ROUTER, temperature=0.2, max_tokens=3000)),
    StepDefinition(
        Step.QUESTIONS, "Plans the Questions and their Anonymised versions for the bank.",
        planner.PURPOSE, planner.PROMPTS, planning_demo.reply,
        LLMSettings(JEV_ROUTER, temperature=0.8, max_tokens=6000, reasoning_effort="low"),
        technique=PromptTechnique.FEW_SHOT,  # examples come from the Question Bank
        documents=(Document.JOB_DESCRIPTION, Document.COMPANY_INTRODUCTION, Document.CV)),
    StepDefinition(
        Step.TITLE_VARIANTS, "Suggests common names for the Job Title.",
        title_variants.PURPOSE, title_variants.PROMPTS, title_variants_demo.reply,
        _HELPER, documents=(Document.JOB_TITLE,)),
    StepDefinition(
        Step.SAFE_GUARD,
        "Checks only the Candidate's own text (documents and Answers) and removes harmful "
        "sentences. Its model runs for every step whose LLM safe guard is on.",
        safe_guard.PURPOSE, safe_guard.PROMPTS, safe_guard_demo.reply,
        LLMSettings(JEV_ROUTER, temperature=0.0, max_tokens=1500, reasoning_effort="low")),
)

STEPS: dict[Step, StepDefinition] = {d.step: d for d in _DEFINITIONS}


def definition(step: Step) -> StepDefinition:
    return STEPS[step]

