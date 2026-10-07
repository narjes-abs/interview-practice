# Evaluations

DeepEval results, kept apart from the product code. The evaluation code, test setups and judging criteria live in `src/interview_practice/backend/features/evaluation/`.

## Question planning (the only step with an evaluation so far)

Each test setup in `dataset/question_planning.json` (4 made-up setups, one per Interviewer Role) is planned with each chosen prompt technique. Chain of thought, Role prompting and Self critique are selected by default; Zero shot and Few shot can be added in the picker. On the page you also tick which setups to run (at least 1; only the first is ticked at first, to keep a run cheap); the command-line run uses all 4. A judge model then scores the Questions. Each planned Question also names its **topic** (the one skill, tool or task it tests), taken mainly from the Job Description and, second, from the CV.

| Metric | What it checks | How |
|---|---|---|
| Relevance to job & CV | The Questions are relevant to the setup | DeepEval's ready-made **Answer Relevancy** metric (3 judge calls) |
| Role & difficulty fit | Right kinds of Questions for the role, at the right difficulty and seniority | Our G-Eval criteria, `prompts/criteria/role_fit.md` |
| Question quality | Clear, answerable in about two minutes, no repeats | G-Eval, `question_quality.md` |
| Single-topic focus | Each Question tests only its own topic, with one ask, and the topics come from the Job Description | G-Eval, `focus.md` (the judge also sees each Question's topic) |
| Format | The requested number of distinct Questions in valid JSON | Plain check, no judge |

The judge keeps a brief reason per metric (saved in the results file, not shown). One more judge call then writes **one overall reasoning for the whole setup**: a single sentence of at most 25 words.

A case passes a metric at a score of 0.7 or more (scores run from 0 to 1).

**Run it** from Developer Settings → Step settings → Question planning → Evaluation, or from the command line:

```bash
OPENROUTER_API_KEY=... uv run python -m interview_practice.backend.features.evaluation
```

It costs real money: a case takes 1 planning call and 7 judge calls. The first real run (3 techniques, gpt-5-nano planning, Claude Haiku 4.5 judging) cost **$0.097**; the estimate shown on the page is about twice that ($0.22 for 3 techniques, $0.37 for all 5), so treat it as an upper bound.

**Results** are saved to `results/<date>-question-planning.json`. Each file records the planning model and settings, the judge model, the metrics version, a hash of each technique's exact system prompt (prompts are editable, so scores only compare when the prompt is the same), every case with the judge's reasons, and the real cost. DeepEval's telemetry is switched off.

**On the page**, each saved run is one closed line; opened, it has a tab per technique with one small card per test setup: the four G-Eval scores (below the pass mark in red) and the one overall reasoning.

**Old runs:** runs saved before the Single-topic focus metric and DeepEval's relevancy (metrics version 1) stay in the list, marked "old metrics", but the chart only compares runs made with the current metrics.
