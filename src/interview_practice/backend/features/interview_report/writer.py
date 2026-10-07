"""Writes the full Interview Report in the background and says where it stands.

One job per Interview. The job works on a copy of the Interview; when it is done the
Interview gets its report in one step and is saved to the Interview History. Callers only
ask `status()` and `request()`: they never start or track a thread themselves.
"""

import copy
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from interview_practice.backend.features.interview.model import Interview, InterviewStatus
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.generator import brief_report
from interview_practice.backend.features.interview_report.model import (
    BriefReport,
    InterviewReport,
)

log = logging.getLogger(__name__)

WRITING_STEPS = ("The Report Model is reading your Answers",)
NOT_WRITTEN = "This Interview has no full report yet."


class Runner(Protocol):
    """How a job runs: on a thread in the app, inline in tests."""

    def start(self, work: Callable[[], None]) -> None: ...


class ThreadRunner:
    """Runs the job on its own thread, so leaving a page never cancels it."""

    def start(self, work: Callable[[], None]) -> None:
        threading.Thread(target=work, daemon=True).start()


class InlineRunner:
    """Runs the job at once, in the caller's thread (tests)."""

    def start(self, work: Callable[[], None]) -> None:
        work()


@dataclass(frozen=True)
class Writing:
    steps: tuple[str, ...] = WRITING_STEPS


@dataclass(frozen=True)
class Ready:
    report: InterviewReport


@dataclass(frozen=True)
class Brief:
    report: BriefReport  # the full report can still be requested


@dataclass(frozen=True)
class Failed:
    message: str  # the full report can be requested again


ReportStatus = Writing | Ready | Brief | Failed

Generate = Callable[[Interview], InterviewReport]


@dataclass
class _Job:
    running: bool = True
    error: str = ""


class ReportWriter:
    def __init__(self, runner: Runner | None = None):
        self._runner = runner or ThreadRunner()
        self._jobs: dict[str, _Job] = {}
        self._lock = threading.Lock()

    def status(self, interview: Interview) -> ReportStatus | None:
        """What to show for an Interview; None while it is still running."""
        if not interview.is_over:
            return None
        with self._lock:
            job = self._jobs.get(interview.id)
        if job and job.running:
            return Writing()
        if interview.full_report:
            return Ready(interview.full_report)
        if job and job.error:
            return Failed(job.error)
        if interview.status is InterviewStatus.FINISHED:
            return Failed(NOT_WRITTEN)  # a Finished Interview is expected to have its report
        return Brief(brief_report(interview))

    def request(self, interview: Interview, generate: Generate,
                history: InterviewHistory) -> None:
        """Start writing the full report. Does nothing while the Interview runs, while a
        job for it is already running, or once it has its report; a failed job is retried."""
        if not interview.is_over or interview.full_report:
            return
        with self._lock:
            job = self._jobs.get(interview.id)
            if job and job.running:
                return
            job = self._jobs[interview.id] = _Job()
        self._runner.start(lambda: self._write(interview, job, generate, history))

    def _write(self, interview: Interview, job: _Job, generate: Generate,
               history: InterviewHistory) -> None:
        snapshot = copy.deepcopy(interview)
        seen = len(snapshot.usage.calls)
        error = ""
        try:
            report: InterviewReport | None = generate(snapshot)
        except Exception as problem:  # shown to the Candidate, who can try again
            log.warning("Writing the report failed: %s", problem)
            report, error = None, str(problem)
        try:
            interview.usage.calls.extend(snapshot.usage.calls[seen:])  # cost counts even if it failed
            if report:
                interview.setup.forget_cv()
                interview.full_report = report  # last, so nobody sees half of it
            history.save(interview)
        except Exception as problem:
            log.exception("Saving the report failed")
            error = error or str(problem)
        finally:
            with self._lock:
                job.error, job.running = error, False
