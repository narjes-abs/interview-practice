# Interview Practice

A Streamlit app for mock job interviews. Enter the job, your CV and the kind of interviewer you want, answer the Questions in a chat, and get an Interview Report at the end. Past interviews and their reports are kept on the Reports page.

The Interviewer runs on **OpenRouter** models with your own API key. Without a key, the app runs in **demo mode** with a scripted model, so the whole flow can be tried for free.

## Highlights

- **Self-growing few-shot bank (learning loop):** every planned interview writes its anonymised Questions back into the Question Bank, and the next plan draws its few-shot examples from that bank, so the examples get more specific with use.
- **Eval-driven tuning loop:** DeepEval (LLM-as-a-judge: AnswerRelevancy plus three custom G-Eval metrics, scored by a separate judge model) ranks models and prompt techniques across saved runs; one click applies the winner to that step.
- **Five prompt techniques per step:** zero-shot, few-shot, chain of thought, role prompting and self-critique (draft, then review against a checklist), composed onto each step's system prompt.
- **Prompt-injection Safe guard:** free regex rules first, then an optional LLM check; harmful sentences are cut from the CV and job text, harmful Answers are blocked.
- **LLM proposes, rules decide:** the Interviewer model only proposes the next action (follow-up, hint, clarify, end); plain, tested rules decide what happens.
- **Per-step model control:** each of the 5 LLM steps has its own model, temperature, token limit, reasoning effort and technique, defaulting to an auto-routing model.
- **Privacy and cost aware:** OpenRouter calls ask providers not to store data and record the real cost of every call; demo mode runs the whole flow without a key.

*Built as the Sprint 1 project of the Turing College AI Engineering course (October 2026).*

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh                 # installs uv (brings Python 3.12)
export OPENROUTER_API_KEY="sk-or-..."                           # optional: real models instead of demo mode
uv sync --frozen                                                # installs the dependencies
uv run streamlit run src/interview_practice/frontend/app.py     # starts the app
```

## Use

Open http://localhost:8501

1. **Interview Setup:** Job Title, Job Description, CV (PDF or pasted text), Seniority Level, Question Difficulty, Question Count, Interviewer Role and Friendliness (Rude, Neutral, Friendly or Cooperative).
2. **Interview:** answer each Question in the chat. A Cooperative Interviewer gives Hints, Follow-ups and Clarifications; a Rude one can end the Interview after two Poor Answers.
3. **Reports:** the Interview Report for every ended Interview, newest first.
4. **Developer Settings** (kept apart from the Candidate's view): the model, LLM settings, prompt technique and prompts for each step, plus the Question planning evaluation.

## How it works

Five steps call a model. The **Safe guard** checks the Candidate's own text before the step that reads it, **DeepEval** scores Question planning, and **Developer Settings** picks the model, settings and prompt technique for every step. Yellow boxes call an LLM.

```mermaid
flowchart LR
    subgraph Candidate["Candidate input"]
        T[Job Title]
        D[Job Description · Company Introduction · CV]
        A[Answers]
    end

    subgraph Steps["Model steps"]
        TV[Job Title Variants]
        QP[Question planning]
        IV[Interviewer]
        RP[Report]
    end

    SG{{Safe guard<br/>rule checks + optional LLM check}}

    T --> SG --> TV
    D --> SG --> QP
    A --> SG --> IV
    TV --> QP
    QB[(Question Bank<br/>Anonymised Questions)] -- few-shot examples --> QP
    QP -- new Questions --> QB
    QP -- planned Questions --> IV
    IV -- transcript --> RP
    RP --> H[(Interview History<br/>Reports page)]

    EV[DeepEval<br/>LLM-as-a-judge] -. scores .-> QP
    DS[Developer Settings<br/>model · settings · technique · prompts] -. per step .-> Steps
    DS -. LLM check on/off per step .-> SG

    LG[LLM call]:::llm
    classDef llm fill:#FFE8B3,stroke:#C98A00,stroke-width:2px,color:#000
    class TV,QP,IV,RP,SG,EV llm
```

| Step | Reads | Safe guard | Evaluated |
|---|---|---|---|
| Job Title Variants | Job Title | ✓ | |
| Question planning | Job Description, Company Introduction, CV, Question Bank examples | ✓ | DeepEval |
| Interviewer | planned Questions, Answers | ✓ | |
| Report | the transcript | (Answers already checked) | |
| Safe guard | the Candidate's text | — | |

## Limits

- The CV must be a text-based PDF of 2 MB or less. For a scanned PDF, paste the text instead.
- The CV is never saved; it is kept only until the Interview Report is written.
- Real models are paid from your OpenRouter account; a 3-Question Interview costs about one cent.

## Troubleshooting

- **Developer Settings shows "Demo mode" although you set a key:** set `OPENROUTER_API_KEY` in the same terminal, then start the app again.
- **Port 8501 already in use:** add `--server.port 8502` to the run command.

## How it maps to the assignment

The course brief itself is not part of this repository.

- **OpenRouter:** `backend/shared/llm/openrouter.py`. Calls ask providers not to store data and report the real cost.
- **5 prompt techniques** (zero-shot, few-shot, chain-of-thought, role prompting, self-critique), chosen per step in Developer Settings.
- **Safe guard:** rule checks plus an optional LLM check on all Candidate text; harmful sentences are cut from the documents and harmful Answers are blocked.
- **LLM-as-a-judge (DeepEval):** scores the Question planning techniques, from Developer Settings or the command line (see `evals/README.md`).
- **Optional tasks:** all model settings as controls, a model choice per step, separate Developer Settings, structured JSON output, price display, Job Description input, and a full chatbot.

## Knowledge graph

The project has a knowledge graph of its code and docs, built with graphify: 1,409 nodes and 3,606 edges, grouped into communities such as the Safe guard, the Question Bank and the prompt techniques. Claude Code uses it to answer questions about the codebase before reading raw files.

```bash
uv tool install graphifyy                       # installs graphify
graphify update .                               # builds or refreshes graphify-out/ (no API cost)
open graphify-out/graph.html                    # the interactive graph in the browser
graphify query "how does the Safe guard work"   # ask the graph a question
```

`graphify-out/` is git-ignored, so build it once after getting the project.

## Tech stack

| Part | What is used |
|---|---|
| App | Python 3.12, Streamlit |
| Models | Jev Router, GPT-5 Mini, GPT-5 Nano, Claude Haiku 4.5, Claude Sonnet 5.5 (all via OpenRouter) |
| CV reading | pypdf |
| Evaluation | DeepEval (LLM-as-a-judge) |
| Charts | Altair, pandas |
| Interview History | one JSON file on disk, never including the CV |
| Packages | uv, exact versions in `uv.lock` |
| Tests | pytest |

Domain vocabulary: [CONTEXT.md](CONTEXT.md). Full spec: [spec.md](spec.md).
