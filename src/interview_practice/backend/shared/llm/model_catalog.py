"""Live model list and prices from OpenRouter's public `/models` endpoint."""

from dataclasses import dataclass

import httpx

from interview_practice.backend.shared.llm.openrouter import OPENROUTER_BASE_URL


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


def _per_million(value: object) -> float | None:
    try:
        price = float(value)
    except (TypeError, ValueError):
        return None
    return None if price < 0 else price * 1_000_000  # OpenRouter uses -1 for "varies"


def fetch_models(timeout_s: float = 10.0) -> list[ModelInfo]:
    """Text-output models, sorted by id. Raises httpx.HTTPError when offline."""
    response = httpx.get(f"{OPENROUTER_BASE_URL}/models", timeout=timeout_s)
    response.raise_for_status()
    models = []
    for item in response.json().get("data", []):
        outputs = (item.get("architecture") or {}).get("output_modalities") or ["text"]
        if "text" not in outputs:
            continue
        pricing = item.get("pricing") or {}
        models.append(ModelInfo(
            id=item["id"],
            name=item.get("name", item["id"]),
            usd_per_1m_input=_per_million(pricing.get("prompt")),
            usd_per_1m_output=_per_million(pricing.get("completion")),
        ))
    return sorted(models, key=lambda m: m.id)
