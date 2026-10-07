"""Composition root: builds a PracticeService from the Developer Settings and API key."""

from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.features.developer_settings.steps import STEPS
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.writer import (
    InlineRunner,
    ReportWriter,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.practice_service import PracticeService
from interview_practice.backend.shared.llm.client import LLMClient
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.shared.llm.openrouter import OpenRouterClient

DEMO_REPLIES = {definition.purpose: definition.demo_reply for definition in STEPS.values()}


def build_service(api_key: str | None, settings: DeveloperSettings,
                  llm: LLMClient | None = None,
                  bank: QuestionBank | None = None,
                  history: InterviewHistory | None = None,
                  report_writer: ReportWriter | None = None) -> PracticeService:
    """Real OpenRouter models with a key, the scripted demo without one, or any
    injected `llm` (tests).

    Reports are written by `report_writer`. The app passes one shared writer (on a thread) so
    a job outlives the page; without one, the report is written inline, as tests want."""
    demo = llm is None and not api_key
    client = llm or (DemoLLMClient(DEMO_REPLIES) if demo else OpenRouterClient(api_key))
    return PracticeService(client, settings, bank or QuestionBank(), history or InterviewHistory(),
                           demo_mode=demo,
                           report_writer=report_writer or ReportWriter(InlineRunner()))
