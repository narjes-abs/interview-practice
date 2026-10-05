"""Interview Report: Brief Report (no model call) and full Interview Report (Report Model)."""

from dataclasses import dataclass, field

INDICATORS = {
    "answer_quality": "Answer quality",
    "communication": "Communication",
    "fit_to_job_and_cv": "Fit to job & CV",
    "confidence": "Confidence",
}
SCORE_RANGE = (1, 5)
VERDICTS = ("Ready", "Almost", "Not yet")


@dataclass(frozen=True)
class BriefReport:
    answered: int
    total: int
    status: str
    reason: str = ""

    @property
    def headline(self) -> str:
        return f"{self.answered} of {self.total} Questions answered"


@dataclass(frozen=True)
class InterviewReport:
    verdict: str
    overall_score: int
    indicator_scores: dict[str, int]
    summary: str
    strengths: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    study_plan: list[str] = field(default_factory=list)
    cost_usd: float = 0.0
    model: str = ""
