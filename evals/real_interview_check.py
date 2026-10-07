"""Run one real 3-Question Interview with real models, end to end (costs about one cent).

The API key lives in `~/.zshrc`, so a plain shell does not see it; run this through an
interactive zsh:

    zsh -ic 'cd <repo> && PYTHONPATH=src uv run python evals/real_interview_check.py'

It starts an Interview, answers the three Questions, waits for the report, and prints what
happened and what it cost. History and Question Bank go to a temporary folder, so your own
files are not touched. Never prints the key.
"""

import os
import sys
import tempfile
import time
from pathlib import Path

from interview_practice.backend.api import DeveloperSettings, Ready, Writing, build_service
from interview_practice.backend.features.interview_history.store import InterviewHistory
from interview_practice.backend.features.interview_report.writing.writer import (
    ReportWriter,
    ThreadRunner,
)
from interview_practice.backend.features.question_bank.store import QuestionBank
from interview_practice.backend.tests.support import make_setup

ANSWERS = [
    "I led a SwiftUI migration and cut crash rates by thirty percent over two quarters.",
    "I reproduce the issue, read logs, and isolate it with a feature flag before shipping a fix.",
    "I broke the monolith into modules and measured build time, which dropped from nine to "
    "four minutes.",
]


def main() -> int:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("No OPENROUTER_API_KEY in this shell. Run it through `zsh -ic '...'` (see above).")
        return 1
    root = Path(tempfile.mkdtemp())
    service = build_service(key, DeveloperSettings(), bank=QuestionBank(root),
                            history=InterviewHistory(root),
                            report_writer=ReportWriter(ThreadRunner()))

    started = time.time()
    interview = service.start_interview(
        make_setup(question_count=len(ANSWERS)),
        on_progress=lambda step: print(" step:", step), on_note=lambda note: print(" note:", note))
    print(f"started in {time.time() - started:.1f}s with {len(interview.questions)} Questions")

    for answer in ANSWERS:
        outcome = service.answer(interview, answer)
        print(f" answer accepted: {outcome.accepted} | status: {interview.status.value}")

    status = service.report_status(interview)
    for _ in range(120):  # the report is written on a thread
        if not isinstance(status, Writing):
            break
        time.sleep(1)
        status = service.report_status(interview)
    if isinstance(status, Ready):
        print(f"report: {status.report.verdict}, {status.report.overall_score}/100")
    else:
        print("report:", type(status).__name__, getattr(status, "message", ""))
    print("steps called:", sorted({label for label, _ in interview.usage.calls}))
    print(f"cost ${interview.usage.total_cost_usd:.4f}, {interview.usage.total_tokens} tokens")
    print("saved with its report:", service.past_interview(interview.id).full_report is not None,
          "| CV forgotten:", interview.setup.cv == "")
    return 0 if isinstance(status, Ready) else 1


if __name__ == "__main__":
    sys.exit(main())
