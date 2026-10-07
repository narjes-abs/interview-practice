"""Interview page: the chat between Interviewer and Candidate."""

from dataclasses import dataclass

import streamlit as st
from streamlit.navigation.page import StreamlitPage

from interview_practice.backend.api import Interview, InterviewStatus, Speaker
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state
from interview_practice.frontend.background import watch


@dataclass(frozen=True)
class _Sent:
    """The Answer last sent: its text, and how many turns the transcript had when it was."""

    text: str
    turns_before: int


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


def _transcript(interview: Interview, pending: str | None) -> None:
    """The chat; `pending` is an Answer still being judged, shown before it is accepted."""
    with ds.card("chat"):
        for turn in interview.turns:
            is_interviewer = turn.speaker is Speaker.INTERVIEWER
            with st.chat_message("assistant" if is_interviewer else "user",
                                 avatar="🎙️" if is_interviewer else "🙂"):
                if turn.is_clarification:
                    ds.badge("Clarification", "primary")
                elif turn.is_hint:
                    ds.badge("Hint", "primary")
                elif turn.is_follow_up and is_interviewer:
                    ds.badge("Follow-up", "neutral")
                st.markdown(turn.text)
        if pending is not None:
            with st.chat_message("user", avatar="🙂"):
                st.markdown(pending)


def _thinking() -> None:
    with st.chat_message("assistant", avatar="🎙️"):
        ds.steps(["The Interviewer is thinking…"], done=0)  # a spinner that stays visible


def _ended(interview: Interview, reports_page: StreamlitPage) -> None:
    """A short message; the report itself lives on the Reports page."""
    with ds.card("interview-ended"):
        if interview.status is InterviewStatus.FINISHED:
            st.success("Interview finished successfully. Well done!", icon=":material/check_circle:")
        else:
            reason = f" {interview.end_reason}" if interview.end_reason else ""
            st.info(f"Interview ended: {interview.status}.{reason}", icon=":material/info:")
        left, right = st.columns(2, gap="small")
        left.page_link(reports_page, label="View your report", icon=":material/assessment:",
                       query_params={"interview": interview.id})
        if right.button("Start a new Interview", icon=":material/add:"):
            state.set_interview(None)
            st.rerun()


def render(interview: Interview, reports_page: StreamlitPage) -> None:
    setup = interview.setup
    ds.breadcrumb("Interview", setup.job_title.strip() or "Interview")
    ds.banner(setup.job_title.strip(), f"{setup.role} · {setup.seniority} · {setup.difficulty} · "
                                       f"{setup.friendliness}", badge=interview.status)
    st.write("")
    # The last Answer runs in the background, so leaving the page doesn't cancel it.
    job = state.job(state.ANSWER, interview.id)
    sent: _Sent | None = job.context if job else None
    thinking = job is not None and job.running
    _progress(interview)
    _transcript(interview, sent.text if thinking and len(interview.turns) == sent.turns_before
                else None)
    if thinking:  # judged in the background; the page reruns when it is done
        watch.while_running(lambda: state.is_running(state.ANSWER, interview.id), _thinking)

    service = state.service()
    if interview.is_over and not thinking:
        _ended(interview, reports_page)
        return
    if job is not None and job.finished:
        if job.error is not None:
            st.error(f"Your Answer could not be judged: {job.error} Please send it again.")
        elif not job.result.accepted:
            st.warning(job.result.message)

    answer = st.chat_input("Type your Answer…", max_chars=service.limits.answer_chars,
                           disabled=thinking)
    if answer:
        state.launch_job(state.ANSWER, lambda _: service.answer(interview, answer),
                         key=interview.id, context=_Sent(answer, len(interview.turns)))
        st.rerun()
    if st.button("End Interview now", disabled=thinking):
        service.abandon(interview)
        st.rerun()
