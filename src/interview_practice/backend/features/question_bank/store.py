"""Question Bank: Anonymised Questions in JSON files.

Seed files (`seed/*.json`, next to this module) are committed and read-only.
Questions generated at runtime are added to `cache/generated.json` (git-ignored),
which may be lost when the host restarts (Streamlit Community Cloud has a
temporary disk).
"""

import json
import os
import random
import tempfile
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path

ANY = "any"
DEFAULT_ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class BankQuestion:
    text: str
    role: str = ANY
    seniority: str = ANY
    difficulty: str = ANY
    kind: str = "general"
    job_keywords: list[str] = field(default_factory=list)

    def matches(self, role: str, seniority: str, difficulty: str, job_titles: str) -> bool:
        titles = job_titles.lower()
        return (
            self.role in (ANY, role)
            and self.seniority in (ANY, seniority)
            and self.difficulty in (ANY, difficulty)
            and (not self.job_keywords or any(k.lower() in titles for k in self.job_keywords))
        )


def _load_file(path: Path) -> list[BankQuestion]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [BankQuestion(**{**q, "job_keywords": list(q.get("job_keywords", []))})
            for q in data.get("questions", [])]


class QuestionBank:
    def __init__(self, root: Path = DEFAULT_ROOT):
        self._seed_dir = root / "seed"
        self._cache_file = root / "cache" / "generated.json"
        self._lock = threading.Lock()

    def all(self) -> list[BankQuestion]:
        questions: list[BankQuestion] = []
        for path in sorted(self._seed_dir.glob("*.json")):
            questions += _load_file(path)
        if self._cache_file.exists():
            questions += _load_file(self._cache_file)
        return questions

    def find(self, role: str, seniority: str, difficulty: str, job_titles: str,
             limit: int = 6, rng: random.Random | None = None) -> list[BankQuestion]:
        """Matching Questions, specific ones (with job keywords) first, shuffled within each group."""
        rng = rng or random.Random()
        matching = [q for q in self.all() if q.matches(role, seniority, difficulty, job_titles)]
        specific = [q for q in matching if q.job_keywords]
        general = [q for q in matching if not q.job_keywords]
        rng.shuffle(specific)
        rng.shuffle(general)
        return (specific + general)[:limit]

    def add(self, questions: list[BankQuestion]) -> int:
        """Append new Anonymised Questions to the cache; returns how many were new."""
        if not questions:
            return 0
        with self._lock:
            existing = _load_file(self._cache_file) if self._cache_file.exists() else []
            known = {q.text.strip().lower() for q in self.all()}
            fresh = []
            for q in questions:
                key = q.text.strip().lower()
                if key and key not in known:
                    known.add(key)
                    fresh.append(q)
            if not fresh:
                return 0
            self._cache_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {"questions": [asdict(q) for q in existing + fresh]}
            fd, tmp = tempfile.mkstemp(dir=self._cache_file.parent, suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
            os.replace(tmp, self._cache_file)
            return len(fresh)
