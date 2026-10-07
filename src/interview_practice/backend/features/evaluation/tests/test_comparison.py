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
    assert rows[0].cases == 1 and abs(rows[0].overall - 0.8) < 1e-9
    assert compare_runs([run("m", case("zero_shot", None))]) == []


def test_cases_scored_only_under_old_metric_names_are_left_out():
    old = CaseResult("setup", "zero_shot", [], {"retired_metric": MetricScore(0.9, True, "")})
    assert compare_runs([run("m", old)]) == []


def test_a_run_without_a_model_name_is_shown_as_unknown():
    no_model = EvaluationRun("2026-10-07T10:00", {}, "judge/model", {}, [case("zero_shot", 0.8)])
    assert compare_runs([no_model])[0].model == "unknown"


def judged_case(technique: str, relevance: float, role_fit: float, quality: float,
                format_score: float = 1.0) -> CaseResult:
    values = {"relevance": relevance, "role_fit": role_fit, "question_quality": quality,
              "format": format_score}
    return CaseResult("setup", technique, [],
                      {k: MetricScore(v, v >= 0.7, "") for k, v in values.items()})


def test_the_overall_score_is_the_average_of_the_three_g_eval_metrics_only():
    rows = compare_runs([run("m", judged_case("zero_shot", 0.9, 0.6, 0.9, format_score=0.0))])
    assert abs(rows[0].overall - 0.8) < 1e-9
    assert rows[0].scores["format"] == 0.0  # still reported, just not part of the overall


def test_the_pass_rate_is_the_share_of_cases_that_pass_every_g_eval_metric():
    rows = compare_runs([run("m", judged_case("zero_shot", 0.9, 0.9, 0.9),
                             judged_case("zero_shot", 0.9, 0.5, 0.9))])
    assert rows[0].pass_rate == 0.5


def test_runs_made_with_older_metrics_are_not_compared():
    old = run("m", case("zero_shot", 0.9))
    old.metrics_version = 1
    assert compare_runs([old]) == []
