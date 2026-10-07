"""Slow backend work (starting an Interview, writing a report) runs in a background thread,
so leaving the page doesn't cancel it.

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
