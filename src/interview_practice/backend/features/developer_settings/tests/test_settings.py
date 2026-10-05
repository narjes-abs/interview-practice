from interview_practice.backend.features.developer_settings.settings import (
    JEV_ROUTER,
    DeveloperSettings,
    Step,
)


def test_every_step_has_settings_and_interviewer_defaults_to_jev():
    settings = DeveloperSettings()
    assert set(settings.steps) == set(Step)
    assert settings.for_step(Step.INTERVIEWER).model == JEV_ROUTER
