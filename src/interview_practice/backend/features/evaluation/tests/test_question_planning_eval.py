"""DeepEval for Question planning, run with a fake model (no cost, no network)."""

import json
import os
import re
import threading

import pytest

from interview_practice.backend.features.developer_settings.settings import (
    DeveloperSettings,
    Step,
)
from interview_practice.backend.features.evaluation.question_planning_eval import (
    DEFAULT_EVALUATED_TECHNIQUES,
    DEFAULT_JUDGE,
    JUDGE_PURPOSE,
    METRICS,
    estimate,
    load_runs,
    load_setups,
    run_question_planning_eval,
    save_run,
)
from interview_practice.backend.shared.llm.client import LLMResponse
from interview_practice.backend.shared.llm.model_catalog import load_models
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

ROLE_FIT_STEP = "Check the kind of Questions matches the role"


class FakeLLM:
    """Plans `count` Questions; the judge gives 6/10 for role fit and 8/10 otherwise."""

    def __init__(self, count: int | None = None):
        self.count, self.judge_calls = count, 0
        self._lock = threading.Lock()

    def complete(self, messages, settings, purpose):
        prompt = messages[-1].content
        if purpose == JUDGE_PURPOSE:
            with self._lock:
                self.judge_calls += 1
            score = 6 if ROLE_FIT_STEP in prompt else 8
            return LLMResponse(json.dumps({"score": score, "reason": f"judged {score}"}),
                               settings.model, cost_usd=0.001)
        wanted = self.count or int(re.search(r"exactly (\d+)", prompt).group(1))
        questions = [{"text": f"Question {i} about Swift?", "kind": "technical",
                      "anonymised": ""} for i in range(wanted)]
        return LLMResponse(json.dumps({"questions": questions}), settings.model, cost_usd=0.002)


def _run(llm, techniques=(PromptTechnique.ZERO_SHOT, PromptTechnique.FEW_SHOT), setups=1):
    steps: list[str] = []
    run = run_question_planning_eval(
        llm, DeveloperSettings().for_step(Step.QUESTIONS), DEFAULT_JUDGE, list(techniques),
        on_progress=steps.append, setups=load_setups()[:setups])
    return run, steps


def test_every_case_gets_every_metric():
    run, _ = _run(FakeLLM())
    assert len(run.cases) == 2
    for case in run.cases:
        assert set(case.scores) == set(METRICS)
        assert case.scores["relevance"].score == pytest.approx(0.8)
        assert case.scores["relevance"].passed
        assert case.scores["role_fit"].score == pytest.approx(0.6)
        assert not case.scores["role_fit"].passed
        assert case.scores["format"].score == 1.0
        assert case.scores["relevance"].reason == "judged 8"


def test_the_judge_is_called_once_per_judged_metric_and_case():
    llm = FakeLLM()
    run, _ = _run(llm)
    judged = [m for m in METRICS if m != "format"]
    assert llm.judge_calls == len(run.cases) * len(judged)


def test_too_few_questions_fails_format_and_skips_the_judge():
    llm = FakeLLM(count=1)
    run, _ = _run(llm)
    assert llm.judge_calls == 0
    for case in run.cases:
        assert case.error
        assert case.scores["format"].score == 0.0
        assert not case.scores["format"].passed


def test_summary_averages_scores_and_pass_rates_per_technique():
    run, _ = _run(FakeLLM())
    summary = run.summary()
    assert set(summary) == {"zero_shot", "few_shot"}
    assert summary["zero_shot"]["relevance"] == (pytest.approx(0.8), 1.0)
    assert summary["zero_shot"]["role_fit"] == (pytest.approx(0.6), 0.0)


def test_the_run_records_what_produced_the_scores():
    run, steps = _run(FakeLLM())
    assert run.judge_model == DEFAULT_JUDGE
    assert run.planning["model"] == DeveloperSettings().for_step(Step.QUESTIONS).model
    assert set(run.prompts) == {"zero_shot", "few_shot"}
    assert all(len(p["sha256"]) == 64 for p in run.prompts.values())
    assert run.prompts["few_shot"]["own_version"] is True  # planning keeps its own few-shot
    assert run.cost_usd == pytest.approx(2 * 0.002 + 2 * 3 * 0.001)  # plans + judge calls
    assert steps[0].startswith("Planning") and len(steps) == 2


def test_a_saved_run_loads_back(tmp_path):
    run, _ = _run(FakeLLM())
    path = save_run(run, tmp_path)
    assert path.parent == tmp_path and path.suffix == ".json"
    [loaded] = load_runs(tmp_path)
    assert loaded.summary() == run.summary()
    assert loaded.cases[0].scores["role_fit"].reason == "judged 6"


def test_default_judge_is_an_available_model_from_another_family():
    assert DEFAULT_JUDGE in {m.id for m in load_models()}
    planner = DeveloperSettings().for_step(Step.QUESTIONS).model
    assert DEFAULT_JUDGE.split("/")[0] != planner.split("/")[0]


def test_deepeval_telemetry_is_switched_off():
    _run(FakeLLM())
    assert os.environ.get("DEEPEVAL_TELEMETRY_OPT_OUT") == "1"


def test_the_estimate_counts_cases_and_prices_them():
    cases, usd = estimate("openai/gpt-5-nano", DEFAULT_JUDGE, techniques=5)
    assert cases == 5 * len(load_setups())
    assert 0.05 < usd < 1.0  # a few dimes, not dollars


def test_the_estimate_has_no_price_for_a_router_with_varying_prices():
    _, usd = estimate("typesafe/jev-router", DEFAULT_JUDGE, techniques=1)
    assert usd is None


def test_the_default_techniques_to_compare_are_the_three_prompted_ones():
    assert DEFAULT_EVALUATED_TECHNIQUES == [
        PromptTechnique.CHAIN_OF_THOUGHT, PromptTechnique.ROLE_PROMPTING,
        PromptTechnique.SELF_CRITIQUE]
    assert PromptTechnique.ZERO_SHOT not in DEFAULT_EVALUATED_TECHNIQUES
    assert PromptTechnique.FEW_SHOT not in DEFAULT_EVALUATED_TECHNIQUES
