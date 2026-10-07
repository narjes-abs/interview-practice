"""Design-system gallery: the colour palette, the font, and every component with an example."""

from dataclasses import fields

import streamlit as st

from interview_practice.frontend import design_system as ds
from interview_practice.frontend.design_system.tokens import LIGHT


def render() -> None:
    ds.breadcrumb("Developer", "Design system")
    colours, font = st.columns([3, 2], gap="medium")
    with colours:
        _colours()
    with font:
        _typography()
    _components()


def _colours() -> None:
    palette, tones = LIGHT.palette, LIGHT.tones
    with ds.card("colours"):
        ds.section_title("Colours")
        st.html(_swatches((f.name, getattr(palette, f.name), None) for f in fields(palette)))
        ds.section_title("Tones", hint="badge text on background")
        st.html(_swatches(
            (f.name, getattr(tones, f.name).background, getattr(tones, f.name).text)
            for f in fields(tones)
        ))


def _swatches(items) -> str:
    cells = "".join(ds.components.swatch_html(*item) for item in items)
    return f'<div class="ds-swatches">{cells}</div>'


def _typography() -> None:
    t = LIGHT.typography
    with ds.card("font"):
        ds.section_title(f"Font: {t.family}", hint=f"Google Fonts · base {t.base_size_px}px")
        st.html(
            '<div style="font-size:1.5rem;font-weight:700">Banner title · 700</div>'
            '<div style="font-size:0.95rem;font-weight:600">Section title · 600</div>'
            '<div style="font-weight:500">Field value · 500</div>'
            f'<div>Body text · 400 · {t.base_size_px}px</div>'
            '<div class="ds-muted">Muted label · 400</div>'
        )


def _components() -> None:
    st.subheader("Components")
    left, right = st.columns(2, gap="medium")

    with left:
        _example("Banner", 'ds.banner(title, subtitle, badge="Badge")',
                 lambda: ds.banner("Title", "Subtitle", badge="Badge"))
        _example("Badge", "ds.badge(label, tone)", lambda: st.html(" ".join(
            ds.components.badge_html(tone.capitalize(), tone)
            for tone in ["primary", "success", "warning", "danger", "neutral"]
        )))
        _example("Chips", "ds.chips([...])",
                 lambda: ds.chips(["Chip 1", "Chip 2", "Chip 3"]))
        _example("Info field", "ds.info_field(label, value)",
                 lambda: ds.info_field("Label", "Value"))
        _example("Breadcrumb", "ds.breadcrumb(*trail)",
                 lambda: ds.breadcrumb("Parent", "Current"))
        _example("Steps", "ds.steps(items, done)",
                 lambda: ds.steps(["Done step", "Current step", "Next step"], done=1))

    with right:
        _example("Score gauge", "ds.score_gauge(score, maximum)",
                 lambda: ds.score_gauge(75))
        _example("Score table", "ds.score_table(rows, pass_mark)",
                 lambda: ds.score_table([("Relevance", 1.0), ("Focus", 0.3)]))
        _example("Controls", 'st.text_input(ds.required("Label")) · st.segmented_control · '
                 "st.button", _controls)
        _example("Messages", "st.error · st.warning · st.info · st.success", _messages)


def _example(name: str, call: str, show) -> None:
    with ds.card(f"example-{name}"):
        ds.section_title(name)
        show()
        with st.expander("Code"):
            st.code(call, language="python")


def _controls() -> None:
    st.text_input(ds.required("Label"), placeholder="Placeholder")
    st.caption(":red[*] required")
    st.segmented_control("Label", ["Option 1", "Option 2", "Option 3"], default="Option 1")
    a, b = st.columns(2)
    a.button("Primary", type="primary", use_container_width=True)
    b.button("Secondary", use_container_width=True)


def _messages() -> None:
    st.error("Error message")
    st.warning("Warning message")
    st.info("Info message")
    st.success("Success message")
