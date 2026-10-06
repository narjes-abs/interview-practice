"""Saving an edited prompt: the file changes, and placeholders can't be lost."""

import pytest

from interview_practice.backend.shared.prompting.library import PromptError, PromptFolder


@pytest.fixture
def folder(tmp_path):
    prompts = tmp_path / "prompts"
    (prompts / "styles").mkdir(parents=True)
    (prompts / "system.md").write_text("You interview for $role.\n", encoding="utf-8")
    (prompts / "styles" / "rude.md").write_text("Be blunt.\n", encoding="utf-8")
    return PromptFolder(prompts)


def test_saved_text_is_used_by_the_next_request(folder):
    assert folder.render("system", role="iOS") == "You interview for iOS.\n"
    folder.save("system", "Interview the candidate for $role, kindly.")
    assert folder.render("system", role="iOS") == "Interview the candidate for iOS, kindly."
    assert folder.path("system").read_text(encoding="utf-8") == (
        "Interview the candidate for $role, kindly.")


def test_removing_a_placeholder_is_refused(folder):
    with pytest.raises(PromptError, match=r"\$role"):
        folder.save("system", "You interview for some job.")
    assert folder.raw("system") == "You interview for $role.\n"


def test_adding_an_unknown_placeholder_is_refused(folder):
    with pytest.raises(PromptError, match=r"\$salary"):
        folder.save("system", "You interview for $role at $salary.")


def test_saving_one_prompt_leaves_the_others_alone(folder):
    folder.save("styles/rude", "Be very blunt.")
    assert folder.raw("styles/rude") == "Be very blunt."
    assert folder.raw("system") == "You interview for $role.\n"


def test_a_prompt_without_placeholders_may_contain_dollar_signs(folder):
    folder.save("styles/rude", "Salaries start at $5k; be blunt.")
    assert folder.raw("styles/rude") == "Salaries start at $5k; be blunt."
