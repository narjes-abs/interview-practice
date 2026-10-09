# Data files

The JSON files the app reads or writes, what they hold, and the code that uses them.
graphify skips data JSON, so this page is how the knowledge graph knows they exist.
Add a line here when you add a data file.

## Mock data (committed)

| File | Holds | Used by |
|---|---|---|
| `src/interview_practice/backend/features/question_bank/seed/hr.json` | 10 seed Questions for the HR interviewer | `QuestionBank` in `question_bank/store.py` (reads every `seed/*.json`) |
| `src/interview_practice/backend/features/question_bank/seed/hiring-manager.json` | 8 seed Questions for the hiring manager | `QuestionBank` |
| `src/interview_practice/backend/features/question_bank/seed/headhunter.json` | 6 seed Questions for the headhunter | `QuestionBank` |
| `src/interview_practice/backend/features/question_bank/seed/technical-software.json` | 10 seed technical Questions, software roles | `QuestionBank` |
| `src/interview_practice/backend/features/question_bank/seed/technical-data.json` | 5 seed technical Questions, data roles | `QuestionBank` |
| `src/interview_practice/backend/features/question_bank/seed/technical-general.json` | 5 seed technical Questions, any role | `QuestionBank` |
| `src/interview_practice/backend/features/evaluation/dataset/question_planning.json` | 4 made-up Interview Setups for the Question planning evaluation | `DATASET` in `evaluation/question_planning_eval.py` |

## Models (committed)

| File | Holds | Used by |
|---|---|---|
| `src/interview_practice/backend/shared/llm/models.json` | The five models the app offers, in picker order, with IDs and prices | `SAVED_MODELS` / `load_models()` in `shared/llm/model_catalog.py` |
| `docs/research/openrouter-models.snapshot.json` | Temporary snapshot of all OpenRouter models (fetched 2026-10-02); source of the IDs and prices in `models.json` | Read by hand when choosing models; see `docs/available-models.md` |

## Written by the app

| File | Holds | Written by |
|---|---|---|
| `evals/results/<date>-<time>-question-planning.json` | One evaluation run each | `save_run()` / `load_runs()` in `evaluation/question_planning_eval.py`; shown on the Developer Settings evaluation page |
| `src/interview_practice/backend/features/interview_history/cache/history.json` | Saved Interviews (git-ignored, local only, never the CV) | `InterviewHistory` in `interview_history/store.py` |
| `src/interview_practice/backend/features/developer_settings/cache/settings.json` | The model, LLM settings, prompt technique and LLM safe guard switch chosen per step (git-ignored, local only) | `SettingsFile` in `developer_settings/settings.py`; saved by the Developer Settings page, loaded when a session starts |
| `src/interview_practice/backend/features/question_bank/cache/generated.json` | Questions generated during Interviews (git-ignored, temporary) | `QuestionBank` in `question_bank/store.py` |

## Tool settings (not app data)

`.claude/settings.json` (Claude hooks) and `.claude/launch.json` (preview servers).
