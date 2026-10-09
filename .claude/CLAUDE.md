# Project rules

## Comparing options

When comparing tools, LLMs, frameworks or ways of doing something, always present the options in a comparison table.

- Columns include at least cost, speed and quality. Add others that matter for the choice (e.g. limits, effort to set up, risk).
- Show real numbers where available (e.g. USD per 1M tokens), not just words.
- Follow the table with one clear recommendation, favouring free/low-cost first, then speed, then quality.

## Where things live

- Domain glossary: `docs/CONTEXT.md` (not the repo root). Read and update it there.
- ADRs: `docs/adr/`. Spec: `docs/spec.md`. README: `docs/README.md`.
- Data files (mock data, models, eval results): listed in `docs/data-files.md`; add a line there for every new JSON file.
- Code is feature-first under `src/interview_practice/`: `backend/features/<feature>/` holds that feature's code, `prompts/`, `tests/` and demo replies; `frontend/` holds the Streamlit pages and design system and may import only `interview_practice.backend.api`.
- When a folder grows past 2–3 files, group them into subfolders by relevance.
- Steps (Safe guard, Job Title Variants, Question planning, Interviewer, Report): each is defined once in `backend/features/developer_settings/steps.py`; change a step there.

## Pages resume where the user left them

Every page, new or changed, must look exactly as the user left it after they visit another page and come back: typed and chosen values, the selected item, running work and its progress, results and messages. Streamlit fights this, so build every page with the patterns already in the code:

- **Values:** give every input widget `**state.kept(key, default)` and no default of its own; set its value from code with `state.set_kept`. Streamlit drops a widget's value the moment the user switches page.
- **Slow work** (any LLM call): run it as a background job with `state.launch_job(...)` (`frontend/background/job.py`) and show progress with `watch.while_running(...)`. Navigating away stops a page's script mid-call.
- **Selection:** keep it in the session and mirror it in the address (`st.query_params`, as the Reports page does), so the sidebar link and a browser refresh both keep it.
- **No reload feel:** wrap each box of controls in `@st.fragment`, so changing one reruns only that box.
- **Check it:** `frontend/tests/test_app_smoke.py` renders every page headlessly (add a new page there). Then check the resume behaviour in the browser: change things, start any slow work, switch to another page, come back.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
