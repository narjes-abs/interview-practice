"""Streamlit entry point. Keep this thin: theme, navigation, nothing else."""

import sys
from pathlib import Path

import streamlit as st

# Import from src/ without relying on the editable install (macOS can hide its .pth
# file, and Streamlit Community Cloud does not install the project as a package).
sys.path.insert(0, str(Path(__file__).parent / "src"))

from interview_practice.features.developer_settings import page as developer_settings_page
from interview_practice.features.interview import page as interview_page
from interview_practice.features.interview_setup import page as setup_page
from interview_practice.ui import gallery, state
from interview_practice.ui.design_system import apply_theme

st.set_page_config(page_title="Interview Practice", page_icon="🎯", layout="wide")
apply_theme()


def interview() -> None:
    current = state.interview()
    if current is None:
        setup_page.render()
    else:
        interview_page.render(current)


navigation = st.navigation(
    {
        "Practice": [
            st.Page(interview, title="Interview", icon=":material/record_voice_over:",
                    url_path="interview", default=True),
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
