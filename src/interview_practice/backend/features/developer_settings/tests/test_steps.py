"""Every step is defined once; these tests walk the whole table so a new step can't be
half-wired."""

import json

import pytest

from interview_practice.backend.bootstrap import DEMO_REPLIES, build_service
from interview_practice.backend.features.developer_settings.settings import (
    GUARDED_INPUTS,
    DeveloperSettings,
)
from interview_practice.backend.features.developer_settings.steps import (
    ANSWERS,
    STEPS,
    Step,
)
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_setup.setup import (
    Document,
    InputLimits,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.tests.support import GOOD, make_setup


def test_every_step_is_defined_once_with_its_own_purpose():
    assert set(STEPS) == set(Step)
    purposes = [definition.purpose for definition in STEPS.values()]
    assert len(set(purposes)) == len(purposes)
    assert all(definition.help for definition in STEPS.values())


def test_the_demo_has_one_scripted_reply_per_step():
    assert set(DEMO_REPLIES) == {definition.purpose for definition in STEPS.values()}


@pytest.mark.parametrize("step", list(Step))
def test_a_steps_defaults_come_from_its_definition(step):
    settings = DeveloperSettings()
    config = settings.config(step)
    assert config.llm == STEPS[step].llm == settings.for_step(step)
    assert config.technique == STEPS[step].technique == settings.technique_for(step)
    assert settings.guards_with_llm(step) == (step in GUARDED_INPUTS)


@pytest.mark.parametrize("document", list(Document))
def test_every_document_has_a_field_a_limit_and_exactly_one_step_that_guards_it(document):
    readers = [step for step, names in GUARDED_INPUTS.items() if document.value in names]
    assert len(readers) == 1
    assert DeveloperSettings().guards_input_with_llm(document.value)
    assert InputLimits().chars(document) > 0
    setup = make_setup()
    setup.set_text(document, "changed")
    assert setup.text(document) == "changed"


def test_an_input_nobody_reads_is_never_checked_by_the_llm():
    assert not DeveloperSettings().guards_input_with_llm("Something else")


def test_the_guarded_inputs_are_the_documents_and_the_answers():
    named = {name for names in GUARDED_INPUTS.values() for name in names}
    assert named == {document.value for document in Document} | {ANSWERS}
    assert GUARDED_INPUTS[Step.INTERVIEWER] == (ANSWERS,)


def test_every_call_in_the_ledger_is_labelled_by_a_steps_purpose(tmp_path):
    service = build_service(None, DeveloperSettings(), llm=DemoLLMClient(DEMO_REPLIES),
                            bank=QuestionBank(tmp_path), history=InterviewHistory(tmp_path))
    interview = service.start_interview(make_setup(question_count=3))
    for _ in range(3):
        service.answer(interview, GOOD)
    labels = {step for step, _ in interview.usage.calls}
    assert labels == {definition.purpose for definition in STEPS.values()}


def test_an_older_saved_interview_with_the_old_planning_label_still_loads(tmp_path):
    history = InterviewHistory(tmp_path)
    service = build_service(None, DeveloperSettings(), llm=DemoLLMClient(DEMO_REPLIES),
                            bank=QuestionBank(tmp_path), history=history)
    interview = service.start_interview(make_setup(question_count=3))
    service.abandon(interview)
    path = tmp_path / "cache" / "history.json"
    saved = json.loads(path.read_text())
    for call in saved["interviews"][0]["usage"]:
        call["step"] = "questions" if call["step"] == "question_planning" else call["step"]
    path.write_text(json.dumps(saved))
    labels = {step for step, _ in history.all()[0].usage.calls}
    assert "question_planning" in labels and "questions" not in labels
