"""Interview History: ended Interviews saved to a local file, never with the CV."""

import json

from interview_practice.backend.features.interview.model import (
    Interview,
    InterviewStatus,
    PlannedQuestion,
    Speaker,
    Turn,
)
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.model import InterviewReport
from interview_practice.backend.shared.llm.client import LLMResponse
from interview_practice.backend.tests.support import make_setup

CV = "Secret CV text: Alex Sample, 12 Example Street"


def _ended(**overrides) -> Interview:
    interview = Interview(setup=make_setup(cv=CV, company_introduction="Acme Pay"),
                          questions=[PlannedQuestion("Q1?", "skills"), PlannedQuestion("Q2?")])
    interview.turns += [Turn(Speaker.INTERVIEWER, "Hello. Q1?", 0),
                        Turn(Speaker.CANDIDATE, "An answer", 0),
                        Turn(Speaker.INTERVIEWER, "A hint", 0, is_hint=True)]
    interview.answered.add(0)
    interview.status = InterviewStatus.ABANDONED
    interview.usage.record("guard", LLMResponse("ok", "openai/gpt-5-nano", 10, 2, 0.0001))
    for name, value in overrides.items():
        setattr(interview, name, value)
    return interview


def test_saved_interview_loads_back_the_same_without_the_cv(tmp_path):
    history = InterviewHistory(tmp_path)
    interview = _ended()
    history.save(interview)

    loaded = history.get(interview.id)
    assert loaded is not None
    assert loaded.setup.cv == ""
    assert loaded.setup.job_title == interview.setup.job_title
    assert loaded.setup.role is interview.setup.role
    assert loaded.setup.company_introduction == "Acme Pay"
    assert loaded.questions == interview.questions
    assert loaded.turns == interview.turns
    assert loaded.answered == {0}
    assert loaded.status is InterviewStatus.ABANDONED
    assert loaded.usage.total_cost_usd == interview.usage.total_cost_usd
    assert loaded.ended_at


def _written(folder) -> str:
    """Everything saved to disk under `folder`."""
    return "".join(p.read_text() for p in folder.rglob("*.json"))


def test_the_cv_is_never_written_to_disk(tmp_path):
    InterviewHistory(tmp_path).save(_ended())
    written = _written(tmp_path)
    assert "Secret CV" not in written
    assert written  # something was saved


def test_a_model_reply_that_quotes_the_cv_is_not_written_to_disk(tmp_path):
    quote = json.dumps({"harmful": [CV]})  # the Safe guard's reply quotes the CV
    interview = _ended()
    interview.usage.record("safe_guard", LLMResponse(quote, "typesafe/jev-router", 50, 9, 0.0002))
    history = InterviewHistory(tmp_path)
    history.save(interview)
    assert CV not in _written(tmp_path)
    loaded = history.get(interview.id)
    assert loaded.usage.total_cost_usd == interview.usage.total_cost_usd  # cost is kept
    assert loaded.usage.models_by_step()["safe_guard"] == ["typesafe/jev-router"]


def test_an_older_saved_interview_with_reply_texts_still_loads_without_them(tmp_path):
    history = InterviewHistory(tmp_path)
    interview = _ended()
    history.save(interview)
    path = tmp_path / "cache" / "history.json"
    saved = json.loads(path.read_text())
    saved["interviews"][0]["usage"][0]["text"] = "an old reply"
    path.write_text(json.dumps(saved))
    loaded = history.get(interview.id)
    assert loaded.usage.calls[0][1].text == ""
    history.save(loaded)  # saving again drops the old text from the file
    assert "an old reply" not in path.read_text()


def test_saving_again_updates_the_entry_with_its_report(tmp_path):
    history = InterviewHistory(tmp_path)
    interview = _ended()
    history.save(interview)
    interview.full_report = InterviewReport("Almost", 72, {"communication": 4}, "Good.",
                                            strengths=["Clear"], model="m", cost_usd=0.01)
    history.save(interview)

    assert len(history.all()) == 1
    assert history.get(interview.id).full_report == interview.full_report


def test_newest_interview_comes_first(tmp_path):
    history = InterviewHistory(tmp_path)
    older, newer = _ended(ended_at="2026-10-01T10:00:00"), _ended(ended_at="2026-10-02T10:00:00")
    history.save(older)
    history.save(newer)
    assert [i.id for i in history.all()] == [newer.id, older.id]


def test_saving_does_not_change_the_live_interview(tmp_path):
    interview = _ended()
    InterviewHistory(tmp_path).save(interview)
    assert interview.setup.cv == CV


def test_unknown_id_and_missing_file(tmp_path):
    history = InterviewHistory(tmp_path)
    assert history.all() == []
    assert history.get("nope") is None


def test_clarifications_are_saved_and_older_saves_without_them_still_load(tmp_path):
    history = InterviewHistory(tmp_path)
    interview = _ended(clarification_used=True)
    interview.turns.append(Turn(Speaker.INTERVIEWER, "Let me put it another way", 0,
                                is_clarification=True))
    history.save(interview)
    loaded = history.get(interview.id)
    assert loaded.clarification_used and loaded.turns[-1].is_clarification

    import json
    data = json.loads(history._file.read_text())
    entry = data["interviews"][0] if "interviews" in data else data[0]
    entry.pop("clarification_used")
    for turn in entry["turns"]:
        turn.pop("is_clarification", None)
    history._file.write_text(json.dumps(data))
    assert not history.get(interview.id).clarification_used
