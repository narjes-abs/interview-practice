"""Scripted Safe guard reply for demo mode: the rule checks still run; the model finds
nothing harmful."""

import json

from interview_practice.backend.shared.llm.client import ChatMessage


def reply(messages: list[ChatMessage]) -> str:
    return json.dumps({"harmful": []})
