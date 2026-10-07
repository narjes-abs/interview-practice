"""DeepEval for Question planning, run with a fake model (no cost, no network)."""

import dataclasses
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
    CRITERIA,
    DEFAULT_EVALUATED_TECHNIQUES,
    DEFAULT_JUDGE,
    JUDGE_CALLS_PER_CASE,
    JUDGE_PURPOSE,
    METRICS,
    METRICS_VERSION,
    estimate,
    load_runs,
    load_setups,
    run_question_planning_eval,
    save_run,
    select_setups,
)
from interview_practice.backend.shared.llm.client import LLMResponse, LLMSettings
from interview_practice.backend.shared.llm.model_catalog import load_models
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

ROLE_FIT_STEP = "Check the kind of Questions matches the role"
FOCUS_STEP = "tests only the topic named in its brackets"


class FakeLLM:
    """Plans `count` Questions, each with a topic. The judge gives 6/10 for role fit and
    8/10 for the other G-Eval metrics, and finds 4 of 5 statements relevant."""

    def __init__(self, count: int | None = None):
        self.count, self.judge_calls, self.judge_prompts = count, 0, []
        self._lock = threading.Lock()

    def complete(self, messages, settings, purpose):
        prompt = messages[-1].content
        if purpose == JUDGE_PURPOSE:
            with self._lock:
                self.judge_calls += 1
                self.judge_prompts.append(prompt)
            return LLMResponse(self._judge_reply(prompt), settings.model, cost_usd=0.001)
        wanted = self.count or int(re.search(r"exactly (\d+)", prompt).group(1))
        questions = [{"topic": f"Topic {i}", "text": f"Question {i} about Swift?",
                      "kind": "technical", "anonymised": ""} for i in range(wanted)]
        return LLMResponse(json.dumps({"questions": questions}), settings.model, cost_usd=0.002)

    @staticmethod
    def _judge_reply(prompt: str) -> str:
        if "overall reasoning for the whole setup" in prompt:
            return "Specific questions, each on one topic."
        if "breakdown and generate a list of statements" in prompt:  # DeepEval relevancy
            return json.dumps({"statements": [f"Statement {i}" for i in range(5)]})
        if "determine whether each statement is relevant" in prompt:
            return json.dumps({"verdicts": [{"verdict": "yes"}] * 4
                               + [{"verdict": "no", "reason": "off topic"}]})
        if "Answer Relevancy Score" in prompt:
            return json.dumps({"reason": "judged relevancy"})
        score = 6 if ROLE_FIT_STEP in prompt else 8  # G-Eval
        return json.dumps({"score": score, "reason": f"judged {score}"})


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
        assert case.scores["relevance"].reason == "judged relevancy"
        assert case.scores["question_quality"].score == pytest.approx(0.8)
        assert case.scores["focus"].score == pytest.approx(0.8)
        assert case.scores["focus"].reason == "judged 8"


def test_the_judge_is_called_as_often_as_the_metrics_need():
    """DeepEval's relevancy takes 3 calls (statements, verdicts, reason); each G-Eval takes 1;
    one more call writes the overall reasoning for the setup."""
    llm = FakeLLM()
    run, _ = _run(llm)
    assert JUDGE_CALLS_PER_CASE == 3 + 1 + 1 + 1 + 1  # + one overall reasoning
    assert llm.judge_calls == len(run.cases) * JUDGE_CALLS_PER_CASE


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
    assert summary["zero_shot"]["focus"] == (pytest.approx(0.8), 1.0)


def test_the_run_records_what_produced_the_scores():
    run, steps = _run(FakeLLM())
    assert run.judge_model == DEFAULT_JUDGE
    assert run.planning["model"] == DeveloperSettings().for_step(Step.QUESTIONS).model
    assert set(run.prompts) == {"zero_shot", "few_shot"}
    assert all(len(p["sha256"]) == 64 for p in run.prompts.values())
    assert run.prompts["few_shot"]["own_version"] is True  # planning keeps its own few-shot
    assert run.cost_usd == pytest.approx(2 * 0.002 + 2 * JUDGE_CALLS_PER_CASE * 0.001)
    assert run.metrics_version == METRICS_VERSION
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


def test_each_case_keeps_the_topics_the_planner_named():
    run, _ = _run(FakeLLM())
    assert run.cases[0].topics == ["Topic 0", "Topic 1", "Topic 2"]


def test_only_the_focus_judge_sees_the_topics():
    llm = FakeLLM()
    _run(llm)
    focus = [p for p in llm.judge_prompts if FOCUS_STEP in p]
    others = [p for p in llm.judge_prompts if FOCUS_STEP not in p]
    assert focus and all("[Topic 0] Question 0" in p for p in focus)
    assert others and not any("Topic 0" in p for p in others)


@pytest.mark.parametrize("key", ["role_fit", "question_quality", "focus"])
def test_every_g_eval_criteria_asks_for_one_short_overall_reason(key):
    last_step = CRITERIA.raw(f"criteria/{key}").strip().splitlines()[-1]
    assert "one or two short sentences" in last_step
    assert "one by one" in last_step


def test_a_run_saved_before_the_focus_metric_loads_and_is_marked_old(tmp_path):
    scores = {k: {"score": 0.9, "passed": True, "reason": "r"}
              for k in ("relevance", "role_fit", "question_quality", "format")}
    old = {"started_at": "2026-10-06T16:43:42", "planning": {"model": "m"}, "judge_model": "j",
           "prompts": {}, "cost_usd": 0.1, "threshold": 0.7, "step": "Question planning",
           "cases": [{"setup": "s", "technique": "zero_shot", "questions": ["Q?"],
                      "scores": scores, "error": ""}]}
    (tmp_path / "2026-10-06-164342-question-planning.json").write_text(json.dumps(old))
    [run] = load_runs(tmp_path)
    assert run.metrics_version == 1 != METRICS_VERSION
    assert run.cases[0].topics == []
    assert run.summary()["zero_shot"]["relevance"] == (pytest.approx(0.9), 1.0)
    assert "focus" not in run.summary()["zero_shot"]


def test_each_case_gets_one_short_overall_reasoning_from_the_scores_and_reasons():
    llm = FakeLLM()
    run, _ = _run(llm)
    assert all(case.summary == "Specific questions, each on one topic." for case in run.cases)
    summary_prompts = [p for p in llm.judge_prompts if "overall reasoning for the whole setup" in p]
    assert len(summary_prompts) == len(run.cases)
    prompt = summary_prompts[0]
    assert "Relevance to job & CV 0.80" in prompt and "judged relevancy" in prompt
    assert "Role & difficulty fit 0.60" in prompt and "judged 6" in prompt
    assert "Single-topic focus 0.80" in prompt
    assert "Format" not in prompt  # the plain check is not part of the judgement
    assert "at most 25 words" in prompt


def test_a_failed_plan_has_no_overall_reasoning_and_no_judge_call():
    llm = FakeLLM(count=1)
    run, _ = _run(llm)
    assert llm.judge_calls == 0
    assert all(case.summary == "" for case in run.cases)


def test_a_run_saved_before_the_overall_reasoning_still_loads(tmp_path):
    run, _ = _run(FakeLLM())
    path = save_run(run, tmp_path)
    data = json.loads(path.read_text())
    for case in data["cases"]:
        del case["summary"]
    path.write_text(json.dumps(data))
    [loaded] = load_runs(tmp_path)
    assert all(case.summary == "" for case in loaded.cases)


def test_select_setups_returns_the_chosen_ones_in_their_usual_order():
    names = [s.name for s in load_setups()]
    chosen = select_setups([names[2], names[0]])
    assert [s.name for s in chosen] == [names[0], names[2]]


def test_select_setups_needs_at_least_one_known_setup():
    with pytest.raises(ValueError, match="at least 1"):
        select_setups([])
    with pytest.raises(ValueError, match="Unknown test setup"):
        select_setups(["Not a setup"])


class RoutedLLM(FakeLLM):
    """Like FakeLLM, but a router (Jev Router) answers planning calls with another model."""

    def complete(self, messages, settings, purpose):
        response = super().complete(messages, settings, purpose)
        if purpose != JUDGE_PURPOSE and settings.model == "typesafe/jev-router":
            return dataclasses.replace(response, model="deepseek/deepseek-v4.1-flash",
                                       provider="Together")
        return response


def test_the_run_records_which_model_a_router_picked_for_each_case():
    run = run_question_planning_eval(
        RoutedLLM(), LLMSettings("typesafe/jev-router"), DEFAULT_JUDGE,
        [PromptTechnique.ZERO_SHOT], setups=load_setups()[:2])
    assert [c.planned_by for c in run.cases] == ["deepseek/deepseek-v4.1-flash"] * 2
    assert run.planners_used == ["deepseek/deepseek-v4.1-flash"]
    assert all(c.judged_by == [DEFAULT_JUDGE] for c in run.cases)
    assert run.judges_used == [DEFAULT_JUDGE]


def test_a_saved_run_loads_back_with_the_models_that_answered(tmp_path):
    run, _ = _run(FakeLLM())
    [loaded] = load_runs(save_run(run, tmp_path).parent)
    assert loaded.planners_used == run.planners_used != []
    assert loaded.judges_used == [DEFAULT_JUDGE]
