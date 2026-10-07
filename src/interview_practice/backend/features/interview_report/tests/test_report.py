import json

from interview_practice.backend.features.interview.model import Interview, PlannedQuestion
from interview_practice.backend.features.interview_report.generator import full_report
from interview_practice.backend.shared.llm.client import LLMSettings
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.tests.support import make_setup


def _report(reply: str):
    """The full report for an Interview, written by a model that always answers `reply`."""
    interview = Interview(make_setup(), [PlannedQuestion("Q?")])
    llm = DemoLLMClient({"report": lambda messages: reply})
    return full_report(interview, llm, LLMSettings("x"))


def test_scores_are_clamped_and_unknown_verdict_is_not_yet():
    report = _report(json.dumps({"verdict": "Amazing", "overall_score": 150,
                                 "indicator_scores": {"answer_quality": 9}}))
    assert report.verdict == "Not yet"
    assert report.overall_score == 100
    assert report.indicator_scores == {"answer_quality": 5, "communication": 1,
                                       "fit_to_job_and_cv": 1, "confidence": 1}


def test_an_infinite_score_falls_back_to_the_default_instead_of_crashing():
    report = _report('{"overall_score": Infinity, "indicator_scores": {"confidence": Infinity}}')
    assert report.overall_score == 0 and report.indicator_scores["confidence"] == 1
