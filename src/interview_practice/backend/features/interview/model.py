"""The Interview: Questions, Answers and how it ended."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

from interview_practice.backend.features.interview.rules import (
    Action,
    allowed_actions,
    resolve_action,
)
from interview_practice.backend.features.interview_setup.setup import InterviewSetup
from interview_practice.backend.shared.llm.client import UsageLedger

if TYPE_CHECKING:
    from interview_practice.backend.features.interview_report.model import InterviewReport


DEFAULT_END_REASON = "The Interviewer ended the Interview after repeated weak Answers."


class InterviewStatus(StrEnum):
    IN_PROGRESS = "In progress"
    FINISHED = "Finished"
    ABANDONED = "Abandoned"
    ENDED_BY_INTERVIEWER = "Ended by Interviewer"


class Speaker(StrEnum):
    INTERVIEWER = "interviewer"
    CANDIDATE = "candidate"


@dataclass(frozen=True)
class PlannedQuestion:
    text: str
    kind: str = "general"
    topic: str = ""  # the one skill or topic the Question tests; "" in older saved Interviews


@dataclass(frozen=True)
class Turn:
    speaker: Speaker
    text: str
    question_index: int
    is_follow_up: bool = False
    is_hint: bool = False
    is_clarification: bool = False


@dataclass
class Interview:
    setup: InterviewSetup
    questions: list[PlannedQuestion]
    turns: list[Turn] = field(default_factory=list)
    current_index: int = 0
    follow_up_used: bool = False
    clarification_used: bool = False  # the Question was already clarified once
    poor_answers: int = 0
    answered: set[int] = field(default_factory=set)
    status: InterviewStatus = InterviewStatus.IN_PROGRESS
    end_reason: str = ""
    usage: UsageLedger = field(default_factory=UsageLedger)
    full_report: InterviewReport | None = None
    id: str = field(default_factory=lambda: uuid4().hex[:12])
    ended_at: str = ""  # ISO time, set when the Interview is saved to the history

    @property
    def is_over(self) -> bool:
        return self.status is not InterviewStatus.IN_PROGRESS

    @property
    def answered_count(self) -> int:
        return len(self.answered)

    @property
    def is_last_question(self) -> bool:
        return self.current_index >= len(self.questions) - 1

    # ---------- transitions: the only places an Interview's progress changes ----------

    def record_answer(self, text: str) -> None:
        """Add the Candidate's Answer to the transcript."""
        self.turns.append(Turn(Speaker.CANDIDATE, text, self.current_index,
                               is_follow_up=self.follow_up_used))

    def say(self, text: str, follow_up: bool = False, hint: bool = False,
            clarification: bool = False) -> None:
        """Add what the Interviewer says to the transcript."""
        self.turns.append(Turn(Speaker.INTERVIEWER, text, self.current_index,
                               is_follow_up=follow_up, is_hint=hint,
                               is_clarification=clarification))

    def allowed_actions(self) -> list[Action]:
        """What the Interviewer may do next, by Friendliness and what this Question used up."""
        return allowed_actions(self.setup.friendliness, self.follow_up_used,
                               self.clarification_used, self.is_last_question)

    def take(self, proposed: str, poor: bool) -> Action:
        """Count the latest Answer (a request to clarify is not one) and return the action that
        really happens: the one the Interviewer Model proposed if the rules allow it."""
        poor_answers = self.poor_answers + (1 if poor else 0)
        action = resolve_action(proposed, self.setup.friendliness, self.follow_up_used,
                                poor_answers, self.clarification_used, self.is_last_question)
        if action is not Action.CLARIFY:
            self.answered.add(self.current_index)
            self.poor_answers = poor_answers
        return action

    def advance(self, action: Action, reaction: str = "", end_reason: str = "") -> None:
        """Carry out the action: end the Interview, mark what this Question used up, finish
        after the last Question, or move to the next one."""
        if action is Action.END:
            self.status = InterviewStatus.ENDED_BY_INTERVIEWER
            self.end_reason = end_reason or reaction or DEFAULT_END_REASON  # always stated
        elif action is Action.CLARIFY:
            self.clarification_used = True
        elif action in (Action.FOLLOW_UP, Action.HINT):
            self.follow_up_used = True
        elif self.is_last_question:
            self.status = InterviewStatus.FINISHED
        else:
            self.current_index += 1
            self.follow_up_used = False
            self.clarification_used = False

    def abandon(self) -> None:
        """The Candidate stops before the end; an Interview that already ended stays as it is."""
        if not self.is_over:
            self.status = InterviewStatus.ABANDONED

    def transcript(self, pending_answer: str = "") -> str:
        """The transcript so far; `pending_answer` is an Answer being judged, which is only
        recorded once it has been (so a failed call leaves nothing behind)."""
        lines = []
        for turn in self.turns:
            who = "Interviewer" if turn.speaker is Speaker.INTERVIEWER else "Candidate"
            lines.append(f"[Q{turn.question_index + 1}] {who}: {turn.text}")
        if pending_answer:
            lines.append(f"[Q{self.current_index + 1}] Candidate: {pending_answer}")
        return "\n".join(lines)
