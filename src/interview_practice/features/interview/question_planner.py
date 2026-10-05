"""Plan an Interview's Questions with a selectable prompt technique.

The five techniques are the assignment's prompt-engineering comparison; each one is
a separate system prompt file in `prompts/question_generation/`.
"""

from dataclasses import dataclass
from enum import StrEnum

from interview_practice.core.json_output import parse_json_object
from interview_practice.core.llm import ChatMessage, LLMClient, LLMResponse, LLMSettings
from interview_practice.core.prompts import PromptLibrary
from interview_practice.features.interview.model import PlannedQuestion
from interview_practice.features.interview_setup.model import InterviewSetup
from interview_practice.features.question_bank.store import BankQuestion, QuestionBank


class PromptTechnique(StrEnum):
    ZERO_SHOT = "zero_shot"
    FEW_SHOT = "few_shot"
    CHAIN_OF_THOUGHT = "chain_of_thought"
    ROLE_PROMPTING = "role_prompting"
    SELF_CRITIQUE = "self_critique"

    @property
    def label(self) -> str:
        return self.value.replace("_", " ").capitalize()

    @property
    def uses_examples(self) -> bool:
        return self is not PromptTechnique.ZERO_SHOT


class QuestionPlanError(RuntimeError):
    pass


@dataclass(frozen=True)
class QuestionPlan:
    questions: list[PlannedQuestion]
    anonymised: list[BankQuestion]
    response: LLMResponse


def _examples_text(examples: list[BankQuestion]) -> str:
    if not examples:
        return "(no examples available)"
    return "\n".join(f"- [{q.kind}] {q.text}" for q in examples)


def plan_questions(setup: InterviewSetup, technique: PromptTechnique, bank: QuestionBank,
                   llm: LLMClient, settings: LLMSettings, prompts: PromptLibrary) -> QuestionPlan:
    examples = bank.find(setup.role, setup.seniority, setup.difficulty, setup.job_titles_text)
    user = prompts.render(
        "question_generation", "user",
        question_count=setup.question_count,
        job_titles=setup.job_titles_text,
        seniority=setup.seniority,
        difficulty=setup.difficulty,
        role=setup.role,
        examples=_examples_text(examples) if technique.uses_examples else "(not used)",
        job_description=setup.job_description,
        company_introduction=setup.company_introduction or "(not provided)",
        cv=setup.cv,
    )
    response = llm.complete(
        [ChatMessage("system", prompts.raw("question_generation", technique.value)),
         ChatMessage("user", user)],
        settings,
    )
    items = parse_json_object(response.text).get("questions", [])
    questions: list[PlannedQuestion] = []
    anonymised: list[BankQuestion] = []
    for item in items:
        if not isinstance(item, dict) or not str(item.get("text", "")).strip():
            continue
        kind = str(item.get("kind") or "general")
        questions.append(PlannedQuestion(text=str(item["text"]).strip(), kind=kind))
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
