"""Slow backend work (starting an Interview, judging an Answer, an evaluation) runs in a
background thread, so leaving the page doesn't cancel it.

Streamlit stops a page's script when the Candidate navigates away; work running in that
script would be cut off halfway. The thread must never call `st.*`.
"""

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

Progress = Callable[[str], None]


@dataclass
class BackgroundJob:
    steps: list[str] = field(default_factory=list)  # progress reported so far
    notes: list[str] = field(default_factory=list)  # short notes for the Candidate
    result: Any = None
    error: Exception | None = None
    finished: bool = False
    context: Any = None  # what the page needs to show next to the job, e.g. the Answer sent

    @property
    def running(self) -> bool:
        return not self.finished

    @classmethod
    def launch(cls, work: Callable[..., Any], *, with_notes: bool = False) -> "BackgroundJob":
        """Run `work(progress)` in a thread (or `work(progress, note)` with notes);
        `progress(step)` adds to `steps`, `note(text)` to `notes`."""
        job = cls()
        threading.Thread(target=job._run, args=(work, with_notes), daemon=True).start()
        return job

    def _run(self, work: Callable[..., Any], with_notes: bool) -> None:
        try:
            self.result = (work(self.steps.append, self.notes.append) if with_notes
                           else work(self.steps.append))
        except Exception as error:  # shown on the page once the job finishes
            self.error = error
        finally:
            self.finished = True


class Jobs:
    """The jobs of one kind of work, by key: one per Interview for Answers, one per step for
    evaluations, a single one (key None) for starting an Interview."""

    def __init__(self) -> None:
        self._jobs: dict[object, BackgroundJob] = {}

    def get(self, key: object = None) -> BackgroundJob | None:
        return self._jobs.get(key)

    def launch(self, work: Callable[..., Any], key: object = None, *, with_notes: bool = False,
               context: Any = None) -> BackgroundJob:
        """Start `work` for this key, unless one is already running for it (then that job is
        returned); a finished job is replaced."""
        job = self._jobs.get(key)
        if job is not None and job.running:
            return job
        job = self._jobs[key] = BackgroundJob.launch(work, with_notes=with_notes)
        job.context = context
        return job

    def clear(self, key: object = None) -> None:
        self._jobs.pop(key, None)
