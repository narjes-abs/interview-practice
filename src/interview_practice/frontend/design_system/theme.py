"""Apply the design system to a Streamlit page."""

from functools import cache
from pathlib import Path

import streamlit as st

from interview_practice.frontend.design_system.tokens import LIGHT, DesignTokens

_STYLESHEET = Path(__file__).resolve().parent / "styles.css"


@cache
def _stylesheet() -> str:
    return _STYLESHEET.read_text(encoding="utf-8")


def css_variables(tokens: DesignTokens) -> str:
    """Render the tokens as CSS custom properties on :root."""
    p, s, sp, t = tokens.palette, tokens.shape, tokens.spacing, tokens.typography
    variables = {
        "primary": p.primary,
        "primary-strong": p.primary_strong,
        "primary-soft": p.primary_soft,
        "gradient-start": p.gradient_start,
        "gradient-end": p.gradient_end,
        "background": p.background,
        "surface": p.surface,
        "border": p.border,
        "text": p.text,
        "text-muted": p.text_muted,
        "radius-card": f"{s.radius_card_px}px",
        "radius-control": f"{s.radius_control_px}px",
        "radius-pill": f"{s.radius_pill_px}px",
        "shadow-card": s.shadow_card,
        "space-xs": f"{sp.xs_px}px",
        "space-sm": f"{sp.sm_px}px",
        "space-md": f"{sp.md_px}px",
        "space-lg": f"{sp.lg_px}px",
        "stat-value-size": f"{t.stat_value_size_px}px",
    }
    body = "\n".join(f"  --ds-{name}: {value};" for name, value in variables.items())
    return f":root {{\n{body}\n}}"


def apply_theme(tokens: DesignTokens = LIGHT) -> None:
    """Inject the token variables and the stylesheet. Call once at the top of every page."""
    st.html(f"<style>{css_variables(tokens)}\n{_stylesheet()}</style>")
