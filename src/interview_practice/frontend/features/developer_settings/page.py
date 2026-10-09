"""Developer Settings page: pick a step, then set its model, LLM settings, prompt technique
and system prompt, and run its evaluation, in one box."""

from collections.abc import Callable
from dataclasses import replace

import streamlit as st

from interview_practice.backend.api import (
    GUARDED_INPUTS,
    ModelInfo,
    DeveloperTools,
    PromptError,
    PromptTechnique,
    Step,
    StepPrompt,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state
from interview_practice.frontend.features.developer_settings import evaluation

_EFFORTS = ["", "low", "medium", "high"]  # "": the model's default (a picker can't hold None)


def _message(key: str, tone: str, text: str) -> None:
    st.session_state[f"{key}-message"] = (tone, text)


def _show_message(key: str) -> None:
    message = st.session_state.pop(f"{key}-message", None)
    if message:
        tone, text = message
        # Escape "$": Streamlit reads text between two "$" as a math formula.
        (st.success if tone == "success" else st.error)(text.replace("$", r"\$"))


def _save(save: Callable[[str], None], key: str, where: str) -> None:
    try:
        save(st.session_state[key])
    except PromptError as error:
        _message(key, "error", str(error))
        return
    _message(key, "success", f"Saved {where}. The next request uses it.")


def _discard(key: str, saved_text: str) -> None:
    state.set_kept(key, saved_text)


def _reset(tools: DeveloperTools, step: Step, technique: PromptTechnique, key: str) -> None:
    tools.reset_prompt(step, technique)
    state.forget(key)  # reload the default prompt
    _message(key, "success", "Back to the default prompt.")


def _editor(prompt: StepPrompt, key: str, save: Callable[[str], None], where: str,
            reset: Callable[[], None] | None = None) -> None:
    """A text box with Save and Discard changes (and Reset to default when given)."""
    st.caption("From " + " + ".join(f"`{path}`" for path in prompt.sources))
    # An unsaved draft survives leaving the page.
    text = st.text_area(prompt.label, height=320, label_visibility="collapsed",
                        **state.kept(key, prompt.text))
    changed = text != prompt.text
    a, b, c = st.columns(3)
    a.button("Save", type="primary", disabled=not changed, key=f"{key}-save",
             on_click=_save, args=(save, key, where), use_container_width=True)
    b.button("Discard changes", disabled=not changed, key=f"{key}-discard",
             on_click=_discard, args=(key, prompt.text), use_container_width=True)
    if reset is not None:
        c.button("Reset to default", key=f"{key}-reset", on_click=reset,
                 use_container_width=True, help="Deletes this step's own version.")
    _show_message(key)


def _set_llm(step: Step, **change: object) -> None:
    settings = state.developer_settings()
    settings.steps[step] = replace(settings.for_step(step), **change)


def _set_technique(step: Step, technique: PromptTechnique) -> None:
    state.developer_settings().techniques[step] = technique


def _set_llm_safe_guard(step: Step, on: bool) -> None:
    state.developer_settings().llm_safe_guard[step] = on


def _use(step: Step, model: str, technique: PromptTechnique) -> None:
    """Make the step use this model and technique (the Evaluation's best); the pickers show
    them on this rerun."""
    _set_llm(step, model=model)
    _set_technique(step, technique)
    state.save_developer_settings()


def _settings_fields(step: Step, catalog: dict[str, ModelInfo]) -> None:
    settings = state.developer_settings()
    current = settings.for_step(step)
    st.selectbox(
        "Model", list(dict.fromkeys([*catalog, current.model])),
        format_func=lambda m: f"{m}  ·  {catalog[m].price_label}" if m in catalog else m,
        **state.setting(f"model-{step.name}", current.model,
                        lambda model: _set_llm(step, model=model)))
    st.slider("Temperature", 0.0, 2.0, step=0.1,
              **state.setting(f"temp-{step.name}", current.temperature,
                              lambda value: _set_llm(step, temperature=value)))
    c, d = st.columns(2)
    c.number_input("Max tokens", 100, 32_000, step=100,
                   **state.setting(f"max-{step.name}", current.max_tokens,
                                   lambda value: _set_llm(step, max_tokens=int(value))))
    d.selectbox("Reasoning effort", _EFFORTS, format_func=lambda e: e or "model default",
                **state.setting(f"effort-{step.name}", current.reasoning_effort or "",
                                lambda effort: _set_llm(step, reasoning_effort=effort or None)))
    if step in GUARDED_INPUTS:
        fields = ", ".join(GUARDED_INPUTS[step])
        action = ("asks you to rephrase an Answer that has any" if step is Step.INTERVIEWER
                  else "removes harmful sentences before this step reads it")
        st.toggle(
            "LLM safe guard",
            help=f"Checks only your own text ({fields}) for prompt injection or abuse and "
                 f"{action}. Free rule checks always run.",
            **state.setting(f"llm-safe-guard-{step.name}", settings.guards_with_llm(step),
                            lambda on: _set_llm_safe_guard(step, on)))


def _prompt_editor(tools: DeveloperTools, step: Step) -> None:
    """Pick the step's technique and see (and edit) the exact system prompt it sends."""
    settings = state.developer_settings()
    techniques = list(PromptTechnique)
    technique = st.selectbox(
        "Prompt technique", techniques, format_func=lambda t: t.label,
        help="The technique this step uses. Below is the full system prompt it sends.",
        **state.setting(f"technique-{step.name}", settings.technique_for(step),
                        lambda technique: _set_technique(step, technique)))
    prompt = tools.step_prompt(step, technique)
    # The technique's lines come at the end of the prompt, below the box's first view.
    if prompt.added:
        st.caption(f"What **{technique.label}** adds at the end of the prompt:")
        st.code(prompt.added, language=None, wrap_lines=True, height=160)
    else:
        st.caption(f"**{technique.label}** adds nothing: the step's prompt as it is.")
    st.markdown("**Full system prompt** (editable)")
    if prompt.own:
        st.caption("**This step's own version** for this technique.")
    else:
        st.caption("**Default:** built from the files below. Saving keeps your text as this "
                   "step's own version for this technique; other steps are not affected.")
    _editor(prompt, f"prompt-{step.name}-{technique.value}",
            save=lambda text: tools.save_prompt(step, technique, text),
            where=f"as the {step.value} prompt for {technique.label}",
            reset=(lambda: _reset(tools, step, technique,
                                  f"prompt-{step.name}-{technique.value}"))
            if prompt.own else None)
    if step is Step.INTERVIEWER:
        _friendliness_editor(tools)


def _friendliness_editor(tools: DeveloperTools) -> None:
    """The behaviour rules per Friendliness, inserted where the prompt says
    `$friendliness_rules`."""
    st.markdown("**Friendliness styles**")
    prompts = tools.friendliness_prompts()
    style = st.selectbox("Style", list(prompts), format_func=lambda f: f.value,
                         **state.kept("friendliness-style", next(iter(prompts))))
    _editor(prompts[style], f"friendliness-{style.value}",
            save=lambda text: tools.save_friendliness_prompt(style, text),
            where="to its file")


def render() -> None:
    ds.breadcrumb("Developer", "Developer Settings")
    tools = state.developer_tools()
    if tools.demo_mode:
        st.info("Demo mode: no OPENROUTER_API_KEY found, so a scripted model answers. Add the key "
                "to `.streamlit/secrets.toml` or the environment to use real models.")
    else:
        st.success("Connected to OpenRouter.")

    _step_box(tools)


# Each box is a fragment: changing a control reruns only that box, not the whole page.


@st.fragment
def _step_box(tools: DeveloperTools) -> None:
    catalog = {m.id: m for m in tools.available_models()}
    with ds.card("step-settings"):
        ds.section_title("Step settings", hint="choose a step, then set it")
        step = st.selectbox("Step", list(Step), format_func=lambda s: s.value,
                            **state.kept("dev-step", Step.INTERVIEWER))
        st.caption(step.help)
        left, right = st.columns([5, 7], gap="large")
        with left:
            _settings_fields(step, catalog)
        with right, st.expander("System prompt", icon=":material/description:",
                                **state.kept("dev-prompt-open", False)):
            _prompt_editor(tools, step)
        evaluation.render(tools, step, catalog, use=_use)
