# Project brief (DRAFT, saved to resume planning later)

> Archived 2026-10-05: replaced by [`docs/spec.md`](../spec.md). Kept for history; the "Resume here" notes below are out of date.

Source assignment: the Sprint 1 Interview Practice brief (not part of this repository). This draft is the user's own extension of it. Nothing here is final until the spec is written.

## A. User-stated working requirements

1. Define the whole-project criteria in a spec first, using a skill. The spec lives in the repo.
2. Project folders are clearly structured.
3. After every answer, give a clear next step and say which skill/prompt to use next.
4. Production quality.
5. Dependency injection friendly. Code, files and folders follow best practice.
6. Prompts (text) live in separate files. Evaluations get their own category/files.
   Big text strings are never inline in code. They are loaded and fed as input to the working code (class or function).
7. Guardrails: flag risks and suggest mitigations when we reach each relevant point.
8. Every LLM step has a model that is selectable per step in the UI (e.g. one model as the product, another as the judge). Many customization options in a settings panel.
9. Two reports:
   - Interview report: produced after each interview, part of the product.
   - Project report: whole-project outcome (test cases, model quality, etc.), minimal.
10. Defined palette and theme for the app.
11. Free / low-credit options are the priority. Always suggest them.

## B. Tech stack (to be confirmed after strategy and tool review)

- **Language:** Python only, backend and frontend.
- **Frontend:** **Streamlit** (decided 2026-10-02, see `docs/adr/0001-streamlit-for-the-ui.md`). This replaces the earlier "not Streamlit" rule.
- **Model access:** paid OpenRouter account is available (so free-first is a cost preference, not a hard limit).
- **Backend:** FastAPI (or the framework's built-in backend).
- **Evaluation:** DeepEval (required).
- **LLM orchestration:** LangChain only if the requirements justify it.
- **Hosting:** nothing runs locally. All models and services are cloud-based.

## C. Model and service selection

- Available models are listed in [`available-models.md`](../available-models.md).
- Also consider open-source models and fully free services.
- Choose per step by: low cost, speed, then quality.
- Decided 2026-10-02: the default for both the Interviewer Model and the Report Model is `typesafe/jev-router` (Jev Router). It's an auto-router with no fixed price. All models are selectable in Developer Settings.

## D. Evaluation plan (details to be planned later)

1. **Test cases:** scenarios and inputs we evaluate.
2. **Metrics:** what we measure and the pass thresholds.
3. **Methods:** e.g. G-Eval (LLM-as-judge with custom criteria) in DeepEval.

## E. My reading of how this relates to 115.md

Required by the assignment:
- Call OpenRouter, using a model from the allow-list (`gpt-5-mini` / `gpt-5-nano` / `gpt-5`; embeddings `qwen3-embedding-8b` etc.).
- At least 5 system prompts with different techniques (zero-shot, few-shot, CoT, ...), compared.
- At least 1 security guard.
- Single-page web UI.

Optional tasks the draft already covers (aim: at least 2 medium and 1 hard for max points):
- Medium: all model settings as UI controls (#1), choose from several LLMs (#7), separate developer settings from user UX (#9), structured JSON output (#2), price display (#3).
- Hard: LLM-as-a-judge evaluation (#5), open-source LLMs (#4).

Tensions and open points to resolve:
- The assignment recommends Streamlit or Next.js. The draft chooses Python-only with Reflex. Check whether the reviewer accepts that.
- "Nothing runs locally" and "all models are cloud-based" must be reconciled with "free first". OpenRouter free models and a free hosting tier are candidates.
- Whether this is a learning project (115.md grading) or a portfolio product. This changes how much "production quality" is worth.
- Which interview type(s) the product covers (115.md lists 5 starter ideas). Not chosen yet.

## F. Planning TODO

- [ ] Decide the interview type(s) the product covers (115.md lists 5 starter ideas: role Q&A, STAR coach, questions to ask, JD analyser, intro polisher; or a full mock interview).
- [ ] Decide the UI framework (undecided).
- [ ] Confirm the OpenRouter gateway is OpenAI-compatible, so one client and DeepEval's judge can share it.
- [ ] Confirm the reviewer accepts a non-Streamlit/Next.js stack.
- [x] Write `docs/spec.md` and `CONTEXT.md`.

## G. Next step

Run the grilling session on the TODO above, then write the spec and the `CONTEXT.md` glossary.

## H. Resume here (handoff)

- State: grilling Round 1 answered (2026-10-02). Q1: learning project, built to acceptable-product quality. Q2: one Interview session, configured by an Interview Setup, with a single Interview Report at the end (no per-question feedback); the report's indicators are still to be decided. Q3 decided: Streamlit (ADR 0001). Round 3 (Q10–Q17) still open. Terms are in `CONTEXT.md`. ADR 0001 recorded.
- Built 2026-10-05 (v1, end to end): Interview Setup, Interview chat with Friendliness rules, Brief and full Interview Report, Question Bank (seed and cache), Developer Settings (model per step, 5 prompt techniques), security guard, cost display, demo mode. Open questions were filled with the recommended defaults (Q24: cost display and a data-collection deny setting; Q25: gpt-5-nano for helper steps; Q26: 4 indicators; Q27: scores, strengths and study plan). To tailor later. Evaluation (DeepEval) not started.
- Also built 2026-10-05: the uv project (Python 3.12, Streamlit 1.65), per-feature package folders, the design system (see `docs/design-system.md`) and a gallery page. Still open in grilling: Q24 (Jev safeguards), Q25 (helper-step model), Q26 (Report indicators), Q27 (Report layout). `docs/spec.md` v1 written 2026-10-05.
- Files: `115.md` (assignment), this brief, `available-models.md`, `data/openrouter-models.snapshot.json` (temporary, delete once the app fetches prices live), `CLAUDE.md` (comparison-table rule). Nothing committed yet.
- To resume: run `/mattpocock-skills:grill-with-docs` with no arguments. Round 1 should cover: interview type(s), UI framework choice (compare in a table), and whether the reviewer accepts a non-Streamlit/Next.js stack.
- Always end an answer with a clear next step and which skill/prompt to use next.
