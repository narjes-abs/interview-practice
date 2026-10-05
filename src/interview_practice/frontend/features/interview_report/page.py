"""Interview Report view: renders whatever report the backend says to show."""

import streamlit as st

from interview_practice.backend.api import (
    INDICATORS,
    BriefReport,
    Interview,
    InterviewReport,
    InterviewStatus,
    PracticeService,
    ReportError,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state

_STATUS_TONE = {
    InterviewStatus.FINISHED: "success",
    InterviewStatus.ABANDONED: "warning",
    InterviewStatus.ENDED_BY_INTERVIEWER: "danger",
}
_VERDICT_TONE = {"Ready": "success", "Almost": "warning", "Not yet": "danger"}


def _brief(service: PracticeService, interview: Interview, brief: BriefReport) -> None:
    with ds.card("brief-report"):
        ds.section_title("Brief Report")
        ds.badge(brief.status, _STATUS_TONE.get(interview.status, "neutral"))
        ds.stat_tile(brief.answered, "Questions answered", f"/{brief.total}")
        if brief.reason:
            st.markdown(f"**The Interviewer's reason:** {brief.reason}")
        if brief.answered and st.button("Generate full report", type="primary",
                                        help="Uses the Report Model, so it costs credits."):
            with st.spinner("Writing your Interview Report…"):
                try:
                    service.request_full_report(interview)
                except ReportError as error:
                    st.error(f"{error} Please try again.")
                    return
            st.rerun()


def _full(report: InterviewReport) -> None:
    left, right = st.columns([5, 7], gap="medium")
    with left, ds.card("report-score"):
        ds.section_title("Overall score")
        ds.badge(report.verdict, _VERDICT_TONE.get(report.verdict, "neutral"))
        ds.score_gauge(report.overall_score, key="report-gauge")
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


def render(interview: Interview) -> None:
    st.write("")
    service = state.service()
    try:
        with st.spinner("Writing your Interview Report…"):
            report = service.report(interview)
    except ReportError as error:
        st.error(f"{error} Please try again.")
        report = None
    if isinstance(report, InterviewReport):
        _full(report)
    elif isinstance(report, BriefReport):
        _brief(service, interview, report)
    st.caption(f"Total cost of this Interview: ${interview.usage.total_cost_usd:.4f} · "
               f"{interview.usage.total_tokens:,} tokens")
    if st.button("Start a new Interview"):
        state.set_interview(None)
        st.rerun()
