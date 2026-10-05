"""Interview Setup page: the Candidate's choices and documents, then Start Interview."""

from concurrent.futures import ThreadPoolExecutor

import streamlit as st

from interview_practice.features.developer_settings.model import Step
from interview_practice.features.interview.question_planner import QuestionPlanError, plan_questions
from interview_practice.features.interview_setup.cv import CVReadError, read_cv_pdf
from interview_practice.features.interview_setup.model import (
    QUESTION_COUNT_RANGE,
    Friendliness,
    InputLimits,
    InterviewerRole,
    InterviewSetup,
    QuestionDifficulty,
    SeniorityLevel,
)
from interview_practice.features.interview_setup.title_variants import suggest_title_variants
from interview_practice.ui import design_system as ds
from interview_practice.ui import state

LIMITS = InputLimits()


def _cv_text() -> str:
    upload = st.file_uploader("CV (PDF)", type=["pdf"], help="Up to 2 MB. Or paste the text below.")
    pasted = st.text_area("…or paste your CV text", height=140, max_chars=LIMITS.cv_chars)
    if upload is not None:
        try:
            return read_cv_pdf(upload.getvalue(), LIMITS)
        except CVReadError as error:
            st.error(str(error))
            return ""
    return pasted


def render() -> None:
    ds.breadcrumb("Interview", "Setup")
    ds.banner("Practise your next interview",
              "Set up a mock interview, answer the Questions, and get a report at the end.")
    st.write("")

    left, right = st.columns([6, 5], gap="medium")
    with left, ds.card("setup-choices"):
        ds.section_title("The interview")
        job_title = st.text_input("Job Title", placeholder="e.g. iOS", max_chars=LIMITS.job_title_chars)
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
        job_description = st.text_area("Job Description", height=140,
                                       max_chars=LIMITS.job_description_chars)
        company_label = ("Company Introduction (required for HR)" if role is InterviewerRole.HR
                         else "Company Introduction (optional)")
        company_introduction = st.text_area(company_label, height=90,
                                            max_chars=LIMITS.company_introduction_chars)
        cv = _cv_text()
        st.caption("🔒 Your CV is sent to the AI model only for this Interview and deleted once "
                   "the report is ready. Requests ask providers not to store or train on it.")

    setup = InterviewSetup(
        job_title=job_title, seniority=seniority or SeniorityLevel.MID,
        difficulty=difficulty or QuestionDifficulty.MEDIUM, role=role,
        friendliness=friendliness or Friendliness.NEUTRAL, question_count=question_count,
        job_description=job_description, cv=cv, company_introduction=company_introduction,
    )
    if st.button("Start Interview", type="primary"):
        _start(setup)


def _start(setup: InterviewSetup) -> None:
    problems = setup.problems(LIMITS)
    if problems:
        for problem in problems:
            st.error(problem)
        return

    services = state.services()
    setup_calls = []
    with st.status("Preparing your Interview…", expanded=True) as status:
        st.write("Checking your documents")
        documents = [
            ("Job Title", setup.job_title, LIMITS.job_title_chars),
            ("Job Description", setup.job_description, LIMITS.job_description_chars),
            ("Company Introduction", setup.company_introduction, LIMITS.company_introduction_chars),
            ("CV", setup.cv, LIMITS.cv_chars),
        ]
        with ThreadPoolExecutor(max_workers=len(documents)) as pool:
            checks = list(pool.map(lambda d: services.guard.check(*d), documents))
        for verdict, response in checks:
            if response:
                setup_calls.append(("guard", response))
        blocked = [verdict for verdict, _ in checks if not verdict.allowed]
        if blocked:
            status.update(label="Setup blocked", state="error")
            for verdict in blocked:
                st.error(verdict.reason)
            return

        st.write("Understanding the Job Title")
        setup.title_variants, response = suggest_title_variants(
            setup.job_title, services.llm, services.settings.for_step(Step.TITLE_VARIANTS),
            services.prompts)
        if response:
            setup_calls.append(("title_variants", response))

        st.write("Preparing the Questions")
        try:
            plan = plan_questions(setup, services.settings.technique, services.bank, services.llm,
                                  services.settings.for_step(Step.QUESTIONS), services.prompts)
        except (QuestionPlanError, ValueError) as error:
            status.update(label="Could not prepare the Questions", state="error")
            st.error(f"{error} Please try again, or pick another model in Developer Settings.")
            return
        services.bank.add(plan.anonymised)

        interview = services.engine.start(setup, plan.questions)
        for step, response in [*setup_calls, ("questions", plan.response)]:
            interview.usage.record(step, response)
        status.update(label="Ready", state="complete")
    state.set_interview(interview)
    st.rerun()
