import json

from interview_practice.backend.features.interview_report.generator import full_report
from interview_practice.backend.shared.llm.client import LLMResponse, LLMSettings
from interview_practice.backend.tests.support import demo_service, make_setup


class WildModel:
    def complete(self, messages, settings, purpose):
        if purpose != "report":
            raise AssertionError(purpose)
        return LLMResponse(json.dumps({"verdict": "Amazing", "overall_score": 150,
                                       "indicator_scores": {"answer_quality": 9}}), "wild")


def test_scores_are_clamped_and_unknown_verdict_is_not_yet(tmp_path):
    from interview_practice.backend.features.interview.model import Interview, PlannedQuestion
    interview = Interview(make_setup(), [PlannedQuestion("Q?")])
    report = full_report(interview, WildModel(), LLMSettings("x"))
    assert report.verdict == "Not yet"
    assert report.overall_score == 100
    assert report.indicator_scores == {"answer_quality": 5, "communication": 1,
                                       "fit_to_job_and_cv": 1, "confidence": 1}
