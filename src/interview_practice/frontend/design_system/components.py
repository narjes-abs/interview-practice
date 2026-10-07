"""Reusable UI components.

Each component has a pure `*_html` builder (easy to test, escapes all text) and a
thin Streamlit wrapper that renders it. Every piece of text is escaped, because
labels can come from Candidate input.
"""

import base64
from collections.abc import Sequence
from html import escape

import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from interview_practice.frontend.design_system.tokens import LIGHT, DesignTokens


# ---------- Pure HTML builders ----------


def badge_html(label: str, tone: str = "primary", tokens: DesignTokens = LIGHT) -> str:
    colours = tokens.tone(tone)
    return (
        f'<span class="ds-badge" style="color:{colours.text};background:{colours.background}">'
        f"{escape(label)}</span>"
    )


def chips_html(labels: Sequence[str]) -> str:
    items = "".join(f'<span class="ds-chip">{escape(label)}</span>' for label in labels)
    return f'<div class="ds-chips">{items}</div>'


def stat_html(value: str | int | float, label: str, unit: str = "") -> str:
    unit_html = f'<span class="ds-stat__unit">{escape(unit)}</span>' if unit else ""
    return (
        '<div class="ds-stat">'
        f'<span class="ds-stat__value">{escape(str(value))}{unit_html}</span>'
        f'<span class="ds-stat__label">{escape(label)}</span>'
        "</div>"
    )


def breadcrumb_html(trail: Sequence[str]) -> str:
    *parents, current = trail
    parts = [f"<span>{escape(item)}</span><span>›</span>" for item in parents]
    parts.append(f'<span class="ds-breadcrumb__current">{escape(current)}</span>')
    return f'<nav class="ds-breadcrumb">{"".join(parts)}</nav>'


def banner_html(title: str, subtitle: str = "", badge: str | None = None,
                tokens: DesignTokens = LIGHT) -> str:
    badge_part = badge_html(badge, tokens=tokens) if badge else ""
    subtitle_part = f'<p class="ds-banner__subtitle">{escape(subtitle)}</p>' if subtitle else ""
    return (
        '<div class="ds-banner"><div>'
        f'<h2 class="ds-banner__title">{escape(title)}{badge_part}</h2>'
        f"{subtitle_part}</div></div>"
    )


def field_html(label: str, value: str) -> str:
    return (
        '<div class="ds-field">'
        f'<div class="ds-field__label">{escape(label)}</div>'
        f'<div class="ds-field__value">{escape(value)}</div>'
        "</div>"
    )


def section_title_html(text: str, hint: str = "") -> str:
    hint_part = f' <span class="ds-muted">{escape(hint)}</span>' if hint else ""
    return f'<div class="ds-section-title">{escape(text)}{hint_part}</div>'


def swatch_html(name: str, colour: str, text_colour: str | None = None) -> str:
    """A colour sample with its token name and hex value. Pass `text_colour` for a tone pair."""
    sample = "Aa" if text_colour else ""
    text_style = f";color:{escape(text_colour)}" if text_colour else ""
    return (
        '<div class="ds-swatch">'
        f'<div class="ds-swatch__sample" style="background:{escape(colour)}{text_style}">'
        f"{sample}</div>"
        f'<div class="ds-swatch__name">{escape(name)}</div>'
        f'<div class="ds-swatch__value">{escape(colour)}</div>'
        "</div>"
    )


def steps_html(steps: Sequence[str], done: int, tokens: DesignTokens = LIGHT) -> str:
    """A checklist of steps: the first `done` are ticked, the next one spins, the rest wait."""
    success, primary = tokens.tone("success"), tokens.palette.primary
    items = []
    for i, step in enumerate(steps):
        if i < done:
            state = "done"
            icon = (f'<span class="ds-step__icon" style="color:{success.text};'
                    f'background:{success.background}">✓</span>')
        elif i == done:
            state = "current"
            icon = (f'<span class="ds-step__icon ds-step__icon--spin" style="border-color:'
                    f'{primary};border-top-color:transparent"></span>')
        else:
            state = "pending"
            icon = '<span class="ds-step__icon ds-step__icon--empty"></span>'
        items.append(f'<li class="ds-step ds-step--{state}">{icon}'
                     f'<span class="ds-step__label">{escape(step)}</span></li>')
    return f'<ol class="ds-steps">{"".join(items)}</ol>'


def score_table_html(rows: Sequence[tuple[str, float]], pass_mark: float = 0.7,
                     tokens: DesignTokens = LIGHT) -> str:
    """A small table of names and scores from 0 to 1; scores under the pass mark show in
    the danger colour."""
    danger = tokens.tone("danger").text
    body = []
    for label, score in rows:
        style = f' style="color:{danger}"' if score < pass_mark else ""
        body.append(f'<tr><td class="ds-scores__label">{escape(label)}</td>'
                    f'<td class="ds-scores__value"{style}>{score:.2f}</td></tr>')
    return f'<table class="ds-scores">{"".join(body)}</table>'


# ---------- Streamlit wrappers ----------


def required(label: str) -> str:
    """A widget label with a red star, e.g. `st.text_input(ds.required("Job Title"))`.

    Streamlit labels accept Markdown; `:red[...]` uses the theme's redColor (the danger tone).
    """
    return f"{label} :red[\\*]"


def card(key: str) -> DeltaGenerator:
    """A white rounded card. Use as `with card("stats"):`. Keys must be unique per page."""
    return st.container(key=f"card-{key}")


def badge(label: str, tone: str = "primary") -> None:
    st.html(badge_html(label, tone))


def chips(labels: Sequence[str]) -> None:
    st.html(chips_html(labels))


def stat_tile(value: str | int | float, label: str, unit: str = "") -> None:
    st.html(stat_html(value, label, unit))


def breadcrumb(*trail: str) -> None:
    st.html(breadcrumb_html(trail))


def banner(title: str, subtitle: str = "", badge: str | None = None) -> None:
    st.html(banner_html(title, subtitle, badge))


def steps(items: Sequence[str], done: int) -> None:
    st.html(steps_html(items, done))


def info_field(label: str, value: str) -> None:
    st.html(field_html(label, value))


def section_title(text: str, hint: str = "") -> None:
    st.html(section_title_html(text, hint))


def score_gauge_html(score: float, maximum: float = 100, tokens: DesignTokens = LIGHT) -> str:
    """A semicircle gauge with rounded ends and a big centred number, like the 'Aspect Score' card.

    The arc is an SVG image (st.html strips inline <svg>); the number is HTML so it uses Inter.
    """
    p = tokens.palette
    share = max(0.0, min(score / maximum, 1.0)) * 100 if maximum else 0.0
    arc = "M 20 100 A 80 80 0 0 1 180 100"
    value_arc = (
        f'<path d="{arc}" pathLength="100" stroke="{p.primary}" stroke-width="20" '
        f'stroke-linecap="round" fill="none" stroke-dasharray="{share:g} 100"/>'
        if share else ""
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 116">'
        f'<path d="{arc}" stroke="{p.track}" stroke-width="20" stroke-linecap="round" fill="none"/>'
        f"{value_arc}</svg>"
    )
    image = base64.b64encode(svg.encode()).decode()
    return (
        f'<div class="ds-gauge" role="img" aria-label="Score {score:g} of {maximum:g}">'
        f'<img src="data:image/svg+xml;base64,{image}" alt="">'
        f'<span class="ds-gauge__value">{score:g}</span>'
        "</div>"
    )


def score_gauge(score: float, maximum: float = 100) -> None:
    st.html(score_gauge_html(score, maximum))


def score_table(rows: Sequence[tuple[str, float]], pass_mark: float = 0.7) -> None:
    st.html(score_table_html(rows, pass_mark))
