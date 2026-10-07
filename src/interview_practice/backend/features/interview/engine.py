"""Runs an Interview: opening, one Interviewer turn per Answer, and the ending rules."""

from dataclasses import dataclass

from interview_practice.backend.features.developer_settings.settings import StepConfig
from interview_practice.backend.features.interview.interviewer import turn
from interview_practice.backend.features.interview.model import (
    Interview,
    PlannedQuestion,
    Speaker,
    Turn,
)
from interview_practice.backend.features.interview.rules import Action
from interview_practice.backend.features.interview_setup.setup import InputLimits, InterviewSetup
from interview_practice.backend.features.safe_guard import guard as safe_guard
from interview_practice.backend.features.safe_guard.guard import SafeGuard
from interview_practice.backend.shared.llm.client import LLMClient


@dataclass(frozen=True)
class TurnOutcome:
    accepted: bool
    message: str = ""


class InterviewEngine:
    def __init__(self, llm: LLMClient, config: StepConfig, guard: SafeGuard,
                 limits: InputLimits = InputLimits()):
        """`config` is the Interviewer step's model settings and technique."""
        self._llm, self._config, self._guard, self._limits = llm, config, guard, limits

    def start(self, setup: InterviewSetup, questions: list[PlannedQuestion]) -> Interview:
        interview = Interview(setup=setup, questions=questions)
        self._say(interview, f"{turn.opening(interview)}\n\n{_asked(interview, 0)}")
        return interview

    def answer(self, interview: Interview, text: str) -> TurnOutcome:
        if interview.is_over:
            return TurnOutcome(False, "This Interview has already ended.")
        text = text.strip()
        if not text:
            return TurnOutcome(False, "Please type an Answer first.")
        check = self._guard.check_answer(text, self._limits.answer_chars)
        if check.response:
            interview.usage.record(safe_guard.PURPOSE, check.response)
        if not check.allowed:
            return TurnOutcome(False, check.reason)

        interview.record_answer(text)
        try:
            proposal = turn.propose(interview, interview.allowed_actions(), self._llm,
                                    self._config.llm, self._config.technique)
        except turn.UnreadableReply as unreadable:
            interview.usage.record(turn.PURPOSE, unreadable.response)
            interview.turns.pop()  # the Answer was not taken; the Candidate sends it again
            raise
        interview.usage.record(turn.PURPOSE, proposal.response)
        action = interview.take(proposal.action, proposal.poor)
        # A reaction written for an action the rules refused (a hint for a Neutral Interviewer)
        # would make no sense next to what really happens, so it is dropped.
        reaction = proposal.reaction if action == proposal.action else ""
        self._apply(interview, action, reaction, proposal.end_reason)
        return TurnOutcome(True)

    def _apply(self, interview: Interview, action: Action, reaction: str, end_reason: str) -> None:
        """Move the Interview on, then say what the Interviewer says about it."""
        interview.advance(action, reaction, end_reason)
        if action is Action.END:
            self._say(interview, reaction or interview.end_reason)
        elif action is Action.CLARIFY:
            question = interview.questions[interview.current_index].text
            self._say(interview, reaction or f"Let me put that another way. {question}",
                      clarification=True)
        elif action in (Action.FOLLOW_UP, Action.HINT):
            self._say(interview, reaction, follow_up=action is Action.FOLLOW_UP,
                      hint=action is Action.HINT)
        elif interview.is_over:  # that was the last Question
            self._say(interview, reaction or "Thank you, that was the last Question.")
        else:
            parts = [reaction, turn.transition(interview),
                     _asked(interview, interview.current_index)]
            self._say(interview, "\n\n".join(part for part in parts if part))

    @staticmethod
    def _say(interview: Interview, text: str, follow_up: bool = False, hint: bool = False,
             clarification: bool = False) -> None:
        interview.turns.append(Turn(Speaker.INTERVIEWER, text, interview.current_index,
                                    is_follow_up=follow_up, is_hint=hint,
                                    is_clarification=clarification))


def _asked(interview: Interview, index: int) -> str:
    """A Question as the Interviewer asks it: numbered, so the Candidate sees when it moves on."""
    return f"Question {index + 1} of {len(interview.questions)}: {interview.questions[index].text}"
