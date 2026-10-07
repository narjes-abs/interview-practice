"""The Interview's own transitions, with no model and no service."""

import pytest

from interview_practice.backend.features.interview.model import (
    DEFAULT_END_REASON,
    Interview,
    InterviewStatus,
    PlannedQuestion,
    Speaker,
)
from interview_practice.backend.features.interview.rules import Action
from interview_practice.backend.features.interview_setup.setup import Friendliness
from interview_practice.backend.tests.support import make_setup


def _interview(friendliness=Friendliness.NEUTRAL, questions=3) -> Interview:
    return Interview(make_setup(friendliness=friendliness),
                     [PlannedQuestion(f"Q{i}?") for i in range(1, questions + 1)])


def test_an_answer_is_recorded_for_the_current_question():
    interview = _interview()
    interview.record_answer("my answer")
    turn = interview.turns[-1]
    assert turn.speaker is Speaker.CANDIDATE and turn.question_index == 0
    assert not turn.is_follow_up


def test_an_answer_after_a_follow_up_is_marked_as_one():
    interview = _interview(Friendliness.COOPERATIVE)
    interview.advance(Action.FOLLOW_UP)
    interview.record_answer("more")
    assert interview.turns[-1].is_follow_up


def test_taking_an_answer_counts_it_and_its_quality():
    interview = _interview()
    assert interview.take("next", poor=True) is Action.NEXT
    assert interview.answered == {0} and interview.poor_answers == 1


def test_a_clarification_is_not_an_answer():
    interview = _interview(Friendliness.COOPERATIVE)
    assert interview.take("clarify", poor=True) is Action.CLARIFY
    assert interview.answered == set() and interview.poor_answers == 0


def test_an_action_the_rules_refuse_becomes_next():
    interview = _interview(Friendliness.NEUTRAL)
    assert interview.take("hint", poor=False) is Action.NEXT


def test_only_a_rude_interviewer_after_two_poor_answers_may_end_it():
    interview = _interview(Friendliness.RUDE)
    assert interview.take("end", poor=True) is Action.NEXT
    interview.advance(Action.NEXT)
    assert interview.take("end", poor=True) is Action.END


@pytest.mark.parametrize("action", [Action.FOLLOW_UP, Action.HINT])
def test_a_follow_up_or_hint_uses_up_the_one_per_question(action):
    interview = _interview(Friendliness.COOPERATIVE)
    interview.advance(action)
    assert interview.follow_up_used and interview.current_index == 0
    assert Action.HINT not in interview.allowed_actions()


def test_a_clarification_uses_up_only_the_clarification():
    interview = _interview(Friendliness.COOPERATIVE)
    interview.advance(Action.CLARIFY)
    assert interview.clarification_used and not interview.follow_up_used
    allowed = interview.allowed_actions()
    assert Action.CLARIFY not in allowed and Action.HINT in allowed


def test_moving_on_resets_what_the_question_used_up():
    interview = _interview(Friendliness.COOPERATIVE)
    interview.advance(Action.HINT)
    interview.advance(Action.CLARIFY)
    interview.advance(Action.NEXT)
    assert interview.current_index == 1
    assert not interview.follow_up_used and not interview.clarification_used
    assert interview.status is InterviewStatus.IN_PROGRESS


def test_next_after_the_last_question_finishes_the_interview():
    interview = _interview(questions=2)
    interview.advance(Action.NEXT)
    assert not interview.is_over and interview.is_last_question
    interview.advance(Action.NEXT)
    assert interview.status is InterviewStatus.FINISHED and interview.current_index == 1


def test_ending_keeps_the_reason_or_falls_back_to_the_reaction():
    interview = _interview(Friendliness.RUDE)
    interview.advance(Action.END, reaction="This is going nowhere.", end_reason="Two weak Answers")
    assert interview.status is InterviewStatus.ENDED_BY_INTERVIEWER
    assert interview.end_reason == "Two weak Answers"
    other = _interview(Friendliness.RUDE)
    other.advance(Action.END, reaction="This is going nowhere.")
    assert other.end_reason == "This is going nowhere."


def test_abandoning_only_changes_a_running_interview():
    interview = _interview(questions=1)
    interview.abandon()
    assert interview.status is InterviewStatus.ABANDONED
    finished = _interview(questions=1)
    finished.advance(Action.NEXT)
    finished.abandon()
    assert finished.status is InterviewStatus.FINISHED


def test_an_interviewer_that_gives_no_reason_still_states_one():
    interview = _interview(Friendliness.RUDE)
    interview.advance(Action.END)
    assert interview.end_reason == DEFAULT_END_REASON


def test_a_rude_interviewer_cannot_end_it_on_the_last_question():
    interview = _interview(Friendliness.RUDE, questions=2)
    interview.take("next", poor=True)
    interview.advance(Action.NEXT)
    assert interview.is_last_question
    assert Action.END not in interview.allowed_actions()
    assert interview.take("end", poor=True) is Action.NEXT
    interview.advance(Action.NEXT)
    assert interview.status is InterviewStatus.FINISHED
