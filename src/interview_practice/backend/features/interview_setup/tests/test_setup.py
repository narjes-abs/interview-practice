from interview_practice.backend.features.interview_setup.setup import InterviewerRole
from interview_practice.backend.features.interview_setup.title_variants.suggest import (
    keep_extensions,
)
from interview_practice.backend.tests.support import make_setup


def test_setup_requires_title_jd_and_cv():
    assert len(make_setup(job_title=" ", job_description="", cv="").problems()) == 3


def test_company_introduction_required_only_for_hr():
    assert make_setup(role=InterviewerRole.HR).problems() == [
        "Company Introduction (required for HR interviews) is required."
    ]
    assert make_setup(role=InterviewerRole.TECHNICAL).problems() == []


def test_setup_rejects_oversized_input():
    assert any("too long" in p for p in make_setup(cv="x" * 20_000).problems())


def test_question_count_must_be_in_range():
    assert make_setup(question_count=11).problems() == ["Question Count must be between 3 and 10."]


def test_title_variants_only_extend_the_candidates_words():
    kept = keep_extensions("iOS", ["iOS Engineer", "iOS Developer", "Mobile Engineer",
                                   "ios engineer", "iOS"])
    assert kept == ["iOS Engineer", "iOS Developer"]
