# Interview Practice

A mock job interview against an AI Interviewer, with an Interview Report at the end. Built with Streamlit and OpenRouter (Sprint 1 project, see `docs/assignment/115.md`). The domain vocabulary is in `CONTEXT.md`.

## Prerequisites

You only need two tools. uv installs the right Python version and every package for you.

| Tool | Why | Install |
|---|---|---|
| [git](https://git-scm.com/downloads) | Get the code | macOS: `xcode-select --install` · Windows/Linux: from the link |
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Python 3.12 and all dependencies | macOS/Linux: `curl -LsSf https://astral.sh/uv/install.sh \| sh` (or `brew install uv`) · Windows: `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 \| iex"` |
| OpenRouter API key (optional) | Real models | [openrouter.ai/keys](https://openrouter.ai/keys). Without one, the app runs in demo mode |

You don't need to install Python yourself: `.python-version` pins **3.12**, and uv downloads it if it's missing.

## Install and run

```bash
git clone <repo-url>
cd <repo-folder>
uv sync --frozen
uv run streamlit run src/interview_practice/frontend/app.py
```

The app opens at http://localhost:8501.

`uv sync --frozen` installs the exact package versions recorded in `uv.lock`, so every machine gets the same setup.

### API key

Without a key, the app runs in **demo mode** with a scripted model, so the whole flow can be tried for free.

To use real models, create `.streamlit/secrets.toml` (it is git-ignored, so never commit it):

```toml
OPENROUTER_API_KEY = "sk-or-..."
```

You can also set the key as an environment variable instead (`export OPENROUTER_API_KEY=...` on macOS/Linux, `setx OPENROUTER_API_KEY ...` on Windows).

The Developer Settings page shows "Connected to OpenRouter" or "Demo mode".

## Test

```bash
uv run pytest
```

To try the app with real models (about one cent), run one full Interview from the command line; the API key lives in `~/.zshrc`, so use an interactive zsh. The command is at the top of `evals/real_interview_check.py`.

## Versions

| What | Where it is pinned |
|---|---|
| Python 3.12 | `.python-version` |
| Direct dependencies (minimum versions) | `pyproject.toml` |
| Exact versions of every package | `uv.lock` (commit it whenever dependencies change) |
| Streamlit theme and server settings | `.streamlit/config.toml` |

To add a package, run `uv add <name>`. That updates both `pyproject.toml` and `uv.lock`.

## Troubleshooting

- **`ModuleNotFoundError: interview_practice` when running tests:** run them with `uv run pytest` from the project root. `pyproject.toml` already puts `src/` on the test path.
- **Port 8501 already in use:** run `uv run streamlit run src/interview_practice/frontend/app.py --server.port 8502`.
- **Uploading a CV fails:** the CV must be a text-based PDF of 2 MB or less. For a scanned PDF, paste the text instead.

## Layout

Opening the project shows only `docs/`, `evals/`, `src/`, `pyproject.toml` and `uv.lock`. Everything else is a hidden dotfile or folder (`.streamlit/`, `.claude/`, `.gitignore`, `.python-version`).

```
src/interview_practice/
├── backend/                     # rules, LLM steps, storage. Never imports Streamlit
│   ├── api.py                   # the only module the frontend may import
│   ├── practice_service.py      # PracticeService: the whole Interview flow behind one interface
│   ├── bootstrap.py             # builds PracticeService (real models or demo)
│   ├── shared/
│   │   ├── llm/                 # LLMClient interface · OpenRouter · demo · model catalog (models.json)
│   │   └── prompting/           # prompt loader · techniques (shared add-ons in prompts/) · JSON parsing
│   ├── features/                # each feature keeps its own prompts/, tests/ and demo.py
│   │   ├── interview_setup/     # setup rules · CV reader · title_variants/
│   │   ├── safe_guard/          # rules · guard (cleans the whole Interview Setup)
│   │   ├── interview/           # model (its transitions) · rules · engine · interviewer/ · question_planning/
│   │   ├── interview_report/    # model · generator · demo · writing/ (background report jobs)
│   │   ├── interview_history/   # store · cache/history.json (git-ignored, never the CV)
│   │   ├── evaluation/          # DeepEval for Question planning · dataset/ · prompts/criteria/
│   │   ├── question_bank/       # store · seed/*.json · cache/ (git-ignored)
│   │   └── developer_settings/  # steps (each step defined once) · settings · tools (prompts, models, evaluations)
│   └── tests/                   # whole-flow tests through PracticeService
├── frontend/                    # Streamlit only
│   ├── app.py                   # entry point: theme and navigation
│   ├── state.py                 # session state, the session's PracticeService, background jobs by kind
│   ├── background/              # job.py runs slow work (start, Answer, evaluation) so page switches don't cancel it · watch.py shows it and reruns the page when done
│   ├── design_system/           # tokens · theme · components · gallery · tests/
│   └── features/                # one page.py per feature (interview_report/ is the Reports page)
└── tests/                       # architecture rules (frontend uses only backend.api)
```

## How it maps to the assignment

- OpenRouter: `backend/shared/llm/openrouter.py`. Calls ask providers not to store data and return the real cost. They connect over IPv4 only, because a broken IPv6 route made every call wait about 10 s.
- 5 system-prompt techniques (zero-shot, few-shot, chain-of-thought, role prompting, self-critique), chosen per step in Developer Settings. One builder (`backend/shared/prompting/techniques.py`) joins a step's `system.md` with a shared technique add-on; a step can keep its own whole prompt per technique. Question planning keeps its own version of four techniques, giving 5 different planning prompts.
- Safe guard: `backend/features/safe_guard/` runs rule checks plus an optional LLM check (switched per step) on every Candidate text; it cuts harmful sentences from the setup documents and blocks harmful Answers. All prompts also wrap Candidate text in tags as data.
- LLM-as-a-judge (DeepEval): `backend/features/evaluation/` scores the Question planning techniques; run it from Developer Settings or the command line, results in `evals/results/` (see `evals/README.md`).
- Optional tasks covered: all model settings as controls, choice of model per step, Developer Settings kept separate from the Candidate's view, structured JSON output (Interviewer turns, Report, Questions), price display, Job Description input, and a full chatbot.
