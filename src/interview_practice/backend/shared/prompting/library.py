"""Prompt templates live as `.md` files in each feature's own `prompts/` folder."""

from functools import cache
from pathlib import Path
from string import Template


class PromptError(ValueError):
    """An edited prompt can't be saved; the message says why, in plain words."""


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

    def path(self, name: str) -> Path:
        return self._folder / f"{name}.md"

    def raw(self, name: str) -> str:
        return _read(self.path(name))

    def save(self, name: str, text: str, baseline: str = "") -> None:
        """Write `<name>.md`; the next request uses the new text. Refuses a change to the
        `$placeholders`, because the code fills exactly the ones the file had (or, for a
        new file, the ones in `baseline`)."""
        before = set(Template(self.raw(name) if self.exists(name) else baseline)
                     .get_identifiers())
        after = set(Template(text).get_identifiers())
        problems = [f"${p} is missing" for p in sorted(before - after)]
        problems += [f"${p} is not filled in by the app" for p in sorted(after - before)]
        if problems:
            raise PromptError("Not saved: " + "; ".join(problems) + ".")
        self.path(name).parent.mkdir(parents=True, exist_ok=True)
        self.path(name).write_text(text, encoding="utf-8")
        _read.cache_clear()

    def delete(self, name: str) -> None:
        path = self.path(name)
        path.unlink(missing_ok=True)
        if path.parent != self._folder and path.parent.exists() and not any(path.parent.iterdir()):
            path.parent.rmdir()  # e.g. an empty techniques/ folder
        _read.cache_clear()

    def exists(self, name: str) -> bool:
        return self.path(name).exists()

    def render(self, name: str, **values: object) -> str:
        return fill(self.raw(name), **values)

    def names(self) -> list[str]:
        """Every prompt in the folder, e.g. "system" or "friendliness/rude"."""
        return sorted(p.relative_to(self._folder).with_suffix("").as_posix()
                      for p in self._folder.rglob("*.md"))


def fill(template: str, **values: object) -> str:
    """Fill `$placeholders`; a missing value raises KeyError (see PromptFolder)."""
    return Template(template).substitute({k: str(v) for k, v in values.items()})


@cache
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")
