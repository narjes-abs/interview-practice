"""Evaluation section of Developer Settings: run DeepEval for the selected step and see the
results. Steps without an evaluation show the section greyed out."""

from collections.abc import Callable

import altair as alt
import pandas as pd
import streamlit as st

from interview_practice.backend.api import (
    DEFAULT_EVALUATED_TECHNIQUES,
    DEFAULT_JUDGE,
    EVALUATED_STEPS,
    JUDGED_METRICS,
    METRICS,
    METRICS_VERSION,
    CaseResult,
    Comparison,
    EvaluationRun,
    ModelInfo,
    DeveloperTools,
    PromptTechnique,
    Step,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state
from interview_practice.frontend.background import watch

_LABELS = {t.value: t.label for t in PromptTechnique}


Use = Callable[[Step, str, PromptTechnique], None]  # make a step use a model and technique


def render(tools: DeveloperTools, step: Step, catalog: dict[str, ModelInfo], use: Use) -> None:
    st.divider()
    ds.section_title("Evaluation", hint="DeepEval · a judge model scores this step")
    if step not in EVALUATED_STEPS:
        st.caption("No DeepEval evaluation for this step yet. Question planning has one.")
    elif tools.demo_mode:
        st.caption("Evaluation needs real models: add an OpenRouter key (demo mode is on).")
    disabled = step not in EVALUATED_STEPS or tools.demo_mode
    job = state.job(state.EVALUATION, step)
    running = state.is_running(state.EVALUATION, step)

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
            **state.kept(f"eval-techniques-{step.name}", list(DEFAULT_EVALUATED_TECHNIQUES)),
            disabled=disabled or running)
        setups = _setup_ticks(tools, step, disabled or running)
        if not disabled and setups:
            st.caption(_estimate(tools, step, judge, len(techniques), len(setups)))
        elif not disabled:
            st.caption(":red[Tick at least 1 setup.]")
        if st.button("Run evaluation", type="primary", icon=":material/fact_check:",
                     disabled=disabled or running or not techniques or not setups,
                     key=f"eval-run-{step.name}"):
            state.launch_job(
                state.EVALUATION,
                lambda progress: tools.evaluate(step, judge, techniques, progress, setups),
                key=step)
            st.rerun()
    with right:
        if running:  # the page reruns when it is done
            labels = [t.label for t in techniques]
            watch.while_running(lambda: state.is_running(state.EVALUATION, step),
                                lambda: _progress(step, labels))
        elif job is not None and job.error is not None:
            st.error(f"The evaluation stopped: {job.error}")
    _results(tools, step, use)


def _setup_ticks(tools: DeveloperTools, step: Step, disabled: bool) -> list[str]:
    """One tick box per test setup, only the first ticked at first (a cheap run); returns the
    ticked names."""
    st.caption("Test setups to run")
    return [name for i, name in enumerate(tools.evaluation_setup_names())
            if st.checkbox(name, disabled=disabled,
                           **state.kept(f"eval-setup-{step.name}-{name}", i == 0))]


def _estimate(tools: DeveloperTools, step: Step, judge: str, techniques: int,
              setups: int) -> str:
    cases, usd = tools.evaluation_estimate(step, judge, techniques, setups)
    price = f"about ${usd:.2f}" if usd is not None else "price varies (router model)"
    minutes = techniques / 2  # measured: about 30 s per technique (setups run in parallel)
    low = int(minutes)  # not round(): it rounds 1.5 and 2.5 to the same number
    duration = "under a minute" if low < 1 else f"about {low}–{low + 1} min"
    noun = "technique" if techniques == 1 else "techniques"
    setup_noun = "setup" if setups == 1 else "setups"
    return (f"{cases} {'case' if cases == 1 else 'cases'} ({techniques} {noun} × {setups} "
            f"{setup_noun}) · {price} · {duration}")


def _progress(step: Step, labels: list[str]) -> None:
    job = state.job(state.EVALUATION, step)
    with ds.card("evaluation-progress"):
        ds.section_title("Evaluating…", hint="you can leave this page; it keeps running")
        ds.steps([f"Plan and judge with {label}" for label in labels],
                 done=max(len(job.steps) - 1, 0))


def _results(tools: DeveloperTools, step: Step, use: Use) -> None:
    runs = tools.evaluation_runs(step)
    if not runs:
        if step in EVALUATED_STEPS:
            st.caption("No saved runs yet.")
        return
    comparison = tools.evaluation_comparison(runs)
    if comparison:
        st.altair_chart(_chart(comparison, runs[0].threshold), use_container_width=True)
        _use_best(step, comparison, use)
    else:
        st.caption("No run with the current metrics yet. Run the evaluation to fill the chart.")
    st.caption(f"Saved runs ({len(runs)}), newest first")
    for run in runs:
        with st.expander(_run_label(run),
                         **state.kept(f"eval-run-open-{step.name}-{run.started_at}", False)):
            _cases(run, f"eval-run-tab-{step.name}-{run.started_at}")


# Left to right: the least extra instruction first, so the x-axis always reads the same way.
_TECHNIQUE_ORDER = [PromptTechnique.ZERO_SHOT, PromptTechnique.FEW_SHOT,
                    PromptTechnique.ROLE_PROMPTING, PromptTechnique.CHAIN_OF_THOUGHT,
                    PromptTechnique.SELF_CRITIQUE]


def _charted(comparison: list[Comparison]) -> list[Comparison]:
    return [row for row in comparison if row.technique in {t.value for t in _TECHNIQUE_ORDER}]


def _use_best(step: Step, comparison: list[Comparison], use: Use) -> None:
    """The chart's best model and technique, and a button that makes the step use them."""
    charted = _charted(comparison)
    if not charted:
        return
    best = max(charted, key=lambda row: row.overall)
    technique = PromptTechnique(best.technique)
    settings = state.developer_settings()
    in_use = (settings.for_step(step).model, settings.technique_for(step)) == (best.model,
                                                                               technique)
    left, right = st.columns([3, 2], vertical_alignment="center")
    left.caption(f"Best: {_model_name(best.model)} · {technique.label} · {best.overall:.2f}")
    if in_use:
        right.caption(f":material/check: {step.value} uses this")
    else:
        right.button(f"Use for {step.value}", icon=":material/check:",
                     key=f"eval-use-best-{step.name}", use_container_width=True,
                     on_click=_apply, args=(use, step, best.model, technique))
    applied = st.session_state.pop(f"eval-applied-{step.name}", None)
    if applied:
        st.success(applied)


def _apply(use: Use, step: Step, model: str, technique: PromptTechnique) -> None:
    use(step, model, technique)
    st.session_state[f"eval-applied-{step.name}"] = (
        f"{step.value} now uses {_model_name(model)} with {technique.label}.")


def _model_name(model: str) -> str:
    return model.split("/")[-1]


def _chart(comparison: list[Comparison], threshold: float) -> alt.LayerChart:
    """One line per model across the prompt techniques; the height is the average of the
    G-Eval metrics. Hovering a dot lists each metric. The best dot is ringed."""
    order = [_LABELS[t.value] for t in _TECHNIQUE_ORDER]
    rows = [{
        "Model": _model_name(row.model), "Technique": _LABELS.get(row.technique, row.technique),
        "G-Eval score": round(row.overall, 3),
        **{METRICS[key]: round(row.scores[key], 2) for key in JUDGED_METRICS if key in row.scores},
        "Pass rate": f"{row.pass_rate:.0%}", "Cases": row.cases,
    } for row in _charted(comparison)]
    data = pd.DataFrame(rows)
    models = sorted(data["Model"].unique())
    colour = alt.Color("Model:N", sort=models, legend=alt.Legend(orient="bottom", title=None),
                       scale=alt.Scale(domain=models, range=list(ds.LIGHT.chart.series[:len(models)])))
    x = alt.X("Technique:N", sort=order, title=None, scale=alt.Scale(paddingOuter=0.3),
              axis=alt.Axis(labelAngle=0, labelLimit=140))
    floor = max(0.0, min(0.5, int(data["G-Eval score"].min() * 10) / 10 - 0.1))
    scale = alt.Scale(domain=[floor, 1.0], zero=False)  # shared by every layer
    y = alt.Y("G-Eval score:Q", title="G-Eval score (average of 3 metrics)", scale=scale)
    tooltip = ["Model", "Technique", alt.Tooltip("G-Eval score:Q", format=".2f"),
               *[alt.Tooltip(f"{METRICS[key]}:Q", format=".2f") for key in JUDGED_METRICS],
               "Pass rate", "Cases"]
    base = alt.Chart(data).encode(x=x, y=y, color=colour)
    lines = base.mark_line(strokeWidth=2)
    dots = base.mark_point(filled=True, size=90, opacity=1).encode(tooltip=tooltip)
    # Model names at the end of each line, in text colour (the line colour is the legend).
    last = data.assign(position=data["Technique"].map(order.index)).sort_values(
        "position").groupby("Model", as_index=False).last()
    names = alt.Chart(last).mark_text(align="left", dx=10, fontSize=12).encode(
        x=alt.X("Technique:N", sort=order), y=y, text="Model:N")
    best = data.loc[data["G-Eval score"].idxmax()]
    best_data = pd.DataFrame([{
        "Technique": best["Technique"], "G-Eval score": best["G-Eval score"],
        "Note": f"BestPlanner: {best['Model']} · {best['Technique']} {best['G-Eval score']:.2f}"}])
    right = order.index(best["Technique"]) > len(order) / 2
    ring = alt.Chart(best_data).mark_point(size=420, filled=False, strokeWidth=2).encode(
        x=alt.X("Technique:N", sort=order), y=y)
    note = alt.Chart(best_data).mark_text(
        dy=-24, align="right" if right else "left", fontWeight="bold", fontSize=12).encode(
        x=alt.X("Technique:N", sort=order), y=y, text="Note:N")
    pass_mark = alt.Chart(pd.DataFrame({"y": [threshold]})).mark_rule(
        strokeDash=[4, 4], color=ds.LIGHT.chart.reference_line).encode(y=alt.Y("y:Q", scale=scale))
    return (pass_mark + lines + dots + names + ring + note).properties(
        height=340, padding={"right": 110, "top": 20}).configure_view(stroke=None)


def _short_model(model: str) -> str:
    """`anthropic/claude-haiku-4.5` -> `haiku-4.5`, `openai/gpt-5-nano` -> `gpt-5-nano`."""
    return model.split("/")[-1].removeprefix("claude-")


def _picked(requested: str, answered: list[str]) -> str:
    """`jev-router → deepseek-v4.1-flash` when a router picked other models, else the name."""
    picked = [_short_model(m) for m in answered if m != requested]
    return f"{_short_model(requested)} → {', '.join(picked)}" if picked else _short_model(requested)


def _run_label(run: EvaluationRun) -> str:
    when = run.started_at.replace("T", " ")[:16]
    old = "" if run.metrics_version == METRICS_VERSION else " | old metrics"
    return (f"{when} | planner: {_picked(run.planning['model'], run.planners_used)} | "
            f"judge: {_picked(run.judge_model, run.judges_used)} | ${run.cost_usd:.3f}{old}")


def _cases(run: EvaluationRun, key: str) -> None:
    """One tab per technique (its name is the title); a tab shows one small card per test
    setup: its G-Eval scores and one short overall reasoning."""
    techniques = list(dict.fromkeys(case.technique for case in run.cases))
    if not techniques:
        return
    labels = [_LABELS.get(t, t) for t in techniques]
    for technique, tab in zip(techniques, st.tabs(labels, **state.kept(key, labels[0]))):
        with tab:
            cases = [c for c in run.cases if c.technique == technique]
            for row in range(0, len(cases), 2):
                for column, case in zip(st.columns(2), cases[row:row + 2]):
                    with column, st.container(border=True):
                        _case_card(case, run.threshold, run.planning["model"])


def _case_card(case: CaseResult, pass_mark: float, planner: str) -> None:
    st.markdown(f"**{case.setup}**")
    if case.planned_by and case.planned_by != planner:  # a router picked the model
        st.caption(f"Planned by {_short_model(case.planned_by)}")
    if case.error:
        st.error(case.error)
        return
    ds.score_table([(METRICS[k], case.scores[k].score) for k in JUDGED_METRICS
                    if k in case.scores], pass_mark)
    if case.summary:
        st.caption(case.summary)
