"""PracticeService: the whole Interview flow behind one small interface.

Callers (the frontend, tests) only start, answer, abandon and ask for reports. The
guard, Title Variants, Question planning, the Question Bank, the Interviewer and
the Report Model are all inside.
"""

import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

from interview_practice.backend.features.developer_settings.settings import (
    DeveloperSettings,
    Step,
    step_reading,
)
from interview_practice.backend.features.evaluation import question_planning_eval
from interview_practice.backend.features.evaluation.comparison import Comparison, compare_runs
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
Note = Callable[[str], None]

log = logging.getLogger(__name__)

# What start_interview reports to `on_progress`, in order.
START_STEPS = ("Safe guard", "Understanding the Job Title", "Preparing the Questions")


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
    added: str = ""  # the lines this technique adds to the Zero shot prompt


_STEP_PROMPTS = {
    Step.INTERVIEWER: interviewer.PROMPTS,
    Step.REPORT: report.PROMPTS,
    Step.QUESTIONS: planner.PROMPTS,
    Step.TITLE_VARIANTS: title_variants.PROMPTS,
    Step.SAFE_GUARD: safe_guard.PROMPTS,
}


def _added_lines(base: str, text: str) -> str:
    """The lines of `text` after the lines it shares with `base` from the top."""
    base_lines, lines = base.splitlines(), text.splitlines()
    shared = 0
    while shared < min(len(base_lines), len(lines)) and base_lines[shared] == lines[shared]:
        shared += 1
    return "\n".join(lines[shared:]).strip()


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
        """The system prompt this step sends with this technique, and what the technique
        adds to the step's Zero shot prompt."""
        prompt = self._step_prompt(step, technique)
        base = build_prompt(_STEP_PROMPTS[step], PromptTechnique.ZERO_SHOT)
        return replace(prompt, added=_added_lines(base, prompt.text))

    @staticmethod
    def _step_prompt(step: Step, technique: PromptTechnique) -> StepPrompt:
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
        self._clean_documents(setup, calls, on_note)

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

    @staticmethod
    def evaluation_setup_names() -> list[str]:
        """The names of the fixed test setups an evaluation can run."""
        return [setup.name for setup in question_planning_eval.load_setups()]

    def evaluate(self, step: Step, judge_model: str, techniques: list[PromptTechnique],
                 on_progress: Progress = lambda _: None,
                 setups: list[str] | None = None) -> EvaluationRun:
        """Run the step's DeepEval evaluation with real models and save the results.
        Costs money: every chosen test setup (all of them by default, at least 1) is planned
        with every technique, then judged."""
        if step not in EVALUATED_STEPS:
            raise EvaluationUnavailable(f"The {step.value} step has no DeepEval evaluation yet.")
        if self.demo_mode:
            raise EvaluationUnavailable("Evaluation needs real models: add an OpenRouter key.")
        try:
            chosen = (question_planning_eval.select_setups(setups) if setups is not None
                      else question_planning_eval.load_setups())
        except ValueError as error:
            raise EvaluationUnavailable(str(error)) from error
        run = question_planning_eval.run_question_planning_eval(
            self._llm, self._settings.for_step(step), judge_model, techniques, on_progress,
            setups=chosen)
        question_planning_eval.save_run(run, self._results_dir)
        return run

    def evaluation_estimate(self, step: Step, judge_model: str, techniques: int,
                            setups: int | None = None) -> tuple[int, float | None]:
        """(cases, estimated USD) for an evaluation run; USD is None if a price varies."""
        return question_planning_eval.estimate(self._settings.for_step(step).model, judge_model,
                                               techniques, setups)

    def evaluation_runs(self, step: Step) -> list[EvaluationRun]:
        """The step's saved evaluation runs, newest first."""
        if step not in EVALUATED_STEPS or not self._results_dir.exists():
            return []
        return question_planning_eval.load_runs(self._results_dir)

    def evaluation_comparison(self, step: Step) -> list[Comparison]:
        """Each model and technique tried for the step, best first, over all saved runs."""
        return compare_runs(self.evaluation_runs(step))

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
                               llm_guard=self._settings.guards_with_llm(Step.INTERVIEWER))

    # (label, InterviewSetup attribute, InputLimits attribute)
    _DOCUMENTS = (("Job Title", "job_title", "job_title_chars"),
                  ("Job Description", "job_description", "job_description_chars"),
                  ("Company Introduction", "company_introduction",
                   "company_introduction_chars"),
                  ("CV", "cv", "cv_chars"))

    def _clean_documents(self, setup: InterviewSetup, calls: list, on_note: Note) -> None:
        """Cut harmful sentences from each document (in parallel) and keep the rest."""
        guard = self._safe_guard()

        def clean(document: tuple[str, str, str]):
            label, attribute, limit = document
            return guard.clean(getattr(setup, attribute), label, getattr(self._limits, limit),
                               use_llm=self._settings.guards_with_llm(step_reading(label)))

        try:
            with ThreadPoolExecutor(max_workers=len(self._DOCUMENTS)) as pool:
                results = list(pool.map(clean, self._DOCUMENTS))
        except TextTooLong as error:
            raise SetupRejected([str(error)]) from error
        problems = []
        for (label, attribute, _), result in zip(self._DOCUMENTS, results):
            if result.response:
                calls.append(("safe_guard", result.response))
            if not result.removed:
                continue
            if not result.text.strip():
                problems.append(f"Nothing was left in your {label} after Safe guard removed "
                                "the harmful parts. Please check it.")
                continue
            setattr(setup, attribute, result.text)
            count = len(result.removed)
            note = (f"Safe guard removed {count} sentence{'' if count == 1 else 's'} "
                    f"from your {label}.")
            log.info(note)
            on_note(note)
        if problems:
            raise SetupRejected(problems)
