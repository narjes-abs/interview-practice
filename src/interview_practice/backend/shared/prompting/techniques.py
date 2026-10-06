"""Prompt techniques, reusable by every step.

By default a step's system prompt is built the same way everywhere:

    the step's own `prompts/system.md`  (what the step does, the reply format)
  + the technique add-on                (shared: `shared/prompting/prompts/techniques/`)
  + for few-shot, the step's own `prompts/examples.md`, if it has one

A step that needs a different prompt for a technique keeps its own whole prompt in
`prompts/techniques/<technique>.md`, used for that step and technique only. Other steps
keep no copies.
"""

from enum import StrEnum

from interview_practice.backend.shared.prompting.library import PromptFolder

SHARED = PromptFolder.beside(__file__)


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
    def prompt_name(self) -> str:
        return f"techniques/{self.value}"


def has_own_version(step: PromptFolder, technique: PromptTechnique) -> bool:
    return step.exists(technique.prompt_name)


def default_prompt(step: PromptFolder, technique: PromptTechnique) -> str:
    """The prompt built from the step prompt, the shared add-on and the examples."""
    parts = [step.raw("system"), SHARED.raw(technique.prompt_name)]
    if technique is PromptTechnique.FEW_SHOT and step.exists("examples"):
        parts.append(step.raw("examples"))
    return "\n\n".join(part.strip() for part in parts if part.strip())


def build_system_prompt(step: PromptFolder, technique: PromptTechnique) -> str:
    """The system prompt this step sends with this technique, `$placeholders` unfilled."""
    if has_own_version(step, technique):
        return step.raw(technique.prompt_name).strip()
    return default_prompt(step, technique)


def save_own_version(step: PromptFolder, technique: PromptTechnique, text: str) -> None:
    """Save this step's own whole prompt for this technique. It must keep the
    `$placeholders` of the default prompt, because the code fills exactly those."""
    step.save(technique.prompt_name, text, baseline=default_prompt(step, technique))


def reset_to_default(step: PromptFolder, technique: PromptTechnique) -> None:
    """Delete the step's own version; the default built prompt is used again."""
    step.delete(technique.prompt_name)
