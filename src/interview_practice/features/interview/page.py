"""Interview page: the chat between Interviewer and Candidate."""

import streamlit as st

from interview_practice.features.interview.model import Interview, Speaker
from interview_practice.features.interview_report import page as report_page
from interview_practice.features.interview_setup.model import InputLimits
from interview_practice.ui import design_system as ds
from interview_practice.ui import state


def _progress(interview: Interview) -> None:
    tiles = st.columns(3, gap="small")
    values = [
        (min(interview.current_index + 1, len(interview.questions)), f"/{len(interview.questions)}",
         "Question"),
        (interview.answered_count, "", "Answered"),
        (f"${interview.usage.total_cost_usd:.4f}", "", "Cost so far"),
    ]
    for column, (value, unit, label) in zip(tiles, values):
        with column, ds.card(f"progress-{label}"):
            ds.stat_tile(value, label, unit)


def _transcript(interview: Interview) -> None:
    with ds.card("chat"):
        for turn in interview.turns:
            is_interviewer = turn.speaker is Speaker.INTERVIEWER
            with st.chat_message("assistant" if is_interviewer else "user",
                                 avatar="🎙️" if is_interviewer else "🙂"):
                if turn.is_hint:
                    ds.badge("Hint", "primary")
                elif turn.is_follow_up and is_interviewer:
                    ds.badge("Follow-up", "neutral")
                st.markdown(turn.text)


def render(interview: Interview) -> None:
    setup = interview.setup
    ds.breadcrumb("Interview", setup.job_title.strip() or "Interview")
    ds.banner(setup.job_title.strip(), f"{setup.role} · {setup.seniority} · {setup.difficulty} · "
                                       f"{setup.friendliness}", badge=interview.status)
    st.write("")
    _progress(interview)
    _transcript(interview)

    if interview.is_over:
        report_page.render(interview)
        return

    services = state.services()
    answer = st.chat_input("Type your Answer…", max_chars=InputLimits().answer_chars)
    if answer:
        with st.spinner("The Interviewer is thinking…"):
            outcome = services.engine.answer(interview, answer)
        if not outcome.accepted:
            st.warning(outcome.message)
        else:
            st.rerun()
    if st.button("End Interview now"):
        services.engine.abandon(interview)
        st.rerun()
