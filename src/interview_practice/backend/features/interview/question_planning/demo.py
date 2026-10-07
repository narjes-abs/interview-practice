"""Scripted Question plan for demo mode."""

import json
import re

from interview_practice.backend.shared.llm.client import ChatMessage

_QUESTIONS = [
    ("behavioural", "learning quickly", "Tell me about a project where you had to learn something new quickly."),
    ("technical", "debugging in production", "Walk me through how you would debug a problem that only happens in production."),
    ("situational", "missed deadlines", "What would you do if a deadline you committed to was going to slip?"),
    ("motivation", "motivation for the role", "What in this job description made you want to apply?"),
    ("behavioural", "handling disagreement", "Describe a time you disagreed with a colleague and how you resolved it."),
    ("technical", "technical trade-offs", "Explain a technical trade-off you made recently and why."),
    ("situational", "starting a new role", "How would you approach your first 90 days in this role?"),
    ("behavioural", "learning from mistakes", "Tell me about a mistake you made and what you learned from it."),
    ("motivation", "career growth", "Where do you want to grow in the next two years?"),
    ("technical", "testing", "How do you make sure your work is tested before it ships?"),
]


def reply(messages: list[ChatMessage]) -> str:
    count = int(re.search(r"exactly (\d+)", messages[-1].content).group(1))
    return json.dumps({"questions": [
        {"topic": topic if i < len(_QUESTIONS) else f"{topic} (follow-up)",
         "text": text, "kind": kind, "anonymised": text}
        for i, (kind, topic, text) in enumerate((_QUESTIONS * 2)[:count])
    ]})
