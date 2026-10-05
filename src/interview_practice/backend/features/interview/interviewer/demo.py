"""Scripted Interviewer reply for demo mode: Answers under six words count as Poor."""

import json
import re

from interview_practice.backend.shared.llm.client import ChatMessage


def reply(messages: list[ChatMessage]) -> str:
    user = messages[-1].content
    allowed = re.search(r"Actions you may choose now: (.*)", user).group(1)
    answers = re.findall(r"Candidate: (.*)", user)
    poor = len((answers[-1] if answers else "").split()) < 6
    if poor and "end" in allowed:
        action = "end"
    elif poor and "hint" in allowed:
        action = "hint"
    else:
        action = "next"
    reaction = {
        "end": "That's not enough. We'll stop here.",
        "hint": "Try giving a concrete example: what was the situation and what did you do?",
        "next": "That was quite short." if poor else "Thank you.",
    }[action]
    return json.dumps({
        "answer_quality": "poor" if poor else "ok",
        "action": action,
        "reaction": reaction,
        "end_reason": "Several Answers were too vague for this level." if action == "end" else "",
    })
