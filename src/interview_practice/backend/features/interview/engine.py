"""Runs an Interview: opening, one Interviewer turn per Answer, and the ending rules."""

from dataclasses import dataclass

from interview_practice.backend.features.interview.interviewer import turn
from interview_practice.backend.features.interview.model import (
    Interview,
    InterviewStatus,
    PlannedQuestion,
    Speaker,
    Turn,
)
from interview_practice.backend.features.interview.rules import (
    Action,
    allowed_actions,
    resolve_action,
)
from interview_practice.backend.features.interview_setup.setup import InputLimits, InterviewSetup
from interview_practice.backend.features.safe_guard.guard import SafeGuard
from interview_practice.backend.shared.llm.client import LLMClient, LLMSettings
from interview_practice.backend.shared.prompting.techniques import PromptTechnique


@dataclass(frozen=True)
class TurnOutcome:
    accepted: bool
    message: str = ""


class InterviewEngine:
    def __init__(self, llm: LLMClient, settings: LLMSettings, guard: SafeGuard,
                 limits: InputLimits = InputLimits(),
                 technique: PromptTechnique = PromptTechnique.ZERO_SHOT, llm_guard: bool = True):
        self._llm, self._settings, self._guard, self._limits = llm, settings, guard, limits
        self._technique, self._llm_guard = technique, llm_guard

    def start(self, setup: InterviewSetup, questions: list[PlannedQuestion]) -> Interview:
        interview = Interview(setup=setup, questions=questions)
        self._say(interview, f"{turn.opening(interview)}\n\n{questions[0].text}")
        return interview

    def answer(self, interview: Interview, text: str) -> TurnOutcome:
        if interview.is_over:
            return TurnOutcome(False, "This Interview has already ended.")
        text = text.strip()
        if not text:
            return TurnOutcome(False, "Please type an Answer first.")
        check = self._guard.check_answer(text, self._limits.answer_chars, self._llm_guard)
        if check.response:
            interview.usage.record("safe_guard", check.response)
        if not check.allowed:
            return TurnOutcome(False, check.reason)

        interview.turns.append(Turn(Speaker.CANDIDATE, text, interview.current_index,
                                    is_follow_up=interview.follow_up_used))
        interview.answered.add(interview.current_index)

        friendliness = interview.setup.friendliness
        allowed = allowed_actions(friendliness, interview.follow_up_used)
        proposal = turn.propose(interview, allowed, self._llm, self._settings, self._technique)
        interview.usage.record("interviewer", proposal.response)
        if proposal.poor:
            interview.poor_answers += 1
        action = resolve_action(proposal.action, friendliness, interview.follow_up_used,
                                interview.poor_answers)
        self._apply(interview, action, proposal.reaction, proposal.end_reason)
        return TurnOutcome(True)

    def abandon(self, interview: Interview) -> None:
        if not interview.is_over:
            interview.status = InterviewStatus.ABANDONED

    def _apply(self, interview: Interview, action: Action, reaction: str, end_reason: str) -> None:
        if action is Action.END:
            interview.status = InterviewStatus.ENDED_BY_INTERVIEWER
            interview.end_reason = end_reason or reaction
            self._say(interview, reaction or interview.end_reason)
        elif action in (Action.FOLLOW_UP, Action.HINT):
            interview.follow_up_used = True
            self._say(interview, reaction, follow_up=action is Action.FOLLOW_UP,
                      hint=action is Action.HINT)
        elif interview.is_last_question:
            interview.status = InterviewStatus.FINISHED
            self._say(interview, reaction or "Thank you, that was the last Question.")
        else:
            interview.current_index += 1
            interview.follow_up_used = False
            next_question = interview.questions[interview.current_index].text
            self._say(interview, f"{reaction}\n\n{next_question}".strip())

    @staticmethod
    def _say(interview: Interview, text: str, follow_up: bool = False, hint: bool = False) -> None:
        interview.turns.append(Turn(Speaker.INTERVIEWER, text, interview.current_index,
                                    is_follow_up=follow_up, is_hint=hint))
