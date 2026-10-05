"""Runs an Interview: opening, one Interviewer turn per Answer, and the ending rules.

The model proposes an action, but the rules here decide what is allowed:
- only a Cooperative Interviewer may ask a Follow-up or give a Hint (one per Question);
- only a Rude Interviewer may end the Interview, and only after two Poor Answers.
"""

from dataclasses import dataclass

from interview_practice.core.guard import InputGuard
from interview_practice.core.json_output import JSONOutputError, parse_json_object
from interview_practice.core.llm import ChatMessage, LLMClient, LLMSettings
from interview_practice.core.prompts import PromptLibrary
from interview_practice.features.interview.model import (
    Interview,
    InterviewStatus,
    PlannedQuestion,
    Speaker,
    Turn,
)
from interview_practice.features.interview_setup.model import (
    Friendliness,
    InputLimits,
    InterviewSetup,
)

POOR_ANSWERS_BEFORE_ENDING = 2

_FRIENDLINESS_PROMPT = {
    Friendliness.RUDE: "friendliness_rude",
    Friendliness.NEUTRAL: "friendliness_neutral",
    Friendliness.FRIENDLY: "friendliness_friendly",
    Friendliness.COOPERATIVE: "friendliness_cooperative",
}


@dataclass(frozen=True)
class TurnOutcome:
    accepted: bool
    message: str = ""


class InterviewEngine:
    def __init__(self, llm: LLMClient, settings: LLMSettings, prompts: PromptLibrary,
                 guard: InputGuard, limits: InputLimits = InputLimits()):
        self._llm, self._settings, self._prompts = llm, settings, prompts
        self._guard, self._limits = guard, limits

    # ---------- starting ----------

    def start(self, setup: InterviewSetup, questions: list[PlannedQuestion]) -> Interview:
        interview = Interview(setup=setup, questions=questions)
        opening = self._prompts.render(
            "interviewer", f"opening_{setup.friendliness.value.lower()}",
            role=setup.role, job_title=setup.job_title.strip(),
            question_count=len(questions),
        ).strip()
        self._say(interview, f"{opening}\n\n{questions[0].text}")
        return interview

    # ---------- each Answer ----------

    def answer(self, interview: Interview, text: str) -> TurnOutcome:
        if interview.is_over:
            return TurnOutcome(False, "This Interview has already ended.")
        text = text.strip()
        if not text:
            return TurnOutcome(False, "Please type an Answer first.")
        verdict, guard_response = self._guard.check(text, "Your Answer", self._limits.answer_chars)
        if guard_response:
            interview.usage.record("guard", guard_response)
        if not verdict.allowed:
            return TurnOutcome(False, verdict.reason)

        interview.turns.append(Turn(Speaker.CANDIDATE, text, interview.current_index,
                                    is_follow_up=interview.follow_up_used))
        interview.answered.add(interview.current_index)

        decision = self._decide(interview)
        interview.usage.record("interviewer", decision["response"])
        if decision["poor"]:
            interview.poor_answers += 1

        action = self._allowed_action(interview, decision["action"])
        reaction = decision["reaction"]

        if action == "end":
            interview.status = InterviewStatus.ENDED_BY_INTERVIEWER
            interview.end_reason = decision["end_reason"] or reaction
            self._say(interview, reaction or interview.end_reason)
        elif action in ("follow_up", "hint"):
            interview.follow_up_used = True
            self._say(interview, reaction, follow_up=action == "follow_up",
                      hint=action == "hint")
        elif interview.is_last_question:
            interview.status = InterviewStatus.FINISHED
            self._say(interview, reaction or "Thank you, that was the last Question.")
        else:
            interview.current_index += 1
            interview.follow_up_used = False
            next_question = interview.questions[interview.current_index].text
            self._say(interview, f"{reaction}\n\n{next_question}".strip())
        return TurnOutcome(True)

    def abandon(self, interview: Interview) -> None:
        if not interview.is_over:
            interview.status = InterviewStatus.ABANDONED

    # ---------- rules ----------

    def allowed_actions(self, interview: Interview) -> list[str]:
        actions = ["next"]
        friendliness = interview.setup.friendliness
        if friendliness is Friendliness.COOPERATIVE and not interview.follow_up_used:
            actions += ["follow_up", "hint"]
        if friendliness is Friendliness.RUDE:
            actions.append("end")
        return actions

    def _allowed_action(self, interview: Interview, proposed: str) -> str:
        if proposed not in self.allowed_actions(interview):
            return "next"
        if proposed == "end" and interview.poor_answers < POOR_ANSWERS_BEFORE_ENDING:
            return "next"
        return proposed

    # ---------- model call ----------

    def _decide(self, interview: Interview) -> dict:
        setup = interview.setup
        system = self._prompts.render(
            "interviewer", "system",
            role=setup.role,
            job_titles=setup.job_titles_text,
            seniority=setup.seniority,
            difficulty=setup.difficulty,
            friendliness=setup.friendliness,
            friendliness_rules=self._prompts.raw("interviewer",
                                                 _FRIENDLINESS_PROMPT[setup.friendliness]),
            job_description=setup.job_description,
            company_introduction=setup.company_introduction or "(not provided)",
            cv=setup.cv,
        )
        turn = self._prompts.render(
            "interviewer", "turn",
            question_number=interview.current_index + 1,
            question_count=len(interview.questions),
            question=interview.questions[interview.current_index].text,
            is_last="yes" if interview.is_last_question else "no",
            allowed_actions=", ".join(self.allowed_actions(interview)),
            poor_answers=interview.poor_answers,
            transcript=interview.transcript(),
        )
        response = self._llm.complete(
            [ChatMessage("system", system), ChatMessage("user", turn)], self._settings
        )
        try:
            data = parse_json_object(response.text)
        except JSONOutputError:
            data = {"action": "next", "reaction": "", "answer_quality": "ok"}
        return {
            "response": response,
            "action": str(data.get("action", "next")),
            "reaction": str(data.get("reaction", "")).strip(),
            "poor": str(data.get("answer_quality", "ok")).lower() == "poor",
            "end_reason": str(data.get("end_reason", "")).strip(),
        }

    def _say(self, interview: Interview, text: str, follow_up: bool = False,
             hint: bool = False) -> None:
        interview.turns.append(Turn(Speaker.INTERVIEWER, text, interview.current_index,
                                    is_follow_up=follow_up, is_hint=hint))
