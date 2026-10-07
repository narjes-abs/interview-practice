"""Developer Tools: the prompts as sent, saving and resetting them, and the evaluations'
rules, all in demo mode (no model is called)."""

from string import Template

import pytest

from interview_practice.backend.api import (
    DEFAULT_JUDGE,
    EVALUATED_STEPS,
    EvaluationUnavailable,
    Friendliness,
    PromptError,
    PromptTechnique,
    Step,
    build_developer_tools,
)
from interview_practice.backend.bootstrap import DEMO_REPLIES
from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.features.developer_settings.steps import STEPS
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.shared.prompting.techniques import build_system_prompt


@pytest.fixture
def tools():
    return build_developer_tools(None, DeveloperSettings())


def test_the_prompt_shown_is_the_prompt_the_step_sends(tools):
    for step in Step:
        for technique in PromptTechnique:
            shown = tools.step_prompt(step, technique)
            assert shown.text == build_system_prompt(STEPS[step].prompts, technique)
            assert all(path.startswith("backend/") for path in shown.sources)

def test_the_default_prompt_names_the_files_it_is_built_from(tools):
    shown = tools.step_prompt(Step.SAFE_GUARD, PromptTechnique.FEW_SHOT)
    assert not shown.own
    assert shown.sources == ("backend/features/safe_guard/prompts/system.md",
                             "backend/shared/prompting/prompts/techniques/few_shot.md",
                             "backend/features/safe_guard/prompts/examples.md")
    own = tools.step_prompt(Step.QUESTIONS, PromptTechnique.SELF_CRITIQUE)
    assert own.own and own.sources[0].endswith("question_planning/prompts/techniques/"
                                               "self_critique.md")

def test_zero_shot_names_only_the_step_prompt(tools):
    shown = tools.step_prompt(Step.REPORT, PromptTechnique.ZERO_SHOT)
    assert shown.sources == ("backend/features/interview_report/prompts/system.md",)

def test_friendliness_prompts_are_listed_separately(tools):
    assert list(tools.friendliness_prompts()) == list(Friendliness)

@pytest.mark.parametrize("step", list(Step))
@pytest.mark.parametrize("technique", list(PromptTechnique))
def test_every_step_and_technique_builds_with_its_placeholders(step, technique):
    folder = STEPS[step].prompts
    prompt = build_system_prompt(folder, technique)
    assert prompt.startswith(folder.raw("system").strip()[:40])
    placeholders = set(Template(folder.raw("system")).get_identifiers())
    assert set(Template(prompt).get_identifiers()) == placeholders

def test_saving_keeps_the_placeholders_the_code_fills(tools):
    with pytest.raises(PromptError, match=r"\$friendliness_rules"):
        tools.save_prompt(Step.INTERVIEWER, PromptTechnique.ZERO_SHOT, "Be an interviewer.")

def test_only_question_planning_has_an_evaluation(tools):
    assert EVALUATED_STEPS == (Step.QUESTIONS,)
    with pytest.raises(EvaluationUnavailable, match="no DeepEval evaluation"):
        tools.evaluate(Step.REPORT, DEFAULT_JUDGE, list(PromptTechnique))

def test_demo_mode_cannot_evaluate(tools):
    with pytest.raises(EvaluationUnavailable, match="real models"):
        tools.evaluate(Step.QUESTIONS, DEFAULT_JUDGE, list(PromptTechnique))
    assert tools.evaluation_runs(Step.REPORT) == []

@pytest.mark.parametrize("step", [Step.QUESTIONS, Step.INTERVIEWER])
def test_the_prompt_shows_what_the_technique_adds(tools, step):
    zero = tools.step_prompt(step, PromptTechnique.ZERO_SHOT)
    chain = tools.step_prompt(step, PromptTechnique.CHAIN_OF_THOUGHT)
    assert zero.added == ""
    assert chain.added and chain.text.endswith(chain.added)
    assert not zero.text.endswith(chain.added)

def test_the_test_setups_can_be_listed_and_chosen_for_the_estimate(tools):
    names = tools.evaluation_setup_names()
    assert len(names) == 4 and len(set(names)) == 4
    cases, _ = tools.evaluation_estimate(Step.QUESTIONS, DEFAULT_JUDGE, techniques=3, setups=2)
    assert cases == 6

def test_an_evaluation_needs_at_least_one_test_setup():
    # an injected model is "real": the check comes before any model is called
    tools = build_developer_tools(None, DeveloperSettings(), llm=DemoLLMClient(DEMO_REPLIES))
    with pytest.raises(EvaluationUnavailable, match="at least 1"):
        tools.evaluate(Step.QUESTIONS, DEFAULT_JUDGE, [PromptTechnique.ZERO_SHOT], setups=[])
