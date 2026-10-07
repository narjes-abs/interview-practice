import json

import pytest

from interview_practice.backend.features.developer_settings.settings import Step
from interview_practice.backend.features.interview.question_planning.planner import (
    PROMPTS,
    plan_questions,
)
from interview_practice.backend.shared.llm.client import LLMResponse, LLMSettings
from interview_practice.backend.shared.prompting.techniques import (
    PromptTechnique,
    build_system_prompt,
    has_own_version,
)
from interview_practice.backend.tests.support import demo_service, make_setup


@pytest.mark.parametrize("technique", list(PromptTechnique))
def test_every_technique_plans_the_requested_number(technique, tmp_path):
    service = demo_service(tmp_path)
    plan = plan_questions(make_setup(question_count=4), technique, [], service._llm,
                          service.settings.for_step(Step.QUESTIONS))
    assert len(plan.questions) == 4


def test_zero_shot_is_the_plain_planning_prompt():
    assert build_system_prompt(PROMPTS, PromptTechnique.ZERO_SHOT) == PROMPTS.raw("system").strip()


def test_planning_keeps_its_own_version_of_every_other_technique():
    """The assignment compares five different system prompts for planning Questions."""
    others = [t for t in PromptTechnique if t is not PromptTechnique.ZERO_SHOT]
    assert all(has_own_version(PROMPTS, t) for t in others)
    assert len({build_system_prompt(PROMPTS, t) for t in PromptTechnique}) == 5


class _Reply:
    """An LLM that always answers with the same text."""

    def __init__(self, text: str):
        self.text = text

    def complete(self, messages, settings, purpose):
        return LLMResponse(self.text, "fake/model")


def _plan(*items: dict):
    return plan_questions(make_setup(question_count=len(items)), PromptTechnique.ZERO_SHOT, [],
                          _Reply(json.dumps({"questions": list(items)})), LLMSettings("m"))


def test_each_planned_question_keeps_the_topic_the_model_named():
    plan = _plan({"topic": " dependency injection ", "text": "How do you inject a service?",
                  "kind": "technical", "anonymised": ""})
    assert plan.questions[0].topic == "dependency injection"


def test_a_reply_without_a_topic_still_plans_the_question():
    plan = _plan({"text": "How do you inject a service?", "kind": "technical"})
    assert plan.questions[0].topic == ""


def test_the_demo_plan_names_a_topic_for_every_question(tmp_path):
    service = demo_service(tmp_path)
    plan = plan_questions(make_setup(question_count=5), PromptTechnique.ZERO_SHOT, [],
                          service._llm, service.settings.for_step(Step.QUESTIONS))
    assert all(q.topic for q in plan.questions)
    assert len({q.topic for q in plan.questions}) == 5
