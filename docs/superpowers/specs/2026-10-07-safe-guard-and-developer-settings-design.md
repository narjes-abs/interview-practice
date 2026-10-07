# Safe guard and Developer Settings: design

Date: 2026-10-07 · Status: approved in chat, awaiting spec review

## Goal

1. Rename the security guard to **Safe guard** everywhere, and make it *clean* the user's
   own setup text (drop the harmful sentences, pass the rest on) instead of blocking the
   Interview start.
2. Let each step that reads the user's own text switch the LLM part of the Safe guard on
   or off, inside Step settings.
3. Make the DeepEval results show which model (and technique) is best for the step, with
   a chart, and shorten the section's text.
4. Make the system-prompt editor collapsible.

## Decisions (from the chat)

| Topic | Decision |
|---|---|
| Switch placement | One "LLM safe guard" switch per step that reads user text, in Step settings |
| How harmful parts are dropped | Rules and LLM name the harmful sentences word for word; code cuts exactly those |
| Answers during the Interview | Still blocked ("please rephrase"), not cleaned |
| Where the "took care of it" note shows | Under the Start Interview button, in the step list, while the Interview is prepared; plus the server log |
| DeepEval comparison | Across all saved runs of the step (no multi-model runs) |

## 1. Safe guard (backend)

### Rename

| Before | After |
|---|---|
| `backend/features/security_guard/` | `backend/features/safe_guard/` (moved with `git mv`, so saved own prompt versions move too) |
| `InputGuard` (`guard.py`) | `SafeGuard` (`guard.py`) |
| `GuardVerdict`, `ALLOWED`, `rule_check` (`rules.py`) | `rules.find_harmful()` returning the harmful sentences |
| `PURPOSE = "guard"` | `PURPOSE = "safe_guard"` (also the usage label and the demo-reply key) |
| `Step.GUARD = "Security guard"` | `Step.SAFE_GUARD = "Safe guard"` |
| `DeveloperSettings.use_llm_guard: bool` | `DeveloperSettings.llm_safe_guard: dict[Step, bool]` |
| "LLM security check" (UI) | "LLM safe guard" |

Docs that name the guard (`docs/spec.md`, `docs/README.md`, the package docstrings) use
"Safe guard". Interviews already saved in the Interview History keep the old `guard` label
in their cost breakdown; nothing reads it by name. Developer Settings live only in the
session, so no stored settings need migrating.

### Detection and cleaning

- `rules.find_harmful(text) -> list[str]`: the sentences (or lines) that match the existing
  prompt-injection patterns, quoted from the text. Free, always runs.
- The LLM check (when the step's switch is on) gets the text and replies
  `{"harmful": ["exact sentence", ...]}` (empty list when the text is fine). The system
  prompt and examples change to ask for exact quotes; the rules for *what* is harmful stay
  as today. Unreadable JSON: treat as nothing harmful (fail open, as today; the rule check
  already ran).
- `SafeGuard.clean(text, field_name, max_chars, use_llm) -> Cleaned`, where
  `Cleaned(text, removed: list[str], response: LLMResponse | None)`:
  - over `max_chars` → raises the same "is longer than N characters" rejection as today;
  - every harmful sentence found verbatim (ignoring whitespace differences) is cut; a quote
    that is not in the text is ignored;
  - the result is the remaining text, tidied (no doubled spaces or blank lines).
- `SafeGuard.check_answer(text, max_chars, use_llm) -> (allowed, reason, response)` for
  Answers: blocked when anything harmful is found, with today's "please rephrase" message.

### Which step guards which text

`GUARDED_INPUTS` (in `developer_settings/settings.py`) maps each step to the user text it
reads first; that step's switch decides whether the LLM check runs on it.

| Step | Guards | LLM switch default |
|---|---|---|
| Title Variants | Job Title | on |
| Question planning | Job Description, Company Introduction, CV | on |
| Interviewer | Answers | on |
| Report, Safe guard | — | no switch |

The guard itself always runs with the **Safe guard** step's model, LLM settings and prompt
technique.

### Starting an Interview

- `START_STEPS = ("Safe guard", "Understanding the Job Title", "Preparing the Questions")`.
- The four documents are cleaned in parallel (as today), then the *cleaned* texts replace
  the originals in the setup before Title Variants and Question planning run.
- If cleaning leaves a required field empty, `SetupRejected`: "Nothing was left in your CV
  after Safe guard removed the harmful parts. Please check it."
- For every field with cuts, a note is reported, e.g. "Safe guard removed 1 sentence from
  your CV." `start_interview` gets an `on_note` callback next to `on_progress`;
  `BackgroundJob` keeps the notes so the page can show them. The same note (counts and
  field names only, never the removed text) goes to the server log.

## 2. Developer Settings page

- The separate "Safety" card is removed.
- Step settings, left column: for a step in `GUARDED_INPUTS`, a kept toggle **"LLM safe
  guard"**, help text: "Checks only your own text (<fields>) for prompt injection or abuse,
  and removes harmful sentences before this step reads it. Free rule checks always run."
  The Safe guard step's help: "Checks only the user's own text (documents and Answers) and
  removes harmful sentences. Its model runs for every step whose LLM safe guard is on."
- Right column: the technique picker, the prompt text and its buttons sit in one
  `st.expander("System prompt")`, closed by default, its open/closed state kept with
  `state.kept` (Streamlit 1.65 expanders take `key` and `on_change`). The Interviewer's
  "Friendliness styles" stays inside it.

## 3. DeepEval results

- Section hint: "DeepEval · a judge model scores this step". The estimate line stays.
- New `compare_runs(runs) -> list[Comparison]` (backend, pure): one row per
  model · technique across all saved runs of the step, with the average score per metric
  and overall (runs with the same model and technique are averaged together, case-weighted),
  sorted best first.
- The page shows:
  - a headline: "Best for Question planning: `<model>` · `<technique>` (`<overall score>`)";
  - a grouped horizontal bar chart (Altair, bundled with Streamlit): one group per metric,
    one bar per model · technique, x from 0 to 1, a line at the pass threshold;
  - one collapsed expander "Each run and its cases" with the run picker, the per-technique
    table and the judge's reasons (today's content).

## Testing

- `safe_guard`: rule matches are cut; LLM quotes are cut; a quote not in the text is
  ignored; text with nothing harmful is unchanged; over-limit still rejects; unreadable
  JSON fails open; `check_answer` still blocks.
- Settings: `GUARDED_INPUTS` defaults; steps without user text have no switch.
- `PracticeService.start_interview`: a CV with an injected sentence starts the Interview
  with the sentence removed and reports one note; a field emptied by cleaning is rejected;
  with a step's switch off, only the rule check runs for its fields.
- `compare_runs`: averages and ordering across two runs.
- Architecture test still passes (frontend imports only `backend.api`).
- Browser check (project rule): change the switches and open/close the prompt section,
  start an Interview with an injected CV and see the note, switch pages and come back, and
  view the DeepEval chart.

## Out of scope

Multi-model evaluation runs; cleaning Answers; changing what counts as harmful.
