"""Developer Settings: which model runs each step, its LLM settings, and the prompt technique.

`SettingsFile` keeps the choices in `cache/settings.json` (git-ignored), so a browser refresh
or a restart comes back with the model and technique the developer last chose.
"""

import json
import os
import tempfile
import threading
from dataclasses import asdict, dataclass, field
from pathlib import Path

from interview_practice.backend.features.developer_settings.steps import (
    JEV_ROUTER,
    STEPS,
    Step,
)
from interview_practice.backend.shared.llm.client import LLMSettings
from interview_practice.backend.shared.prompting.techniques import PromptTechnique

__all__ = ["GUARDED_INPUTS", "JEV_ROUTER", "DeveloperSettings", "SettingsFile", "Step",
           "StepConfig"]

DEFAULT_ROOT = Path(__file__).resolve().parent

# The Candidate's own text each step reads first; that step's switch decides whether the
# Safe guard's LLM check runs on it. The free rule checks always run.
GUARDED_INPUTS: dict[Step, tuple[str, ...]] = {
    step: definition.guarded_inputs for step, definition in STEPS.items()
    if definition.guarded_inputs}


@dataclass(frozen=True)
class StepConfig:
    """Everything the Developer Settings decide for one step."""

    llm: LLMSettings
    technique: PromptTechnique


@dataclass
class DeveloperSettings:
    steps: dict[Step, LLMSettings] = field(
        default_factory=lambda: {step: d.llm for step, d in STEPS.items()})
    techniques: dict[Step, PromptTechnique] = field(
        default_factory=lambda: {step: d.technique for step, d in STEPS.items()})
    llm_safe_guard: dict[Step, bool] = field(
        default_factory=lambda: dict.fromkeys(GUARDED_INPUTS, True))

    def config(self, step: Step) -> StepConfig:
        return StepConfig(self.steps[step], self.techniques[step])

    def for_step(self, step: Step) -> LLMSettings:
        return self.steps[step]

    def technique_for(self, step: Step) -> PromptTechnique:
        return self.techniques[step]

    def guards_with_llm(self, step: Step) -> bool:
        return self.llm_safe_guard.get(step, False)

    def guards_input_with_llm(self, name: str) -> bool:
        """Whether the Safe guard's LLM check runs on the Candidate's text with this name (a
        Document's name, or "Answers"), which the first step to read it decides."""
        step = next((step for step, names in GUARDED_INPUTS.items() if name in names), None)
        return step is not None and self.guards_with_llm(step)


def _to_dict(settings: DeveloperSettings) -> dict:
    """One entry per step, keyed by the step's name: its LLM settings, technique and, for the
    steps that have one, the LLM safe guard switch."""
    return {"steps": {step.value: {
        **asdict(settings.steps[step]), "technique": settings.techniques[step].value,
        **({"llm_safe_guard": settings.llm_safe_guard[step]}
           if step in settings.llm_safe_guard else {}),
    } for step in Step}}


def _from_dict(data: dict) -> DeveloperSettings:
    """The saved choices on top of the defaults. A step, technique or value the app no longer
    knows is skipped, so an old file never stops the app."""
    settings = DeveloperSettings()
    for name, saved in data.get("steps", {}).items():
        try:
            step = Step(name)
            llm = LLMSettings(saved["model"], float(saved["temperature"]),
                              int(saved["max_tokens"]), saved.get("reasoning_effort"))
            technique = PromptTechnique(saved["technique"])
        except (KeyError, TypeError, ValueError):
            continue
        settings.steps[step], settings.techniques[step] = llm, technique
        if step in settings.llm_safe_guard and isinstance(saved.get("llm_safe_guard"), bool):
            settings.llm_safe_guard[step] = saved["llm_safe_guard"]
    return settings


class SettingsFile:
    """The Developer Settings on disk. One file for everyone, like the Interview History."""

    def __init__(self, root: Path = DEFAULT_ROOT):
        self._file = root / "cache" / "settings.json"
        self._lock = threading.Lock()

    def load(self) -> DeveloperSettings:
        """The saved settings, or the defaults when there is no file or it can't be read."""
        with self._lock:
            try:
                return _from_dict(json.loads(self._file.read_text(encoding="utf-8")))
            except (OSError, ValueError, AttributeError):
                return DeveloperSettings()

    def save(self, settings: DeveloperSettings) -> None:
        """Write the settings, only when they changed (the page calls this on every rerun)."""
        text = json.dumps(_to_dict(settings), ensure_ascii=False, indent=1)
        with self._lock:
            if self._file.exists() and self._file.read_text(encoding="utf-8") == text:
                return
            self._file.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=self._file.parent, suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            os.replace(tmp, self._file)
