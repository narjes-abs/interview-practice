"""Developer Settings: which model runs each step, its LLM settings, and the prompt technique."""

from dataclasses import dataclass, field

from interview_practice.backend.features.developer_settings.steps import (
    JEV_ROUTER,
    STEPS,
    Step,
)
from interview_practice.backend.shared.llm.client import LLMSettings
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

__all__ = ["GUARDED_INPUTS", "JEV_ROUTER", "DeveloperSettings", "Step", "StepConfig"]

# The Candidate's own text each step reads first; that step's switch decides whether the
# Safe guard's LLM check runs on it. The free rule checks always run.
GUARDED_INPUTS: dict[Step, tuple[str, ...]] = {
    step: definition.guarded_inputs for step, definition in STEPS.items()
    if definition.guarded_inputs}


@dataclass(frozen=True)
class StepConfig:
    """Everything the Developer Settings decide for one step."""

    llm: LLMSettings
    technique: PromptTechnique


@dataclass
class DeveloperSettings:
    steps: dict[Step, LLMSettings] = field(
        default_factory=lambda: {step: d.llm for step, d in STEPS.items()})
    techniques: dict[Step, PromptTechnique] = field(
        default_factory=lambda: {step: d.technique for step, d in STEPS.items()})
    llm_safe_guard: dict[Step, bool] = field(
        default_factory=lambda: dict.fromkeys(GUARDED_INPUTS, True))

    def config(self, step: Step) -> StepConfig:
        return StepConfig(self.steps[step], self.techniques[step])

    def for_step(self, step: Step) -> LLMSettings:
        return self.steps[step]

    def technique_for(self, step: Step) -> PromptTechnique:
        return self.techniques[step]

    def guards_with_llm(self, step: Step) -> bool:
        return self.llm_safe_guard.get(step, False)

    def guards_input_with_llm(self, name: str) -> bool:
        """Whether the Safe guard's LLM check runs on the Candidate's text with this name (a
        Document's name, or "Answers"), which the first step to read it decides."""
        step = next((step for step, names in GUARDED_INPUTS.items() if name in names), None)
        return step is not None and self.guards_with_llm(step)
