"""Prompt templates live as files under `prompts/`; this loads and fills them."""

from string import Template

from interview_practice.core.resources import read_project_text


class PromptLibrary:
    """Loads `prompts/<feature>/<name>.md` and fills `$placeholders`.

    `substitute` (not `safe_substitute`) is used on purpose: a missing value is a
    bug and should fail loudly rather than send a half-filled prompt.
    """

    def __init__(self, root: str = "prompts"):
        self._root = root

    def raw(self, feature: str, name: str) -> str:
        return read_project_text(f"{self._root}/{feature}/{name}.md")

    def render(self, feature: str, name: str, **values: object) -> str:
        return Template(self.raw(feature, name)).substitute(
            {key: str(value) for key, value in values.items()}
        )
