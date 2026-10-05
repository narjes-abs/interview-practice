# Project rules

## Comparing options

When comparing tools, LLMs, frameworks or ways of doing something, always present the options in a comparison table.

- Columns include at least cost, speed and quality. Add others that matter for the choice (e.g. limits, effort to set up, risk).
- Show real numbers where available (e.g. USD per 1M tokens), not just words.
- Follow the table with one clear recommendation, favouring free/low-cost first, then speed, then quality.

## Where things live

- Domain glossary: `docs/CONTEXT.md` (not the repo root). Read and update it there.
- ADRs: `docs/adr/`. Spec: `docs/spec.md`. README: `docs/README.md`.
- Code is feature-first under `src/interview_practice/`: `backend/features/<feature>/` holds that feature's code, `prompts/`, `tests/` and demo replies; `frontend/` holds the Streamlit pages and design system and may import only `interview_practice.backend.api`.
- When a folder grows past 2–3 files, group them into subfolders by relevance.
