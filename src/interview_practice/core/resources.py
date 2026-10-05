"""Load text assets (prompts, stylesheets) from files instead of inlining them in code."""

from functools import cache
from importlib import resources
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


@cache
def read_package_text(package: str, filename: str) -> str:
    """Read a text file shipped inside a Python package, e.g. a stylesheet."""
    return resources.files(package).joinpath(filename).read_text(encoding="utf-8")


def read_project_text(relative_path: str) -> str:
    """Read a text file under the project root, e.g. `prompts/interview/system.md`."""
    path = (PROJECT_ROOT / relative_path).resolve()
    if PROJECT_ROOT not in path.parents:
        raise ValueError(f"{relative_path!r} is outside the project")
    return path.read_text(encoding="utf-8")
