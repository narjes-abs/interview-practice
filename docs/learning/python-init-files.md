# What `__init__.py` is, and why it's in almost every folder

Saved 2026-10-05 as a learning note, written about this project's code.

## In one sentence

`__init__.py` turns a folder into an importable Python **package**. It's what lets code write `from interview_practice.backend.api import ...`. Python runs the file the first time anything in that folder is imported.

## What the three kinds in this project do

| Kind | Example | What's in it | Why it's there |
|---|---|---|---|
| Public exports | `src/interview_practice/frontend/design_system/__init__.py` | Re-exports `card`, `badge`, `banner` and the rest | Pages write `from interview_practice.frontend import design_system as ds` without knowing which file each component lives in. This is real code: the package's **interface**. The files behind it can be reorganised without breaking any page |
| One-line description | `backend/features/security_guard/__init__.py` | `"""Security guard: checks Candidate text before it reaches a model."""` | It marks the folder as a real package and acts as the folder's label: editors, `help()` and documentation tools show it |
| Empty | `backend/features/*/tests/__init__.py` | Nothing | Not needed in this project (see below) |

## "But Python 3.3+ can import folders without it"

That's true: a folder without `__init__.py` becomes a **namespace package**. Explicit packages are still the safer default:

1. **Predictable imports.** Namespace packages with the same name in different places on the import path silently *merge* into one package. That makes import errors confusing.
2. **Tool support.** Some tools only treat a folder as a package when the file is there, for example mypy (without an extra flag) and some coverage and packaging setups.
3. **Clear intent.** It tells the reader "this folder is importable code", not just a folder of files.
4. **A place for a package's interface.** As in the design system above: callers import from the package, not its internals.

Namespace packages are meant for one thing: splitting *one* package across several separately installed distributions (e.g. plugins). That isn't this project.

## Why the empty `tests/` ones aren't needed

pytest has to import each test file. In its default mode, two test files with the same name cause a clash. This project has two: `test_rules.py` exists in both `interview/tests/` and `security_guard/tests/`. The classic fix was an `__init__.py` in every test folder.

This project uses `--import-mode=importlib` instead (set in `pyproject.toml` under `[tool.pytest.ini_options]`), which imports each test file by its path, so the names never clash. The empty files add nothing.

The one exception is `backend/tests/`: other test files import its helper module `support.py` (`from interview_practice.backend.tests.support import ...`), so it must stay a package. Its `__init__.py` has a docstring, so it isn't empty.

## The options compared

| Option | Cost | Speed | Quality | Risk |
|---|---|---|---|---|
| Remove only the empty ones in feature `tests/` folders | 1 min | Same | Every remaining `__init__.py` has a purpose | None |
| Keep all of them | 0 | Same | A few files with no purpose | None |
| Remove all (rely on namespace packages) | ~10 min | Same | Fewest files | Unpredictable imports, weaker tool support, and the design system's export list would have to move |

Recommendation: remove only the empty ones in test folders, and keep the rest.

## Rules of thumb

- Every folder of importable code gets an `__init__.py`. A one-line docstring saying what the package is for is a good habit.
- Put code in `__init__.py` only to define the package's **public interface** (re-exports, `__all__`). Avoid real logic there: it runs on every import, and it hides where the code lives.
- Test folders don't need one when pytest uses `--import-mode=importlib`, unless other code imports from that folder.
