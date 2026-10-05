"""Interview Setup: the choices and documents the Candidate provides before an Interview."""

from dataclasses import dataclass, field
from enum import StrEnum


class SeniorityLevel(StrEnum):
    JUNIOR = "Junior"
    MID = "Mid"
    SENIOR = "Senior"


class QuestionDifficulty(StrEnum):
    EASY = "Easy"
    MEDIUM = "Medium"
    HARD = "Hard"


class InterviewerRole(StrEnum):
    HR = "HR"
    HEADHUNTER = "Headhunter"
    HIRING_MANAGER = "Hiring manager"
    TECHNICAL = "Technical interviewer"


class Friendliness(StrEnum):
    RUDE = "Rude"
    NEUTRAL = "Neutral"
    FRIENDLY = "Friendly"
    COOPERATIVE = "Cooperative"


@dataclass(frozen=True)
class InputLimits:
    """Maximum sizes for Candidate input (a guardrail; tune later)."""

    job_title_chars: int = 80
    job_description_chars: int = 8_000
    company_introduction_chars: int = 3_000
    cv_chars: int = 12_000
    cv_file_bytes: int = 2 * 1024 * 1024
    answer_chars: int = 3_000


QUESTION_COUNT_RANGE = (3, 10)


@dataclass
class InterviewSetup:
    job_title: str
    seniority: SeniorityLevel
    difficulty: QuestionDifficulty
    role: InterviewerRole
    friendliness: Friendliness
    question_count: int
    job_description: str
    cv: str
    company_introduction: str = ""
    title_variants: list[str] = field(default_factory=list)

    def problems(self, limits: InputLimits = InputLimits()) -> list[str]:
        """Everything that stops this Setup from starting an Interview, in plain words."""
        found: list[str] = []
        required = {
            "Job Title": self.job_title,
            "Job Description": self.job_description,
            "CV": self.cv,
        }
        if self.role is InterviewerRole.HR:
            required["Company Introduction (required for HR interviews)"] = (
                self.company_introduction
            )
        found += [f"{name} is required." for name, value in required.items() if not value.strip()]

        sizes = {
            "Job Title": (self.job_title, limits.job_title_chars),
            "Job Description": (self.job_description, limits.job_description_chars),
            "Company Introduction": (self.company_introduction, limits.company_introduction_chars),
            "CV": (self.cv, limits.cv_chars),
        }
        found += [
            f"{name} is too long ({len(value):,} characters; the limit is {limit:,})."
            for name, (value, limit) in sizes.items()
            if len(value) > limit
        ]

        low, high = QUESTION_COUNT_RANGE
        if not low <= self.question_count <= high:
            found.append(f"Question Count must be between {low} and {high}.")
        return found

    @property
    def job_titles_text(self) -> str:
        names = [self.job_title.strip(), *self.title_variants]
        return " / ".join(dict.fromkeys(n for n in names if n))

    def forget_cv(self) -> None:
        """The CV is kept only until the Interview Report is produced."""
        self.cv = ""
