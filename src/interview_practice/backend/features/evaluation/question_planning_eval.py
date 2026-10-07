"""DeepEval for Question planning: plan each test setup with each prompt technique, then let
a judge model score the Questions (G-Eval) and check the format.

Real runs cost money (planning + judge calls), so they only run on request: from
Developer Settings or `uv run python -m interview_practice.backend.features.evaluation`.
DeepEval is imported lazily, with its telemetry switched off first.
"""

import hashlib
import json
import logging
import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from interview_practice.backend.features.interview.question_planning import planner
from interview_practice.backend.features.interview.question_planning.planner import (
    QuestionPlanError,
    plan_questions,
)
from interview_practice.backend.features.interview_setup.setup import (
    Friendliness,
    InterviewerRole,
    InterviewSetup,
    QuestionDifficulty,
    SeniorityLevel,
)
from interview_practice.backend.features.question_bank.store import BankQuestion
from interview_practice.backend.shared.llm.client import (
    ChatMessage,
    LLMClient,
    LLMResponse,
    LLMSettings,
)
from interview_practice.backend.shared.llm.model_catalog import load_models
from interview_practice.backend.shared.prompting.json_output import JSONOutputError
from interview_practice.backend.shared.prompting.library import PromptFolder
from interview_practice.backend.shared.prompting.techniques import (
    PromptTechnique,
    build_system_prompt,
    has_own_version,
)

log = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
DATASET = HERE / "dataset" / "question_planning.json"
CRITERIA = PromptFolder.beside(__file__)
PROJECT_ROOT = next(p for p in HERE.parents if (p / "pyproject.toml").exists())
RESULTS_DIR = PROJECT_ROOT / "evals" / "results"

DEFAULT_JUDGE = "anthropic/claude-haiku-4.5"  # another model family than the planner
JUDGE_PURPOSE = "evaluation_judge"
# Selected by default; Zero shot and Few shot can still be added for a run.
DEFAULT_EVALUATED_TECHNIQUES = [PromptTechnique.CHAIN_OF_THOUGHT, PromptTechnique.ROLE_PROMPTING,
                                PromptTechnique.SELF_CRITIQUE]
THRESHOLD = 0.7
METRICS = {  # key -> label; every key but "format" is judged by the judge model
    "relevance": "Relevance to job & CV",  # DeepEval's ready-made Answer Relevancy metric
    "role_fit": "Role & difficulty fit",  # our own G-Eval criteria (prompts/criteria/)
    "question_quality": "Question quality",  # G-Eval
    "focus": "Single-topic focus",  # G-Eval
    "format": "Format",  # plain check, no judge
}
JUDGED_METRICS = [key for key in METRICS if key != "format"]
METRICS_VERSION = 2  # runs saved with other metrics (1: no focus, G-Eval relevance) can't be compared
# Judge calls per case and metric: DeepEval's relevancy takes three (statements, verdicts, reason).
JUDGE_CALLS = {"relevance": 3}
# ...plus one more call that writes the overall reasoning for the whole setup.
JUDGE_CALLS_PER_CASE = sum(JUDGE_CALLS.get(key, 1) for key in JUDGED_METRICS) + 1
Progress = Callable[[str], None]


@dataclass(frozen=True)
class MetricScore:
    score: float  # 0 to 1
    passed: bool
    reason: str


@dataclass
class CaseResult:
    setup: str
    technique: str
    questions: list[str]
    scores: dict[str, MetricScore]
    error: str = ""
    topics: list[str] = field(default_factory=list)  # the topic the planner gave each Question
    summary: str = ""  # one short overall reasoning for the whole setup
    planned_by: str = ""  # the model that actually planned (a router shows the one it picked)
    judged_by: list[str] = field(default_factory=list)  # the models that actually judged


@dataclass
class EvaluationRun:
    started_at: str
    planning: dict  # the planning model and its LLM settings
    judge_model: str
    prompts: dict[str, dict]  # technique -> {"own_version": bool, "sha256": str}
    cases: list[CaseResult] = field(default_factory=list)
    cost_usd: float = 0.0
    threshold: float = THRESHOLD
    step: str = "Question planning"
    metrics_version: int = METRICS_VERSION

    @property
    def planners_used(self) -> list[str]:
        """The models that actually planned, in order of first use."""
        return list(dict.fromkeys(c.planned_by for c in self.cases if c.planned_by))

    @property
    def judges_used(self) -> list[str]:
        return list(dict.fromkeys(m for c in self.cases for m in c.judged_by))

    def summary(self) -> dict[str, dict[str, tuple[float, float]]]:
        """Per technique and metric: (average score, pass rate)."""
        result: dict[str, dict[str, tuple[float, float]]] = {}
        for technique in dict.fromkeys(c.technique for c in self.cases):
            cases = [c for c in self.cases if c.technique == technique]
            result[technique] = {  # only the metrics every case of this run has
                key: (sum(c.scores[key].score for c in cases) / len(cases),
                      sum(c.scores[key].passed for c in cases) / len(cases))
                for key in METRICS if all(key in c.scores for c in cases)
            }
        return result


# ---------- test setups ----------


@dataclass(frozen=True)
class EvalSetup:
    name: str
    setup: InterviewSetup
    examples: list[BankQuestion]


def load_setups(path: Path = DATASET) -> list[EvalSetup]:
    setups = []
    for item in json.loads(path.read_text(encoding="utf-8"))["setups"]:
        setup = InterviewSetup(
            job_title=item["job_title"], seniority=SeniorityLevel(item["seniority"]),
            difficulty=QuestionDifficulty(item["difficulty"]),
            role=InterviewerRole(item["role"]), friendliness=Friendliness.NEUTRAL,
            question_count=item["question_count"], job_description=item["job_description"],
            cv=item["cv"], company_introduction=item["company_introduction"])
        examples = [BankQuestion(text=e["text"], kind=e["kind"]) for e in item["examples"]]
        setups.append(EvalSetup(item["name"], setup, examples))
    return setups


def select_setups(names: list[str]) -> list[EvalSetup]:
    """The test setups with these names, in their usual order. At least 1 is needed."""
    if not names:
        raise ValueError("Tick at least 1 test setup.")
    setups = load_setups()
    unknown = set(names) - {s.name for s in setups}
    if unknown:
        raise ValueError(f"Unknown test setup: {', '.join(sorted(unknown))}")
    return [s for s in setups if s.name in names]


def _input_text(setup: InterviewSetup) -> str:
    """What the judge sees as the input: everything Relevance and Role fit depend on."""
    return (f"Interviewer Role: {setup.role}\nSeniority Level: {setup.seniority}\n"
            f"Question Difficulty: {setup.difficulty}\nJob Title: {setup.job_title}\n\n"
            f"Job Description:\n{setup.job_description}\n\n"
            f"Company Introduction:\n{setup.company_introduction}\n\nCV:\n{setup.cv}")


# ---------- the judge ----------


def _deepeval():
    """Import DeepEval only when an evaluation runs, with its telemetry off."""
    os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "1")
    from deepeval.metrics import AnswerRelevancyMetric, GEval
    from deepeval.models import DeepEvalBaseLLM
    from deepeval.test_case import LLMTestCase, SingleTurnParams
    return AnswerRelevancyMetric, GEval, DeepEvalBaseLLM, LLMTestCase, SingleTurnParams


def _judge_class(base: type):
    class Judge(base):
        """The judge model, called through our own OpenRouter client (IPv4, no data
        storage) so every call's real cost is recorded."""

        def __init__(self, llm: LLMClient, settings: LLMSettings, calls: list[LLMResponse]):
            self._llm, self._settings, self._calls = llm, settings, calls
            super().__init__(settings.model)

        def load_model(self):
            return self

        def generate(self, prompt: str, schema=None) -> str:
            response = self._llm.complete([ChatMessage("user", prompt)], self._settings,
                                          JUDGE_PURPOSE)
            self._calls.append(response)
            return response.text

        async def a_generate(self, prompt: str, schema=None) -> str:
            return self.generate(prompt, schema)

        def get_model_name(self) -> str:
            return self._settings.model

    return Judge


def _overall_reasoning(llm: LLMClient, judge: LLMSettings, calls: list[LLMResponse],
                       scores: dict[str, MetricScore]) -> str:
    """One short reasoning for the whole setup, written from the judged scores and the
    judge's own reasons (the plain Format check is not part of the judgement)."""
    lines = "\n".join(f"- {METRICS[key]} {scores[key].score:.2f}: {scores[key].reason}"
                      for key in JUDGED_METRICS)
    prompt = (
        "You judged the planned interview Questions for one test setup. These are the scores "
        f"(0 to 1) and your reasons:\n{lines}\n\n"
        "Write the overall reasoning for the whole setup: one sentence of at most 25 words "
        "that says what is good and what holds the score back. Do not repeat the numbers and "
        "do not go through the Questions one by one. Reply with the sentence only.")
    response = llm.complete([ChatMessage("user", prompt)], judge, JUDGE_PURPOSE)
    calls.append(response)
    return response.text.strip().strip('"')


# ---------- the run ----------


def _evaluate_case(case_setup: EvalSetup, technique: PromptTechnique, llm: LLMClient,
                   planning: LLMSettings, judge: LLMSettings, calls: list[LLMResponse]
                   ) -> CaseResult:
    AnswerRelevancy, GEval, base, LLMTestCase, Params = _deepeval()
    setup = case_setup.setup
    try:
        plan = plan_questions(setup, technique, case_setup.examples, llm, planning)
    except (QuestionPlanError, JSONOutputError) as error:
        failed = {key: MetricScore(0.0, False, "Not judged: the plan failed.") for key in METRICS}
        return CaseResult(case_setup.name, technique.value, [], failed, error=str(error))
    calls.append(plan.response)
    questions = [q.text for q in plan.questions]
    topics = [q.topic for q in plan.questions]
    distinct = len({q.lower() for q in questions}) == len(questions)
    scores = {"format": MetricScore(
        1.0 if distinct else 0.0, distinct,
        f"{len(questions)} Questions as requested, valid JSON"
        + ("" if distinct else ", but some repeat"))}

    # Most metrics read the plain Questions; the focus judge also sees each Question's topic.
    plain = LLMTestCase(input=_input_text(setup),
                        actual_output="\n".join(f"- {q}" for q in questions))
    with_topics = LLMTestCase(
        input=_input_text(setup),
        actual_output="\n".join(f"- [{t or 'no topic'}] {q}" for t, q in zip(topics, questions)))
    judge_calls: list[LLMResponse] = []  # this case's judge calls, to see which models judged
    model = _judge_class(base)(llm, judge, judge_calls)
    try:
        for key in JUDGED_METRICS:
            if key == "relevance":
                metric = AnswerRelevancy(threshold=THRESHOLD, model=model, include_reason=True,
                                         async_mode=False)
            else:
                metric = GEval(
                    name=METRICS[key], model=model, threshold=THRESHOLD, async_mode=False,
                    evaluation_params=[Params.INPUT, Params.ACTUAL_OUTPUT],
                    evaluation_steps=[s.strip() for s in CRITERIA.raw(f"criteria/{key}").splitlines()
                                      if s.strip()])
            metric.measure(with_topics if key == "focus" else plain, _show_indicator=False)
            scores[key] = MetricScore(round(float(metric.score), 3), bool(metric.success),
                                      metric.reason or "")
        summary = _overall_reasoning(llm, judge, judge_calls, scores)
    finally:
        calls.extend(judge_calls)
    log.info("Judged %s · %s: %s", technique.label, case_setup.name,
             ", ".join(f"{k} {s.score:.2f}" for k, s in scores.items()))
    return CaseResult(case_setup.name, technique.value, questions, scores, topics=topics,
                      summary=summary, planned_by=plan.response.model,
                      judged_by=list(dict.fromkeys(r.model for r in judge_calls)))


def run_question_planning_eval(llm: LLMClient, planning: LLMSettings, judge_model: str,
                               techniques: list[PromptTechnique],
                               on_progress: Progress = lambda _: None,
                               setups: list[EvalSetup] | None = None,
                               workers: int = 4) -> EvaluationRun:
    """Plan every setup with every technique and score the Questions. Setups of one
    technique run in parallel; cost is the real total of planning and judge calls."""
    setups = setups if setups is not None else load_setups()
    judge = LLMSettings(judge_model, temperature=0.0, max_tokens=1500)
    run = EvaluationRun(
        started_at=datetime.now().isoformat(timespec="seconds"),
        planning=asdict(planning), judge_model=judge_model,
        prompts={t.value: {"own_version": has_own_version(planner.PROMPTS, t),
                           "sha256": hashlib.sha256(
                               build_system_prompt(planner.PROMPTS, t).encode()).hexdigest()}
                 for t in techniques})
    log.info("Evaluation started: Question planning, %d technique(s) x %d setups, planner %s, "
             "judge %s", len(techniques), len(setups), planning.model, judge_model)
    calls: list[LLMResponse] = []
    for i, technique in enumerate(techniques, start=1):
        on_progress(f"Planning and judging with {technique.label} ({i}/{len(techniques)})")
        with ThreadPoolExecutor(max_workers=workers) as pool:
            run.cases += pool.map(
                lambda s, t=technique: _evaluate_case(s, t, llm, planning, judge, calls), setups)
    run.cost_usd = round(sum(c.cost_usd for c in calls), 6)
    log.info("Evaluation finished: %d cases, cost $%.4f", len(run.cases), run.cost_usd)
    return run


# ---------- cost estimate ----------

# Rough tokens per call, measured on the test setups: one plan and a few judge calls per case.
_PLAN_TOKENS, _JUDGE_TOKENS = (2_000, 2_500), (1_500, 200)


def estimate(planning_model: str, judge_model: str, techniques: int,
             setups: int | None = None) -> tuple[int, float | None]:
    """(cases, estimated USD); USD is None when a model has no fixed price."""
    cases = techniques * (setups if setups is not None else len(load_setups()))
    prices = {m.id: m for m in load_models()}
    plan, judge = prices.get(planning_model), prices.get(judge_model)
    if not plan or not judge or None in (plan.usd_per_1m_input, judge.usd_per_1m_input):
        return cases, None

    def cost(model, tokens: tuple[int, int]) -> float:
        return (tokens[0] * model.usd_per_1m_input + tokens[1] * model.usd_per_1m_output) / 1e6

    per_case = cost(plan, _PLAN_TOKENS) + JUDGE_CALLS_PER_CASE * cost(judge, _JUDGE_TOKENS)
    return cases, round(cases * per_case, 4)


# ---------- results ----------


def save_run(run: EvaluationRun, folder: Path = RESULTS_DIR) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    stamp = run.started_at.replace(":", "").replace("T", "-")
    path = folder / f"{stamp}-question-planning.json"
    path.write_text(json.dumps(asdict(run), indent=1) + "\n", encoding="utf-8")
    log.info("Evaluation saved to %s", path)
    return path


def load_runs(folder: Path = RESULTS_DIR) -> list[EvaluationRun]:
    """Saved runs, newest first."""
    runs = []
    for path in sorted(folder.glob("*-question-planning.json"), reverse=True):
        data = json.loads(path.read_text(encoding="utf-8"))
        cases = [CaseResult(**{**c, "scores": {k: MetricScore(**s)
                                               for k, s in c["scores"].items()}})
                 for c in data.pop("cases")]
        data.setdefault("metrics_version", 1)  # saved before runs recorded their metrics
        runs.append(EvaluationRun(**data, cases=cases))
    return runs
