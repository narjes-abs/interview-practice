"""Developer Settings: which model runs each step, its LLM settings, and the prompt technique."""

from dataclasses import dataclass, field, replace
from enum import StrEnum

from interview_practice.backend.shared.llm.client import LLMSettings
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

JEV_ROUTER = "typesafe/jev-router"
GPT_5_NANO = "openai/gpt-5-nano"
GPT_5_MINI = "openai/gpt-5-mini"
GEMMA_4_31B = "google/gemma-4-31b-it"  # open source

# Shown first in every model picker; the rest of the available models follow.
SUGGESTED_MODELS = [JEV_ROUTER, GPT_5_NANO, GPT_5_MINI, GEMMA_4_31B]


class Step(StrEnum):
    INTERVIEWER = "Interviewer"
    REPORT = "Report"
    QUESTIONS = "Question planning"
    TITLE_VARIANTS = "Title Variants"
    GUARD = "Security guard"

    @property
    def help(self) -> str:
        return {
            Step.INTERVIEWER: "Plays the Interviewer for every turn (the Interviewer Model).",
            Step.REPORT: "Writes the full Interview Report (the Report Model).",
            Step.QUESTIONS: "Plans the Questions and their Anonymised versions for the bank.",
            Step.TITLE_VARIANTS: "Suggests common names for the Job Title.",
            Step.GUARD: "Checks Candidate text for prompt injection or abuse.",
        }[self]


def _defaults() -> dict[Step, LLMSettings]:
    helper = LLMSettings(GPT_5_NANO, temperature=0.4, max_tokens=4000, reasoning_effort="low")
    return {
        Step.INTERVIEWER: LLMSettings(JEV_ROUTER, temperature=0.7, max_tokens=1500),
        Step.REPORT: LLMSettings(JEV_ROUTER, temperature=0.2, max_tokens=3000),
        Step.QUESTIONS: replace(helper, max_tokens=6000, temperature=0.8),
        Step.TITLE_VARIANTS: helper,
        Step.GUARD: replace(helper, temperature=0.0, max_tokens=1500),
    }


def _default_techniques() -> dict[Step, PromptTechnique]:
    """Question planning uses few-shot (examples from the Question Bank); the other steps
    use their plain prompt."""
    return {step: PromptTechnique.FEW_SHOT if step is Step.QUESTIONS else PromptTechnique.ZERO_SHOT
            for step in Step}


@dataclass
class DeveloperSettings:
    steps: dict[Step, LLMSettings] = field(default_factory=_defaults)
    techniques: dict[Step, PromptTechnique] = field(default_factory=_default_techniques)
    use_llm_guard: bool = True

    def for_step(self, step: Step) -> LLMSettings:
        return self.steps[step]

    def technique_for(self, step: Step) -> PromptTechnique:
        return self.techniques[step]
