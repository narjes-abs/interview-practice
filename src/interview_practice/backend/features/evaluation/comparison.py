"""Which model and prompt technique did best for a step, across all its saved runs."""

from dataclasses import dataclass

from interview_practice.backend.features.evaluation.question_planning_eval import (
    METRICS,
    CaseResult,
    EvaluationRun,
)


@dataclass(frozen=True)
class Comparison:
    model: str
    technique: str
    cases: int
    scores: dict[str, float]  # metric key -> average score, 0 to 1
    overall: float  # the average of the metric averages


def compare_runs(runs: list[EvaluationRun]) -> list[Comparison]:
    """One row per model and technique over every scored case of every run (runs with the
    same model and technique count together), best overall first."""
    groups: dict[tuple[str, str], list[CaseResult]] = {}
    for run in runs:
        for case in run.cases:
            if any(key in case.scores for key in METRICS):  # scored under current metrics
                model = run.planning.get("model", "unknown")
                groups.setdefault((model, case.technique), []).append(case)
    rows = []
    for (model, technique), cases in groups.items():
        scores = {}
        for key in METRICS:
            values = [c.scores[key].score for c in cases if key in c.scores]
            if values:
                scores[key] = sum(values) / len(values)
        rows.append(Comparison(model, technique, len(cases), scores,
                               sum(scores.values()) / len(scores)))
    return sorted(rows, key=lambda row: row.overall, reverse=True)
