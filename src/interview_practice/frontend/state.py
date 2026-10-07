"""Typed access to Streamlit session state, so pages never use raw string keys."""

import os
from collections.abc import Callable
from typing import Any

import streamlit as st

from interview_practice.backend.api import (
    DeveloperSettings,
    Interview,
    InterviewHistory,
    PracticeService,
    QuestionBank,
    ReportWriter,
    ThreadRunner,
    build_service,
)
from interview_practice.frontend.background_job import BackgroundJob, Jobs

_SETTINGS, _INTERVIEW, _SERVICE = "developer_settings", "interview", "service"
_JOBS, _KEPT = "background_jobs", "kept_values"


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


@st.cache_resource
def _shared() -> tuple[ReportWriter, InterviewHistory, QuestionBank]:
    """Made once for the whole app, not per rerun or session: a report job must outlive the
    page that asked for it, and every save to a file shares one lock."""
    return ReportWriter(ThreadRunner()), InterviewHistory(), QuestionBank()


def service() -> PracticeService:
    """The session's PracticeService, built once (again only if the API key changes)."""
    key = _api_key()
    built = st.session_state.get(_SERVICE)
    if built is None or built[0] != key:
        writer, history, bank = _shared()
        built = (key, build_service(key, developer_settings(), bank=bank, history=history,
                                    report_writer=writer))
        st.session_state[_SERVICE] = built
    return built[1]


def interview() -> Interview | None:
    return st.session_state.get(_INTERVIEW)


def set_interview(value: Interview | None) -> None:
    st.session_state[_INTERVIEW] = value


# ---------- background work, by kind and key (see background_job.Jobs) ----------

START, ANSWER, EVALUATION = "start", "answer", "evaluation"  # the kinds of background work


def _jobs(kind: str) -> Jobs:
    return st.session_state.setdefault(_JOBS, {}).setdefault(kind, Jobs())


def job(kind: str, key: object = None) -> BackgroundJob | None:
    """The background job of this kind (and key, e.g. an Interview id), if one was launched."""
    return _jobs(kind).get(key)


def is_running(kind: str, key: object = None) -> bool:
    found = job(kind, key)
    return found is not None and found.running


def launch_job(kind: str, work: Callable[..., Any], key: object = None, *,
               with_notes: bool = False, context: Any = None) -> BackgroundJob:
    """Run `work` in the background; leaving the page does not stop it. If a job of this
    kind and key is already running, that one is returned instead."""
    return _jobs(kind).launch(work, key, with_notes=with_notes, context=context)


def clear_job(kind: str, key: object = None) -> None:
    _jobs(kind).clear(key)
