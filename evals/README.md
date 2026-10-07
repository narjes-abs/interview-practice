# Evaluations

DeepEval results, kept apart from the product code. The evaluation code, test setups and judging criteria live in `src/interview_practice/backend/features/evaluation/`.

## Question planning (the only step with an evaluation so far)

Each test setup in `dataset/question_planning.json` (4 made-up setups, one per Interviewer Role) is planned with each chosen prompt technique. Chain of thought, Role prompting and Self critique are selected by default; Zero shot and Few shot can be added in the picker. A judge model then scores the Questions with G-Eval:

| Metric | What it checks | How |
|---|---|---|
| Relevance to job & CV | Questions are specific to this Job Description and CV | G-Eval, criteria in `prompts/criteria/relevance.md` |
| Role & difficulty fit | Right kinds of Questions for the role, at the right difficulty and seniority | G-Eval, `role_fit.md` |
| Question quality | One clear ask per Question, answerable in about two minutes, no repeats | G-Eval, `question_quality.md` |
| Format | The requested number of distinct Questions in valid JSON | Plain check, no judge |

A case passes a metric at a score of 0.7 or more (scores run from 0 to 1).

**Run it** from Developer Settings → Step settings → Question planning → Evaluation, or from the command line:

```bash
OPENROUTER_API_KEY=... uv run python -m interview_practice.backend.features.evaluation
```

It costs real money: about $0.10 for the 3 default techniques (about $0.17 for all 5) with gpt-5-nano planning and Claude Haiku 4.5 judging, and takes about 2 minutes (about 3 for all 5).

**Results** are saved to `results/<date>-question-planning.json`. Each file records the planning model and settings, the judge model, a hash of each technique's exact system prompt (prompts are editable, so scores only compare when the prompt is the same), every case with the judge's reasons, and the real cost. DeepEval's telemetry is switched off.
