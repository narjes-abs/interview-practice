"""Scripted Interviewer reply for demo mode: Answers under six words count as Poor, and
"I don't understand" gets a clarification (or, when that is used up, a kind goodbye to the
Question)."""

import json
import re

from interview_practice.backend.shared.llm.client import ChatMessage

_CONFUSED = re.compile(r"(don'?t|do not) (understand|get)|not sure what you mean|more context"
                       r"|what do you mean", re.IGNORECASE)


def reply(messages: list[ChatMessage]) -> str:
    user = messages[-1].content
    allowed = re.search(r"Actions you may choose now: (.*)", user).group(1)
    answers = re.findall(r"Candidate: (.*)", user)
    answer = answers[-1] if answers else ""
    poor = len(answer.split()) < 6
    if _CONFUSED.search(answer):
        action = "clarify" if "clarify" in allowed else "next"
        poor = action == "next"  # a request to clarify is not an Answer
    elif poor and "end" in allowed:
        action = "end"
    elif poor and "hint" in allowed:
        action = "hint"
    else:
        action = "next"
    reaction = {
        "end": "That's not enough. We'll stop here.",
        "hint": "Try giving a concrete example: what was the situation and what did you do?",
        "clarify": "Let me put it another way: what would you do first, and why?",
        "next": "That was quite short." if poor else "Thank you.",
    }[action]
    if action == "next" and _CONFUSED.search(answer):
        reaction = "That's fine, we'll leave that one."
    return json.dumps({
        "answer_quality": "poor" if poor else "ok",
        "action": action,
        "reaction": reaction,
        "end_reason": "Several Answers were too vague for this level." if action == "end" else "",
    })
