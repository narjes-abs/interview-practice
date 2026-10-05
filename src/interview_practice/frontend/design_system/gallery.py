"""Design-system gallery: every component on one page, with sample data, to check visual harmony."""

import streamlit as st

from interview_practice.frontend import design_system as ds


def render() -> None:
    ds.breadcrumb("Design system", "Component gallery")

    left, right = st.columns([5, 7], gap="medium")

    with left, ds.card("profile"):
        ds.banner("iOS Engineer", "Mock Interview · Technical interviewer", badge="Finished")
        ds.section_title("Skills in focus")
        ds.chips(["Swift", "SwiftUI", "Concurrency", "Testing", "App Store"])
        ds.section_title("Interview Setup")
        a, b = st.columns(2)
        with a:
            ds.info_field("Seniority Level", "Mid")
            ds.info_field("Friendliness", "Neutral")
        with b:
            ds.info_field("Question Difficulty", "Hard")
            ds.info_field("Question Count", "10")
        ds.section_title("Badges")
        st.html(
            " ".join(
                ds.components.badge_html(label, tone)
                for label, tone in [
                    ("Finished", "success"),
                    ("Abandoned", "warning"),
                    ("Ended by Interviewer", "danger"),
                    ("Cooperative", "primary"),
                    ("Draft", "neutral"),
                ]
            )
        )

    with right:
        tiles = st.columns(3, gap="small")
        for column, (value, unit, label) in zip(
            tiles, [(9, "/10", "Answered"), (82, "%", "Communication"), (74, "%", "Fit to job")]
        ):
            with column, ds.card(f"stat-{label}"):
                ds.stat_tile(value, label, unit)

        with ds.card("gauge"):
            ds.section_title("Overall score", hint="sample")
            ds.score_gauge(86, key="gauge-overall")

        with ds.card("controls"):
            ds.section_title("Controls")
            st.text_input("Job Title", placeholder="e.g. iOS")
            st.segmented_control(
                "Friendliness", ["Rude", "Neutral", "Friendly", "Cooperative"], default="Neutral"
            )
            st.select_slider("Question Count", options=list(range(3, 11)), value=5)
            c1, c2 = st.columns(2)
            c1.button("Start Interview", type="primary", use_container_width=True)
            c2.button("Cancel", use_container_width=True)
