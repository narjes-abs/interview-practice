"""Design tokens: the single source of truth for colours, type, radius and spacing.

`.streamlit/config.toml` mirrors the subset Streamlit's own theme understands;
`tests/test_design_system.py` fails if the two drift apart.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Tone:
    """A foreground/background pair for badges and status text."""

    text: str
    background: str


@dataclass(frozen=True)
class Palette:
    primary: str = "#6C5CE7"
    primary_strong: str = "#5A4BD1"
    primary_soft: str = "#EEEBFD"
    gradient_start: str = "#A99BF5"
    gradient_end: str = "#E4DEFC"
    background: str = "#F6F5FB"
    surface: str = "#FFFFFF"
    border: str = "#E9E7F2"
    track: str = "#E4E2EC"
    text: str = "#1F1B2E"
    text_muted: str = "#6B6880"
    on_primary: str = "#FFFFFF"


@dataclass(frozen=True)
class Tones:
    primary: Tone = Tone(text="#5A4BD1", background="#EEEBFD")
    success: Tone = Tone(text="#13704A", background="#E6F6EE")
    warning: Tone = Tone(text="#9A5B00", background="#FDF3E1")
    danger: Tone = Tone(text="#C2272D", background="#FDECEC")
    neutral: Tone = Tone(text="#6B6880", background="#F1F0F5")


@dataclass(frozen=True)
class Chart:
    """Colours for charts. The series palette is a validated categorical one (light surface),
    given in this fixed order to series sorted by name, so a series keeps its colour when a
    ranking changes."""

    series: tuple[str, ...] = ("#2A78D6", "#EB6834", "#1BAF7A", "#EDA100", "#E87BA4", "#008300",
                               "#4A3AA7", "#E34948")
    reference_line: str = "#8A8A86"  # e.g. the pass mark


@dataclass(frozen=True)
class Typography:
    family: str = "Inter"
    google_font_url: str = (
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
    )
    base_size_px: int = 15
    stat_value_size_px: int = 28


@dataclass(frozen=True)
class Shape:
    radius_card_px: int = 16
    radius_control_px: int = 10
    radius_pill_px: int = 999
    shadow_card: str = "0 1px 2px rgba(31, 27, 46, 0.04), 0 6px 20px rgba(31, 27, 46, 0.05)"


@dataclass(frozen=True)
class Spacing:
    xs_px: int = 4
    sm_px: int = 8
    md_px: int = 16
    lg_px: int = 24


@dataclass(frozen=True)
class DesignTokens:
    palette: Palette = field(default_factory=Palette)
    tones: Tones = field(default_factory=Tones)
    chart: Chart = field(default_factory=Chart)
    typography: Typography = field(default_factory=Typography)
    shape: Shape = field(default_factory=Shape)
    spacing: Spacing = field(default_factory=Spacing)

    def tone(self, name: str) -> Tone:
        try:
            return getattr(self.tones, name)
        except AttributeError:
            raise ValueError(f"Unknown tone {name!r}") from None


LIGHT = DesignTokens()
