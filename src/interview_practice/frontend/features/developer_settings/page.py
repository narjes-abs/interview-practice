"""Developer Settings page: pick a step, then set its model, LLM settings, prompt technique
and system prompt, and run its evaluation, in one box."""

from collections.abc import Callable
from dataclasses import replace

import streamlit as st

from interview_practice.backend.api import (
    GUARDED_INPUTS,
    ModelInfo,
    PracticeService,
    PromptError,
    PromptTechnique,
    Step,
    StepPrompt,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state
from interview_practice.frontend.features.developer_settings import evaluation

_EFFORTS = [None, "low", "medium", "high"]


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


def _reset(service: PracticeService, step: Step, technique: PromptTechnique, key: str) -> None:
    service.reset_prompt(step, technique)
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


def _settings_fields(step: Step, catalog: dict[str, ModelInfo]) -> None:
    settings = state.developer_settings()
    current = settings.for_step(step)
    model = st.selectbox(
        "Model", list(dict.fromkeys([current.model, *catalog])),
        key=f"model-{step.name}",
        format_func=lambda m: f"{m}  ·  {catalog[m].price_label}" if m in catalog else m,
    )
    temperature = st.slider("Temperature", 0.0, 2.0, current.temperature, 0.1,
                            key=f"temp-{step.name}")
    c, d = st.columns(2)
    max_tokens = c.number_input("Max tokens", 100, 32_000, current.max_tokens, 100,
                                key=f"max-{step.name}")
    effort = d.selectbox("Reasoning effort", _EFFORTS, _EFFORTS.index(current.reasoning_effort),
                         format_func=lambda e: e or "model default", key=f"effort-{step.name}")
    settings.steps[step] = replace(current, model=model, temperature=temperature,
                                   max_tokens=int(max_tokens), reasoning_effort=effort)
    if step in GUARDED_INPUTS:
        fields = ", ".join(GUARDED_INPUTS[step])
        action = ("asks you to rephrase an Answer that has any" if step is Step.INTERVIEWER
                  else "removes harmful sentences before this step reads it")
        settings.llm_safe_guard[step] = st.toggle(
            "LLM safe guard",
            help=f"Checks only your own text ({fields}) for prompt injection or abuse and "
                 f"{action}. Free rule checks always run.",
            **state.kept(f"llm-safe-guard-{step.name}", settings.guards_with_llm(step)))


def _prompt_editor(service: PracticeService, step: Step) -> None:
    """Pick the step's technique and see (and edit) the exact system prompt it sends."""
    settings = state.developer_settings()
    techniques = list(PromptTechnique)
    technique = st.selectbox(
        "Prompt technique", techniques, techniques.index(settings.technique_for(step)),
        format_func=lambda t: t.label, key=f"technique-{step.name}",
        help="The technique this step uses. Below is the full system prompt it sends.")
    settings.techniques[step] = technique
    prompt = service.step_prompt(step, technique)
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
            save=lambda text: service.save_prompt(step, technique, text),
            where=f"as the {step.value} prompt for {technique.label}",
            reset=(lambda: _reset(service, step, technique,
                                  f"prompt-{step.name}-{technique.value}"))
            if prompt.own else None)
    if step is Step.INTERVIEWER:
        _friendliness_editor(service)


def _friendliness_editor(service: PracticeService) -> None:
    """The behaviour rules per Friendliness, inserted where the prompt says
    `$friendliness_rules`."""
    st.markdown("**Friendliness styles**")
    prompts = service.friendliness_prompts()
    style = st.selectbox("Style", list(prompts), format_func=lambda f: f.value,
                         **state.kept("friendliness-style", next(iter(prompts))))
    _editor(prompts[style], f"friendliness-{style.value}",
            save=lambda text: service.save_friendliness_prompt(style, text),
            where="to its file")


def render() -> None:
    ds.breadcrumb("Developer", "Developer Settings")
    service = state.service()
    if service.demo_mode:
        st.info("Demo mode: no OPENROUTER_API_KEY found, so a scripted model answers. Add the key "
                "to `.streamlit/secrets.toml` or the environment to use real models.")
    else:
        st.success("Connected to OpenRouter.")

    _step_box(service)


# Each box is a fragment: changing a control reruns only that box, not the whole page.


@st.fragment
def _step_box(service: PracticeService) -> None:
    catalog = {m.id: m for m in service.available_models()}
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
            _prompt_editor(service, step)
        evaluation.render(service, step, catalog)
