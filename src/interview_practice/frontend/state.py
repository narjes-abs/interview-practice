"""Typed access to Streamlit session state, so pages never use raw string keys."""

import os
from collections.abc import Callable
from typing import Any, TypeVar

import streamlit as st

from interview_practice.backend.api import (
    DeveloperSettings,
    DeveloperTools,
    Interview,
    PracticeService,
    SharedResources,
    build_developer_tools,
    build_service,
    create_shared,
)
from interview_practice.frontend.background.job import BackgroundJob, Jobs

T = TypeVar("T")

_INTERVIEW = "interview"
_SERVICE, _TOOLS = "service", "developer_tools"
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
    """One Developer Settings for the whole app, loaded from its file at start, so every tab
    and a refresh use the model and technique the developer last chose."""
    return _shared().settings


def save_developer_settings() -> None:
    """Write the settings to their file; nothing is written when they did not change."""
    _shared().settings_file.save(developer_settings())


def setting(key: str, value: object, apply: Callable[[Any], None]) -> dict:
    """Widget arguments for a Developer Setting, e.g.
    `st.toggle("LLM safe guard", **state.setting(key, current, apply))`. The widget always
    shows `value` from the shared settings (another tab may have changed it), and only a
    change made here calls `apply(new value)` and saves. Give the widget no default of its
    own."""
    st.session_state[key] = value
    return {"key": key, "on_change": _apply_setting, "args": (key, apply)}


def _apply_setting(key: str, apply: Callable[[Any], None]) -> None:
    apply(st.session_state[key])
    save_developer_settings()


@st.cache_resource
def _shared() -> SharedResources:
    """Made once for the whole app, not per rerun or session: a report job must outlive the
    page that asked for it, and every save to a file shares one lock."""
    return create_shared()


def _built(slot: str, build: Callable[[str | None], T]) -> T:
    """What `build(api_key)` makes, kept for the session and made again only if the key changes."""
    key = _api_key()
    held = st.session_state.get(slot)
    if held is None or held[0] != key:
        held = (key, build(key))
        st.session_state[slot] = held
    return held[1]


def service() -> PracticeService:
    shared = _shared()
    return _built(_SERVICE, lambda key: build_service(
        key, developer_settings(), bank=shared.bank, history=shared.history,
        report_writer=shared.report_writer))


def developer_tools() -> DeveloperTools:
    """Built the first time Developer Settings is opened, not for every session."""
    return _built(_TOOLS, lambda key: build_developer_tools(key, developer_settings()))


def interview() -> Interview | None:
    return st.session_state.get(_INTERVIEW)


def set_interview(value: Interview | None) -> None:
    st.session_state[_INTERVIEW] = value


# ---------- background work, by kind and key (see background.job.Jobs) ----------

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
