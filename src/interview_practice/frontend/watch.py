"""Shows work in progress and brings the page back when it is done."""

from collections.abc import Callable

import streamlit as st


@st.fragment(run_every=0.5)
def while_running(is_running: Callable[[], bool], show: Callable[[], None]) -> None:
    """Shows `show()` while `is_running()`, checking twice a second, also after the Candidate
    comes back from another page. Once it stops running, the whole page reruns."""
    if not is_running():
        st.rerun(scope="app")
    show()
