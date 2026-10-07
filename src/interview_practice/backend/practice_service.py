"""PracticeService: the whole Interview flow behind one small interface.

Callers (the frontend, tests) only start, answer, abandon and ask for reports. The
guard, Title Variants, Question planning, the Question Bank, the Interviewer and
the Report Model are all inside.
"""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from interview_practice.backend.features.developer_settings.settings import (
    DeveloperSettings,
    Step,
)
from interview_practice.backend.features.evaluation import question_planning_eval
from interview_practice.backend.features.evaluation.question_planning_eval import (
    EvaluationRun,
)
from interview_practice.backend.features.interview.engine import InterviewEngine, TurnOutcome
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview.model import Interview, InterviewStatus
from interview_practice.backend.features.interview.interviewer import turn as interviewer
from interview_practice.backend.features.interview.question_planning import planner
from interview_practice.backend.features.interview.question_planning.planner import (
    plan_questions,
)
from interview_practice.backend.features.interview_report import generator as report
from interview_practice.backend.features.interview_report.generator import (
    brief_report,
    full_report,
)
from interview_practice.backend.features.interview_report.model import (
    BriefReport,
    InterviewReport,
)
from interview_practice.backend.features.interview_setup.cv_reader import read_cv_pdf
from interview_practice.backend.features.interview_setup.setup import (
    Friendliness,
    InputLimits,
    InterviewSetup,
)
from interview_practice.backend.features.interview_setup.title_variants import (
    suggest as title_variants,
)
from interview_practice.backend.features.interview_setup.title_variants.suggest import (
    suggest_title_variants,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.features.safe_guard import guard as safe_guard
from interview_practice.backend.features.safe_guard.guard import SafeGuard, TextTooLong
from interview_practice.backend.shared.llm.client import LLMClient, LLMResponse
from interview_practice.backend.shared.llm.model_catalog import ModelInfo, load_models
from interview_practice.backend.shared.prompting.json_output import JSONOutputError
from interview_practice.backend.shared.prompting.library import PromptFolder
from interview_practice.backend.shared.prompting.techniques import (
    SHARED,
    PromptTechnique,
    has_own_version,
    reset_to_default,
    save_own_version,
)
from interview_practice.backend.shared.prompting.techniques import (
    build_system_prompt as build_prompt,
)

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


class EvaluationUnavailable(RuntimeError):
    """An evaluation can't run for this step or in this mode; the message says why."""


EVALUATED_STEPS = (Step.QUESTIONS,)  # the steps that have a DeepEval evaluation


_BACKEND = Path(__file__).resolve().parent


@dataclass(frozen=True)
class StepPrompt:
    """A prompt as the app sends it, and the file(s) it comes from."""

    label: str
    sources: tuple[str, ...]  # e.g. ("backend/features/safe_guard/prompts/system.md", ...)
    text: str
    own: bool = False  # the step's own version, saved from Developer Settings


_STEP_PROMPTS = {
    Step.INTERVIEWER: interviewer.PROMPTS,
    Step.REPORT: report.PROMPTS,
    Step.QUESTIONS: planner.PROMPTS,
    Step.TITLE_VARIANTS: title_variants.PROMPTS,
    Step.SAFE_GUARD: safe_guard.PROMPTS,
}


def _display_path(folder: PromptFolder, name: str) -> str:
    return folder.path(name).relative_to(_BACKEND.parent).as_posix()


class PracticeService:
    def __init__(self, llm: LLMClient, settings: DeveloperSettings, bank: QuestionBank,
                 history: InterviewHistory, demo_mode: bool,
                 limits: InputLimits = InputLimits(),
                 results_dir: Path = question_planning_eval.RESULTS_DIR):
        self._llm, self._settings, self._bank, self._history = llm, settings, bank, history
        self._limits, self._results_dir = limits, results_dir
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

    def step_prompt(self, step: Step, technique: PromptTechnique) -> StepPrompt:
        """The system prompt this step sends with this technique."""
        folder = _STEP_PROMPTS[step]
        if has_own_version(folder, technique):
            return StepPrompt(f"{step.value} · {technique.label} (this step's own version)",
                              (_display_path(folder, technique.prompt_name),),
                              build_prompt(folder, technique), own=True)
        sources = [_display_path(folder, "system")]
        if SHARED.raw(technique.prompt_name).strip():  # zero-shot adds nothing
            sources.append(_display_path(SHARED, technique.prompt_name))
        if technique is PromptTechnique.FEW_SHOT and folder.exists("examples"):
            sources.append(_display_path(folder, "examples"))
        return StepPrompt(f"{step.value} · {technique.label} (default)", tuple(sources),
                          build_prompt(folder, technique))

    @staticmethod
    def save_prompt(step: Step, technique: PromptTechnique, text: str) -> None:
        """Save the step's own version of its prompt for this technique; other steps and
        techniques are not affected. Raises PromptError if the `$placeholders` changed."""
        save_own_version(_STEP_PROMPTS[step], technique, text)

    @staticmethod
    def reset_prompt(step: Step, technique: PromptTechnique) -> None:
        """Delete the step's own version; the default built prompt is used again."""
        reset_to_default(_STEP_PROMPTS[step], technique)

    @staticmethod
    def friendliness_prompts() -> dict[Friendliness, StepPrompt]:
        """The Interviewer's behaviour rules per Friendliness, inserted into its prompt."""
        names = {f: f"friendliness/{f.value.lower()}" for f in Friendliness}
        return {f: StepPrompt(f"Friendliness: {f.value}",
                              (_display_path(interviewer.PROMPTS, name),),
                              interviewer.PROMPTS.raw(name)) for f, name in names.items()}

    @staticmethod
    def save_friendliness_prompt(friendliness: Friendliness, text: str) -> None:
        interviewer.PROMPTS.save(f"friendliness/{friendliness.value.lower()}", text)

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
            setup.job_title, self._llm, self._settings.for_step(Step.TITLE_VARIANTS),
            self._settings.technique_for(Step.TITLE_VARIANTS))
        if response:
            calls.append(("title_variants", response))

        on_progress(START_STEPS[2])
        technique = self._settings.technique_for(Step.QUESTIONS)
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

    # ---------- evaluation ----------

    def evaluate(self, step: Step, judge_model: str, techniques: list[PromptTechnique],
                 on_progress: Progress = lambda _: None) -> EvaluationRun:
        """Run the step's DeepEval evaluation with real models and save the results.
        Costs money: every setup is planned with every technique, then judged."""
        if step not in EVALUATED_STEPS:
            raise EvaluationUnavailable(f"The {step.value} step has no DeepEval evaluation yet.")
        if self.demo_mode:
            raise EvaluationUnavailable("Evaluation needs real models: add an OpenRouter key.")
        run = question_planning_eval.run_question_planning_eval(
            self._llm, self._settings.for_step(step), judge_model, techniques, on_progress)
        question_planning_eval.save_run(run, self._results_dir)
        return run

    def evaluation_estimate(self, step: Step, judge_model: str, techniques: int
                            ) -> tuple[int, float | None]:
        """(cases, estimated USD) for an evaluation run; USD is None if a price varies."""
        return question_planning_eval.estimate(self._settings.for_step(step).model, judge_model,
                                               techniques)

    def evaluation_runs(self, step: Step) -> list[EvaluationRun]:
        """The step's saved evaluation runs, newest first."""
        if step not in EVALUATED_STEPS or not self._results_dir.exists():
            return []
        return question_planning_eval.load_runs(self._results_dir)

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
                                                self._settings.for_step(Step.REPORT),
                                                self._settings.technique_for(Step.REPORT))
        except JSONOutputError as error:
            raise ReportError("The Report Model did not return a readable report.") from error
        interview.setup.forget_cv()
        self._history.save(interview)
        return interview.full_report

    # ---------- internals ----------

    def _safe_guard(self) -> SafeGuard:
        return SafeGuard(self._llm, self._settings.for_step(Step.SAFE_GUARD),
                         technique=self._settings.technique_for(Step.SAFE_GUARD))

    def _engine(self) -> InterviewEngine:
        return InterviewEngine(self._llm, self._settings.for_step(Step.INTERVIEWER),
                               self._safe_guard(), self._limits,
                               self._settings.technique_for(Step.INTERVIEWER),
                               llm_guard=self._settings.use_llm_guard)

    def _guard_documents(self, setup: InterviewSetup, calls: list) -> None:
        documents = [
            ("Job Title", setup.job_title, self._limits.job_title_chars),
            ("Job Description", setup.job_description, self._limits.job_description_chars),
            ("Company Introduction", setup.company_introduction,
             self._limits.company_introduction_chars),
            ("CV", setup.cv, self._limits.cv_chars),
        ]
        guard = self._safe_guard()

        def check(d):
            try:
                return guard.clean(d[1], d[0], d[2], self._settings.use_llm_guard), ""
            except TextTooLong as error:
                return None, str(error)

        with ThreadPoolExecutor(max_workers=len(documents)) as pool:
            checks = list(pool.map(check, documents))
        calls += [("safe_guard", c.response) for c, _ in checks if c and c.response]
        blocked = [reason or f"{d[0]} looks like it tries to change the app's instructions."
                   for d, (c, reason) in zip(documents, checks) if reason or c.removed]
        if blocked:
            raise SetupRejected(blocked)
