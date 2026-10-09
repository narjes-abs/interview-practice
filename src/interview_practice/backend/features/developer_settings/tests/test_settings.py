from dataclasses import replace

from interview_practice.backend.features.developer_settings.settings import (
    GUARDED_INPUTS,
    JEV_ROUTER,
    DeveloperSettings,
    SettingsFile,
    Step,
)
from interview_practice.backend.shared.prompting.techniques import PromptTechnique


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


def test_no_file_gives_the_defaults(tmp_path):
    assert SettingsFile(tmp_path).load() == DeveloperSettings()


def test_saved_model_technique_and_switch_come_back(tmp_path):
    settings = DeveloperSettings()
    settings.steps[Step.QUESTIONS] = replace(settings.steps[Step.QUESTIONS],
                                             model="openai/gpt-5-nano", temperature=0.3,
                                             max_tokens=900, reasoning_effort="low")
    settings.techniques[Step.QUESTIONS] = PromptTechnique.FEW_SHOT
    settings.llm_safe_guard[Step.INTERVIEWER] = False
    SettingsFile(tmp_path).save(settings)
    assert SettingsFile(tmp_path).load() == settings


def test_unknown_or_broken_entries_keep_the_defaults(tmp_path):
    file = tmp_path / "cache" / "settings.json"
    file.parent.mkdir()
    file.write_text('{"steps": {"Old step": {}, "Report": {"model": "x"}, '
                    '"Interviewer": {"model": "m", "temperature": 1, "max_tokens": 500, '
                    '"technique": "gone"}}}', encoding="utf-8")
    assert SettingsFile(tmp_path).load() == DeveloperSettings()
    file.write_text("not json", encoding="utf-8")
    assert SettingsFile(tmp_path).load() == DeveloperSettings()
