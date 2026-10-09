# Interview Practice: specification

Status: v1 (2026-10-05). Covers everything decided and built so far. Items marked **(default)** were filled in with the recommended option during the build and are still to be confirmed. Open items are listed in section 12.

Related documents: `docs/assignment/115.md` (assignment), `CONTEXT.md` (glossary: the capitalised terms below are defined there), `docs/adr/` (decisions), `docs/design-system.md` (UI), `docs/history/project-brief-draft.md` (original brief, archived).

---

## 1. Purpose and scope

A single-page Streamlit app where a **Candidate** runs a mock job **Interview** against an AI **Interviewer** and receives an **Interview Report** once the Interview has ended.

- Project type: a learning project (Sprint 1, `115.md`), built to acceptable-product quality.
- Aim for grading: all required items, plus at least 2 medium and 1 hard optional task.
- In scope: one Interview flow (setup → interview → report), Interview History with a Reports page, Developer Settings, Question Bank, Safe guard, cost display.
- Out of scope for now: user accounts, voice, RAG/vector database, LangChain.

## 2. Users

| User | Sees | Needs |
|---|---|---|
| Candidate | Interview page only | Quick setup, a realistic Interviewer, a useful report; doesn't need to know about LLMs |
| Developer (you or a reviewer) | Developer Settings and Design system pages | Choose models and settings per step, compare prompt techniques, see costs |

## 3. Interview Setup

The Candidate fills in the Setup before the Interview starts. It stays fixed for the whole Interview.

| Field | Values | Required | Limit |
|---|---|---|---|
| Job Title | Free text, e.g. "iOS" | Yes | 80 characters |
| Interviewer Role | HR, Headhunter, Hiring manager, Technical interviewer | Yes (default Technical interviewer) | |
| Seniority Level | Junior, Mid, Senior | Yes (default Mid) | |
| Question Difficulty | Easy, Medium, Hard. Independent of Seniority Level | Yes (default Medium) | |
| Friendliness | Rude, Neutral, Friendly, Cooperative | Yes (default Neutral) | |
| Question Count | 3 to 10 | Yes (default 5) | |
| Job Description | Text | Yes | 8,000 characters |
| Company Introduction | Text | Shown and required only when the Interviewer Role is HR | 3,000 characters |
| CV | PDF upload or pasted text | Yes | 2 MB file / 12,000 characters |

Rules:
- **Job Title Variants:** a model suggests common market names that *extend* the Candidate's own words ("iOS" → "iOS Engineer", "iOS Developer"). Names that drop or replace the Candidate's words are discarded (the `ios*` rule). Variants are used silently, never shown, and add no seniority words.
- **Validation:** every problem is shown in plain words before anything is sent to a model.
- **Safe guard:** every document is checked before the Interview starts, and harmful sentences are cut before any step reads it (section 8).
- The input limits are provisional guardrails, to be tuned later.

## 4. The Interview

### 4.1 Start

1. Look up matching Questions in the Question Bank (by Interviewer Role, Seniority Level, Question Difficulty and Job Title keywords).
2. Plan exactly Question Count Questions with the selected prompt technique (section 7), using the bank Questions as examples.
3. Save an Anonymised version of each new Question to the bank.
4. The Interviewer opens with a greeting in its Friendliness style, followed by Question 1.

### 4.2 Each Answer

For each Answer the Interviewer judges whether it is a **Poor Answer** and proposes an action. The app checks the proposal against the rules below; anything not allowed becomes `next`.

| Action | Allowed when |
|---|---|
| `next`: short reaction, then the next Question (or a closing line after the last one) | Always |
| `follow_up`: one short **Follow-up** on the same Question | Cooperative only, once per Question |
| `hint`: one short **Hint**, then invite another try | Cooperative only, once per Question (shared with Follow-up) |
| `clarify`: explain the Question again in simpler words or with the context the Candidate asks for, then invite an Answer; it is not an Answer and counts as no Poor Answer | Cooperative only, once per Question (separate from Hint and Follow-up) |
| `end`: stop the Interview and state the reason | Rude only, and only after at least 2 Poor Answers |

- A Poor Answer is vague, empty or off-topic, or shows the Candidate doesn't understand a Question that should be easy at their Seniority Level.
- Follow-ups don't count toward Question Count.
- If the Candidate still doesn't understand after a Clarification (or the style never clarifies), the Interviewer lets the Question go respectfully and moves on.
- **Every Question is numbered** in the chat ("Question 2 of 5: ...").
- **Moving on is always said:** when the Interviewer closes a Question, the app itself adds a short line in the style's voice ("Moving on.", "Let's move on to the next question.") before the next Question, so no style relies on the model to say it. A reaction the model wrote for an action the rules refused is dropped.
- **Interviewer Role decides the mix of Questions:** HR and Headhunter ask behavioural and motivation Questions, Technical interviewer asks skills Questions, Hiring manager asks a blend.
- The Rude style is harsh about the Answers, never about the person (no insults, slurs or swearing).

### 4.3 How an Interview ends

| Ending | Trigger |
|---|---|
| Finished | Every Question was asked and answered |
| Abandoned | The Candidate clicks "End Interview now" |
| Ended by Interviewer | A Rude Interviewer ends it under the rule above |

## 5. Interview Report

| Ending | Shown by default | On request |
|---|---|---|
| Finished | Full Interview Report (generated automatically) | |
| Abandoned | Brief Report: "N of M Questions answered" | Full Report on Request (button; costs credits only when clicked) |
| Ended by Interviewer | Brief Report plus the Interviewer's reason | Full Report on Request |

The full report contains **(default)**:
- A verdict: Ready, Almost or Not yet.
- An overall score from 0 to 100, shown as a gauge.
- Four indicators, each scored 1 to 5: Answer quality, Communication (including STAR), Fit to job & CV, and Confidence.
- A 2–3 sentence summary, the top 3 strengths, the top 3 things to improve, and a study plan.
- The model used and the cost of the report.

Rules:
- The report covers the Interview as a whole, never a single Question on its own.
- For an unfinished Interview, the report judges only the Answers that were given.
- The app clamps scores to their valid ranges and replaces an unknown verdict with "Not yet".

### 5.1 Where reports are shown

- When an Interview ends, the Interview page keeps the transcript and shows only a short message ("Interview finished successfully", or how it ended), a **View your report** link and **Start a new Interview**.
- The **Reports** page lists the Interview History, newest first, labelled date · Job Title · Interviewer Role · status · score. The selected Interview's report, transcript and cost are shown below. The link from the Interview page selects its Interview through the address (`/reports?interview=<id>`), so a refresh keeps the selection.
- A Finished Interview's report starts in the background the moment it ends, so it is usually ready when the Candidate opens it. Starting an Interview, judging an Answer and writing a report run in the background, so switching pages never cancels them.
- A report shows as one of: **Writing**, **Ready**, **Brief** (Abandoned or Ended by Interviewer, with a button for the full report) or **Failed** (with **Try again**). Opening a page never starts a model call by itself; only the end of a Finished Interview, **Generate full report** and **Try again** do. One Interview never has two report jobs at once.

### 5.2 Interview History

- Every ended Interview is saved to `backend/features/interview_history/cache/history.json` (git-ignored), and saved again when its full report is ready.
- Saved: setup choices, Job Description, Company Introduction, Questions, transcript, status, cost and report. **Never the CV.** A Full Report on Request made later from the history therefore judges fit against the Job Description only.
- One file for everyone, with no accounts: fine for local use and demos, not for hosting several people (ADR 0002).

## 6. Question Bank

- Seed Questions are JSON files in `backend/features/question_bank/seed/` (44 Questions to start). They are committed, reviewed and read-only. They were written from LLM knowledge, without web search (see `docs/research/web-search-options.md`).
- Questions generated during Interviews are added to `backend/features/question_bank/cache/generated.json`. That file is git-ignored and may be lost when the host restarts. This is accepted for now.
- Questions are stored only in **Anonymised** form: every real name is replaced by a description, e.g. "N26" → "a fintech bank". A Question that only makes sense for one Candidate isn't stored.
- No database: files only. A Question that is already in the bank isn't saved again.

## 7. Developer Settings and models

Developer Settings are kept apart from the Candidate's view. One **Step settings** box holds everything: pick a step from the dropdown, then set its model, temperature, max tokens, reasoning effort, prompt technique and system prompt. Each step keeps its own values.

| Step | Default model | Why |
|---|---|---|
| Interviewer (the Interviewer Model) | `typesafe/jev-router` (Jev Router) | Your choice |
| Report (the Report Model) | `typesafe/jev-router` | Your choice |
| Question planning | `typesafe/jev-router` (reasoning effort low) | Your choice (changed 2026-10-07 from gpt-5-nano); this step also does the anonymising |
| Job Title Variants | `typesafe/jev-router` | Your choice (changed 2026-10-07 from gpt-5-nano) |
| Safe guard | `typesafe/jev-router`, temperature 0 | Your choice (changed 2026-10-07 from gpt-5-nano) |

- The model pickers offer five models, with prices: Jev Router, GPT-5 Mini, GPT-5 Nano, Claude Haiku 4.5 and Claude Sonnet 5.5 (chosen 2026-10-07 from `docs/available-models.md`). They are read from the local `backend/shared/llm/models.json`; opening the page downloads nothing.
- **Prompt technique, per step:** zero-shot, few-shot, chain-of-thought, role prompting or self-critique. Defaults: few-shot for Question planning, zero-shot (the plain step prompt) for every other step. One reusable builder (`backend/shared/prompting/techniques.py`) makes every step's system prompt the same way:
  - the step's own `prompts/system.md`, plus
  - the technique **add-on**: a short block shared by all steps (`backend/shared/prompting/prompts/techniques/`), plus
  - for few-shot, the step's own `prompts/examples.md`.
  A step that needs a different prompt for a technique keeps its **own version**: the whole prompt in its `prompts/techniques/<technique>.md`, used for that step and technique only. Question planning keeps its own version of four techniques, so it still has five different system prompts for the assignment's comparison.
- Each step that reads the Candidate's own text (Job Title Variants, Question planning, Interviewer) has an **LLM safe guard** switch in Step settings. The rule checks always run.
- **Editable system prompts.** Picking a **Prompt technique** sets it for the selected step and shows the full system prompt that step sends with it, with the file(s) it comes from. **Save** keeps the text as the step's own version for that technique (other steps and techniques are not affected) and the next request uses it; **Reset to default** deletes the own version; **Discard changes** drops unsaved edits; git keeps the history. Save is refused if the `$placeholders` the code fills in were removed or new ones added. For the Interviewer, a separate **Friendliness styles** section edits the four behaviour files inserted at `$friendliness_rules`. The user/turn templates stay read-only.
- Jev Router is an auto-router with no fixed price. The app reads the real cost from each response instead.

### 7.1 Evaluation (DeepEval)

- The Step settings box has an **Evaluation** section. Only Question planning has an evaluation so far; for the other steps the section is shown greyed out ("No DeepEval evaluation for this step yet"). It is also off in demo mode, because it needs real models.
- For Question planning: pick a **judge model** (default Claude Haiku 4.5, a different family from the Jev Router planner, though the router may pick a model of the same family), the **techniques to compare** and which of the 4 **test setups** to run (tick boxes, at least 1; only the first is ticked at first); the section shows the number of cases, an estimated cost and duration. **Run evaluation** plans the 4 fixed test setups with each technique and has the judge score Relevance (DeepEval's ready-made Answer Relevancy), Role & difficulty fit, Question quality and Single-topic focus (our own G-Eval criteria, Format is a plain check. A final judge call writes one overall reasoning per setup. Each planned Question names its Topic, taken mainly from the Job Description and second from the CV. A case passes at 0.7.
- The run happens in the background (switching pages doesn't stop it) and writes progress lines to the server log. Results show as a line chart (one line per model, one dot per technique, the average of the four judged metrics, hover for each metric) and a list of saved runs. Each run opens to a tab per technique with one small card per test setup: the four G-Eval scores and one short overall reasoning (one sentence). Runs are saved to `evals/results/`. Runs made with older metrics are marked and not charted.
- Details: `evals/README.md`.

## 8. Security and privacy

| Risk | Mitigation |
|---|---|
| Prompt injection in the Candidate's documents or Answers | Rule checks (e.g. "ignore previous instructions", "reveal your prompt", role markers) and an optional LLM check find harmful sentences; the Safe guard cuts them from the documents and blocks Answers that have any; every prompt wraps Candidate text in tags and says to treat it as data; the app enforces the Interview rules itself, not the model |
| Oversized input / cost abuse | Character limits per field, a 2 MB upload cap, and a fixed Question Count range |
| HTML injection in the UI | Every design-system component escapes its text (tested) |
| CV and Job Description are personal data | Sent to models only for this Interview; the CV is deleted once the full report is produced; every request asks OpenRouter for providers that don't collect data (`data_collection: deny`); a privacy notice on the form |
| Personal details leaking into the shared Question Bank | Only Anonymised Questions are stored; Questions specific to one Candidate are skipped |
| API key leak | The key is read from `.streamlit/secrets.toml` or the environment, and both `secrets.toml` and `.env` are git-ignored |
| Usage tracking | Streamlit usage statistics are turned off |

Known gaps:
- Not yet verified whether Jev Router honours `data_collection: deny`.
- If the LLM safe guard's reply can't be read, the Safe guard keeps the text (only the rule-check cuts apply) (fail-open), relying on the rule check having passed.

## 9. Cost and performance

- Every LLM call is recorded per Interview. The Interview page shows a live "Cost so far", and the report shows the total cost and tokens.
- Measured on 2026-10-05: setup (Safe guard checks, Job Title Variants and Question planning on gpt-5-nano) plus one Interviewer turn on Jev Router cost **$0.0018** in total (4,475 tokens).
- The four document Safe guard checks run in parallel.
- **Demo mode:** with no API key, a scripted model answers every step, so the full flow runs for free. The tests use it too.

## 10. Architecture

- **Pages resume where you left them:** after visiting another page and coming back, every page shows what you left: typed and chosen values, the selected item, running work with its progress, results and messages. Slow work keeps running while you are away. (How: `.claude/CLAUDE.md`, "Pages resume where the user left them".)
- Python 3.12, uv, and Streamlit 1.65 (see ADR 0001 for why Streamlit). LLM access through the `openai` SDK pointed at OpenRouter. No LangChain.
- **Backend and frontend are separate** packages under `src/interview_practice/`. The frontend imports only `backend/api.py`, and the backend never imports Streamlit. `tests/test_architecture.py` enforces both rules.
- **Feature-first:** each backend feature (`interview_setup`, `safe_guard`, `interview`, `interview_report`, `interview_history`, `question_bank`, `evaluation`, `developer_settings`) keeps its own code, `prompts/`, `tests/` and demo replies together. A folder with more than 2–3 files is split into subfolders (e.g. `interview/interviewer/`, `interview/question_planning/`).
- **PracticeService** (`backend/practice_service.py`) is the deep module for the Interview flow. Its whole interface is start, answer, abandon, report status, request a full report, read a CV, the Interview History (two reads), and the settings and limits. The Safe guard, Job Title Variants, planning, the bank and the Report Model are all hidden behind it. Frontend pages only read input, call it, and render the result.
- **DeveloperTools** (`backend/features/developer_settings/tools.py`) is what the Developer Settings page uses besides the settings themselves: list the models, show, save and reset prompts, and run and compare evaluations. It is kept apart so PracticeService stays the Interview flow only.
- **Each step is defined once** in `backend/features/developer_settings/steps.py`: its name, prompts, demo reply, ledger label (its `purpose`), default model settings and technique, and which of the Candidate's texts it reads. Developer Settings, the demo, the Safe guard switches and the usage ledger all read that table.
- **The report writer** (`backend/features/interview_report/writing/writer.py`) owns report jobs: one per Interview, on a thread in the app and inline in tests. It works on a copy and gives the Interview its report in one step, then saves it to the Interview History.
- **The Interview owns its transitions** (`record_answer`, `take`, `advance`, `abandon`); the engine only asks the model and writes what the Interviewer says.
- **Unreadable model replies** have one policy per step: the Safe guard fails open (the free rules already ran); Job Title Variants gives no suggestions; Question planning raises `QuestionPlanError`; the Interviewer raises `UnreadableReply` and the Answer is not taken (the Candidate sends it again); the report shows Failed. `backend/tests/test_unreadable_replies.py` holds the table.
- **The LLM seam** is `backend/shared/llm/client.py` (`LLMClient`), with two implementations: OpenRouter and Demo. Each call names its purpose, so the demo client hands it to that feature's own `demo.py`. `bootstrap.py` is the composition root.
- Prompts are `.md` files with `$placeholders` in each feature's `prompts/` folder, loaded by package path. No prompt text lives in code, and a missing placeholder fails loudly.
- Every model reply is structured JSON: the Questions, each Interviewer turn, the Safe guard's harmful sentences, the Job Title Variants and the report.
- `frontend/design_system/` holds the tokens, the theme and the reusable components (see `docs/design-system.md`). It's light only, with violet `#6C5CE7` and Inter.
- Tests sit next to their feature. The whole flow is tested through PracticeService in demo mode.
- Root folder: only `docs/`, `evals/`, `src/`, `pyproject.toml` and `uv.lock` are visible.

## 11. Assignment mapping (`115.md`)

| Requirement | Where |
|---|---|
| Call OpenRouter with a model from the allow-list | `backend/shared/llm/openrouter.py`; every step defaults to Jev Router (which models it picked is logged and shown), and gpt-5-nano or gpt-5-mini can be selected |
| At least 5 system prompts with different techniques | Question planning: `system.md` + its own add-ons in `question_planning/prompts/techniques/` (5 different prompts); every other step can use the same 5 techniques |
| At least one security guard | `backend/features/safe_guard/` (the Safe guard) plus the tagged prompts |
| Front-end library | Streamlit |
| Medium #1: all model settings as controls | Developer Settings |
| Medium #2: structured JSON output | Every step |
| Medium #3: price display | Live cost |
| Medium #6: Job Description input | Interview Setup |
| Medium #7: choice of LLMs | Model per step |
| Medium #9: developer settings separate from user UX | Developer Settings page |
| Hard #1: full chatbot | Interview page |
| Hard #4: open-source LLM | Not done: no open-source model is in the chosen list |
| Hard #5: LLM-as-a-judge | DeepEval G-Eval on Question planning (section 7.1, `evals/`) |

## 12. Open items

| # | Item | Current state |
|---|---|---|
| Q24 | Safeguards for Jev Router as the default; `115.md` requirement #3 asks for a gpt-5 model | Cost display and `data_collection: deny` are in place. Still open: making gpt-5-mini the fixed model for evaluation runs, and a cost cap per Interview |
| Q25 | Model for the helper steps | Jev Router **(default since 2026-10-07; was gpt-5-nano)** |
| Q26 | Report indicators | 4 indicators **(default)** |
| Q27 | Report layout | Scores, strengths and study plan **(default)** |
| | Input size limits | Provisional values in section 3 |
| | Evaluation plan (DeepEval, LLM-as-a-judge): test cases, metrics, thresholds | Question planning done (see `evals/README.md`); Report and Interviewer next |
| | Full technique comparison (all 5 techniques, ~$0.17) and which one wins (`115.md` requirement #4) | Not done. Three runs exist in `evals/results/` (Chain of thought, Role prompting, Self critique) with different planners and judges; Zero shot and Few shot (the Question planning default) were never judged, and no winner is recorded. The comparison pools runs by planner and technique, not by judge |
| | Project report (test cases, model quality) | Not started |
| | Hosting | Assumed to be Streamlit Community Cloud (free); not set up |
| | Real-model checks of Rude and Cooperative behaviour, and of the full report on Jev Router | Covered only by demo-mode tests so far |
