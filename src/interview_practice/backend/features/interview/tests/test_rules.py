from interview_practice.backend.features.interview.rules import (
    Action,
    allowed_actions,
    resolve_action,
)
from interview_practice.backend.features.interview_setup.setup import Friendliness


def test_only_cooperative_may_hint_or_follow_up_once():
    assert Action.HINT in allowed_actions(Friendliness.COOPERATIVE, follow_up_used=False)
    assert Action.HINT not in allowed_actions(Friendliness.COOPERATIVE, follow_up_used=True)
    assert Action.HINT not in allowed_actions(Friendliness.FRIENDLY, follow_up_used=False)


def test_only_rude_may_end_and_only_after_two_poor_answers():
    assert resolve_action("end", Friendliness.RUDE, False, poor_answers=1) is Action.NEXT
    assert resolve_action("end", Friendliness.RUDE, False, poor_answers=2) is Action.END
    assert resolve_action("end", Friendliness.NEUTRAL, False, poor_answers=5) is Action.NEXT


def test_unknown_proposal_becomes_next():
    assert resolve_action("dance", Friendliness.COOPERATIVE, False, 0) is Action.NEXT


def test_every_friendliness_has_an_opening_and_behaviour_prompt():
    from interview_practice.backend.features.interview.interviewer.turn import PROMPTS
    names = set(PROMPTS.names())
    for value in Friendliness:
        assert f"openings/{value.value.lower()}" in names
        assert f"friendliness/{value.value.lower()}" in names
