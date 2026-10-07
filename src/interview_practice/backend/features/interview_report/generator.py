"""Produce the Interview Report once an Interview has ended."""

from interview_practice.backend.features.interview.model import Interview
from interview_practice.backend.features.interview_report.model import (
    INDICATORS,
    SCORE_RANGE,
    VERDICTS,
    BriefReport,
    InterviewReport,
)
from interview_practice.backend.shared.llm.client import ChatMessage, LLMClient, LLMSettings
from interview_practice.backend.shared.prompting.json_output import (
    clamp_int,
    parse_json_object,
    string_list,
)
from interview_practice.backend.shared.prompting.library import PromptFolder
from interview_practice.backend.shared.prompting.techniques import (
    PromptTechnique,
    build_system_prompt,
)

PURPOSE = "report"
PROMPTS = PromptFolder.beside(__file__)


def brief_report(interview: Interview) -> BriefReport:
    return BriefReport(
        answered=interview.answered_count,
        total=len(interview.questions),
        status=interview.status,
        reason=interview.end_reason,
    )


def full_report(interview: Interview, llm: LLMClient, settings: LLMSettings,
                technique: PromptTechnique = PromptTechnique.ZERO_SHOT) -> InterviewReport:
    setup = interview.setup
    user = PROMPTS.render(
        "user",
        status=interview.status,
        answered=interview.answered_count,
        total=len(interview.questions),
        end_reason=interview.end_reason or "(none)",
        job_titles=setup.job_titles_text,
        seniority=setup.seniority,
        difficulty=setup.difficulty,
        role=setup.role,
        job_description=setup.job_description,
        company_introduction=setup.company_introduction or "(not provided)",
        cv=setup.cv or "(no longer available)",
        transcript=interview.transcript(),
    )
    response = llm.complete(
        [ChatMessage("system", build_system_prompt(PROMPTS, technique)),
         ChatMessage("user", user)],
        settings, PURPOSE,
    )
    interview.usage.record(PURPOSE, response)
    data = parse_json_object(response.text)
    low, high = SCORE_RANGE
    raw_scores = data.get("indicator_scores") or {}
    scores = {key: clamp_int(raw_scores.get(key), low, high, low) for key in INDICATORS}
    verdict = str(data.get("verdict", "")).strip()
    return InterviewReport(
        verdict=verdict if verdict in VERDICTS else VERDICTS[-1],
        overall_score=clamp_int(data.get("overall_score"), 0, 100, 0),
        indicator_scores=scores,
        summary=str(data.get("summary", "")).strip(),
        strengths=string_list(data.get("strengths"), 3),
        improvements=string_list(data.get("improvements"), 3),
        study_plan=string_list(data.get("study_plan"), 5),
        cost_usd=response.cost_usd,
        model=response.model,
    )
