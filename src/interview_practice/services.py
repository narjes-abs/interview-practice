"""Dependency wiring: builds the services each page needs from the Developer Settings.

Pages ask for `Services` and never construct clients themselves, so tests and the
demo mode can swap in a different `LLMClient`.
"""

from dataclasses import dataclass

from interview_practice.core.demo_llm import DemoLLMClient
from interview_practice.core.guard import InputGuard
from interview_practice.core.llm import LLMClient, OpenRouterClient
from interview_practice.core.prompts import PromptLibrary
from interview_practice.core.resources import PROJECT_ROOT
from interview_practice.features.developer_settings.model import DeveloperSettings, Step
from interview_practice.features.interview.engine import InterviewEngine
from interview_practice.features.question_bank.store import QuestionBank


@dataclass
class Services:
    llm: LLMClient
    prompts: PromptLibrary
    bank: QuestionBank
    settings: DeveloperSettings
    demo_mode: bool

    @property
    def guard(self) -> InputGuard:
        return InputGuard(self.llm, self.settings.for_step(Step.GUARD), self.prompts,
                          use_llm=self.settings.use_llm_guard)

    @property
    def engine(self) -> InterviewEngine:
        return InterviewEngine(self.llm, self.settings.for_step(Step.INTERVIEWER),
                               self.prompts, self.guard)


def build_services(api_key: str | None, settings: DeveloperSettings,
                   llm: LLMClient | None = None) -> Services:
    demo = llm is None and not api_key
    client = llm or (DemoLLMClient() if demo else OpenRouterClient(api_key))
    return Services(
        llm=client,
        prompts=PromptLibrary(),
        bank=QuestionBank(PROJECT_ROOT / "data" / "question_bank"),
        settings=settings,
        demo_mode=demo,
    )
