"""Scripted Question plan for demo mode."""

import json
import re

from interview_practice.backend.shared.llm.client import ChatMessage

_QUESTIONS = [
    ("behavioural", "Tell me about a project where you had to learn something new quickly."),
    ("technical", "Walk me through how you would debug a problem that only happens in production."),
    ("situational", "What would you do if a deadline you committed to was going to slip?"),
    ("motivation", "What in this job description made you want to apply?"),
    ("behavioural", "Describe a time you disagreed with a colleague and how you resolved it."),
    ("technical", "Explain a technical trade-off you made recently and why."),
    ("situational", "How would you approach your first 90 days in this role?"),
    ("behavioural", "Tell me about a mistake you made and what you learned from it."),
    ("motivation", "Where do you want to grow in the next two years?"),
    ("technical", "How do you make sure your work is tested before it ships?"),
]


def reply(messages: list[ChatMessage]) -> str:
    count = int(re.search(r"exactly (\d+)", messages[-1].content).group(1))
    return json.dumps({"questions": [
        {"text": text, "kind": kind, "anonymised": text}
        for kind, text in (_QUESTIONS * 2)[:count]
    ]})
