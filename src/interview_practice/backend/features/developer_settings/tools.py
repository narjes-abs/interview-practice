"""Developer Tools: what the Developer Settings page does besides choosing settings: show and
edit the prompts, list the models, and run and compare evaluations.

Kept apart from PracticeService, whose whole interface is the Interview flow.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path

from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.features.developer_settings.steps import STEPS, Step
from interview_practice.backend.features.evaluation import question_planning_eval
from interview_practice.backend.features.evaluation.comparison import Comparison, compare_runs
from interview_practice.backend.features.evaluation.question_planning_eval import (
    EvaluationRun,
)
from interview_practice.backend.features.interview.interviewer import turn as interviewer
from interview_practice.backend.features.interview_setup.setup import Friendliness
from interview_practice.backend.shared.llm.client import LLMClient
from interview_practice.backend.shared.llm.model_catalog import ModelInfo, load_models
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

EVALUATED_STEPS = (Step.QUESTIONS,)  # the steps that have a DeepEval evaluation

_BACKEND = Path(__file__).resolve().parents[2]


@cache
def _setup_names() -> list[str]:
    return [setup.name for setup in question_planning_eval.load_setups()]


class EvaluationUnavailable(RuntimeError):
    """An evaluation can't run for this step or in this mode; the message says why."""


@dataclass(frozen=True)
class StepPrompt:
    """A prompt as the app sends it, and the file(s) it comes from."""

    label: str
    sources: tuple[str, ...]  # e.g. ("backend/features/safe_guard/prompts/system.md", ...)
    text: str
    own: bool = False  # the step's own version, saved from Developer Settings
    added: str = ""  # the lines this technique adds to the Zero shot prompt


def _added_lines(base: str, text: str) -> str:
    """The lines of `text` after the lines it shares with `base` from the top."""
    base_lines, lines = base.splitlines(), text.splitlines()
    shared = 0
    while shared < min(len(base_lines), len(lines)) and base_lines[shared] == lines[shared]:
        shared += 1
    return "\n".join(lines[shared:]).strip()


def _display_path(folder: PromptFolder, name: str) -> str:
    return folder.path(name).relative_to(_BACKEND.parent).as_posix()


class DeveloperTools:
    def __init__(self, llm: LLMClient, settings: DeveloperSettings, demo_mode: bool,
                 results_dir: Path = question_planning_eval.RESULTS_DIR):
        self._llm, self._settings, self._results_dir = llm, settings, results_dir
        self.demo_mode = demo_mode  # no API key: models are scripted, evaluations can't run

    @staticmethod
    def available_models() -> tuple[ModelInfo, ...]:
        """The models our API key can use, with prices (from a local file, no download)."""
        return load_models()

    def step_prompt(self, step: Step, technique: PromptTechnique) -> StepPrompt:
        """The system prompt this step sends with this technique, and what the technique
        adds to the step's Zero shot prompt."""
        prompt = self._step_prompt(step, technique)
        base = build_prompt(STEPS[step].prompts, PromptTechnique.ZERO_SHOT)
        return replace(prompt, added=_added_lines(base, prompt.text))

    @staticmethod
    def _step_prompt(step: Step, technique: PromptTechnique) -> StepPrompt:
        folder = STEPS[step].prompts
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
        save_own_version(STEPS[step].prompts, technique, text)

    @staticmethod
    def reset_prompt(step: Step, technique: PromptTechnique) -> None:
        """Delete the step's own version; the default built prompt is used again."""
        reset_to_default(STEPS[step].prompts, technique)

    @staticmethod
    def friendliness_prompts() -> dict[Friendliness, StepPrompt]:
        """The Interviewer's behaviour rules per Friendliness, inserted into its prompt."""
        names = {f: interviewer.friendliness_rules_name(f) for f in Friendliness}
        return {f: StepPrompt(f"Friendliness: {f.value}",
                              (_display_path(interviewer.PROMPTS, name),),
                              interviewer.PROMPTS.raw(name)) for f, name in names.items()}

    @staticmethod
    def save_friendliness_prompt(friendliness: Friendliness, text: str) -> None:
        interviewer.PROMPTS.save(interviewer.friendliness_rules_name(friendliness), text)

    # ---------- evaluation ----------

    @staticmethod
    def evaluation_setup_names() -> list[str]:
        """The names of the fixed test setups an evaluation can run."""
        return _setup_names()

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

    @staticmethod
    def evaluation_comparison(runs: list[EvaluationRun]) -> list[Comparison]:
        """Each model and technique tried in these runs, best first."""
        return compare_runs(runs)
