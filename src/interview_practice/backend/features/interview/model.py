"""The Interview: Questions, Answers and how it ended."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import uuid4

from interview_practice.backend.features.interview_setup.setup import InterviewSetup
from interview_practice.backend.shared.llm.client import UsageLedger

if TYPE_CHECKING:
    from interview_practice.backend.features.interview_report.model import InterviewReport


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

    def transcript(self) -> str:
        lines = []
        for turn in self.turns:
            who = "Interviewer" if turn.speaker is Speaker.INTERVIEWER else "Candidate"
            lines.append(f"[Q{turn.question_index + 1}] {who}: {turn.text}")
        return "\n".join(lines)
