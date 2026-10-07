"""Streamlit entry point: `uv run streamlit run src/interview_practice/frontend/app.py`.

Keep this thin: theme, navigation and log output only.
"""

import logging
import sys
from pathlib import Path

import streamlit as st

# Import from src/ without relying on the editable install (macOS can hide its .pth
# file, and Streamlit Community Cloud does not install the project as a package).
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from interview_practice.frontend import state
from interview_practice.frontend.design_system import apply_theme, gallery
from interview_practice.frontend.features.developer_settings import page as developer_settings_page
from interview_practice.frontend.features.interview import page as interview_page
from interview_practice.frontend.features.interview_report import page as reports_page_module
from interview_practice.frontend.features.interview_setup import page as setup_page

st.set_page_config(page_title="Interview Practice", page_icon="🎯", layout="wide")
apply_theme()

# Show the app's own log lines (e.g. evaluation runs) in the server log, once per process.
_log = logging.getLogger("interview_practice")
if not _log.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(name)s: %(message)s"))
    _log.addHandler(_handler)
    _log.setLevel(logging.INFO)


reports_page = st.Page(reports_page_module.render, title="Reports", icon=":material/assessment:",
                       url_path="reports")


def interview() -> None:
    current = state.interview()
    if current is None:
        setup_page.render()
    else:
        interview_page.render(current, reports_page)


navigation = st.navigation(
    {
        "Practice": [
            st.Page(interview, title="Interview", icon=":material/record_voice_over:",
                    url_path="interview", default=True),
            reports_page,
        ],
        "Developer": [
            st.Page(developer_settings_page.render, title="Developer Settings",
                    icon=":material/tune:", url_path="developer-settings"),
            st.Page(gallery.render, title="Design system", icon=":material/palette:",
                    url_path="design"),
        ],
    }
)
navigation.run()
