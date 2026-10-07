"""Evaluation section of Developer Settings: run DeepEval for the selected step and see the
results. Steps without an evaluation show the section greyed out."""

import streamlit as st

from interview_practice.backend.api import (
    DEFAULT_JUDGE,
    EVALUATED_STEPS,
    METRICS,
    EvaluationRun,
    ModelInfo,
    PracticeService,
    PromptTechnique,
    Step,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state
from interview_practice.frontend.background_job import BackgroundJob

_LABELS = {t.value: t.label for t in PromptTechnique}


def render(service: PracticeService, step: Step, catalog: dict[str, ModelInfo]) -> None:
    st.divider()
    ds.section_title("Evaluation", hint="DeepEval · a judge model scores this step's output")
    if step not in EVALUATED_STEPS:
        st.caption("No DeepEval evaluation for this step yet. Question planning has one.")
    elif service.demo_mode:
        st.caption("Evaluation needs real models: add an OpenRouter key (demo mode is on).")
    disabled = step not in EVALUATED_STEPS or service.demo_mode
    job = state.evaluation_job(step)
    running = job is not None and job.running

    left, right = st.columns(2, gap="large")
    with left:
        judges = list(dict.fromkeys([DEFAULT_JUDGE, *catalog]))
        judge = st.selectbox(
            "Judge model", judges, disabled=disabled or running,
            **state.kept(f"judge-{step.name}", DEFAULT_JUDGE),
            format_func=lambda m: f"{m}  ·  {catalog[m].price_label}" if m in catalog else m,
            help="Scores the output. Pick another model family than the one being judged.")
        techniques = st.multiselect(
            "Techniques to compare", list(PromptTechnique),
            format_func=lambda t: t.label,
            **state.kept(f"eval-techniques-{step.name}", list(PromptTechnique)),
            disabled=disabled or running)
        if not disabled:
            st.caption(_estimate(service, step, judge, len(techniques)))
        if st.button("Run evaluation", type="primary", icon=":material/fact_check:",
                     disabled=disabled or running or not techniques, key=f"eval-run-{step.name}"):
            state.set_evaluation_job(step, BackgroundJob.launch(
                lambda progress: service.evaluate(step, judge, techniques, progress)))
            st.rerun()
    with right:
        if running:
            _progress(step, [t.label for t in techniques])
        elif job is not None and job.error is not None:
            st.error(f"The evaluation stopped: {job.error}")
    _results(service, step)


def _estimate(service: PracticeService, step: Step, judge: str, techniques: int) -> str:
    cases, usd = service.evaluation_estimate(step, judge, techniques)
    price = f"about ${usd:.2f}" if usd is not None else "price varies (router model)"
    minutes = techniques / 2  # measured: about 30 s per technique (setups run in parallel)
    duration = "under a minute" if minutes < 1 else f"about {minutes:.0f}–{minutes + 1:.0f} min"
    noun = "technique" if techniques == 1 else "techniques"
    return f"{cases} cases ({techniques} {noun} × the test setups) · {price} · {duration}"


@st.fragment(run_every=1)
def _progress(step: Step, labels: list[str]) -> None:
    job = state.evaluation_job(step)
    if job is None or job.finished:
        st.rerun(scope="app")
    with ds.card("evaluation-progress"):
        ds.section_title("Evaluating…", hint="you can leave this page; it keeps running")
        ds.steps([f"Plan and judge with {label}" for label in labels],
                 done=max(len(job.steps) - 1, 0))


def _results(service: PracticeService, step: Step) -> None:
    runs = service.evaluation_runs(step)
    if not runs:
        if step in EVALUATED_STEPS:
            st.caption("No saved runs yet.")
        return
    run = runs[0]
    if len(runs) > 1:
        chosen = st.selectbox("Run", range(len(runs)), key=f"eval-run-pick-{step.name}",
                              format_func=lambda i: _run_label(runs[i]))
        run = runs[chosen]
    else:
        st.caption(_run_label(run))
    _summary_table(run)
    _details(run)


def _run_label(run: EvaluationRun) -> str:
    when = run.started_at.replace("T", " ")[:16]
    return f"{when} · planner {run.planning['model']} · judge {run.judge_model} · ${run.cost_usd:.3f}"


def _summary_table(run: EvaluationRun) -> None:
    rows = []
    for technique, scores in run.summary().items():
        row = {"Technique": _LABELS.get(technique, technique)}
        if run.prompts.get(technique, {}).get("own_version"):
            row["Technique"] += " (own prompt)"
        for key, (average, pass_rate) in scores.items():
            row[METRICS[key]] = f"{average:.2f} · {pass_rate:.0%} pass"
        rows.append(row)
    st.dataframe(rows, hide_index=True, use_container_width=True)
    st.caption(f"Score 0–1 averaged over the test setups; a case passes at {run.threshold}.")


def _details(run: EvaluationRun) -> None:
    with st.expander("Each case, with the judge's reasons"):
        for case in run.cases:
            st.markdown(f"**{_LABELS.get(case.technique, case.technique)} · {case.setup}**")
            if case.error:
                st.error(case.error)
            for question in case.questions:
                st.markdown(f"- {question}")
            for key, score in case.scores.items():
                mark = "✅" if score.passed else "❌"
                st.caption(f"{mark} {METRICS[key]} {score.score:.2f}: {score.reason}")
