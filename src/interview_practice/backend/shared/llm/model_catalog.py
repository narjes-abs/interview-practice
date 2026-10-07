"""The models this project uses, with prices, read from the local `models.json`.

Nothing is downloaded: the file lists the models chosen from `docs/available-models.md`
(the models our API key can use), with IDs and prices from the OpenRouter snapshot in
`docs/research/`.
"""

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

SAVED_MODELS = Path(__file__).with_name("models.json")


@dataclass(frozen=True)
class ModelInfo:
    id: str
    name: str
    usd_per_1m_input: float | None
    usd_per_1m_output: float | None

    @property
    def price_label(self) -> str:
        if self.usd_per_1m_input is None or self.usd_per_1m_output is None:
            return "price varies"
        if self.usd_per_1m_input == 0 and self.usd_per_1m_output == 0:
            return "free"
        return f"${self.usd_per_1m_input:.2f} / ${self.usd_per_1m_output:.2f} per 1M tokens"


@cache
def load_models(path: Path = SAVED_MODELS) -> tuple[ModelInfo, ...]:
    """The models this project uses, in the order the pickers show them."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return tuple(ModelInfo(**item) for item in data["models"])
