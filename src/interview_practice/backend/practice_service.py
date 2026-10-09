"""PracticeService: the whole Interview flow behind one small interface.

Callers (the frontend, tests) only start, answer, abandon and ask for reports. The
guard, Job Title Variants, Question planning, the Question Bank, the Interviewer and
the Report Model are all inside.
"""

import logging
from collections.abc import Callable

from interview_practice.backend.features.developer_settings.settings import (
    DeveloperSettings,
    Step,
)
from interview_practice.backend.features.interview.engine import InterviewEngine, TurnOutcome
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview.model import Interview, InterviewStatus
from interview_practice.backend.features.interview.question_planning import planner
from interview_practice.backend.features.interview.question_planning.planner import (
    plan_questions,
)
from interview_practice.backend.features.interview_report.generator import full_report
from interview_practice.backend.features.interview_report.model import InterviewReport
from interview_practice.backend.features.interview_report.writing.writer import (
    ReportStatus,
    ReportWriter,
)
from interview_practice.backend.features.interview_setup.cv_reader import read_cv_pdf
from interview_practice.backend.features.interview_setup.setup import (
    InputLimits,
    InterviewSetup,
    SetupRejected,
)
from interview_practice.backend.features.interview_setup.title_variants import (
    suggest as title_variants,
)
from interview_practice.backend.features.interview_setup.title_variants.suggest import (
    suggest_title_variants,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.features.safe_guard import guard as safe_guard
from interview_practice.backend.features.safe_guard.guard import SafeGuard
from interview_practice.backend.shared.llm.client import LLMClient, LLMResponse
from interview_practice.backend.shared.prompting.json_output import JSONOutputError

Progress = Callable[[str], None]
Note = Callable[[str], None]

log = logging.getLogger(__name__)

# What start_interview reports to `on_progress`, in order.
START_STEPS = ("Safe guard", "Understanding the Job Title", "Preparing the Questions")


class ReportError(RuntimeError):
    pass


class PracticeService:
    def __init__(self, llm: LLMClient, settings: DeveloperSettings, bank: QuestionBank,
                 history: InterviewHistory, report_writer: ReportWriter,
                 limits: InputLimits = InputLimits()):
        self._llm, self._settings, self._bank, self._history = llm, settings, bank, history
        self._reports, self._limits = report_writer, limits

    # ---------- configuration ----------

    @property
    def settings(self) -> DeveloperSettings:
        return self._settings

    @property
    def limits(self) -> InputLimits:
        return self._limits


    def read_cv_pdf(self, data: bytes) -> str:
        return read_cv_pdf(data, self._limits)

    # ---------- the Interview ----------

    def start_interview(self, setup: InterviewSetup, on_progress: Progress = lambda _: None,
                        on_note: Note = lambda _: None) -> Interview:
        """Validate, run the Safe guard, plan the Questions and open the Interview.

        Harmful sentences in the documents are cut; each cut is reported to `on_note`.
        Raises SetupRejected (with every problem) or QuestionPlanError.
        """
        problems = setup.problems(self._limits)
        if problems:
            raise SetupRejected(problems)
        calls: list[tuple[str, LLMResponse]] = []

        on_progress(START_STEPS[0])
        cleaning = self._safe_guard().clean_setup(setup, self._limits)
        calls += [(safe_guard.PURPOSE, response) for response in cleaning.responses]
        for note in cleaning.notes:
            on_note(note)

        on_progress(START_STEPS[1])
        config = self._settings.config(Step.TITLE_VARIANTS)
        setup.title_variants, response = suggest_title_variants(
            setup.job_title, self._llm, config.llm, config.technique)
        if response:
            calls.append((title_variants.PURPOSE, response))

        on_progress(START_STEPS[2])
        config = self._settings.config(Step.QUESTIONS)
        examples = self._bank.find(setup.role, setup.seniority, setup.difficulty,
                                   setup.job_titles_text)
        plan = plan_questions(setup, config.technique, examples, self._llm, config.llm)
        self._bank.add(plan.anonymised)
        calls.append((planner.PURPOSE, plan.response))

        interview = self._engine().start(setup, plan.questions)
        for step, call in calls:
            interview.usage.record(step, call)
        return interview

    def answer(self, interview: Interview, text: str) -> TurnOutcome:
        outcome = self._engine().answer(interview, text)
        if interview.is_over:
            self._ended(interview)
        return outcome

    def abandon(self, interview: Interview) -> None:
        interview.abandon()
        self._ended(interview)

    def _ended(self, interview: Interview) -> None:
        """Whenever an Interview ends: save it, and write a Finished one's report."""
        self._history.save(interview)  # before the report job, which saves it again
        if interview.status is InterviewStatus.FINISHED:
            self.request_full_report(interview)  # ready by the time the Candidate looks

    # ---------- history ----------

    def past_interviews(self) -> list[Interview]:
        """Every ended Interview, newest first (saved without the CV)."""
        return self._history.all()

    def past_interview(self, interview_id: str) -> Interview | None:
        return self._history.get(interview_id)

    # ---------- reports ----------

    def report_status(self, interview: Interview) -> ReportStatus | None:
        """Where the Interview Report stands: None while the Interview runs; Writing while
        the Report Model works; Ready with the full report; Brief for an Abandoned or Ended
        by Interviewer Interview until a full one is requested; Failed if it could not be
        written (request it again)."""
        return self._reports.status(interview)

    def request_full_report(self, interview: Interview) -> None:
        """Start writing the full report in the background (uses the Report Model), then
        forget the CV. A Finished Interview gets this by itself; other Interviews on request."""
        self._reports.request(interview, self._generate_report, self._history)

    def _generate_report(self, interview: Interview) -> InterviewReport:
        try:
            config = self._settings.config(Step.REPORT)
            return full_report(interview, self._llm, config.llm, config.technique)
        except JSONOutputError as error:
            raise ReportError("The Report Model did not return a readable report.") from error

    # ---------- internals ----------

    def _safe_guard(self) -> SafeGuard:
        config = self._settings.config(Step.SAFE_GUARD)
        return SafeGuard(self._llm, config.llm, config.technique,
                         self._settings.guards_input_with_llm)

    def _engine(self) -> InterviewEngine:
        return InterviewEngine(self._llm, self._settings.config(Step.INTERVIEWER),
                               self._safe_guard(), self._limits)
