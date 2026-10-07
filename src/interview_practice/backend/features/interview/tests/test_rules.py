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


def test_every_friendliness_has_an_opening_a_behaviour_and_a_moving_on_prompt():
    from interview_practice.backend.features.interview.interviewer.turn import PROMPTS
    names = set(PROMPTS.names())
    for value in Friendliness:
        assert f"openings/{value.slug}" in names
        assert f"friendliness/{value.slug}" in names
        assert f"transitions/{value.slug}" in names


def test_only_cooperative_may_clarify_and_only_once_per_question():
    assert Action.CLARIFY in allowed_actions(Friendliness.COOPERATIVE, False, False)
    assert Action.CLARIFY not in allowed_actions(Friendliness.COOPERATIVE, False, True)
    for friendliness in (Friendliness.NEUTRAL, Friendliness.FRIENDLY, Friendliness.RUDE):
        assert Action.CLARIFY not in allowed_actions(friendliness, False, False)


def test_a_clarification_does_not_use_up_the_hint_or_follow_up():
    actions = allowed_actions(Friendliness.COOPERATIVE, follow_up_used=False,
                              clarification_used=True)
    assert Action.HINT in actions and Action.FOLLOW_UP in actions


def test_clarify_becomes_next_when_it_is_not_allowed():
    assert resolve_action("clarify", Friendliness.COOPERATIVE, False, 0) is Action.CLARIFY
    assert resolve_action("clarify", Friendliness.NEUTRAL, False, 0) is Action.NEXT
    assert resolve_action("clarify", Friendliness.COOPERATIVE, False, 0,
                          clarification_used=True) is Action.NEXT


def test_a_rude_interviewer_never_ends_the_interview_on_the_last_question():
    assert Action.END in allowed_actions(Friendliness.RUDE, False)
    assert Action.END not in allowed_actions(Friendliness.RUDE, False, last_question=True)
    assert resolve_action("end", Friendliness.RUDE, False, poor_answers=5,
                          last_question=True) is Action.NEXT
