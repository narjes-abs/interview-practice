"""Reports page: the Interview History, and the report of the selected Interview.

The Interview page links here with `?interview=<id>`, which selects that Interview.
"""

import streamlit as st

from interview_practice.backend.api import (
    INDICATORS,
    BriefReport,
    Interview,
    InterviewReport,
    InterviewStatus,
    PracticeService,
    Speaker,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state
from interview_practice.frontend.background_job import BackgroundJob

_STATUS_TONE = {
    InterviewStatus.FINISHED: "success",
    InterviewStatus.ABANDONED: "warning",
    InterviewStatus.ENDED_BY_INTERVIEWER: "danger",
}
_VERDICT_TONE = {"Ready": "success", "Almost": "warning", "Not yet": "danger"}
_QUERY_KEY = "interview"
_SELECTED = "reports_selected"  # the chosen Interview, kept when the sidebar link drops the address


def _label(interview: Interview) -> str:
    when = interview.ended_at.replace("T", " ")[:16]
    score = f" · {interview.full_report.overall_score}/100" if interview.full_report else ""
    return (f"{when} · {interview.setup.job_title} · {interview.setup.role} · "
            f"{interview.status}{score}")


def _brief(brief: BriefReport) -> bool:
    """Shows the Brief Report; returns True when the full report is requested."""
    with ds.card("brief-report"):
        ds.section_title("Brief Report")
        ds.stat_tile(brief.answered, "Questions answered", f"/{brief.total}")
        if brief.reason:
            st.markdown(f"**The Interviewer's reason:** {brief.reason}")
        return bool(brief.answered) and st.button(
            "Generate full report", type="primary",
            help="Uses the Report Model, so it costs credits. The CV is not kept after "
                 "the Interview, so 'Fit to job & CV' judges the Job Description only.")


def _full(report: InterviewReport) -> None:
    left, right = st.columns([5, 7], gap="medium")
    with left, ds.card("report-score"):
        ds.section_title("Overall score")
        ds.badge(report.verdict, _VERDICT_TONE.get(report.verdict, "neutral"))
        ds.score_gauge(report.overall_score)
        st.caption(report.summary)
    with right:
        columns = st.columns(2, gap="small")
        for i, (key, label) in enumerate(INDICATORS.items()):
            with columns[i % 2], ds.card(f"indicator-{key}"):
                ds.stat_tile(report.indicator_scores[key], label, "/5")
        with ds.card("report-lists"):
            a, b = st.columns(2)
            with a:
                ds.section_title("Strengths")
                for item in report.strengths:
                    st.markdown(f"- {item}")
            with b:
                ds.section_title("To improve")
                for item in report.improvements:
                    st.markdown(f"- {item}")
            ds.section_title("Study plan")
            for item in report.study_plan:
                st.markdown(f"- {item}")
    st.caption(f"Report by {report.model} · ${report.cost_usd:.4f}")


@st.fragment(run_every=0.5)
def _writing(interview_id: str) -> None:
    """Shown while the report is written in the background; reruns the page when done."""
    job = state.report_job(interview_id)
    if job is None or job.finished:
        st.rerun(scope="app")
    with ds.card("report-writing"):
        ds.section_title("Writing your Interview Report…")
        ds.steps(["The Report Model is reading your Answers"], done=0)


def _launch_report(service: PracticeService, interview: Interview) -> None:
    state.set_report_job(interview.id, BackgroundJob.launch(
        lambda _: service.request_full_report(interview)))
    st.rerun()


def _report(service: PracticeService, interview: Interview) -> None:
    job = state.report_job(interview.id)
    if interview.full_report:
        _full(interview.full_report)
    elif job is not None and job.running:
        _writing(interview.id)
    elif job is not None and job.error is not None:
        st.error(f"{job.error} Please try again.")
        if st.button("Try again", type="primary"):
            _launch_report(service, interview)
    elif interview.status is InterviewStatus.FINISHED:
        _launch_report(service, interview)  # a Finished Interview always gets its report
    elif _brief(service.report(interview)):
        _launch_report(service, interview)


def _transcript(interview: Interview) -> None:
    with st.expander("Transcript"):
        for turn in interview.turns:
            is_interviewer = turn.speaker is Speaker.INTERVIEWER
            with st.chat_message("assistant" if is_interviewer else "user",
                                 avatar="🎙️" if is_interviewer else "🙂"):
                st.markdown(turn.text)


def render() -> None:
    service = state.service()
    ds.breadcrumb("Practice", "Reports")
    ds.banner("Your Interview Reports", "Every Interview you finished or ended, newest first.")
    st.write("")

    past = service.past_interviews()
    if not past:
        st.info("No Interviews yet. Your report appears here once an Interview ends.")
        return

    by_id = {i.id: i for i in past}
    # A link (e.g. "View your report") picks via the address; otherwise the last choice.
    wanted = st.query_params.get(_QUERY_KEY) or st.session_state.get(_SELECTED)
    selected_id = st.selectbox(
        "Interview", list(by_id), index=list(by_id).index(wanted) if wanted in by_id else 0,
        format_func=lambda i: _label(by_id[i]))
    st.session_state[_SELECTED] = selected_id
    if st.query_params.get(_QUERY_KEY) != selected_id:
        st.query_params[_QUERY_KEY] = selected_id  # a refresh keeps the selection

    # The live Interview of this session still has the CV; a saved one never does.
    current = state.interview()
    interview = current if current is not None and current.id == selected_id \
        else by_id[selected_id]

    setup = interview.setup
    with ds.card("report-header"):
        ds.section_title(setup.job_title)
        ds.badge(interview.status, _STATUS_TONE.get(interview.status, "neutral"))
        st.caption(f"{setup.role} · {setup.seniority} · {setup.difficulty} · "
                   f"{setup.friendliness} · {interview.answered_count} of "
                   f"{len(interview.questions)} Questions answered")
    _report(service, interview)
    _transcript(interview)
    st.caption(f"Total cost of this Interview: ${interview.usage.total_cost_usd:.4f} · "
               f"{interview.usage.total_tokens:,} tokens")
    models = interview.usage.models_by_step()
    if models:  # which model answered each step (a router shows the model it picked)
        st.caption("Models: " + " · ".join(f"{step.replace('_', ' ')} {', '.join(names)}"
                                          for step, names in models.items()))
