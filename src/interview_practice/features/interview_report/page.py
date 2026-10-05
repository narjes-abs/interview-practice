"""Interview Report view: Brief Report by default for unfinished Interviews, full report otherwise."""

import streamlit as st

from interview_practice.core.json_output import JSONOutputError
from interview_practice.features.developer_settings.model import Step
from interview_practice.features.interview.model import Interview, InterviewStatus
from interview_practice.features.interview_report.generator import brief_report, full_report
from interview_practice.features.interview_report.model import INDICATORS, InterviewReport
from interview_practice.ui import design_system as ds
from interview_practice.ui import state

_STATUS_TONE = {
    InterviewStatus.FINISHED: "success",
    InterviewStatus.ABANDONED: "warning",
    InterviewStatus.ENDED_BY_INTERVIEWER: "danger",
}
_VERDICT_TONE = {"Ready": "success", "Almost": "warning", "Not yet": "danger"}


def _generate(interview: Interview) -> None:
    services = state.services()
    with st.spinner("Writing your Interview Report…"):
        try:
            report = full_report(interview, services.llm,
                                 services.settings.for_step(Step.REPORT), services.prompts)
        except JSONOutputError:
            st.error("The Report Model did not return a readable report. Please try again.")
            return
    interview.setup.forget_cv()
    state.set_report(report)
    st.rerun()


def _brief(interview: Interview) -> None:
    brief = brief_report(interview)
    with ds.card("brief-report"):
        ds.section_title("Brief Report")
        ds.badge(brief.status, _STATUS_TONE.get(interview.status, "neutral"))
        ds.stat_tile(brief.answered, "Questions answered", f"/{brief.total}")
        if brief.reason:
            st.markdown(f"**The Interviewer's reason:** {brief.reason}")
        if brief.answered and st.button("Generate full report", type="primary",
                                        help="Uses the Report Model, so it costs credits."):
            _generate(interview)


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
    report = state.report()
    if report:
        _full(report)
    elif interview.status is InterviewStatus.FINISHED:
        _generate(interview)
    else:
        _brief(interview)
    st.caption(f"Total cost of this Interview: ${interview.usage.total_cost_usd:.4f} · "
               f"{interview.usage.total_tokens:,} tokens")
    if st.button("Start a new Interview"):
        state.set_interview(None)
        st.rerun()
