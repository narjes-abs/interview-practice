"""The report lifecycle, through PracticeService: when it starts, what each state shows,
and that one Interview never has two jobs at once."""

import threading
import time

import pytest

from interview_practice.backend.api import (
    Brief,
    Failed,
    Ready,
    ReportWriter,
    ThreadRunner,
    Writing,
)
from interview_practice.backend.bootstrap import DEMO_REPLIES, build_service
from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.features.interview.model import InterviewStatus
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.writer import NOT_WRITTEN
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.shared.llm.client import LLMResponse
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.tests.support import GOOD, make_setup


def _service(tmp_path, llm=None, writer=None):
    return build_service(None, DeveloperSettings(), llm=llm or DemoLLMClient(DEMO_REPLIES),
                         bank=QuestionBank(tmp_path), history=InterviewHistory(tmp_path),
                         report_writer=writer)


def _finish(service, **setup):
    interview = service.start_interview(make_setup(**setup))
    for _ in range(interview.setup.question_count):
        service.answer(interview, GOOD)
    assert interview.status is InterviewStatus.FINISHED
    return interview


class _Reports(DemoLLMClient):
    """A demo model whose Report Model can be broken or held back."""

    def __init__(self, broken=False, hold: threading.Event | None = None):
        super().__init__(DEMO_REPLIES)
        self.broken, self.hold, self.report_calls = broken, hold, 0

    def complete(self, messages, settings, purpose):
        if purpose == "report":
            self.report_calls += 1
            if self.broken:
                return LLMResponse("no json here", "broken")
            if self.hold:
                assert self.hold.wait(5), "the test never released the Report Model"
        return super().complete(messages, settings, purpose)


def _wait_for(done, seconds=5):
    deadline = time.monotonic() + seconds
    while not done():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def test_the_status_follows_the_interview(tmp_path):
    service = _service(tmp_path)
    interview = service.start_interview(make_setup(question_count=3))
    assert service.report_status(interview) is None  # still running
    service.answer(interview, GOOD)
    service.abandon(interview)
    assert isinstance(service.report_status(interview), Brief)
    service.request_full_report(interview)
    assert isinstance(service.report_status(interview), Ready)


def test_an_abandoned_interview_is_never_written_without_being_asked(tmp_path):
    llm = _Reports()
    service = _service(tmp_path, llm)
    interview = service.start_interview(make_setup())
    service.abandon(interview)
    assert llm.report_calls == 0


def test_a_finished_interview_starts_its_report_the_moment_it_ends(tmp_path):
    llm = _Reports()
    service = _service(tmp_path, llm)
    interview = _finish(service)
    assert llm.report_calls == 1
    assert isinstance(service.report_status(interview), Ready)


def test_a_broken_reply_fails_keeps_its_cost_and_the_cv_and_can_be_retried(tmp_path):
    llm = _Reports(broken=True)
    service = _service(tmp_path, llm)
    interview = _finish(service)
    status = service.report_status(interview)
    assert isinstance(status, Failed) and "readable report" in status.message
    assert interview.full_report is None and interview.setup.cv
    assert [step for step, _ in interview.usage.calls].count("report") == 1

    llm.broken = False  # the Report Model works again
    service.request_full_report(interview)
    assert isinstance(service.report_status(interview), Ready)
    assert interview.setup.cv == ""


def test_a_finished_interview_without_a_report_or_job_shows_failed(tmp_path):
    interview = _finish(_service(tmp_path))
    interview.full_report = None  # e.g. the app closed before the report was saved
    assert ReportWriter().status(interview) == Failed(NOT_WRITTEN)


def test_the_report_is_saved_to_the_history_and_seen_from_a_reloaded_copy(tmp_path):
    service = _service(tmp_path)
    interview = _finish(service)
    reloaded = service.past_interview(interview.id)
    assert isinstance(service.report_status(reloaded), Ready)
    assert reloaded.setup.cv == ""


def test_two_requests_for_the_same_interview_write_one_report(tmp_path):
    hold = threading.Event()
    llm = _Reports(hold=hold)
    service = _service(tmp_path, llm, ReportWriter(ThreadRunner()))
    interview = service.start_interview(make_setup(question_count=3))
    for _ in range(3):
        service.answer(interview, GOOD)  # the last Answer starts the job on a thread
    _wait_for(lambda: llm.report_calls == 1)
    for _ in range(5):
        service.request_full_report(interview)  # e.g. a page rerun asking again
    assert isinstance(service.report_status(interview), Writing)
    assert interview.full_report is None  # nothing half-built is visible
    hold.set()
    _wait_for(lambda: isinstance(service.report_status(interview), Ready))
    assert llm.report_calls == 1


def test_a_running_job_is_seen_by_another_copy_of_the_interview(tmp_path):
    hold = threading.Event()
    service = _service(tmp_path, _Reports(hold=hold), ReportWriter(ThreadRunner()))
    interview = _finish_without_waiting(service)
    other_copy = service.past_interview(interview.id)  # what the Reports page loads
    assert isinstance(service.report_status(other_copy), Writing)
    hold.set()
    _wait_for(lambda: isinstance(service.report_status(service.past_interview(interview.id)),
                                 Ready))


def _finish_without_waiting(service):
    interview = service.start_interview(make_setup(question_count=3))
    for _ in range(3):
        service.answer(interview, GOOD)
    return interview


def test_requesting_a_report_for_a_running_interview_does_nothing(tmp_path):
    llm = _Reports()
    service = _service(tmp_path, llm)
    interview = service.start_interview(make_setup())
    service.request_full_report(interview)
    assert llm.report_calls == 0 and service.report_status(interview) is None


@pytest.mark.parametrize("runner_is_thread", [False, True])
def test_the_report_is_added_to_the_live_interview_last(tmp_path, runner_is_thread):
    writer = ReportWriter(ThreadRunner()) if runner_is_thread else None
    service = _service(tmp_path, writer=writer)
    interview = _finish_without_waiting(service)
    _wait_for(lambda: isinstance(service.report_status(interview), Ready))
    assert interview.full_report is not None and interview.setup.cv == ""
