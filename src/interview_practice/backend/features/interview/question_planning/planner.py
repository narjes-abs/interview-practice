"""Plan an Interview's Questions (and their Anonymised versions for the Question Bank)."""

from dataclasses import dataclass

from interview_practice.backend.features.interview.model import PlannedQuestion
from interview_practice.backend.features.interview_setup.setup import InterviewSetup
from interview_practice.backend.features.question_bank.store import BankQuestion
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

PURPOSE = "question_planning"
PROMPTS = PromptFolder.beside(__file__)


class QuestionPlanError(RuntimeError):
    """The model's plan can't be used (unreadable, or too few Questions); the Candidate may
    try again. The message says why, in plain words."""


@dataclass(frozen=True)
class QuestionPlan:
    questions: list[PlannedQuestion]
    anonymised: list[BankQuestion]
    response: LLMResponse


def system_prompt(technique: PromptTechnique) -> str:
    return build_system_prompt(PROMPTS, technique)


def _examples_text(examples: list[BankQuestion]) -> str:
    if not examples:
        return "(no examples available)"
    return "\n".join(f"- [{q.kind}] {q.text}" for q in examples)


def plan_questions(setup: InterviewSetup, technique: PromptTechnique,
                   examples: list[BankQuestion], llm: LLMClient,
                   settings: LLMSettings) -> QuestionPlan:
    user = PROMPTS.render(
        "user",
        question_count=setup.question_count,
        job_titles=setup.job_titles_text,
        seniority=setup.seniority,
        difficulty=setup.difficulty,
        role=setup.role,
        examples=(_examples_text(examples) if technique is not PromptTechnique.ZERO_SHOT
                  else "(not used)"),
        job_description=setup.job_description,
        company_introduction=setup.company_introduction or "(not provided)",
        cv=setup.cv,
    )
    response = llm.complete(
        [ChatMessage("system", system_prompt(technique)), ChatMessage("user", user)],
        settings, PURPOSE,
    )
    questions: list[PlannedQuestion] = []
    anonymised: list[BankQuestion] = []
    try:
        planned = parse_json_object(response.text).get("questions", [])
    except JSONOutputError as error:
        raise QuestionPlanError("The model did not return readable Questions.") from error
    for item in planned if isinstance(planned, list) else []:
        if not isinstance(item, dict) or not str(item.get("text", "")).strip():
            continue
        kind = str(item.get("kind") or "general")
        questions.append(PlannedQuestion(text=str(item["text"]).strip(), kind=kind,
                                         topic=str(item.get("topic") or "").strip()))
        generic = str(item.get("anonymised") or "").strip()
        if generic:
            anonymised.append(BankQuestion(
                text=generic, role=setup.role, seniority=setup.seniority,
                difficulty=setup.difficulty, kind=kind,
                job_keywords=[setup.job_title.strip().lower()],
            ))
    if len(questions) < setup.question_count:
        raise QuestionPlanError(
            f"The model returned {len(questions)} Questions; {setup.question_count} were needed."
        )
    return QuestionPlan(questions[: setup.question_count], anonymised, response)
