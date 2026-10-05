"""Keeps the frontend/backend separation honest."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
FRONTEND_MAY_IMPORT = "interview_practice.backend.api"


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


def _sources(folder: str) -> list[Path]:
    return [p for p in (PACKAGE / folder).rglob("*.py") if "tests" not in p.parts]


def test_frontend_uses_only_the_backend_api():
    leaks = [f"{p.relative_to(PACKAGE)} imports {name}"
             for p in _sources("frontend") for name in _imports(p)
             if name.startswith("interview_practice.backend") and name != FRONTEND_MAY_IMPORT]
    assert leaks == []


def test_backend_never_imports_streamlit_or_the_frontend():
    leaks = [f"{p.relative_to(PACKAGE)} imports {name}"
             for p in _sources("backend") for name in _imports(p)
             if name.split(".")[0] == "streamlit" or name.startswith("interview_practice.frontend")]
    assert leaks == []


def test_every_feature_prompt_folder_sits_next_to_its_code():
    for prompts in (PACKAGE / "backend" / "features").rglob("prompts"):
        assert any(prompts.parent.glob("*.py")), prompts
