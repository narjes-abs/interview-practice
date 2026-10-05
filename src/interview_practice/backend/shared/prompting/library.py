"""Prompt templates live as `.md` files in each feature's own `prompts/` folder."""

from functools import cache
from pathlib import Path
from string import Template


class PromptFolder:
    """Loads `<folder>/<name>.md` and fills `$placeholders`.

    Use `PromptFolder.beside(__file__)` in a feature module to read the `prompts/`
    folder next to it. `substitute` (not `safe_substitute`) is used on purpose: a
    missing value is a bug and should fail loudly, not send a half-filled prompt.
    """

    def __init__(self, folder: Path):
        self._folder = folder

    @classmethod
    def beside(cls, module_file: str) -> "PromptFolder":
        return cls(Path(module_file).resolve().parent / "prompts")

    def raw(self, name: str) -> str:
        return _read(self._folder / f"{name}.md")

    def render(self, name: str, **values: object) -> str:
        return Template(self.raw(name)).substitute({k: str(v) for k, v in values.items()})

    def names(self) -> list[str]:
        """Every prompt in the folder, e.g. "system" or "friendliness/rude"."""
        return sorted(p.relative_to(self._folder).with_suffix("").as_posix()
                      for p in self._folder.rglob("*.md"))


@cache
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")
