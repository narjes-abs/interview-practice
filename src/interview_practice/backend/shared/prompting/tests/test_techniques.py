"""One reusable way to build any step's system prompt: step prompt + technique add-on."""

import pytest

from interview_practice.backend.shared.prompting.library import PromptError, PromptFolder
from interview_practice.backend.shared.prompting.techniques import (
    SHARED,
    PromptTechnique,
    build_system_prompt,
    has_own_version,
    reset_to_default,
    save_own_version,
)


@pytest.fixture
def step(tmp_path):
    prompts = tmp_path / "prompts"
    prompts.mkdir()
    (prompts / "system.md").write_text("Do the step for $role.\n", encoding="utf-8")
    (prompts / "examples.md").write_text("Example: in -> out\n", encoding="utf-8")
    return PromptFolder(prompts)


def test_zero_shot_is_the_step_prompt_alone(step):
    assert build_system_prompt(step, PromptTechnique.ZERO_SHOT) == "Do the step for $role."


@pytest.mark.parametrize("technique", [t for t in PromptTechnique if t is not PromptTechnique.ZERO_SHOT])
def test_other_techniques_add_the_shared_add_on(step, technique):
    prompt = build_system_prompt(step, technique)
    assert prompt.startswith("Do the step for $role.")
    assert SHARED.raw(technique.prompt_name).strip() in prompt


def test_few_shot_adds_the_steps_own_examples(step):
    assert "Example: in -> out" in build_system_prompt(step, PromptTechnique.FEW_SHOT)
    assert "Example: in -> out" not in build_system_prompt(step, PromptTechnique.CHAIN_OF_THOUGHT)


def test_a_steps_own_version_is_the_whole_prompt_for_that_step_only(step, tmp_path):
    other = PromptFolder(tmp_path / "other")
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "system.md").write_text("Other step.", encoding="utf-8")

    save_own_version(step, PromptTechnique.SELF_CRITIQUE, "Do it for $role, then check twice.")

    assert has_own_version(step, PromptTechnique.SELF_CRITIQUE)
    assert build_system_prompt(step, PromptTechnique.SELF_CRITIQUE) == (
        "Do it for $role, then check twice.")
    assert build_system_prompt(step, PromptTechnique.ZERO_SHOT) == "Do the step for $role."
    shared = SHARED.raw(PromptTechnique.SELF_CRITIQUE.prompt_name).strip()
    assert shared in build_system_prompt(other, PromptTechnique.SELF_CRITIQUE)


def test_an_own_version_must_keep_the_placeholders(step):
    with pytest.raises(PromptError, match=r"\$role"):
        save_own_version(step, PromptTechnique.FEW_SHOT, "Do the step.")


def test_reset_to_default_goes_back_to_the_built_prompt(step):
    built = build_system_prompt(step, PromptTechnique.ROLE_PROMPTING)
    save_own_version(step, PromptTechnique.ROLE_PROMPTING, "Mine for $role.")
    reset_to_default(step, PromptTechnique.ROLE_PROMPTING)
    assert not has_own_version(step, PromptTechnique.ROLE_PROMPTING)
    assert not step.path("system").with_name("techniques").exists()  # no empty folder left
    assert build_system_prompt(step, PromptTechnique.ROLE_PROMPTING) == built


def test_every_technique_has_a_shared_add_on():
    assert {t.prompt_name for t in PromptTechnique} <= set(SHARED.names())
