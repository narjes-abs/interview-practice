"""Interview History: every ended Interview, saved to `cache/history.json` (git-ignored).

The CV is never written: a saved Interview always has an empty CV, and its usage ledger keeps
no model replies (a reply can quote the CV; see `UsageLedger.record`). One file for everyone,
so this suits local use and demos; hosting for several people needs accounts first
(see ADR 0002).
"""

import json
import os
import tempfile
import threading
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

from interview_practice.backend.features.interview.model import (
    Interview,
    InterviewStatus,
    PlannedQuestion,
    Speaker,
    Turn,
)
from interview_practice.backend.features.interview_report.model import InterviewReport
from interview_practice.backend.features.interview_setup.setup import (
    Friendliness,
    InterviewerRole,
    InterviewSetup,
    QuestionDifficulty,
    SeniorityLevel,
)
from interview_practice.backend.shared.llm.client import LLMResponse, UsageLedger

DEFAULT_ROOT = Path(__file__).resolve().parent

# Ledger labels that older saved Interviews used for what is now a step's `purpose`.
_LEDGER_LABELS = {"questions": "question_planning"}


def _to_dict(interview: Interview) -> dict:
    return {
        "id": interview.id,
        "ended_at": interview.ended_at,
        "status": interview.status.value,
        "end_reason": interview.end_reason,
        "setup": asdict(replace(interview.setup, cv="")),
        "questions": [asdict(q) for q in interview.questions],
        "turns": [asdict(t) for t in interview.turns],
        "current_index": interview.current_index,
        "follow_up_used": interview.follow_up_used,
        "clarification_used": interview.clarification_used,
        "poor_answers": interview.poor_answers,
        "answered": sorted(interview.answered),
        "usage": [{"step": step, **asdict(response)} for step, response in interview.usage.calls],
        "full_report": asdict(interview.full_report) if interview.full_report else None,
    }


def _from_dict(data: dict) -> Interview:
    setup = data["setup"]
    usage = UsageLedger()
    for call in data["usage"]:
        step = call.pop("step")
        usage.record(_LEDGER_LABELS.get(step, step), LLMResponse(**call))  # drops any old reply
    report = data["full_report"]
    return Interview(
        id=data["id"],
        ended_at=data["ended_at"],
        status=InterviewStatus(data["status"]),
        end_reason=data["end_reason"],
        setup=InterviewSetup(**{
            **setup,
            "seniority": SeniorityLevel(setup["seniority"]),
            "difficulty": QuestionDifficulty(setup["difficulty"]),
            "role": InterviewerRole(setup["role"]),
            "friendliness": Friendliness(setup["friendliness"]),
        }),
        questions=[PlannedQuestion(**q) for q in data["questions"]],
        turns=[Turn(**{**t, "speaker": Speaker(t["speaker"])}) for t in data["turns"]],
        current_index=data["current_index"],
        follow_up_used=data["follow_up_used"],
        clarification_used=data.get("clarification_used", False),
        poor_answers=data["poor_answers"],
        answered=set(data["answered"]),
        usage=usage,
        full_report=InterviewReport(**report) if report else None,
    )


class InterviewHistory:
    def __init__(self, root: Path = DEFAULT_ROOT):
        self._file = root / "cache" / "history.json"
        self._lock = threading.Lock()

    def _read(self) -> list[dict]:
        if not self._file.exists():
            return []
        return json.loads(self._file.read_text(encoding="utf-8"))["interviews"]

    def save(self, interview: Interview) -> None:
        """Add the Interview, or update it if it was saved before (e.g. its report is
        ready). Sets `ended_at` the first time."""
        if not interview.ended_at:
            interview.ended_at = datetime.now().isoformat(timespec="seconds")
        with self._lock:
            entries = [e for e in self._read() if e["id"] != interview.id]
            entries.append(_to_dict(interview))
            self._file.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self._file.parent, suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({"interviews": entries}, handle, ensure_ascii=False, indent=1)
            os.replace(tmp, self._file)

    def all(self) -> list[Interview]:
        """Every saved Interview, newest first."""
        with self._lock:
            entries = self._read()
        return sorted((_from_dict(e) for e in entries), key=lambda i: i.ended_at, reverse=True)

    def get(self, interview_id: str) -> Interview | None:
        return next((i for i in self.all() if i.id == interview_id), None)
