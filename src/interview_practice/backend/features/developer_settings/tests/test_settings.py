from interview_practice.backend.features.developer_settings.settings import (
    GUARDED_INPUTS,
    JEV_ROUTER,
    DeveloperSettings,
    Step,
)


def test_every_step_has_settings_and_interviewer_defaults_to_jev():
    settings = DeveloperSettings()
    assert set(settings.steps) == set(Step)
    assert settings.for_step(Step.INTERVIEWER).model == JEV_ROUTER


def test_only_steps_that_read_candidate_text_have_an_llm_safe_guard_switch():
    settings = DeveloperSettings()
    assert set(settings.llm_safe_guard) == set(GUARDED_INPUTS) == {
        Step.TITLE_VARIANTS, Step.QUESTIONS, Step.INTERVIEWER}
    assert all(settings.llm_safe_guard.values())
    assert not settings.guards_with_llm(Step.REPORT)


def test_every_step_defaults_to_jev_router():
    settings = DeveloperSettings()
    assert {step: settings.for_step(step).model for step in Step} == dict.fromkeys(Step, JEV_ROUTER)
