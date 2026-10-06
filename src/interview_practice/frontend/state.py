"""Typed access to Streamlit session state, so pages never use raw string keys."""

import os

import streamlit as st

from interview_practice.backend.api import (
    DeveloperSettings,
    Interview,
    PracticeService,
    build_service,
)

from interview_practice.frontend.background_job import BackgroundJob

_SETTINGS, _INTERVIEW, _START_JOB = "developer_settings", "interview", "start_job"
_REPORT_JOBS = "report_jobs"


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


def start_job() -> BackgroundJob | None:
    """The background Start Interview, if one was launched."""
    return st.session_state.get(_START_JOB)


def set_start_job(value: BackgroundJob | None) -> None:
    st.session_state[_START_JOB] = value


def report_job(interview_id: str) -> BackgroundJob | None:
    """The background full-report job for this Interview, if one was launched."""
    return st.session_state.setdefault(_REPORT_JOBS, {}).get(interview_id)


def set_report_job(interview_id: str, job: BackgroundJob) -> None:
    st.session_state.setdefault(_REPORT_JOBS, {})[interview_id] = job
