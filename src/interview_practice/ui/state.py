"""Typed access to Streamlit session state, so pages never use raw string keys."""

import os

import streamlit as st

from interview_practice.features.developer_settings.model import DeveloperSettings
from interview_practice.features.interview.model import Interview
from interview_practice.features.interview_report.model import InterviewReport
from interview_practice.services import Services, build_services

_SETTINGS, _INTERVIEW, _REPORT = "developer_settings", "interview", "interview_report"


def api_key() -> str | None:
    try:
        key = st.secrets.get("OPENROUTER_API_KEY")
    except Exception:  # no secrets.toml
        key = None
    return key or os.environ.get("OPENROUTER_API_KEY")


def developer_settings() -> DeveloperSettings:
    if _SETTINGS not in st.session_state:
        st.session_state[_SETTINGS] = DeveloperSettings()
    return st.session_state[_SETTINGS]


def services() -> Services:
    return build_services(api_key(), developer_settings())


def interview() -> Interview | None:
    return st.session_state.get(_INTERVIEW)


def set_interview(value: Interview | None) -> None:
    st.session_state[_INTERVIEW] = value
    st.session_state[_REPORT] = None


def report() -> InterviewReport | None:
    return st.session_state.get(_REPORT)


def set_report(value: InterviewReport) -> None:
    st.session_state[_REPORT] = value
