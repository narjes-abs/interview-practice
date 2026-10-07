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
_REPORT_JOBS, _EVALUATION_JOBS = "report_jobs", "evaluation_jobs"
_ANSWER_JOBS, _KEPT = "answer_jobs", "kept_values"


# ---------- widget values that survive leaving the page ----------
# Streamlit drops a widget's value as soon as the user switches page (and a running
# fragment on another page can drop it too). So every page keeps its widgets' values in a
# plain copy, saved whenever a value changes and restored before the widget renders.


def kept(key: str, default: object) -> dict:
    """Widget arguments that make it come back as the user left it, e.g.
    `st.selectbox("Step", steps, **state.kept("dev-step", steps[0]))`. Give the widget no
    default of its own."""
    saved = st.session_state.setdefault(_KEPT, {})
    saved.setdefault(key, default)
    if key not in st.session_state:
        st.session_state[key] = saved[key]
    return {"key": key, "on_change": _save_kept, "args": (key,)}


def _save_kept(key: str) -> None:
    st.session_state[_KEPT][key] = st.session_state[key]


def set_kept(key: str, value: object) -> None:
    """Change a kept widget's value from code (e.g. a "Fill with sample data" button)."""
    st.session_state[key] = value
    st.session_state.setdefault(_KEPT, {})[key] = value


def forget(key: str) -> None:
    """Drop a kept value, so the widget starts from its default next time."""
    st.session_state.pop(key, None)
    st.session_state.get(_KEPT, {}).pop(key, None)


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


def evaluation_job(step: object) -> BackgroundJob | None:
    """The background DeepEval run for this Developer Settings step, if one was launched."""
    return st.session_state.setdefault(_EVALUATION_JOBS, {}).get(step)


def set_evaluation_job(step: object, job: BackgroundJob) -> None:
    st.session_state.setdefault(_EVALUATION_JOBS, {})[step] = job


def answer_job(interview_id: str) -> tuple[BackgroundJob, str, int] | None:
    """The last Answer sent in this Interview: its background job, its text, and how many
    turns the transcript had when it was sent."""
    return st.session_state.setdefault(_ANSWER_JOBS, {}).get(interview_id)


def set_answer_job(interview_id: str, job: BackgroundJob, text: str, turns: int) -> None:
    st.session_state.setdefault(_ANSWER_JOBS, {})[interview_id] = (job, text, turns)
