"""Typed access to Streamlit session state, so pages never use raw string keys."""

import os

import streamlit as st

from interview_practice.backend.api import (
    DeveloperSettings,
    Interview,
    PracticeService,
    build_service,
)

_SETTINGS, _INTERVIEW = "developer_settings", "interview"


def _api_key() -> str | None:
    try:
        key = st.secrets.get("OPENROUTER_API_KEY")
    except Exception:  # no secrets.toml
        key = None
    return key or os.environ.get("OPENROUTER_API_KEY")


def developer_settings() -> DeveloperSettings:
    if _SETTINGS not in st.session_state:
        st.session_state[_SETTINGS] = DeveloperSettings()
    return st.session_state[_SETTINGS]


def service() -> PracticeService:
    return build_service(_api_key(), developer_settings())


def interview() -> Interview | None:
    return st.session_state.get(_INTERVIEW)


def set_interview(value: Interview | None) -> None:
    st.session_state[_INTERVIEW] = value
