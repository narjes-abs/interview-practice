"""The five prompt techniques compared for planning Questions (one system prompt file each)."""

from enum import StrEnum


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

    @property
    def prompt_name(self) -> str:
        return f"techniques/{self.value}"
