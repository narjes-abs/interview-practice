"""The model list comes from the local `models.json`, never from the internet."""

from interview_practice.backend.features.developer_settings.settings import DeveloperSettings
from interview_practice.backend.shared.llm.model_catalog import load_models


def test_only_the_chosen_models_are_offered_in_their_order():
    assert [m.id for m in load_models()] == [
        "typesafe/jev-router",
        "openai/gpt-5-mini",
        "openai/gpt-5-nano",
        "anthropic/claude-haiku-4.5",
        "anthropic/claude-sonnet-5.5",
    ]


def test_every_default_model_is_in_the_list():
    ids = {m.id for m in load_models()}
    assert {s.model for s in DeveloperSettings().steps.values()} <= ids


def test_prices_are_shown_per_million_tokens():
    by_id = {m.id: m for m in load_models()}
    assert by_id["openai/gpt-5-nano"].price_label == "$0.05 / $0.40 per 1M tokens"
    assert by_id["typesafe/jev-router"].price_label == "price varies"
