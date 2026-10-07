"""Which Interviewer actions are allowed, and when an Interview may end (pure rules).

- only a Cooperative Interviewer may ask a Follow-up or give a Hint (one per Question), and
  may clarify a Question the Candidate does not understand (once per Question, separately);
- only a Rude Interviewer may end the Interview, only after two Poor Answers, and never on the
  last Question (then the Interview simply finishes: every Question was asked and answered).
The model only proposes an action; these rules decide.
"""

from enum import StrEnum

from interview_practice.backend.features.interview_setup.setup import Friendliness

POOR_ANSWERS_BEFORE_ENDING = 2


class Action(StrEnum):
    NEXT = "next"
    FOLLOW_UP = "follow_up"
    HINT = "hint"
    CLARIFY = "clarify"
    END = "end"


def allowed_actions(friendliness: Friendliness, follow_up_used: bool,
                    clarification_used: bool = False, last_question: bool = False
                    ) -> list[Action]:
    actions = [Action.NEXT]
    if friendliness is Friendliness.COOPERATIVE and not follow_up_used:
        actions += [Action.FOLLOW_UP, Action.HINT]
    if friendliness is Friendliness.COOPERATIVE and not clarification_used:
        actions.append(Action.CLARIFY)
    if friendliness is Friendliness.RUDE and not last_question:
        actions.append(Action.END)
    return actions


def resolve_action(proposed: str, friendliness: Friendliness, follow_up_used: bool,
                   poor_answers: int, clarification_used: bool = False,
                   last_question: bool = False) -> Action:
    """The action that really happens: anything not allowed becomes `next`."""
    if proposed not in allowed_actions(friendliness, follow_up_used, clarification_used,
                                       last_question):
        return Action.NEXT
    if proposed == Action.END and poor_answers < POOR_ANSWERS_BEFORE_ENDING:
        return Action.NEXT
    return Action(proposed)
