from interview_practice.backend.features.evaluation.comparison import compare_runs
from interview_practice.backend.features.evaluation.question_planning_eval import (
    METRICS,
    CaseResult,
    EvaluationRun,
    MetricScore,
)


def case(technique: str, score: float | None) -> CaseResult:
    scores = {} if score is None else {k: MetricScore(score, score >= 0.7, "") for k in METRICS}
    return CaseResult("setup", technique, [], scores, error="" if scores else "failed")


def run(model: str, *cases: CaseResult) -> EvaluationRun:
    return EvaluationRun("2026-10-07T10:00", {"model": model}, "judge/model", {}, list(cases))


def test_the_best_model_and_technique_comes_first():
    rows = compare_runs([run("openai/gpt-5-nano", case("zero_shot", 0.6)),
                         run("anthropic/claude-haiku-4.5", case("chain_of_thought", 0.9))])
    assert [(r.model, r.technique) for r in rows] == [
        ("anthropic/claude-haiku-4.5", "chain_of_thought"), ("openai/gpt-5-nano", "zero_shot")]
    assert rows[0].overall == 0.9


def test_runs_with_the_same_model_and_technique_are_averaged_by_case():
    rows = compare_runs([run("m", case("zero_shot", 0.5)),
                         run("m", case("zero_shot", 1.0), case("zero_shot", 1.0))])
    assert len(rows) == 1 and rows[0].cases == 3
    assert abs(rows[0].scores["relevance"] - 2.5 / 3) < 1e-9


def test_cases_without_scores_are_left_out():
    rows = compare_runs([run("m", case("zero_shot", None), case("zero_shot", 0.8))])
    assert rows[0].cases == 1 and rows[0].overall == 0.8
    assert compare_runs([run("m", case("zero_shot", None))]) == []


def test_cases_scored_only_under_old_metric_names_are_left_out():
    old = CaseResult("setup", "zero_shot", [], {"retired_metric": MetricScore(0.9, True, "")})
    assert compare_runs([run("m", old)]) == []


def test_a_run_without_a_model_name_is_shown_as_unknown():
    no_model = EvaluationRun("2026-10-07T10:00", {}, "judge/model", {}, [case("zero_shot", 0.8)])
    assert compare_runs([no_model])[0].model == "unknown"
