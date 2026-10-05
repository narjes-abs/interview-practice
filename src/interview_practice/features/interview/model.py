"""The Interview: Questions, Answers and how it ended."""

from dataclasses import dataclass, field
from enum import StrEnum

from interview_practice.core.llm import UsageLedger
from interview_practice.features.interview_setup.model import InterviewSetup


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


@dataclass(frozen=True)
class Turn:
    speaker: Speaker
    text: str
    question_index: int
    is_follow_up: bool = False
    is_hint: bool = False


@dataclass
class Interview:
    setup: InterviewSetup
    questions: list[PlannedQuestion]
    turns: list[Turn] = field(default_factory=list)
    current_index: int = 0
    follow_up_used: bool = False
    poor_answers: int = 0
    answered: set[int] = field(default_factory=set)
    status: InterviewStatus = InterviewStatus.IN_PROGRESS
    end_reason: str = ""
    usage: UsageLedger = field(default_factory=UsageLedger)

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
