# Interview Practice

A mock job interview against an AI Interviewer, with an Interview Report at the end. Built with Streamlit and OpenRouter (Sprint 1 project, see `docs/assignment/115.md`). The domain vocabulary is in `CONTEXT.md`.

## Run

```bash
uv sync
uv run streamlit run app.py
```

Set your OpenRouter key in `.streamlit/secrets.toml` (git-ignored) or as the `OPENROUTER_API_KEY` environment variable:

```toml
OPENROUTER_API_KEY = "sk-or-..."
```

Without a key, the app runs in **demo mode** with a scripted model, so the whole flow can be tried for free.

## Test

```bash
uv run pytest
```

## Layout

| Path | What |
|---|---|
| `app.py` | Entry point: theme and navigation only |
| `src/interview_practice/features/` | One package per feature: `interview_setup`, `interview`, `interview_report`, `question_bank`, `developer_settings` (domain logic plus a `page.py`) |
| `src/interview_practice/core/` | Shared building blocks: LLM client interface, OpenRouter client, demo client, prompt loader, security guard, model catalog |
| `src/interview_practice/ui/` | Design system (`docs/design-system.md`), session state, gallery |
| `src/interview_practice/services.py` | Dependency wiring: builds the services from the Developer Settings |
| `prompts/` | Every prompt as a text file, one folder per step |
| `data/question_bank/` | Seed Questions (JSON) and a runtime cache |
| `evals/` | Evaluation (DeepEval), to come |

## How it maps to the assignment

- OpenRouter: `core/llm.py`. Calls ask providers not to store data and return the real cost.
- 5 system-prompt techniques for planning Questions: `prompts/question_generation/` (zero-shot, few-shot, chain-of-thought, role prompting, self-critique). Pick one in Developer Settings.
- Security guard: `core/guard.py` runs rule checks plus an optional LLM check on every Candidate text. All prompts also wrap Candidate text in tags as data.
- Optional tasks covered: all model settings as controls, choice of model per step, Developer Settings kept separate from the Candidate's view, structured JSON output (Interviewer turns, Report, Questions), price display, Job Description input, and a full chatbot.
