"""The pages run without an exception, in demo mode (no API key), and the main flow works
through the real pages: sample data, Start, one Answer, End, then the report."""

import time
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from interview_practice.backend.api import (
    DeveloperSettings,
    DeveloperTools,
    PromptTechnique,
    Step,
)
from interview_practice.backend.bootstrap import SharedResources
from interview_practice.backend.features.developer_settings.settings import SettingsFile
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.writing.writer import (
    InlineRunner,
    ReportWriter,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state

APP = Path(__file__).resolve().parents[1] / "app.py"
TIMEOUT = 30


@pytest.fixture(autouse=True)
def demo_app(monkeypatch, tmp_path):
    """Demo mode whatever keys exist on this machine (env var or secrets file), with the
    Interview History, Question Bank and Developer Settings in a temporary folder and reports
    written inline."""
    monkeypatch.setattr(state, "_api_key", lambda: None)
    shared = SharedResources(ReportWriter(InlineRunner()), InterviewHistory(tmp_path),
                             QuestionBank(tmp_path), SettingsFile(tmp_path),
                             DeveloperSettings())
    monkeypatch.setattr(state, "_shared", lambda: shared)


def _render(module: str) -> AppTest:
    """Run `module.render()` of a page module alone, as a script."""
    source = f"from interview_practice.frontend.features.{module} import page; page.render()"
    return AppTest.from_string(source, default_timeout=TIMEOUT).run()


def _ok(at: AppTest) -> None:
    assert not at.exception, [e.value for e in at.exception]


def _click(at: AppTest, label: str) -> AppTest:
    return next(b for b in at.button if b.label == label).click().run()


def _until(at: AppTest, done, seconds: float = TIMEOUT) -> AppTest:
    """Rerun until `done(at)`: background jobs finish on their own threads."""
    deadline = time.monotonic() + seconds
    while not done(at):
        assert time.monotonic() < deadline, "the page never got there"
        time.sleep(0.1)
        at.run()
    return at


def _text(at: AppTest) -> str:
    """The text of the page: chat and markdown, plus the design system's HTML pieces."""
    return " ".join([element.value for element in at.markdown]
                    + [str(element.proto.body) for element in at.get("html")])


@pytest.mark.parametrize("module", ["interview_report", "developer_settings"])
def test_the_pages_render(module):
    _ok(_render(module))


def test_the_design_system_gallery_renders():
    _ok(AppTest.from_string(
        "from interview_practice.frontend.design_system import gallery; gallery.render()",
        default_timeout=TIMEOUT).run())


def test_the_evaluation_chart_draws_for_question_planning():
    at = _render("developer_settings")
    next(box for box in at.selectbox if box.key == "dev-step").set_value("Question planning").run()
    _ok(at)
    charts = at.get("vega_lite_chart")
    assert charts, "the comparison chart is missing"
    spec = charts[0].proto.spec  # the colours come from the design tokens
    assert ds.LIGHT.chart.series[0] in spec and ds.LIGHT.chart.reference_line in spec


def test_a_chosen_model_and_technique_survive_a_refresh():
    at = _render("developer_settings")
    model = next(box for box in at.selectbox if box.key == "model-INTERVIEWER")
    other = next(m.id for m in DeveloperTools.available_models() if m.id != model.value)
    model.set_value(other).run()
    next(box for box in at.selectbox if box.key == "technique-INTERVIEWER").set_value(
        PromptTechnique.FEW_SHOT).run()
    _ok(at)
    fresh = _render("developer_settings")  # a new session, as after a browser refresh
    assert next(b for b in fresh.selectbox if b.key == "effort-INTERVIEWER").value == ""  # shown
    assert next(b for b in fresh.selectbox if b.key == "model-INTERVIEWER").value == other
    assert next(b for b in fresh.selectbox if b.key == "technique-INTERVIEWER").value == PromptTechnique.FEW_SHOT


def test_an_open_tab_does_not_undo_another_tabs_choice(tmp_path):
    old_tab, new_tab = _render("developer_settings"), _render("developer_settings")
    next(b for b in new_tab.selectbox if b.key == "technique-INTERVIEWER").set_value(
        PromptTechnique.SELF_CRITIQUE).run()
    old_tab.run()  # the other tab reruns with its old picker values
    _ok(old_tab)
    assert state.developer_settings().technique_for(Step.INTERVIEWER) is (
        PromptTechnique.SELF_CRITIQUE)
    assert next(b for b in old_tab.selectbox if b.key == "technique-INTERVIEWER").value is (
        PromptTechnique.SELF_CRITIQUE)  # and it shows the new choice
    assert SettingsFile(tmp_path).load().technique_for(Step.INTERVIEWER) is (
        PromptTechnique.SELF_CRITIQUE)


def test_use_best_sets_the_steps_model_and_technique():
    at = _render("developer_settings")
    next(box for box in at.selectbox if box.key == "dev-step").set_value("Question planning").run()
    button = next((b for b in at.button if b.key == "eval-use-best-QUESTIONS"), None)
    if button is None:
        pytest.skip("the saved runs' best is already the default for Question planning")
    button.click().run()
    _ok(at)
    message = next(s.value for s in at.success if "now uses" in s.value)
    technique = next(b for b in at.selectbox if b.key == "technique-QUESTIONS").value
    assert technique.label in message  # the picker shows what was applied
    at.run()  # another rerun keeps it (the picker does not put the old technique back)
    assert not any(b.key == "eval-use-best-QUESTIONS" for b in at.button)  # now "uses this"
    fresh = _render("developer_settings")
    next(box for box in fresh.selectbox if box.key == "dev-step").set_value(
        "Question planning").run()
    assert not any(b.key == "eval-use-best-QUESTIONS" for b in fresh.button)  # it was saved


def test_the_app_opens_on_the_setup_page():
    at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
    _ok(at)
    assert {"Fill with sample data", "Start Interview"} <= {b.label for b in at.button}


def test_a_whole_interview_from_setup_to_its_report():
    at = AppTest.from_file(str(APP), default_timeout=TIMEOUT).run()
    at = _click(at, "Fill with sample data")
    at = _click(at, "Start Interview")
    at = _until(at, lambda a: a.chat_input)  # the Interview page has a chat box
    _ok(at)
    assert "Question 1 of" in _text(at)

    at.chat_input[0].set_value("I led a SwiftUI migration and cut crashes by thirty percent.").run()
    at = _until(at, lambda a: "Question 2 of" in _text(a))
    _ok(at)

    at = _click(at, "End Interview now")
    assert [info.value for info in at.info] == ["Interview ended: Abandoned."]

    reports = _render("interview_report")
    assert "Brief Report" in _text(reports)
    reports = _click(reports, "Generate full report")
    _ok(reports)
    assert "Overall score" in _text(reports)  # the demo report, written inline
