import pytest

from interview_practice.backend.features.developer_settings.settings import Step
from interview_practice.backend.features.interview.question_planning.planner import (
    PROMPTS,
    plan_questions,
)
from interview_practice.backend.features.interview.question_planning.techniques import (
    PromptTechnique,
)
from interview_practice.backend.tests.support import demo_service, make_setup


@pytest.mark.parametrize("technique", list(PromptTechnique))
def test_every_technique_plans_the_requested_number(technique, tmp_path):
    service = demo_service(tmp_path)
    plan = plan_questions(make_setup(question_count=4), technique, [], service._llm,
                          service.settings.for_step(Step.QUESTIONS))
    assert len(plan.questions) == 4


def test_there_is_one_prompt_file_per_technique():
    assert {f"techniques/{t.value}" for t in PromptTechnique} <= set(PROMPTS.names())
