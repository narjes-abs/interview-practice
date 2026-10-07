import base64
import re
import tomllib
from dataclasses import fields

import pytest

from pathlib import Path

from interview_practice.frontend.design_system import components
from interview_practice.frontend.design_system.theme import css_variables
from interview_practice.frontend.design_system.tokens import LIGHT

PROJECT_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").exists())

HEX = re.compile(r"^#[0-9A-F]{6}$")


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(a: str, b: str) -> float:
    high, low = sorted([_luminance(a), _luminance(b)], reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_palette_colours_are_uppercase_hex():
    for f in fields(LIGHT.palette):
        assert HEX.match(getattr(LIGHT.palette, f.name)), f.name


def test_streamlit_config_mirrors_tokens():
    theme = tomllib.loads((PROJECT_ROOT / ".streamlit/config.toml").read_text())["theme"]
    p = LIGHT.palette
    assert theme["primaryColor"] == p.primary
    assert theme["backgroundColor"] == p.background
    assert theme["secondaryBackgroundColor"] == p.surface
    assert theme["textColor"] == p.text
    assert theme["borderColor"] == p.border
    assert theme["baseFontSize"] == LIGHT.typography.base_size_px
    assert theme["baseRadius"] == f"{LIGHT.shape.radius_control_px}px"
    assert theme["font"] == f"{LIGHT.typography.family}:{LIGHT.typography.google_font_url}"
    assert theme["redColor"] == LIGHT.tones.danger.text
    assert theme["yellowColor"] == LIGHT.tones.warning.text
    assert theme["greenColor"] == LIGHT.tones.success.text


def test_required_label_adds_red_star():
    assert components.required("Job Title") == "Job Title :red[\\*]"


@pytest.mark.parametrize(
    "foreground, background",
    [
        (LIGHT.palette.on_primary, LIGHT.palette.primary),
        (LIGHT.palette.text, LIGHT.palette.background),
        (LIGHT.palette.text_muted, LIGHT.palette.surface),
        (LIGHT.palette.text_muted, LIGHT.palette.background),
    ]
    + [(getattr(LIGHT.tones, f.name).text, getattr(LIGHT.tones, f.name).background)
       for f in fields(LIGHT.tones)],
)
def test_text_pairs_meet_wcag_aa(foreground, background):
    assert contrast(foreground, background) >= 4.5


def test_css_variables_cover_palette():
    css = css_variables(LIGHT)
    assert css.startswith(":root {")
    assert f"--ds-primary: {LIGHT.palette.primary};" in css


def test_unknown_tone_is_rejected():
    with pytest.raises(ValueError):
        components.badge_html("x", tone="sparkly")


@pytest.mark.parametrize(
    "html",
    [
        components.badge_html("<script>x</script>"),
        components.chips_html(["<script>x</script>"]),
        components.stat_html("<script>x</script>", "<b>"),
        components.breadcrumb_html(["<a>", "<script>x</script>"]),
        components.banner_html("<script>x</script>", "<i>", badge="<b>"),
        components.field_html("<b>", "<script>x</script>"),
        components.section_title_html("<script>x</script>", "<i>"),
        components.swatch_html("<script>x</script>", "<b>", text_colour="<i>"),
        components.steps_html(["<script>x</script>", "<b>"], done=1),
        components.score_table_html([("<script>x</script>", 0.5)]),
    ],
)
def test_components_escape_text(html):
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def _gauge_svg(score: float) -> str:
    html = components.score_gauge_html(score)
    encoded = re.search(r"base64,([A-Za-z0-9+/=]+)", html).group(1)
    return base64.b64decode(encoded).decode()


def test_gauge_uses_primary_colour_and_rounded_ends():
    svg = _gauge_svg(86)
    assert f'stroke="{LIGHT.palette.primary}"' in svg
    assert 'stroke-linecap="round"' in svg
    assert 'stroke-dasharray="86 100"' in svg
    assert ">86</span>" in components.score_gauge_html(86)


def test_gauge_clamps_and_hides_empty_bar():
    assert 'stroke-dasharray="100 100"' in _gauge_svg(150)
    assert "stroke-dasharray" not in _gauge_svg(0)


def test_steps_tick_finished_steps_and_spin_the_current_one():
    html = components.steps_html(["One", "Two", "Three"], done=1)
    assert html.count("ds-step--done") == 1
    assert html.count("ds-step--current") == 1
    assert html.count("ds-step--pending") == 1
    assert html.index("One") < html.index("Two") < html.index("Three")


def test_steps_all_ticked_when_everything_is_done():
    html = components.steps_html(["One", "Two"], done=2)
    assert html.count("ds-step--done") == 2
    assert "ds-step--current" not in html


def test_score_table_shows_two_decimals_and_marks_scores_under_the_pass_mark():
    html = components.score_table_html([("Relevance", 1.0), ("Focus", 0.3)], pass_mark=0.7)
    assert ">1.00</td>" in html and ">0.30</td>" in html
    danger = LIGHT.tone("danger").text
    assert html.count(f"color:{danger}") == 1
    assert html.index("color:" + danger) > html.index("Focus")  # only the low score is marked
