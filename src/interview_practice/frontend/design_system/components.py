"""Reusable UI components.

Each component has a pure `*_html` builder (easy to test, escapes all text) and a
thin Streamlit wrapper that renders it. Every piece of text is escaped, because
labels can come from Candidate input.
"""

from collections.abc import Sequence
from html import escape

import plotly.graph_objects as go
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


# ---------- Streamlit wrappers ----------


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


def info_field(label: str, value: str) -> None:
    st.html(field_html(label, value))


def section_title(text: str, hint: str = "") -> None:
    st.html(section_title_html(text, hint))


def score_gauge_figure(score: float, maximum: float = 100,
                       tokens: DesignTokens = LIGHT) -> go.Figure:
    """A semicircle gauge with a big centred number, like the 'Aspect Score' card."""
    p = tokens.palette
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"font": {"size": 44, "color": p.text, "family": tokens.typography.family}},
            gauge={
                "shape": "angular",
                "axis": {"range": [0, maximum], "visible": False},
                "bar": {"color": p.primary, "thickness": 0.28},
                "bgcolor": p.track,
                "borderwidth": 0,
            },
        )
    )
    figure.update_layout(
        height=190,
        margin={"t": 10, "b": 0, "l": 20, "r": 20},
        paper_bgcolor="rgba(0,0,0,0)",
        font={"family": tokens.typography.family},
    )
    return figure


def score_gauge(score: float, maximum: float = 100, key: str | None = None) -> None:
    st.plotly_chart(score_gauge_figure(score, maximum), config={"displayModeBar": False},
                    key=key)
