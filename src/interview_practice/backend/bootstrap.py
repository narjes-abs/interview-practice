"""Composition root: builds a PracticeService from the Developer Settings and API key."""

from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.features.interview.interviewer import demo as interviewer_demo
from interview_practice.backend.features.interview.interviewer.turn import (
    PURPOSE as INTERVIEWER,
)
from interview_practice.backend.features.interview.question_planning import (
    demo as planning_demo,
)
from interview_practice.backend.features.interview.question_planning.planner import (
    PURPOSE as QUESTION_PLANNING,
)
from interview_practice.backend.features.interview_report import demo as report_demo
from interview_practice.backend.features.interview_report.generator import PURPOSE as REPORT
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_setup.title_variants import (
    demo as title_variants_demo,
)
from interview_practice.backend.features.interview_setup.title_variants.suggest import (
    PURPOSE as TITLE_VARIANTS,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.features.safe_guard import demo as safe_guard_demo
from interview_practice.backend.features.safe_guard.guard import PURPOSE as SAFE_GUARD
from interview_practice.backend.practice_service import PracticeService
from interview_practice.backend.shared.llm.client import LLMClient
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.shared.llm.openrouter import OpenRouterClient

DEMO_REPLIES = {
    SAFE_GUARD: safe_guard_demo.reply,
    TITLE_VARIANTS: title_variants_demo.reply,
    QUESTION_PLANNING: planning_demo.reply,
    INTERVIEWER: interviewer_demo.reply,
    REPORT: report_demo.reply,
}


def build_service(api_key: str | None, settings: DeveloperSettings,
                  llm: LLMClient | None = None,
                  bank: QuestionBank | None = None,
                  history: InterviewHistory | None = None) -> PracticeService:
    """Real OpenRouter models with a key, the scripted demo without one, or any
    injected `llm` (tests)."""
    demo = llm is None and not api_key
    client = llm or (DemoLLMClient(DEMO_REPLIES) if demo else OpenRouterClient(api_key))
    return PracticeService(client, settings, bank or QuestionBank(), history or InterviewHistory(),
                           demo_mode=demo)
