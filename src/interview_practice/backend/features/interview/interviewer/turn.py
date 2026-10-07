"""The Interviewer's model call: judge the latest Answer and propose an action."""

from dataclasses import dataclass

from interview_practice.backend.features.interview.model import Interview
from interview_practice.backend.features.interview.rules import Action
from interview_practice.backend.features.interview_setup.setup import Friendliness
from interview_practice.backend.shared.llm.client import (
    ChatMessage,
    LLMClient,
    LLMResponse,
    LLMSettings,
)
from interview_practice.backend.shared.prompting.json_output import (
    JSONOutputError,
    parse_json_object,
)
from interview_practice.backend.shared.prompting.library import PromptFolder, fill
from interview_practice.backend.shared.prompting.techniques import (
    PromptTechnique,
    build_system_prompt,
)

PURPOSE = "interviewer"
PROMPTS = PromptFolder.beside(__file__)


class UnreadableReply(RuntimeError):
    """The Interviewer Model's reply could not be read. The Answer is not judged (the
    Candidate sends it again), so a bad reply can never skip an Answer or a Poor Answer."""

    def __init__(self, response: LLMResponse):
        super().__init__("The Interviewer's reply could not be read.")
        self.response = response  # the call was made and cost money: the caller records it


@dataclass(frozen=True)
class Proposal:
    action: str
    reaction: str
    poor: bool
    end_reason: str
    response: LLMResponse


def opening(interview: Interview) -> str:
    setup = interview.setup
    return PROMPTS.render(
        f"openings/{setup.friendliness.slug}",
        role=setup.role, job_title=setup.job_title.strip(),
        question_count=len(interview.questions),
    ).strip()


def transition(interview: Interview) -> str:
    """The line saying the Interviewer is moving on to the next Question, in its style. The app
    adds it itself, so every style always says so."""
    return PROMPTS.raw(f"transitions/{interview.setup.friendliness.slug}").strip()


def friendliness_rules_name(friendliness: Friendliness) -> str:
    """The prompt holding the Interviewer's behaviour rules for this Friendliness."""
    return f"friendliness/{friendliness.slug}"


def propose(interview: Interview, answer: str, allowed: list[Action], llm: LLMClient,
            settings: LLMSettings,
            technique: PromptTechnique = PromptTechnique.ZERO_SHOT) -> Proposal:
    """Judge the Candidate's latest `answer` (not yet in the transcript) and propose an action."""
    setup = interview.setup
    system = fill(
        build_system_prompt(PROMPTS, technique),
        friendliness_rules=PROMPTS.raw(friendliness_rules_name(setup.friendliness)),
        **setup.prompt_values(),
    )
    turn = PROMPTS.render(
        "turn",
        question_number=interview.current_index + 1,
        question_count=len(interview.questions),
        question=interview.questions[interview.current_index].text,
        is_last="yes" if interview.is_last_question else "no",
        allowed_actions=", ".join(allowed),
        poor_answers=interview.poor_answers,
        transcript=interview.transcript(pending_answer=answer),
    )
    response = llm.complete([ChatMessage("system", system), ChatMessage("user", turn)],
                            settings, PURPOSE)
    try:
        data = parse_json_object(response.text)
    except JSONOutputError as error:
        raise UnreadableReply(response) from error
    return Proposal(
        action=str(data.get("action", Action.NEXT)),
        reaction=str(data.get("reaction", "")).strip(),
        poor=str(data.get("answer_quality", "ok")).lower() == "poor",
        end_reason=str(data.get("end_reason", "")).strip(),
        response=response,
    )
