"""Which Interviewer actions are allowed, and when an Interview may end (pure rules).

- only a Cooperative Interviewer may ask a Follow-up or give a Hint (one per Question);
- only a Rude Interviewer may end the Interview, and only after two Poor Answers.
The model only proposes an action; these rules decide.
"""

from enum import StrEnum

from interview_practice.backend.features.interview_setup.setup import Friendliness

POOR_ANSWERS_BEFORE_ENDING = 2


class Action(StrEnum):
    NEXT = "next"
    FOLLOW_UP = "follow_up"
    HINT = "hint"
    END = "end"


def allowed_actions(friendliness: Friendliness, follow_up_used: bool) -> list[Action]:
    actions = [Action.NEXT]
    if friendliness is Friendliness.COOPERATIVE and not follow_up_used:
        actions += [Action.FOLLOW_UP, Action.HINT]
    if friendliness is Friendliness.RUDE:
        actions.append(Action.END)
    return actions


def resolve_action(proposed: str, friendliness: Friendliness, follow_up_used: bool,
                   poor_answers: int) -> Action:
    """The action that really happens: anything not allowed becomes `next`."""
    if proposed not in allowed_actions(friendliness, follow_up_used):
        return Action.NEXT
    if proposed == Action.END and poor_answers < POOR_ANSWERS_BEFORE_ENDING:
        return Action.NEXT
    return Action(proposed)
