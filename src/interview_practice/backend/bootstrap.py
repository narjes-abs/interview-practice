"""Composition root: builds a PracticeService from the Developer Settings and API key."""

from typing import NamedTuple

from interview_practice.backend.features.developer_settings.settings import (
    DeveloperSettings,
    SettingsFile,
)
from interview_practice.backend.features.developer_settings.steps import STEPS
from interview_practice.backend.features.developer_settings.tools import DeveloperTools
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.writing.writer import (
    InlineRunner,
    ReportWriter,
    ThreadRunner,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.practice_service import PracticeService
from interview_practice.backend.shared.llm.client import LLMClient
from interview_practice.backend.shared.llm.demo import DemoLLMClient
from interview_practice.backend.shared.llm.openrouter import OpenRouterClient

DEMO_REPLIES = {definition.purpose: definition.demo_reply for definition in STEPS.values()}


class SharedResources(NamedTuple):
    """What every session of the app shares: one report writer (its jobs outlive a page), the
    Interview History and Question Bank (each file has one lock), and one Developer Settings
    with its file, so every browser tab uses and shows the same choices."""

    report_writer: ReportWriter
    history: InterviewHistory
    bank: QuestionBank
    settings_file: SettingsFile
    settings: DeveloperSettings


def create_shared() -> SharedResources:
    """Make the app's shared resources once; reports are written on a thread."""
    settings_file = SettingsFile()
    return SharedResources(ReportWriter(ThreadRunner()), InterviewHistory(), QuestionBank(),
                           settings_file, settings_file.load())


def build_service(api_key: str | None, settings: DeveloperSettings,
                  llm: LLMClient | None = None,
                  bank: QuestionBank | None = None,
                  history: InterviewHistory | None = None,
                  report_writer: ReportWriter | None = None) -> PracticeService:
    """Real OpenRouter models with a key, the scripted demo without one, or any
    injected `llm` (tests).

    The app passes its `SharedResources`. Without them (tests), the bank and history are the
    default files or the ones given, and a report is written inline, so it is ready at once."""
    return PracticeService(_client(api_key, llm), settings, bank or QuestionBank(),
                           history or InterviewHistory(),
                           report_writer or ReportWriter(InlineRunner()))


def build_developer_tools(api_key: str | None, settings: DeveloperSettings,
                          llm: LLMClient | None = None) -> DeveloperTools:
    """The Developer Settings page's tools, on the same models as `build_service`."""
    return DeveloperTools(_client(api_key, llm), settings, demo_mode=_is_demo(api_key, llm))


def _is_demo(api_key: str | None, llm: LLMClient | None) -> bool:
    return llm is None and not api_key


def _client(api_key: str | None, llm: LLMClient | None) -> LLMClient:
    """The injected `llm`, else OpenRouter with a key, else the scripted demo."""
    if llm is not None:
        return llm
    return DemoLLMClient(DEMO_REPLIES) if _is_demo(api_key, llm) else OpenRouterClient(api_key)
