# Design system

## Style

The reference is a recruiting-dashboard concept from Dribbble. It isn't a named design system. The style is usually called a **card-based SaaS dashboard** (also "bento-grid" or "soft UI"). Its hallmarks:

- White rounded cards on a pale lavender-grey background
- One violet accent, plus a soft lavender gradient for the header banner
- Pill badges, outlined chips, big-number stat tiles, and a semicircle score gauge
- The Inter typeface, and a lot of white space

Theme: light only (decided 2026-10-05).

## Where things live

| What | File |
|---|---|
| Tokens (colours, type, radius, spacing): the single source of truth | `src/interview_practice/frontend/design_system/tokens.py` |
| Streamlit's built-in theme (mirrors the tokens, checked by tests) | `.streamlit/config.toml` |
| Custom CSS (uses `--ds-*` variables generated from the tokens) | `src/interview_practice/frontend/design_system/styles.css` |
| Components | `src/interview_practice/frontend/design_system/components.py` |
| Live preview: palette, font, and every component with its call | `uv run streamlit run src/interview_practice/frontend/app.py` → "Design system" page |

## Tokens

| Token | Value | Use |
|---|---|---|
| primary | `#6C5CE7` | Buttons, gauge bar, active controls (white text on it: 4.9:1) |
| primary_soft | `#EEEBFD` | Primary badge background |
| gradient | `#A99BF5` → `#E4DEFC` | Banner |
| background | `#F6F5FB` | App background |
| surface | `#FFFFFF` | Cards |
| border | `#E9E7F2` | Card, chip and field outlines |
| text / text_muted | `#1F1B2E` / `#6B6880` | Body text / labels |
| tones | primary, success, warning, danger, neutral | Badge text and background pairs; all at least 4.5:1 |
| radius | card 16px, control 10px, pill 999px | |

## Components

Import them with `from interview_practice.frontend import design_system as ds`.

| Component | Call | Notes |
|---|---|---|
| Card | `with ds.card("key"):` | Any Streamlit content can go inside; keys must be unique on a page |
| Banner | `ds.banner(title, subtitle, badge=)` | Gradient header |
| Badge | `ds.badge(label, tone)` | Interview states: Finished = success, Abandoned = warning, Ended by Interviewer = danger |
| Chips | `ds.chips([...])` | Skills and tags |
| Stat tile | `ds.stat_tile(value, label, unit)` | Big number |
| Info field | `ds.info_field(label, value)` | A read-only setting |
| Section title | `ds.section_title(text, hint)` | |
| Breadcrumb | `ds.breadcrumb(*trail)` | |
| Steps | `ds.steps(items, done)` | Progress checklist: the first `done` items get a green tick, the next one a spinner, the rest are greyed out |
| Score gauge | `ds.score_gauge(score, maximum)` | SVG semicircle with rounded ends |
| Score table | `ds.score_table(rows, pass_mark)` | Small table of names and scores from 0 to 1; scores under the pass mark show in the danger colour |
| Required label | `st.text_input(ds.required("Job Title"))` | Adds a red star to any widget label |
| Messages | `st.error` / `st.warning` / `st.info` / `st.success` | Streamlit alerts; red, yellow and green are set to the danger, warning and success tones in `config.toml` |
| Swatch | `components.swatch_html(name, colour, text_colour)` | Colour sample; used on the gallery page |

## Rules

- Never hard-code a colour in a page or in the CSS. Add a token instead (chart colours are `tokens.chart`).
- Every component escapes its text, because labels can come from Candidate input. Keep it that way: the tests check it.
- Pages compose components. New visual patterns go into `components.py`, together with a pure `*_html` builder and a test.
