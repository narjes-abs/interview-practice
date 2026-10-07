"""Interview Setup: the choices and documents the Candidate provides before an Interview."""

from dataclasses import dataclass, field
from enum import StrEnum


class SetupRejected(ValueError):
    """The Interview Setup can't start an Interview; `problems` says why, in plain words."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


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

    @property
    def slug(self) -> str:
        """The name of this Friendliness in prompt file names, e.g. `openings/rude.md`."""
        return self.value.lower()


class Document(StrEnum):
    """The Candidate's own texts in an Interview Setup that the Safe guard cleans (the Job Title
    and the Candidate documents), named as the Candidate sees them."""

    JOB_TITLE = "Job Title"
    JOB_DESCRIPTION = "Job Description"
    COMPANY_INTRODUCTION = "Company Introduction"
    CV = "CV"

    @property
    def field(self) -> str:
        """The attribute of InterviewSetup that holds this text (and, with `_chars`, the
        attribute of InputLimits that limits it)."""
        return self.name.lower()


@dataclass(frozen=True)
class InputLimits:
    """Maximum sizes for Candidate input (a guardrail; tune later)."""

    job_title_chars: int = 80
    job_description_chars: int = 8_000
    company_introduction_chars: int = 3_000
    cv_chars: int = 12_000
    cv_file_bytes: int = 2 * 1024 * 1024
    answer_chars: int = 3_000

    def chars(self, document: Document) -> int:
        return getattr(self, f"{document.field}_chars")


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

        found += [
            f"{document} is too long ({len(self.text(document)):,} characters; "
            f"the limit is {limits.chars(document):,})."
            for document in Document
            if len(self.text(document)) > limits.chars(document)
        ]

        low, high = QUESTION_COUNT_RANGE
        if not low <= self.question_count <= high:
            found.append(f"Question Count must be between {low} and {high}.")
        return found

    def prompt_values(self, no_cv: str = "") -> dict[str, str]:
        """The Setup's values for the `$placeholders` that the step prompts share; `no_cv` is
        what a prompt says once the CV has been forgotten."""
        return {
            "role": self.role, "job_titles": self.job_titles_text, "seniority": self.seniority,
            "difficulty": self.difficulty, "friendliness": self.friendliness,
            "job_description": self.job_description,
            "company_introduction": self.company_introduction or "(not provided)",
            "cv": self.cv or no_cv,
        }

    def text(self, document: Document) -> str:
        return getattr(self, document.field)

    def set_text(self, document: Document, value: str) -> None:
        setattr(self, document.field, value)

    @property
    def job_titles_text(self) -> str:
        names = [self.job_title.strip(), *self.title_variants]
        return " / ".join(dict.fromkeys(n for n in names if n))

    def forget_cv(self) -> None:
        """The CV is kept only until the Interview Report is produced."""
        self.cv = ""
