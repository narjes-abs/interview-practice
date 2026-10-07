"""Developer Settings: which model runs each step, its LLM settings, and the prompt technique."""

from dataclasses import dataclass, field, replace
from enum import StrEnum

from interview_practice.backend.shared.llm.client import LLMSettings
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

JEV_ROUTER = "typesafe/jev-router"
GPT_5_NANO = "openai/gpt-5-nano"


class Step(StrEnum):
    INTERVIEWER = "Interviewer"
    REPORT = "Report"
    QUESTIONS = "Question planning"
    TITLE_VARIANTS = "Title Variants"
    SAFE_GUARD = "Safe guard"

    @property
    def help(self) -> str:
        return {
            Step.INTERVIEWER: "Plays the Interviewer for every turn (the Interviewer Model).",
            Step.REPORT: "Writes the full Interview Report (the Report Model).",
            Step.QUESTIONS: "Plans the Questions and their Anonymised versions for the bank.",
            Step.TITLE_VARIANTS: "Suggests common names for the Job Title.",
            Step.SAFE_GUARD: "Checks only the Candidate's own text (documents and Answers) and "
                             "removes harmful sentences. Its model runs for every step whose "
                             "LLM safe guard is on.",
        }[self]



# The Candidate's own text each step reads first; that step's switch decides whether the
# Safe guard's LLM check runs on it. The free rule checks always run.
GUARDED_INPUTS: dict[Step, tuple[str, ...]] = {
    Step.TITLE_VARIANTS: ("Job Title",),
    Step.QUESTIONS: ("Job Description", "Company Introduction", "CV"),
    Step.INTERVIEWER: ("Answers",),
}


def step_reading(field_name: str) -> Step:
    """The step that reads this field of the Candidate's text first."""
    return next(step for step, fields in GUARDED_INPUTS.items() if field_name in fields)

def _defaults() -> dict[Step, LLMSettings]:
    helper = LLMSettings(GPT_5_NANO, temperature=0.4, max_tokens=4000, reasoning_effort="low")
    return {
        Step.INTERVIEWER: LLMSettings(JEV_ROUTER, temperature=0.7, max_tokens=1500),
        Step.REPORT: LLMSettings(JEV_ROUTER, temperature=0.2, max_tokens=3000),
        Step.QUESTIONS: replace(helper, max_tokens=6000, temperature=0.8),
        Step.TITLE_VARIANTS: helper,
        Step.SAFE_GUARD: replace(helper, temperature=0.0, max_tokens=1500),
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
    llm_safe_guard: dict[Step, bool] = field(
        default_factory=lambda: dict.fromkeys(GUARDED_INPUTS, True))

    def for_step(self, step: Step) -> LLMSettings:
        return self.steps[step]

    def technique_for(self, step: Step) -> PromptTechnique:
        return self.techniques[step]

    def guards_with_llm(self, step: Step) -> bool:
        return self.llm_safe_guard.get(step, False)
