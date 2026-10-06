"""Interview Setup page: the Candidate's choices and documents, then Start Interview."""

import streamlit as st

from interview_practice.backend.api import (
    QUESTION_COUNT_RANGE,
    START_STEPS,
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
from interview_practice.frontend.features.interview_setup import sample
from interview_practice.frontend.background_job import BackgroundJob

# Widget keys, so the form can be restored and the sample-data button can fill it.
_JOB_TITLE, _JOB_DESCRIPTION = "setup_job_title", "setup_job_description"
_COMPANY_INTRODUCTION, _CV_TEXT = "setup_company_introduction", "setup_cv_text"
_ROLE, _SENIORITY, _DIFFICULTY = "setup_role", "setup_seniority", "setup_difficulty"
_FRIENDLINESS, _QUESTION_COUNT = "setup_friendliness", "setup_question_count"

_DEFAULTS = {
    _JOB_TITLE: "", _ROLE: InterviewerRole.TECHNICAL, _SENIORITY: SeniorityLevel.MID,
    _DIFFICULTY: QuestionDifficulty.MEDIUM, _FRIENDLINESS: Friendliness.NEUTRAL,
    _QUESTION_COUNT: 5, _JOB_DESCRIPTION: "", _COMPANY_INTRODUCTION: "", _CV_TEXT: "",
}

# A copy of the form in a plain session value. Streamlit drops a widget's value when its
# page isn't shown, so the form is restored from this copy when the Candidate comes back.
_SAVED_FORM = "interview_setup_form"


def _restore_form() -> None:
    saved = st.session_state.setdefault(_SAVED_FORM, dict(_DEFAULTS))
    for key, value in saved.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _save_form() -> None:
    saved = st.session_state[_SAVED_FORM]
    for key in _DEFAULTS:
        if key in st.session_state:  # a hidden field keeps its last value
            saved[key] = st.session_state[key]


def _fill_sample() -> None:
    st.session_state[_JOB_TITLE] = sample.JOB_TITLE
    st.session_state[_JOB_DESCRIPTION] = sample.JOB_DESCRIPTION
    st.session_state[_COMPANY_INTRODUCTION] = sample.COMPANY_INTRODUCTION
    st.session_state[_CV_TEXT] = sample.CV


def _cv_text(service: PracticeService) -> str:
    limits = service.limits
    upload = st.file_uploader(ds.required("CV (PDF)"), type=["pdf"],
                              help="Up to 2 MB. Or paste the text below.")
    pasted = st.text_area("…or paste your CV text", height=140, max_chars=limits.cv_chars,
                          key=_CV_TEXT)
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
    job = state.start_job()
    if job is not None and job.finished and job.result is not None:
        state.set_start_job(None)
        state.set_interview(job.result)
        st.session_state.pop(_CV_TEXT, None)  # the CV is kept only for this Interview
        st.session_state[_SAVED_FORM][_CV_TEXT] = ""
        st.rerun()
    _restore_form()

    ds.breadcrumb("Interview", "Setup")
    ds.banner("Practise your next interview",
              "Set up a mock interview, answer the Questions, and get a report at the end.")
    st.button("Fill with sample data", icon=":material/auto_fix_high:", on_click=_fill_sample,
              help="Fills the Job Title and documents with a made-up iOS example.")

    left, right = st.columns([6, 5], gap="medium")
    with left, ds.card("setup-choices"):
        ds.section_title("The interview")
        job_title = st.text_input(ds.required("Job Title"), placeholder="e.g. iOS",
                                  max_chars=limits.job_title_chars, key=_JOB_TITLE)
        role = st.selectbox("Interviewer Role", list(InterviewerRole), key=_ROLE)
        seniority = st.segmented_control("Seniority Level", list(SeniorityLevel),
                                         key=_SENIORITY)
        difficulty = st.segmented_control("Question Difficulty", list(QuestionDifficulty),
                                          key=_DIFFICULTY)
        friendliness = st.segmented_control(
            "Friendliness", list(Friendliness), key=_FRIENDLINESS,
            help="Cooperative may give one Hint or Follow-up per Question. "
                 "Rude may end the Interview after repeated Poor Answers.",
        )
        question_count = st.slider("Question Count", *QUESTION_COUNT_RANGE, key=_QUESTION_COUNT)

    with right, ds.card("setup-documents"):
        ds.section_title("Your documents", hint="used only for this Interview")
        job_description = st.text_area(ds.required("Job Description"), height=140,
                                       max_chars=limits.job_description_chars,
                                       key=_JOB_DESCRIPTION)
        company_introduction = ""  # only HR interviews use it
        if role is InterviewerRole.HR:
            company_introduction = st.text_area(ds.required("Company Introduction"), height=90,
                                                max_chars=limits.company_introduction_chars,
                                                key=_COMPANY_INTRODUCTION)
        cv = _cv_text(service)
        st.caption("🔒 Your CV is sent to the AI model only for this Interview and deleted once "
                   "the report is ready. Requests ask providers not to store or train on it.")

    setup = InterviewSetup(
        job_title=job_title, seniority=seniority or SeniorityLevel.MID,
        difficulty=difficulty or QuestionDifficulty.MEDIUM, role=role,
        friendliness=friendliness or Friendliness.NEUTRAL, question_count=question_count,
        job_description=job_description, cv=cv, company_introduction=company_introduction,
    )
    _save_form()
    running = job is not None and not job.finished
    if st.button("Start Interview", type="primary", disabled=running):
        job = None  # a new try replaces the last failed one
        state.set_start_job(None)
        problems = setup.problems(limits)
        if problems:
            _show_problems(problems)
        else:
            state.set_start_job(BackgroundJob.launch(
                lambda progress: service.start_interview(setup, on_progress=progress)))
            st.rerun()
    if running:
        _start_progress()
    elif job is not None:
        _show_failure(job.error)


def _show_problems(problems: list[str]) -> None:
    with st.status("Please fix the Setup", state="error", expanded=True):
        for problem in problems:
            st.error(problem)


def _show_failure(error: Exception | None) -> None:
    if isinstance(error, SetupRejected):
        _show_problems(error.problems)
    elif isinstance(error, QuestionPlanError):
        with st.status("Could not prepare the Questions", state="error", expanded=True):
            st.error(f"{error} Please try again, or pick another model in Developer Settings.")
    elif error is not None:
        st.exception(error)


@st.fragment(run_every=0.5)
def _start_progress() -> None:
    """Shows every step of the background start, ticking each one off as it finishes;
    checks twice a second, also after the Candidate comes back from another page. Once
    the start finishes, the whole page reruns."""
    job = state.start_job()
    if job is None or job.finished:
        st.rerun(scope="app")
    with ds.card("start-progress"):
        ds.section_title("Preparing your Interview…")
        ds.steps(START_STEPS, done=max(len(job.steps) - 1, 0))
