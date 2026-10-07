"""Helpers shared by backend tests."""

from pathlib import Path

from interview_practice.backend.bootstrap import DEMO_REPLIES, build_service
from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_setup.setup import (
    Friendliness,
    InterviewerRole,
    InterviewSetup,
    QuestionDifficulty,
    SeniorityLevel,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.practice_service import PracticeService
from interview_practice.backend.shared.llm.demo import DemoLLMClient

GOOD = "In my last project I led the migration to SwiftUI and cut crash rates by thirty percent."
POOR = "idk"


def make_setup(**overrides) -> InterviewSetup:
    values = dict(
        job_title="iOS", seniority=SeniorityLevel.MID, difficulty=QuestionDifficulty.MEDIUM,
        role=InterviewerRole.TECHNICAL, friendliness=Friendliness.NEUTRAL, question_count=3,
        job_description="We build a banking app in Swift.", cv="Five years of iOS work.",
    )
    values.update(overrides)
    return InterviewSetup(**values)


def demo_service(root: Path, replies: dict | None = None,
                 settings: DeveloperSettings | None = None, llm=None,
                 report_writer=None) -> PracticeService:
    """A service whose Question Bank and Interview History write to `root`. The scripted demo
    answers, except where `replies` (by step purpose) replace a step's reply; `llm` replaces the
    whole model; the report is written inline unless a `report_writer` is given."""
    client = llm or DemoLLMClient({**DEMO_REPLIES, **(replies or {})})
    return build_service(None, settings or DeveloperSettings(), llm=client,
                         bank=QuestionBank(root), history=InterviewHistory(root),
                         report_writer=report_writer)
