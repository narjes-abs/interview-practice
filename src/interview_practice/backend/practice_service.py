"""PracticeService: the whole Interview flow behind one small interface.

Callers (the frontend, tests) only start, answer, abandon and ask for reports. The
guard, Title Variants, Question planning, the Question Bank, the Interviewer and
the Report Model are all inside.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from interview_practice.backend.features.developer_settings.settings import (
    DeveloperSettings,
    Step,
)
from interview_practice.backend.features.interview.engine import InterviewEngine, TurnOutcome
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview.model import Interview, InterviewStatus
from interview_practice.backend.features.interview.question_planning.planner import (
    plan_questions,
    system_prompt,
)
from interview_practice.backend.features.interview.question_planning.techniques import (
    PromptTechnique,
)
from interview_practice.backend.features.interview_report.generator import (
    brief_report,
    full_report,
)
from interview_practice.backend.features.interview_report.model import (
    BriefReport,
    InterviewReport,
)
from interview_practice.backend.features.interview_setup.cv_reader import read_cv_pdf
from interview_practice.backend.features.interview_setup.setup import InputLimits, InterviewSetup
from interview_practice.backend.features.interview_setup.title_variants.suggest import (
    suggest_title_variants,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.features.security_guard.guard import InputGuard
from interview_practice.backend.shared.llm.client import LLMClient, LLMResponse
from interview_practice.backend.shared.llm.model_catalog import ModelInfo, load_models
from interview_practice.backend.shared.prompting.json_output import JSONOutputError

Progress = Callable[[str], None]

# What start_interview reports to `on_progress`, in order.
START_STEPS = ("Checking your documents", "Understanding the Job Title",
               "Preparing the Questions")


class SetupRejected(ValueError):
    """The Interview Setup can't start an Interview; `problems` says why, in plain words."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


class ReportError(RuntimeError):
    pass


class PracticeService:
    def __init__(self, llm: LLMClient, settings: DeveloperSettings, bank: QuestionBank,
                 history: InterviewHistory, demo_mode: bool,
                 limits: InputLimits = InputLimits()):
        self._llm, self._settings, self._bank, self._history = llm, settings, bank, history
        self._limits = limits
        self.demo_mode = demo_mode

    # ---------- configuration ----------

    @property
    def settings(self) -> DeveloperSettings:
        return self._settings

    @property
    def limits(self) -> InputLimits:
        return self._limits

    @staticmethod
    def available_models() -> tuple[ModelInfo, ...]:
        """The models our API key can use, with prices (from a local file, no download)."""
        return load_models()

    @staticmethod
    def technique_prompt(technique: PromptTechnique) -> str:
        return system_prompt(technique)

    def read_cv_pdf(self, data: bytes) -> str:
        return read_cv_pdf(data, self._limits)

    # ---------- the Interview ----------

    def start_interview(self, setup: InterviewSetup, on_progress: Progress = lambda _: None
                        ) -> Interview:
        """Validate, guard, plan the Questions and open the Interview.

        Raises SetupRejected (with every problem) or QuestionPlanError.
        """
        problems = setup.problems(self._limits)
        if problems:
            raise SetupRejected(problems)
        calls: list[tuple[str, LLMResponse]] = []

        on_progress(START_STEPS[0])
        self._guard_documents(setup, calls)

        on_progress(START_STEPS[1])
        setup.title_variants, response = suggest_title_variants(
            setup.job_title, self._llm, self._settings.for_step(Step.TITLE_VARIANTS))
        if response:
            calls.append(("title_variants", response))

        on_progress(START_STEPS[2])
        technique = self._settings.technique
        examples = self._bank.find(setup.role, setup.seniority, setup.difficulty,
                                   setup.job_titles_text)
        plan = plan_questions(setup, technique, examples, self._llm,
                              self._settings.for_step(Step.QUESTIONS))
        self._bank.add(plan.anonymised)
        calls.append(("questions", plan.response))

        interview = self._engine().start(setup, plan.questions)
        for step, call in calls:
            interview.usage.record(step, call)
        return interview

    def answer(self, interview: Interview, text: str) -> TurnOutcome:
        outcome = self._engine().answer(interview, text)
        if interview.is_over:
            self._history.save(interview)
        return outcome

    def abandon(self, interview: Interview) -> None:
        self._engine().abandon(interview)
        self._history.save(interview)

    # ---------- history ----------

    def past_interviews(self) -> list[Interview]:
        """Every ended Interview, newest first (saved without the CV)."""
        return self._history.all()

    def past_interview(self, interview_id: str) -> Interview | None:
        return self._history.get(interview_id)

    # ---------- reports ----------

    def report(self, interview: Interview) -> InterviewReport | BriefReport | None:
        """What to show for an Interview: nothing while it runs; the full report once it is
        Finished (generated once); otherwise the Brief Report until a full one is requested."""
        if not interview.is_over:
            return None
        if interview.full_report:
            return interview.full_report
        if interview.status is InterviewStatus.FINISHED:
            return self.request_full_report(interview)
        return brief_report(interview)

    def request_full_report(self, interview: Interview) -> InterviewReport:
        """Generate the full report (uses the Report Model), then forget the CV."""
        try:
            interview.full_report = full_report(interview, self._llm,
                                                self._settings.for_step(Step.REPORT))
        except JSONOutputError as error:
            raise ReportError("The Report Model did not return a readable report.") from error
        interview.setup.forget_cv()
        self._history.save(interview)
        return interview.full_report

    # ---------- internals ----------

    def _guard(self) -> InputGuard:
        return InputGuard(self._llm, self._settings.for_step(Step.GUARD),
                          use_llm=self._settings.use_llm_guard)

    def _engine(self) -> InterviewEngine:
        return InterviewEngine(self._llm, self._settings.for_step(Step.INTERVIEWER),
                               self._guard(), self._limits)

    def _guard_documents(self, setup: InterviewSetup, calls: list) -> None:
        documents = [
            ("Job Title", setup.job_title, self._limits.job_title_chars),
            ("Job Description", setup.job_description, self._limits.job_description_chars),
            ("Company Introduction", setup.company_introduction,
             self._limits.company_introduction_chars),
            ("CV", setup.cv, self._limits.cv_chars),
        ]
        guard = self._guard()
        with ThreadPoolExecutor(max_workers=len(documents)) as pool:
            checks = list(pool.map(
                lambda d: guard.check(text=d[1], field_name=d[0], max_chars=d[2]), documents))
        calls += [("guard", response) for _, response in checks if response]
        blocked = [verdict.reason for verdict, _ in checks if not verdict.allowed]
        if blocked:
            raise SetupRejected(blocked)
