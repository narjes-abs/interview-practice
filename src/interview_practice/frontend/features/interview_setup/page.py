"""Interview Setup page: the Candidate's choices and documents, then Start Interview."""

import streamlit as st

from interview_practice.backend.api import (
    QUESTION_COUNT_RANGE,
    CVReadError,
    Friendliness,
    InterviewerRole,
    InterviewSetup,
    PracticeService,
    QuestionDifficulty,
    QuestionPlanError,
    SeniorityLevel,
    SetupRejected,
)
from interview_practice.frontend import design_system as ds
from interview_practice.frontend import state


def _cv_text(service: PracticeService) -> str:
    limits = service.limits
    upload = st.file_uploader(ds.required("CV (PDF)"), type=["pdf"],
                              help="Up to 2 MB. Or paste the text below.")
    pasted = st.text_area("…or paste your CV text", height=140, max_chars=limits.cv_chars)
    if upload is None:
        return pasted
    try:
        return service.read_cv_pdf(upload.getvalue())
    except CVReadError as error:
        st.error(str(error))
        return ""


def render() -> None:
    service = state.service()
    limits = service.limits
    ds.breadcrumb("Interview", "Setup")
    ds.banner("Practise your next interview",
              "Set up a mock interview, answer the Questions, and get a report at the end.")
    st.write("")

    left, right = st.columns([6, 5], gap="medium")
    with left, ds.card("setup-choices"):
        ds.section_title("The interview")
        job_title = st.text_input(ds.required("Job Title"), placeholder="e.g. iOS",
                                  max_chars=limits.job_title_chars)
        role = st.selectbox("Interviewer Role", list(InterviewerRole))
        seniority = st.segmented_control("Seniority Level", list(SeniorityLevel),
                                         default=SeniorityLevel.MID)
        difficulty = st.segmented_control("Question Difficulty", list(QuestionDifficulty),
                                          default=QuestionDifficulty.MEDIUM)
        friendliness = st.segmented_control(
            "Friendliness", list(Friendliness), default=Friendliness.NEUTRAL,
            help="Cooperative may give one Hint or Follow-up per Question. "
                 "Rude may end the Interview after repeated Poor Answers.",
        )
        question_count = st.slider("Question Count", *QUESTION_COUNT_RANGE, value=5)

    with right, ds.card("setup-documents"):
        ds.section_title("Your documents", hint="used only for this Interview")
        job_description = st.text_area(ds.required("Job Description"), height=140,
                                       max_chars=limits.job_description_chars)
        company_label = (ds.required("Company Introduction") if role is InterviewerRole.HR
                         else "Company Introduction (optional)")
        company_introduction = st.text_area(company_label, height=90,
                                            max_chars=limits.company_introduction_chars)
        cv = _cv_text(service)
        st.caption("🔒 Your CV is sent to the AI model only for this Interview and deleted once "
                   "the report is ready. Requests ask providers not to store or train on it.")

    setup = InterviewSetup(
        job_title=job_title, seniority=seniority or SeniorityLevel.MID,
        difficulty=difficulty or QuestionDifficulty.MEDIUM, role=role,
        friendliness=friendliness or Friendliness.NEUTRAL, question_count=question_count,
        job_description=job_description, cv=cv, company_introduction=company_introduction,
    )
    if st.button("Start Interview", type="primary"):
        _start(service, setup)


def _start(service: PracticeService, setup: InterviewSetup) -> None:
    with st.status("Preparing your Interview…", expanded=True) as status:
        try:
            interview = service.start_interview(setup, on_progress=st.write)
        except SetupRejected as rejected:
            status.update(label="Please fix the Setup", state="error")
            for problem in rejected.problems:
                st.error(problem)
            return
        except QuestionPlanError as error:
            status.update(label="Could not prepare the Questions", state="error")
            st.error(f"{error} Please try again, or pick another model in Developer Settings.")
            return
        status.update(label="Ready", state="complete")
    state.set_interview(interview)
    st.rerun()
