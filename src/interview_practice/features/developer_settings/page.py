"""Developer Settings page: models and LLM settings per step, prompt technique, guard."""

from dataclasses import replace

import httpx
import streamlit as st

from interview_practice.core.model_catalog import ModelInfo, fetch_models
from interview_practice.features.developer_settings.model import SUGGESTED_MODELS, Step
from interview_practice.features.interview.question_planner import PromptTechnique
from interview_practice.ui import design_system as ds
from interview_practice.ui import state

_EFFORTS = [None, "low", "medium", "high"]


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _catalog() -> dict[str, ModelInfo]:
    try:
        return {m.id: m for m in fetch_models()}
    except httpx.HTTPError:
        return {}


def _model_options(catalog: dict[str, ModelInfo], current: str) -> list[str]:
    ordered = list(dict.fromkeys([current, *SUGGESTED_MODELS, *catalog]))
    return ordered


def _step_controls(step: Step, catalog: dict[str, ModelInfo]) -> None:
    settings = state.developer_settings()
    current = settings.for_step(step)
    with ds.card(f"step-{step.name.lower()}"):
        ds.section_title(step.value, hint=step.help)
        model = st.selectbox(
            "Model", _model_options(catalog, current.model), key=f"model-{step.name}",
            format_func=lambda m: f"{m}  ·  {catalog[m].price_label}" if m in catalog else m,
        )
        a, b = st.columns(2)
        temperature = a.slider("Temperature", 0.0, 2.0, current.temperature, 0.1,
                               key=f"temp-{step.name}")
        top_p = b.slider("Top P", 0.0, 1.0, current.top_p, 0.05, key=f"top-p-{step.name}")
        c, d = st.columns(2)
        max_tokens = c.number_input("Max tokens", 100, 32_000, current.max_tokens, 100,
                                    key=f"max-{step.name}")
        effort = d.selectbox("Reasoning effort", _EFFORTS, _EFFORTS.index(current.reasoning_effort),
                             format_func=lambda e: e or "model default", key=f"effort-{step.name}")
    settings.steps[step] = replace(current, model=model, temperature=temperature, top_p=top_p,
                                   max_tokens=int(max_tokens), reasoning_effort=effort)


def render() -> None:
    ds.breadcrumb("Developer Settings")
    services = state.services()
    if services.demo_mode:
        st.info("Demo mode: no OPENROUTER_API_KEY found, so a scripted model answers. Add the key "
                "to `.streamlit/secrets.toml` or the environment to use real models.")
    else:
        st.success("Connected to OpenRouter.")

    settings = state.developer_settings()
    with ds.card("general"):
        ds.section_title("Prompting and safety")
        settings.technique = st.selectbox(
            "Question planning technique", list(PromptTechnique),
            index=list(PromptTechnique).index(settings.technique), format_func=lambda t: t.label,
            help="Five system prompts with different techniques, for comparison.",
        )
        settings.use_llm_guard = st.toggle(
            "LLM security check", settings.use_llm_guard,
            help="Rule checks always run. This adds a model check of every Candidate text.")
        with st.expander("Show the selected system prompt"):
            st.code(services.prompts.raw("question_generation", settings.technique.value),
                    language="markdown")

    catalog = _catalog()
    if not catalog:
        st.warning("Could not load the live model list; showing suggested models only.")
    left, right = st.columns(2, gap="medium")
    for i, step in enumerate(Step):
        with left if i % 2 == 0 else right:
            _step_controls(step, catalog)
